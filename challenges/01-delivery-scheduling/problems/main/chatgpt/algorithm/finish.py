"""Assignment and moving-boundary MILPs for ESA Delivery Scheduling.

All public station, opportunity, and asteroid numbers are one-based. Times
passed to this module are integer millidays. The caller owns official scoring.
"""

from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path

import highspy
import numpy as np


@lru_cache(maxsize=1)
def _load():
    path = Path(__file__).parent / "data/spoc/scheduling/candidates.txt"
    data = json.loads(path.read_text())
    # The published get_bounds() caps opportunity numbers at 7.
    rows = [
        (int(a), int(s), k, round(t * 1000), x, y, z)
        for a, stations in data.items()
        for s, opps in stations.items()
        for k, (t, x, y, z) in enumerate(opps[:7], 1)
    ]
    arr = np.array(rows)
    return rows, arr[:, 1].astype(int), arr[:, 3].astype(int)


def _problem(order, cuts, flexible):
    """Build an assignment matrix with a continuous minimum-mass column."""
    if sorted(order) != list(range(1, 13)) or len(cuts) != 11:
        raise ValueError("12 stations and 11 cuts required")
    if flexible < 0:
        raise ValueError("flexible must be nonnegative")
    rows, stations, times = _load()
    starts = np.zeros(13, dtype=int)
    ends = np.zeros(13, dtype=int)
    starts[order[1:]] = np.maximum(0, np.asarray(cuts) + 1000 - flexible)
    ends[order[:-1]] = np.minimum(80000, np.asarray(cuts) + flexible)
    ends[order[-1]] = 80000
    ids = np.flatnonzero((times >= starts[stations]) & (times <= ends[stations]))
    triples, by_ast = [], {}
    by_sta = [[] for _ in range(13)]
    for j in ids:
        a, s, k, t, *mass = rows[j]
        col = len(triples)
        triples.append((a, s, k))
        by_sta[s].append((t, col, mass))
        by_ast.setdefault(a, []).append(col)
    if any(not station for station in by_sta[1:]):
        return None, []

    lb, ub, indptr, columns, coefficients = [], [], [0], [], []

    def row(lo, hi, pairs):
        lb.append(lo)
        ub.append(hi)
        for col, coeff in pairs:
            if coeff:
                columns.append(col)
                coefficients.append(coeff)
        indptr.append(len(columns))

    # For each boundary, y(t) says the cut is at least t. Require these
    # flags to be nonincreasing, and link each transfer to one flag at
    # either edge. A selected pair cannot be closer than 1,000 millidays.
    # Continuous flags suffice because selected transfers force 0 or 1.
    n = len(triples)
    m = n + 1
    conditional = set()
    for s, u in zip(order, order[1:]):
        first = min(t for t, _, _ in by_sta[u])
        thresholds = sorted({t for t, _, _ in by_sta[s] if t > first - 1000})
        if not thresholds:
            continue
        flags = {t: m + j for j, t in enumerate(thresholds)}
        for j in range(m, m + len(flags) - 1):
            row(-np.inf, 0, [(j + 1, 1), (j, -1)])
        for t, i, _ in by_sta[s]:
            if t in flags:
                row(-np.inf, 0, [(i, 1), (flags[t], -1)])
                conditional.add(i)
        for t, i, _ in by_sta[u]:
            pos = bisect_right(thresholds, t - 1000)
            if pos < len(flags):
                row(-np.inf, 1, [(i, 1), (m + pos, 1)])
                conditional.add(i)
        m += len(flags)

    # A conflict-free option always dominates leaving the asteroid out.
    for choices in by_ast.values():
        required = any(i not in conditional for i in choices)
        row(float(required), 1, [(i, 1) for i in choices])
    for station in by_sta[1:]:
        # Empty stations imply a zero objective and have no arrival endpoints.
        row(1, np.inf, [(i, 1) for _, i, _ in station])
        for k in range(3):
            row(0, np.inf, [(i, mass[k]) for _, i, mass in station] + [(n, -1)])

    h = highspy.Highs()
    h.silent()
    h.setOptionValue("threads", 1)
    cost, upper = np.zeros(m), np.ones(m)
    cost[n] = 1
    upper[n] = np.inf
    h.addCols(m, cost, np.zeros(m), upper, 0, [], [], [])
    h.addRows(len(lb), lb, ub, len(columns), indptr, columns, coefficients)
    h.setMaximize()
    return h, triples


def relaxation(order, cuts, flexible=0):
    """Return a fast fractional upper bound (double precision)."""
    h, _ = _problem(list(order), list(cuts), flexible)
    if h is None:
        return 0.0
    h.run()
    if h.getModelStatus() == highspy.HighsModelStatus.kInfeasible:
        return 0.0
    if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
        raise RuntimeError(h.modelStatusToString(h.getModelStatus()))
    return h.getObjectiveValue()


def solve(
    order, cuts, seconds, emit, flexible=0, seed=0, warm=None, radius=None, target=None
):
    """Maximize minimum mass for the given order and cuts ± flexible.

    Emit each improving HiGHS incumbent as a list of assigned triples and
    return the final MILP upper bound (before ESA float32 rounding). A
    warm start is optional and may contain station-0 triples.
    """
    h, triples = _problem(list(order), list(cuts), flexible)
    if h is None:
        return 0.0
    n = len(triples)
    if radius is not None:
        # Keep alternatives within a given dual-weighted loss of the best
        # bid for each asteroid. This is a heuristic restriction only.
        if flexible:
            raise ValueError("use reduced costs only with fixed windows")
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            return 0.0
        prices = -12 * np.array(h.getSolution().row_dual[-48:]).reshape(12, 4)[:, 1:]
        values = {row[:3]: row[4:] for row in _load()[0]}
        bids = [prices[s - 1] @ values[a, s, k] for a, s, k in triples]
        highest = {}
        for (a, s, k), v in zip(triples, bids):
            highest[a] = max(highest.get(a, 0), v)
        allowed = set(map(tuple, warm or ()))
        for i, ((a, s, k), v) in enumerate(zip(triples, bids)):
            if v < highest[a] - radius and (a, s, k) not in allowed:
                h.changeColBounds(i, 0.0, 0.0)
    if target is not None:
        h.changeColBounds(n, target, np.inf)
    h.changeColsIntegrality(n, np.arange(n, dtype=np.int32), np.ones(n, np.uint8))
    h.setOptionValue("time_limit", float(seconds))
    h.setOptionValue("random_seed", int(seed))
    h.setOptionValue("mip_abs_gap", 1e-8)
    h.setOptionValue("mip_rel_gap", 0.0)
    h.setOptionValue("mip_feasibility_tolerance", 1e-8)
    if warm is not None:
        chosen = set(map(tuple, warm))
        values = [float(triple in chosen) for triple in triples]
        h.setSolution(n, np.arange(n, dtype=np.int32), values)

    last = None

    def record(values, final=False):
        nonlocal last
        selected = np.flatnonzero(np.asarray(values)[:n] > 0.5).tolist()
        if not final or selected != last:
            emit([triples[i] for i in selected])
            last = selected

    h.cbMipImprovingSolution.subscribe(lambda e: record(e.data_out.mip_solution))
    result = h.run()
    if result == highspy.HighsStatus.kError:
        raise RuntimeError(h.modelStatusToString(h.getModelStatus()))
    if h.getModelStatus() == highspy.HighsModelStatus.kInfeasible:
        return 0.0
    info = h.getInfo()
    if info.primal_solution_status == highspy.SolutionStatus.kSolutionStatusFeasible:
        record(h.getSolution().col_value, final=True)
    return float(info.mip_dual_bound)
