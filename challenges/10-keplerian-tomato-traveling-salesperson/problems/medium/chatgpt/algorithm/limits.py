"""Time-reversal diagnostics for the Medium high-altitude arc.
Construct partial suffixes only, with the final deadline fixed in advance.
"""

import numpy as np
from search import block, Prefix
import timing as T
import stages as s
import multiprocessing as mp
import sys


def back(Tgoal):
    s.init()
    x = s.x.copy()
    x[:, 3:6] *= -1
    x[:, 5] -= 86400 * np.sqrt(4.9048695e12 / x[:, 0] ** 3) * Tgoal
    T.K.configure(len(x), x.ctypes.data, T.minimum)


def calc(args):
    goal, a, b = args
    back(goal)
    p = block(s.l[-1], [Prefix([], [], [], True)], 150, 6)
    p = block(s.h[a:][::-1], p, 480, 8, 0, 0, 11, False, False, 0.55, 0.18)
    if not p:
        return []
    q = block(s.h[b:a][::-1], p, 180, 10, 10, 0, 12, False, True, 0.85, 0.0)
    print(
        goal,
        a,
        b,
        [(z.spare, z.last, round(goal - z.t, 3)) for z in s.top(q, 3)],
        flush=True,
    )
    return q


if __name__ == "__main__":
    goal = float(sys.argv[1])
    with mp.Pool(5) as pool:
        z = pool.map(calc, [(goal, a, b) for a in range(96, 101) for b in [74, 71]])
    for i, b in enumerate([74, 71]):
        s.tofile(z[i::2], "suffix" + str(b))
