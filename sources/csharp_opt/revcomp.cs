// Optimierte Fassung: AVX2 mit 32 Byte je Schritt, Blöcke parallel umgedreht
// und in Reihenfolge geschrieben (wie in go_opt/). Setzt Zeilen mit 60 Zeichen voraus.
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

unsafe class RevComp
{
    const int LineLen = 60, ChunkLines = 1024;

    static readonly byte[] Complement = new byte[256];
    static readonly Stream Out = Console.OpenStandardOutput();

    // Schreibt das umgedrehte Komplement von src nach dst (gleiche Länge).
    [MethodImpl(MethodImplOptions.AggressiveOptimization)]
    static void ReverseComplement(byte* dst, byte* src, nint n)
    {
        nint i = 0;
        var low = Vector256.Create(
            (byte)0, (byte)'T', (byte)'V', (byte)'G', (byte)'H', 0, 0, (byte)'C', (byte)'D', 0, (byte)'\n', (byte)'M', 0, (byte)'K', (byte)'N', 0,
            0, (byte)'T', (byte)'V', (byte)'G', (byte)'H', 0, 0, (byte)'C', (byte)'D', 0, (byte)'\n', (byte)'M', 0, (byte)'K', (byte)'N', 0);
        var high = Vector256.Create(
            (byte)0, 0, (byte)'Y', (byte)'S', (byte)'A', (byte)'A', (byte)'B', (byte)'W', 0, (byte)'R', 0, 0, 0, 0, 0, 0,
            0, 0, (byte)'Y', (byte)'S', (byte)'A', (byte)'A', (byte)'B', (byte)'W', 0, (byte)'R', 0, 0, 0, 0, 0, 0);
        var reverse = Vector256.Create(
            (byte)15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0,
            15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0);
        var mask = Vector256.Create((byte)31);
        var fifteen = Vector256.Create((sbyte)15);
        for (; i + 32 <= n; i += 32)
        {
            var v = Avx.LoadVector256(src + n - i - 32);
            v = Avx2.Shuffle(Avx2.Permute2x128(v, v, 1), reverse) & mask;
            var upper = Avx2.CompareGreaterThan(v.AsSByte(), fifteen).AsByte();
            Avx.Store(dst + i, Avx2.BlendVariable(Avx2.Shuffle(low, v), Avx2.Shuffle(high, v), upper));
        }
        if (i == n)
            return;
        // Rest mit einem überlappenden letzten Schritt statt Byte für Byte.
        if (n >= 32)
        {
            var v = Avx.LoadVector256(src);
            v = Avx2.Shuffle(Avx2.Permute2x128(v, v, 1), reverse) & mask;
            var upper = Avx2.CompareGreaterThan(v.AsSByte(), fifteen).AsByte();
            Avx.Store(dst + n - 32, Avx2.BlendVariable(Avx2.Shuffle(low, v), Avx2.Shuffle(high, v), upper));
        }
        else if (n >= 16)
        {
            Step16(dst, src + n - 16, low, high, reverse);
            Step16(dst + n - 16, src, low, high, reverse);
        }
        else
        {
            for (; i < n; i++)
                dst[i] = Complement[src[n - 1 - i]];
        }
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static void Step16(byte* dst, byte* src, Vector256<byte> low, Vector256<byte> high, Vector256<byte> reverse)
    {
        var v = Ssse3.Shuffle(Sse2.LoadVector128(src), reverse.GetLower()) & Vector128.Create((byte)31);
        var upper = Sse2.CompareGreaterThan(v.AsSByte(), Vector128.Create((sbyte)15)).AsByte();
        Sse2.Store(dst, Sse41.BlendVariable(Ssse3.Shuffle(low.GetLower(), v), Ssse3.Shuffle(high.GetLower(), v), upper));
    }

    // Erzeugt die Ausgabezeilen first..last-1 einer Sequenz aus body.
    static int Chunk(byte* output, byte* body, nint bases, nint first, nint last)
    {
        byte* o = output;
        for (nint line = first; line < last; line++)
        {
            nint hi = bases - line * LineLen;
            nint lo = Math.Max(hi - LineLen, 0);
            nint from = lo + lo / LineLen;
            nint to = hi - 1 + (hi - 1) / LineLen + 1;
            // Höchstens ein Zeilenumbruch liegt im Eingabebereich.
            nint split = (lo / LineLen + 1) * (LineLen + 1) - 1;
            if (split < to)
            {
                nint right = to - split - 1;
                ReverseComplement(o, body + split + 1, right);
                ReverseComplement(o + right, body + from, split - from);
            }
            else
            {
                ReverseComplement(o, body + from, to - from);
            }
            o += hi - lo;
            *o++ = (byte)'\n';
        }
        return (int)(o - output);
    }

    static void Process(byte* body, nint length)
    {
        if (length > 0 && body[length - 1] == '\n')
            length--;
        if (length == 0)
            return;
        nint bases = length - length / (LineLen + 1);
        nint lines = (bases + LineLen - 1) / LineLen;
        int chunks = (int)((lines + ChunkLines - 1) / ChunkLines);
        int next = -1, written = 0;
        object turn = new();

        void Work()
        {
            byte* output = (byte*)NativeMemory.Alloc(ChunkLines * (LineLen + 1));
            int c;
            while ((c = Interlocked.Increment(ref next)) < chunks)
            {
                nint first = (nint)c * ChunkLines;
                int size = Chunk(output, body, bases, first, Math.Min(first + ChunkLines, lines));
                lock (turn)
                {
                    while (written != c)
                        Monitor.Wait(turn);
                    Out.Write(new ReadOnlySpan<byte>(output, size));
                    written++;
                    Monitor.PulseAll(turn);
                }
            }
            NativeMemory.Free(output);
        }

        // Mehr Threads kosten hier mehr Warten aufeinander, als sie bringen.
        var threads = new Thread[Math.Min(4, chunks) - 1];
        for (int i = 0; i < threads.Length; i++)
            (threads[i] = new Thread(Work)).Start();
        Work();
        foreach (var thread in threads)
            thread.Join();
    }

    // Kopfzeile ausgeben, dann den Rest umgedreht.
    static void Sequence(byte* sequence, nint length)
    {
        int header = new ReadOnlySpan<byte>(sequence, (int)length).IndexOf((byte)'\n');
        if (header < 0)
            return;
        Out.Write(new ReadOnlySpan<byte>(sequence, header + 1));
        Process(sequence + header + 1, length - header - 1);
    }

    static void Main()
    {
        var from = "ACGTUMRWSYKVHDBNacgtumrwsykvhdbn\n";
        var to = "TGCAAKYWSRMBDHVNTGCAAKYWSRMBDHVN\n";
        for (int i = 0; i < from.Length; i++)
            Complement[from[i]] = (byte)to[i];

        // Jeweils eine Sequenz einlesen und verarbeiten, der Puffer wird wiederverwendet.
        const int ReadSize = 1 << 16;
        var stdin = Console.OpenStandardInput();
        nint capacity = 1 << 20, size = 0, scanned = 1;
        try
        {
            if (File.ResolveLinkTarget("/proc/self/fd/0", false) is { } target)
                capacity = (nint)new FileInfo(target.FullName).Length + 2 * ReadSize;
        }
        catch (IOException)
        {
        }
        byte* input = (byte*)NativeMemory.Alloc((nuint)capacity);
        for (;;)
        {
            if (capacity - size < ReadSize)
                input = (byte*)NativeMemory.Realloc(input, (nuint)(capacity *= 2));
            int got = stdin.Read(new Span<byte>(input + size, ReadSize));
            if (got <= 0)
                break;
            size += got;
            while (scanned < size)
            {
                int gt = new ReadOnlySpan<byte>(input + scanned, (int)(size - scanned)).IndexOf((byte)'>');
                if (gt < 0)
                {
                    scanned = size;
                    break;
                }
                nint end = scanned + gt;
                Sequence(input, end);
                NativeMemory.Copy(input + end, input, (nuint)(size - end));
                size -= end;
                scanned = 1;
            }
        }
        if (size > 0)
            Sequence(input, size);
        NativeMemory.Free(input);
    }
}
