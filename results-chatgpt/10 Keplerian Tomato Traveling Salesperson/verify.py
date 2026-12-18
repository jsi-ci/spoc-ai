"""Audit the archived records and independently replay the selected routes with ESA."""

import argparse, csv, importlib, json, math
from pathlib import Path
import timing as T
import numpy as np


def audit(name, folder):
    udp = importlib.import_module(name).udp
    n = udp.n_tomatoes
    k = n - 1
    best = json.loads((folder / (name + ".json")).read_text())
    x = best["x"]
    assert len(x) == 3 * n - 2
    assert (folder / (name + ".sol")).exists()
    assert udp._read_solution(str((folder / (name + ".sol")).resolve())) == x
    lb, ub = udp.get_bounds()
    with (folder / (name + ".csv")).open(newline="") as f:
        rows = list(csv.DictReader(f))
    prior = -1
    for i, r in enumerate(rows, 1):
        assert int(r["evaluation"]) == i
        assert float(r["elapsed_seconds"]) >= prior
        prior = float(r["elapsed_seconds"])
        y = json.loads(r["x"])
        assert len(y) == 3 * n - 2
        assert float(r["score_days"]) == y[k - 1] + y[2 * k - 1]
        if int(r["valid"]):
            assert all(math.isfinite(b) and a <= b <= c for a, b, c in zip(lb, y, ub))
            assert sorted(y[2 * k :]) == list(range(n))
            assert all(t + u <= v for t, u, v in zip(y[: k - 1], y[k : 2 * k], y[1:k]))
            assert all(
                int(r[h]) == 0
                for h in ("dv_residual", "time_residual", "permutation_residual")
            )
            assert int(r["excess_exceptions"]) <= 0
    assert min(float(r["score_days"]) for r in rows if int(r["valid"])) == best["score"]
    assert json.loads(rows[best["evaluation"] - 1]["x"]) == x
    d, u, ids = x[:k], x[k : 2 * k], x[2 * k :]
    alt = type(udp)(str(T.ESA / "github" / udp.file_path.name))
    assert np.array_equal(udp.tomato_orbital_parameters, alt.tomato_orbital_parameters)
    for label, model in [("platform", udp), ("github-data", alt)]:
        lo, hi = model.get_bounds()
        assert all(a <= b <= c for a, b, c in zip(lo, x, hi))
        score = T.record(name, ids, d, u, "replay-" + label, udp=model)
        assert score == best["score"] and score <= model.max_time
    path = T.OUT / (name + "-transfers.csv")
    burns = []
    with path.open("w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(
            [
                "leg",
                "from_id",
                "to_id",
                "departure_d",
                "flight_d",
                "arrival_d",
                "wait_d",
                "dv_m_s",
                "exception",
            ]
        )
        t = 0
        for a, (i, j, b, c) in enumerate(zip(ids, ids[1:], d, u), 1):
            v = udp.compute_transfer(i, j, b, c)
            assert t <= b and v <= 600 and c >= max(udp.min_tof, alt.min_tof)
            burns.append(v)
            w.writerow([a, i, j, b, c, b + c, b - t, v, int(v > 100)])
            t = b + c
    assert sum(v > 100 for v in burns) <= 5 and t == best["score"]
    details = dict(
        name=name,
        evaluation=best["evaluation"],
        score_days=t,
        targets=n,
        exceptions=int(sum(v > 100 for v in burns)),
        max_regular=max(v for v in burns if v <= 100),
        max_exception=max(burns),
        min_flight=min(u),
        min_wait=min(b - (a + c) for b, a, c in zip(d[1:], d, u)),
        rows_checked=len(rows),
    )
    print(json.dumps(details, default=float))
    return details


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=T.ROOT / "results")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O so all assertions are enabled")
    T.start()
    results = [audit(name, args.folder) for name in ["small", "medium", "large"]]
    (T.OUT / "audit.json").write_text(json.dumps(results, indent=2, default=float))
