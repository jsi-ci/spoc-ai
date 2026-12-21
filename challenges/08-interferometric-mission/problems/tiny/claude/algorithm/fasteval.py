"""Exact re-implementation of the official fitness (vectorised numpy) + helpers."""
import numpy as np

def chrom_to_states(x, N):
    x = np.asarray(x, float)
    return np.stack([x[k*N:(k+1)*N] for k in range(6)], axis=1)  # (N,6)

def states_to_chrom(S):
    return np.concatenate([S[:, k] for k in range(6)])

def build_L(udp):
    """positions at epoch k = L[k] @ s  (inflation already folded in), (3,3,6)."""
    L = np.zeros((3, 3, 6))
    for k in range(3):
        L[k] = udp.stms[k][:3, :] / (udp.inflation_factor if k else 1.0)
    return L

def cells(udp, S):
    """Return list over epochs of (mask_in, cells int (N,3)) replicating the official code."""
    G = udp.grid_size
    out = []
    for k in range(udp.n_meas):
        d_ic = S * udp.scaling_factor
        p = (udp.stms[k] @ d_ic.T).T[:, :3] / udp.scaling_factor
        if k != 0:
            p = p / udp.inflation_factor
        m = (np.max(p, axis=1) < 1) & (np.min(p, axis=1) > -1)
        c = ((p * G / 2) + int(G / 2)).astype(int)
        out.append((m, c))
    return out

def distinct_diffs(pts2d, G):
    if len(pts2d) == 0:
        return 0
    u = np.unique(pts2d, axis=0)
    d = (u[:, None, :] - u[None, :, :]).reshape(-1, 2)
    return len(np.unique(d[:, 0] * (2 * G) + d[:, 1]))

def epoch_scores(udp, S):
    G = udp.grid_size
    res = []
    for m, c in cells(udp, S):
        c = c[m]
        res.append([distinct_diffs(c[:, [0, 1]], G), distinct_diffs(c[:, [0, 2]], G), distinct_diffs(c[:, [1, 2]], G)])
    return np.array(res)  # (3 epochs, 3 planes) distinct-difference counts

def fitness(udp, x):
    S = chrom_to_states(x, udp.n_sat)
    W = (2 * udp.grid_size - 1) ** 2
    return -epoch_scores(udp, S).sum(axis=1).min() / W
