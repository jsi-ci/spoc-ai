"""Regenerate the official-fitness plot from the original full-fleet history."""
import csv
from common import ROOT,problem_path,load_json,check_sha
from wormhole import CID
def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    c=problem_path(CID,'main')/'chatgpt';a=load_json(c/'log-audit.json');log=ROOT/a['source_log'];check_sha(log,a['source_log_sha256'])
    best=float('inf');curve=[]
    with log.open(newline='') as f:
        for row in csv.DictReader(f):
            v=float(row['score'])
            if int(row['feasible']) and v<best:best=v;curve.append((float(row['elapsed_seconds']),v,row['run']))
    with (c/'convergence.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['elapsed_seconds','official_fitness','stage']);w.writerows((t,v,'official') for t,v,_ in curve)
    fig,ax=plt.subplots(figsize=(8,4));ax.step([t for t,_,_ in curve],[v for _,v,_ in curve],where='post',color='#1459a0',label='ChatGPT');ax.axhline(load_json(c/'metadata.json')['leaderboard']['best_official_fitness'],ls='--',color='#747780',label='Public best (Dec 18)');ax.set(xlabel='Original optimization clock (s)',ylabel='Official fitness (lower is better)');ax.legend();ax.grid(alpha=.2);fig.tight_layout();fig.savefig(c/'convergence.png',dpi=180);plt.close(fig)
if __name__=='__main__':main()
