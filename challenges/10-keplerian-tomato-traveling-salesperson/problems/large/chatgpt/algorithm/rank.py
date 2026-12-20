"""Compute hypothetical ESA standings after inserting local results on all boards."""

import csv, json
from collections import defaultdict
from pathlib import Path
from itertools import product

here = Path(__file__).parent
problems = ["small", "medium", "large"]
with (here / "leaderboards.csv").open() as f:
    snapshot = list(csv.DictReader(f))


def combined(orders):
    score = defaultdict(int)
    for names, weight in zip(orders, [9, 12, 16]):
        for i, k in enumerate(names[:10]):
            score[k] += (10 - i) * weight
    return sorted(((s / 9, k) for k, s in score.items()), reverse=True)


def main():
    boards = [[r for r in snapshot if r["board"] == k] for k in problems]
    orders = [[r["user"] for r in board] for board in boards]
    live = combined(orders)
    assert [round(v, 3) for v, _ in live[:10]] == [
        float(r["score"]) for r in snapshot if r["board"] == "combined"
    ]
    print("Public top three", live[:3])
    ranks = []
    for board, name in zip(boards, problems):
        score = json.loads((here / "results" / (name + ".json")).read_text())["score"]
        first = 1 + sum(float(r["score"]) + 0.0005 < score for r in board)
        last = 1 + sum(float(r["score"]) - 0.0005 <= score for r in board)
        ranks.append(range(first, last + 1))
        print(name, score, first, last)
    for choices in product(*ranks):
        orders2 = [row.copy() for row in orders]
        for row, i in zip(orders2, choices):
            row.insert(i - 1, "local")
        overall = combined(orders2)
        print(choices, overall[:3])


if __name__ == "__main__":
    main()
