import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
from time import perf_counter

from dp import Graph
from evaluate import Log, summary
from polish import polish


def run():
    log = Log()
    start = perf_counter()
    g = Graph()
    for no, route in enumerate(g.routes()):
        ids, a, s = route
        j, r = log.score(route, "initial/graph")
        print(
            round(perf_counter() - start, 3),
            r,
            len(ids),
            j,
            summary(route),
            "".join(map(str, g.x[ids, -1].astype(int))),
        )
        polished = (ids, *polish(ids, a, s))
        j, r = log.score(polished, "initial/polish")
        print(round(perf_counter() - start, 3), r, j, summary(polished))


if __name__ == "__main__":
    run()
