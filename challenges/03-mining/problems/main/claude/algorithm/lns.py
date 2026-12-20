"""Stage 2: large-neighbourhood search. Repeatedly cut a window A..B out of the incumbent route, rebuild it with
window_dp + beam at the incumbent's own shadow prices, re-time the whole mission with the NLP, and accept by
simulated annealing. Windows may also be the head (free start asteroid) or the tail (open end)."""
import sys, os, time, pickle, glob, json
import numpy as np, numba
from table import *
from search import *
from init_routes import load_table, nlp_route
from evlog import EvalLog, OUT
from nlp import REF

U_OF = np.full(len(MASS), -1, np.int64); U_OF[UNI] = np.arange(NU)


class Searcher:
    def __init__(self, T, rng, log):
        self.T = T; self.rng = rng; self.log = log
        maxn = 2200000
        self.nodes = [np.empty(maxn, np.int32), np.empty(maxn, np.int32), np.empty(maxn), np.empty(maxn)]
        self.HW = np.zeros((NU, NS + 4, 3), np.float32); self.HT = None
        o = np.concatenate([[0], np.cumsum(QUOTA)[:-1]])
        self.cols = np.concatenate([np.arange(a, a + k) for a, k in zip(o, (7, 5, 7, 5))])   # best half of the table for the look-ahead
        self.ready = np.zeros(NU); self.seen = {}; self.nb = 0; self.rho = 0.3
        self.buf = (np.empty(200, np.int64), np.empty(200), np.empty(200))

    def prices(self, r, b=None, wd=0.5):
        """material prices and local fuel/time prices: nominal prices blended with the multipliers of solution r
        (weight wd; multipliers are only valid for small changes, so long windows use a small wd)."""
        ref = REF
        p = (1 - wd) * ref[:3] + wd * r["p"][:3] / r["p"][:3].sum()
        n = len(r["ids"]) - 1; z = r["z"]
        if b is None:
            k = max(1, n - 6); lf = float(np.median(z[k:n, 6])); lt = float(r["p"][3])
        else:
            lf = float(z[b, 6] + (z[b, 4] if MAT[r["ids"][b]] == 3 else 0.0)); lt = float(z[b, 0] - z[b, 7])
        return p, float(np.clip(wd * lf + (1 - wd) * ref[3], 0.2, 0.6)), float(np.clip(wd * lt + (1 - wd) * ref[4], 0.004, 0.012))

    def propose(self, r, b, lens, W, jitter, topk):
        """All windows ending at visit b (b = n+1: open tail) with the given lengths. Yields NLP results."""
        ids = r["ids"]; n = len(ids) - 1; rng = self.rng
        p, lf, lt = self.prices(r, b if b <= n else None, 0.6 * max(0.0, 1 - max(lens) / 12))
        p = p * np.exp(jitter * rng.normal(size=3)); p /= p.sum(); lf *= np.exp(jitter * rng.normal()); lt *= np.exp(jitter * rng.normal())
        pv = np.array([p[0], p[1], p[2], lf]); gainv = UMASS * pv[UMAT]
        tj, tt, td = self.T
        un = U_OF[ids]
        L = max(lens); ia0 = b - L - 1                      # window removes visits ia+1..b-1, keeps A = ia and B = b
        head0 = ia0 <= 0
        sA0 = 0 if head0 else int(r["s"][ia0] / 2)
        tail = b > n
        blk = np.zeros(NU, np.uint8)
        out = np.concatenate([ids[1:max(ia0, 1)], ids[b + 1:] if not tail else ids[:0]])
        uo = U_OF[out]; blk[uo[uo >= 0]] = 1
        if tail:
            H = self.HT = np.zeros((NU, NS, 3), np.float32) if self.HT is None else self.HT
            pen = np.where(blk > 0, 1e3, 0.0)
            backward_dp(tj, tt, td, UMASS, UMAT, pv, lf, pen, H, sA0)
            hs0, hs1 = 0, NS - 1; Brow = np.zeros(10); aB = 0.0; tstop = T_END
        else:
            aB = r["a"][b]; sB = min(int(aB / 2), NS - 1)
            Brow = EL[ids[b]]; H = self.HW
            if un[b] >= 0: blk[un[b]] = 1
            src = np.arange(max(ia0, 1), b - 1 + (b - 1 <= max(ia0, 1))); src = src[un[src] >= 0]
            if ia0 <= 0:
                self.ready[:] = 0.0                          # free start: everything is reachable
            else:
                earliest(tj, tt, UMASS, blk, un[src], r["s"][src], sA0, sB, self.ready)
            window_dp(tj, tt, td, UEL, UMASS, UMAT, gainv, lf, blk, Brow, aB, lt, 2e-4, sA0, sB, H, self.cols, self.ready)
            hs0, hs1 = sA0, sB; tstop = aB + 1
        qeff = np.minimum(r["q"], MASS[ids]); ty = MAT[ids]
        for L in lens:
            ia = b - L - 1
            if ia < -1: continue
            head = ia <= 0
            if not head and r["s"][ia] < 2 * sA0: continue
            if head and sA0 > 0: continue
            keep = np.zeros(n + 1, bool); keep[1:max(ia, 0) + 1] = True
            if not tail: keep[b:] = True
            bl = np.zeros(NU, np.uint8); uo = un[keep]; bl[uo[uo >= 0]] = 1
            m_out = np.array([qeff[keep & (ty == k)].sum() for k in range(3)])
            if head:
                o = np.argsort(-H[:, 0, 0])[:400]; o = o[(H[o, 0, 0] > -1e8) & (bl[o] == 0)]
                if len(o) == 0: continue
                st = (o.astype(np.int64), np.zeros(len(o)), np.ones(len(o)), np.tile(m_out, (len(o), 1)))
            else:
                if un[ia] < 0: continue
                st = (un[ia:ia + 1].astype(np.int64), np.array([r["s"][ia]]), np.array([r["f"][ia]]), m_out[None, :])
            nfin = 4 * topk
            fn = np.empty(nfin, np.int64); fa = np.empty(nfin); fv = np.empty(nfin)
            lb = float(rng.choice([0.0, 0.03, 0.08])) if tail else float(rng.choice([0.1, 0.25, 0.5]))
            nn, nf = beam(tj, tt, UEL, UMASS, UMAT, gainv, lf, p, lb if tail else float(rng.choice([0.03, 0.08, 0.15])) if L > 12 else 0.0, bl, H, hs0, hs1, *st, W, 2 if tail else 4, Brow, aB, lt, 2e-4, lb,
                          tstop, nfin, 0.0, int(rng.integers(1 << 30)), *self.nodes, fn, fa, fv)
            self.nb += nn
            done = 0
            for k in np.argsort(-fv[:nf]):
                m = backtrack(*self.nodes, fn[k], *self.buf); oi, oa, ot = self.buf
                seg = UNI[oi[:m]]; sa = oa[:m].copy(); ss = ot[:m].copy()
                if head:
                    pre = ids[:0]; pa = ps = np.zeros(0)
                else:
                    pre = ids[:ia]; pa = r["a"][:ia]; ps = r["s"][:ia]
                    sa[0] = r["a"][ia]                       # seg[0] is A itself
                if tail:
                    ni = np.concatenate([pre, seg]); na = np.concatenate([pa, sa]); ns_ = np.concatenate([ps, ss])
                else:
                    ni = np.concatenate([pre, seg, ids[b:]]); na = np.concatenate([pa, sa, r["a"][b:]]); ns_ = np.concatenate([ps, ss, r["s"][b:]])
                    na[len(pre) + m] = fa[k]
                key = ni.tobytes()
                if key in self.seen: continue
                q = nlp_route(ni, na, ns_, self.log, f"{'head' if head else 'tail' if tail else 'window'} L={L}", self.rho)
                self.seen[key] = q["J"]
                done += 1
                if q["J"] > 0: yield q
                if done >= topk: break


def save_best(r, name):
    with open(f"{OUT}/{name}.tmp", "wb") as f: pickle.dump(r, f)
    os.replace(f"{OUT}/{name}.tmp", f"{OUT}/{name}.pkl")


def polish(r, log):
    """re-time with the pure objective (rho = 0)"""
    q = nlp_route(r["ids"], r["a"], r["s"], log, "polish", 0.0)
    return q if q["J"] >= r["J"] else r


def run(wid, S, log, tmax, start, rng, best=None, rho0=0.7, rho1=0.15, temp0=0.012, temp1=0.002, nstep=12, Wp=(.2, .5, .3), quiet=False):
    """One annealing cycle: rho (weight of the linear price objective) and the temperature both decrease."""
    t0 = time.time(); it = 0; step = -1; stats = {}
    cur = start; bestF = None
    while True:
        fr = (time.time() - t0) / tmax
        if fr >= 1: break
        temp = temp0 * (temp1 / temp0) ** fr
        if int(fr * nstep) != step:                          # new rho level: re-price the incumbent, forget the tabu list
            step = int(fr * nstep); S.rho = rho0 + (rho1 - rho0) * step / max(1, nstep - 1); S.seen = {}
            if step >= nstep // 2 and bestF is not None: cur = bestF
            cur = nlp_route(cur["ids"], cur["a"], cur["s"], log, "reprice", S.rho)
            if bestF is not None and not quiet:
                print(f"[{wid}] {time.time()-t0:5.0f}s rho={S.rho:.2f} T={temp:.4f} it={it} nlp={log.n} cur={cur['J']:.4f}/{cur['F']:.4f} bestF={bestF['F']:.4f} best={best['J']:.5f} n={len(cur['ids'])-1} acc={stats}", flush=True)
            bestF = cur; stats = {}
            if best is None or cur["J"] > best["J"]: best = polish(cur, log); save_best(best, f"best_{wid}")
            log.flush()
        n = len(cur["ids"]) - 1
        b = int(rng.integers(2, n + 2))
        if b <= n:
            lmax = min(b, int(rng.choice([3, 5, 7, 9, 12, 16, 22], p=[.13, .22, .22, .17, .13, .08, .05])))
        else:
            lmax = int(rng.integers(2, 18))
        lens = sorted(set([lmax] + [int(x) for x in rng.integers(1, lmax + 1, 6 if b <= n else 3)]))
        W = int(rng.choice([40, 100, 250], p=Wp))
        it += 1
        cands = list(S.propose(cur, b, lens, W, float(rng.choice([0, .04, .1])), 12))
        if not cands: continue
        q = max(cands, key=lambda r: r["F"])
        if q["F"] > cur["F"] - temp * rng.exponential():
            if q["F"] > cur["F"] + 1e-6:
                k = "tail" if b > n else "head" if len(q["ids"]) < 3 or q["ids"][0] != cur["ids"][0] else "win"
                stats[k] = stats.get(k, 0) + 1
            cur = q
            if q["F"] > bestF["F"]: bestF = q
        for r in cands:                                      # any candidate may carry the best true score
            if r["J"] > best["J"] - 0.03 - 0.1 * S.rho:
                r = polish(r, log)
                if r["J"] > best["J"] + 1e-6:
                    best = r; save_best(best, f"best_{wid}")
    log.flush()
    if not quiet: print(f"[{wid}] cycle done best={best['J']:.6f} it={it} nlp={log.n}", flush=True)
    return best, bestF


if __name__ == "__main__":
    # lns.py <worker> <seconds per cycle> <start.pkl> <rank> <seed> [rho0 rho1 T0 T1 cycles]
    wid, tmax, src, rank, seed = sys.argv[1], float(sys.argv[2]), sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    rho0, rho1, T0, T1, cyc = [float(x) for x in (sys.argv[6:11] + ["0.7", "0.15", "0.012", "0.002", "1"][len(sys.argv[6:11]):])]
    d = pickle.load(open(src, "rb")); st = d if isinstance(d, dict) else d[rank]
    numba.set_num_threads(1); rng = np.random.default_rng(seed); log = EvalLog(f"lns{wid}"); S = Searcher(load_table(), rng, log)
    best = None
    for c in range(int(cyc)):
        best, last = run(wid, S, log, tmax, st if c == 0 else best, rng, best, rho0, rho1, T0, T1)
