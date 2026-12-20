"""Combine the original run and final replay per problem on a common clock."""

import csv
from decimal import Decimal
from pathlib import Path
import argparse

HOME = Path(__file__).resolve().parent


def export(name, dest):
    start = Decimal((HOME / "results" / "started.txt").read_text().strip())
    count = 0
    with (dest / (name + "_evaluations.csv")).open("w", newline="") as out:
        for folder in ["results", "recheck"]:
            path = HOME / folder
            delta = Decimal((path / "started.txt").read_text().strip()) - start
            with (path / name / "evaluations.csv").open() as source:
                reader = csv.DictReader(source)
                if not count:
                    writer = csv.DictWriter(
                        out,
                        reader.fieldnames + ["run", "run_evaluation", "run_elapsed_s"],
                    )
                    writer.writeheader()
                offset = count
                for row in reader:
                    count += 1
                    row.update(
                        run=folder,
                        run_evaluation=row["evaluation"],
                        run_elapsed_s=row["elapsed_s"],
                    )
                    row["evaluation"] = count
                    row["elapsed_s"] = f"{Decimal(row['elapsed_s']) + delta:.6f}"
                    key = "permutation_or_refs"
                    if row[key].startswith("@"):
                        row[key] = "@" + str(offset + int(row[key][1:]))
                    elif row["stage"] in {"population", "verified"}:
                        row[key] = " ".join(
                            str(offset + int(x)) for x in row[key].split()
                        )
                    writer.writerow(row)
    print(name, count)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path, default=Path("combined"))
    dest = parser.parse_args().destination
    dest.mkdir(exist_ok=True, parents=True)
    for problem in ["small", "medium", "large"]:
        export(problem, dest)
