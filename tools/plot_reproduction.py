#!/usr/bin/env python3
"""Plot the retained best official fitness of a compact execution report."""
import argparse,csv,io,json,os,zipfile
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    with zipfile.ZipFile(a.report) as z:
        d=json.loads(z.read('run.json'))
        rows=list(csv.DictReader(io.StringIO(z.read('convergence.csv').decode())))
    if not rows:raise ValueError('No recorded fitness improvements')
    x=[float(r['elapsed_seconds'])/60 for r in rows]
    y=[float(r['official_fitness']) for r in rows]
    old=d['comparison']['archived_official_fitness']
    os.environ.setdefault('MPLBACKEND','Agg')
    import matplotlib.pyplot as plt
    color={'chatgpt':'#087f8c','claude':'#cb6b4c'}[d['model']]
    name={'chatgpt':'ChatGPT','claude':'Claude'}[d['model']]
    fig,axes=plt.subplots(1,2,figsize=(10.5,4.4),sharex=True)
    fig.subplots_adjust(left=.09,right=.98,bottom=.18,top=.75,wspace=.31)
    for ax in axes:
        ax.step(x,y,where='post',color=color,linewidth=1.8,label=f'{name} new execution')
        ax.scatter(x,y,s=13,color=color)
        if d.get('historical_search_inputs_used') is True or d.get('historical_optimized_inputs_used') is True or d.get('original_solution_used_as_search_input') is True:
            from plot_search_details import warm_marker
            warm_marker(ax,x[0],y[0],color)
        ax.axhline(old,ls='--',color='#555555',linewidth=1,label='Original delivered fitness')
        ax.set_xlabel('Elapsed execution time (min)');ax.grid(alpha=.22);ax.set_xlim(0,max(x)*1.03)
        ax.set_ylabel('Official fitness (lower is better)' if ax==axes[0] else 'Official fitness')
    # The detail shows the last few improvements and original result without negating fitness.
    lo=min(old,y[-1]);hi=max(old,y[-1]);span=max(abs(hi-lo)*5,abs(lo)*.01,1e-6)
    axes[1].set_ylim(lo-span*.1,hi+span)
    axes[0].set_title('All retained improvements');axes[1].set_title('Detail near original fitness')
    handles,labels=axes[0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=2,loc='upper center',bbox_to_anchor=(.50,.88),frameon=False)
    fig.suptitle(f'Delivery Scheduling — {name} reproduced execution',x=.5,y=.98,fontsize=15)
    fig.text(.09,.045,'Elapsed from execution start, including preparation. Best recorded feasible schedules.',fontsize=9)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    if a.out.exists():raise FileExistsError(a.out)
    fig.savefig(a.out,dpi=180);print(a.out)
if __name__=='__main__':main()
