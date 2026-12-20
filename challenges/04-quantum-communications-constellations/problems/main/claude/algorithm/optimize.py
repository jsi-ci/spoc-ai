"""Production run:  python3 optimize.py --out run --minutes 80 [--workers 2] [--seed 1] [--warm a.pkl b.pkl]

Phase 1  islands   : many short independent searches, each merged into a shared master archive
Phase 2  master    : crossover + joint annealing on the master archive (eta = 1000, J2 = N/100)
Phase 3  low budget: J2 < 0.18, eta1/eta2 free
Phase 4  polish    : all 100 rovers, fine budget grid, exact choice of the best 100 designs
Writes <out>/solutions.npy (decision vectors) and the CSV logs.  Score it with official_eval.py.
"""
import argparse
import glob
import multiprocessing as mp
import os
import pickle
import time
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import optimizer as op
from optimizer import Archive, Evaluator, Log, NTMAX, NL, LEV

# rovers that ever appeared in good designs during exploration (the last phase uses all 100 again)
ROVERS = [98, 66, 0, 13, 68, 84, 95, 49, 7, 99, 24, 4, 15, 33, 77, 74, 89, 78, 19, 21, 37, 61, 53, 5, 80, 51, 63, 70, 28, 14, 46, 36]


def load(f):
    for _ in range(5):
        try:
            return pickle.load(open(f, "rb"))
        except (EOFError, FileNotFoundError, pickle.UnpicklingError):
            time.sleep(.2)
    return None


def merge(A, files, E=None):
    for f in files:
        o = load(f)
        if o is None: continue
        n, J, X = o.arr()
        if len(n):
            if E is not None: J, _ = E(X, 1, False)
            q = np.argsort(J); A.add(n[q], J[q], X[q])


def worker(w, a):
    rng = np.random.default_rng([a.seed, w]); E = Evaluator(ROVERS, threads=1); log = Log(a.out, w, a.t0)
    el = lambda: (time.time() - a.t0) / 60 / a.minutes                       # fraction of the time budget
    say = lambda *s: print(f"[w{w} {time.time() - a.t0:6.0f}s]", *s, flush=True)
    M = Archive(NTMAX + 1, K=16, margin=.0025); mine = f"{a.out}/master_w{w}.pkl"
    def sync():
        merge(M, [f for f in glob.glob(f"{a.out}/master_w*.pkl") if f != mine]); op.save(M, mine)
    if a.warm: merge(M, a.warm, E); op.save(M, mine)
    k = 0
    while el() < .50:                                                        # --- phase 1
        k += 1; A = Archive(NTMAX + 1, K=10); op.seed_archive(E, A, rng, log); t = time.time()
        while time.time() - t < a.island:
            op.block_search(E, A, rng, 15, log); op.refine(E, A, rng, 10, log)
            X = A.arr()[2]; op.learn_unreached(E, X[rng.permutation(len(X))], 120)
        n, J, X = A.arr(); q = np.argsort(J); M.add(n[q], J[q], X[q]); h = A.hv(); h0 = M.hv(); sync()
        for _ in range(2):
            op.block_search(E, M, rng, 14, log); op.refine(E, M, rng, 10, log)
        sync(); say(f"island {k} hv {h:.1f}  master {h0:.1f} -> {M.hv():.1f}")
    while el() < .70:                                                        # --- phase 2
        X = M.arr()[2]; op.learn_unreached(E, X[rng.permutation(len(X))], 200)
        op.block_search(E, M, rng, 20, log); op.refine(E, M, rng, 25, log, top=float(rng.choice([1e-4, 4e-4, 1e-3])), chains=500); sync()
        say(f"master {M.hv():.2f}", " ".join(f"{n}:{M.front()[n]:.4f}" for n in (16, 20, 30, 40, 60, 80, 100, 140)))
    L = Archive(NL, K=12); lmine = f"{a.out}/low_w{w}.pkl"                   # --- phase 3
    X = np.array([x for n in range(16, 26) for _, x in M.b[n]]); op.sweep(E, L, X, log)
    while el() < .90:
        op.low_round(E, L, rng, log); op.save(L, lmine); merge(L, [f for f in glob.glob(f"{a.out}/low_w*.pkl") if f != lmine])
        say(f"low-budget hv(0..0.16) {op.low_hv(L):.2f}")
    sync(); op.save(L, lmine); polish(w, a, M, L, rng, log, el, say)


def polish(w, a, M, L, rng, log, el, say):
    """every worker polishes its own random half of the selected designs; the parent does the final selection"""
    E = Evaluator(None, threads=1)
    while el() < .96:
        n, J, X = M.arr(); q = np.nonzero(J < M.front()[n] + 2e-4)[0]; q = rng.permutation(q)[:150]
        T0 = 10 ** rng.uniform(-5, -4); s0 = 10 ** rng.uniform(-1.8, -.8)
        B, BJ, _ = op.anneal(E, X[q], n[q] * 1000., rng, 20, T0, T0 / 50, s0, s0 / 10, log); o = np.argsort(BJ); M.add(n[q][o], BJ[o], B[o], log, "polish")
        l, J, X = L.arr(); q = np.nonzero(J < L.front()[l] + 2e-4)[0]
        B, BJ, _ = op.anneal(E, X[q], LEV[l[q]] * 1e5, rng, 12, T0, T0 / 50, s0, s0 / 10, log, eta_move=True); o = np.argsort(BJ); L.add(l[q][o], BJ[o], B[o], log, "polish")
        op.save(M, f"{a.out}/master_w{w}.pkl"); op.save(L, f"{a.out}/low_w{w}.pkl"); say(f"polish master {M.hv():.2f} low {op.low_hv(L):.2f}")


def select(E, X, K=100):
    """exact J1 (all rovers, up to 4 links), constraint check, non-dominated filter, exact best-K subset"""
    J, d, q = E(X, 2, True, True); ok = d > 50.2; X, J, q = X[ok], J[ok], q[ok]
    P = np.c_[J, op.cost2(X)]; k = op.nondominated(P); X, P, q = X[k], P[k], q[k]; s = op.best_subset(P, K)
    return X, P, X[s], P[s], q[s]


def fine_budget_grid(E, X, P0, n=260, cmax=.30):
    """re-optimise the split of eta1/eta2 for near-front geometries on a fine grid of budgets"""
    J, _ = E(X, 1, False); c0 = op.cost2(X); P = np.r_[np.c_[J, c0], P0]; o = np.argsort(P[:, 1]); cs, f = P[o, 1], np.minimum.accumulate(P[o, 0])
    near = (J < f[np.searchsorted(cs, c0 + 1e-9, side="right") - 1] + 8e-4) & (c0 < cmax * 1.1); S, c0 = X[near], c0[near]
    share = np.unique(np.r_[0, np.linspace(.04, .96, 24), 1]); out = []
    for c in cmax * ((np.arange(n) + .5) / n) ** 2:
        g = S[(c0 > c / 1.5) & (c0 < c * 1.5 + 2e-4) & (op.nsat(S) <= c * 1e5)]
        if not len(g): continue
        Z = np.repeat(g, len(share), 0); Z[:, 16] = np.tile(share, len(g)); op.set_eta(Z, c * 1e5); Z = Z[op.cost2(Z) <= c * 1.0000001]
        j, _ = E(Z, 1, False); Z = Z[np.argsort(j)[:8]]
        for _ in range(2):                                                   # local refinement of the split
            Y = np.repeat(Z, 9, 0); Y[:, 16] = np.clip(Y[:, 16] + np.tile(np.linspace(-.02, .02, 9), len(Z)), 0, 1); op.set_eta(Y, c * 1e5)
            j, _ = E(Y, 1, False); Z = Y[np.argsort(j)[:8]]
        out.append(Z[:4])
    return np.concatenate(out)


def final_selection(files, seconds, threads=2, seed=0, log=None, say=print):
    E = Evaluator(None, threads=threads); rng = np.random.default_rng(seed); t0 = time.time()
    X = np.concatenate([x for f in files for x in [load(f).arr()[2]] if len(x)])
    J, _ = E(X, 1, False); c = op.cost2(X); o = np.argsort(c); f = np.minimum.accumulate(J[o]); X = X[o][J[o] < f + 1.5e-3]
    XA, PA, XS, PS, Q = select(E, X); say(f"archives: {len(XA)} non-dominated, best 100 -> {op.hv_points(PS):.4f}")
    XA = np.r_[XA, fine_budget_grid(E, X, PA)]; XA, PA, XS, PS, Q = select(E, XA); say(f"fine budget grid -> {op.hv_points(PS):.4f}")
    while time.time() - t0 < seconds:                                        # anneal every selected design at its own budget
        R = np.repeat(XS, 4, 0); C = np.round(op.cost2(R) * 1e5, 9); both = (R[:, 4] > 999.999) & (R[:, 9] > 999.999)
        R[both, 16] = .5; R[~both, 16] = (R[:, 4] * R[:, 10] * R[:, 11] / C)[~both]
        T0 = 10 ** rng.uniform(-5.3, -4); s0 = 10 ** rng.uniform(-2, -.7)
        B, BJ, _ = op.anneal(E, R, C, rng, 30, T0, T0 / 50, s0, s0 / 10, log, eta_move=True); B = B[BJ < 2]
        XA, PA, XS, PS, Q = select(E, np.r_[XA, B]); say(f"final polish {time.time() - t0:.0f}s -> {op.hv_points(PS):.4f}")
    return np.c_[XS[:, :16], Q], PS, op.hv_points(PA)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--out", default="run"); p.add_argument("--minutes", type=float, default=80)
    p.add_argument("--workers", type=int, default=2); p.add_argument("--seed", type=int, default=1); p.add_argument("--island", type=float, default=45)
    p.add_argument("--warm", nargs="*", default=[]); a = p.parse_args(); os.makedirs(a.out, exist_ok=True); a.t0 = time.time()
    open(f"{a.out}/t0.txt", "w").write(repr(a.t0))
    ps = [mp.Process(target=worker, args=(w, a)) for w in range(a.workers)]
    [q.start() for q in ps]; [q.join() for q in ps]
    X, P, h = final_selection(sorted(glob.glob(f"{a.out}/master_w*.pkl") + glob.glob(f"{a.out}/low_w*.pkl")), a.minutes * 60 * .08, a.workers, a.seed, Log(a.out, "final", a.t0))
    np.save(f"{a.out}/solutions.npy", X); print(f"selected {len(X)} designs, hypervolume {op.hv_points(P):.4f} (all non-dominated: {h:.4f}), {time.time() - a.t0:.0f} s")
