"""Pack a run. Re-evaluate the serialized set and merge all worker records."""

import collections
import csv
import json
import sys
import time
from pathlib import Path

from analyze import scan
from esa import combine_scores
from search import LOG_FIELDS, Record
from verify import verify


def finish(run, destination):
    run = Path(run)
    out = Path(destination)
    out.mkdir(exist_ok=True, parents=True)
    rows, n = scan(run)
    assert rows
    points = [p for p, _, _ in rows]
    selected = [v[:27] + list(map(int, v[27:])) for _, _, v in rows]
    obj = [
        dict(
            challenge="spoc-trappist-tour",
            problem="trappist-tour",
            decisionVector=selected,
        )
    ]
    f = out / "best.json"
    f.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    rec = Record(run / "verify_0.csv", "verify", run)
    score, verified = verify(f, rec)
    rec.close()
    # JSON round-trip should leave the objective values unchanged.
    assert abs(score - combine_scores(points)) < 0.001
    assert max(abs(p[0] - q[0]) for p, q in zip(points, verified)) < 1e-5
    totals = collections.Counter()
    records = []
    for path in sorted(run.glob("*.csv")):
        with path.open() as file:
            header = next(file).rstrip().split(",")
            assert header == LOG_FIELDS
            for line in file:
                records.append((float(line.partition(",")[0]), line))
    records.sort(key=lambda t: t[0])
    ids = {tuple(x): j for j, x in enumerate(selected, 1)}
    first = {}
    with (out / "evaluations.csv").open("w", newline="") as file:
        file.write("evaluation,final_member," + ",".join(LOG_FIELDS) + "\n")
        for i, (elapsed, line) in enumerate(records, 1):
            a = next(csv.reader([line]))
            assert len(a) == len(LOG_FIELDS)
            totals[a[1]] += 1
            x = tuple(json.loads(a[-1]))
            assert len(x) == 34
            if a[7] == "ok":
                dv, t, eq, ineq, one = map(float, a[2:7])
                assert eq == 0.0 and ineq <= 0.0
                assert abs(one + max(0.0, 2500 - dv) * max(0.0, 4000 - t)) < 1e-6
            idx = ids.get(x, "")
            if idx:
                first.setdefault(idx, i)
            file.write(f"{i},{idx}," + line)
    with (out / "front.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "member",
                "first_evaluation",
                "delta_v_m_s",
                "days",
                "sequence",
                "exclusive_hypervolume",
            ]
        )
        for j, ((d, t), v) in enumerate(zip(verified, selected)):
            gain = ((verified[j + 1][0] if j + 1 < len(verified) else 2500) - d) * (
                (verified[j - 1][1] if j else 4000) - t
            )
            writer.writerow(
                [j + 1, first[j + 1], d, t, "".join("bcdefgh"[i] for i in v[27:]), gain]
            )
    summary = dict(
        official_score=score,
        leader=-5870436.818,
        advantage=-5870436.818 - score,
        total_evaluations=len(records),
        feasible_before_verification=n,
        phase_counts=totals,
        optimization_start_ns=int((run / "start_ns").read_text()),
        first_call_s=records[0][0],
        last_call_s=records[-1][0],
        packed_ns=time.time_ns(),
    )
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    finish(*sys.argv[1:])
