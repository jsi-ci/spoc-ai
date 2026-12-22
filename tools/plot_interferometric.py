"""Audit original logs and regenerate convergence and baseline coverage plots."""
import argparse,csv,math,hashlib
from collections import Counter
import numpy as np
from common import ROOT,problem_path,load_json,write_json,check_sha
from interferometric import CID,IDS,CHAINS,PLANES,displacement_set

def stage_digest_row(row,large,original):
    if large:
        fields=[row['run_evaluation'] if original else row['evaluation'],row['score'],row['grid'],*(row[f'pairs_{i}'] for i in range(3))]
    else:fields=[row['evaluation'],row['score'],row['grid'],row['decision_vector']]
    return ('\t'.join(fields)+'\n').encode()

def original_history(c):
    m=c/'chatgpt';a=load_json(m/'log-audit.json');log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
    pid=c.name;large=pid!='tiny';old=load_json(m/'original-best.json');meta=load_json(m/'metadata.json')
    public=meta['leaderboard']['best_official_fitness'];manifest=load_json(m/'algorithm/runs.json')
    rows=0;counts=Counter();curve=[];h={};best=float('inf');first_cross=None;best_row=None;previous=-1.;max_diff=0.;formula_max_diff=0.
    stage_best={};run_time={};grid_length=360 if large else 45
    with log.open(newline='') as f:
        for r in csv.DictReader(f):
            rows+=1;assert int(r['evaluation'])==rows
            t=float(r['elapsed_s']);assert t>=previous;previous=t
            v=float(r['score']);grid=r['grid'];assert len(grid)==grid_length
            sid=r['run_id'] if large else 'tiny';counts[sid]+=1
            if large:
                assert int(r['run_evaluation'])==counts[sid]
                rt=float(r['run_elapsed_s']);assert rt>=run_time.get(sid,-1);run_time[sid]=rt
                official=float(r['esa_score']);diff=abs(v-official);max_diff=max(max_diff,diff)
                # The sum of plane displacement counts determines the total fill.
                pair_counts=[int(r[f'pairs_{i}']) for i in range(3)]
                derived=-(2*min(pair_counts)+3)/41**2
                formula_max_diff=max(formula_max_diff,abs(derived-official))
                assert max_diff<=1e-14 and formula_max_diff<=1e-14
                if sid not in stage_best or min(pair_counts)>stage_best[sid][3]:stage_best[sid]=(v,grid,int(r['run_evaluation']),min(pair_counts))
            else:official=v
            if sid in CHAINS[pid] or pid=='tiny':
                h.setdefault(sid,hashlib.sha256()).update(stage_digest_row(r,large,True))
            if official<best-1e-14:
                best=official;best_row=dict(evaluation=rows,elapsed_seconds=t,stage=sid,stage_evaluation=int(r.get('run_evaluation',r['evaluation'])),grid=grid)
                curve.append((t,official,sid,rows))
            if first_cross is None and official<public-1e-14:first_cross=t
    if large:
        expected={k:v['evaluations'] for k,v in manifest.items() if v['key']==pid}
        assert dict(counts)==expected
        for sid,(v,g,i,_) in stage_best.items():
            r=manifest[sid];assert v==r['best_score'] and g==r['best_grid'] and i==r['best_evaluation'],sid
    assert best==old['score'] and best_row['grid']==old['grid']
    assert best_row['evaluation']==old.get('first_evaluation',old.get('evaluation'))
    a.update(rows=rows,record_types={'accelerated_search_with_matched_ESA_replay':rows} if large else {'direct_ESA_search':rows},
             search_evaluations=rows,official_replay_records=rows if large else 0,direct_ESA_search_records=0 if large else rows,
             original_runs=len(counts),run_counts=dict(counts),official_best=best,best_logged_elapsed_seconds=best_row['elapsed_seconds'],
             first_best=best_row,first_search_below_public_best_seconds=first_cross,
             replay_disagreements=0,maximum_recorded_replay_score_difference=max_diff,maximum_displacement_formula_difference=formula_max_diff if large else None,
             selected_stage_content_sha256={k:v.hexdigest() for k,v in h.items()},
             timestamp_semantics='Search completion time; large formations have their matching ESA replay fitness on the original search clock; the replay is not a new candidate.')
    write_json(m/'log-audit.json',a)
    with (m/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['elapsed_seconds','official_fitness','stage','original_evaluation']);w.writerows(curve)
    return curve,a,previous

def convergence(c):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    m=c/'chatgpt';meta=load_json(m/'metadata.json')
    curve,a,last=original_history(c);public=meta['leaderboard']['best_official_fitness']
    # Plot official fitness without changing its sign.
    scale=1000 if c.name=='tiny' else 1
    times=[t*scale for t,_,_,_ in curve];scores=[v for _,v,_,_ in curve]
    fig,ax=plt.subplots(figsize=(8,4.2))
    ax.step(times+[last*scale],scores+[scores[-1]],where='post',color='#1459a0',lw=2,label='ChatGPT')
    ax.scatter(times[-1],scores[-1],color='#1459a0',zorder=3,s=25)
    ax.axhline(public,color='#747780',ls='--',label='Public best (Dec 18)')
    ax.set(xlabel=f'Elapsed time since problem search start ({"ms" if scale==1000 else "s"})',ylabel='Fitness (lower is better)')
    ax.grid(alpha=.22);ax.legend(frameon=False);ax.ticklabel_format(axis='y',style='plain',useOffset=False)
    fig.tight_layout();fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)

def coverage(c,model='chatgpt'):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    r=load_json(c/model/'official-verification.json')
    g=r['grid_width'];dim=2*g-1
    cells=np.array([ord(x)-65 for x in r['grid']],dtype=int).reshape((-1,3,3)).transpose(1,0,2)
    fig,axs=plt.subplots(3,3,figsize=(8.5,8.5),layout='constrained')
    from plot_style import MODELS
    planes=['XY','XZ','YZ'];colors=ListedColormap(['#ecf0f3',MODELS[model][1]])
    for j in range(3):
        e=r['epochs'][j];visible=(cells[j]!=21).all(axis=1);points=cells[j][visible]
        assert len(points)==e['visible_satellites']
        for k,plane in enumerate(PLANES):
            d=displacement_set(points,plane);arr=np.zeros((dim,dim),dtype='u1')
            for x,y in d:arr[y+g-1,x+g-1]=1
            assert len(d)==2*e['distinct_nonzero_baselines_by_plane'][k]+1
            ax=axs[k,j];ax.imshow(arr,cmap=colors,vmin=0,vmax=1,origin='lower',interpolation='nearest')
            ax.set_xticks([]);ax.set_yticks([])
            ax.set_xlabel(f'{e["distinct_nonzero_baselines_by_plane"][k]} distinct baselines · {100*e["plane_fill_factors"][k]:.1f}% fill',fontsize=9)
            if k==0:ax.set_title(f'Observation {j+1}\n{e["visible_satellites"]} visible · {e["distinct_nonzero_baselines"]:,} baselines',fontsize=11,fontweight='bold')
            if j==0:ax.set_ylabel(planes[k],fontsize=12,fontweight='bold')
            for spine in ax.spines.values():spine.set_color('#c6d1d8')
    fig.savefig(c/model/'baseline-coverage.png',dpi=180,bbox_inches='tight');plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--problem',choices=IDS);a=p.parse_args()
    for pid in (a.problem,) if a.problem else IDS:
        c=problem_path(CID,pid);convergence(c);coverage(c);print('Plotted',pid,flush=True)
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(8,selected)
