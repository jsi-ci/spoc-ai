#!/usr/bin/env python3
"""Check every public-best reference against archived leaderboard evidence.
The two supplied screenshots corroborate the displayed precision only. Their
score lists are manual transcriptions of the visible ranked rows.
"""
from pathlib import Path
import argparse,csv,hashlib,json,math
from common import ROOT

def audit(root=ROOT):
    root=Path(root)
    with (root/'results/summary.csv').open(newline='',encoding='utf-8') as f:
        grouped={}
        for row in csv.DictReader(f):
            key=(row['challenge'],row['problem_id']);v=float(row['archived_public_best'])
            if key in grouped and grouped[key]!=v:raise ValueError(f'Inconsistent reference: {key}')
            grouped[key]=v
    def obj(p):return json.loads(p.read_text(encoding='utf-8'))
    def scores_of(seq):return [float(r['score']) for r in seq]
    def csv_rows(p):
        with p.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
    def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    result=[]
    for (cid,pid),public in grouped.items():
        n=int(cid[:2]);c=root/'challenges'/cid;pr=c/'problems'/pid
        transcribed=None
        if n==1:f=pr/'chatgpt/provenance/leaderboard.json';scores=scores_of(obj(f)['data']['challenge']['problem']['solutions'])
        elif n==2:f=pr/'claude/evidence/leaderboard.csv';scores=scores_of(csv_rows(f))
        elif n==3:f=pr/'chatgpt/evidence/records/leaderboard.json';scores=scores_of(obj(f)['data']['challenge']['problem']['solutions'])
        elif n in (4,6):
            f=pr/'leaderboard/snapshot.png';transcribed=pr/'leaderboard/displayed-scores.csv';rows=csv_rows(transcribed)
            if [int(r['rank']) for r in rows]!=list(range(1,11)):raise ValueError(f'Unexpected displayed ranks: {cid}')
            scores=scores_of(rows)
            if scores!=sorted(scores):raise ValueError(f'Displayed rows not in rank order: {cid}')
        elif n==5:f=pr/'chatgpt/evidence/leaderboard.csv';scores=scores_of(csv_rows(f))
        elif n in (7,8):
            f=pr/'chatgpt/evidence/boards.json';key=pid if n==7 else {'tiny':'tiny-observatory-in-dro','dro':'large-observatory-in-dro','halo':'large-observatory-in-halo'}[pid]
            scores=scores_of(next(r for r in obj(f)['problems'] if r['id']==key)['solutions'])
        elif n==9:f=c/'evidence/chatgpt/standings/scores.json';scores=scores_of(next(r for r in obj(f)['data']['challenge']['problems'] if r['id']==pid+'-graph')['solutions'])
        elif n==10:f=c/'evidence/chatgpt/leaderboards.csv';scores=scores_of(r for r in csv_rows(f) if r['board']==pid)
        elif n==11:f=pr/'chatgpt/evidence/leaderboard.json';scores=scores_of(obj(f)['data']['challenge']['problem']['solutions'])
        elif n==12:f=c/'evidence/chatgpt/standings.json';scores=scores_of(obj(f)['problems'][pid]['rows'])
        else:raise ValueError(f'Unknown challenge: {cid}')
        minimum=min(scores)
        if not math.isclose(minimum,public,rel_tol=0,abs_tol=1e-8):raise ValueError(f'Reference mismatch: {cid}/{pid}: {minimum} vs {public}')
        row=dict(challenge=cid,problem=pid,public_best=public,archived_evidence=str(f.relative_to(root)),source_sha256=digest(f),evidence_type='archived_score_list' if transcribed is None else 'leaderboard_screenshot',scores=sorted(scores),minimum=minimum)
        if transcribed is None:row['entries']=len(scores)
        else:
            row.update(displayed_rows=len(scores),transcription=str(transcribed.relative_to(root)),transcription_sha256=digest(transcribed),note='Author-supplied leaderboard screenshot corroborates the public best at displayed precision; ten visible rows transcribed, with no assumption about undisplayed rows.')
            if n==6:row['additional_reported_precision']=273.3348211950215
        result.append(row)
    if len(result)!=22:raise ValueError(f'Expected 22 boards; found {len(result)}')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'results/public-best-evidence.json');args=p.parse_args()
    result=audit();args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(f'Checked {len(result)} boards ({sum(r["evidence_type"]=="leaderboard_screenshot" for r in result)} screenshots). All reference minima match.')
