"""Constrained SQP polish of a tour for  wT*T + wD*DV.
Impulses that are (almost) zero become equality constraints, so the solver moves along the
ballistic manifold instead of stalling on the |dv| kink."""
import numpy as np
from scipy.optimize import minimize
import kernel as K
from search import SCF, LRP0, LRP1
_sc = SCF.copy()
_B = [(None, None), (.25 / _sc[1], .75 / _sc[1]), (5 / _sc[2], 2000 / _sc[2])]
for _i in range(6):
    _B += [(None, None), (LRP0 / _sc[4], LRP1 / _sc[4]), (1e-3 / _sc[5], .999 / _sc[5]), (5 / _sc[6], 2000 / _sc[6])]

def z2x(z):
    y = z * _sc; y[4::4] = np.exp(y[4::4]); return y
def x2z(x):
    y = x.copy(); y[4::4] = np.log(y[4::4]); return y / _sc
def clean(x):
    x = x.copy(); x[0] %= 1.0; x[3::4] %= 2 * np.pi
    x[1] = min(.75, max(.25, x[1])); x[4::4] = np.clip(x[4::4], 1.1, 100.); x[5::4] = np.clip(x[5::4], 1e-3, 1 - 1e-3)
    x[6::4] = np.maximum(x[6::4], 5.0); x[2] = max(5., x[2])
    return x

def polish(x, s, wD, wT=1.0, free_tol=3., maxiter=150, dmax=None, tmax=None, ftol=1e-6):
    """returns (D, T, viol, x). Optional bounds DV<=dmax, T<=tmax"""
    s = np.asarray(s, dtype=np.int64)
    o = np.zeros(32); dv = np.zeros(7)
    if not K.fitvec(x, s, o): return 1e9, 1e9, 1e9, x
    d = np.sqrt((o[1:19].reshape(6, 3) ** 2).sum(1))
    zero = [i for i in range(6) if d[i] < free_tol]; act = [i for i in range(6) if d[i] >= free_tol]
    e0 = abs(o[0]) < 1.; sg = 1.0 if o[0] >= 0 else -1.0
    za = np.array([1 + 3 * i + j for i in zero for j in range(3)], dtype=int)
    aa = np.array([1 + 3 * i + j for i in act for j in range(3)], dtype=int)
    wn = max(wD * 100, 1e-9)
    z0 = x2z(x); n = 27; h = 1e-5
    cache = {}
    def ev(z):
        k = z.tobytes()
        if k in cache: return cache[k]
        y = np.zeros(32); ok = K.fitvec(z2x(z), s, y)
        if not ok: y[:] = 1e7
        x_ = z2x(z); T = x_[2] + x_[6::4].sum()
        dd = np.sqrt((y[aa].reshape(-1, 3) ** 2).sum(1) + 1e-4) if len(aa) else np.zeros(0)
        D = (0. if e0 else sg * y[0]) + dd.sum()
        c = [y[za] / 100.]
        if e0: c.append(y[:1] / 100.)
        q = -np.maximum(y[19:32], -5e7) / 1e7 - 2e-3
        g = [q]
        if not e0: g.append(np.array([sg * y[0] / 100.]))
        if dmax is not None: g.append(np.array([(dmax - D) / 100.]))
        if tmax is not None: g.append(np.array([tmax - T]))
        r = (wT * T + wD * D, np.concatenate(c), np.concatenate(g))
        if len(cache) > 4: cache.clear()
        cache[k] = r
        return r
    jc = {}
    def jac(z):
        k = z.tobytes()
        if jc.get('k') == k: return jc['v']
        f0, c0, g0 = ev(z)
        F = np.zeros(n); Cj = np.zeros((len(c0), n)); Gj = np.zeros((len(g0), n))
        for i in range(n):
            lo, hi = _B[i]
            zp = z.copy(); zm = z.copy()
            zp[i] += h if hi is None or z[i] + h <= hi else 0.
            zm[i] -= h if lo is None or z[i] - h >= lo else 0.
            w = zp[i] - zm[i]
            a = ev(zp); b = ev(zm)
            F[i] = (a[0] - b[0]) / w; Cj[:, i] = (a[1] - b[1]) / w; Gj[:, i] = (a[2] - b[2]) / w
        jc['k'] = k; jc['v'] = (F, Cj, Gj)
        return jc['v']
    cons = [dict(type='ineq', fun=lambda z: ev(z)[2], jac=lambda z: jac(z)[2])]
    if len(za) or e0: cons.insert(0, dict(type='eq', fun=lambda z: ev(z)[1], jac=lambda z: jac(z)[1]))
    try:
      with np.errstate(all='ignore'):
        r = minimize(lambda z: ev(z)[0], z0, jac=lambda z: jac(z)[0], method='SLSQP', bounds=_B, constraints=cons,
                     options=dict(maxiter=maxiter, ftol=ftol))
      y = clean(z2x(r.x))
    except Exception:
        y = x
    if not np.all(np.isfinite(y)): y = x
    f = K.fitness(y, s, 0., dv)
    return f[0], f[1], f[2], y
