"""Reproduce the ESA challenge combined table, optionally inserting a new entrant.

Run with three minimization scores (tiny DRO, large HALO, large DRO).
This script reads scores.json only, without contacting any server.
"""
from pathlib import Path
import collections
import json
import sys
import math

STANDINGS = Path(__file__).with_name("scores.json")
WEIGHTS = {"A_0": 1, "A_1": 1, "A_2": 4 / 3, "A_3": 16 / 9}


def estimate(scores=None):
    """Return original or hypothetical combined standings and individual ranks.

    A new exact tie is inserted after all existing equals, following the
    chronological ordering observed on the tiny DRO board. No tie guarantee.
    """
    if scores is not None and (len(scores) != 3 or not all(map(math.isfinite, scores))):
        raise ValueError("Expected three finite objectives in tiny / HALO / DRO order")
    boards = json.loads(STANDINGS.read_text())["problems"]
    assert [b["id"] for b in boards] == [
        "tiny-observatory-in-dro", "large-observatory-in-halo", "large-observatory-in-dro"
    ]
    combined = collections.defaultdict(float)
    ranks = {}
    for i, board in enumerate(boards):
        rows = list(board["solutions"])
        if scores is not None:
            v = scores[i]
            first = 1 + sum(r["score"] < v for r in rows)
            last = 1 + sum(r["score"] <= v for r in rows)
            ranks[board["id"]] = dict(score_rank=first, estimated_row=last, score=v)
            rows.insert(last - 1, dict(user="local", score=v))
        for index, row in enumerate(rows[:10]):
            combined[row["user"]] += WEIGHTS[board["difficulty"]] * (10 - index)
    return sorted(combined.items(), key=lambda entry: -entry[1])[:10], ranks


if __name__ == "__main__":
    table, ranks = estimate(list(map(float, sys.argv[1:])) or None)
    for problem, result in ranks.items():
        print(problem, result)
    print("Combined board, anonymized")
    for row, (user, points) in enumerate(table, 1):
        print(f"{row:2d}  {str(user):>5}  {points:.12f}")
