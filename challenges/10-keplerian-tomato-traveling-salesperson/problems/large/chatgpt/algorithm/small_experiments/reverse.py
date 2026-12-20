"""Re-run the subset DP from a proposed deadline by reversing the two-body motion."""

import argparse
import timing as t
import numpy as np
from sm_dp import Search


class Reverse(Search):
    def __init__(self, x, level, deadline, cross_limit=0.51):
        # Rotate by pi around the x axis at the same time as time reversal.
        # This leaves the inclination unchanged, and flips node and periapsis.
        n = np.sqrt(4.9048695e12 / x[:, 0] ** 3) * 86400.0
        y = x.copy()
        y[:, 3:6] *= -1.0
        y[:, 5] -= n * deadline
        t.K.configure(len(x), y.ctypes.data, t.minimum)
        self.deadline = deadline
        super().__init__(y, level, deadline, cross_limit)
        self.states = []

    def extend(self, prefix, j, special):
        if len(prefix[1]) < 48:
            return super().extend(prefix, j, special)
        current, route, deps, durations = prefix
        d, u = t.leg(route[-1], j, current, self.level + 10 * special)
        if d > 1e5:
            return None
        # Include every attempted complete vector, even ones that miss the
        # deadline and have a negative starting epoch in forward time.
        order = (j,) + tuple(reversed(route))
        dep = [
            self.deadline - dt - f
            for dt, f in zip((d,) + deps[::-1], (u,) + durations[::-1])
        ]
        tof = (u,) + durations[::-1]
        score = t.record(
            "small", order, dep, tof, f"reverse-dp-{self.level}-{self.deadline}"
        )
        self.best = min(self.best, score)
        self.complete += 1
        return None

    def update(self, table, key, prefix):
        super().update(table, key, prefix)
        if prefix is not None and len(prefix[1]) >= 36:
            self.states.append(prefix)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--level", type=int, default=1)
    p.add_argument("--deadline", type=float, default=101.21)
    args = p.parse_args()
    t.start()
    solver = Reverse(t.setup("small"), args.level, args.deadline)
    solver.search()
    for prefix in sorted(solver.states, key=lambda a: (-len(a[1]), a[0]))[:5]:
        print("deepest partial", len(prefix[1]), prefix[0], prefix[1])
