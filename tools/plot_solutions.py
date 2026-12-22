"""Draw standardized solution characteristics from the saved validated data.

Colors encode model identity unless colors denote a problem property (e.g.
materials or cube types). No new optimization or evaluator calls are needed.
"""
import csv
import numpy as np
import matplotlib.pyplot as plt
from plot_style import MODELS, MARKERS, LINESTYLES, configure, style, legend
from common import load_json


def rows(path):
    with path.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))


def save(fig,path):
    fig.savefig(path,dpi=180,bbox_inches='tight',facecolor='white');plt.close(fig)


def variance(c,meta,assets):
    fig,ax=plt.subplots(figsize=(6.4,4.2),layout='constrained');x=np.arange(12)
    for i,(m,(label,col)) in enumerate(MODELS.items()):
        y=[s['scaled_variance'] for s in meta[m]['result']['ships']]
        ax.bar(x+(i-.5)*.37,y,.37,label=label,color=col)
    ax.set(xlabel='Ship (zero-based)',ylabel='Scaled travel-time variance',xticks=x);style(ax);legend(ax);save(fig,assets['ship-variances.png'])


def route_structure(c,assets):
    from kttsp import FILES,decompose
    orbits=np.loadtxt(c/'official/github'/f'{FILES[c.name]}.kttsp',skiprows=5)
    for m,(label,col) in MODELS.items():
        d,f,ids=decompose(c,load_json(c/m/'solution.json'))
        t=np.array([0,*[a+b for a,b in zip(d,f)]])
        inc=np.degrees(orbits[ids,2]);high=orbits[ids,0]>1e7
        tr=rows(c/m/'transfers.csv')
        assert len(tr)==len(ids)-1 and [int(r['to_id']) for r in tr]==ids[1:]
        exceptions=[int(r['leg']) for r in tr if int(r['exception'])]
        fig,ax=plt.subplots(figsize=(6.4,4.0),layout='constrained')
        ax.plot(t,inc,color=col,linestyle=LINESTYLES[m],lw=.85,alpha=.72)
        ax.scatter(t[~high],inc[~high],marker=MARKERS[m],s=13,color=col,label='Low orbit',zorder=3)
        ax.scatter(t[high],inc[high],marker=MARKERS[m],s=12,facecolors='white',edgecolors=col,lw=.75,label='High orbit',zorder=3)
        for j in exceptions:ax.plot(t[j-1:j+1],inc[j-1:j+1],color='#4b5358',lw=1.9,ls=':',label='Exceptional transfer' if j==exceptions[0] else None,zorder=4)
        ax.set(title=label,xlabel='Mission elapsed time (days)',ylabel='Orbital inclination (degrees)',yticks=[0,45,90,135,180],ylim=(-5,185),xlim=(0,None));style(ax)
        h,l=ax.get_legend_handles_labels();fig.legend(h,l,loc='outside upper center',ncols=3,fontsize=8,frameon=False)
        save(fig,assets[f'{m}-route-structure.png'])


def waveform(c,assets):
    for m,(label,col) in MODELS.items():
        data=rows(c/m/'signal.csv');t=[float(r['days']) for r in data];target=[float(r['target']) for r in data];actual=[float(r['reconstruction']) for r in data]
        fig,axes=plt.subplots(2,1,figsize=(6.4,5.1),layout='constrained')
        for ax,lim,title in [(axes[0],(t[0],t[-1]),'Full advertisement'),(axes[1],(t[0],t[0]+(t[-1]-t[0])*.13),'Detail: start of advertisement')]:
            ax.step(t,target,where='post',color='#777e86',lw=1.2,label='Target')
            ax.step(t,actual,where='post',color=col,ls=LINESTYLES[m],lw=1.1,label=label)
            ax.set(title=title,xlabel='Days',ylabel='Occultation',xlim=lim,ylim=(-.12,1.14),yticks=[0,1]);style(ax)
        h,l=axes[0].get_legend_handles_labels();fig.legend(h,l,loc='outside upper center',ncols=2,fontsize=9,frameon=False);save(fig,assets[f'{m}-signal.png'])


def flights(c,assets):
    ds={m:rows(c/m/'transfers.csv') for m in MODELS}
    xmax=max(float(r['duration_days']) for d in ds.values() for r in d);ymax=max(float(r['delivered_mass_kg']) for d in ds.values() for r in d)
    for m,(label,col) in MODELS.items():
        fig,ax=plt.subplots(figsize=(6.4,4.2),layout='constrained')
        d=ds[m]
        for limited,text in [(False,'Payload limited'),(True,'Route-capacity limited')]:
            s=[r for r in d if (r['capacity_limited']=='True')==limited]
            x=[float(r['duration_days']) for r in s];y=[float(r['delivered_mass_kg']) for r in s]
            ax.scatter(x,y,s=19,marker=MARKERS[m],edgecolors=col,facecolors='none' if limited else col,alpha=.78,linewidth=.85,label=f'{text} ({len(s)})')
        ax.axvline(15,color='#555b61',ls=':',lw=1,label='15-day reference')
        ax.set(title=label,xlabel='Earth–Moon flight duration (days)',ylabel='Delivered mass (kg)',xlim=(0,xmax*1.03),ylim=(0,ymax*1.04));style(ax)
        h,l=ax.get_legend_handles_labels();fig.legend(h,l,loc='outside upper center',ncols=2,fontsize=8,frameon=False);save(fig,assets[f'{m}-flight-tradeoff.png'])


def redraw_solution_plots(n,c,meta,assets):
    configure()
    if n==6:variance(c,meta,assets)
    elif n==8:
        from plot_interferometric import coverage
        for m in MODELS:coverage(c,m)
    elif n==10:route_structure(c,assets)
    elif n==11:waveform(c,assets)
    elif n==12 and c.name=='trajectory-matching':flights(c,assets)
