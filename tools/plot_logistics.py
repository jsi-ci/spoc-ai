"""Derive official-fitness histories from external logs and plot verified transfer diagnostics."""
import csv,gzip
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from common import ROOT,problem_path,load_json,check_sha
from logistics import CID,IDS

def main():
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
    for pid in IDS:
        c=problem_path(CID,pid);m=c/'chatgpt';a=load_json(m/'log-audit.json');meta=load_json(m/'metadata.json')
        p=ROOT/a['source_log'];check_sha(p,a['source_log_sha256'])
        reader=gzip.open(p,'rt') if pid.startswith('matching') else p.open()
        with reader as f:rows=list(csv.DictReader(f))
        assert len(rows)==a['total_rows']
        t=np.array([float(r['elapsed_seconds']) for r in rows]);s=np.array([float(r['score']) for r in rows])
        best=np.minimum.accumulate(s);idx=np.r_[True,best[1:]<best[:-1]]
        curve=list(zip(np.flatnonzero(idx)+1,t[idx],best[idx]))
        assert [list(k) for k in curve]==[k[:3] for k in a['official_min_curve']]
        with (m/'convergence.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(['evaluation','elapsed_seconds','official_fitness']);w.writerows(curve)
        fig,ax=plt.subplots(figsize=(8.8,4.2))
        end=t[-1];tx=np.r_[t[idx],end];value=np.r_[best[idx],best[-1]]
        if pid=='trajectory-matching':
            ax.scatter(t,s,alpha=.72,color='#64748b',s=30,label='Completed ESA evaluations')
        ax.step(tx,value,where='post',color='#166d9a',lw=2,label='Best official fitness')
        ax.axhline(meta['leaderboard']['best_official_fitness'],color='#b45309',ls='--',label='Public best')
        ax.set(xlabel='Elapsed time (s)',ylabel='Fitness (lower is better)',xlim=(0,end*1.03))
        ax.ticklabel_format(axis='y',style='plain',useOffset=False)
        ax.grid(alpha=.22);ax.legend(frameon=False,loc='best');ax.set_title({'matching-i':'Matching I','matching-ii':'Matching II','trajectory-matching':'Trajectory Matching'}[pid]+': original optimization progress',loc='left',weight='bold')
        fig.tight_layout();fig.savefig(m/'convergence.png',bbox_inches='tight');plt.close(fig)
    m=problem_path(CID,'trajectory-matching')/'chatgpt'
    with (m/'transfers.csv').open() as f:z=list(csv.DictReader(f))
    days=np.array([float(r['duration_days']) for r in z]);mass=np.array([float(r['delivered_mass_kg']) for r in z]);rate=np.array([float(r['max_destination_rate_kg_per_day']) for r in z]);cap=np.array([r['capacity_limited']=='True' for r in z])
    fig,ax=plt.subplots(figsize=(9,4.6))
    for mask,label,color,marker in [(~cap,'Payload limited','#166d9a','o'),(cap,'Route-capacity limited','#b45309','D')]:
        ax.scatter(days[mask],mass[mask],s=22,alpha=.7,color=color,marker=marker,label=f'{label} ({sum(mask)})')
    ax.axvline(15,color='#64748b',ls=':',label='15-day reference');ax.set(xlabel='Earth-to-Moon flight duration (days)',ylabel='Delivered tomatoes (kg)')
    ax.set_title('The 400 independently verified flights',loc='left',weight='bold');ax.grid(alpha=.22);ax.legend(frameon=False,loc='center right');fig.tight_layout();fig.savefig(m/'flight-tradeoff.png',bbox_inches='tight');plt.close(fig)
if __name__=='__main__':
    main()
    from plot_website import redraw
    redraw(12)
