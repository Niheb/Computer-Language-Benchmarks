// Optimierte Fassung: SSE-Kern wie in c_opt/ (nach Ilya Kurdyukov), alle
// CPU-Threads und n*(n-1) Blöcke.
using System.Numerics;
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

unsafe class Fannkuch
{
    const int MaxN = 16;
    static readonly long[] Factorials = new long[MaxN + 1];
    static readonly Vector128<byte>[] Masks = new Vector128<byte>[16];
    static int _n;
    static long _blockStart, _blockSize, _blockEnd, _checksum;
    static int _maxFlips;

    static readonly object Lock = new();

    [MethodImpl(MethodImplOptions.AggressiveOptimization)]
    static void Worker()
    {
        var ramp = Vector128.Create((byte)0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15);
        var c0 = Vector128<byte>.Zero;
        var masks = stackalloc Vector128<byte>[16];
        for (int i = 0; i < 16; i++)
            masks[i] = Masks[i];
        long checksum = 0;
        uint maxFlips = 0;
        int n = _n;
        long blockSize = _blockSize, blockEnd = _blockEnd;

        for (;;)
        {
            long blockStart = Interlocked.Add(ref _blockStart, blockSize) - blockSize;
            if (blockStart >= blockEnd)
                break;

            var current = ramp;
            var count = c0;
            {
                long j = blockStart;
                var mask = Sse2.Subtract(ramp, Vector128.Create((byte)n));
                var one = Vector128.Create((byte)1);
                for (int i = n - 1; i >= 0; i--)
                {
                    long d = j / Factorials[i];
                    j -= d * Factorials[i];
                    var v2 = Vector128.Create((byte)d);
                    count = Ssse3.AlignRight(count, v2, 15);
                    var v1 = Sse2.Add(ramp, v2);
                    var v0 = Sse2.Add(mask, v2); // ramp - i + d
                    v0 = Sse41.BlendVariable(v0, v1, v0);
                    v2 = Ssse3.Shuffle(current, v0);
                    current = Sse41.BlendVariable(current, v2, mask);
                    mask = Sse2.Add(mask, one);
                }
            }

            long blockLeft = blockSize;
            do
            {
                // Erste Permutation des Paares (Summe +).
                {
                    var v2 = current;
                    uint first = current.AsUInt32().ToScalar();
                    var v0 = Sse2.Subtract(count, ramp);
                    int i = BitOperations.TrailingZeroCount(Sse2.MoveMask(v0));
                    v0 = Vector128.Create((byte)i);
                    var v1 = Sse2.AndNot(Sse2.CompareGreaterThan(v0.AsSByte(), ramp.AsSByte()).AsByte(), count);
                    count = Sse2.Subtract(v1, Sse2.CompareEqual(v0, ramp));
                    current = Ssse3.Shuffle(current, masks[i]);
                    if ((first & 0xff) != 0)
                    {
                        uint flips = 0;
                        var v3 = Ssse3.Shuffle(v2, c0);
                        do
                        {
                            v0 = Sse2.Subtract(v3, ramp);
                            v3 = Ssse3.Shuffle(v2, v3);
                            v0 = Sse41.BlendVariable(v0, ramp, v0);
                            v2 = Ssse3.Shuffle(v2, v0);
                            first = v3.AsUInt32().ToScalar();
                            flips++;
                        } while ((first & 0xff) != 0);
                        checksum += flips;
                        if (flips > maxFlips) maxFlips = flips;
                    }
                }
                if (blockLeft == 1)
                    break;
                // Zweite Permutation des Paares (Summe -).
                {
                    var v2 = current;
                    uint first = current.AsUInt32().ToScalar();
                    var v0 = Sse2.Subtract(count, ramp);
                    int i = BitOperations.TrailingZeroCount(Sse2.MoveMask(v0));
                    v0 = Vector128.Create((byte)i);
                    var v1 = Sse2.AndNot(Sse2.CompareGreaterThan(v0.AsSByte(), ramp.AsSByte()).AsByte(), count);
                    count = Sse2.Subtract(v1, Sse2.CompareEqual(v0, ramp));
                    current = Ssse3.Shuffle(current, masks[i]);
                    if ((first & 0xff) != 0)
                    {
                        uint flips = 0;
                        var v3 = Ssse3.Shuffle(v2, c0);
                        do
                        {
                            v0 = Sse2.Subtract(v3, ramp);
                            v3 = Ssse3.Shuffle(v2, v3);
                            v0 = Sse41.BlendVariable(v0, ramp, v0);
                            v2 = Ssse3.Shuffle(v2, v0);
                            first = v3.AsUInt32().ToScalar();
                            flips++;
                        } while ((first & 0xff) != 0);
                        checksum -= flips;
                        if (flips > maxFlips) maxFlips = flips;
                    }
                }
            } while ((blockLeft -= 2) != 0);
        }

        lock (Lock)
        {
            _checksum += checksum;
            _maxFlips = Math.Max(_maxFlips, (int)maxFlips);
        }
    }

    static void Main(string[] args)
    {
        _n = args.Length > 0 ? int.Parse(args[0]) : 12;
        if (_n < 1 || _n > MaxN)
            return;

        var ramp = Vector128.Create((byte)0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15);
        var c1 = Vector128.Create((byte)1);
        var ramp1 = Sse2.ShiftRightLogical128BitLane(ramp, 1);
        var v0 = Sse2.Subtract(Vector128<byte>.Zero, ramp);
        var old = ramp;
        long factorial = 1;
        Factorials[0] = 1;
        for (int i = 0; i < MaxN; v0 = Sse2.Add(v0, c1))
        {
            var v2 = Sse41.BlendVariable(v0, ramp, v0);
            var v1 = Sse41.BlendVariable(ramp1, v2, Sse2.Subtract(v0, c1));
            old = Ssse3.Shuffle(old, v1);
            Masks[i] = old;
            factorial *= ++i;
            Factorials[i] = factorial;
        }

        // n*(n-1) Blöcke der Größe (n-2)!, die ab n = 4 immer gerade ist.
        _blockEnd = Factorials[_n];
        _blockSize = _blockEnd / (_n >= 4 ? _n * (_n - 1) : 1);

        var threads = new Thread[Environment.ProcessorCount - 1];
        for (int i = 0; i < threads.Length; i++)
            (threads[i] = new Thread(Worker)).Start();
        Worker();
        foreach (var thread in threads)
            thread.Join();

        Console.WriteLine($"{_checksum}\nPfannkuchen({_n}) = {_maxFlips}");
    }
}
