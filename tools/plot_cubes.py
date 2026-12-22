"""Audit and plot original Programmable Cubes logs and official voxel instances."""
import argparse,csv,math
from collections import Counter
import numpy as np
from common import ROOT,problem_path,load_json,write_json,check_sha
from programmable_cubes import CID,NAMES,input_hashes,compact

def original_history(c):
    m=c/'chatgpt';a=load_json(m/'log-audit.json');log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
    rows=list(csv.DictReader(log.open(newline='')))
    key=lambda r:(r['source_file'],int(r['source_row']))
    fast={key(r):r for r in rows if r['stage']=='search'}
    replay={key(r):r for r in rows if r['stage']=='udp-replay'}
    counts=Counter(r['stage'] for r in rows)
    assert len(fast)==counts['search'] and len(replay)==counts['udp-replay'] and fast.keys()==replay.keys()
    maxdiff=0.
    for k,r in fast.items():
        rr=replay[k]
        assert all(r[j]==rr[j] for j in ('commands','matched','move_codes'))
        maxdiff=max(maxdiff,abs(float(r['score'])-float(rr['score'])))
    assert maxdiff<=1e-13
    assert [int(r['evaluation']) for r in rows]==list(range(1,len(rows)+1))
    elapsed=[float(r['elapsed_s']) for r in rows];assert all(x<=y for x,y in zip(elapsed,elapsed[1:]))
    meta=load_json(m/'metadata.json');n=meta['original_reported_search']['typed'];public=meta['leaderboard']['best_official_fitness']
    # Use ESA's matched replay score at the original search timestamp for fast candidates.
    # Exclude repeated verification from the optimization curve.
    candidates=[];official_history=[]
    for r in rows:
        stage=r['stage'];t=float(r['elapsed_s']);v=float(r['score'])
        if stage in ('search','official'):
            if stage=='search':v=float(replay[key(r)]['score'])
            candidates.append(dict(time=t,fitness=v,commands=int(r['commands']),matches=int(r['matched']),stage=stage,evaluation=int(r['evaluation']),row=r))
        if stage!='search':official_history.append((t,v))
    best=min(candidates,key=lambda r:r['fitness']);assert math.isclose(best['fitness'],meta['result']['official_fitness'],abs_tol=1e-13,rel_tol=0)
    # The archived final sequence is among the matching best rows, with exact encoded moves.
    exact_codes=' '.join(str(6*i+d) for i,d in zip(compact(load_json(m/'solution.json'))[:-1:2],compact(load_json(m/'solution.json'))[1:-1:2]))
    exact_best_rows=[r['evaluation'] for r in candidates if abs(r['fitness']-best['fitness'])<=1e-13 and r['row']['move_codes']==exact_codes]
    assert exact_best_rows
    a.update(rows=len(rows),record_types=dict(counts),search_evaluations=len(candidates),official_calls=len(official_history),distinct_command_sequences=len({r['move_codes'] for r in rows}),fast_replay_pairs=len(fast),maximum_replay_fitness_difference=maxdiff,replay_disagreements=0,official_best=best['fitness'],best_logged_elapsed_seconds=best['time'],best_search_row=best['evaluation'],archived_sequence_first_best_row=exact_best_rows[0],first_search_below_public_best_seconds=next((r['time'] for r in candidates if r['fitness']<public),None),timestamp_semantics='Search completion time; fast search candidates use their stored matching official replay fitness. Milestone checks and replay events are not counted as new search candidates.')
    write_json(m/'log-audit.json',a)
    return candidates,official_history,a

def convergence(c):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    m=c/'chatgpt';meta=load_json(m/'metadata.json')
    candidates,official,a=original_history(c);public=meta['leaderboard']['best_official_fitness']
    curve=[];best=float('inf')
    for r in candidates:
        v=r['fitness']
        if v<best:best=v;curve.append(r)
    with (m/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['elapsed_seconds','official_fitness','commands','typed_matches','search_stage','original_evaluation']);w.writerows((r['time'],r['fitness'],r['commands'],r['matches'],r['stage'],r['evaluation']) for r in curve)
    # Upper panel shows all incumbents; lower panel reveals small improvements after complete matching.
    fig,axes=plt.subplots(2,1,figsize=(8.5,6.1),sharex=True)
    full=[r for r in candidates if r['matches']==meta['original_reported_search']['typed']]
    fcurve=[];best=float('inf')
    for r in full:
        if r['fitness']<best:best=r['fitness'];fcurve.append(r)
    for ax,vals,title in ((axes[0],curve,'All candidates'),(axes[1],fcurve,'Complete typed matches')):
        times=[r['time'] for r in vals];scores=[r['fitness'] for r in vals]
        ax.step(times+[candidates[-1]['time']],scores+[scores[-1]],where='post',color='#1459a0',lw=2,label='ChatGPT')
        ax.axhline(public,color='#747780',ls='--',label='Public best (Dec 18)')
        ax.scatter(times[-1],scores[-1],color='#1459a0',s=17,zorder=3)
        ax.set_title(title,loc='left',fontsize=11,fontweight='bold');ax.set_ylabel('Fitness');ax.grid(alpha=.22);ax.ticklabel_format(axis='y',style='plain',useOffset=False)
    axes[0].legend(loc='upper right',frameon=False);axes[-1].set_xlabel('Elapsed time since problem search start (s)')
    fig.tight_layout();fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)

def layouts(c):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import to_rgba
    input_hashes(c);name=NAMES[c.name]
    data=c/'official/data/spoc3/cubes/data'/name
    # Plot official integer coordinates in a common color map; identical colors represent interchangeable types.
    allp=[np.load(data/(s+'_Config.npy')) for s in ('Initial','Target')]
    allt=[np.load(data/(s+'_Cube_Types.npy')) for s in ('Initial','Target')]
    colors=plt.get_cmap('tab10').colors
    fig=plt.figure(figsize=(9,4.4))
    for k,(pos,types,title) in enumerate(zip(allp,allt,('Initial configuration','Target configuration'))):
        a=fig.add_subplot(1,2,k+1,projection='3d');lo=pos.min(0);ind=pos-lo;shape=tuple((ind.max(0)+1).tolist())
        # Draw unit cubes at the official occupied cells. The underlying data are unaltered.
        occ=np.zeros(shape,dtype=bool);occ[tuple(ind.T)]=True
        face=np.zeros((*shape,4),dtype=float)
        for q,t in zip(ind,types):face[tuple(q)]=to_rgba(colors[int(t)%len(colors)])
        a.voxels(occ,facecolors=face,edgecolor=(.12,.15,.2,.26),linewidth=.32)
        a.set_box_aspect(shape);a.view_init(elev=24,azim=-55);a.set_axis_off();a.set_title(title,fontsize=12,fontweight='bold')
    fig.tight_layout(pad=.4);fig.savefig(c/'chatgpt/layouts.png',dpi=180,bbox_inches='tight');plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--problem',choices=NAMES);a=p.parse_args()
    for pid in (a.problem,) if a.problem else NAMES:
        c=problem_path(CID,pid);convergence(c);layouts(c);print('Plotted',pid,flush=True)
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(7,selected)
