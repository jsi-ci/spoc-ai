"""Stage 2 driver: A) one annealing cycle per distinct starting route, B) reheated cycles from the elite,
C) low-temperature intensification of the best route. Two or more worker processes."""
import sys, os, glob, pickle, time
import multiprocessing as mp
import numpy as np


def task(a):
    name, start, tmax, sched, seed = a
    import numba
    numba.set_num_threads(1)
    from lns import Searcher, run, load_table, EvalLog
    rng = np.random.default_rng(seed); log = EvalLog(name); S = Searcher(load_table(), rng, log)
    best, last = run(name, S, log, tmax, start, rng, None, *sched)
    return name, best, last


def distinct(pool, k, maxshare=0.5):
    """greedy pick of high-F routes that share at most maxshare of their visits with those already picked"""
    out = []
    for r in sorted(pool, key=lambda r: -r["F"]):
        s = set(map(int, r["ids"]))
        if all(len(s & set(map(int, q["ids"]))) <= maxshare * len(s) for q in out):
            out.append(r)
        if len(out) == k: break
    return out


def main(pool_files, extra, tA, tB, nB, tC, nstart, nproc, seed):
    pool = []
    for f in pool_files: pool += pickle.load(open(f, "rb"))
    starts = distinct(pool, nstart)
    print("starts:", [(round(r["J"], 4), round(r["F"], 4), list(map(int, r["ids"][:4]))) for r in starts], flush=True)
    elite = [pickle.load(open(f, "rb")) for f in extra]
    with mp.get_context("spawn").Pool(nproc, maxtasksperchild=1) as P:
        for name, best, last in P.imap_unordered(task, [(f"A{k}", r, tA, (0.65, 0.15, 0.012, 0.002), seed + k) for k, r in enumerate(starts)], 1):
            elite.append(best); print("==", name, best["J"], flush=True)
        for c in range(nB):
            elite.sort(key=lambda r: -r["J"])
            top = []                                          # best route plus the best one that differs from it
            for r in elite:
                if all(len(set(map(int, r["ids"])) & set(map(int, q["ids"]))) < 0.97 * len(r["ids"]) for q in top): top.append(r)
                if len(top) == nproc: break
            while len(top) < nproc: top.append(elite[0])
            if c % 2 == 1: top = [elite[0]] * nproc           # every other round: all workers on the leader
            print(f"-- round B{c}:", [round(r["J"], 5) for r in top], flush=True)
            for name, best, last in P.imap_unordered(task, [(f"B{c}_{k}", r, tB, (0.5, 0.12, 0.008 + 0.004 * k, 0.0015), seed + 100 * (c + 1) + k) for k, r in enumerate(top)], 1):
                elite.append(best); print("==", name, best["J"], flush=True)
        elite.sort(key=lambda r: -r["J"])
        if tC > 0:
            for name, best, last in P.imap_unordered(task, [(f"C{k}", elite[0], tC, (0.2, 0.02, 0.003, 0.0005, 8, (0.1, 0.4, 0.5)), seed + 1000 + k) for k in range(nproc)], 1):
                elite.append(best); print("==", name, best["J"], flush=True)
    elite.sort(key=lambda r: -r["J"])
    from evlog import OUT
    pickle.dump(elite[0], open(OUT + "/best_overall.pkl", "wb")); pickle.dump(elite, open(OUT + "/elite.pkl", "wb"))
    print("BEST", repr(elite[0]["J"]), flush=True)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--pools", nargs="+"); p.add_argument("--extra", nargs="*", default=[])
    p.add_argument("--tA", type=float, default=720); p.add_argument("--tB", type=float, default=600); p.add_argument("--nB", type=int, default=3)
    p.add_argument("--tC", type=float, default=300); p.add_argument("--starts", type=int, default=4); p.add_argument("--nproc", type=int, default=os.cpu_count()); p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    main(a.pools, a.extra, a.tA, a.tB, a.nB, a.tC, a.starts, a.nproc, a.seed)
