// Optimierte Fassung: Knoten als uint-Indizes in einem wiederverwendeten Puffer
// je Thread statt GC-Objekten (wie die C-Fassung in c_opt/).
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

unsafe class BinaryTrees
{
    struct Node
    {
        public uint Left, Right;
    }

    const int MinDepth = 4;
    const MethodImplOptions Inline = MethodImplOptions.AggressiveInlining;

    // Die untersten drei Ebenen ohne Funktionsaufrufe. Knoten 0 ist die Wurzel,
    // daher bedeutet Left == 0 "Blatt".
    [MethodImpl(Inline)]
    static uint Create0(Node* nodes, ref uint len)
    {
        uint idx = len++;
        nodes[idx] = default;
        return idx;
    }

    [MethodImpl(Inline)]
    static uint Create1(Node* nodes, ref uint len, int depth)
    {
        uint idx = len++;
        Node n = default;
        if (depth > 0)
        {
            n.Left = Create0(nodes, ref len);
            n.Right = Create0(nodes, ref len);
        }
        nodes[idx] = n;
        return idx;
    }

    [MethodImpl(Inline)]
    static long Check1(Node* nodes, uint idx) => nodes[idx].Left != 0 ? 3 : 1;

    [MethodImpl(Inline)]
    static uint Create2(Node* nodes, ref uint len, int depth)
    {
        uint idx = len++;
        Node n = default;
        if (depth > 0)
        {
            n.Left = Create1(nodes, ref len, depth - 1);
            n.Right = Create1(nodes, ref len, depth - 1);
        }
        nodes[idx] = n;
        return idx;
    }

    [MethodImpl(Inline)]
    static long Check2(Node* nodes, uint idx)
    {
        Node n = nodes[idx];
        return n.Left != 0 ? Check1(nodes, n.Left) + Check1(nodes, n.Right) + 1 : 1;
    }

    [MethodImpl(Inline)]
    static uint Create3(Node* nodes, ref uint len, int depth)
    {
        uint idx = len++;
        Node n = default;
        if (depth > 0)
        {
            n.Left = Create2(nodes, ref len, depth - 1);
            n.Right = Create2(nodes, ref len, depth - 1);
        }
        nodes[idx] = n;
        return idx;
    }

    [MethodImpl(Inline)]
    static long Check3(Node* nodes, uint idx)
    {
        Node n = nodes[idx];
        return n.Left != 0 ? Check2(nodes, n.Left) + Check2(nodes, n.Right) + 1 : 1;
    }

    static uint CreateTree(Node* nodes, ref uint len, int depth)
    {
        if (depth <= 3)
            return Create3(nodes, ref len, depth);
        uint idx = len++;
        Node n;
        n.Left = CreateTree(nodes, ref len, depth - 1);
        n.Right = CreateTree(nodes, ref len, depth - 1);
        nodes[idx] = n;
        return idx;
    }

    static long Checksum(Node* nodes, uint idx, int depth)
    {
        if (depth <= 3)
            return Check3(nodes, idx);
        Node n = nodes[idx];
        return Checksum(nodes, n.Left, depth - 1) + Checksum(nodes, n.Right, depth - 1) + 1;
    }

    static Node* AllocTree(int depth) =>
        (Node*)NativeMemory.Alloc(((nuint)1 << (depth + 1)) - 1, (nuint)sizeof(Node));

    static long Run(int depth, long iterations)
    {
        long total = 0, next = 0, chunk = iterations / 256 + 1;
        var threads = new Thread[Environment.ProcessorCount];
        for (int t = 0; t < threads.Length; t++)
        {
            threads[t] = new Thread(() =>
            {
                Node* nodes = AllocTree(depth);
                long sum = 0, start;
                while ((start = Interlocked.Add(ref next, chunk) - chunk) < iterations)
                {
                    for (long i = start, end = Math.Min(start + chunk, iterations); i < end; i++)
                    {
                        uint used = 0;
                        CreateTree(nodes, ref used, depth);
                        sum += Checksum(nodes, 0, depth);
                    }
                }
                Interlocked.Add(ref total, sum);
                NativeMemory.Free(nodes);
            });
            threads[t].Start();
        }
        foreach (var thread in threads)
            thread.Join();
        return total;
    }

    static void Main(string[] args)
    {
        int n = args.Length > 0 ? int.Parse(args[0]) : 10;
        int maxDepth = Math.Max(MinDepth + 2, n);

        Node* stretch = AllocTree(maxDepth + 1);
        uint len = 0;
        CreateTree(stretch, ref len, maxDepth + 1);
        Console.WriteLine($"stretch tree of depth {maxDepth + 1}\t check: {Checksum(stretch, 0, maxDepth + 1)}");
        NativeMemory.Free(stretch);

        Node* longLived = AllocTree(maxDepth);
        len = 0;
        CreateTree(longLived, ref len, maxDepth);

        for (int depth = MinDepth; depth <= maxDepth; depth += 2)
        {
            long iterations = 1L << (maxDepth - depth + MinDepth);
            Console.WriteLine($"{iterations}\t trees of depth {depth}\t check: {Run(depth, iterations)}");
        }

        Console.WriteLine($"long lived tree of depth {maxDepth}\t check: {Checksum(longLived, 0, maxDepth)}");
        NativeMemory.Free(longLived);
    }
}
