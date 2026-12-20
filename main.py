import os

# Futoshiki solver, tuned by benchmarking variants on the practice
# file and on generated minimal-clue puzzles:
#   * bitmask domains (bit v set = value v+1 still possible),
#   * queue-driven propagation: a singleton leaves its row/column,
#     and each inequality trims the smaller cell below the larger
#     cell's maximum and the larger cell above the smaller cell's
#     minimum, so bounds travel through empty cells and along
#     inequality chains,
#   * hidden singles, rescanning only rows/columns whose cells
#     changed since their last scan (dirty units),
#   * MRV branching, ties broken by inequality degree, values tried
#     largest first (both measured to cut the search tree).
# Naked pairs and a chain-bound precomputation were measured and
# dropped: the queue cascade already derives the chain bounds, and
# naked pairs cost more time than the nodes they save.

_cache = {}


def _tables(n):
    t = _cache.get(n)
    if t is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(ps))
        units = [tuple(r * n + c for c in range(n)) for r in range(n)]
        units += [tuple(r * n + c for r in range(n)) for c in range(n)]
        bitof = tuple(1 << i for i in range(n * n))
        # Row unit r and column unit n+c, as bits, for each cell.
        unitbits = tuple((1 << (i // n)) | (1 << (n + i % n))
                         for i in range(n * n))
        t = (tuple(peers), tuple(units), bitof, unitbits)
        _cache[n] = t
    return t


def _solve(n, k, nums, pos):
    """Solve one puzzle: grid at nums[pos:pos+n*n], then k
    inequalities. Returns (solved masks, next pos)."""
    m = n * n
    full = (1 << n) - 1
    peers, units, bitof, unitbits = _tables(n)
    masks = [(1 << (g - 1)) if g else full for g in nums[pos:pos + m]]
    pos += m
    greater = [[] for _ in range(m)]  # greater[a]: cells > a
    smaller = [[] for _ in range(m)]  # smaller[b]: cells < b
    for _ in range(k):
        a = nums[pos] * n + nums[pos + 1]
        b = nums[pos + 2] * n + nums[pos + 3]
        pos += 4
        greater[a].append(b)
        smaller[b].append(a)
    # Branching scan order: inequality degree descending (bucket
    # sort), so MRV ties go to the most constrained cell.
    degs = [len(greater[i]) + len(smaller[i]) for i in range(m)]
    buckets = [[] for _ in range(max(degs) + 1)]
    for i, d in enumerate(degs):
        buckets[d].append(i)
    order = [i for bucket in reversed(buckets) for i in bucket]
    all_units = (1 << (2 * n)) - 1

    def propagate(masks, pending, done, dirty,
                  peers=peers, units=units, bitof=bitof,
                  unitbits=unitbits, greater=greater, smaller=smaller,
                  full=full):
        """Queue propagation + dirty-unit hidden singles to a fixed
        point. Mutates masks; returns the done-singleton bitmask,
        or -1 on a contradiction."""
        while True:
            while pending:
                lsb = pending & -pending
                i = lsb.bit_length() - 1
                pending ^= lsb
                mi = masks[i]
                if not mi:
                    return -1
                if not mi & (mi - 1) and not done & lsb:
                    done |= lsb
                    keep = ~mi
                    for p in peers[i]:
                        pm = masks[p]
                        if pm & mi:
                            pm &= keep
                            if not pm:
                                return -1
                            masks[p] = pm
                            pending |= bitof[p]
                            dirty |= unitbits[p]
                g = greater[i]
                if g:
                    # Cells greater than i must exceed min(i).
                    keep = -((mi & -mi) << 1)
                    for j in g:
                        jm = masks[j]
                        nj = jm & keep
                        if nj != jm:
                            if not nj:
                                return -1
                            masks[j] = nj
                            pending |= bitof[j]
                            dirty |= unitbits[j]
                s = smaller[i]
                if s:
                    # Cells smaller than i must stay below max(i).
                    keep = (1 << (mi.bit_length() - 1)) - 1
                    for j in s:
                        jm = masks[j]
                        nj = jm & keep
                        if nj != jm:
                            if not nj:
                                return -1
                            masks[j] = nj
                            pending |= bitof[j]
                            dirty |= unitbits[j]
            scan = dirty
            dirty = 0
            while scan:
                lsb = scan & -scan
                unit = units[lsb.bit_length() - 1]
                scan ^= lsb
                once = 0
                twice = 0
                for i in unit:
                    mi = masks[i]
                    twice |= once & mi
                    once |= mi
                if once != full:
                    return -1
                hidden = once & ~twice
                while hidden:
                    bit = hidden & -hidden
                    hidden ^= bit
                    for i in unit:
                        if masks[i] & bit:
                            if masks[i] != bit:
                                masks[i] = bit
                                pending |= bitof[i]
                                dirty |= unitbits[i]
                            break
            if not pending:
                return done

    def search(masks, pending, done, dirty,
               order=order, bitof=bitof, unitbits=unitbits, n=n):
        done = propagate(masks, pending, done, dirty)
        if done < 0:
            return None
        best = -1
        best_cnt = n + 1
        for i in order:
            mi = masks[i]
            if mi & (mi - 1):
                cnt = mi.bit_count()
                if cnt < best_cnt:
                    best_cnt = cnt
                    best = i
                    if cnt == 2:
                        break
        if best < 0:
            return masks
        rest = masks[best]
        while rest:
            bit = 1 << (rest.bit_length() - 1)  # largest value first
            rest ^= bit
            child = masks[:]
            child[best] = bit
            got = search(child, bitof[best], done, unitbits[best])
            if got is not None:
                return got
        return None

    return search(masks, (1 << m) - 1, 0, all_units), pos


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        name = os.listdir(in_dir)[0]
        with open(in_dir + "/" + name, "rb") as f:
            data = f.read()
    except OSError:
        name = None
        data = os.read(0, 1 << 20)
    nums = list(map(int, data.split()))
    pos = 1
    out = bytearray()
    for _ in range(nums[0]):
        n = nums[pos]
        k = nums[pos + 1]
        masks, pos = _solve(n, k, nums, pos + 2)
        for r in range(n):
            base = r * n
            for c in range(n):
                if c:
                    out.append(32)
                out.append(48 + masks[base + c].bit_length())
            out.append(10)
    if name is None:
        os.write(1, out)
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        fd = os.open(out_dir + "/" + name.rsplit(".", 1)[0] + ".out",
                     os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
        os.write(fd, out)
        os.close(fd)
    os._exit(0)


main()
