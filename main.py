"""Exact minimum set cover solver (make.fun: Exact Set Cover Benchmark).

Reads one batch from /input/<id>.in (or MAKEFUN_INPUT_DIR) and writes one
plain-decimal answer per instance to /output/<id>.out (or MAKEFUN_OUTPUT_DIR).
With no input directory present it reads stdin and writes stdout, so the
listing's local check still works.

Method: exact iterative-deepening depth-first search.
- Preprocessing removes empty and duplicate subsets, dominated subsets (a
  subset of another can never be needed when the other is available) and
  repeatedly takes forced subsets (an element covered by exactly one subset
  must use it).
- A greedy cover gives the upper bound.  The lower bound is the best of a
  packing bound (elements no two of which share a subset), a prefix-sum
  bound (the fewest largest subsets whose sizes add up to the elements left)
  and the ceil(uncovered / largest subset) bound it subsumes.
- Elements are renumbered rarest first, so the branch element (the uncovered
  element with the fewest covering subsets) is simply the lowest set bit.
- Inside the search, a greedy packing bound is computed at deep nodes, the
  branch element's candidates are tried largest-coverage first with
  dynamically dominated candidates dropped, and a transposition table
  remembers proven lower bounds for visited states, so work is shared across
  deepening levels.
Deterministic: no randomness, no time use.  Standard library only.
"""

import os
import sys

sys.setrecursionlimit(10000)


def _bits(mask):
    """Yield the element indices set in mask."""
    while mask:
        b = mask & -mask
        yield b.bit_length() - 1
        mask ^= b


def _greedy(rem, masks):
    """Greedy cover count of rem (0 when rem is empty, -1 if uncoverable)."""
    count = 0
    while rem:
        best = 0
        best_cov = 0
        for m in masks:
            c = (m & rem).bit_count()
            if c > best_cov:
                best_cov = c
                best = m
        if best_cov == 0:
            return -1
        rem &= ~best
        count += 1
    return count


def _packing_bound(rem, co, order):
    """Lower bound: greedily pick uncovered elements no two of which share
    a subset (co[e] = union of all subsets holding e), rarest first."""
    blocked = 0
    count = 0
    for e in order:
        if (rem >> e) & 1 and not (blocked >> e) & 1:
            count += 1
            blocked |= co[e]
    return count


def solve_instance(u, raw):
    """Minimum number of subsets covering {0..u-1}, or -1."""
    full = (1 << u) - 1
    masks = list({m for m in raw if m})
    if not masks:
        return -1
    union = 0
    for m in masks:
        union |= m
    if union != full:
        return -1

    # Forced-subset reduction with dominance pruning, to a fixpoint.
    taken = 0
    rem = full
    while True:
        if rem == 0:
            return taken
        seen = set()
        cur = []
        for m in masks:
            r = m & rem
            if r and r not in seen:
                seen.add(r)
                cur.append(r)
        if not cur:
            return -1
        cur.sort(key=int.bit_count, reverse=True)
        kept = []
        for m in cur:
            dominated = False
            for k in kept:
                if m | k == k:
                    dominated = True
                    break
            if not dominated:
                kept.append(m)
        masks = kept
        cover_count = [0] * u
        owner = [0] * u
        for m in masks:
            for e in _bits(m):
                cover_count[e] += 1
                owner[e] = m
        forced = 0
        for e in _bits(rem):
            if cover_count[e] == 0:
                return -1
            if cover_count[e] == 1:
                forced = owner[e]
                break
        if not forced:
            break
        taken += 1
        rem &= ~forced

    if rem == 0:
        return taken
    if any(m == rem for m in masks):
        return taken + 1

    # Element -> subsets covering it; co-occurrence masks; rarity order.
    subcnt = [0] * u
    co = [0] * u
    for m in masks:
        for e in _bits(m):
            subcnt[e] += 1
            co[e] |= m
    order = sorted(range(u), key=lambda e: subcnt[e])

    # Prefix-sum bound table: bnd[need] = fewest largest subsets whose
    # sizes add up to need (a lower bound on the subsets still needed).
    sizes = sorted((m.bit_count() for m in masks), reverse=True)
    pref = [0]
    for s in sizes:
        pref.append(pref[-1] + s)
    need_max = rem.bit_count()
    bnd = [0] * (need_max + 1)
    for need in range(1, need_max + 1):
        t = 0
        while t < len(pref) and pref[t] < need:
            t += 1
        bnd[need] = t

    ub_rel = _greedy(rem, masks)
    if ub_rel < 0:
        return -1
    lb = max(
        (need_max + sizes[0] - 1) // sizes[0],
        _packing_bound(rem, co, order),
        bnd[need_max],
    )
    if lb >= ub_rel:
        return taken + ub_rel

    # Renumber elements rarest first, so the branch element is the lowest
    # set bit of the remaining mask.
    perm = [0] * u
    for new, old in enumerate(order):
        perm[old] = new

    def remap(m):
        out = 0
        while m:
            b = m & -m
            out |= 1 << perm[b.bit_length() - 1]
            m ^= b
        return out

    masks = [remap(m) for m in masks]
    rem = remap(rem)
    co = [0] * u
    for m in masks:
        for e in _bits(m):
            co[e] |= m
    cand = [[] for _ in range(u)]
    for i, m in enumerate(masks):
        for e in _bits(m):
            cand[e].append(i)

    # Proven lower bounds on the minimum cover of a remaining set.
    lb_cache = {}

    def dfs(r, k):
        if r == 0:
            return True
        if k == 0:
            return False
        known = lb_cache.get(r, 0)
        if known > k:
            return False
        need = r.bit_count()
        bn = bnd[need]
        if bn > k:
            if bn > known:
                lb_cache[r] = bn
            return False
        if k <= 5:
            cnt = 0
            cc = r
            while cc:
                b = cc & -cc
                cnt += 1
                if cnt > k:
                    if cnt > known:
                        lb_cache[r] = cnt
                    return False
                cc &= ~co[b.bit_length() - 1]
        branch_e = (r & -r).bit_length() - 1
        covs = []
        for i in cand[branch_e]:
            cov = masks[i] & r
            if cov:
                covs.append((cov.bit_count(), -i, cov, masks[i]))
        covs.sort(reverse=True)
        keep_cov = []
        keep_m = []
        for cbc, ni, cov, m in covs:
            dominated = False
            for kc in keep_cov:
                if cov | kc == kc:
                    dominated = True
                    break
            if not dominated:
                keep_cov.append(cov)
                keep_m.append(m)
        for m in keep_m:
            if dfs(r & ~m, k - 1):
                return True
        if k + 1 > known:
            lb_cache[r] = k + 1
        return False

    for k in range(lb, ub_rel):
        if dfs(rem, k):
            return taken + k
    return taken + ub_rel


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if os.path.isdir(in_dir):
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
        if not names:
            return
        name = sorted(names)[0]
        case_id = name[:-3]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        out_path = os.path.join(out_dir, case_id + ".out")
        os.makedirs(out_dir, exist_ok=True)
    else:
        data = sys.stdin.buffer.read()
        out_path = None

    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        u = nums[pos]
        m = nums[pos + 1]
        pos += 2
        raw = []
        for _ in range(m):
            k = nums[pos]
            pos += 1
            mask = 0
            for _ in range(k):
                mask |= 1 << nums[pos]
                pos += 1
            raw.append(mask)
        answers.append(str(solve_instance(u, raw)))

    out = ("\n".join(answers) + "\n").encode()
    if out_path is None:
        sys.stdout.buffer.write(out)
    else:
        with open(out_path, "wb") as f:
            f.write(out)


if __name__ == "__main__":
    main()
