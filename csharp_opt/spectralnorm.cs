// Optimierte Fassung: vier Ergebniszeilen je AVX-Register, Nenner fortlaufend
// addiert, ein festes Thread-Team mit Barriere (wie in c_opt/).
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;

unsafe class SpectralNorm
{
    [MethodImpl(MethodImplOptions.AggressiveOptimization)]
    static void Mult(int n, double* v, double* result, bool transpose, int first, int end)
    {
        double* r = stackalloc double[4];
        var one = Vector256.Create(1.0);
        for (int c = first; c < end; c += 4)
        {
            var a = Vector256.Create(Start(c, transpose), Start(c + 1, transpose),
                Start(c + 2, transpose), Start(c + 3, transpose));
            var step = Vector256.Create((double)c, c + 1, c + 2, c + 3) + Vector256.Create(transpose ? 2.0 : 1.0);
            var sum = Vector256<double>.Zero;
            for (int j = 0; j < n; j++)
            {
                sum += Vector256.Create(v[j]) / a;
                a += step;
                step += one;
            }
            sum.Store(r);
            for (int k = 0; k < 4 && c + k < n; k++)
                result[c + k] = r[k];
        }
    }

    static double Start(long i, bool transpose) => i * (i + 1) / 2 + (transpose ? 0 : i) + 1;

    static void Main(string[] args)
    {
        int n = args.Length > 0 ? int.Parse(args[0]) : 100;
        double* u = (double*)NativeMemory.Alloc((nuint)n, sizeof(double));
        double* v = (double*)NativeMemory.Alloc((nuint)n, sizeof(double));
        double* tmp = (double*)NativeMemory.Alloc((nuint)n, sizeof(double));
        for (int i = 0; i < n; i++)
            u[i] = 1.0;

        int count = Environment.ProcessorCount;
        int blocks = (n + 3) / 4;
        var barrier = new Barrier(count);

        void Work(int t)
        {
            int first = blocks * t / count * 4, end = blocks * (t + 1) / count * 4;
            void Step(double* input, double* result, bool transpose)
            {
                Mult(n, input, result, transpose, first, end);
                barrier.SignalAndWait();
            }
            for (int i = 0; i < 10; i++)
            {
                Step(u, tmp, false);
                Step(tmp, v, true);
                Step(v, tmp, false);
                Step(tmp, u, true);
            }
        }

        var threads = new Thread[count - 1];
        for (int i = 0; i < threads.Length; i++)
        {
            int t = i + 1;
            (threads[i] = new Thread(() => Work(t))).Start();
        }
        Work(0);
        foreach (var thread in threads)
            thread.Join();

        double uv = 0, vv = 0;
        for (int i = 0; i < n; i++)
        {
            uv += u[i] * v[i];
            vv += v[i] * v[i];
        }
        Console.WriteLine(Math.Sqrt(uv / vv).ToString("F9"));
    }
}
