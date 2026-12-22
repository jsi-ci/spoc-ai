"""Audit original logs (different scoring scopes) and regenerate Mine the Belt plots."""
import argparse,collections,csv,hashlib,io,json,math,zipfile
from pathlib import Path
from common import ROOT,problem_path,load_json,write_json,check_sha
from mine_the_belt import CHALLENGE,route
C=problem_path(CHALLENGE)
LEADER=-10.82479917043413
def audit(model,f):
    final=route(load_json(C/model/'solution.json'));final_ids=tuple(map(int,final[0]));final_key=tuple(tuple(v) for v in final);final_string=' '.join(map(str,final_ids))
    stage=collections.Counter();observed=set();orders=set();best=float('inf');last=-1.;first_cross=None;final_occ=[];best_rows=[];zero_rows=0;bad_flags=0;running_mismatch=0;bad_lengths=0;rows=[]
    for n,r in enumerate(csv.DictReader(f),1):
        assert int(r['evaluation'])==n
        t=float(r['elapsed_seconds' if model=='chatgpt' else 'elapsed_s'])
        assert t>=last;last=t
        score=float(r['score']);assert math.isfinite(score)
        phase=r['stage'].split('/')[0] if model=='chatgpt' else r['stage'];stage[phase]+=1
        if model=='chatgpt':
            x=json.loads(r['representation_ids_arrivals_stays']);key=tuple(tuple(v) for v in x);ids=tuple(x[0]);observed.add(key);orders.add(ids)
            if int(r['visits'])!=len(ids) or not(len(x[0])==len(x[1])==len(x[2])):bad_lengths+=1
            if int(r['equality'])!=0 or float(r['max_inequality'])>0:bad_flags+=1
            match=key==final_key
        else:
            raw=r['route_start_then_visits'];observed.add(raw)
            if int(r['n_visits'])!=raw.count(' '):bad_lengths+=1
            # IDs only: equality to this ordered string is not equality of continuous timing.
            match=raw==final_string
        if match:
            final_occ.append(dict(evaluation=n,elapsed_seconds=t,score=score,stage=r['stage']))
        if score==0:zero_rows+=1
        if score<best:
            best=score;best_rows=[n]
            rows.append(dict(model=model,evaluation=n,elapsed_seconds=t,best_logged_fitness=best,stage=r['stage'],score_source='official evaluator' if model=='chatgpt' else 'internal route simulator (rounded to six decimals)'))
        elif score==best:best_rows.append(n)
        if model=='claude' and float(r['best_score_so_far'])!=best:running_mismatch+=1
        if score<LEADER and first_cross is None:first_cross=dict(evaluation=n,elapsed_seconds=t,score=score)
    # Keep final temporal extent even if it is not an improvement.
    if rows[-1]['evaluation']!=n:rows.append(dict(model=model,evaluation=n,elapsed_seconds=last,best_logged_fitness=best,stage='last recorded row',score_source=rows[-1]['score_source']))
    result=dict(rows=n,last_elapsed_seconds=last,stage_counts=dict(stage),distinct_logged_representations=len(observed),repeated_representation_rows=n-len(observed),representation='IDs, arrival days and stay days' if model=='chatgpt' else 'ordered asteroid IDs only; arrival/stay times not logged',zero_score_rows=zero_rows,malformed_representation_lengths=bad_lengths,reported_constraint_failures=bad_flags if model=='chatgpt' else None,running_best_mismatches=running_mismatch if model=='claude' else None,first_leaderboard_crossing=first_cross,best_logged_fitness=best,best_logged_rows=best_rows,first_best_elapsed_seconds=next(x['elapsed_seconds'] for x in rows if x['best_logged_fitness']==best),final_representation_occurrences=len(final_occ),final_representation_first_occurrence=final_occ[0] if final_occ else None,final_representation_best_logged=min(final_occ,key=lambda x:x['score']) if final_occ else None,final_representation_last_occurrence=final_occ[-1] if final_occ else None)
    if model=='chatgpt':result['distinct_asteroid_orders']=len(orders)
    return rows,result
def figures(rows):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter
    colors={'chatgpt':'#246f9b','claude':'#ba6539'}
    out=ROOT/'results'
    fig,ax=plt.subplots(1,2,figsize=(11,4.2),layout='constrained')
    for m in colors:
        r=[v for v in rows if v['model']==m and v['elapsed_seconds']>0]
        label='ChatGPT · official calls' if m=='chatgpt' else 'Claude · logged simulator'
        for axes in ax:axes.step([v['elapsed_seconds']/60 for v in r],[v['best_logged_fitness'] for v in r],where='post',label=label,color=colors[m],lw=1.8)
    for axes in ax:
        axes.axhline(LEADER,color='#666',ls='--',label='Leaderboard best');axes.set_xscale('log');axes.set_xlabel('Elapsed optimization time (min, log scale)');axes.grid(alpha=.22)
    ax[0].set_ylabel('Fitness (lower is better)');ax[0].set_title('Entire logged history');ax[1].set_ylim(-11.45,-10.65);ax[1].set_title('Detail near leaderboard best');ax[1].legend(fontsize=8,loc='upper right')
    fig.savefig(out/f'{CHALLENGE}-convergence.png',dpi=180);plt.close(fig)

    # Show actual arrival/stay periods and exact cumulative harvest through each stay.
    material_colors=['#2273a3','#e2a235','#8c68ad','#27977c']
    fig,axes=plt.subplots(2,2,figsize=(11,6),layout='constrained',gridspec_kw={'height_ratios':[1,1.8]})
    for j,m in enumerate(colors):
        r=load_json(C/m/'official-verification.json');R=r['route'];a=axes[0,j];b=axes[1,j]
        for q in R[1:]:
            a.barh(0,q['stay_days'],left=q['arrival_day'],height=.58,color=material_colors[q['material_type']],edgecolor='none')
        a.axvline(1827,ls='--',color='#777',lw=1);a.set_yticks([]);a.set_xlim(0,1870);a.set_title('ChatGPT' if m=='chatgpt' else 'Claude');a.set_xlabel('Mission day')
        for k in range(3):
            ts=[0.];ys=[0.];cum=0.
            for q in R[1:]:
                if q['material_type']!=k:continue
                ts.extend([q['arrival_day'],q['arrival_day']+q['harvest']*30]);ys.extend([cum,cum+q['harvest']]);cum+=q['harvest']
            ts.append(r['last_departure_day']);ys.append(cum)
            b.plot(ts,ys,color=material_colors[k],lw=2,label=f'Material {k}')
        b.axvline(1827,ls='--',color='#777',lw=1,label='Arrival deadline');b.set_xlim(0,1870);b.set_xlabel('Mission day');b.grid(alpha=.22);b.set_ylim(0,12.2)
        if j==0:b.set_ylabel('Cumulative material collected')
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=c,label=f'Material {i}' if i<3 else 'Refuelling') for i,c in enumerate(material_colors)],loc='outside upper center',ncols=4,frameon=False)
    fig.savefig(out/f'{CHALLENGE}-route.png',dpi=180);plt.close(fig)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--chatgpt-zip',type=Path);p.add_argument('--claude-zip',type=Path);a=p.parse_args();allrows=[];audits={}
    for m in ('chatgpt','claude'):
        entry=next(x for x in load_json(C/'data-manifest.json')['files'] if x['model']==m);zpath=getattr(a,m+'_zip')
        if zpath:
            with zipfile.ZipFile(zpath) as z,z.open(entry['archive_member']) as raw:
                h=hashlib.sha256()
                for b in iter(lambda:raw.read(1024*1024),b''):h.update(b)
                assert h.hexdigest()==entry['sha256']
            with zipfile.ZipFile(zpath) as z,z.open(entry['archive_member']) as raw,io.TextIOWrapper(raw,encoding='utf-8',newline='') as f:rows,info=audit(m,f)
        else:
            path=ROOT/entry['repository_path'];check_sha(path,entry['sha256'])
            with path.open(newline='') as f:rows,info=audit(m,f)
        allrows+=rows;audits[m]=info;print(m,info,flush=True)
    with (ROOT/'results'/f'{CHALLENGE}-convergence.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=allrows[0]);w.writeheader();w.writerows(allrows)
    write_json(ROOT/'results'/f'{CHALLENGE}-log-audit.json',audits);figures(allrows)
if __name__=='__main__':
    main()
    from plot_website import redraw
    redraw(3)
