"""Generate one valid chromosome using only network inputs available on the rover."""

import numpy as np


def coordinates():
    return np.loadtxt("data/spoc2/morphing/coordinates.txt", dtype="f")[:, 1:]


def masks(par):
    """Construct masks from level, forward slope, lateral slope, curvature."""
    par = np.asarray(par, dtype="f").reshape(-1, 4, 4)
    y, x = np.mgrid[5:-6:-1, -5:6].astype("f")
    basis = np.stack([np.ones_like(x), y, x, (x * x + y * y) / 20])
    return (par @ basis.reshape(4, 121)).reshape(-1, 4, 11, 11)


def chromosome(forms, gain=4.0, offsets=None):
    """Ten distance bands, 30 possible memories of initial target bearing."""
    a = coordinates()
    b = a[:, 2:] - a[:, :2]
    theta = np.arctan2(b[:, 1], b[:, 0]) / np.pi
    order = theta.argsort()
    edges = (theta[order][1:] + theta[order][:-1]) / 2
    offsets = np.zeros((30, 10)) if offsets is None else np.asarray(offsets)
    # Codes are binary fractions, so cumulative sums of differences are exact.
    assert offsets.shape == (30, 10) and np.max(np.abs(offsets)) <= 0.5
    assert np.allclose(offsets * 16384, np.rint(offsets * 16384), atol=0, rtol=0)
    x = np.zeros(19133, "f")
    x[:484] = np.asarray(forms).ravel()
    x[-7:] = [1, 1, 3, 3, 3, 3, 3]
    b1, _bc, _bd, _b2, b3, bo = np.split(x[484:630], [40, 48, 64, 104, 144])
    w1, _wc, _wd, _wm, w2, w3, wr, wo = [
        a.reshape(s)
        for a, s in zip(
            np.split(x[630:-7], np.cumsum([360, 968, 2048, 10240, 1600, 1600, 1600])),
            [
                (40, 9),
                (8, 121),
                (16, 128),
                (40, 256),
                (40, 40),
                (40, 40),
                (40, 40),
                (2, 40),
            ],
        )
    ]
    # Pass along the signed angular error, latch the initial bearing by
    # comparisons to the midpoints between consecutive training bearings.
    w1[0, 2] = w2[0, 0] = w3[0, 0] = 1
    wo[1, 0] = gain
    w1[1:30, 2], b1[1:30] = 100, -100 * edges
    w2[1:30, 1:30] = np.eye(29) * 100
    w3[1:30, 1:30] = np.eye(29)
    wr[1:30, 1:30] = np.eye(29) * 2
    # Relative distance thresholds and indicator of a non-initial step.
    w1[30:39, 3], b1[30:39] = 100, -10 * np.arange(1, 10)
    w2[30:39, 30:39] = np.eye(9) * 100
    w1[39, 0], b1[39], w2[39, 39] = 20, -1, 1
    # All but one of the band units saturate at -1.
    for j in range(10):
        v = 2 * offsets[order, j]
        wr[30 + j, 1:30] = np.diff(v) / 2
        b3[30 + j] = (v[0] + v[-1]) / 2 - 4
        if j:
            w3[30 + j, 29 + j] = 2
        else:
            b3[30 + j] += 2
        if j < 9:
            w3[30 + j, 30 + j] = -2
        else:
            b3[30 + j] += 2
    wo[1, 30:] = 0.5
    # Cancel the initial midpoint contribution in the top band.
    initial = offsets[order[0], 9] + offsets[order[-1], 9]
    w3[39, 39] = initial / 2
    b3[39] -= initial / 2
    bo[1] = 4.5
    bo[0] = 1
    return x.tolist()
