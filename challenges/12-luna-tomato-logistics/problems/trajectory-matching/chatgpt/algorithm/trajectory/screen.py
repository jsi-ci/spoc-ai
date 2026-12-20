"""Re-use a single event-detecting integrator to prefilter individual legs."""

import heyoka as hy
import numpy as np

from trajectory.load import udp_module as u
from trajectory.pairs import E, M
from trajectory.seeds import par

hy.set_nthreads(1)


class Screen:
    def __init__(self):
        dyn = u.bcp_dyn()
        x, y, z = [k for k, _ in dyn[:3]]

        def cb(ta, t, sgn):
            self.hit = True

        a = hy.nt_event(
            (x + hy.par[0]) ** 2
            + y**2
            + z**2
            - (u.pk.EARTH_RADIUS + 99000) ** 2 / u.L**2,
            callback=cb,
        )
        b = hy.nt_event(
            (x - 1 + hy.par[0]) ** 2 + y**2 + z**2 - (1737400.0 + 30000) ** 2 / u.L**2,
            callback=cb,
        )
        self.ta = hy.taylor_adaptive(dyn, tol=1.0e-16, nt_events=[a, b])
        self.ta.pars[:] = par

    def error(self, row):
        j, k = map(int, row[:2])
        self.hit = False
        ta = self.ta
        ta.time = float(row[3])
        ta.state[:] = row[4:10]
        ta.state[3:] += row[10:13]
        for dt, dv_ in zip(row[19:], (row[13:16], row[16:19])):
            ta.propagate_for(float(dt))
            ta.state[3:] += dv_
        if self.hit:
            return 1.0
        a = u.state2earth([row[4:7], row[7:10]])
        b = u.state2moon([ta.state[:3], ta.state[3:]])[:3]
        return max(
            np.max(np.abs((a - E[j]) / [u.L, 1.0, 1.0])),
            np.max(np.abs((b - M[k]) / [u.L, 1.0, 1.0])),
        )
