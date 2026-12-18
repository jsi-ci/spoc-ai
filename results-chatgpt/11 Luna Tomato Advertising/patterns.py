"""Generate individual spacecraft columns, not complete fleets."""

import numpy as np
from math import tau, pi
from pathlib import Path


def parameters(udp):
    assert (udp.num_dro, udp.num_lyap, udp.num_axial, udp.max_per_orbit) == (188, 291, 300, 5)
    assert all((db[:, 7] == db[:, 8]).all() for db in (udp.db_lyap, udp.db_axial))
    assert np.isclose(udp.width, 10 * udp.dt)
    return dict(
        y=udp.target_signal.astype(np.int8),
        step=udp.dt * 24 * 3600 / udp.TU,
        f=np.r_[udp.db_dro[:, 7], udp.db_lyap[:, 7], udp.db_axial[:, 7]],
    )


def plateaus(period, dual, n, eps):
    """Integer-centre crossings for both phase laws. Stay off the ramps."""
    t = np.arange(-5, n + 6)
    cuts = [0.0, tau]
    a = (-t / period % 1) * tau
    # Position of first train decreases as phase rises. For the second it increases.
    lo = [a]
    hi = [a + eps * tau / period]
    if dual:
        b = (t / period - pi) % 1
        b = (b[:, None] + np.arange(7)).ravel()
        b = b[(b - eps / period) < tau]
        lo.append(b - eps / period)
        hi.append(b)
    lower = np.r_[0, np.concatenate(lo), tau]
    upper = np.r_[0, np.concatenate(hi), tau]
    ix = np.argsort(lower)
    ends = np.maximum.accumulate(upper[ix])[:-1]
    starts = lower[ix][1:]
    return ((ends + starts) / 2)[starts - ends > 1e-10]


def columns(y, step, f, threshold=28):
    """Each row contains orbit number, single craft gain, window count and starts."""
    n = len(y)
    pref = np.r_[0, np.cumsum(2 * y - 1)]
    parts = []
    angles = []
    for j, p in enumerate(1 / (step * f)):
        dual = j >= 188
        k = int(np.ceil((n + 10) / p))
        if (1 + int(dual)) * k * 10 < threshold:
            continue
        ph = plateaus(p, dual, n, 1e-6 / step)
        turns = [(-ph / tau) % 1]
        if dual:
            turns.append((ph + pi) % 1)
        # Find the first window touching the sampled interval, then repeat.
        starts = np.hstack(
            [
                np.ceil(((z + 5 / p) % 1)[:, None] * p + np.arange(k) * p - 10).astype(np.int16)
                for z in turns
            ]
        )
        starts.sort(axis=1)
        L = starts.clip(0, n)
        R = (starts + 10).clip(0, n)
        L[:, 1:] = np.maximum(L[:, 1:], R[:, :-1])
        gain = np.sum(pref[R] - pref[L], axis=1)
        good = gain >= threshold
        if not good.any():
            continue
        starts = starts[good]
        ph = ph[good]
        gain = gain[good]
        starts[starts >= n] = -100
        starts, ix = np.unique(starts, axis=0, return_index=True)
        a = np.full((len(ix), 60), -100, np.int16)
        a[:, 0] = j
        a[:, 1] = gain[ix]
        a[:, 2] = (starts > -100).sum(1)
        a[:, 3 : 3 + starts.shape[1]] = starts
        parts.append(a)
        angles.append(ph[ix])
    return np.vstack(parts), np.hstack(angles)


def matrix(rows, n):
    """Sparse table of union coverage per sample and column."""
    from scipy.sparse import csc_matrix

    cc = np.repeat(np.arange(len(rows), dtype=np.int32), rows[:, 2] * 10)
    dur = rows[:, 3:]
    samples = (dur[dur > -100][:, None] + np.arange(10, dtype=np.int16)).ravel()
    take = (samples >= 0) & (samples < n)
    a = csc_matrix(
        (np.ones(take.sum(), dtype=np.int8), (samples[take], cc[take])), shape=(n, len(rows))
    )
    a.data[:] = 1
    return a


if __name__ == "__main__":
    args = dict(np.load("constants.npz"))
    rows, ph = columns(**args, threshold=28)
    print(rows.shape)
    for i in [28, 30, 31, 32, 34, 36, 38, 40, 41, 45, 50, 60]:
        print(i, (rows[:, 1] >= i).sum())
    np.savez_compressed("cols.npz", r=rows, p=ph)
