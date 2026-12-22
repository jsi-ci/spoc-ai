"""Recompute the Claude compact convergence data and plot from original logs."""
import argparse,csv,math
from common import ROOT,problem_path,load_json,check_sha
from programmable_cubes import CID,NAMES
def plot(pid,compact_only=False):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    c=problem_path(CID,pid);m=c/'claude';a=load_json(m/'log-audit.json');meta=load_json(m/'metadata.json');r=meta['result'];p=meta['leaderboard']['best_official_fitness']
    if not compact_only:
        log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
        offset=load_json(c/'official/data/spoc3/cubes/problems'/f'{NAMES[pid]}.json')['fitness_offset']
        best=float('inf')
        with log.open(newline='') as f,(m/'convergence.csv').open('w',newline='') as dest:
            w=csv.writer(dest);w.writerow(['elapsed_seconds','fitness','commands','typed_matches','record_type'])
            for row in csv.DictReader(f):
                v=-(.9*int(row['correct_cubes'])/r['cube_count']+.1*(1-int(row['moves_kept'])/r['command_limit'])-offset)/(1-offset)
                assert abs(v-float(row['score']))<5.1e-9
                if v<best-1e-12:
                    best=v;w.writerow([float(row['elapsed_s']),v,int(row['moves_kept']),int(row['correct_cubes']),'reported_official' if row['campaign']=='stage2_postprocessing' else 'C_simulator_formula'])
    rows=list(csv.DictReader((m/'convergence.csv').open()))
    fig,ax=plt.subplots(figsize=(8,4));t=[float(q['elapsed_seconds']) for q in rows];y=[float(q['fitness']) for q in rows]
    ax.step(t,y,where='post',color='#aa5734',lw=2,label='Claude: logged / reconstructed')
    ax.scatter(t,y,color='#aa5734',s=14)
    ax.axhline(p,ls='--',color='#747780',label='Public best (Dec 18)')
    ax.set(xlabel='Recorded problem clock (s)',ylabel='Fitness (lower is better)');ax.grid(alpha=.22);ax.legend(fontsize=9);ax.ticklabel_format(axis='y',style='plain',useOffset=False)
    fig.tight_layout();fig.savefig(m/'convergence.png',dpi=180);plt.close(fig)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--problem',choices=NAMES);p.add_argument('--compact-only',action='store_true');a=p.parse_args()
    for pid in (a.problem,) if a.problem else NAMES:plot(pid,a.compact_only)
if __name__=='__main__':
    main()
    from plot_website import redraw
    import sys
    selected=next((v.split('=',1)[1] for v in sys.argv[1:] if v.startswith('--problem=')),None)
    if '--problem' in sys.argv:selected=sys.argv[sys.argv.index('--problem')+1]
    redraw(7,selected)
