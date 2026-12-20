"""Estimate rankings against the public ESA data in the adjacent scores.json.

Usage: python compare.py SMALL MEDIUM LARGE    (positive hypervolumes)
No network, no submissions. An exact tie places the hypothetical user last.
"""

from pathlib import Path
import argparse
import json

BOARDS = ("small", "medium", "large")
WEIGHTS = {"A_1": 9, "A_2": 12, "A_3": 16}  # ninths of a point
ME = "<local>"


def combined(boards):
    totals = {}
    for problem in boards.values():
        for rank, record in enumerate(problem["solutions"][:10], 1):
            user = record["user"]["username"]
            points = WEIGHTS[problem["difficulty"]] * (11 - rank)
            totals[user] = totals.get(user, 0) + points
    return totals


def compare(hv, path=Path(__file__).with_name("scores.json")):
    """Return scores and rankings as if inserted alongside existing users."""
    boards = {
        item["id"].removesuffix("-graph"): item
        for item in json.loads(path.read_text())["data"]["challenge"]["problems"]
    }
    old = combined(boards)
    result = {}
    for name in BOARDS:
        rows = boards[name]["solutions"]
        value = -hv[name]
        rank = 1 + sum(row["score"] <= value for row in rows)
        result[name] = dict(
            public_best=rows[0]["score"],
            users=len(rows),
            score=value,
            rank=rank,
            ties=sum(row["score"] == value for row in rows),
        )
        rows.insert(rank - 1, {"score": value, "user": {"username": ME}})
    new = combined(boards)
    value = new.pop(ME, 0)
    result["combined"] = dict(
        public_best=max(old.values()) / 9,
        score=value / 9,
        rank=1 + sum(v >= value for v in new.values()) if value else None,
        ties=sum(v == value for v in new.values()),
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for graph in BOARDS:
        parser.add_argument(graph, type=int, help="Positive hypervolume")
    print(json.dumps(compare(vars(parser.parse_args())), indent=2))
