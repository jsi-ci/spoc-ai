"""One targeted solve for a search window around a chosen LP solution."""

import sys
from refine import top
from scoring import Log
from finish import solve


if __name__ == "__main__":
    i, ix, secs, threshold, rad, flex, per = map(float, sys.argv[1:8])
    i, ix = int(i), int(ix)
    r, lp = top(sys.argv[8:], ix + 1, int(per))[-1]
    log = Log("p%d.csv" % i)
    print(r, lp, flush=True)
    seed = 10000 + i
    log.stage = f"push{i}_rad{rad}_flex{flex}_target{threshold}"
    ub = solve(
        r[:12],
        r[12:],
        secs,
        log,
        int(flex),
        seed,
        radius=rad or None,
        target=threshold or None,
    )
    print("end", i, ub, flush=True)
