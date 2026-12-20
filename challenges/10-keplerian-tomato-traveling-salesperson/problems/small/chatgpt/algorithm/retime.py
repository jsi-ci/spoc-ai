"""Refine each incumbent without sacrificing an earlier feasible arrival."""

import json
from search import Prefix, refine
import timing as T


def retime(name, level):
    T.start()
    x = json.loads((T.OUT / (name + ".json")).read_text())["x"]
    n = len(T.setup(name))
    p = Prefix(x[-n:], [0.0] + x[: n - 1], [0.0] + x[n - 1 : 2 * n - 2], False)
    r = refine(p, level)
    print(name, level, r.save(name, "retime-" + str(level)))


if __name__ == "__main__":
    import sys

    for name in sys.argv[1:]:
        for level in [2, 3]:
            retime(name, level)
