"""Recount saved public scores, not competitor decision vectors."""
import json, math, sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
root=Path(sys.argv[1])
def rd(f): return json.loads((root/f).read_text())
records={}
def add(id,rows,origin):
    scores=[float(r["score"]) for r in rows]
    records[id]={"snapshot":origin,"public_best":min(scores),"count":len(scores),"scores":sorted(scores)}
f="01 Delivery Scheduling/leaderboard.json"; o=rd(f); add("delivery-scheduling",o["data"]["challenge"]["problem"]["solutions"],f)
f="03 Mining/records/leaderboard.json";o=rd(f);add("mine-the-belt",o["data"]["challenge"]["problem"]["solutions"],f)
f="08 Interferometric Mission/boards/scores.json"
for p in rd(f)["problems"]:add(p["id"],p["solutions"],f)
f="09 Torso Decompositions/standings/scores.json"
for p in rd(f)["data"]["challenge"]["problems"]:add(p["id"],p["solutions"],f)
f="12 Luna Tomato Logistics/standings.json"
for id,p in rd(f)["problems"].items():add(id,p["rows"],f)
for p in json.loads((P/"docs/data.json").read_text())["problems"]:
    id=p["id"]
    if id not in records: continue
    r=records[id]; a=float(p["local_numeric"]); b=float(p["public_numeric"])
    assert math.isclose(r["public_best"],b,abs_tol=0.00051,rel_tol=0)
    # Exact unrounded values, where independently replayed, supersede rounded report values.
    replay=P/"docs/replay"/(id+".json")
    if replay.exists(): a=json.loads(replay.read_text())["score"]
    equals=sum(math.isclose(a,s,rel_tol=0,abs_tol=1e-10) for s in r["scores"])
    better=sum(s<a and not math.isclose(s,a,rel_tol=0,abs_tol=1e-10) for s in r["scores"])
    r.update(rank_min=better+1,rank_max=better+equals+1)
(P/"docs/leaderboard-audit.json").write_text(json.dumps(records,indent=2)+"\n")
print("Checked full archived score lists for",len(records),"problems.")
