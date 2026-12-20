"""Refresh a public leaderboard snapshot in a NEW file. Read only."""
from datetime import datetime, timezone
from pathlib import Path
import json
import sys
import time
from urllib.request import Request, urlopen
from urllib.parse import urlencode

URL = "https://api.optimize.esa.int/graphql/"
QUERY = """query Problem($challengeId: String!) {
  challenge(id: $challengeId) {
    id name problems {
      id name objectives decisionDimension difficulty baseline udpFile
      solutions(orderBy: score_ASC, firstByUser: true) {
        score submittedAt user { id }
      }
    }
  }
}"""
ARGS = {"query": QUERY, "variables": {"challengeId": "spoc-3-interferometric-mission"}}


def fetch():
    for attempt in range(4):
        if attempt % 2:
            req = URL + "?" + urlencode({"query": QUERY, "variables": json.dumps(ARGS["variables"])})
        else:
            req = Request(URL, json.dumps(ARGS).encode(), headers={"Content-Type": "application/json"})
        try:
            with urlopen(req, timeout=20) as response:
                data = json.load(response)
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    if data.get("errors"):
        raise ValueError(data["errors"])
    result = data["data"]["challenge"]
    result.update(time_utc=datetime.now(timezone.utc).isoformat(), url=URL, query=ARGS)
    users = {}
    for problem in result["problems"]:
        for row in problem["solutions"]:
            row["user"] = users.setdefault(row["user"]["id"], len(users)+1)
    return result


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("refreshed.json")
    snapshot = fetch()
    with path.open("x", encoding="utf-8") as file:
        json.dump(snapshot, file, indent=2)
