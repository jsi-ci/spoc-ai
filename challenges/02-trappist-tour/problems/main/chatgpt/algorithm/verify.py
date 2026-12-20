"""Re-score the actual saved JSON locally. No network or search code required."""

import hashlib
import json
import math
import sys
from pathlib import Path

from archive import select
from esa import combine_scores, udp


def verify(path, log=None):
    if (
        hashlib.sha256(Path(__file__).with_name("esa.py").read_bytes()).hexdigest()
        != "8a94c049e709c5b59d98062feeeb08f4ceab25ce026561161b508fb28a2c0f7e"
    ):
        raise ValueError(
            "ESA file hash mismatch. Use the original release, with CRLF preserved."
        )
    (task,) = json.loads(Path(path).read_text())
    assert (
        task["problem"] == "trappist-tour" and task["challenge"] == "spoc-trappist-tour"
    )
    pop = task["decisionVector"]
    assert 1 <= len(pop) <= 100
    lower, upper = udp.get_bounds()
    pts = []
    for x in pop:
        assert len(x) == 34 and all(l <= v <= h for l, v, h in zip(lower, x, upper))
        assert sorted(x[27:]) == list(range(7))
        if log is None:
            dv, t, eq, ineq = udp.fitness(x)
            assert all(map(math.isfinite, [dv, t, eq, ineq])) and eq == 0 and ineq <= 0
        else:
            dv, t = log.score(x)
        assert dv < 2500 and t < 4000
        pts.append([float(dv), float(t)])
    chosen = select(pts)
    assert len(chosen) == len(pts)
    official = combine_scores(pts)
    prev = 4000.0
    pieces = []
    for j in chosen:
        dv, t = pts[j]
        pieces.append((2500.0 - dv) * (prev - t))
        prev = t
    independent = -math.fsum(pieces)
    assert abs(official - independent) < 1.0e-6
    print(
        json.dumps(
            dict(
                valid=len(pop),
                score=official,
                cross_check=independent,
                least_fuel=pts[chosen[0]],
                fastest=pts[chosen[-1]],
            ),
            indent=2,
        )
    )
    return official, pts


if __name__ == "__main__":
    verify(sys.argv[1] if len(sys.argv) > 1 else "best.json")
