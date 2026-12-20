"""Refine the final two burns of a Small candidate in the ESA model."""

import argparse
import csv
import json
from scipy.optimize import brentq, minimize_scalar
import timing


def refine(evaluation=None, source=None):
    timing.start()
    timing.setup("small")
    from small import udp

    if evaluation is None:
        x = json.loads((timing.OUT / "small.json").read_text())["x"]
    else:
        with open(source or timing.OUT / "small.csv", newline="") as stream:
            row = next(
                r for r in csv.DictReader(stream) if int(r["evaluation"]) == evaluation
            )
        x = json.loads(row["x"])
    order, d, f = x[-49:], x[:48], x[48:96]
    # The last two legs are normal burns. The first can slide freely
    # because the preceding altitude change finishes before departure.
    limit = 100.0 - 2e-7
    if d[-2] - d[-3] - f[-3] < 1e-4:
        return
    if any(
        udp.compute_transfer(order[k - 1], order[k], d[k], f[k]) > 100.0
        for k in (-2, -1)
    ):
        return

    def arrival(k, dt):
        def residual(ut):
            return udp.compute_transfer(order[k - 1], order[k], dt, ut) - limit

        return dt + brentq(residual, f[k] - 0.00005, f[k] + 0.00005, xtol=2e-14)

    # Work in small offsets so the scalar optimizer's relative stopping
    # test does not lose digits at absolute epochs above 100 days.
    a = d[-2]
    optimum = minimize_scalar(
        lambda h: arrival(-2, a + h),
        bounds=(-0.00005, 0.00005),
        method="bounded",
        options={"xatol": 1e-11},
    )
    d[-2] = a + optimum.x
    f[-2] = arrival(-2, d[-2]) - d[-2]
    d[-1] = d[-2] + f[-2]
    f[-1] = arrival(-1, d[-1]) - d[-1]
    score = timing.record("small", order, d, f, "small-final-two-burns")
    print("polished", score)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evaluation", type=int)
    parser.add_argument("--source", help="Optional Small evaluations CSV")
    args = parser.parse_args()
    refine(args.evaluation, args.source)
