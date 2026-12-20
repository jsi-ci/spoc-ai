"""Re-score the best JSON with the original ESA UDP and audit all transfers."""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from evaluate import Log, esa, parse

HASHES = {
    "official.py": "51cc148f83585066d2202d4fc18e44484013076acac24931aff53176ca26c892",
    "data/spoc/mining/candidates.txt": "3f11d48047989efc28d1a7a3faa900a6706ee860e4aa9fd515974f05da784df3",
}


def verify(path, folder):
    for name, digest in HASHES.items():
        if sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise RuntimeError(f"Unexpected file digest for {name}")
    ids, a, s = parse(Path(path).read_text())
    assert len(ids) == len(a) == len(s) and len(ids) == len(set(ids))
    assert a[0] == 0 and 0 <= s[0] <= 60 and a[-1] < 1827
    assert min(s[1:]) >= 1 and max(s) <= 60 and min(np.diff(a) - s[:-1]) >= 0.1
    log = Log(folder)
    j, num = log.score((ids, a, s), "verification/official")
    f = 1.0
    total = np.zeros(4)
    state = []
    rows = []
    for k, i in enumerate(ids):
        mat = esa.asteroid_materials[i]
        dv = 0.0
        amount = 0.0
        tof = 0.0
        if k:
            t = esa.T_START.mjd2000
            tof = a[k] - a[k - 1] - s[k - 1]
            x, u = esa.asteroids[ids[k - 1]].eph(t + a[k - 1] + s[k - 1])
            y, v = esa.asteroids[i].eph(t + a[k])
            leg = esa.pk.lambert_problem(
                r1=x,
                r2=y,
                tof=tof * esa.pk.DAY2SEC,
                mu=esa.MU_TRAPPIST,
                cw=False,
                max_revs=0,
            )
            dv = np.linalg.norm(np.subtract(u, leg.get_v1()[0])) + np.linalg.norm(
                np.subtract(v, leg.get_v2()[0])
            )
            f -= dv / 10000.0
            assert f >= 0.0 and np.isfinite(dv), (k, i, f)
            state.append(f)
            amount = min(esa.asteroid_masses[i], s[k] / 30)
            total[mat] += amount
        before = f
        if mat == 3:
            f = min(1.0, f + amount)
        rows.append([k, i, mat, a[k], s[k], tof, dv, before, f, amount, *total[:3]])
    assert abs(j - min(total[:3])) < 1.0e-12
    x = esa.convert_to_chromosome([*a, *s, *ids])
    assert np.array_equal(np.sort(x[20000:]), np.arange(10000))
    folder = Path(folder)
    (folder / "chromosome.json").write_text(
        json.dumps(x.tolist(), separators=(",", ":")) + "\n"
    )
    with (folder / "route.csv").open("w") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "stop",
                "asteroid_id",
                "type",
                "arrival_day",
                "stay_days",
                "flight_days",
                "delta_v_m_s",
                "tank_before_harvest",
                "tank_after_harvest",
                "yield",
                "total_0",
                "total_1",
                "total_2",
            ]
        )
        writer.writerows(rows)
    report = dict(
        official_score=-j,
        minimum_yield=j,
        material_totals=total[:3].tolist(),
        stops=len(ids),
        legs=len(ids) - 1,
        harvest_counts=np.bincount(
            esa.asteroid_materials[ids[1:]], minlength=4
        ).tolist(),
        start_stay_days=s[0],
        last_arrival_day=a[-1],
        last_stay_days=s[-1],
        smallest_arrival_reserve_m_s=min(state) * 10000,
        total_delta_v_m_s=sum(row[6] for row in rows),
        shortest_flight_days=min(np.diff(a) - s[:-1]),
        evaluation=num,
    )
    print(json.dumps(report, indent=2))
    (folder / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", nargs="?", default="best.json")
    p.add_argument("--folder", default="verification")
    args = p.parse_args()
    verify(**vars(args))
