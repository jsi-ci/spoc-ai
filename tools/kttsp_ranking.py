"""Recalculate the archived hypothetical KTTSP ranks with displayed precision."""
import csv,itertools,collections,json
from common import ROOT,load_json
from kttsp import CID,IDS

def calculate(model="chatgpt"):
    root=ROOT/'challenges'/CID
    with (root/'evidence/chatgpt/leaderboards.csv').open(newline='') as f:snapshot=list(csv.DictReader(f))
    boards=[[r for r in snapshot if r['board']==pid] for pid in IDS]
    orders=[[r['user'] for r in b] for b in boards]
    def points(orders):
        result=collections.defaultdict(int)
        for board,weight in zip(orders,(9,12,16)):
            for idx,user in enumerate(board[:10]):result[user]+=(10-idx)*weight
        return sorted(result.values(),reverse=True),result
    original,_=points(orders)
    assert [round(v/9,3) for v in original[:10]]==[float(r['score']) for r in snapshot if r['board']=='combined']
    ranges=[]
    for pid,board in zip(IDS,boards):
        score=load_json(root/'problems'/pid/model/'original-best.json')['score']
        ranges.append(range(1+sum(float(r['score'])+.0005<score for r in board),2+sum(float(r['score'])-.0005<=score for r in board)))
    cases=[]
    for ranks in itertools.product(*ranges):
        order_copy=[row.copy() for row in orders]
        for board,r in zip(order_copy,ranks):board.insert(r-1,'<local>')
        _,p=points(order_copy);mine=p.pop('<local>');best=max(p.values())
        cases.append(dict(problem_ranks=dict(zip(IDS,ranks)),local_points=mine/9,recalculated_public_leader_points=best/9,combined_rank=1+sum(v>=mine for v in p.values())))
    return dict(public_leader_points=original[0]/9,precision_assumption='Public scores displayed to nearest 0.001 day. Consider every rank compatible with the rounding intervals.',cases=cases)
if __name__=='__main__':print(json.dumps(calculate(),indent=2))
