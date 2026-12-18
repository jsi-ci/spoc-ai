"""Read-only, score-only snapshot from ESA's public challenge page."""

from pathlib import Path
import json
import urllib.request
import datetime

QUERY = """query Problem($challengeId: String!) {
  challenge(id: $challengeId) {
    id name
    problems {
      id name objectives decisionDimension difficulty
      solutions(orderBy: score_ASC, firstByUser: true) {
        score submittedAt user { username deleted }
      }
    }
  }
}"""
if __name__ == "__main__":
    body = json.dumps(
        {"query": QUERY, "variables": {"challengeId": "spoc-3-torso-decompositions"}}
    )
    url = "https://api.optimize.esa.int/graphql/"
    req = urllib.request.Request(
        url, data=body.encode(), headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
        stamp = resp.headers.get("Date")
    assert not data.get("errors")
    boards = data["data"]["challenge"]["problems"]
    assert len(boards) == 3
    for board in boards:
        print(board["id"], len(board["solutions"]), board["solutions"][0]["score"])
    path = Path(__file__).with_name("refreshed.json")
    path.write_text(json.dumps(data, indent=2))
    print("ESA response", stamp)
    print("Retrieved", datetime.datetime.now(datetime.timezone.utc).isoformat())
