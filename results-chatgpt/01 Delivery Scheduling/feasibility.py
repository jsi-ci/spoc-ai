"""Use the dual-derived opportunity losses as costs at a fixed mass target."""

from finish import _problem, _load
from refine import top
from scoring import Log
import numpy as np
import sys


def feasible(row, target, radius, seconds, seed, emit, power=1):
    h, ts = _problem(list(row[:12]), list(row[12:]), 0)
    h.run()
    n = len(ts)
    price = -12 * np.array(h.getSolution().row_dual[-48:]).reshape(12, 4)[:, 1:]
    db = {e[:3]: e[4:] for e in _load()[0]}
    best = np.zeros(341)
    bids = []
    for a, s, k in ts:
        bids.append(price[s - 1] @ db[a, s, k])
        best[a] = max(best[a], bids[-1])
    regret = np.array([max(0.0, best[t[0]] - bid) for t, bid in zip(ts, bids)])
    gap = best.sum() - 12 * target
    cols = np.arange(n, dtype=np.int32)
    h.changeColBounds(n, target, target)
    h.changeColsBounds(n, cols, np.zeros(n), (regret <= radius).astype(float))
    h.addRow(-np.inf, gap + 1e-8, n, cols, regret)
    h.changeColsCost(n, cols, regret**power * 1000)
    h.setMinimize()
    h.changeColsIntegrality(n, cols, np.ones(n, np.uint8))
    h.setOptionValue("mip_max_improving_sols", 1)
    h.setOptionValue("mip_feasibility_tolerance", 1e-8)
    h.setOptionValue("time_limit", seconds)
    h.setOptionValue("random_seed", seed)

    def found(e):
        v = e.data_out.mip_solution
        emit([t for i, t in enumerate(ts) if v[i] > 0.5])

    h.cbMipImprovingSolution.subscribe(found)
    h.run()
    print(
        h.modelStatusToString(h.getModelStatus()),
        h.getInfo().mip_node_count,
        flush=True,
    )


if __name__ == "__main__":
    i, ix, secs, threshold, rad, power = map(float, sys.argv[1:7])
    i, ix = int(i), int(ix)
    row, lp = top(sys.argv[7:], ix + 1, 20)[-1]
    log = Log("f%d.csv" % i)
    print(row, lp, flush=True)
    log.stage = f"feasibility{i}_rad{rad}_power{power}_goal{threshold}"
    feasible(row, threshold, rad, secs, 47000 + i, log, power)
