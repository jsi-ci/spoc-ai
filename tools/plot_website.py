#!/usr/bin/env python3
"""Redraw every published convergence and approximation-set figure from compact data.

No original large logs or ESA evaluation environments are needed. Separate clocks,
score scopes and objective pairs remain separate. This script changes figures,
never the audited numeric tables, evaluations or solution vectors.
"""
import argparse
import csv
import gzip
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from common import ROOT, load_json
from plot_style import MODELS, MARKERS, configure, model_step, incumbent_series, public_best, warm_marker, style, legend

CONTENT = load_json(ROOT/'tools/website_content.json')
SCORE_COLUMNS = {1:'official_fitness', 2:'official_fitness_from_recorded_objectives',
                 3:'best_logged_fitness', 4:'best_capped_fitness_from_recorded_objectives', 5:'fitness'}
ZOOMS = {1:(-9.60,-9.49), 2:(-5910000,-5850000), 3:(-11.45,-10.65), 4:(-6570,-6380)}
WARM = {(1,'main','chatgpt'), (1,'main','claude'), (6,'main','claude'),
        (10,'large','claude'), (12,'trajectory-matching','chatgpt')}


def rows(path):
    op = gzip.open if path.suffix=='.gz' else open
    with op(path,'rt',newline='',encoding='utf-8') as f: return list(csv.DictReader(f))


def save(fig, path):
    # A single legend above the axes cannot hide a plotted improvement.
    handles={}
    for ax in fig.axes:
        h,l=ax.get_legend_handles_labels()
        handles.update(zip(l,h))
        if ax.get_legend() is not None:ax.get_legend().remove()
    preferred=['ChatGPT','Claude','Public best']
    labels=[k for k in preferred if k in handles]+[k for k in handles if k not in preferred]
    if labels:
        try:
            fig.legend([handles[k] for k in labels],labels,loc='outside upper center',ncols=min(4,len(labels)),fontsize=8.5,frameon=False)
        except ValueError:  # Older Matplotlib in a challenge-specific environment.
            fig.legend([handles[k] for k in labels],labels,loc='upper center',bbox_to_anchor=(.5,1.12),ncol=min(4,len(labels)),fontsize=8.5,frameon=False)
    fig.savefig(path,dpi=180,bbox_inches='tight',facecolor='white')
    plt.close(fig)


def numeric(seq, key, time='elapsed_seconds', scale=1, best=False):
    """Keep raw tied timestamps in record order, or form a true incumbent curve.

    Equal rounded times cannot establish a chronological ordering within the
    tie. The best curve uses their minimum once, then the cumulative minimum.
    Raw diagnostic points are not changed.
    """
    pts=[(float(r[time])/scale,float(r[key])) for r in seq]
    if best:return incumbent_series(pts)
    return tuple(map(list,zip(*sorted(pts,key=lambda p:p[0]))))


def graph(ax,m,seq,key,*,end=None,warm=False,label=None,time='elapsed_seconds',best=True,markers=True):
    x,y=numeric(seq,key,time,best=best)
    line=model_step(ax,m,x,y,label=label,end=end,markers=markers)
    if warm:warm_marker(ax,x[0],y[0],MODELS[m][1])
    return line,x,y


def axes_finish(ax,benchmark,*,xlabel='Recorded elapsed time (s)',ylabel='Fitness (lower is better)',log=False,show_legend=True):
    public_best(ax,benchmark)
    ax.set(xlabel=xlabel+(' · log scale' if log else ''),ylabel=ylabel)
    if log:
        ax.set_xscale('log')
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}'))
    style(ax)
    if show_legend:legend(ax,loc='best')


def figure(width=6.4,height=4.2,**kw):
    return plt.subplots(figsize=(width,height),layout='constrained',**kw)


def context(cid,pid,entry):
    c=ROOT/'challenges'/cid/'problems'/pid
    meta={m:load_json(c/m/'metadata.json') for m in MODELS}
    public=float(next(r['archived_public_best'] for r in rows(ROOT/'results/summary.csv') if r['challenge']==cid and r['problem_id']==pid and r['model']=='chatgpt'))
    assets={k:ROOT/v for k,v in entry['assets'].items()}
    return c,meta,public,assets


def log_appropriate(series):
    times=[]
    for spec in series.values():
        times.extend(float(r[spec.get('time','elapsed_seconds')]) for r in spec['seq'])
        if spec.get('end') is not None:times.append(spec['end'])
    return min(times)>0 and max(times)/min(times)>=100


def spec(seq,key,end=None,warm=False,time='elapsed_seconds'):
    if not seq:raise ValueError('Missing score history')
    return dict(seq=seq,key=key,end=end,warm=warm,time=time)


def paired(series,public,dest,*,title=None,zoom=None,ylabel='Fitness (lower is better)',xlabel='Recorded elapsed time (s)',log=None,validations=None,integer_axis=False):
    assert set(series)==set(MODELS),'Every main convergence figure needs both models'
    if log is None:log=log_appropriate(series)
    fig,ax=figure()
    for m in MODELS:
        _,x,y=graph(ax,m,**series[m])
        for vx,vy in (validations or {}).get(m,[]):
            ax.scatter(vx if vx is not None else x[-1],vy,marker='D',s=44,color=MODELS[m][1],edgecolor='white',linewidth=.65,zorder=5,label='Validated result')
    if title:ax.set_title(title)
    if zoom:ax.set_ylim(*zoom)
    axes_finish(ax,public,xlabel=xlabel,ylabel=ylabel,log=log)
    if integer_axis:
        from matplotlib.ticker import MaxNLocator
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    save(fig,dest)


def zoom_near(public,meta,extra=()):
    values=[public,*[float(meta[m]['result']['official_fitness']) for m in MODELS],*extra]
    lo,hi=min(values),max(values);pad=max(.0001,(hi-lo)*.15,abs(lo)*.0000001)
    return lo-pad,hi+pad


def combined(n,cid,pid,c,meta,public,assets):
    data=rows(assets['convergence.csv'])
    if n in (1,2,3,4):
        series={m:spec([r for r in data if r['model']==m and (n!=2 or float(r[SCORE_COLUMNS[n]])<0)],SCORE_COLUMNS[n],warm=(n,pid,m) in WARM) for m in MODELS}
        ylabel={2:'Fitness (negative hypervolume)',4:'Fitness (−10,000 × hypervolume)'}.get(n,'Fitness (lower is better)')
        validations={m:[(None,meta[m]['result']['official_fitness'])] for m in MODELS} if n==4 else None
        paired(series,public,assets['convergence.png'],title='All recorded improvements',ylabel=ylabel,validations=validations)
        paired(series,public,assets['convergence-detail.png'],title='Detail near public best',zoom=ZOOMS[n],ylabel=ylabel,validations=validations)
    else:
        audit=load_json(ROOT/'results'/f'{cid}-log-audit.json')
        for scope,title,dest in [('official','ESA-evaluated fitness','convergence.png'),('accelerated','Accelerated fitness estimates','convergence-accelerated.png')]:
            series={m:spec([r for r in data if r['model']==m and r['scope']==scope],'fitness',end=audit[m]['last_elapsed_seconds']) for m in MODELS}
            paired(series,public,assets[dest],title=title)


def front(n,c,assets):
    if n==9:
        fig,ax=figure();axes=[ax];end=load_json(c/'chatgpt/metadata.json')['result'].get('nodes')
        if end is None:
            # Graph sizes are defined by the evaluator, not inferred from the front.
            from torso import NODES
            end=NODES[c.name]
        dest=assets['claude-pareto-front.png'];xlabel='Threshold t';ylabel='Torso width w'
    elif n==4:
        fig,axes=figure(10.6,4.2,ncols=2);dest=assets['pareto.png'];xlabel='Infrastructure cost J2';ylabel='Communication cost J1';end=None
    else:
        fig,ax=figure();axes=[ax];dest=assets['pareto.png'];xlabel='Total velocity change Δv (m/s)';ylabel='Mission duration (days)';end=None
    for m in MODELS:
        if n==9:
            data=[(t,w) for w,t in load_json(c/m/'official-verification.json')['fitness_pairs']]
        else:
            xs,ys=('delta_v_m_s','time_days') if n==2 else ('J2','J1')
            data=[(float(r[xs]),float(r[ys])) for r in rows(assets[f'{m}-front.csv']) if r['feasible']=='True']
        # Draw the nondominated envelope of the validated points, not a linear
        # interpolation. Mark all supplied points if a rounded tie exists.
        pts=sorted(set(data));nd=[];best=float('inf')
        for x,y in pts:
            if y<best:nd.append((x,y));best=y
        x,y=map(list,zip(*nd))
        for ax in axes:
            model_step(ax,m,x,y,end=end,linewidth=1.35)
            if len(nd)<len(pts):
                ax.scatter(*zip(*pts),color=MODELS[m][1],marker=MARKERS[m],s=11,zorder=4)
    for ax in axes:
        ax.set(xlabel=xlabel,ylabel=ylabel);style(ax)
        if n==9:ax.set(xlim=(0,end),ylim=(-1,None))
    if n==4:
        axes[0].set_title('Complete trade-off sets');axes[1].set_title('Low infrastructure cost');axes[1].set_xlim(0,.25)
    legend(axes[0],loc='best');save(fig,dest)
    if n==9:
        # Also update the individual ChatGPT front retained alongside the output.
        p=c/'chatgpt/pareto-front.png'
        if p.exists():
            fig,ax=figure();pts=sorted((t,w) for w,t in load_json(c/'chatgpt/official-verification.json')['fitness_pairs'])
            model_step(ax,'chatgpt',*zip(*pts),end=end);ax.set(xlabel=xlabel,ylabel=ylabel,xlim=(0,end),ylim=(-1,None));style(ax);legend(ax);save(fig,p)


def history_detail(c,m):
    p=ROOT/'results/search-details'/c.parent.parent.name/c.name/m/'plot-points.csv.gz'
    return rows(p) if p.is_file() else []


def last_record(c,m,n,meta):
    a=load_json(c/m/'log-audit.json')
    if n==6:return meta['timing'].get('driver_elapsed_seconds') if m=='claude' else None
    if n==9 and m=='chatgpt':return a['primary']['last_elapsed_seconds']
    if n==10:return a['original_search_end_seconds']
    if n==8 and m=='claude':return a['last_log_time_seconds']
    if n==9 and m=='claude':return a['last_elapsed_seconds']
    if n==11 and m=='chatgpt':return a['winning_elapsed_seconds']
    if n in (7,8,11) and (m=='chatgpt' or n==11):
        detail=history_detail(c,m)
        if detail:return max(float(r['x']) for r in detail)
    return None


def paired_per_problem(n,c,pid,meta,public,assets):
    series={};validations={}
    for m in MODELS:
        data=rows(assets[f'{m}-convergence.csv']);key='official_fitness' if 'official_fitness' in data[0] else 'fitness'
        if n==9 and m=='chatgpt':
            validations[m]=[(float(r['elapsed_seconds']),float(r[key])) for r in data if r['stage']=='verified']
            data=[r for r in data if r['stage']=='population']
        series[m]=spec(data,key,end=last_record(c,m,n,meta[m]),warm=(n,pid,m) in WARM)
    ylabel='Fitness (negative hypervolume)' if n==9 else 'Fitness (days)' if n==10 else 'Fitness (lower is better)'
    paired(series,public,assets['convergence.png'],ylabel=ylabel,validations=validations)
    if n in (6,7):paired(series,public,assets['convergence-detail.png'],title='Detail near public best',zoom=zoom_near(public,meta),ylabel=ylabel)


def advertising(c,meta,public,assets):
    series={};feasible={};mse={}
    for m in MODELS:
        data=rows(assets[f'{m}-convergence.csv']);ms=rows(assets[f'{m}-mse-convergence.csv']);end=last_record(c,m,11,meta[m])
        if m=='claude':
            data=[r for r in data if r['scope']=='campaign'];ms=[r for r in ms if r['scope']=='campaign']
        series[m]=spec(data,'official_fitness',end=end)
        feasible[m]=spec([r for r in data if float(r['mse'])<=.05 and float(r['official_fitness'])<3895],'official_fitness',end=end)
        mse[m]=(ms,end)
    log=log_appropriate(series)
    paired(series,public,assets['convergence.png'],title='All recorded improvements',log=log)
    hi=max(float(r['official_fitness']) for s in feasible.values() for r in s['seq'])
    paired(feasible,public,assets['convergence-detail.png'],title='Feasible fleet size',zoom=(public-.3,hi+.35),ylabel='Feasible fitness',log=log)
    fig,axes=figure(10.6,3.8,ncols=3,sharex=True,sharey=True)
    for ax,k in zip(axes,(27,28,29)):
        groups={m:spec([r for r in mse[m][0] if int(r['spacecraft'])==k],'mse',end=mse[m][1]) for m in MODELS}
        for m in MODELS:graph(ax,m,**groups[m])
        ax.axhline(.05,color='#555b61',ls='--',linewidth=1.1,label='Feasibility threshold')
        ax.set(title=f'{k} spacecraft',xlabel='Recorded elapsed time (s)'+(' · log scale' if log else ''))
        if log:ax.set_xscale('log');ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}'))
        style(ax)
    axes[0].set_ylabel('Mean squared waveform error');save(fig,assets['mse-convergence.png'])


def logistics(c,meta,public,assets):
    g='chatgpt';a='claude';cl=MODELS[a][1]
    gd=rows(assets['chatgpt-convergence.csv']);cd=rows(assets['claude-plot-data.csv']);end=meta[g]['timing'].get('problem_elapsed_seconds')
    if c.name=='trajectory-matching':
        detail=history_detail(c,g)
        x,y=numeric(detail,'y','x')
        # Both sets count only recorded complete-fleet assemblies, not trials
        # of individual trajectories. No timestamps exist for Claude's four.
        gt=[dict(record=i,fitness=v) for i,v in enumerate(y,1)]
        series={g:spec(gt,'fitness',time='record',warm=True),a:spec(cd,'official_fitness',time='assembly_record',warm=True)}
        paired(series,public,assets['convergence.png'],xlabel='Recorded full-fleet assembly',integer_axis=True,log=False)
        fig,ax=figure();ax.scatter(x,y,color=MODELS[g][1],marker=MARKERS[g],s=27,alpha=.55,label='Completed fleet evaluations');graph(ax,g,gd,'official_fitness',end=x[-1],warm=True);axes_finish(ax,public);save(fig,assets['chatgpt-time-history.png'])
    else:
        groups=defaultdict(list)
        for r in cd:groups[r['run']].append(r)
        # The longest-retained worker logs the incumbent bias targets that end
        # at the reported best. No fabricated global offset or merge of clocks.
        run=max(groups,key=lambda k:len(groups[k]));assert run.endswith('bpbias_1.csv')
        series={g:spec(gd,'official_fitness',end=end),a:spec(groups[run],'bias_target_fitness',time='elapsed_seconds_in_run',warm=True)}
        xlabel='Recorded elapsed time (s) · Claude final stage'
        paired(series,public,assets['convergence.png'],xlabel=xlabel,title='Recorded fitness progress')
        paired(series,public,assets['convergence-detail.png'],xlabel=xlabel,title='Detail near public best',zoom=zoom_near(public,meta,extra=[float(groups[run][0]['bias_target_fitness'])]))
        fig,axes=figure(10.6,4.0,ncols=len(groups),squeeze=False)
        for ax,(run,group) in zip(axes[0],sorted(groups.items())):
            x,y=numeric(group,'pre_recombination_candidate_fitness','elapsed_seconds_in_run')
            ax.scatter(x,y,s=14,marker=MARKERS[a],color=cl,alpha=.45,label='BP candidate before recombination')
            graph(ax,a,group,'bias_target_fitness',time='elapsed_seconds_in_run',label='Claude · recorded bias target',warm=True,best=False)
            v=meta[a]['result']['official_fitness']
            if v!=public:ax.axhline(v,color='#555b61',ls=':',linewidth=1.1,label='Validated fitness')
            ax.set_title(run.rsplit('/',1)[-1]);axes_finish(ax,public,xlabel='Recorded elapsed time within run (s)')
        save(fig,assets['claude-search-history.png'])


def redraw(challenge=None, problem=None):
    configure()
    from plot_solutions import redraw_solution_plots
    for cid,entry in CONTENT.items():
        n=int(cid[:2])
        if challenge is not None and n!=challenge:continue
        for pid,p in entry['problems'].items():
            if problem is not None and pid!=problem:continue
            c,meta,public,assets=context(cid,pid,p)
            if n<=5:combined(n,cid,pid,c,meta,public,assets)
            elif n==11:advertising(c,meta,public,assets)
            elif n==12:logistics(c,meta,public,assets)
            else:paired_per_problem(n,c,pid,meta,public,assets)
            if n in (2,4,9):front(n,c,assets)
            redraw_solution_plots(n,c,meta,assets)
            # Clean only superseded analyst-generated comparison figures.
            # The source logs, compact CSVs and solution files are untouched.
            if n>=7:
                retained=set(assets.values())
                for m in MODELS:
                    for name in ('convergence.png','mse-convergence.png','search-history.png'):
                        obsolete=c/m/name
                        if obsolete not in retained:obsolete.unlink(missing_ok=True)
            print('Redrawn',cid,pid,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--challenge',type=int,choices=range(1,13));parser.add_argument('--problem');args=parser.parse_args();redraw(args.challenge,args.problem)
