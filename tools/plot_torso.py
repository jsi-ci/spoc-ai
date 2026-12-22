"""Audit raw Torso records and regenerate population convergence and Pareto figures."""
import argparse,base64,csv,struct,zlib,collections
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import ROOT,load_json,sha256,check_sha
from torso import CID,IDS,NODES
def area(pairs,n):
 prev=n;a=0
 for t,w in sorted(pairs):
  a+=max(prev-w,0)*(n-t);prev=min(prev,w)
 return -a
def audit(path,pop,ref,n):
 rows={};orders={};stats=collections.Counter();distinct_orders={};distinct_vectors=set();convergence=[];best=0;last=0
 with path.open() as f:
  for i,r in enumerate(csv.DictReader(f),1):
   tstamp=float(r['elapsed_s']);stage=r['stage'];score=float(r['score']);rep=r['permutation_or_refs']
   assert i==int(r['evaluation']) and tstamp>=last;last=tstamp;stats[stage]+=1
   if stage in ('population','verified'):
    refs=list(map(int,rep.split()));assert 1<=len(refs)<=20 and all(j<i for j in refs)
    assert all(rows[j][2]==('search' if stage=='population' else 'official') for j in refs)
    assert area([rows[j][:2] for j in refs],n)==score
    if stage=='population' and score<best:
     best=score;convergence.append((i,tstamp,score,'population'))
    if stage=='verified':
     convergence.append((i,tstamp,score,'verified'))
   else:
    t,w=int(r['threshold']),int(r['width']);assert 0<=t<n and 0<=w<=501 and score==-(n-t)*(n-w)
    if rep.startswith('@'):
     j=int(rep[1:]);assert j<i;order=orders[j]
    else:
     raw=zlib.decompress(base64.b64decode(rep,validate=True));order=struct.unpack('<'+'H'*n,raw);assert set(order)==set(range(n));stats['stored_orders']+=1
    key=distinct_orders.setdefault(order,len(distinct_orders))
    orders[i]=order;rows[i]=(t,w,stage)
    if stage=='search':distinct_vectors.add((key,t))
 final=refs
 assert stage=='verified' and score==ref['score']==best
 for ids in (ref['rows'],final):
  assert [list(orders[j])+[rows[j][0]] for j in ids]==pop
  assert [[rows[j][1],rows[j][0]] for j in ids]==ref['fitness']
 return dict(record_types=dict(stats),total_rows=i,distinct_permutations=len(distinct_orders),distinct_search_decision_vectors=len(distinct_vectors),all_logged_representations_and_arithmetic_valid=True,selected_vectors_and_fitness_pairs_match=True,last_elapsed_seconds=last,best_logged_elapsed_seconds=next(t for _,t,s,st in convergence if s==best and st=='population'),final_official_confirmation_seconds=last,convergence=convergence)
def plot(m,a,ref,n,best):
 # Plot populations, not individual negative rectangle scores; include official confirmations as separate markers.
 with (m/'convergence.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness','stage'])
  w.writerows(a['convergence'])
 fig,ax=plt.subplots(figsize=(7.6,4.2),layout='constrained')
 pts=[r for r in a['convergence'] if r[3]=='population'];v=[r for r in a['convergence'] if r[3]=='verified']
 ax.step([r[1] for r in pts]+[a['last_elapsed_seconds']],[r[2] for r in pts]+[pts[-1][2]],where='post',color='#166c76',label='Selected population',linewidth=2)
 ax.scatter([r[1] for r in v],[r[2] for r in v],color='#166c76',edgecolor='white',s=55,zorder=3,label='ESA verification')
 ax.axhline(best,color='#a35b36',linestyle='--',label='Public best (Dec 18)')
 lo=min([best]+[r[2] for r in pts+v]);hi=max([best]+[r[2] for r in pts+v]);padding=max(2,(hi-lo)*.12);ax.set_ylim(lo-padding,hi+padding);ax.set_xlim(left=0);ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter('{x:,.0f}'));ax.set_xlabel('Elapsed time on shared search clock (s)');ax.set_ylabel('Fitness (negative hypervolume)');ax.grid(alpha=.22);ax.legend(fontsize=8);fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)
 fig,ax=plt.subplots(figsize=(7.6,4.2),layout='constrained')
 front=sorted((t,w) for w,t in ref['fitness']);ts=[t for t,w in front];ws=[w for t,w in front]
 ax.step(ts+[n],ws+[ws[-1]],where='post',color='#166c76');ax.scatter(ts,ws,color='#166c76',s=22)
 ax.set_xlabel('Threshold t (minimize)');ax.set_ylabel('Torso width w (minimize)');ax.set_ylim(bottom=-1,top=max(ws)*1.13+1);ax.set_xlim(left=0,right=n);ax.grid(alpha=.22);fig.savefig(m/'pareto-front.png',dpi=180);plt.close(fig)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--problem',choices=IDS);args=parser.parse_args()
    for pid in (args.problem,) if args.problem else IDS:
        m=ROOT/'challenges'/CID/'problems'/pid/'chatgpt'
        meta=load_json(m/'metadata.json');ref=load_json(m/'original-best.json');pop=load_json(m/'solutions.json')[0]['decisionVector']
        previous=load_json(m/'log-audit.json')['primary'];log=ROOT/previous['source_log']
        check_sha(log,previous['source_log_sha256'])
        a=audit(log,pop,ref,NODES[pid])
        for key in ('record_types','total_rows','distinct_permutations','distinct_search_decision_vectors','convergence'):
            # JSON normalizes tuples to lists.
            import json
            if json.loads(json.dumps(a[key]))!=previous[key]:raise ValueError(f'Raw-log audit mismatch: {pid} {key}')
        plot(m,a,ref,NODES[pid],meta['leaderboard']['best_official_fitness'])
        print(pid,'audited and plotted')
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(9,selected)
