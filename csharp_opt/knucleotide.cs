// Optimierte Fassung: Ein paralleler Durchlauf über die rohe Eingabe zählt
// 1-/2-Mer-Häufigkeiten und die fünf Query-Folgen gleichzeitig
// (Prefix-State-Machine); die Eingabe wird nur einmal eingelesen.
using System.Text;

unsafe class KNucleotide
{
    const int MaxPrefix = 18;
    const uint K3GGT = 43;

    static readonly byte[] Target = [2, 2, 3, 0, 3, 3, 3, 3, 0, 0, 3, 3, 3, 0, 3, 0, 2, 3];
    static readonly byte[] BaseTable = new byte[256];

    class Result
    {
        public ulong[] C1 = new ulong[4];
        public ulong[] C2 = new ulong[16];
        public ulong[] Q = new ulong[5];
        public ulong Bases;
    }

    static void Scan(ReadOnlySpan<byte> raw, int seqStart, int start, int stop, Result w)
    {
        Span<byte> pre = stackalloc byte[MaxPrefix];
        int npre = 0;
        for (int p = start; p > seqStart && npre < MaxPrefix;)
        {
            byte c = BaseTable[raw[--p]];
            if (c < 4) pre[npre++] = c;
        }
        int progress = 0;
        uint k2 = 0, k3 = 0;
        ulong seen = 0;
        for (int j = npre - 1; j >= 0; j--)
        {
            byte c = pre[j];
            k2 = ((k2 << 2) | c) & 15u;
            seen++;
            if (progress != 0)
            {
                if (c == Target[progress])
                {
                    progress++;
                    if (progress == MaxPrefix) progress = 0;
                }
                else progress = 0;
            }
            k3 = ((k3 << 2) | c) & 63u;
            if (k3 == K3GGT) progress = 3;
        }
        for (int idx = start; idx < stop; idx++)
        {
            byte c = BaseTable[raw[idx]];
            if (c >= 4) continue;
            w.Bases++;
            w.C1[c]++;
            k2 = ((k2 << 2) | c) & 15u;
            seen++;
            if (seen >= 2) w.C2[k2]++;
            if (progress != 0)
            {
                if (c == Target[progress])
                {
                    progress++;
                    switch (progress)
                    {
                        case 4: w.Q[1]++; break;
                        case 6: w.Q[2]++; break;
                        case 12: w.Q[3]++; break;
                        case MaxPrefix: w.Q[4]++; progress = 0; break;
                    }
                }
                else progress = 0;
            }
            k3 = ((k3 << 2) | c) & 63u;
            if (k3 == K3GGT)
            {
                w.Q[0]++;
                progress = 3;
            }
        }
    }

    static string Frequencies(ReadOnlySpan<ulong> counts, ulong length, int k)
    {
        var entries = new List<(ulong Key, ulong Count)>();
        int maxkey = k == 1 ? 4 : 16;
        for (int key = 0; key < maxkey; key++)
            if (counts[key] != 0) entries.Add(((ulong)key, counts[key]));
        entries.Sort((a, b) => a.Count != b.Count ? b.Count.CompareTo(a.Count) : a.Key.CompareTo(b.Key));
        var text = new StringBuilder();
        Span<char> name = stackalloc char[k];
        foreach (var entry in entries)
        {
            ulong key = entry.Key;
            for (int j = k - 1; j >= 0; j--, key >>= 2)
                name[j] = "ACGT"[(int)(key & 3)];
            double percent = 100.0f * (float)entry.Count / (float)(length - (ulong)k + 1);
            text.Append(name).Append(' ').Append(percent.ToString("F3")).Append('\n');
        }
        return text.ToString();
    }

    static byte[] ReadAllStdin()
    {
        using var handle = new Microsoft.Win32.SafeHandles.SafeFileHandle((IntPtr)0, ownsHandle: false);
        using var file = new FileStream(handle, FileAccess.Read, 1 << 16, isAsync: false);
        if (file.CanSeek)
        {
            long len = file.Length;
            var raw = new byte[len];
            file.ReadExactly(raw);
            return raw;
        }
        var input = Console.OpenStandardInput();
        using var ms = new MemoryStream();
        var buf = new byte[1 << 20];
        int n;
        while ((n = input.Read(buf, 0, buf.Length)) > 0)
            ms.Write(buf, 0, n);
        return ms.ToArray();
    }

    static void Main()
    {
        for (int i = 0; i < 256; i++) BaseTable[i] = 4;
        BaseTable['A'] = BaseTable['a'] = 0;
        BaseTable['C'] = BaseTable['c'] = 1;
        BaseTable['G'] = BaseTable['g'] = 2;
        BaseTable['T'] = BaseTable['t'] = 3;

        byte[] raw = ReadAllStdin();
        int seqStart = 0;
        int hp = raw.AsSpan().IndexOf(">THREE"u8);
        if (hp >= 0)
        {
            int nl = raw.AsSpan(hp).IndexOf((byte)'\n');
            seqStart = nl >= 0 ? hp + nl + 1 : raw.Length;
        }
        int total = raw.Length - seqStart;
        int nthreads = Environment.ProcessorCount;
        if (nthreads < 1) nthreads = 1;
        if (total > 0 && total / 4096 + 1 < nthreads) nthreads = total / 4096 + 1;
        var results = new Result[nthreads];
        Parallel.For(0, nthreads, tid =>
        {
            var w = new Result();
            int start = seqStart + (int)((long)total * tid / nthreads);
            int stop = seqStart + (int)((long)total * (tid + 1) / nthreads);
            Scan(raw, seqStart, start, stop, w);
            results[tid] = w;
        });
        var c1 = new ulong[4];
        var c2 = new ulong[16];
        var q = new ulong[5];
        ulong bases = 0;
        foreach (var w in results)
        {
            for (int i = 0; i < 4; i++) c1[i] += w.C1[i];
            for (int i = 0; i < 16; i++) c2[i] += w.C2[i];
            for (int i = 0; i < 5; i++) q[i] += w.Q[i];
            bases += w.Bases;
        }
        string[] queries = ["GGT", "GGTA", "GGTATT", "GGTATTTTAATT", "GGTATTTTAATTTATAGT"];
        var output = new string[7];
        output[0] = Frequencies(c1, bases, 1);
        output[1] = Frequencies(c2, bases, 2);
        for (int i = 0; i < 5; i++) output[i + 2] = $"{q[i]}\t{queries[i]}";
        foreach (var text in output) Console.Write(text + "\n");
    }
}
