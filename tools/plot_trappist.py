"""Audit original logs and regenerate capped (100-tour) historical convergence.
Reads standalone logs in data/ or the unchanged original ZIPs supplied via --*-zip.
No trajectory evaluations; the recorded objectives are used.
"""
import argparse,bisect,collections,csv,hashlib,importlib.util,io,json,math,struct,zipfile
from pathlib import Path
import numpy as np
from common import ROOT,problem_path,load_json,write_json
from trappist_tour import CHALLENGE,vectors,bounds_ok,negative_hv,pareto
C=problem_path(CHALLENGE)
def selector():
    p=C/'chatgpt/algorithm/archive.py'
    s=importlib.util.spec_from_file_location('original_cardinality_selector',p)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.select
def audit(model,file,select):
    doc=load_json(C/model/'solutions.json');vs=vectors(doc);ids={tuple(x):i+1 for i,x in enumerate(vs)}
    first={};first_phases=collections.Counter();checks=collections.Counter();phase=collections.Counter();front=[];snap=[];last=-1;last_time=0
    seen=set();crossing=None;uncapped_crossing=None;benchmark=-5870436.818
    # Fixed geometric time grid, with first and final records retained.
    thresholds=iter(np.geomspace(.01, 20000, 175));cut=next(thresholds)
    f=csv.DictReader(file)
    for n,r in enumerate(f,1):
        t=float(r['elapsed_s']);ph=r['phase' if model=='chatgpt' else 'stage'];phase[ph]+=1
        assert int(r['evaluation'])==n and t>=last
        if n>1 and t>=cut:
            snap.append((last_time, n-1,list(front)))
            while cut<=t:cut=next(thresholds,float('inf'))
        last=t;last_time=t
        if model=='chatgpt':
            x=json.loads(r['vector']);d=float(r['delta_v_m_s']);tt=float(r['days']);eq=float(r['eq']);iq=float(r['ineq_m']);ok=r['status']=='ok';one=float(r['score_single'])
        else:
            x=list(map(float,r['decision_vector'].split()));d=float(r['dv_m_s']);tt=float(r['time_days']);eq=float(r['eq_constraint']);iq=float(r['star_constraint_m']);ok=r['feasible']=='1';one=float(r['single_solution_score'])
        key=struct.pack('!34d',*(0.0 if v==0 else v for v in x))
        if key in seen:checks['repeated_vector_rows']+=1
        else:seen.add(key)
        if ok and (d>=2500 or tt>=4000):checks['feasible_rows_outside_reference']+=1
        if d>=2500:checks['delta_v_at_or_above_reference']+=1
        b=bounds_ok(x)
        if b and eq==0 and iq<=0:checks['bounds_and_logged_constraints_ok']+=1
        if ok!=(b and eq==0 and iq<=0):checks['feasibility_flag_mismatches']+=1
        if ok:checks['logged_feasible']+=1
        if not math.isclose(one,negative_hv([(d,tt)]) if ok else 0.,abs_tol=1e-5,rel_tol=0):checks['single_score_mismatches']+=1
        idx=ids.get(tuple(x))
        if idx:
            if idx not in first:first[idx]=n;first_phases[ph]+=1
            checks['final_vector_occurrences']+=1
            if model=='chatgpt' and r['final_member']!=str(idx):checks['final_membership_mismatches']+=1
        if not ok or not(math.isfinite(d) and math.isfinite(tt) and d<2500 and tt<4000):continue
        k=bisect.bisect_left(front,(d,-math.inf))
        if k and front[k-1][1]<=tt:continue
        if k<len(front) and front[k][0]==d and front[k][1]<=tt:continue
        e=k
        while e<len(front) and front[e][1]>=tt:e+=1
        front[k:e]=[(d,tt)]
        # The uncapped front is an optimistic bound on a valid 100-tour set.
        # Only calculate the exact capped score near the first crossing.
        # Checking each changing front in chronological row order establishes
        # the first logged prefix crossing, rather than a sampled estimate.
        if crossing is None:
            unlim=negative_hv(front)
            if unlim<benchmark:
                if uncapped_crossing is None:uncapped_crossing=dict(evaluation=n,elapsed_seconds=t,negative_hypervolume=unlim)
                capped=negative_hv([front[i] for i in select(front,100)])
                if capped<benchmark:
                    crossing=dict(evaluation=n,elapsed_seconds=t,official_fitness_from_recorded_objectives=capped)
    snap.append((last_time,n,list(front)))
    rows=[]
    for t,count,F in snap:
        score=negative_hv([F[i] for i in select(F,100)]) if F else 0.
        rows.append(dict(model=model,elapsed_seconds=t,evaluations=count,official_fitness_from_recorded_objectives=score,nondominated_candidates=len(F)))
    # Deduplicate snapshots, exactly preserve last observation.
    rows=list({r['evaluations']:r for r in rows}.values())
    return rows,dict(rows=n,last_elapsed_seconds=last,phase_counts=dict(phase),**checks,final_vectors_present_in_log=len(first),final_log_capped_fitness=rows[-1]['official_fitness_from_recorded_objectives'],final_unlimited_archive_fitness=negative_hv(front),final_nondominated_candidates=len(front),distinct_logged_vectors=len(seen),first_logged_final_vector_phase_counts=dict(first_phases),first_uncapped_leaderboard_crossing=uncapped_crossing,first_capped_leaderboard_crossing=crossing)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chatgpt-zip',type=Path);p.add_argument('--claude-zip',type=Path);a=p.parse_args()
    select=selector();allrows=[];audits={}
    for m in ('chatgpt','claude'):
        entry=next(x for x in load_json(C/'data-manifest.json')['files'] if x['model']==m);zpath=getattr(a,m+'_zip')
        if zpath:
            with zipfile.ZipFile(zpath) as z, z.open(entry['archive_member']) as raw:
                h=hashlib.sha256()
                for b in iter(lambda:raw.read(1024*1024),b''):h.update(b)
                assert h.hexdigest()==entry['sha256']
            with zipfile.ZipFile(zpath) as z,z.open(entry['archive_member']) as raw,io.TextIOWrapper(raw,encoding='utf-8',newline='') as f:rows,info=audit(m,f,select)
        else:
            from common import check_sha
            path=ROOT/entry['repository_path'];check_sha(path,entry['sha256'])
            with path.open(newline='') as f:rows,info=audit(m,f,select)
        allrows+=rows;audits[m]=info;print(m,info,flush=True)
    out=ROOT/'results';name=out/f'{CHALLENGE}-convergence.csv'
    with name.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=allrows[0]);w.writeheader();w.writerows(allrows)
    write_json(out/f'{CHALLENGE}-log-audit.json',audits)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colors={'chatgpt':'#246f9b','claude':'#ba6539'}
    fig,ax=plt.subplots(1,2,figsize=(11,4.1),layout='constrained')
    for m in colors:
        r=[x for x in allrows if x['model']==m and x['elapsed_seconds']>0 and x['official_fitness_from_recorded_objectives']<0]
        for axes in ax:
            axes.step([x['elapsed_seconds'] for x in r],[x['official_fitness_from_recorded_objectives'] for x in r],where='post',label='ChatGPT' if m=='chatgpt' else 'Claude',color=colors[m],lw=1.8)
    for axes in ax:
        axes.axhline(-5870436.818,color='#666',ls='--',label='Leaderboard best');axes.set_xscale('log');axes.set_xlabel('Elapsed optimization time (s, log scale)');axes.grid(alpha=.22);axes.ticklabel_format(axis='y',style='plain',useOffset=False)
    ax[0].set_ylabel('Fitness (negative hypervolume)');ax[0].set_title('Entire logged history');ax[1].set_ylim(-5910000,-5850000);ax[1].set_title('Detail near leaderboard best');ax[1].legend(loc='upper right',fontsize=8)
    fig.savefig(out/f'{CHALLENGE}-convergence.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(figsize=(8,4.7),layout='constrained')
    for m in colors:
        with (C/m/'front-original.csv').open() as f:r=list(csv.DictReader(f))
        d=[float(x['delta_v_m_s' if m=='chatgpt' else 'dv_m_s']) for x in r];t=[float(x['days' if m=='chatgpt' else 'time_days']) for x in r]
        axes.plot(d,t,'o-',ms=2.8,lw=.9,alpha=.85,label='ChatGPT' if m=='chatgpt' else 'Claude',color=colors[m])
    axes.set(xlabel='Total velocity change Δv (m/s)',ylabel='Mission duration (days)');axes.grid(alpha=.22);axes.legend();fig.savefig(out/f'{CHALLENGE}-pareto.png',dpi=180);plt.close(fig)
if __name__=='__main__':main()
