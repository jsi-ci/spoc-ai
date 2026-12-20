"""Stage 1b: many wide beams with randomized prices / balance weights; keeps the best routes as LNS starts."""
import sys, time, pickle
import numpy as np, numba
from init_routes import *


def main(wid, tmax, seed):
    numba.set_num_threads(1); rng = np.random.default_rng(seed); T = load_table(); log = EvalLog(f"beams{wid}")
    pr0 = np.array([0.293, 0.405, 0.302]); lf0 = 0.35
    pen0 = pickle.load(open(CACHE + "/prices.pkl", "rb"))[2]
    H = np.zeros((NU, NS, 3), np.float32); pool = []; t0 = time.time()
    while time.time() - t0 < tmax:
        pr = pr0 * np.exp(0.03 * rng.normal(size=3)); pr /= pr.sum(); lf = lf0 * np.exp(0.05 * rng.normal())
        ps = rng.choice([0.0, 1.0]); lbal = float(rng.choice([0.015, 0.03, 0.06, 0.1])); W = int(rng.choice([2000, 4000, 8000], p=[.4,.4,.2])); cap = int(rng.choice([2, 6, 12]))
        noise = float(rng.choice([0, 0.05]))
        t = time.time()
        backward_dp(*T, UMASS, UMAT, np.array([*pr, lf]), lf, pen0 * ps, H)
        nn, res = run_beam(T, pr, lf, pen0 * ps, H, W, cap, lbal, int(rng.integers(1 << 30)), noise, 300)
        R = [nlp_route(r[1], r[2], r[3], log, f"W={W} cap={cap} lbal={lbal} noise={noise}", 0.3) for r in res]
        R = sorted([r for r in R if r["J"] > 0], key=lambda r: -r["F"])
        if R:
            print(f"[{wid}] W={W} cap={cap} lbal={lbal} pen={ps} noise={noise} p={pr.round(3)} lf={lf:.3f} J={max(r['J'] for r in R):.4f} F={R[0]['F']:.4f} {time.time()-t:.0f}s", flush=True)
            pool = sorted(pool + R[:1], key=lambda r: -r["F"])[:20]
            pickle.dump(pool, open(f"{CACHE}/pool_{wid}.pkl", "wb"))
    log.flush()


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), int(sys.argv[3]))
