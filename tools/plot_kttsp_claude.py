"""Regenerate Claude convergence and route diagrams from compact audited data."""
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from common import problem_path,load_json
from kttsp import CID,IDS,FILES,decompose


def plot(pid):
    c=problem_path(CID,pid);m=c/'claude';a=load_json(m/'log-audit.json');meta=load_json(m/'metadata.json')
    curve=a['convergence'];x=[r[1] for r in curve];y=[r[2] for r in curve]
    fig,ax=plt.subplots(figsize=(7.8,4.2),layout='constrained')
    ax.step(x+[a['original_search_end_seconds']],y+[y[-1]],where='post',color='#b25e37',label='Claude · reported best feasible')
    ax.scatter(x,y,s=14,color='#b25e37')
    if a['warm_start']:ax.scatter([x[0]],[y[0]],marker='*',s=130,color='#b25e37',edgecolor='#252525',zorder=6,label='First complete tour after staged construction')
    ax.axhline(meta['leaderboard']['best_official_fitness'],linestyle='--',color='#53616c',label='Public best (Dec 18)')
    ax.set(xlim=(0,None),xlabel='Elapsed time on merged per-problem log clock (s)',ylabel='Fitness (days)')
    ax.grid(alpha=.22);ax.legend(fontsize=8);fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)
    v=load_json(m/'solution.json');d,f,ids=decompose(c,v);orbits=np.loadtxt(c/'official/github'/f'{FILES[pid]}.kttsp',skiprows=5)
    times=np.array([0,*[a+b for a,b in zip(d,f)]])
    inc=np.degrees(orbits[ids,2]);shell=orbits[ids,0]>1e7
    fig,ax=plt.subplots(figsize=(7.8,4.6),layout='constrained')
    ax.plot(times,inc,c='#9aa8ad',linewidth=.75,alpha=.8)
    ax.scatter(times[~shell],inc[~shell],s=12,c='#245da0',label='Low orbit',zorder=3)
    ax.scatter(times[shell],inc[shell],s=10,c='#168479',label='High orbit',zorder=3)
    exceptions=load_json(m/'physical-verification.json')['exception_legs']
    for j in exceptions:ax.plot(times[j-1:j+1],inc[j-1:j+1],c='#c66838',linewidth=2.2,zorder=4,label='Exceptional transfer' if j==exceptions[0] else None)
    ax.set(xlabel='Mission elapsed time (days)',ylabel='Orbital inclination (degrees)',yticks=[0,45,90,135,180],ylim=(-5,185),xlim=(0,None));ax.grid(alpha=.22);ax.legend(fontsize=8)
    fig.savefig(m/'route-structure.png',dpi=180);plt.close(fig)
if __name__=='__main__':
    for pid in IDS:plot(pid)
    from plot_website import redraw
    redraw(10)
