"""Reevaluate the saved rovers and plot official trajectories over their terrain maps."""
import argparse
from common import ROOT,problem_path,load_json
from morphing_rovers import CHALLENGE,audit_vector
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from plot_style import MODELS, LINESTYLES
import matplotlib.patheffects as path_effects
import imageio.v2 as imageio

def plot(paths):
    c=problem_path(CHALLENGE)
    fig,axes=plt.subplots(2,3,figsize=(12,8),layout='constrained')
    colors={m:col for m,(_,col) in MODELS.items()}
    for i,ax in enumerate(axes.flat,1):
        p=next((c/'problem/data/spoc2/morphing/Maps').glob(f'Map{i}.*'))
        a=imageio.imread(p);a=a[:,:,0] if a.ndim==3 else a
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

if __name__=='__main__':
    c=problem_path(CHALLENGE)
    plot({m:audit_vector(c,load_json(c/m/'solution.json'),trajectories=True)['trajectories'] for m in ('chatgpt','claude')})
