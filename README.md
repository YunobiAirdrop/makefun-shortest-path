# Shortest Path Blitz exact solver: grouped Dijkstra + Dial buckets

[![Bounty](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![Rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/YunobiAirdrop/makefun-shortest-path/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![Reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/YunobiAirdrop/makefun-shortest-path/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Exact single-source shortest path solver for the [make.fun Shortest Path Blitz bounty](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6). Python 3.13, standard library only, no network.

## Contract

`main.py` reads the case from `/input/<id>.in` (the only file in `/input`;
`$MAKEFUN_INPUT_DIR` is honoured when the local process driver sets it) and
writes one exact integer answer per query to `/output/<id>.out` (or
`$MAKEFUN_OUTPUT_DIR`). Standard input is closed and standard output is not
read. Input is `N M Q`, then `M` lines `u v w` (directed edge, `0 <= w <=
10^12`), then `Q` lines `s t`; output is `Q` lines holding the exact minimum
total weight from `s` to `t`, or `-1` when unreachable (`s == t` is `0`).
Answers are exact integers (up to ~10^16) — no floats anywhere.

## Method

- **Bulk parse**: the whole file is read once and converted with one
  C-level `split` + `map(int, ...)`.
- **Group by source**: one Dijkstra per distinct source, stopping as soon
  as every target of that source is settled; repeated `(s, t)` pairs share
  one answer.
- **No per-source O(N) allocation**: distance arrays are reused across
  sources with a generation stamp, and targets are marked the same way, so
  settling a target is one list lookup.
- **Dial bucket fast path**: when the worst-case distance sweep is bounded
  (`2*(N-1) + heavy*max_w <= 100000`, which covers the 0/1/2 ties test
  with its 8 heavy shortcuts), a Dial search over `max_w + 1` circular
  buckets replaces the heap — measured ~2x faster on that shape. Every
  other graph uses a heap Dijkstra.
- **Fast exits**: `M == 0` answers everything directly; a source with no
  outgoing edges leaves its targets at `-1`; self-loops are dropped while
  building the adjacency (they can never improve a distance); parallel
  edges are kept and the heap settles the lightest first; weight-0 edges
  and zero cycles are handled exactly.
- Deterministic: two runs write byte-identical outputs.

## Local results

`grade-local` (process driver, Python 3.13.17): **100/100 — 4/4 cases pass**
(`ex1-brief`, `ex2-edges`, `ex3-single`, `p1-practice`, 25 points each).

Per-case wall time locally, interpreter start included (Python 3.13,
best of 5): ex1-brief 21 ms, ex2-edges 21 ms, ex3-single 20 ms,
p1-practice 129 ms (house reference: 0.38 s on the grader).

Synthetic hidden-shape tests (independent grouped-Dijkstra oracle, all
exact): chain 20k nodes, fan-out hub, 50,000 queries over 25 pairs,
0/1/2 ties, road grid, 291 sources, random sparse 15k, `M = 0`, 200 small
random fuzz cases, 300 Dial-only fuzz cases — all pass. Slowest
hidden-shape test locally: 50,000 repeated queries at ~0.19 s under
Python 3.12 (~0.18 s under Python 3.13), well inside the 1.65 s caps.
