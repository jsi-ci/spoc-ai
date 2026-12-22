"""Audit original Claude order histories independently and regenerate convergence figures."""
import argparse, csv, hashlib, collections
from pathlib import Path
import numpy as np
from common import ROOT,load_json,write_json,check_sha,problem_path
from torso import CID,IDS,NODES,hypervolume_score
WMAX={'small':40,'medium':501,'large':501}
GRAPHS={'small':'easy','medium':'medium','large':'hard'}

def graph_edges(c):
    return np.loadtxt(c/'official/data/spoc3/torso'/f'{GRAPHS[c.name]}.gr',dtype=int)

def profile(edges,order,n,wmax):
    """Independent Python integer-bitset elimination in *rank* coordinates.
    Parent is the earliest remaining neighbor, and the maximum ancestor degree
    determines when that rank can be included in the torso.
    """
    assert len(order)==n and np.array_equal(np.sort(order),np.arange(n))
    rank=np.empty(n,dtype=int);rank[order]=np.arange(n)
    g=[0]*n
    for a,b in rank[edges].tolist():
        if a<b:g[a]|=1<<b
        elif b<a:g[b]|=1<<a
    parent=[-1]*n;degrees=[0]*n
    for i,neighbors in enumerate(g):
        # Entries in g store only higher ranks.
        degrees[i]=neighbors.bit_count()
        if neighbors:
            parent[i]=(neighbors&-neighbors).bit_length()-1
            rest=neighbors
            while rest:
                bit=rest&-rest;rest^=bit;u=bit.bit_length()-1
                g[u]|=rest
    md=max(degrees)
    maxima=degrees[:]
    for i in range(n-1,-1,-1):
        if parent[i]>=0:maxima[i]=max(maxima[i],maxima[parent[i]])
    return np.array([sum(v>w for v in maxima) for w in range(wmax)],dtype=np.int64),md

def optimal_front_score(t,n,k=20):
    """Independent DP over nondominated (threshold,width) pairs."""
    t=np.minimum.accumulate(t)
    w=np.array([i for i in range(len(t)) if t[i]<n and (i==0 or t[i]<t[i-1])])
    if not len(w):return 0
    q=t[w];m=len(w)
    # Maximized dominated area when the rightmost chosen width is w[i].
    one=(n-q)*(n-w)
    previous=one.copy();best=int(one.max())
    for j in range(2,min(k,m)+1):
        current=np.full(m,-10**15,dtype=np.int64)
        for i in range(j-1,m):
            # Extend a front with a lower threshold (higher width).
            current[i]=np.max(previous[:i]+(q[:i]-q[i])*(n-w[i]))
        best=max(best,int(current.max()));previous=current
    return -best

def audit(c,log,ordersfile,archivefile):
    n=NODES[c.name];wmax=WMAX[c.name];edges=graph_edges(c)
    rows=list(csv.DictReader(log.open(newline='')));lineages={};order_states={};cache={};stats=collections.Counter()
    improvements=[];best=0;last=0;first_improvement=None;orig=load_json(c/'claude/original-best.json')
    with np.load(ordersfile,allow_pickle=False) as orders:
        assert set(orders.files)=={r['solution_ref'] for r in rows}
        for i,r in enumerate(rows,1):
            assert int(r['evaluation'])==i and r['problem']==c.name+'-graph'
            elapsed=float(r['elapsed_s']);assert elapsed>=last;last=elapsed
            o=orders[r['solution_ref']].astype(int);key=o.tobytes()
            if key not in cache:cache[key]=profile(edges,o,n,wmax)
            t,degree=cache[key];assert degree<=500
            assert optimal_front_score(t,n)==int(r['score_single_solution']),(c.name,i,'single')
            lineage=r['lineage'];state=lineages.setdefault(lineage,np.full(wmax,n,dtype=np.int64));order_state=order_states.setdefault(lineage,np.zeros((wmax,n),dtype=np.int16))
            better=t<state;assert int(better.sum())==int(r['widths_improved']),(c.name,i,'changed widths')
            state[better]=t[better];order_state[better]=o.astype(np.int16)
            score=optimal_front_score(state,n);assert score==int(r['score_archive_after']),(c.name,i,'archive',score,r['score_archive_after'])
            if r['target_width']:assert t[int(r['target_width'])]==int(r['target_t'])
            stats[lineage]+=1
            if score<best:
                best=score;improvements.append((i,elapsed,score,lineage,r['method']))
            if first_improvement is None and score<load_json(c/'chatgpt/metadata.json')['leaderboard']['best_official_fitness']:first_improvement=elapsed
    assert best==orig['official_score'],(c.name,best)
    with np.load(archivefile,allow_pickle=False) as a:
        assert np.array_equal(lineages['1'],a['t'])
        assert np.array_equal(order_states['1'],a['o'])
        assert stats['1']==int(a['c'])
    return dict(rows=len(rows),distinct_orders=len(cache),lineage_counts=dict(stats),merge_re_evaluations=sum(r['method']=='merge-lineage' for r in rows),reported_forward_rotations=sum(int(r['move_evaluations']) for r in rows),unlogged_reroot_candidates=sum(int(__import__('json').loads(r['parameters_json'])['roots']) for r in rows if r['method']=='reroot-MCS'),all_logged_order_profiles_and_scores_match=True,all_logged_archive_transitions_match=True,final_archive_matches=True,first_below_public_best_seconds=first_improvement,best_logged_elapsed_seconds=improvements[-1][1],last_elapsed_seconds=last,convergence=improvements,timestamp_semantics='Elapsed since first logged order for this problem; separate lineage archives, best recorded archive across both, merged only at the recorded merge events. Rows are full orders, not individual rotations.')

def plot(c):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    m=c/'claude';a=load_json(m/'log-audit.json');cl=load_json(m/'official-verification.json');gpt=load_json(c/'chatgpt/official-verification.json');b=load_json(c/'chatgpt/metadata.json')['leaderboard']['best_official_fitness'];n=NODES[c.name]
    with (m/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','fitness','lineage','method']);w.writerows(a['convergence'])
    r=a['convergence'];x=[e[1] for e in r];y=[e[2] for e in r]
    fig,ax=plt.subplots(figsize=(7.6,4.2),layout='constrained')
    ax.step(x+[a['last_elapsed_seconds']],y+[y[-1]],where='post',color='#b85b29',label='Claude · best recorded archive')
    ax.axhline(b,color='#747780',ls='--',label='Public best (Dec 18)')
    ax.set(xlabel='Elapsed time since first logged order (s)',ylabel='Fitness (negative hypervolume)');ax.yaxis.set_major_formatter(matplotlib.ticker.StrMethodFormatter('{x:,.0f}'));ax.grid(alpha=.22);ax.legend(fontsize=8);fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(figsize=(7.6,4.2),layout='constrained')
    for label,obj,col,marker in [('ChatGPT',gpt,'#166c76','o'),('Claude',cl,'#b85b29','x')]:
        pts=sorted((t,w) for w,t in obj['fitness_pairs']);ts=[t for t,w in pts];ws=[w for t,w in pts]
        ax.step(ts+[n],ws+[ws[-1]],where='post',color=col,alpha=.75,ls='-' if label=='ChatGPT' else '--')
        ax.scatter(ts,ws,color=col,s=28,marker=marker,label=label,zorder=3)
    ax.set(xlabel='Threshold t (minimize)',ylabel='Torso width w (minimize)',xlim=(0,n),ylim=(-1,None));ax.grid(alpha=.22);ax.legend();fig.savefig(m/'pareto-front.png',dpi=180);plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--problem',choices=IDS);p.add_argument('--stored-audit',action='store_true');a=p.parse_args()
    for pid in (a.problem,) if a.problem else IDS:
        c=problem_path(CID,pid);m=c/'claude';old=load_json(m/'log-audit.json')
        if not a.stored_audit:
            paths=old['source_files'];inputs=[]
            for key in ('log','orders','archive'):
                f=ROOT/paths[key]['path'];check_sha(f,paths[key]['sha256']);inputs.append(f)
            new=audit(c,*inputs)
            for k,v in new.items():
                if __import__('json').loads(__import__('json').dumps(v))!=old[k]:raise ValueError(f'{pid}: audit disagreement on {k}')
        plot(c);print(pid,'plotted',flush=True)
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(9,selected)
