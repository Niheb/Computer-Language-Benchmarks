# Optimierte Fassung von binarytrees-python3-4.py
# Die Baeume werden vollstaendig als Tupel aufgebaut und mit check_tree durchlaufen.
# Gegenueber dem Original werden die vielen Baeume je Tiefe in groesseren Paketen
# an den Worker-Pool verteilt (weniger Pool-Aufrufe und bessere Lastverteilung).

import sys
import multiprocessing as mp


def make_tree(dd):
    if dd > 0:
        return (make_tree(dd - 1), make_tree(dd - 1))
    return (None, None)


def check_tree(node):
    l, r = node
    if l is None:
        return 1
    return 1 + check_tree(l) + check_tree(r)


def work(args):
    dd, count = args
    mk = make_tree
    ck = check_tree
    total = 0
    for _ in range(count):
        total += ck(mk(dd))
    return total


def main(n, min_depth=4):
    max_depth = max(min_depth + 2, n)
    stretch_depth = max_depth + 1
    workers = mp.cpu_count() or 1

    if workers > 1:
        pool = mp.Pool()
        map_func = pool.map
    else:
        pool = None
        map_func = map

    stretch_tree = make_tree(stretch_depth)
    print("stretch tree of depth {0}\t check: {1}".format(
        stretch_depth, check_tree(stretch_tree)))
    del stretch_tree

    long_lived_tree = make_tree(max_depth)

    mmd = max_depth + min_depth
    for dd in range(min_depth, stretch_depth, 2):
        ii = 1 << (mmd - dd)
        nchunks = min(ii, workers * 4)
        base, extra = divmod(ii, nchunks)
        tasks = [(dd, base + (1 if k < extra else 0))
                 for k in range(nchunks)]
        cs = sum(map_func(work, tasks))
        print("{0}\t trees of depth {1}\t check: {2}".format(ii, dd, cs))

    print("long lived tree of depth {0}\t check: {1}".format(
        max_depth, check_tree(long_lived_tree)))
    if pool is not None:
        pool.close()
        pool.join()


if __name__ == "__main__":
    main(int(sys.argv[1]))
