# Exact Set Cover Benchmark (Python)

[![make.fun bounty](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/upinhuy/exact-set-cover-benchmark-20261224/rank.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/upinhuy/exact-set-cover-benchmark-20261224/reward.svg)](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

Entry for the [make.fun bounty](https://make.fun/bounty/u-luna-dev-exact-set-cover-benchmark-python-1efc1918): a program that finds the exact minimum number of subsets covering the universe for every set cover instance in a batch — as fast as possible.

## How it runs

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
```

The grader gives each test as a file: the program reads `/input/<id>.in` (or `MAKEFUN_INPUT_DIR`) and writes one plain-decimal answer per instance to `/output/<id>.out` (or `MAKEFUN_OUTPUT_DIR`), `-1` where no cover exists. With no input directory present it reads stdin and writes stdout, so the listing's local check works too:

```sh
python3 main.py < sample_in.txt | diff -u - sample_out.txt
```

## Method

Exact iterative-deepening depth-first search, built for CPU time:

- Preprocessing removes empty and duplicate subsets, dominated subsets, and repeatedly takes forced subsets (an element covered by exactly one subset must use it).
- A greedy cover gives the upper bound. The lower bound is the best of a packing bound (elements no two of which share a subset), a prefix-sum bound (the fewest largest subsets whose sizes add up to the elements left), and the ceil bound it subsumes.
- Elements are renumbered rarest first, so the branch element (the uncovered element with the fewest covering subsets) is the lowest set bit.
- Inside the search, a greedy packing bound is computed at deep nodes, candidates are tried largest-coverage first with dynamically dominated candidates dropped, and a transposition table remembers proven lower bounds so work is shared across deepening levels.

Standard library only, deterministic (two runs write identical bytes).

## Join make.fun

Play bounties with my referral link: https://make.fun/r/hv9zk8y5
