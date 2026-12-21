#!/usr/bin/env python3
"""Plot the retained feasible schedules, not internal optimization evaluations."""
import argparse,csv,os
from pathlib import Path
from collections import defaultdict
from common import ROOT,CHALLENGE

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,default=ROOT/'results/01-delivery-scheduling-convergence.csv');p.add_argument('--out',type=Path,default=ROOT/'runs/01-delivery-scheduling/main/convergence.png');a=p.parse_args();os.environ.setdefault('MPLBACKEND','Agg');import matplotlib.pyplot as plt
    groups=defaultdict(list)
    with a.input.open() as f:
        for r in csv.DictReader(f):groups[r['model']].append((float(r['elapsed_seconds'])/60,float(r['official_fitness'])))
    # The first panel shows the full recorded range; the second makes the near-leader
    # progress visible without hiding early ChatGPT records. Neither extends a curve
    # beyond its last recorded improvement.
    from matplotlib.ticker import FuncFormatter
    fig,axes=plt.subplots(1,2,figsize=(10.5,4.6),sharex=True)
    fig.subplots_adjust(left=.09,right=.98,bottom=.22,top=.70,wspace=.31)
    colors={'chatgpt':'#087f8c','claude':'#cb6b4c'}; names={'chatgpt':'ChatGPT','claude':'Claude'}
    for ax in axes:
        for m,vs in groups.items():
            vs.sort();ax.step([x for x,y in vs],[y for x,y in vs],where='post',label=names[m],color=colors[m],linewidth=1.8);ax.scatter([x for x,y in vs],[y for x,y in vs],s=11,color=colors[m])
            # Both schedule-only histories begin after window optimization.
            if ax is axes[0] or -9.60 <= vs[0][1] <= -9.49:
                from plot_search_details import warm_marker
                warm_marker(ax,*vs[0],colors[m])
        ax.axhline(-9.593932151794434,linestyle='--',color='#555555',linewidth=1,label='Leaderboard best (December 18)')
        ax.set_xscale('log');ax.grid(alpha=.22);ax.set_xlabel('Elapsed time (min)');ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}'))
    axes[0].set_title('All retained improvements');axes[0].set_ylabel('Official fitness (lower is better)')
    axes[1].set_title('Detail near leaderboard best');axes[1].set_ylim(-9.600,-9.49);axes[1].set_ylabel('Official fitness')
    handles,labels=axes[0].get_legend_handles_labels();unique=dict(zip(labels,handles));fig.legend(unique.values(),unique.keys(),ncol=2,loc='upper center',bbox_to_anchor=(.50,.91),frameon=False)
    fig.suptitle('Delivery Scheduling: best recorded fitness',x=.5,y=.98,fontsize=15)
    fig.text(.09,.075,'Elapsed from optimization start. ChatGPT: evaluation time; Claude: run-end time.',fontsize=9)
    fig.text(.09,.035,'Stars: first recorded schedules after window optimization; not the time of initialization.',fontsize=9)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    if a.out.exists():raise FileExistsError(f'Will not overwrite {a.out}')
    fig.savefig(a.out,dpi=180);print(a.out)
if __name__=='__main__':main()
