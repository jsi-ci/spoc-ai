"""Reconstruct cumulative archive milestones without any new tour evaluation."""

import sys
import csv
from itertools import groupby
from archive import select
from esa import combine_scores


def report(src, dest):
    archive = []
    with open(src) as f, open(dest, "w", newline="") as out:
        w = csv.writer(out)
        w.writerow(
            [
                "phase",
                "number_scored",
                "first_elapsed_s",
                "last_elapsed_s",
                "cumulative_best_set_score",
            ]
        )
        for phase, batch in groupby(csv.DictReader(f), key=lambda r: r["phase"]):
            n = 0
            for row in batch:
                if n == 0:
                    start = row["elapsed_s"]
                n += 1
                if row["status"] == "ok":
                    archive.append([float(row["delta_v_m_s"]), float(row["days"])])
            if phase == "verify":
                pop = archive[-n:]
            else:
                pop = [archive[j] for j in select(archive)]
            w.writerow([phase, n, start, row["elapsed_s"], combine_scores(pop)])
            archive = [archive[j] for j in select(archive, k=len(archive))]


if __name__ == "__main__":
    report(*sys.argv[1:])
