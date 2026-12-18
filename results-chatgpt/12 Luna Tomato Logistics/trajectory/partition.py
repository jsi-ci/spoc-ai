"""Assignment taking the sparse, very low-throughput route classes into account."""

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

from trajectory.bridge import ml
from trajectory.load import udp_module as u
from trajectory.pairs import E, M, de, dl
from trajectory.score import rates


def choose(folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    g = u.pk.G0 * 311
    slow = np.flatnonzero(rates.max(0) < 4.0)
    mid = np.flatnonzero((rates.max(0) >= 4) & (rates.max(0) < 8.0))
    small = np.where(rates.max(1) < 20.0)[0]
    # Choose the high daily capacities available within the restricted lunar group.
    i, j = linear_sum_assignment(
        rates[np.ix_(small, slow)] * 198 + 0.35 * (dl[small, None] - 518), maximize=True
    )
    capped = small[i]
    remain = np.setdiff1d(small, capped)
    # Reserve 34 direct flights at small inclination for the middle group.
    i, j = linear_sum_assignment(
        rates[np.ix_(remain, mid)] + 0.02 * (dl[remain, None] - 518), maximize=True
    )
    quick = remain[i]
    v = de[:, None] + dl[None, :]
    I = E[:, 2:3]
    R = E[:, 0:1] * (1 - E[:, 1:2]) / u.L
    high = E[:, 0:1] > 4e7
    gain = (
        121
        + 8 * np.sin(M[:, 2])
        - 12 * np.maximum(0, I - 0.85)
        + 9 * (M[:, 0] > 3e6) * (M[:, 1] < 0.1)
        + 113 * high
    )
    # Prefer low-inclination Earth orbits on fast direct transfers.
    vinf2 = 1 + 2 * R - 2 * np.sqrt(2 * R) * np.cos(I)
    esc = np.sqrt(2 * ml / (M[:, 0] * (1 - M[:, 1]) / u.L))
    direct = u.V * (np.sqrt(esc**2 + vinf2 - 0.054) - esc) - 112.0
    cost = 5000 * np.exp(-(v - gain) / g) - 500
    cost[:, quick] = 5000 * np.exp(-(v + direct)[:, quick] / g) - 500
    cost[:, capped] = 690.0
    restrict = np.sin(I) * np.sqrt(2 * R) * 1.25 > np.sin(M[:, 2])
    cost[:, capped] -= restrict[:, capped] * 100
    a, b = linear_sum_assignment(cost, maximize=True)
    pairs = np.c_[a, b]
    mask = np.isin(b, capped)
    directmask = mask | np.isin(b, quick)
    tab = {
        "pairs": pairs,
        "sprint": pairs[mask],
        "direct": pairs[directmask],
        "capture": pairs[~directmask],
    }
    for f, arr in tab.items():
        np.savetxt(folder / (f + ".txt"), arr, fmt="%d")
        print(
            f,
            len(arr),
            np.round(np.percentile(E[arr[:, 0], 2], [0, 20, 50, 80, 100]), 3),
        )
    for k in range(4):
        np.savetxt(folder / f"part{k}.txt", tab["capture"][k::4], fmt="%d")
    return tab


if __name__ == "__main__":
    choose(sys.argv[1])
