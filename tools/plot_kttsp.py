"""Reproduce the original KTTSP campaign curves and route-structure plots."""
import argparse,csv,json,math
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from common import ROOT,load_json,check_sha
from kttsp import CID,IDS,FILES,TARGETS,decompose

def plot(c,convergence):
    m=c/'chatgpt';meta=load_json(m/'metadata.json');best=meta['leaderboard']['best_official_fitness']
    with (m/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness','method']);w.writerows(convergence)
    fig,ax=plt.subplots(figsize=(7.8,4.2),layout='constrained')
    xs=[r[1] for r in convergence];ys=[r[2] for r in convergence]
    end=meta['evaluation_log']['original_search_end_seconds']
    ax.step(xs+[end],ys+[ys[-1]],where='post',color='#166c76',linewidth=2,label='ChatGPT best feasible')
    ax.scatter(xs,ys,s=14,color='#166c76',zorder=3)
    ax.axhline(best,linestyle='--',color='#a35b36',label='Public best (Dec 18)')
    ax.set_xlim(left=0);ax.set_xlabel('Elapsed time on shared search clock (s)');ax.set_ylabel('Fitness (days)');ax.grid(alpha=.22);ax.legend(fontsize=9)
    fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)

    x=load_json(m/'solution.json');d,f,ids=decompose(c,x)
    data=np.loadtxt(c/'official/data/spoc4/kttsp/problems'/f'{FILES[c.name]}.kttsp',skiprows=5)
    times=np.array([0,*[a+b for a,b in zip(d,f)]])
    inclination=np.degrees(data[ids,2]);shell=data[ids,0]>1e7
    fig,ax=plt.subplots(figsize=(7.8,4.6),layout='constrained')
    ax.plot(times,inclination,c='#9aa8ad',linewidth=.75,alpha=.8)
    ax.scatter(times[~shell],inclination[~shell],s=12,c='#245da0',label='Low orbit',zorder=3)
    ax.scatter(times[shell],inclination[shell],s=10,c='#168479',label='High orbit',zorder=3)
    if (m/'official-verification.json').is_file():
        exceptions=load_json(m/'official-verification.json')['exception_legs']
        for j in exceptions:
            ax.plot(times[j-1:j+1],inclination[j-1:j+1],c='#c66838',linewidth=2.2,zorder=4,label='Exceptional transfer' if j==exceptions[0] else None)
    ax.set_xlabel('Mission elapsed time (days)');ax.set_ylabel('Orbital inclination (degrees)');ax.set_yticks([0,45,90,135,180]);ax.set_ylim(-5,185);ax.set_xlim(left=0);ax.grid(alpha=.22);ax.legend(loc='best',fontsize=8)
    fig.savefig(m/'route-structure.png',dpi=180);plt.close(fig)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--problem',choices=IDS);args=p.parse_args()
    for pid in (args.problem,) if args.problem else IDS:
        c=ROOT/'challenges'/CID/'problems'/pid;m=c/'chatgpt';a=load_json(m/'log-audit.json');log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
        rows=list(csv.DictReader(log.open()));assert len(rows)==a['total_rows']
        best=float('inf');curve=[]
        for i,row in enumerate(rows[:a['original_search_rows']],1):
            assert int(row['evaluation'])==i
            v=float(row['score_days'])
            if int(row['valid']) and v<best:
                best=v;curve.append([i,float(row['elapsed_seconds']),v,row['method']])
        assert curve==a['convergence']
        plot(c,curve)
        print(pid,'verified raw log and regenerated figures')
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(10,selected)
