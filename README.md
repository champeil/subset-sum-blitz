# Subset Sum Blitz — exact 64-instance solver

![Subset Sum Blitz](docs/intro.png)

Reusable exact subset-sum solver in one Python file (standard library
only), built to the make.fun "Subset Sum Blitz: Exact 64-Instance
Solver, Least CPU" brief. Built and verified locally for reuse; not
submitted to make.fun (the bounty charges a $1.75 entry fee).

## I/O contract

Reads the batch from `/input/<id>.in`, writes answers to
`/output/<id>.out` (stdin/stdout fallback when `/input` is absent).
First integer is the instance count (64 in hidden tests); each instance
is `n target` followed by n integers of any sign. Output is one
`YES`/`NO` per instance, in order. The empty subset counts, so target
0 is always YES.

Brief bounds: 1..100 integers per instance, |value| <= 10^12,
|target| <= 10^14, and instances with more than 30 integers have
absolute values summing to at most 100,000.

## Algorithm

Dispatch by shape, exact in every path:

- Range and GCD early exits; a GCD > 1 also shrinks the instance.
- Narrow reachable-sum window: bitset DP in one Python big int
  (shift + OR per chunk), duplicates compressed by binary splitting,
  negative chunks first, periodic early exit. This covers the brief's
  n > 30 family (window <= 100,001) in well under a millisecond per
  instance. The bitset/MITM dispatch constant is fitted from measured
  crossover widths at n = 20..30.
- Large values (brief n <= 30): meet in the middle. Values are sorted
  by alignment with the target's sign and dealt alternately into
  halves; one half is enumerated into a set, the other level by level
  as target-minus-sum, each level checked against the set with a
  C-level disjointness test. Every level's sums are valid subset
  sums, so a YES usually exits before the enumeration finishes.
- Out-of-brief shapes (many large values): exact branch and bound
  with suffix-range pruning; correct but potentially slow.

## Verification (local, Python 3.12)

- Public examples ex1-brief / ex2-edges / p1-practice: byte-identical
  answers; grade-local score 100 (3/3).
- Differential tests vs brute force: 732 cases, 0 failures (small
  mixed-sign, duplicate-heavy, GCD shapes, n>30 window family,
  large-value MITM family, range edges).
- Benchmarks (interleaved old-vs-new best-of, process time, after the
  optimization round): p1-practice batch 99 -> 87 ms; synthetic worst
  brief batch 64 x n=30 huge values 475 -> 447 ms (cap 1.9 s);
  64 x n=100 window-10^5 ~10 ms (unchanged); intermediate widths
  (n=30, window ~1.5M) 90 -> 56 ms, and window ~15M 1402 -> 221 ms
  (the old dispatch sent those to the bitset; they belong to MITM).

## Limits

Exactness never depends on the brief bounds, but speed does: many
large values (say n=60 at 10^12) fall back to branch and bound and can
be slow. Within the brief, the worst batch measured is ~4x under the
time cap.
