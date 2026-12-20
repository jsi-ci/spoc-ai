"""Stage 1: tune prices on the relaxed problem, then run wide beams and time-optimize the best routes."""
import sys, time, pickle
import numpy as np
from table import *
from search import *
from nlp import solve_times, finalize
from evlog import EvalLog


def load_table():
    return [np.asarray(x) for x in open_table("r")]


def nlp_route(ids, arr, dep, log=None, op="", rho=0.0, mu0=3e-3, maxit=80, tol=1e-6):
    """ids: original asteroid ids incl. start. Returns dict or None."""
    n = len(ids) - 1
    ids = np.ascontiguousarray(ids, dtype=np.int64)
    a = np.array(arr, float); s = np.array(dep, float); q = np.zeros(n + 1); f = np.full(n + 1, 0.5)
    for i in range(1, n + 1):
        q[i] = min(MASS[ids[i]] * 0.97, max(0.02, (s[i] - a[i]) / 30))
    z = np.zeros((n + 1, 8)); p = np.zeros(6); dw = np.zeros(n + 1); fp = np.zeros(n + 1)
    J = solve_times(ids, n, s, a, q, f, mu0, maxit, tol, z, p, rho)
    Je = finalize(ids, n, s, a, q, dw, fp) if J > 0 else 0.0
    if log is not None:
        log.add(Je, ids, op)
    if J <= 0:
        return dict(J=0.0, F=0.0, it=p[4])
    return dict(J=Je, F=p[5] if Je > 0 else 0.0, rho=rho, ids=ids, a=a, s=s, q=q, f=f, dw=dw, fp=fp, z=z, p=p, it=p[4])


def tune(tj, tt, td, pr, lf, iters, log=print):
    H = np.zeros((NU, NS, 3), np.float32); pen = np.zeros(NU); out = np.zeros((100, 3))
    for it in range(iters):
        t = time.time()
        pv = np.array([pr[0], pr[1], pr[2], lf])
        backward_dp(tj, tt, td, UMASS, UMAT, pv, lf, pen, H)
        i0 = int(np.argmax(H[:, 0, 0])); L = H[i0, 0, 0] + lf + pen.sum() * 0
        n = follow(tj, tt, td, UMASS, UMAT, pv, lf, pen, H, i0, 0.0, out)
        js = out[:n, 0].astype(int); m = np.bincount(UMAT[js], UMASS[js], 4); net = 1 + m[3] - out[:n, 2].sum() * 1e-4
        u, c = np.unique(js, return_counts=True)
        log(f"it {it} L={L:.3f} p={np.round(pr,4)} lf={lf:.3f} m={m.round(2)} net fuel={net:.2f} n={n} repeats={(c-1).sum()} {time.time()-t:.1f}s")
        st = 0.5 / (1 + 0.25 * it)
        pr = pr * np.exp(-st * 0.35 * (m[:3] - m[:3].mean()) / m[:3].mean()); pr /= pr.sum()
        lf = lf * np.exp(-st * 0.2 * np.clip(net, -2, 2))
        pen[u[c > 1]] += 0.04 * (c[c > 1] - 1)
    return pr, lf, pen, H


def run_beam(T, pr, lf, pen, H, W, percap, lbal, seed=0, noise=0.0, nfin=400, starts=3000):
    tj, tt, td = T
    pv = np.array([pr[0], pr[1], pr[2], lf])
    gainv = UMASS * pv[UMAT]
    o = np.argsort(-H[:, 0, 0])[:starts]
    maxn = int(1830 * W * 1.2) + 200000
    nodes = [np.empty(maxn, np.int32), np.empty(maxn, np.int32), np.empty(maxn), np.empty(maxn)]
    fn = np.empty(nfin, np.int64); fa = np.empty(nfin); fv = np.empty(nfin)
    nn, nf = beam(tj, tt, UEL, UMASS, UMAT, gainv, lf, pr, lbal, np.zeros(NU, np.uint8), H, 0, NS - 1,
                  o.astype(np.int64), np.zeros(len(o)), np.ones(len(o)), np.zeros((len(o), 3)), W, percap, np.zeros(10), 0.0, 0.0, 0.0, 0.0, T_END, nfin, noise, seed,
                  *nodes, fn, fa, fv)
    res = []
    oi = np.empty(200, np.int64); oa = np.empty(200); ot = np.empty(200)
    for k in np.argsort(-fv[:nf]):
        n = backtrack(*nodes, fn[k], oi, oa, ot)
        res.append((fv[k], UNI[oi[:n]].copy(), oa[:n].copy(), ot[:n].copy()))
    return nn, res


if __name__ == "__main__":
    T = load_table(); t0 = time.time(); log = EvalLog("init")
    pr = np.array([0.30, 0.40, 0.30]); lf = 0.33
    pr, lf, pen, H = tune(*T, pr, lf, int(sys.argv[1]) if len(sys.argv) > 1 else 14)
    pickle.dump((pr, lf, pen), open(CACHE + "/prices.pkl", "wb")); np.save(CACHE + "/H.npy", H)
    for W, cap, lbal in ((300, 3, 0.0), (300, 3, 0.05), (1500, 3, 0.03)):
        t = time.time(); nn, res = run_beam(T, pr, lf, pen, H, W, cap, lbal); t1 = time.time()
        best = 0; Js = []
        for v, ids, a, s in res:
            r = nlp_route(ids, a, s, log, f"beam W={W} lbal={lbal}"); Js.append(r["J"])
        Js = np.array(Js); k = Js.argmax()
        print(f"W={W} lbal={lbal} nodes={nn} beam {t1-t:.0f}s nlp {len(res)} in {time.time()-t1:.1f}s fail={(Js==0).sum()} best={Js.max():.4f} median={np.median(Js):.3f} value={res[0][0]:.3f}/{res[k][0]:.3f} len={len(res[k][1])}", flush=True)
        pickle.dump([(J,)+r[1:] for J, r in zip(Js, res)], open(f"{CACHE}/beam_{W}_{lbal}.pkl", "wb"))
