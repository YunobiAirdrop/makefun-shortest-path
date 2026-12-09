"""Shortest Path Blitz -- fastest exact Dijkstra solver.

Reads one case from $MAKEFUN_INPUT_DIR/<id>.in (default /input) and writes
one exact integer answer per query to $MAKEFUN_OUTPUT_DIR/<id>.out
(default /output). Standard input is never read; nothing is written to the
current working directory. Python 3.13, standard library only, no network.

Method
------
* Whole-file bulk parse (one bytes.split + C-level int conversion).
* Queries grouped by source; one Dijkstra per distinct source, stopping as
  soon as every target of that source is settled. Repeated (s, t) pairs are
  answered from a single run.
* Distance arrays are reused across sources with a generation stamp, so a
  source costs no O(N) allocation (matters for the 458-source edge test).
  Targets are marked the same way, so settling a target is one list
  lookup, not a dict lookup per heap pop.
* When every kept edge weighs 0, 1 or 2 (plus a few heavier shortcuts),
  a Dial bucket search (max_w + 1 circular buckets, distances queued
  always within [cur, cur + max_w]) replaces the heap -- measured ~2x
  faster on the 0/1/2 ties shape, and the heap path is used for every
  other graph. The Dial gate bounds the worst-case distance sweep so it
  can never be slower than the heap on a heavy-weight graph.
* Self-loops are dropped while building the adjacency (they can never
  improve a distance); parallel edges are kept and the heap settles the
  lightest first. Weight-0 edges are first-class citizens.
* Fast exits: M == 0 answers everything directly; a source with no outgoing
  edges leaves its targets at -1; s == t is 0 without any search.
* All weights are exact Python ints -- no floats anywhere.
"""

import os
from heapq import heappop, heappush


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

    in_name = None
    for name in os.listdir(in_dir):
        if name.endswith(".in"):
            in_name = name
            break
    with open(os.path.join(in_dir, in_name), "rb") as f:
        data = f.read()

    nums = list(map(int, data.split()))
    n = nums[0]
    m = nums[1]
    q = nums[2]

    # Answers default to -1 (unreachable); s == t is filled with 0 below.
    ans = [-1] * q

    # Flat adjacency: adj[u] is a list of (v, w) tuples. Self-loops can
    # never improve a distance, so they are dropped here. max_w and heavy
    # (kept edges with w > 2) decide the search: a Dial bucket search is
    # used when its worst-case distance sweep is bounded (see below).
    adj = [[] for _ in range(n)]
    max_w = 0
    heavy = 0
    idx = 3
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        if u != v:
            adj[u].append((v, w))
            if w > max_w:
                max_w = w
            if w > 2:
                heavy += 1

    # Group queries by source; within a source, by target (repeats share
    # one answer). Queries with s == t are answered immediately.
    by_src = {}
    for qi in range(q):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        if s == t:
            ans[qi] = 0
        else:
            tgt = by_src.get(s)
            if tgt is None:
                by_src[s] = {t: [qi]}
            else:
                lst = tgt.get(t)
                if lst is None:
                    tgt[t] = [qi]
                else:
                    lst.append(qi)

    if m and by_src:
        dist = [0] * n
        seen = [0] * n
        mark = [0] * n
        gen = 0
        # Dial is exact and ~2x faster than the heap here, but only when
        # its distance sweep stays short: a shortest path uses at most
        # n - 1 edges, of which at most `heavy` can be heavy, so the
        # largest distance it can ever settle is 2*(n-1) + heavy*max_w.
        # (The ties test carries 8 shortcuts up to 64 over a 0/1/2 base,
        # so a plain max_w <= 2 gate would miss it.)
        use_dial = max_w <= 1000 and 2 * (n - 1) + heavy * max_w <= 100000
        if use_dial:
            # Dial bucket search: every distance queued lies within
            # [cur, cur + max_w], so max_w + 1 circular buckets suffice;
            # the lists are used as stacks, order inside a bucket is
            # irrelevant. Stale entries (a node re-queued at a shorter
            # distance) are skipped by the dist[u] != cur check; a bucket
            # is always emptied before cur moves past its distance, so no
            # stale entry can collide with a later distance sharing the
            # bucket.
            nb = max_w + 1
            for s, targets in by_src.items():
                if not adj[s]:
                    continue
                gen += 1
                for t in targets:
                    mark[t] = gen
                dist[s] = 0
                seen[s] = gen
                buckets = [[] for _ in range(nb)]
                buckets[0].append(s)
                cur = 0
                queued = 1
                remaining = len(targets)
                while queued and remaining:
                    b = buckets[cur % nb]
                    if not b:
                        cur += 1
                        continue
                    u = b.pop()
                    queued -= 1
                    if dist[u] != cur:
                        continue
                    if mark[u] == gen:
                        for qi in targets[u]:
                            ans[qi] = cur
                        remaining -= 1
                        if not remaining:
                            break
                    for v, w in adj[u]:
                        nd = cur + w
                        if seen[v] != gen or nd < dist[v]:
                            seen[v] = gen
                            dist[v] = nd
                            buckets[nd % nb].append(v)
                            queued += 1
        else:
            push = heappush
            pop = heappop
            for s, targets in by_src.items():
                if not adj[s]:
                    continue
                gen += 1
                for t in targets:
                    mark[t] = gen
                dist[s] = 0
                seen[s] = gen
                heap = [(0, s)]
                remaining = len(targets)
                while heap and remaining:
                    d, u = pop(heap)
                    if d != dist[u]:
                        continue
                    if mark[u] == gen:
                        for qi in targets[u]:
                            ans[qi] = d
                        remaining -= 1
                        if not remaining:
                            break
                    for v, w in adj[u]:
                        nd = d + w
                        if seen[v] != gen or nd < dist[v]:
                            seen[v] = gen
                            dist[v] = nd
                            push(heap, (nd, v))

    os.makedirs(out_dir, exist_ok=True)
    out_name = in_name[:-3] + ".out"
    with open(os.path.join(out_dir, out_name), "wb") as f:
        f.write("\n".join(map(str, ans)).encode())
        f.write(b"\n")


main()
