"""Try target feasibility on a range of promising window alternatives."""

from refine import top
from scoring import Log
from finish import solve
import sys


def scan(
    files, log, offset=0, stride=1, limit=90, seconds=6, target=9.593928, rad=0.11
):
    for j, (r, lp) in enumerate(top(files, limit, limit)):
        if j % stride != offset or lp < 9.612:
            continue
        print(j, r, lp, flush=True)
        seed = 23000 + j
        log.stage = f"scan{j}_lp{lp:.8f}_rad{rad}_target{target}"
        ub = solve(
            r[:12], r[12:], seconds, log, 0, seed, radius=rad or None, target=target
        )
        print("end", j, ub, flush=True)


if __name__ == "__main__":
    out, i, n, limit, seconds, target, rad, *files = sys.argv[1:]
    log = Log(out)
    scan(
        files,
        log,
        int(i),
        int(n),
        int(limit),
        float(seconds),
        float(target),
        float(rad),
    )
