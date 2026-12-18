"""Simultaneous phase search with a half-amplitude mixed-integer model."""

import numpy as np
from math import tau, pi
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp


def _options(polar, j, x, radius):
    # Enumerate tiny transition intervals as well as neighboring plateaus.
    P = polar.p[j]
    laws = [(1 - x / tau, -P / tau)]
    if j >= polar.u.num_dro:
        laws.append((x + pi, P))
    da = radius / abs(laws[-1][1])
    low = max(0.0, x - da)
    high = min(np.nextafter(tau, 0.0), x + da)
    cuts = [np.array([low, high, x])]
    cells = []
    for z, slope in laws:
        c = (z % 1 + np.arange(-1, int(polar.n / P) + 2)) * P
        r = da * abs(slope)
        d = int(np.ceil(r)) + 1
        e = np.floor(c).astype(int)[:, None] + np.arange(-d, d + 1)
        chosen = (e >= -5) & (e <= polar.n + 5)
        crossing = (e - c[:, None])[chosen]
        for offset in [0, 0.5, 1]:
            cuts.append(x + (crossing - offset * polar.eps) / slope)
        cells.append((np.floor(c).astype(int)[:, None] + np.arange(-d - 6, d + 7)).ravel())
    cell = np.unique(np.concatenate(cells))
    cell = cell[(cell >= 0) & (cell < polar.n)]
    values = np.concatenate(cuts)
    values = np.unique(values[(values >= low) & (values <= high)])
    values = np.r_[x, values, (values[:-1] + values[1:]) * 0.5]
    # At regular crossings two edge samples each carry half a unit.
    total = np.zeros((len(values), len(cell)))
    for z, slope in laws:
        delta = (cell[None, :] - (z % 1) * P - slope * (values[:, None] - x) + P / 2) % P - P / 2
        total += np.clip((delta + 5) / polar.eps, 0.0, 1.0) - np.clip(
            (delta - 5) / polar.eps, 0.0, 1.0
        )
    total = np.minimum(total, 1.0) * 2
    reg = np.rint(total)
    # Discard accidental quarter-splits and simultaneous ramps for which
    # the half-amplitude model would be inaccurate. Include the current phase.
    good = np.max(np.abs(total - reg), axis=1) < 1e-6
    good[0] = True
    reg, ix = np.unique(reg[good].astype(np.uint8), axis=0, return_index=True)
    full = np.zeros((len(ix), polar.n), np.uint8)
    full[:, cell] = reg
    return values[good][ix], full


def joint(polar, pairs, radius=8, seconds=1.2, seed=0, sweeps=2, verbose=False):
    """Propose phases for the supplied fixed orbits, then refine continuously.

    polar is evaluate.Polish(udp). Returns orbit/phase pairs for external scoring.
    'seconds' is a HiGHS solver limit, excluding model setup and refinement.
    """
    pairs = list(pairs)
    y = polar.u.target_signal.astype(np.int16) * 2
    options = [_options(polar, j, x, radius) for j, x in pairs]
    # Samples with just one varying craft can go directly into its cost vector.
    # Consolidate equivalent phase choices after this step.
    base = np.array([v.min(0) for _, v in options], dtype=np.int16)
    common = base.sum(0)
    varies = np.array([v.max(0) > lo for (_, v), lo in zip(options, base)])
    shared = np.flatnonzero((varies.sum(0) >= 2) & (common < 2))
    options2 = []
    costs = []
    nums = []
    signals = []
    for i, (angles, w) in enumerate(options):
        solo = varies[i] & (common < 2)
        solo[shared] = False
        c = ((np.minimum(2, common[solo] + w[:, solo] - base[i, solo]) - y[solo]) ** 2).sum(1)
        v = (w[:, shared] - base[i, shared]).astype(np.int16)
        order = np.argsort(c)
        _, ix = np.unique(v[order], axis=0, return_index=True)
        ix = order[ix]
        options2.append(angles[ix])
        costs.append(c[ix])
        signals.append(v[ix])
        nums.append(len(ix))
    ptr = np.r_[0, np.cumsum(nums)]
    m = ptr[-1]
    # Decision variables are one-hot choices z, sample loss e and binary
    # saturation switches b for shared off-target samples.
    L = len(shared)
    off = np.flatnonzero(y[shared] == 0)
    count = len(off)
    ids = np.repeat(np.arange(len(nums)), nums)
    groups = sparse.csr_matrix((np.ones(m), (ids, np.arange(m))), shape=(len(nums), m))
    constraints = [sparse.hstack([groups, sparse.csr_matrix((len(nums), L + count))])]
    lo = [np.ones(len(nums))]
    hi = [np.ones(len(nums))]
    if L:
        Z = sparse.csr_matrix(np.vstack(signals).T, dtype=float)
        # Positive-target loss (2-C)^2 on C=0,1,2,... is max(0,4-3C,2-C).
        # Off-target loss min(C,2)^2 is max(C,3C-2) until C exceeds 2.
        # With saturation active, e=4 replaces the two linear inequalities.
        maxc = common[shared].copy()
        for v in signals:
            maxc += v.max(0)
        E = -sparse.eye(L)
        for a, b in [(-3, 4), (-1, 2)]:
            mult = np.full(L, a)
            const = np.full(L, b)
            mult[off] = -a
            const[off] = 2 - b
            big = np.maximum(0, mult[off] * maxc[off] + const[off] - 4)
            toggle = sparse.csr_matrix((-big, (off, np.arange(count))), shape=(L, count))
            constraints.append(sparse.hstack([Z.multiply(mult[:, None]), E, toggle]))
            lo.append(np.full(L, -np.inf))
            hi.append(-const - mult * common[shared])
        if count:
            B = sparse.csr_matrix((-np.ones(count), (np.arange(count), off)), shape=(count, L))
            constraints.append(
                sparse.hstack([sparse.csr_matrix((count, m)), B, 4 * sparse.eye(count)])
            )
            lo.append(np.full(count, -np.inf))
            hi.append(np.zeros(count))
    sol = milp(
        c=np.r_[np.concatenate(costs), np.ones(L), np.zeros(count)],
        integrality=np.r_[np.ones(m), np.zeros(L), np.ones(count)],
        bounds=Bounds(0, np.r_[np.ones(m), np.full(L, 4), np.ones(count)]),
        constraints=LinearConstraint(
            sparse.vstack(constraints, format="csc"), np.concatenate(lo), np.concatenate(hi)
        ),
        options={"time_limit": float(seconds), "mip_rel_gap": 0.0},
    )
    if verbose:
        print(
            "phase options", m, "shared samples", L, "off", count, "solver", sol.message, flush=True
        )
    if sol.x is not None:
        pairs = [
            (j, float(options2[i][sol.x[ptr[i] : ptr[i + 1]].argmax()]))
            for i, (j, _) in enumerate(pairs)
        ]
    if sweeps:
        pairs = polar.refine(pairs, seed=seed, sweeps=sweeps, radius=3)
    return pairs
