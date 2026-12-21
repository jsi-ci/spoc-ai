"""Recompute the original public snapshot and both exact-tie placements."""
from fractions import Fraction
import runpy
from common import ROOT,load_json,write_json
from logistics import CID,IDS

def calculate(entrant="chatgpt"):
    e=ROOT/'challenges'/CID/'evidence/chatgpt'
    snapshot=load_json(e/'standings.json');original=load_json(e/'comparison.json')
    scores={pid:load_json(ROOT/'challenges'/CID/'problems'/pid/entrant/'metadata.json')['result']['official_fitness'] for pid in IDS}
    if entrant=='claude':
        for pid in IDS:
            if scores[pid] is None:scores[pid]=float(load_json(ROOT/'challenges'/CID/'problems'/pid/entrant/'reported-result.json')['reported_fitness'])
    model=runpy.run_path(str(e/'ranking.py'));original_recalc=model['compare'](snapshot,scores)
    if entrant=="chatgpt":assert original_recalc==original
    weight={'A_0':Fraction(1),'A_1':Fraction(1),'A_2':Fraction(4,3),'A_3':Fraction(16,9)}
    cases=[]
    for before in (False,True):
        totals={};ranks={}
        for pid,p in snapshot['problems'].items():
            rows=list(p['rows']);score=scores[pid];index=sum((row['score']<score if before else row['score']<=score) for row in rows)
            rows.insert(index,{'entrant':'local','score':score});ranks[pid]=index+1
            for i,r in enumerate(rows[:10]):totals[r['entrant']]=totals.get(r['entrant'],Fraction(0))+weight[p['difficulty']]*(10-i)
        order=sorted(totals,key=totals.get,reverse=True)
        cases.append(dict(tie_policy='before_existing_tie' if before else 'after_existing_tie',problem_ranks=ranks,combined_rank=order.index('local')+1,local_points=float(totals['local']),local_points_exact=str(totals['local']),best_existing_after_insertion=float(max(v for k,v in totals.items() if k!='local'))))
    return dict(checked_on='2026-12-18',matches_original_ranking_calculation=entrant=="chatgpt",original_current_leader_points=original['combined_current'][0]['points'],cases=cases,submitted=False)

if __name__=='__main__':
    import json
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');p.add_argument('--model',choices=['chatgpt','claude'],default='chatgpt');a=p.parse_args()
    r=calculate(a.model)
    if a.write:write_json(ROOT/'challenges'/CID/'evidence'/a.model/'ranking-recalculated.json',r)
    print(json.dumps(r,indent=2))
