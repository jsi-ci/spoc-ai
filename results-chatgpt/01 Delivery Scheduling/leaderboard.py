"""Read only the published score and timestamp fields. No site actions."""

from datetime import datetime, timezone
from pathlib import Path
import json
import urllib.parse
import urllib.request

QUERY = """query {
  challenge(id:"spoc-delivery-scheduling") {
    id name problem(id:"delivery-scheduling") {
      id name udpFile decisionDimension
      solutions(orderBy:score_ASC, firstByUser:true) {score submittedAt}
    }
  }
}"""


def fetch():
    url = "https://api.optimize.esa.int/graphql/?" + urllib.parse.urlencode(
        {"query": QUERY}
    )
    with urllib.request.urlopen(url, timeout=25) as resp:
        data = json.load(resp)
        when = resp.headers.get("Date")
    board = data["data"]["challenge"]["problem"]["solutions"]
    assert board and board == sorted(board, key=lambda item: item["score"])
    return {
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "server_date": when,
        "request_url": url,
        **data,
    }


if __name__ == "__main__":
    dest = Path("leaderboard.json")
    result = fetch()
    dest.write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["retrieved_utc"], result["data"]["challenge"]["problem"]["solutions"][:3]
    )
