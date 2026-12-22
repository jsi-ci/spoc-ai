"""Rebuild Claude's incumbent curves from hash-verified original sparse traces."""
import argparse,csv,math
from common import ROOT,load_json,check_sha,problem_path
from interferometric import CID,IDS
from plot_interferometric import coverage

def regenerate(c):
    m=c/'claude';a=load_json(m/'log-audit.json');log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
    dim=2*load_json(m/'official-verification.json')['grid_width']-1;inc=math.inf;curve=[]
    with log.open(newline='') as f:
        for r in csv.DictReader(f):
            v=-int(r['best_min_count_in_run'])/dim**2 if r['best_min_count_in_run'] else round(float(r['score'])*dim**2)/dim**2
            if v<inc-1e-14:
                inc=v;curve.append((float(r['elapsed_s_since_campaign_start']),v,r['run_id'],r['eval_in_run'],r['event']))
    with (m/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['elapsed_seconds','fitness','run_id','evaluation_in_run','event']);w.writerows(curve)

def plot(c):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    m=c/'claude';meta=load_json(m/'metadata.json');a=meta['evaluation_log'];p=meta['leaderboard']['best_official_fitness']
    rows=list(csv.DictReader((m/'convergence.csv').open()));x=[float(r['elapsed_seconds']) for r in rows];y=[float(r['fitness']) for r in rows]
    fig,ax=plt.subplots(figsize=(8,4.2));ax.step(x+[a['last_log_time_seconds']],y+[y[-1]],where='post',color='#b85b29',lw=2,label='Claude · recorded incumbent')
    ax.scatter(x[-1],y[-1],color='#b85b29',s=24,zorder=3);ax.axhline(p,ls='--',color='#747780',label='Public best (Dec 18)')
    ax.set(xlabel='Elapsed time on original campaign clock (s)',ylabel='Fitness (lower is better)');ax.grid(alpha=.22);ax.legend(frameon=False);fig.tight_layout();fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)
    coverage(c,model='claude')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--problem',choices=IDS);p.add_argument('--stored-curve',action='store_true',help='Plot bundled incumbent data instead of extracting original logs');a=p.parse_args()
    for pid in (a.problem,) if a.problem else IDS:
        c=problem_path(CID,pid)
        if not a.stored_curve:regenerate(c)
        plot(c)
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(8,selected)
