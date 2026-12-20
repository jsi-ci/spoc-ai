"""Alternative target-feasibility solver using exact integer microunits."""

from collections import defaultdict
from ortools.sat.python import cp_model
from finish import _problem, _load
from scoring import Log
from refine import top
import numpy as np


def solve(row, target, seconds, emit, seed, workers=1, flex=0, mode=0):
    order = list(row[:12])
    lp, triples = _problem(order, list(row[12:]), 0)
    lp.run()
    price = -12 * np.array(lp.getSolution().row_dual[-48:]).reshape(12, 4)[:, 1:]
    if flex:
        _, triples = _problem(order, list(row[12:]), flex)
    mass = {
        e[:3]: np.round(np.array(e[4:]) * 1e6).astype(int).tolist() for e in _load()[0]
    }
    times = {e[:3]: int(e[3]) for e in _load()[0]}
    model = cp_model.CpModel()
    items = defaultdict(list)
    for t in triples:
        items[t[0]].append(t)
    gap = {}
    pricesum = 0
    for i, options in items.items():
        bid = [np.dot(price[t[1] - 1], mass[t]) for t in options]
        pricesum += max(bid)
        for t, b in zip(options, bid):
            gap[t] = int(max(bid) - b)
    budget = int(np.ceil(pricesum - 12 * target + 1))
    take = {t: model.new_bool_var("") for t in triples if gap[t] <= budget}
    for options in items.values():
        vs = [take[t] for t in options if t in take]
        if flex:
            model.add_at_most_one(vs)
        else:
            model.add_exactly_one(vs)
    if flex:
        ends = [model.new_int_var(c - flex, c + flex, "") for c in row[12:]]
        for t, v in take.items():
            pos = order.index(t[1])
            if pos:
                model.add(ends[pos - 1] <= times[t] - 1000).only_enforce_if(v)
            if pos < 11:
                model.add(ends[pos] >= times[t]).only_enforce_if(v)
    for s in order:
        for j in range(3):
            model.add(
                sum(mass[t][j] * v for t, v in take.items() if t[1] == s) >= target
            )
    if mode != 2:
        # Even if an asteroid is skipped it cannot violate this inequality.
        loss = sum(gap[t] * v for t, v in take.items())
        model.add(loss <= budget)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = seconds
    solver.parameters.random_seed = seed
    solver.parameters.num_search_workers = workers
    if mode == 1:
        solver.parameters.linearization_level = 2
    solver.parameters.stop_after_first_solution = True
    status = solver.solve(model)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        emit([t for t, v in take.items() if solver.value(v)])
    print(solver.status_name(status), solver.num_branches, solver.wall_time, flush=True)


if __name__ == "__main__":
    import sys

    i, ix, secs, target, workers, flex, mode = map(int, sys.argv[1:8])
    row, lp = top(sys.argv[8:], ix + 1, 3)[-1]
    log = Log("cp%d.csv" % i)
    print(row, lp, flush=True)
    log.stage = f"cp{i}_f{flex}_target{target}_mode{mode}"
    solve(row, target, secs, log, 13000 + i, workers, flex, mode)
