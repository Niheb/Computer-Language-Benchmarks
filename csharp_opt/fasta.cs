// Optimierte Fassung: Die LCG (mod 139968) hat die volle Periode 139968.
// Die Zufallsfolgen werden einmal pro Periode erzeugt und als Zeilenblöcke
// (Breite 60) wiederholt ausgegeben; die ALU-Folge ebenso als Zyklusblock.
unsafe class Fasta
{
    const int IM = 139968, LineLen = 60;
    const uint IA = 3877, IC = 29573, Seed = 42;
    static readonly Stream Out = Console.OpenStandardOutput();

    static long Gcd(long a, long b)
    {
        while (b != 0) { long t = a % b; a = b; b = t; }
        return a;
    }

    static byte[] BuildHash(ReadOnlySpan<byte> symbols, ReadOnlySpan<float> probability)
    {
        var hash = new byte[IM];
        float sum = probability[0];
        int j = 0;
        for (int i = 0; i < IM; i++)
        {
            float r = (float)(1.0 * i / IM);
            if (r >= sum)
            {
                j++;
                if (j < probability.Length) sum += probability[j];
            }
            hash[i] = symbols[j];
        }
        return hash;
    }

    static byte[] GenPeriod(byte[] hash, uint startSeed)
    {
        var period = new byte[IM];
        ulong s = startSeed;
        for (int i = 0; i < IM; i++)
        {
            s = (s * IA + IC) % IM;
            period[i] = hash[(int)s];
        }
        return period;
    }

    static uint AdvanceSeed(uint seed, long steps)
    {
        ulong s = seed;
        for (long i = 0; i < steps % IM; i++)
            s = (s * IA + IC) % IM;
        return (uint)s;
    }

    static void WriteSequence(ReadOnlySpan<byte> period, long total)
    {
        long plen = period.Length;
        long clen = plen / Gcd(plen, LineLen) * LineLen;
        long lines = clen / LineLen;
        var block = new byte[lines * (LineLen + 1)];
        for (long l = 0; l < lines; l++)
        {
            int dst = (int)(l * (LineLen + 1));
            long b = l * LineLen;
            for (int j = 0; j < LineLen; j++)
                block[dst + j] = period[(int)((b + j) % plen)];
            block[dst + LineLen] = (byte)'\n';
        }
        long full = total / clen;
        for (long i = 0; i < full; i++)
            Out.Write(block, 0, block.Length);
        long rem = total % clen;
        long fullLines = rem / LineLen;
        long partial = rem % LineLen;
        if (fullLines > 0)
            Out.Write(block, 0, (int)(fullLines * (LineLen + 1)));
        if (partial > 0)
        {
            int off = (int)(fullLines * (LineLen + 1));
            Out.Write(block, off, (int)partial);
            Out.WriteByte((byte)'\n');
        }
    }

    static void Main(string[] args)
    {
        long n = args.Length > 0 ? long.Parse(args[0]) : 1000;

        var iubHash = BuildHash("acgtBDHKMNRSVWY"u8,
            [0.27f, 0.12f, 0.12f, 0.27f, 0.02f, 0.02f, 0.02f, 0.02f,
             0.02f, 0.02f, 0.02f, 0.02f, 0.02f, 0.02f, 0.02f]);
        var periodIub = GenPeriod(iubHash, Seed);
        uint seed2 = AdvanceSeed(Seed, n * 3);
        var homoHash = BuildHash("acgt"u8,
            [0.3029549426680f, 0.1979883004921f, 0.1975473066391f, 0.3015094502008f]);
        var periodHomo = GenPeriod(homoHash, seed2);

        ReadOnlySpan<byte> alu =
            "GGCCGGGCGCGGTGGCTCACGCCTGTAATCCCAGCACTTTGG"u8 +
            "GAGGCCGAGGCGGGCGGATCACCTGAGGTCAGGAGTTCGAGA"u8 +
            "CCAGCCTGGCCAACATGGTGAAACCCCGTCTCTACTAAAAAT"u8 +
            "ACAAAAATTAGCCGGGCGTGGTGGCGCGCGCCTGTAATCCCA"u8 +
            "GCTACTCGGGAGGCTGAGGCAGGAGAATCGCTTGAACCCGGG"u8 +
            "AGGCGGAGGTTGCAGTGAGCCGAGATCGCGCCACTGCACTCC"u8 +
            "AGCCTGGGCGACAGAGCGAGACTCCGTCTCAAAAA"u8;

        Out.Write(">ONE Homo sapiens alu\n"u8);
        WriteSequence(alu, n * 2);
        Out.Write(">TWO IUB ambiguity codes\n"u8);
        WriteSequence(periodIub, n * 3);
        Out.Write(">THREE Homo sapiens frequency\n"u8);
        WriteSequence(periodHomo, n * 5);
    }
}
