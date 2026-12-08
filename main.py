#!/usr/bin/env python3
"""0/1 knapsack solver for the make.fun "0/1 Knapsack Blitz" bounty.

Reads the batch of cases from /input/<id>.in (the only file in /input;
stdin is closed) and writes one maximum total value per case to
/output/<id>.out.

Per case the solver picks, case by case, the exact method that is fast
under a bound the case meets (every case meets at least one of them):

  * every usable item fits            -> sum of values
  * n * W <= 2,000,000                 -> DP over capacities
  * n * (usable total value) <= 2e6    -> DP over values (min weight)
  * n <= 30                            -> meet in the middle
  * otherwise                          -> dominance-pruned Pareto frontier

Usable means weight <= W; zero-value items never change the answer and
are dropped up front.  All methods are exact and deterministic: two runs
produce byte-identical output.

Speed notes (the score is least CPU time among passers):
  * both DPs use list-comprehension inner loops (benchmarked ~2x faster
    than map() and than explicit reverse loops on this machine);
  * the value DP only touches values reachable so far (running total);
  * the capacity DP groups items by weight when weights repeat a lot
    (many items, small W): within a group of equal weight the best j
    items are the j largest values, so one group costs min(k, W//w)
    passes instead of k -- e.g. N=20000, W=60 runs ~10x faster.
"""

import os
from bisect import bisect_right
from collections import defaultdict

INF = 1 << 62
LIMIT = 2000000


def _dp_capacity_plain(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        old = dp[:W - w + 1]
        dp[w:] = [a if a >= b + v else b + v for a, b in zip(dp[w:], old)]
    return dp[W]


def _dp_capacity_grouped(items, W):
    # Group by weight.  Within a group the best j items are the j
    # largest values (equal weights), so prefix sums give the profit
    # of taking j of them; one pass per j over a snapshot of the
    # pre-group dp keeps every item usable at most once.
    groups = defaultdict(list)
    for w, v in items:
        groups[w].append(v)
    dp = [0] * (W + 1)
    for w, vals in groups.items():
        vals.sort(reverse=True)
        pref = [0]
        s = 0
        for x in vals:
            s += x
            pref.append(s)
        kmax = min(len(vals), W // w)
        new = dp[:]
        for j in range(1, kmax + 1):
            pj = pref[j]
            off = j * w
            old = dp[:W - off + 1]
            new[off:] = [a if a >= b + pj else b + pj
                         for a, b in zip(new[off:], old)]
        dp = new
    return dp[W]


def dp_capacity(items, W):
    """Max value with weight <= W.  Cost ~ n * W cell updates."""
    n = len(items)
    if n >= 100:
        distinct = len({w for w, _ in items})
        if n > 4 * distinct:
            return _dp_capacity_grouped(items, W)
    return _dp_capacity_plain(items, W)


def dp_value(items, W, total_v):
    """Min weight achieving each value; answer is the largest value
    whose min weight fits in W.  Cost ~ n * total_v cell updates.
    Only values up to the running total are reachable so far, so each
    pass touches a prefix of the table."""
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    cur = 0
    for w, v in items:
        hi = cur + v
        old = dp[:cur + 1]
        dp[v:hi + 1] = [a if a <= b + w else b + w
                        for a, b in zip(dp[v:hi + 1], old)]
        cur = hi
    for s in range(total_v, -1, -1):
        if dp[s] <= W:
            return s
    return 0


def meet_in_middle(items, W):
    """Split into halves, enumerate subset sums, prune the right half
    to a Pareto frontier (weights increasing, values increasing) and
    bisect for the best complement of each left subset."""
    n = len(items)
    half = n // 2
    left = items[:half]
    right = items[half:]

    sums_l = [(0, 0)]
    for w, v in left:
        sums_l += [(sw + w, sv + v) for sw, sv in sums_l]
    sums_r = [(0, 0)]
    for w, v in right:
        sums_r += [(sw + w, sv + v) for sw, sv in sums_r]

    sums_r.sort()
    rw = []
    rv = []
    best = -1
    for w, v in sums_r:
        if w > W:
            break  # sorted by weight: nothing later fits either
        if v > best:
            best = v
            rw.append(w)
            rv.append(v)

    ans = 0
    for w, v in sums_l:
        if w > W:
            continue
        i = bisect_right(rw, W - w) - 1
        if i >= 0:
            t = v + rv[i]
            if t > ans:
                ans = t
    return ans


def pareto(items, W):
    """Dominance-pruned frontier DP.  Safety net for cases meeting none
    of the four bounds (the brief guarantees none exist); kept exact
    and deterministic."""
    frontier = [(0, 0)]
    for w, v in items:
        cand = [(fw + w, fv + v) for fw, fv in frontier if fw + w <= W]
        if not cand:
            continue
        merged = sorted(frontier + cand)
        newf = []
        best = -1
        for fw, fv in merged:
            if fv > best:
                best = fv
                newf.append((fw, fv))
        frontier = newf
    return frontier[-1][1]


def solve_case(items, W, total_w, total_v):
    n = len(items)
    if n == 0:
        return 0
    if total_w <= W:
        return total_v

    cap_cost = n * W if W <= LIMIT and n * W <= LIMIT else None
    val_cost = n * total_v if n * total_v <= LIMIT else None
    # MITM enumerates ~2^(n/2) subsets per half plus a sort; weight it
    # ~4x a plain cell update when comparing costs.
    mitm_cost = None
    if n <= 34:
        mitm_cost = 4 * ((1 << (n // 2)) + (1 << (n - n // 2)))

    cands = []
    if cap_cost is not None:
        cands.append((cap_cost, 0))
    if val_cost is not None:
        cands.append((val_cost, 1))
    if mitm_cost is not None:
        cands.append((mitm_cost, 2))
    if cands:
        _, which = min(cands)
        if which == 0:
            return dp_capacity(items, W)
        if which == 1:
            return dp_value(items, W, total_v)
        return meet_in_middle(items, W)
    return pareto(items, W)


def main():
    # The server mounts the case at /input and /output; the local
    # process driver instead passes their stand-ins as environment
    # variables (MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR).
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = os.listdir(in_dir)
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        data = f.read()
    nums = list(map(int, data.split()))

    pos = 0
    t = nums[0]
    pos = 1
    out = []
    append = out.append
    for _ in range(t):
        n_in = nums[pos]
        w_cap = nums[pos + 1]
        pos += 2
        items = []
        total_w = 0
        total_v = 0
        ap = items.append
        for _ in range(n_in):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if w <= w_cap and v:
                ap((w, v))
                total_w += w
                total_v += v
        append(str(solve_case(items, w_cap, total_w, total_v)))

    if name.endswith(".in"):
        out_name = name[:-3] + ".out"
    else:
        out_name = name + ".out"
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, out_name)
    with open(out_path, "w", encoding="ascii") as f:
        f.write("\n".join(out))
        f.write("\n")
    os.chmod(out_path, 0o644)


if __name__ == "__main__":
    main()
