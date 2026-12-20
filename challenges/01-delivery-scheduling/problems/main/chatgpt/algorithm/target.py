"""Look for integer assignments above a target using several pricing thresholds."""

from narrow import focus
from refine import top
from scoring import Log
import sys

if __name__ == "__main__":
    i, ix, secs, threshold = map(float, sys.argv[1:5])
    i, ix = int(i), int(ix)
    r, lp = top(sys.argv[5:], ix + 1, 3)[-1]
    log = Log("t%d.csv" % i)
    print(r, lp, flush=True)
    focus(
        r,
        log,
        secs,
        5000 + 10 * i,
        widths=(0.050, 0.062, 0.074, 0.095, 0.135),
        target=threshold,
    )
