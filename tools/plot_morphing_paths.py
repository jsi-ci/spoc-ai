"""Plot the saved rovers' validated trajectories over their terrain maps."""
import argparse, gzip, json, math
from common import ROOT,problem_path,load_json,check_sha
from morphing_rovers import CHALLENGE
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from plot_style import MODELS, LINESTYLES
import matplotlib.patheffects as path_effects
from PIL import Image

def plot(paths):
    c=problem_path(CHALLENGE)
    fig,axes=plt.subplots(2,3,figsize=(12,8),layout='constrained')
    colors={m:col for m,(_,col) in MODELS.items()}
    for i,ax in enumerate(axes.flat,1):
        p=next((c/'problem/data/spoc2/morphing/Maps').glob(f'Map{i}.*'))
        with Image.open(p) as im: a=np.asarray(im)
        a=a[:,:,0] if a.ndim==3 else a
        h,w=a.shape
        ax.imshow(a[::3,::3],cmap='gray',origin='upper',extent=(0,w,0,h),alpha=.8)
        for m,color in colors.items():
            for r in paths[m]:
                if r['map']!=i:continue
                ax.plot(r['x'],r['y'],color=color,linestyle=LINESTYLES[m],lw=1.5,alpha=.97,path_effects=[path_effects.Stroke(linewidth=2.8,foreground='white'),path_effects.Normal()])
                if m=='chatgpt':
                    ax.scatter(*r['start'],s=20,facecolors='white',edgecolors='#1e293b',lw=.8,zorder=4)
                    ax.scatter(*r['target'],s=35,marker='D',facecolors='#e8f1ff',edgecolors='#1e293b',lw=.8,zorder=4)
        ax.set_title(f'Map {i}',loc='left',fontweight='bold',fontsize=11);ax.set_xticks([]);ax.set_yticks([]);ax.set_xlim(0,w);ax.set_ylim(0,h)
    fig.legend(handles=[Line2D([0],[0],color=colors['chatgpt'],linestyle=LINESTYLES['chatgpt'],lw=3,label='ChatGPT'),Line2D([0],[0],color=colors['claude'],linestyle=LINESTYLES['claude'],lw=3,label='Claude'),Line2D([0],[0],marker='o',color='none',markerfacecolor='white',markeredgecolor='#1e293b',label='Start'),Line2D([0],[0],marker='D',color='none',markerfacecolor='#e8f1ff',markeredgecolor='#1e293b',label='Sample')],loc='outside lower center',ncols=4,frameon=False)
    fig.savefig(ROOT/'results'/f'{CHALLENGE}-paths.png',dpi=180);plt.close(fig)

def load_paths(path):
    """Check that the plotted coordinates belong to the archived vectors and evaluator."""
    c=problem_path(CHALLENGE)
    with gzip.open(path,'rt',encoding='utf-8') as f: data=json.load(f)
    if (data['schema_version'],data['challenge'],data['problem_id'])!=(1,CHALLENGE,'main'):
        raise ValueError('Unexpected trajectory export schema or problem')
    check_sha(c/'problem'/'official.py',data['evaluator_sha256'])
    paths={}
    for m in MODELS:
        row=data['models'][m];check_sha(c/m/'solution.json',row['solution_sha256'])
        if row['reference_validated_fitness']!=load_json(c/m/'metadata.json')['result']['official_fitness']:
            raise ValueError(f'{m}: reference fitness mismatch')
        records=row['trajectories']
        if sorted((r['map'],r['scenario']) for r in records)!=[(i,j) for i in range(1,7) for j in range(1,6)]:
            raise ValueError(f'{m}: expected all 30 trajectories')
        for r in records:
            if not (len(r['x'])==len(r['y'])==len(r['mode'])>0 and len(r['start'])==len(r['target'])==2):
                raise ValueError(f'{m}: invalid trajectory lengths')
            if not all(math.isfinite(v) for k in ('x','y','start','target') for v in r[k]):
                raise ValueError(f'{m}: nonfinite coordinates')
        paths[m]=records
    return paths

if __name__=='__main__':
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data',type=Path,default=ROOT/'results'/f'{CHALLENGE}-paths.json.gz',help='Validated trajectory export (default: bundled plot data)')
    p.add_argument('--evaluate',action='store_true',help='Instead evaluate both archived vectors in the Morphing Rovers validation environment')
    args=p.parse_args()
    if args.evaluate:
        from morphing_rovers import audit_vector
        c=problem_path(CHALLENGE)
        plot({m:audit_vector(c,load_json(c/m/'solution.json'),trajectories=True)['trajectories'] for m in MODELS})
    else:
        plot(load_paths(args.data))
