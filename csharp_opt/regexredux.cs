// Optimierte Fassung: Puffer außerhalb des GC-Heaps, Ersetzen mit
// pcre2_jit_match und memcpy, eigener Thread je Zählmuster (wie in c_opt/).
using System.Runtime.InteropServices;
using System.Text;

unsafe class RegexRedux
{
    const uint JitComplete = 1;

    [DllImport("pcre2-8", EntryPoint = "pcre2_compile_8")]
    static extern nint Compile(byte* pattern, nuint length, uint options, int* error, nuint* offset, nint context);

    [DllImport("pcre2-8", EntryPoint = "pcre2_jit_compile_8")]
    static extern int JitCompile(nint code, uint options);

    // Ohne GC-Übergang: Millionen kurzer Aufrufe, währenddessen wird nichts allokiert.
    [DllImport("pcre2-8", EntryPoint = "pcre2_jit_match_8"), SuppressGCTransition]
    static extern int JitMatch(nint code, byte* subject, nuint length, nuint start, uint options, nint data, nint context);

    [DllImport("pcre2-8", EntryPoint = "pcre2_match_data_create_8")]
    static extern nint MatchDataCreate(uint pairs, nint context);

    [DllImport("pcre2-8", EntryPoint = "pcre2_get_ovector_pointer_8")]
    static extern nuint* Ovector(nint data);

    [DllImport("pcre2-8", EntryPoint = "pcre2_match_context_create_8")]
    static extern nint MatchContextCreate(nint context);

    [DllImport("pcre2-8", EntryPoint = "pcre2_jit_stack_create_8")]
    static extern nint JitStackCreate(nuint start, nuint max, nint context);

    [DllImport("pcre2-8", EntryPoint = "pcre2_jit_stack_assign_8")]
    static extern void JitStackAssign(nint context, nint callback, nint stack);

    struct Text
    {
        public byte* Data;
        public nuint Capacity, Size;

        public static Text Create(nuint capacity) =>
            new() { Data = (byte*)NativeMemory.Alloc(capacity), Capacity = capacity };

        public void Append(byte* source, nuint length)
        {
            if (Size + length > Capacity)
            {
                while (Size + length > Capacity)
                    Capacity *= 2;
                Data = (byte*)NativeMemory.Realloc(Data, Capacity);
            }
            NativeMemory.Copy(source, Data + Size, length);
            Size += length;
        }
    }

    sealed class Matcher
    {
        readonly nint _context = MatchContextCreate(0);
        readonly nint _data = MatchDataCreate(16, 0);

        public Matcher() => JitStackAssign(_context, 0, JitStackCreate(16384, 16384, 0));

        static nint Regex(string pattern)
        {
            var bytes = Encoding.ASCII.GetBytes(pattern);
            int error;
            nuint offset;
            fixed (byte* p = bytes)
            {
                nint code = Compile(p, (nuint)bytes.Length, 0, &error, &offset, 0);
                JitCompile(code, JitComplete);
                return code;
            }
        }

        public int Count(string pattern, Text source)
        {
            nint regex = Regex(pattern);
            nuint* match = Ovector(_data);
            nuint pos = 0;
            int count = 0;
            while (JitMatch(regex, source.Data, source.Size, pos, 0, _data, _context) >= 0)
            {
                count++;
                pos = match[1];
            }
            return count;
        }

        public void Replace(string pattern, ReadOnlySpan<byte> replacement, Text source, ref Text target)
        {
            nint regex = Regex(pattern);
            nuint* match = Ovector(_data);
            nuint pos = 0;
            fixed (byte* r = replacement)
            {
                while (JitMatch(regex, source.Data, source.Size, pos, 0, _data, _context) >= 0)
                {
                    target.Append(source.Data + pos, match[0] - pos);
                    target.Append(r, (nuint)replacement.Length);
                    pos = match[1];
                }
            }
            target.Append(source.Data + pos, source.Size - pos);
        }
    }

    static Text Read()
    {
        var stream = Console.OpenStandardInput();
        nuint capacity = 1 << 20;
        try
        {
            if (Console.IsInputRedirected && File.ResolveLinkTarget("/proc/self/fd/0", false) is { } target)
                capacity = (nuint)new FileInfo(target.FullName).Length + 16384;
        }
        catch (IOException)
        {
        }
        var input = Text.Create(capacity);
        for (;;)
        {
            if (input.Size == input.Capacity)
                input.Data = (byte*)NativeMemory.Realloc(input.Data, input.Capacity *= 2);
            int room = (int)Math.Min(input.Capacity - input.Size, 1 << 30);
            int got = stream.Read(new Span<byte>(input.Data + input.Size, room));
            if (got <= 0)
                return input;
            input.Size += (nuint)got;
        }
    }

    static void Main()
    {
        string[] counts =
        [
            "agggtaaa|tttaccct",
            "[cgt]gggtaaa|tttaccc[acg]",
            "a[act]ggtaaa|tttacc[agt]t",
            "ag[act]gtaaa|tttac[agt]ct",
            "agg[act]taaa|ttta[agt]cct",
            "aggg[acg]aaa|ttt[cgt]ccct",
            "agggt[cgt]aa|tt[acg]accct",
            "agggta[cgt]a|t[acg]taccct",
            "agggtaa[cgt]|[acg]ttaccct"
        ];
        (string, byte[])[] replacements =
        [
            ("tHa[Nt]", "<4>"u8.ToArray()),
            ("aND|caN|Ha[DS]|WaS", "<3>"u8.ToArray()),
            ("a[NSt]|BY", "<2>"u8.ToArray()),
            ("<[^>]*>", "|"u8.ToArray()),
            ("\\|[^|][^|]*\\|", "-"u8.ToArray())
        ];

        var input = Read();
        nuint inputSize = input.Size;
        var sequences = Text.Create(input.Capacity);
        new Matcher().Replace(">.*\\n|\\n", ""u8, input, ref sequences);
        NativeMemory.Free(input.Data);

        nuint replacedSize = 0;
        var replacer = new Thread(() =>
        {
            var matcher = new Matcher();
            var source = Text.Create(sequences.Capacity);
            var target = Text.Create(sequences.Capacity);
            source.Append(sequences.Data, sequences.Size);
            foreach (var (pattern, replacement) in replacements)
            {
                matcher.Replace(pattern, replacement, source, ref target);
                (source, target) = (target, source);
                target.Size = 0;
            }
            replacedSize = source.Size;
            NativeMemory.Free(source.Data);
            NativeMemory.Free(target.Data);
        });
        replacer.Start();

        var results = new int[counts.Length];
        int next = -1;
        var threads = new Thread[counts.Length];
        for (int t = 0; t < threads.Length; t++)
        {
            threads[t] = new Thread(() =>
            {
                var matcher = new Matcher();
                int i = Interlocked.Increment(ref next);
                results[i] = matcher.Count(counts[i], sequences);
            });
            threads[t].Start();
        }
        foreach (var thread in threads)
            thread.Join();
        replacer.Join();

        for (int i = 0; i < counts.Length; i++)
            Console.WriteLine($"{counts[i]} {results[i]}");
        Console.WriteLine($"\n{inputSize}\n{sequences.Size}\n{replacedSize}");
    }
}
