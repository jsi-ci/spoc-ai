"""Regenerate compact official-fitness histories and the fleet comparison."""
import argparse,csv
from common import ROOT,problem_path,load_json,check_sha
from wormhole import CID

def curve_from_log(c,model):
    m=c/model;a=load_json(m/'log-audit.json');log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
    best=float('inf');curve=[]
    with log.open(newline='') as f:
        for row in csv.DictReader(f):
            v=float(row['score'])
            if int(row['feasible']) and v<best:
                best=v;curve.append((float(row['elapsed_seconds' if model=='chatgpt' else 'elapsed_s']),v,'official' if model=='chatgpt' else row['stage']))
    with (m/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['elapsed_seconds','official_fitness','stage']);w.writerows(curve)
    return curve

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--compact-only',action='store_true',help='Use the bundled improvement-only CSVs instead of the original logs.');a=p.parse_args(argv)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    c=problem_path(CID,'main');colors={'chatgpt':'#1459a0','claude':'#aa5734'}
    names={'chatgpt':'ChatGPT','claude':'Claude'}
    curves={};meta={}
    for model in colors:
        m=c/model;meta[model]=load_json(m/'metadata.json')
        if a.compact_only:
            with (m/'convergence.csv').open() as f:curves[model]=[(float(r['elapsed_seconds']),float(r['official_fitness']),r['stage']) for r in csv.DictReader(f)]
        else:curves[model]=curve_from_log(c,model)
    benchmark=meta['chatgpt']['leaderboard']['best_official_fitness']
    fig,axes=plt.subplots(1,2,figsize=(10,4.3),sharey=False)
    for model,ax in zip(colors,axes):
        curve=curves[model];times=[t for t,_,_ in curve];values=[v for _,v,_ in curve]
        end=meta[model]['timing'].get('driver_elapsed_seconds') if model=='claude' else None
        if end and end>times[-1]:times.append(end);values.append(values[-1])
        ax.step(times,values,where='post',color=colors[model],lw=2,label=names[model]);ax.scatter([times[0],curve[-1][0]],[values[0],curve[-1][1]],color=colors[model],s=22,zorder=3)
        if model=='claude':
            from plot_search_details import warm_marker
            warm_marker(ax,times[0],values[0],colors[model])
        ax.axhline(benchmark,ls='--',color='#777',label='Public best (Dec 18)')
        ax.set(title=names[model],xlabel='Original optimization clock (s)',ylabel='Fitness (lower is better)');ax.grid(alpha=.2);ax.legend(fontsize=8)
        ax.margins(x=.06,y=.15)
    fig.tight_layout();fig.savefig(c/'convergence.png',dpi=180);plt.close(fig)
    # A shared physical quantity: independently scored scaled variance for each ship.
    fig,ax=plt.subplots(figsize=(9,4.4));xx=np.arange(12)
    for i,model in enumerate(colors):
        v=[s['scaled_variance'] for s in meta[model]['result']['ships']]
        ax.bar(xx+(i-.5)*.37,v,.37,label=names[model],color=colors[model])
    ax.set(xlabel='Ship (zero-based)',ylabel='Scaled travel-time variance',xticks=xx);ax.grid(axis='y',alpha=.2);ax.legend();fig.tight_layout();fig.savefig(c/'ship-variances.png',dpi=180);plt.close(fig)
if __name__=='__main__':
    main()
    from plot_website import redraw
    redraw(6)
