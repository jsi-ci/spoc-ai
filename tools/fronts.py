"""Generate final bi-objective fronts from independently replayed objective pairs."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs'
def generate():
    data=json.loads((DOCS/'data.json').read_text())
    charts=json.loads((DOCS/'chart-data.json').read_text())
    for p in data['problems']:
        if p['objectives']!=2: continue
        key=p['id']
        a=json.loads((DOCS/'replay'/f'{key}.json').read_text())
        pts=np.asarray(a['objectives_replayed'],dtype=float)
        assert pts.ndim==2 and pts.shape[1]==2 and len(pts)==a['vectors']
        keep=np.array([not np.any(np.all(pts<=v,axis=1)&np.any(pts<v,axis=1)) for v in pts])
        assert keep.all(), f'{key}: saved set contains dominated points'
        pts=pts[np.argsort(pts[:,0])]
        assert np.isfinite(pts).all()
        if key=='trappist-tour':
            xlabel='Total velocity increment Δv (m/s)'; ylabel='Total tour duration (days)'
            ref=(2500,4000)
        elif key=='quantum-communications-constellations':
            xlabel='Normalized mean communication cost'; ylabel='Normalized infrastructure cost'
            ref=(1.2,1.4)
        else:
            xlabel='Maximum elimination degree after cutoff'; ylabel='Cutoff (initially eliminated vertices)'
            n=p['dimensions']-1;ref=(n,n)
        fig,ax=plt.subplots(figsize=(8,4.35),dpi=150)
        ax.plot(pts[:,0],pts[:,1],color='#9fc4c1',lw=1.5,zorder=1)
        ax.scatter(pts[:,0],pts[:,1],s=22 if len(pts)>30 else 38,c='#116b61',edgecolors='white',linewidths=.5,zorder=2)
        ax.set_xlabel(xlabel+' ↓',fontsize=11); ax.set_ylabel(ylabel+' ↓',fontsize=11)
        ax.set_title(f'Final Pareto front — {len(pts)} independently replayed solutions',loc='left',fontsize=12,fontweight='medium')
        ax.grid(alpha=.22); ax.spines[['right','top']].set_visible(False)
        ax.ticklabel_format(style='plain',useOffset=False)
        if key.endswith('-graph'):
            from matplotlib.ticker import MaxNLocator
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        fig.tight_layout(pad=1.0)
        name=key+'-front.png'
        fig.savefig(DOCS/'charts'/name,bbox_inches='tight',facecolor='white');plt.close(fig)
        charts[key].update(front_plot=name,front_count=len(pts),front_axes=[xlabel,ylabel],front_reference=list(ref))
        print(key,len(pts),name)
    (DOCS/'chart-data.json').write_text(json.dumps(charts,indent=2)+'\n')
if __name__=='__main__':generate()
