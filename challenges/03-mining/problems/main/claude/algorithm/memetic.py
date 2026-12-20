"""Stage 3: memetic search. A shared on-disk population of elite routes; every worker repeatedly
  - splices the first part of one elite to the last part of another (joined by window_dp + beam), or
  - perturbs one elite,
then improves the child with a short annealed LNS and puts it back."""
import sys, os, glob, pickle, time, uuid, fcntl
import multiprocessing as mp
import numpy as np, numba
from lns import *

POP = OUT + "/pop"
KEY = ("J", "F", "ids", "a", "s", "q", "f", "dw", "fp", "z", "p")


class Population:
    def __init__(self, size, share):
        self.size = size; self.share = share; os.makedirs(POP, exist_ok=True)

    def load(self):
        P = []
        for f in sorted(glob.glob(POP + "/*.pkl")):
            try: P.append((f, pickle.load(open(f, "rb"))))
            except Exception: pass
        return P

    def insert(self, r):
        """keep at most one individual per `share` similarity class, and the `size` best classes"""
        with open(POP + "/.lock", "w") as L:
            fcntl.flock(L, fcntl.LOCK_EX)
            P = self.load(); s = set(map(int, r["ids"]))
            sim = [(f, o) for f, o in P if len(s & set(map(int, o["ids"]))) >= self.share * len(s)]
            if any(o["F"] >= r["F"] - 1e-9 for f, o in sim): return False
            for f, o in sim: os.remove(f)
            P = [(f, o) for f, o in P if all(f != g for g, _ in sim)]
            if len(P) >= self.size:
                w = min(P, key=lambda x: x[1]["F"])
                if w[1]["F"] >= r["F"]: return False
                os.remove(w[0])
            n = f"{POP}/{uuid.uuid4().hex[:10]}"
            pickle.dump({k: r[k] for k in KEY}, open(n + ".tmp", "wb")); os.replace(n + ".tmp", n + ".pkl")
            return True


def cum_value(r):
    """price value accumulated after each visit: materials + tank - time"""
    qe = np.minimum(r["q"], MASS[r["ids"]]); k = MAT[r["ids"]]; g = np.where(k < 3, REF[np.minimum(k, 3)], 0.0) * qe; g[0] = 0
    m = np.zeros((len(k), 3))
    for t in range(3): m[:, t] = np.cumsum(np.where((k == t) & (np.arange(len(k)) > 0), qe, 0))
    return np.cumsum(g), m


def splice_list(P, tried):
    """score all head(X) + tail(Y) combinations by estimated price value, duplicates removed"""
    C = []
    V = [cum_value(r) for _, r in P]
    for x, (fx, X) in enumerate(P):
        for y, (fy, Y) in enumerate(P):
            if x == y: continue
            gx, mx = V[x]; gy, my = V[y]; ny = len(Y["ids"]) - 1
            for i in range(3, len(X["ids"]) - 4):
                j = int(np.searchsorted(Y["a"], X["s"][i] + 4.0))          # first visit of Y reachable in >= 4 days
                if j > ny - 2: break
                hx = set(map(int, X["ids"][:i + 1])); ty = Y["ids"][j:]
                dup = np.array([int(t) in hx for t in ty])
                qy = np.minimum(Y["q"][j:], MASS[ty]); ky = MAT[ty]
                vt = sum(REF[k] * qy[(ky == k) & ~dup].sum() for k in range(4))      # lost fuel also counts
                fuel_in = Y["f"][j - 1] if j > 1 else 1.0
                m = mx[i] + np.array([qy[(ky == k) & ~dup].sum() for k in range(3)])
                v = gx[i] + vt - REF[3] * qy[ky == 3].sum() + REF[3] * (X["f"][i] - fuel_in) - REF[4] * max(0.0, X["s"][i] - Y["s"][j - 1])
                v = 0.6 * v + 0.4 * (m.min() + 0.25)
                key = (fx, fy, int(X["ids"][i]), int(Y["ids"][j]))
                if key in tried: continue
                C.append((v, x, y, i, j, key))
    C.sort(key=lambda c: -c[0])
    return C


def hybrid(X, Y, i, j):
    hx = set(map(int, X["ids"][:i + 1])); kt = np.array([k for k in range(j, len(Y["ids"])) if int(Y["ids"][k]) not in hx], dtype=np.int64)
    r = {k: np.concatenate([X[k][:i + 1], Y[k][kt]]) for k in ("ids", "a", "s", "q", "f", "z")}
    r["p"] = 0.5 * (X["p"] + Y["p"]); r["J"] = r["F"] = 0.0
    return r


def worker(a):
    wid, tmax, rho, tl, seed, size, share, p_tail = a
    numba.set_num_threads(1)
    rng = np.random.default_rng(seed); log = EvalLog(f"mem{wid}"); S = Searcher(load_table(), rng, log); pop = Population(size, share)
    t0 = time.time(); tried = set(); best = max((r for _, r in pop.load()), key=lambda r: r["J"]); gen = 0
    while time.time() - t0 < tmax:
        P = pop.load(); fmax = max(r["F"] for _, r in P); gen += 1
        child = None; op = "mut"; u = rng.random(); S.rho = rho; S.seen = {}
        if u < p_tail:                                       # rebuild a long stretch (tail, head or middle) with a wide beam
            Q = sorted((r for _, r in P), key=lambda r: -r["F"]); X = Q[min(len(Q) - 1, int(rng.exponential(4.0)))]
            n = len(X["ids"]) - 1; op = str(rng.choice(["tail", "head", "mid"])); W = int(rng.choice([300, 800]))
            if op == "tail":
                i = int(np.searchsorted(X["s"], rng.uniform(60, 1250))); b, L = n + 1, n - i
            elif op == "head":
                b = int(np.searchsorted(X["a"], rng.uniform(550, 1750))); b = min(b, n); L = b
            else:
                L = int(rng.integers(13, 28)); b = int(rng.integers(L + 1, n + 1))
            T_ = list(S.propose(X, b, [L], W, 0.05, 40))
            s0 = set(map(int, X["ids"]))
            T_ = [r for r in T_ if len(s0 & set(map(int, r["ids"]))) < 0.9 * len(s0)]
            if T_: child = max(T_, key=lambda r: r["F"])
        elif u < p_tail + 0.85 * (1 - p_tail) and len(P) > 1:
            C = splice_list(P, tried)
            S.rho = rho; S.seen = {}; seenxy = {}; k = 0
            for v, x, y, i, j, key in C[:4000]:
                if rng.random() < 0.6: continue              # randomize, the two workers share one ranking
                if seenxy.get((x, y), 0) >= 2: continue
                seenxy[(x, y)] = seenxy.get((x, y), 0) + 1; tried.add(key)
                h = hybrid(P[x][1], P[y][1], i, j)
                n = len(h["ids"]) - 1; off = int(rng.integers(0, 4)); b = min(n, i + 1 + off)
                lens = sorted(set([b - i - 1] + [b - i - 1 + int(d) for d in rng.integers(1, 5, 2)])); lens = [l for l in lens if l <= b]
                for r in S.propose(h, b, lens, 150, 0.03, 8):
                    if child is not None and r["F"] <= child["F"]: continue
                    s = set(map(int, r["ids"]))              # must be a new route class, or better than its relatives
                    if any(o["F"] >= r["F"] - 1e-6 and len(s & set(map(int, o["ids"]))) >= 0.92 * len(s) for _, o in P): continue
                    child = r
                k += 1
                if k >= 28: break
            op = "cross"
        if child is None or child["F"] < fmax - (0.5 if op in ("tail", "head", "mid") else 0.28):
            Q = sorted((r for _, r in P), key=lambda r: -r["F"]); child = Q[min(len(Q) - 1, int(rng.exponential(4.0)))]; op = "mut"
        f0 = child["F"]
        sch = (rho + 0.1, rho - 0.05, 0.004, 0.0012, 3) if op == "cross" else (rho + 0.2, rho - 0.05, 0.008, 0.0012, 4) if op in ("tail", "head", "mid") else (rho + 0.25, rho - 0.05, 0.010, 0.0012, 4)
        b1, last = run(f"M{wid}", S, log, tl if op != "mut" else 1.5 * tl, child, rng, None, *sch, quiet=True)
        fin = nlp_route(last["ids"], last["a"], last["s"], log, "reprice", rho)
        ins = pop.insert(fin)
        alt = nlp_route(b1["ids"], b1["a"], b1["s"], log, "reprice", rho)
        if alt["F"] > 0 and not np.array_equal(alt["ids"], fin["ids"]): ins = pop.insert(alt) or ins
        if b1["J"] > best["J"]:
            best = b1; save_best(best, f"best_mem{wid}")
        P = pop.load()
        print(f"[M{wid}] {time.time()-t0:5.0f}s gen={gen} {op} F {f0:.4f}->{fin['F']:.4f} J={b1['J']:.4f} {'+' if ins else '-'} best={best['J']:.5f} | pop {len(P)} Fmax={max(r['F'] for _, r in P):.4f} Fmin={min(r['F'] for _, r in P):.4f} nlp={log.n}", flush=True)
    log.flush()
    return best


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--init", nargs="*", default=[]); p.add_argument("--time", type=float, default=1500); p.add_argument("--rho", type=float, default=0.25); p.add_argument("--tl", type=float, default=70)
    p.add_argument("--ptail", type=float, default=0.4); p.add_argument("--size", type=int, default=14); p.add_argument("--share", type=float, default=0.8); p.add_argument("--nproc", type=int, default=os.cpu_count()); p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    pop = Population(a.size, a.share); log = EvalLog("meminit")
    for f in a.init:
        d = pickle.load(open(f, "rb"))
        for r in (d if isinstance(d, list) else [d]):
            q = nlp_route(r["ids"], r["a"], r["s"], log, "init", a.rho)
            if q["J"] > 0: pop.insert(q)
    log.flush()
    print("population:", [round(float(r["F"]), 4) for _, r in pop.load()], flush=True)
    with mp.get_context("spawn").Pool(a.nproc) as P:
        res = P.map(worker, [(k, a.time, a.rho, a.tl, a.seed + k, a.size, a.share, a.ptail) for k in range(a.nproc)])
    b = max(res, key=lambda r: r["J"]); save_best(b, "best_mem"); print("BEST", repr(b["J"]))
