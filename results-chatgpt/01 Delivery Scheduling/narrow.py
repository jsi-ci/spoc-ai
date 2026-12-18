"""Focus MILP effort on bids close to the optimal fractional dual price."""

import sys
import finish
from scoring import Log
from refine import top


def focus(
    r,
    logger,
    seconds,
    seed,
    widths=(0.025, 0.045, 0.080, 0.15, None),
    target=None,
    prior=None,
):
    incumbent = prior
    best = float("inf")
    for j, radius in enumerate(widths):
        logger.stage = f"fixed{r[:3]}_rad{radius}_seed{seed + j}_lb{target}"

        def receive(ts):
            nonlocal incumbent, best
            score = logger(ts)
            if score < best:
                incumbent = ts
                best = score

        ub = finish.solve(
            r[:12], r[12:], seconds, receive, 0, seed + j, incumbent, radius, target
        )
        print("end", radius, best, ub, flush=True)
    return incumbent


if __name__ == "__main__":
    out, seconds, seed, ix, per, target, *files = sys.argv[1:]
    log = Log(out)
    r, lp = top(files, int(ix) + 1, int(per))[-1]
    print(r, lp, flush=True)
    focus(r, log, float(seconds), int(seed), target=float(target) or None)
