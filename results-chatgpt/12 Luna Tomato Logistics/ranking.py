"""Reproduce the public SpOC 4 standings and simulate adding a new entrant.

By default, read the bundled snapshot. The optional --refresh flag makes one
read-only request for leaderboard metadata, with no files or credentials.
"""

import json
import math
from argparse import ArgumentParser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

API = "https://api.optimize.esa.int/graphql/"
CHALLENGE = "spoc-4-luna-tomato-logistics"
BASE = "https://optimize.esa.int/challenge/" + CHALLENGE
QUERY = (
    '{challenge(id:"' + CHALLENGE + '"){name problems{id name difficulty '
    "solutions(orderBy:score_ASC,firstByUser:true){score submittedAt user{id}}}}}"
)
WEIGHTS = {"A_0": 1, "A_1": 1, "A_2": 4 / 3, "A_3": 16 / 9}
BOARD = Path(__file__).with_name("standings.json")


def fetch():
    with urlopen(API + "?" + urlencode({"query": QUERY}), timeout=45) as response:
        payload = json.load(response)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    challenge = payload["data"]["challenge"]
    users, problems = {}, {}
    for problem in challenge["problems"]:
        slug = problem["id"]
        rows = []
        for entry in problem["solutions"]:
            user = entry["user"]["id"]
            rows.append(
                dict(
                    place=len(rows) + 1,
                    score=entry["score"],
                    date=entry["submittedAt"],
                    entrant=users.setdefault(user, len(users) + 1),
                )
            )
        if not all(a["score"] <= b["score"] for a, b in zip(rows, rows[1:])):
            raise ValueError("ESA scores out of order")
        problems[slug] = dict(
            name=problem["name"],
            difficulty=problem["difficulty"],
            page=BASE + "/p/" + slug,
            rows=rows,
        )
    return dict(
        retrieved_utc=datetime.now(timezone.utc).isoformat(),
        name=challenge["name"],
        page=BASE + "/About",
        api=API,
        query=QUERY,
        problems=problems,
        combined_logic="https://optimize.esa.int/static/js/6.66e39f93.chunk.js",
    )


def standings(snapshot, scores=None):
    """Match the ESA About page's weighting and stable descending JS sort.

    For a hypothetical tie, place the new entry after all existing equal
    scores in that problem. Recompute all combined points after displacement.
    """
    scores = {} if scores is None else scores
    totals, results = {}, {}
    for slug, problem in snapshot["problems"].items():
        rows = problem["rows"].copy()
        weight = WEIGHTS[problem["difficulty"]]
        if slug in scores:
            score = float(scores[slug])
            if not math.isfinite(score):
                raise ValueError("Nonfinite score")
            i = sum(r["score"] <= score for r in rows)
            results[slug] = dict(
                score=score,
                estimated_rank=i + 1,
                rank_by_score=1 + sum(r["score"] < score for r in rows),
                equal_public_scores=sum(r["score"] == score for r in rows),
                current_best=rows[0]["score"],
                current_entries=len(rows),
                points=weight * max(10 - i, 0),
            )
            rows.insert(i, dict(entrant="local", score=score))
        for i, row in enumerate(rows[:10]):
            key = row["entrant"]
            totals[key] = totals.get(key, 0) + weight * (10 - i)
    combined = sorted(totals.items(), key=lambda kv: -kv[1])
    return results, [
        dict(place=i + 1, entrant=k, points=s) for i, (k, s) in enumerate(combined)
    ]


def compare(snapshot, scores):
    current = standings(snapshot)[1][:10]
    results, combined = standings(snapshot, scores)
    local = next((r for r in combined if r["entrant"] == "local"), None)
    return dict(
        problems=results,
        combined_current=current,
        combined_estimate=local,
        combined_with_local=combined[:10],
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="replace local snapshot with live metadata",
    )
    for problem_id in ("matching-i", "matching-ii", "trajectory-matching"):
        parser.add_argument("--" + problem_id, type=float, dest=problem_id)
    args = vars(parser.parse_args())
    if args.pop("refresh"):
        BOARD.write_text(json.dumps(fetch(), indent=2) + "\n")
    snapshot = json.loads(BOARD.read_text())
    scores = {k: v for k, v in args.items() if v is not None}
    print(json.dumps(compare(snapshot, scores), indent=2))
