"""Audit preserved QCC log rows and reconstruct capped negative-hypervolume progress."""
import argparse,bisect,collections,csv,hashlib,importlib.util,io,math,struct,zipfile
from pathlib import Path
import numpy as np
from common import ROOT,problem_path,load_json,write_json,check_sha
from quantum_constellations import CHALLENGE,COLUMNS,LB,UB,REF,vectors,bounds_ok,negative_hv
C=problem_path(CHALLENGE); LEADER=-6466.645
def selector():
    p=C/'chatgpt/algorithm/subset.py'
    s=importlib.util.spec_from_file_location('original_qcc_subset',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.select
def audit(model,f,select):
    final=vectors(load_json(C/model/'solutions.json'));finals={tuple(x) for x in final};partial={tuple(x[:16]) for x in final}
    stages=collections.Counter();kinds=collections.Counter();counts=collections.Counter();first=collections.Counter();fulls=set();partials=set();final_matches=set();search_matches=set();front=[];snap=[];last=-1.;cross=None;worker_max={};last_uncapped=None
    thresholds=iter(np.geomspace(.01,5000,180));cut=next(thresholds)
    for n,r in enumerate(csv.DictReader(f),1):
        t=float(r['elapsed_s']);ph=r['stage'];stages[ph]+=1
        assert int(r['evaluation' if model=='chatgpt' else 'log_id'])==n and t>=last
        if n>1 and t>=cut:
            snap.append((last,n-1,list(front)))
            while cut<=t:cut=next(thresholds,float('inf'))
        last=t;a,b=float(r['J1']),float(r['J2']);assert math.isfinite(a) and math.isfinite(b)
        x=[float(r[k]) for k in COLUMNS[:16]]
        key16=struct.pack('!16d',*x);partials.add(key16)
        missing=any(r[k]=='' for k in COLUMNS[16:])
        if missing:counts['missing_rover_rows']+=1
        else:
            x += [float(r[k]) for k in COLUMNS[16:]]
            key=struct.pack('!20d',*x);fulls.add(key)
            if tuple(x) in finals:
                if tuple(x) not in final_matches:first[ph]+=1
                final_matches.add(tuple(x));counts['final_vector_occurrences']+=1
                if ph not in ('verify','replay','official_code'):search_matches.add(tuple(x))
        if tuple(x[:16]) in partial and ph not in ('verify','replay','official_code'):counts['search_rows_matching_final_16_parameters']+=1
        if model=='chatgpt':
            typ=r['evaluator'];kinds[typ]+=1
            ok=max(float(r['c_rover_km']),float(r['c_sat_km']))<=0
            if not ok:counts['logged_constraint_failures']+=1
            if not bounds_ok(x):counts['bounds_or_integer_failures']+=1
            singleton=-10000*max(0,1.2-a)*max(0,1.4-b) if ok else 0
            if not math.isclose(float(r['single_score']),singleton,abs_tol=1e-8,rel_tol=0):counts['single_score_mismatches']+=1
        else:
            typ='official' if ph=='official_code' else 'accepted_archive';kinds[typ]+=1
            # Retained internal records are presumed to pass the search's feasibility checks, not official validation.
            ok=True
            if not missing and not bounds_ok(x):counts['bounds_or_integer_failures']+=1
            if r['worker_exact_eval_no']:
                w=r['worker'];worker_max[w]=max(worker_max.get(w,0),int(r['worker_exact_eval_no']))
            last_uncapped=float(r['set_score_so_far'])
        if not ok or not(a<REF[0] and b<REF[1]):continue
        k=bisect.bisect_left(front,(a,-math.inf))
        if k and front[k-1][1]<=b:continue
        if k<len(front) and front[k][0]==a and front[k][1]<=b:continue
        e=k
        while e<len(front) and front[e][1]>=b:e+=1
        front[k:e]=[(a,b)]
        if cross is None and negative_hv(front)<LEADER:
            v=negative_hv([front[i] for i in select(front,100)])
            if v<LEADER:cross=dict(evaluation=n,elapsed_seconds=t,capped_fitness_from_recorded_objectives=v)
    snap.append((last,n,list(front)));rows=[]
    for t,count,F in snap:
        v=negative_hv([F[i] for i in select(F,100)]) if F else 0.
        rows.append(dict(model=model,elapsed_seconds=t,evaluations=count,best_capped_fitness_from_recorded_objectives=v,nondominated_candidates=len(F),score_source='screen plus official checks' if model=='chatgpt' else 'accepted internal rows plus official checks'))
    rows=list({r['evaluations']:r for r in rows}.values())
    d=dict(rows=n,last_elapsed_seconds=last,stage_counts=dict(stages),record_types=dict(kinds),**counts,distinct_16_parameter_records=len(partials),distinct_complete_logged_vectors=len(fulls),complete_rows=n-counts['missing_rover_rows'],final_vectors_present=len(final_matches),final_vectors_present_in_search=len(search_matches),first_final_vector_phase_counts=dict(first),final_capped_fitness_from_recorded_objectives=rows[-1]['best_capped_fitness_from_recorded_objectives'],final_uncapped_fitness_from_recorded_objectives=negative_hv(front),final_nondominated_candidates=len(front),first_capped_leaderboard_crossing=cross)
    if model=='claude':d.update(worker_max_exact_eval_counters=worker_max,total_worker_exact_evaluations_lower_bound=sum(worker_max.values()),recorded_final_uncapped_fitness=last_uncapped)
    return rows,d
def plots(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colors={'chatgpt':'#246f9b','claude':'#ba6539'}
    out=ROOT/'results';fig,ax=plt.subplots(1,2,figsize=(11,4.2),layout='constrained')
    for m in colors:
        r=[v for v in rows if v['model']==m and v['elapsed_seconds']>0]
        label='ChatGPT · screened designs' if m=='chatgpt' else 'Claude · retained designs'
        off=load_json(C/m/'official-verification.json')
        for q in ax:
            q.step([v['elapsed_seconds']/60 for v in r],[v['best_capped_fitness_from_recorded_objectives'] for v in r],where='post',label=label,color=colors[m],lw=1.8)
            q.scatter(r[-1]['elapsed_seconds']/60,off['official_fitness'],s=42,marker='D',color=colors[m],edgecolor='white',linewidth=.6,zorder=4)
    for q in ax:
        q.axhline(LEADER,color='#666',ls='--',label='Leaderboard best');q.set_xscale('log');q.set_xlabel('Elapsed optimization time (min, log scale)');q.grid(alpha=.22)
    ax[0].set_ylabel('Fitness (−10,000 × hypervolume)');ax[0].set_title('Entire logged history');ax[1].set_ylim(-6570,-6380);ax[1].set_title('Detail near leaderboard best');ax[1].legend(fontsize=8,loc='upper right')
    fig.savefig(out/f'{CHALLENGE}-convergence.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(1,2,figsize=(11,4.2),layout='constrained')
    for m in colors:
        r=load_json(C/m/'official-verification.json')['members'];j2=[v['J2'] for v in r];j1=[v['J1'] for v in r]
        for q in ax:q.plot(j2,j1,'o-',ms=2.7,lw=1,color=colors[m],alpha=.85,label='ChatGPT' if m=='chatgpt' else 'Claude')
    for q in ax:q.set(xlabel='Infrastructure cost J2',ylabel='Communication cost J1');q.grid(alpha=.22)
    ax[0].set_title('Complete trade-off sets');ax[1].set_title('Low infrastructure cost');ax[1].set_xlim(0,.25);ax[0].legend()
    fig.savefig(out/f'{CHALLENGE}-pareto.png',dpi=180);plt.close(fig)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chatgpt-zip',type=Path);p.add_argument('--claude-zip',type=Path);a=p.parse_args()
    select=selector();rows=[];audits={}
    for m in ('chatgpt','claude'):
        entry=next(x for x in load_json(C/'data-manifest.json')['files'] if x['model']==m);zpath=getattr(a,m+'_zip')
        if zpath:
            with zipfile.ZipFile(zpath) as z,z.open(entry['archive_member']) as raw:
                h=hashlib.sha256()
                for b in iter(lambda:raw.read(1024*1024),b''):h.update(b)
                assert h.hexdigest()==entry['sha256']
            with zipfile.ZipFile(zpath) as z,z.open(entry['archive_member']) as raw,io.TextIOWrapper(raw,encoding='utf-8',newline='') as f:rr,d=audit(m,f,select)
        else:
            path=ROOT/entry['repository_path'];check_sha(path,entry['sha256'])
            with path.open(newline='') as f:rr,d=audit(m,f,select)
        rows+=rr;audits[m]=d;print(m,d,flush=True)
    with (C/'claude/evidence/logs/evaluation_batches.csv').open() as f:
        batch=list(csv.DictReader(f))
    audits['claude']['batch_rows']=len(batch)
    for col in ('screened_halves','screened_pairs','exact_evals_in_batch'):audits['claude']['batch_'+col]=sum(int(r[col] or 0) for r in batch)
    with (ROOT/'results'/f'{CHALLENGE}-convergence.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    write_json(ROOT/'results'/f'{CHALLENGE}-log-audit.json',audits);plots(rows)
if __name__=='__main__':main()
