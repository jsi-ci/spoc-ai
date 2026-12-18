"""Initial assignment based on the parabolic delta-v at periapsis."""

from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment

base = Path(__file__).resolve().parents[1]


def data(f):
    return np.loadtxt(base / "official" / (f + "_orbits.txt"))[:, 1:]


E, M = data("Earth"), data("Moon")


def cost(m, x):
    a, e, i = x.T
    r = a * (1 - e)
    return np.sqrt(2 * m / r) - np.sqrt(m * (2 / r - 1 / a))


de = cost(398600435507000.0, E)
dl = cost(4902800118000.0, M)


def pairing():
    v = 5000 * np.exp(-(de[:, None] + dl[None, :]) / (311 * 9.80665)) - 500
    inc = np.sin(E[:, 2]) * np.sqrt(2 * E[:, 0] * (1 - E[:, 1]) / 3.84405e8)
    penalty = np.maximum(0, inc[:, None] * 1.3 - np.sin(M[:, 2]))
    return linear_sum_assignment(-v + 700 * penalty**2)[1]


if __name__ == "__main__":
    np.savetxt(
        base / "trajectory/pairs.txt", np.c_[np.arange(400), pairing()], fmt="%d"
    )
