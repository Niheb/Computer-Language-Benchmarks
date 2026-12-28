// Optimierte Fassung: dasselbe AVX-Verfahren (nach Miles), die zehn Paare
// ausgerollt, Geschwindigkeiten in Registern, Zwischenwerte ausgerichtet im Speicher.
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using V = System.Runtime.Intrinsics.Vector256<double>;

unsafe class NBody
{
    const double SolarMass = 4 * 3.141592653589793 * 3.141592653589793;
    const double DaysPerYear = 365.24;
    const MethodImplOptions Inline = MethodImplOptions.AggressiveInlining;

    struct System5
    {
        public V P0, P1, P2, P3, P4, V0, V1, V2, V3, V4, M0, M1, M2, M3, M4;
    }

    // Quadratsummen von vier Vektoren, eine je Ergebnisspur.
    [MethodImpl(Inline)]
    static V SumSquares(V a, V b, V c, V d)
    {
        V t0 = Avx.HorizontalAdd(a * a, b * b);
        V t1 = Avx.HorizontalAdd(c * c, d * d);
        return Avx.Permute2x128(t0, t1, 0x21) + Avx.Blend(t0, t1, 0b1100);
    }

    // 1/sqrt(s): Näherung in float, dann ein Verfeinerungsschritt.
    [MethodImpl(Inline)]
    static V Rsqrt(V s)
    {
        V x = Avx.ConvertToVector256Double(Sse.ReciprocalSqrt(Avx.ConvertToVector128Single(s)));
        V y = s * (x * x);
        return x * (y * Vector256.Create(0.375) * y - (y * Vector256.Create(1.25) - Vector256.Create(1.875)));
    }

    // dt / Abstand^3
    [MethodImpl(Inline)]
    static V Magnitude(V squares, V dt)
    {
        V x = Rsqrt(squares);
        return x * x * (x * dt);
    }

        // Nur die Geschwindigkeiten bleiben in Registern. Alles andere liegt auf 32 Byte
    // ausgerichtet im Speicher, weil RyuJIT sonst viele Vektoren auf den nicht
    // ausgerichteten Stack auslagert.
    static void Advance(ref System5 state, int steps, double step)
    {
        V dt = Vector256.Create(step), one = Vector256.Create(1.0);
        var s = (System5*)NativeMemory.AlignedAlloc((nuint)sizeof(System5), 64);
        V* diffs = (V*)NativeMemory.AlignedAlloc(10 * 32, 64);
        double* mags = (double*)NativeMemory.AlignedAlloc(12 * sizeof(double), 64);
        *s = state;
        V v0 = s->V0;
        V v1 = s->V1;
        V v2 = s->V2;
        V v3 = s->V3;
        V v4 = s->V4;

        for (int n = 0; n < steps; n++)
        {
            diffs[0] = s->P1 - s->P0;
            diffs[1] = s->P2 - s->P0;
            diffs[2] = s->P2 - s->P1;
            diffs[3] = s->P3 - s->P0;
            diffs[4] = s->P3 - s->P1;
            diffs[5] = s->P3 - s->P2;
            diffs[6] = s->P4 - s->P0;
            diffs[7] = s->P4 - s->P1;
            diffs[8] = s->P4 - s->P2;
            diffs[9] = s->P4 - s->P3;
            Avx.StoreAligned(mags + 0, Magnitude(SumSquares(diffs[0], diffs[1], diffs[2], diffs[3]), dt));
            Avx.StoreAligned(mags + 4, Magnitude(SumSquares(diffs[4], diffs[5], diffs[6], diffs[7]), dt));
            Avx.StoreAligned(mags + 8, Magnitude(SumSquares(diffs[8], diffs[9], one, one), dt));

            V t;
            t = diffs[0] * Vector256.Create(mags[0]);
            v1 -= t * s->M0;
            v0 += t * s->M1;
            t = diffs[1] * Vector256.Create(mags[1]);
            v2 -= t * s->M0;
            v0 += t * s->M2;
            t = diffs[2] * Vector256.Create(mags[2]);
            v2 -= t * s->M1;
            v1 += t * s->M2;
            t = diffs[3] * Vector256.Create(mags[3]);
            v3 -= t * s->M0;
            v0 += t * s->M3;
            t = diffs[4] * Vector256.Create(mags[4]);
            v3 -= t * s->M1;
            v1 += t * s->M3;
            t = diffs[5] * Vector256.Create(mags[5]);
            v3 -= t * s->M2;
            v2 += t * s->M3;
            t = diffs[6] * Vector256.Create(mags[6]);
            v4 -= t * s->M0;
            v0 += t * s->M4;
            t = diffs[7] * Vector256.Create(mags[7]);
            v4 -= t * s->M1;
            v1 += t * s->M4;
            t = diffs[8] * Vector256.Create(mags[8]);
            v4 -= t * s->M2;
            v2 += t * s->M4;
            t = diffs[9] * Vector256.Create(mags[9]);
            v4 -= t * s->M3;
            v3 += t * s->M4;

            s->P0 += v0 * dt;
            s->P1 += v1 * dt;
            s->P2 += v2 * dt;
            s->P3 += v3 * dt;
            s->P4 += v4 * dt;
        }

        s->V0 = v0;
        s->V1 = v1;
        s->V2 = v2;
        s->V3 = v3;
        s->V4 = v4;
        state = *s;
        NativeMemory.AlignedFree(s);
        NativeMemory.AlignedFree(diffs);
        NativeMemory.AlignedFree(mags);
    }

    static double Energy(in System5 s)
    {
        double e = 0;
        e += 0.5 * s.M0.ToScalar() * Vector256.Sum(s.V0 * s.V0);
        e += 0.5 * s.M1.ToScalar() * Vector256.Sum(s.V1 * s.V1);
        e += 0.5 * s.M2.ToScalar() * Vector256.Sum(s.V2 * s.V2);
        e += 0.5 * s.M3.ToScalar() * Vector256.Sum(s.V3 * s.V3);
        e += 0.5 * s.M4.ToScalar() * Vector256.Sum(s.V4 * s.V4);
        e -= s.M1.ToScalar() * s.M0.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P1 - s.P0) * (s.P1 - s.P0)))).ToScalar();
        e -= s.M2.ToScalar() * s.M0.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P2 - s.P0) * (s.P2 - s.P0)))).ToScalar();
        e -= s.M2.ToScalar() * s.M1.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P2 - s.P1) * (s.P2 - s.P1)))).ToScalar();
        e -= s.M3.ToScalar() * s.M0.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P3 - s.P0) * (s.P3 - s.P0)))).ToScalar();
        e -= s.M3.ToScalar() * s.M1.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P3 - s.P1) * (s.P3 - s.P1)))).ToScalar();
        e -= s.M3.ToScalar() * s.M2.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P3 - s.P2) * (s.P3 - s.P2)))).ToScalar();
        e -= s.M4.ToScalar() * s.M0.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P4 - s.P0) * (s.P4 - s.P0)))).ToScalar();
        e -= s.M4.ToScalar() * s.M1.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P4 - s.P1) * (s.P4 - s.P1)))).ToScalar();
        e -= s.M4.ToScalar() * s.M2.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P4 - s.P2) * (s.P4 - s.P2)))).ToScalar();
        e -= s.M4.ToScalar() * s.M3.ToScalar() * Rsqrt(Vector256.Create(Vector256.Sum((s.P4 - s.P3) * (s.P4 - s.P3)))).ToScalar();
        return e;
    }

    static void Main(string[] args)
    {
        int steps = args.Length > 0 ? int.Parse(args[0]) : 1000;
        var s = new System5
        {
            M0 = Vector256.Create(SolarMass),
            M1 = Vector256.Create(9.54791938424326609e-04 * SolarMass),
            M2 = Vector256.Create(2.85885980666130812e-04 * SolarMass),
            M3 = Vector256.Create(4.36624404335156298e-05 * SolarMass),
            M4 = Vector256.Create(5.15138902046611451e-05 * SolarMass),
            P1 = Vector256.Create(0.0, 4.84143144246472090e+00, -1.16032004402742839e+00, -1.03622044471123109e-01),
            P2 = Vector256.Create(0.0, 8.34336671824457987e+00, 4.12479856412430479e+00, -4.03523417114321381e-01),
            P3 = Vector256.Create(0.0, 1.28943695621391310e+01, -1.51111514016986312e+01, -2.23307578892655734e-01),
            P4 = Vector256.Create(0.0, 1.53796971148509165e+01, -2.59193146099879641e+01, 1.79258772950371181e-01),
            V1 = Vector256.Create(0.0, 1.66007664274403694e-03, 7.69901118419740425e-03, -6.90460016972063023e-05) * DaysPerYear,
            V2 = Vector256.Create(0.0, -2.76742510726862411e-03, 4.99852801234917238e-03, 2.30417297573763929e-05) * DaysPerYear,
            V3 = Vector256.Create(0.0, 2.96460137564761618e-03, 2.37847173959480950e-03, -2.96589568540237556e-05) * DaysPerYear,
            V4 = Vector256.Create(0.0, 2.68067772490389322e-03, 1.62824170038242295e-03, -9.51592254519715870e-05) * DaysPerYear,
        };
        // Impuls der Sonne ausgleichen.
        s.V0 = (s.M1 * s.V1 + s.M2 * s.V2 + s.M3 * s.V3 + s.M4 * s.V4) * (-1.0 / SolarMass);

        Console.WriteLine(Energy(s).ToString("F9"));
        Advance(ref s, steps, 0.01);
        Console.WriteLine(Energy(s).ToString("F9"));
    }
}
