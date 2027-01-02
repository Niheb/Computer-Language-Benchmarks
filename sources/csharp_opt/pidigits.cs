// Optimierte Fassung: dasselbe Verfahren wie das Original, GMP-Aufrufe ohne
// GC-Übergang ([SuppressGCTransition]) und Ausgabe als Bytes.
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

[StructLayout(LayoutKind.Sequential)]
struct Mpz
{
    int _alloc, _size;
    nint _limbs;
}

static unsafe partial class Gmp
{
    [LibraryImport("gmp", EntryPoint = "__gmpz_init_set_ui"), SuppressGCTransition]
    public static partial void InitSet(Mpz* x, nuint value);

    [LibraryImport("gmp", EntryPoint = "__gmpz_add"), SuppressGCTransition]
    public static partial void Add(Mpz* sum, Mpz* a, Mpz* b);

    [LibraryImport("gmp", EntryPoint = "__gmpz_addmul_ui"), SuppressGCTransition]
    public static partial void AddMul(Mpz* sum, Mpz* a, nuint b);

    [LibraryImport("gmp", EntryPoint = "__gmpz_submul_ui"), SuppressGCTransition]
    public static partial void SubMul(Mpz* difference, Mpz* a, nuint b);

    [LibraryImport("gmp", EntryPoint = "__gmpz_mul_ui"), SuppressGCTransition]
    public static partial void Mul(Mpz* product, Mpz* a, nuint b);

    [LibraryImport("gmp", EntryPoint = "__gmpz_tdiv_q"), SuppressGCTransition]
    public static partial void Div(Mpz* quotient, Mpz* dividend, Mpz* divisor);

    [LibraryImport("gmp", EntryPoint = "__gmpz_cmp"), SuppressGCTransition]
    public static partial int Compare(Mpz* a, Mpz* b);

    [LibraryImport("gmp", EntryPoint = "__gmpz_get_ui"), SuppressGCTransition]
    public static partial nuint Get(Mpz* x);
}

unsafe class PiDigits
{
    static nuint Extract(uint nth, Mpz* t1, Mpz* t2, Mpz* num, Mpz* acc, Mpz* den)
    {
        Gmp.Mul(t1, num, nth);
        Gmp.Add(t2, t1, acc);
        Gmp.Div(t1, t2, den);
        return Gmp.Get(t1);
    }

    static void Main(string[] args)
    {
        int n = int.Parse(args[0]);
        Mpz t1, t2, acc, den, num;
        Gmp.InitSet(&t1, 0);
        Gmp.InitSet(&t2, 0);
        Gmp.InitSet(&acc, 0);
        Gmp.InitSet(&den, 1);
        Gmp.InitSet(&num, 1);

        using var output = Console.OpenStandardOutput();
        Span<byte> line = stackalloc byte[32];
        var text = new MemoryStream();
        nuint digit;
        for (uint i = 0, k = 0; i < n;)
        {
            do
            {
                do
                {
                    k++;
                    uint k2 = k * 2 + 1;
                    Gmp.AddMul(&acc, &num, 2);
                    Gmp.Mul(&acc, &acc, k2);
                    Gmp.Mul(&den, &den, k2);
                    Gmp.Mul(&num, &num, k);
                } while (Gmp.Compare(&num, &acc) > 0);
                digit = Extract(3, &t1, &t2, &num, &acc, &den);
            } while (digit != Extract(4, &t1, &t2, &num, &acc, &den));

            text.WriteByte((byte)('0' + digit));
            if (++i % 10 == 0 || i == n)
            {
                for (uint pad = i; pad % 10 != 0; pad++)
                    text.WriteByte((byte)' ');
                text.Write("\t:"u8);
                i.TryFormat(line, out int written);
                text.Write(line[..written]);
                text.WriteByte((byte)'\n');
            }

            Gmp.SubMul(&acc, &den, digit);
            Gmp.Mul(&acc, &acc, 10);
            Gmp.Mul(&num, &num, 10);
        }
        output.Write(text.GetBuffer(), 0, (int)text.Length);
    }
}
