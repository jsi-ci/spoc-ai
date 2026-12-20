"""Run whole-assignment search on the most promising window orders."""

from screen import proposals
import finish
from scoring import Log


def top(files, count, per_order=1):
    seen = {}
    vals = []
    for row, lp in sorted(proposals(files), key=lambda p: -p[1]):
        order = row[:12]
        if seen.get(order, 0) >= per_order or any(abs(lp - f) < 1e-8 for _, f in vals):
            continue
        seen[order] = seen.get(order, 0) + 1
        vals.append((row, lp))
        if len(vals) >= count:
            break
    return vals


def run(files, count, seconds, flexible, logger, offset=0, per_order=1, seed=0):
    for i, (r, bound) in enumerate(
        top(files, offset + count, per_order)[offset:], offset
    ):
        logger.stage = f"lp{bound:.8f}_flex{flexible}_seed{seed + i}"
        ub = finish.solve(r[:12], r[12:], seconds, logger, flexible, seed + i)
        print("end", i, bound, ub, flush=True)


if __name__ == "__main__":
    import sys

    path, count, seconds, flex, offset, per, seed, *files = sys.argv[1:]
    log = Log(path)
    run(
        files,
        int(count),
        float(seconds),
        int(flex),
        log,
        int(offset),
        int(per),
        int(seed),
    )
