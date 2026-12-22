"""Audit raw Morphing Rovers logs and plot running minima by comparable evaluation scope."""
import csv, collections, math, hashlib
from pathlib import Path
from common import ROOT,problem_path,load_json,write_json,check_sha
from morphing_rovers import CHALLENGE
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
BENCH=1.8563424348831177
def classify(m,r):
    k=r['method'] if m=='chatgpt' else r['evaluation_type']
    if k=='ESA.udp.fitness' or k.startswith('OFFICIAL evaluator'):return 'official'
    if k in ('fast-mean','beam-mean','combined-mean') or (k.startswith('clean') and 'aborted' not in k):return 'accelerated'
    return 'other'
def category(m,k):
    if m=='chatgpt':return k
    if k.startswith('clean') and 'aborted' in k:return 'aborted early'
    if k.startswith('clean'):return 'clean full simulation'
    if k.startswith('OFFICIAL'):return 'official'
    if k.startswith('train-rollout'):return 'train-rollout'
    if k.startswith('single-scenario'):return 'single-scenario'
    if k.startswith('expert-mix'):return 'expert-mix'
    if k.startswith('surrogate'):return 'surrogate'
    if k.startswith('exact'):return 'exact-dynamics'
    if k.startswith('buffer'):return 'buffer pre-fill'
    return k
def audit():
    c=problem_path(CHALLENGE);audit={};points=[]
    for d in load_json(c/'data-manifest.json')['files']:
        m=d['model'];p=ROOT/d['repository_path'];check_sha(p,d['sha256'])
        types=collections.Counter();stages=collections.Counter();first={};mins={};counts=collections.Counter();last=-1.;n=0;bad=0;official=[];allg=[];wrong=0
        with p.open(newline='') as f:
            for n,r in enumerate(csv.DictReader(f),1):
                t=float(r['elapsed_s']);v=float(r['score']);k=classify(m,r)
                if int(r['evaluation'])!=n or t<last or not math.isfinite(t) or not math.isfinite(v):bad+=1
                last=t;types[category(m,r['method'] if m=='chatgpt' else r['evaluation_type'])]+=1;stages[r['stage']]+=1;counts[k]+=1
                if m=='claude' and r['evaluation_type'].startswith('train-rollout') and r['run']!='d1':wrong+=1
                if k=='other':continue
                if m=='chatgpt':allg.append(r)
                if k=='official':official.append(r)
                if v<mins.get(k,math.inf):
                    mins[k]=v;points.append(dict(model=m,scope=k,elapsed_seconds=t,fitness=v,evaluation=n,stage=r['stage']))
                    if v<BENCH and k not in first:first[k]=t
        result=dict(rows=n,record_types=dict(types),stage_counts=dict(stages),scope_counts=dict(counts),first_benchmark_crossing_seconds=first,minima=mins,last_elapsed_seconds=last,sequence_or_nonfinite_anomalies=bad)
        result['official_best_record']=min(official,key=lambda r:float(r['score']))
        if m=='chatgpt':
            with (c/m/'evidence/full_evaluations.csv').open(newline='') as f:result['all_mission_subset_matches']=list(csv.DictReader(f))==allg
        else:
            d=np.load(c/m/'evidence/checkpoints/FINAL.npz');h=hashlib.blake2b(np.ascontiguousarray(d['x']).tobytes(),digest_size=8).hexdigest()
            result.update(final_checkpoint_hash=h,final_checkpoint_hash_matches_best_official=h==result['official_best_record']['parameter_hash'],wrong_parameter_hash_training_rows=wrong)
        audit[m]=result
    dest=ROOT/'results';write_json(dest/f'{CHALLENGE}-log-audit.json',audit)
    with (dest/f'{CHALLENGE}-convergence.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=points[0]);w.writeheader();w.writerows(points)
    fig,axs=plt.subplots(1,2,figsize=(11,4.2),sharey=True,sharex=True,layout='constrained')
    colors={'chatgpt':'#067c70','claude':'#9b4826'}
    for ax,scope,title in zip(axs,['official','accelerated'],['ESA official all-mission scores','Accelerated all-mission estimates']):
        for m in colors:
            q=[r for r in points if r['model']==m and r['scope']==scope];t=[r['elapsed_seconds']/60 for r in q];v=[r['fitness'] for r in q]
            end=audit[m]['last_elapsed_seconds']/60
            ax.step(t+[end],v+[v[-1]],where='post',color=colors[m],label='ChatGPT' if m=='chatgpt' else 'Claude',linewidth=2)
            ax.scatter([t[-1]],[v[-1]],color=colors[m],s=22,zorder=3)
        ax.axhline(BENCH,color='#686f77',linestyle='--',linewidth=1.2,label='Public best')
        ax.set(xscale='log',xlabel='Elapsed optimization time (min, log scale)',title=title);ax.grid(alpha=.22);ax.legend(fontsize=8);ax.spines[['top','right']].set_visible(False)
    axs[0].set_ylabel('Best logged fitness (lower is better)')
    fig.savefig(dest/f'{CHALLENGE}-convergence.png',dpi=180);plt.close(fig)
    print(audit)
if __name__=='__main__':
    audit()
    from plot_website import redraw
    redraw(5)
