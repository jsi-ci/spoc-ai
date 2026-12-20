"""Distance-indexed recurrent controller. Alternate cue and command frames."""

import numpy as np

from model import coordinates


def weights(forms, offsets, gain=4, launch=None):
    assert offsets.shape == (30, 30) and np.abs(offsets).max() <= 0.5
    assert np.array_equal(offsets * 16384, np.rint(offsets * 16384))
    coords = coordinates()
    d = coords[:, 2:] - coords[:, :2]
    angles = np.arctan2(d[:, 1], d[:, 0]) / np.pi
    ix = angles.argsort()
    edges = np.round(8192 * (angles[ix][:-1] + angles[ix][1:])) / 16384
    # All nonconstant five-bit words. Each column sums to zero.
    B = 2 * ((np.arange(1, 31)[:, None] >> np.arange(5)) & 1) - 1
    x = np.zeros(19133, "f")
    x[:484] = np.ravel(forms)
    x[-7:] = [1, 1, 3, 3, 3, 3, 3]
    b1, _bc, _bd, b2, b3, bo = np.split(x[484:630], [40, 48, 64, 104, 144])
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
    w1[:29, 3], b1[:29] = 90, -3 * np.arange(1, 30)
    w1[29, 2], w1[29, 0] = 1, -20
    b1[30], w1[30, 0] = 1, -20
    w1[31, 2] = 1
    b1[32] = 1
    # First frame: descending thresholds on bearing. Thereafter: ascending
    # comparisons on remaining distance. No external mission identifier.
    w2[:29, :29] = np.eye(29) * 90
    w2[:29, 29], w2[:29, 30], w2[:29, 32], b2[:29] = -90, 45 * edges, 45 * edges, -90
    w2[29, 30] = w2[30, 31] = 1
    # Quantize bearing before the final sum so the offset adds exactly.
    w2[30, 32], b2[30] = 48, -48
    # q[0:30] alternates between a bipolar one-hot word and a steering
    # command carried by the only active distance interval.
    A = offsets[ix].T / 4
    wr[:30, :30] = A
    wr[:30, 30:35] = 6 * B
    low = -24
    high = 6 * B.sum(1) - 0.75
    wr[:30, 35] = (high - low) / 2
    b3[:30] = (high + low) / 2 + A.sum(1) - 2 - 20
    w3[:30, 29] = -20
    for j in range(30):
        if j:
            w3[j, j - 1] = 1
        else:
            b3[j] += 1
        if j < 29:
            w3[j, j] = -1
        else:
            b3[j] += 1
    # Binary code for the initial bearing sector. On command frames we
    # recover it from the previous bipolar one-hot representation.
    w3[30:35, :29] = -6 * np.diff(B, axis=0).T
    b3[30:35] = 6 * (B[0] + B[-1]) - 15
    w3[30:35, 29] = 15
    wr[30:35, :30] = 32 * B.T
    b3[35], wr[35, 35] = -1, -2
    w3[36, 30] = 1
    # Hold the last command between updates. The first two steps use zero.
    wr[37, :30], b3[37] = 2, 58
    wr[37, 35], wr[37, 38] = -1.75, 0.25
    w3[38, 29] = 1
    bo[:] = [1, 57.5]
    wo[1, :30] = 2
    wo[1, 35:39] = [-1.75, gain, 1, -0.25]
    if launch is not None:
        # A first-turn adjustment in the one unused hidden unit. Between
        # nearby bearings we require the same adjustment to avoid bleed.
        v = np.asarray(launch)[ix] / 2
        assert np.all((np.diff(angles[ix]) > 0.0225) | (np.diff(v) == 0))
        w3[39, :29] = -np.diff(v) / 2
        w3[39, 29] = 1
        b3[39] = (v[0] + v[-1]) / 2 - 1
        wo[1, 39] = 2
        wo[1, 38] -= 1
        bo[1] += 1
    assert np.max(np.abs(x)) <= 100
    return x
