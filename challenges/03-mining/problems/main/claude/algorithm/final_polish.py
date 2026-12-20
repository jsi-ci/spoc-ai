"""Last step: try every one of the 10000 asteroids as the (uncounted) starting point, then re-time with a tight tolerance."""
import pickle, numpy as np
from astro import *
from init_routes import nlp_route
from evlog import EvalLog, OUT


def main(src, dst):
    log = EvalLog("final"); r = pickle.load(open(src, "rb")); ids = r["ids"]
    c = np.setdiff1d(np.arange(10000), ids[1:]); n = len(c); best = np.full(n, 1e9)
    b = eph1(int(ids[1]), r["a"][1]); E = np.empty((10, n)); gather_(EL, c, n, E); o = np.empty(n)
    for s0 in np.arange(0.0, r["a"][1] - 1.0, 0.5):
        dv_fan_in(b, E, r["a"][1], np.full(n, r["a"][1] - s0), o, n); best = np.minimum(best, o)
    top = c[np.argsort(best)[:150]]; print("cheapest first legs [m/s]:", np.sort(best)[:5].round(1), "current start", best[c == ids[0]].round(1))
    out = r
    for k in [int(ids[0])] + [int(x) for x in top]:
        q = nlp_route(np.concatenate([[k], ids[1:]]), r["a"], r["s"], log, "start scan", 0.0, 3e-3, 120, 1e-8)
        if q["J"] > out["J"]: out = q
    pickle.dump(out, open(dst, "wb")); print("final J", repr(out["J"]), "start", int(out["ids"][0]), "prices", np.round(out["p"][:4], 5))


def gather_(el, idx, k, E):
    for q in range(10): E[q, :k] = el[idx[:k], q]


if __name__ == "__main__":
    import sys
    main(sys.argv[1], sys.argv[2])
