"""Continuous polishing of one fixed asteroid sequence.

Uses an infeasible-start, primal-dual interior point method. Time, recoverable
fuel, and harvested mass all use days as units. The optimization variables are
leg endpoints, harvest amounts, outgoing tank levels and a common mining target.
Intermediate Newton steps are constraint calculations. Score the returned
proposal with the ESA evaluator.
"""

from pathlib import Path

import numpy as np
from scipy.linalg.lapack import dpotrf, dpotrs

from physics import derivatives

_catalogue = np.loadtxt(Path(__file__).parent / "data/spoc/mining/candidates.txt")
_DAYS = _catalogue[:, 7] * 30.0
_KIND = _catalogue[:, 8].astype(int)


def _fraction(s, ds, tau=1.0):
    return min(1.0, tau / max(1.0e-30, -(ds / s).min()))


def polish(
    ids,
    arrival,
    stay,
    *,
    start=0.0,
    end=1827.0,
    weights=None,
    maxiter=80,
    reserve=0.02,
    trace=False,
):
    """Propose new arrival and stay arrays for a fixed sequence.

    Start with a full tank. No mining at the initial asteroid. The final
    asteroid can be mined to capacity, as only its arrival is time limited.
    By default maximize the common amount mined. A vector of three weights
    instead maximizes a linear combination, useful for partial routes.
    The tank reserve is in m/s before each refuelling and at the finish.
    """
    out = _solve(
        ids,
        arrival,
        stay,
        start=start,
        end=end,
        weights=weights,
        maxiter=maxiter,
        reserve=reserve,
        trace=trace,
    )
    if out is None:
        return np.asarray(arrival, float).copy(), np.asarray(stay, float).copy()
    return out


def _solve(
    ids,
    arrival,
    stay,
    *,
    start,
    end,
    weights=None,
    maxiter,
    reserve,
    trace,
    targets=None,
    first_departure=None,
    last_arrival=None,
    initial_fuel=1.0,
    final_fuel=0.0,
):
    ids = np.ascontiguousarray(ids, dtype=np.int32)
    a0, s0 = np.asarray(arrival, float), np.asarray(stay, float)
    n = len(ids) - 1
    if n < 1:
        return None
    # Group the burns between consecutive refuelling stops. A tank variable
    # at each refill may be lower than the amount available there. This lets
    # all constraints be smooth even when the tank would otherwise overflow.
    cap = _DAYS[ids[1:]]
    kind = _KIND[ids[1:]]
    refuel = np.flatnonzero(kind[:-1] == 3)
    r = len(refuel)
    groups = np.r_[0, refuel + 1]
    segment = np.searchsorted(groups, np.arange(n), side="right") - 1

    # Decision variables. d, a index the departure and arrival of each leg.
    # m is the useful portion of the stay. Extra waiting is allowed.
    d = np.arange(n)
    a = d + n
    m = np.arange(2 * n, 3 * n - 1)
    y = np.arange(3 * n - 1, 3 * n - 1 + r)
    timing = targets is not None
    common = weights is None and not timing
    dim = 3 * n - 1 + r + int(common)
    x = np.empty(dim)
    x[d], x[a] = a0[:-1] + s0[:-1], a0[1:]
    x[m] = np.clip(s0[1:-1], 1.0, cap[:-1])
    cost = np.zeros(dim)
    fixed = []
    if timing:
        if first_departure is not None:
            x[0] = first_departure
            fixed.append(0)
        if last_arrival is not None:
            x[a[-1]] = last_arrival
            fixed.append(a[-1])
            if first_departure is None:
                cost[0] = -1.0
        else:
            cost[a[-1]] = 1.0
    elif common:
        cost[-1] = -3.0
    else:
        cost[m] = -np.r_[np.asarray(weights, float), 0.0][kind[:-1]]

    # Inequalities h >= 0. Its affine part is J @ x + b. Rows representing
    # propellant include a nonlinear sum of the burns on the corresponding legs.
    k0 = 3 + n + 4 * (n - 1) + r + 3 * int(common or timing)
    k = k0 + 2 * r + 1
    J = np.zeros((k, dim))
    b = np.zeros(k)
    J[0, 0], b[0] = 1.0, -start
    J[1, 0], b[1] = -1.0, start + 60.0
    J[2, a[-1]], b[2] = -1.0, end
    J[3 + d, a], J[3 + d, d], b[3 + d] = 1.0, -1.0, -0.100001
    u = 3 + n + np.arange(n - 1)
    J[u, m], b[u] = 1.0, -1.0
    u += n - 1
    J[u, m], b[u] = -1.0, cap[:-1]
    u += n - 1
    J[u, d[1:]], J[u, a[:-1]], J[u, m] = 1.0, -1.0, -1.0
    u += n - 1
    J[u, d[1:]], J[u, a[:-1]], b[u] = -1.0, 1.0, 60.0
    u = 3 + n + 4 * (n - 1) + np.arange(r)
    J[u, y], b[u] = -1.0, 30.0
    if common or timing:
        rows = np.arange(k0 - 3, k0)
        for j, row in enumerate(rows):
            J[row, m[kind[:-1] == j]] = 1.0
            b[row] = cap[-1] if kind[-1] == j else 0.0
        if common:
            J[rows, -1] = -1.0
            x[-1] = (J[rows, :][:, m] @ x[m] + b[rows]).min()
        else:
            if np.any(
                np.bincount(kind, weights=cap, minlength=4)[:3] < targets - 1.0e-7
            ):
                return None
            b[rows] -= targets - 1.0e-8
            # A zero target with no mining opportunities, or a tight fixed
            # date, need not participate in the log barrier.
            for row in rows:
                if not J[row].any():
                    b[row] = 1.0
            for col in fixed:
                for row in np.flatnonzero(J[:3, col]):
                    J[row, col], b[row] = 0.0, 1.0

    # Tank non-negativity on arrival and upper bounds on outgoing fuel.
    burn = k0 + np.arange(r + 1)
    refill = k0 + r + 1 + np.arange(r)
    J[burn[1:], y] = 1.0
    b[burn[0]] = 30.0 * initial_fuel
    J[refill] = J[burn[:-1]]
    b[refill] = b[burn[:-1]]
    J[refill, m[refuel]], J[refill, y] = 1.0, -1.0
    b[burn] -= 0.003 * reserve
    b[burn[-1]] -= 30.0 * final_fuel
    fuel_J = J[k0:, 2 * n :].copy()
    f = d[segment < r]
    last = None
    prev_d = prev_a = None
    result = None
    best = np.inf
    # Precompute nonzero products for the many short linear rows of J.
    i, j = np.nonzero(J[:k0])
    length = np.bincount(i, minlength=k0)
    pairs = np.repeat(np.arange(len(i)), length[i])
    first = np.cumsum(length) - length
    off = np.arange(len(pairs)) - (np.cumsum(length[i]) - length[i])[pairs]
    other = first[i[pairs]] + off
    entries = j[pairs] * dim + j[other]
    coeff = J[i[pairs], j[pairs]] * J[i[other], j[other]]
    index = i[pairs]
    # Dense Cholesky on a small positive-definite system. Each leg contributes
    # a separate two-dimensional curvature block, updated by damped BFGS.
    for it in range(maxiter):
        D, A = x[:n], x[n : 2 * n]
        dv, gd, ga = derivatives(ids, D, A)
        dv, gd, ga = (
            np.asarray(dv) * 0.003,
            np.asarray(gd) * 0.003,
            np.asarray(ga) * 0.003,
        )
        if not (np.isfinite(dv).all() and np.isfinite(gd + ga).all()):
            break
        burns = np.add.reduceat(dv, groups)
        if it == 0:
            level = 30.0 * initial_fuel
            for j0, j1 in enumerate(y):
                level = min(30.0, max(0.0, level - burns[j0]) + x[m[refuel[j0]]])
                x[j1] = level
        h = J @ x + b
        h[k0:] = fuel_J @ x[2 * n :] + b[k0:]
        h[burn] -= burns
        h[refill] -= burns[:-1]
        J[burn[segment], d], J[burn[segment], a] = -gd, -ga
        J[refill[segment[f]], f], J[refill[segment[f]], n + f] = -gd[f], -ga[f]
        if it == 0:
            slack = np.maximum(0.25, h)
            lam = 0.25 / slack
            dd = np.maximum(0.03, 2.0 * dv / np.maximum(A - D, 0.3) ** 2)
            aa, da = dd.copy(), -0.85 * dd
        else:
            sd, sa = D - last[:n], A - last[n : 2 * n]
            yd, ya = gd - prev_d, ga - prev_a
            qd, qa = dd * sd + da * sa, da * sd + aa * sa
            den = np.maximum(qd * sd + qa * sa, 1.0e-16)
            sy = yd * sd + ya * sa
            theta = np.minimum(1.0, 0.8 * den / np.maximum(den - sy, 1.0e-30))
            yd, ya = theta * yd + (1 - theta) * qd, theta * ya + (1 - theta) * qa
            curvature = np.maximum(yd * sd + ya * sa, 1.0e-16)
            ok = den > 1.0e-14
            dd += ok * (yd * yd / curvature - qd * qd / den)
            aa += ok * (ya * ya / curvature - qa * qa / den)
            da += ok * (yd * ya / curvature - qd * qa / den)
        last, prev_d, prev_a = x.copy(), gd, ga
        rp = h - slack
        mu = (slack @ lam) / k
        feas = np.max(np.abs(rp))
        obj = cost @ x
        if h.min() >= -min(2.0e-6, 0.001 * reserve) and obj < best:
            result, best = x.copy(), obj
        if trace:
            print(
                it,
                "objective",
                obj,
                "gap",
                mu,
                "infeasibility",
                feas,
                "dual",
                np.max(np.abs(cost - J.T @ lam)),
            )
        if mu < 1.0e-7 and feas < 1.0e-6:
            dual = cost - J.T @ lam
            if fixed:
                dual[fixed] = 0.0
            if np.max(np.abs(dual)) < 1.0e-4:
                break

        W = lam / slack
        H = J[k0:].T @ (J[k0:] * W[k0:, None])
        H += np.bincount(entries, coeff * W[index], minlength=dim * dim).reshape(
            dim, dim
        )
        H.flat[:: dim + 1] += min(0.15, max(2.0e-5, 0.15 * mu + 0.03 * feas))
        weight = lam[burn].copy()
        weight[:-1] += lam[refill]
        weight = weight[segment]
        H[d, d] += weight * dd
        H[a, a] += weight * aa
        H[d, a] += weight * da
        if fixed:
            H[fixed, :] = H[:, fixed] = 0.0
            H[fixed, fixed] = 1.0
        chol, err = dpotrf(H.T, lower=True, clean=False, overwrite_a=True)
        if err:
            break

        # Mehrotra predictor and centering-corrector steps. Reuse the factor.
        corr = np.zeros(k)
        for predictor in (True, False):
            rhs = -cost + J.T @ (corr - W * rp)
            if fixed:
                rhs[fixed] = 0.0
            dx = dpotrs(chol, rhs, lower=True, overwrite_b=True)[0]
            ds = rp + J @ dx
            dl = corr - lam - W * ds
            if predictor:
                aff = (
                    (slack + _fraction(slack, ds) * ds)
                    @ (lam + _fraction(lam, dl) * dl)
                    / k
                )
                target = max(1.0e-10, mu * min(0.8, max(0.05, (aff / mu) ** 3)))
                corr = (target - np.clip(ds * dl, -3.0 * mu, 3.0 * mu)) / slack
        alpha = min(
            _fraction(slack, ds, 0.995), 4.0 / max(4.0, np.max(np.abs(dx[: 2 * n])))
        )
        alpha_dual = min(_fraction(lam, dl, 0.995), 2.0 * alpha + 0.05)
        x += alpha * dx
        slack += alpha * ds
        lam += alpha_dual * dl
        if not np.isfinite(x).all() or mu > 1.0e8:
            break

    if result is None:
        return None
    arr = np.r_[start, result[a]]
    arr[-1] = min(end, arr[-1])
    dwell = np.r_[result[d] - arr[:-1], cap[-1]]
    dwell[0] = np.clip(dwell[0], 0.0, 60.0)
    dwell[1:] = np.clip(dwell[1:], 1.0, 60.0)
    return arr, dwell
