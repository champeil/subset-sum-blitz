#!/usr/bin/env python3
"""Exact subset-sum batch solver (make.fun "Subset Sum Blitz" brief).

Reads a batch from /input/<id>.in and writes YES/NO answers to
/output/<id>.out (falls back to stdin/stdout when /input is absent, for
local reuse). Input: first integer is the instance count; each instance
is `n target` followed by n integers (any sign). Output: one YES/NO per
instance, in order. The empty subset counts, so target 0 is always YES.

Built locally for reuse; not submitted to make.fun.

Dispatch by shape, exact in all paths:
  * trivial/range/GCD early exits (GCD also shrinks the instance),
  * bitset DP in one Python big int when the reachable-sum window
    (sum of positives - sum of negatives) is narrow enough -- the brief
    guarantees this for n > 30 (window <= 100001) -- with duplicate
    compression by binary splitting, negative chunks first (keeps the
    int narrow longer) and periodic early exit,
  * meet-in-the-middle for large values (brief: n <= 30): sort by
    alignment with the target's sign and deal alternately into halves
    (a planted subset then tends to complete early), enumerate one
    half into a set, and enumerate the other half level by level as
    target-minus-sum, checking each level against the set with
    C-level disjointness -- every level's sums are valid subset sums,
    so a YES can exit before the enumeration finishes,
  * branch-and-bound fallback for out-of-brief shapes (many large
    values), exact but potentially slow.
"""

import os
import sys
from math import gcd


def _bitset(vals, target, neg, pos):
    """Reachable-sums bitset; bit i set <=> sum neg+i reachable."""
    bits = 1 << (-neg)
    tbit = 1 << (target - neg)
    # Compress duplicates by binary splitting: c copies of v become
    # chunks v, 2v, 4v, ... (bounded-knapsack style), far fewer shifts
    # when values repeat. No mask needed: every chunk-subset sum lies
    # in [neg, pos], so bits never leave the window. Negative chunks
    # first keeps the int narrower for longer (measured).
    counts = {}
    for v in vals:
        counts[v] = counts.get(v, 0) + 1
    chunks = []
    for v, c in counts.items():
        k = 1
        while c:
            take = k if k < c else c
            chunks.append(v * take)
            c -= take
            k <<= 1
    chunks.sort(key=lambda v: (v > 0, abs(v)))
    check = 0
    for v in chunks:
        if v > 0:
            bits |= bits << v
        else:
            bits |= bits >> (-v)
        check += 1
        if check == 8:
            check = 0
            if bits & tbit:
                return True
    return bool(bits & tbit)


def _mitm(vals, target):
    """Meet in the middle, level-checked for early YES exit."""
    # Deal alternately after sorting by alignment with the target:
    # large same-sign values (likely in a planted subset) land early
    # in both halves, so the matching subset tends to complete in an
    # early level of the second enumeration.
    if target >= 0:
        order = sorted(vals, reverse=True)
    else:
        order = sorted(vals)
    sums = [0]
    for v in order[1::2]:
        sums += [s + v for s in sums]
    left = set(sums)
    if target in left:
        return True
    isdisjoint = left.isdisjoint
    sums = [target]
    for v in order[::2]:
        new = [s - v for s in sums]
        if not isdisjoint(new):
            return True
        sums += new
    return False


def _bnb(vals, target):
    """Exact branch and bound (out-of-brief fallback)."""
    vals = sorted(vals, key=abs, reverse=True)
    n = len(vals)
    suf_pos = [0] * (n + 1)
    suf_neg = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        v = vals[i]
        suf_pos[i] = suf_pos[i + 1] + (v if v > 0 else 0)
        suf_neg[i] = suf_neg[i + 1] + (v if v < 0 else 0)
    stack = [(0, 0)]
    while stack:
        i, s = stack.pop()
        if s == target:
            return True
        if i == n or s + suf_pos[i] < target or s + suf_neg[i] > target:
            continue
        stack.append((i + 1, s))
        stack.append((i + 1, s + vals[i]))
    return False


def solve_one(vals, target):
    if target == 0:
        return True
    vals = [v for v in vals if v]
    if not vals:
        return False
    neg = 0
    pos = 0
    g = 0
    for v in vals:
        if v > 0:
            pos += v
        else:
            neg += v
        g = gcd(g, v)
    if target < neg or target > pos:
        return False
    if g > 1:
        if target % g:
            return False
        vals = [v // g for v in vals]
        target //= g
        neg //= g
        pos //= g
    n = len(vals)
    width = pos - neg
    # Bitset cost ~ n shifts over width/wordsize words; MITM cost
    # ~ 2^(n/2) enumerated sums. Pick the cheaper estimate (constant
    # fitted by crossover measurements at n = 20..30); the width cap
    # keeps the big int below ~2.5 MB.
    if width <= 20_000_000 and (n > 34 or n * width < (1 << (n // 2)) * 4500):
        return _bitset(vals, target, neg, pos)
    if n <= 40:
        return _mitm(vals, target)
    return _bnb(vals, target)


def solve_batch(data):
    toks = list(map(int, data.split()))
    if not toks:
        return []
    count = toks[0]
    i = 1
    out = []
    for _ in range(count):
        n = toks[i]
        target = toks[i + 1]
        i += 2
        vals = toks[i:i + n]
        i += n
        out.append("YES" if solve_one(vals, target) else "NO")
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    if os.path.isdir(in_dir):
        files = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        if files:
            name = files[0]
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        answers = solve_batch(data)
        os.makedirs(out_dir, exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w") as fh:
            fh.write("\n".join(answers) + "\n")
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.write("\n".join(solve_batch(data)) + "\n")


if __name__ == "__main__":
    main()
