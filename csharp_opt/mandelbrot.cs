// Optimierte Fassung: Vector256 (AVX2) statt Vector512, zwei Register je
// Byte im Wechsel und dynamisch verteilte Zeilen (wie in c_opt/).
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using System.Text;

unsafe class Mandelbrot
{
    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static void Step(ref Vector256<double> zr, ref Vector256<double> zi,
        Vector256<double> cr, Vector256<double> ci)
    {
        var oldZr = zr;
        var oldZi = zi;
        zr = Fma.MultiplyAdd(oldZr, oldZr, cr - oldZi * oldZi);
        zi = Fma.MultiplyAdd(oldZr + oldZr, oldZi, ci);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static uint EscapeBits(Vector256<double> zr, Vector256<double> zi, Vector256<double> four)
        => Vector256.GreaterThan(Fma.MultiplyAdd(zr, zr, zi * zi), four).ExtractMostSignificantBits();

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static uint InsideBits(Vector256<double> zr, Vector256<double> zi, Vector256<double> four)
        => Vector256.LessThanOrEqual(Fma.MultiplyAdd(zr, zr, zi * zi), four).ExtractMostSignificantBits();

    [MethodImpl(MethodImplOptions.AggressiveOptimization)]
    static byte Mand8(Vector256<double> cr0, Vector256<double> cr1, Vector256<double> ci, byte last)
    {
        var four = Vector256.Create(4.0);
        Vector256<double> zr0 = cr0, zr1 = cr1, zi0 = ci, zi1 = ci;
        for (int round = 0; round < 12; round++)
        {
            for (int k = 0; k < 4; k++)
            {
                Step(ref zr0, ref zi0, cr0, ci);
                Step(ref zr1, ref zi1, cr1, ci);
            }
            if (last == 0)
            {
                uint out0 = EscapeBits(zr0, zi0, four);
                uint out1 = EscapeBits(zr1, zi1, four);
                if ((out0 & out1) == 0xf)
                    return 0;
            }
        }
        Step(ref zr0, ref zi0, cr0, ci);
        Step(ref zr1, ref zi1, cr1, ci);
        uint in0 = InsideBits(zr0, zi0, four);
        uint in1 = InsideBits(zr1, zi1, four);
        return (byte)(in0 | (in1 << 4));
    }

    static void Main(string[] args)
    {
        int size = args.Length > 0 ? int.Parse(args[0]) : 16000;
        size = (size + 7) & ~7;
        int rowBytes = size / 8;
        nint total = (nint)size * rowBytes;
        byte* pixels = (byte*)NativeMemory.Alloc((nuint)total);
        double inv = 2.0 / size;
        int nextRow = -1;

        void Rows()
        {
            int y;
            var scale = Vector256.Create(inv);
            var off = Vector256.Create(1.5);
            while ((y = Interlocked.Increment(ref nextRow)) < size)
            {
                var ci = Vector256.Create(inv * y - 1.0);
                byte last = 0;
                for (int x = 0; x < rowBytes; x++)
                {
                    double b = x * 8;
                    var cr0 = Vector256.Create(b + 7, b + 6, b + 5, b + 4) * scale - off;
                    var cr1 = Vector256.Create(b + 3, b + 2, b + 1, b) * scale - off;
                    last = Mand8(cr0, cr1, ci, last);
                    pixels[(nint)y * rowBytes + x] = last;
                }
            }
        }

        var threads = new Thread[Environment.ProcessorCount - 1];
        for (int i = 0; i < threads.Length; i++)
            (threads[i] = new Thread(Rows)).Start();
        Rows();
        foreach (var thread in threads)
            thread.Join();

        using var output = Console.OpenStandardOutput();
        output.Write(Encoding.ASCII.GetBytes($"P4\n{size} {size}\n"));
        for (nint done = 0; done < total; done += 1 << 20)
            output.Write(new ReadOnlySpan<byte>(pixels + done, (int)Math.Min(1 << 20, total - done)));
        NativeMemory.Free(pixels);
    }
}
