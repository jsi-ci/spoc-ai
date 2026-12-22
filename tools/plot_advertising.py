"""Rebuild compact convergence tables from the original full-call ledger and plot the verified waveform."""
import csv
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import ROOT,problem_path,load_json,check_sha
CID='11-luna-tomato-advertising'

def main():
    c=problem_path(CID,'main')/'chatgpt'
    log=load_json(c/'log-audit.json')
    # The source log remains outside Git; never replace the original clock.
    src=ROOT/'data'/CID/'original-chatgpt/evaluations.csv'
    m=load_json(c/'metadata.json')['evaluation_log'];check_sha(src,m['source_log_sha256'])
    rows=list(csv.DictReader(src.open()))
    assert len(rows)==m['total_rows']
    best=float('inf');curve=[];by=defaultdict(list);minerr=defaultdict(lambda:float('inf'))
    for r in rows:
        i,t,k,s,e=int(r['evaluation']),float(r['elapsed_seconds']),int(r['spacecraft']),float(r['score']),float(r['mse'])
        if s<best:best=s;curve.append((i,t,s,k,e,r['label']))
        if e<minerr[k]:minerr[k]=e;by[k].append((i,t,e,s,r['label']))
    assert [list(x) for x in curve]==m['official_curve']
    assert {str(k):[list(x) for x in v] for k,v in by.items()}==m['mse_curves_by_fleet']
    def write(name,header,rows):
        with (c/name).open('w',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
    write('convergence.csv',['evaluation','elapsed_seconds','official_fitness','spacecraft','mse','label'],curve)
    write('mse-convergence.csv',['spacecraft','evaluation','elapsed_seconds','mse','official_fitness','label'],[(k,*x) for k,v in sorted(by.items()) for x in v])
    end=float(rows[-1]['elapsed_seconds'])
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
    fig,(ax,bx)=plt.subplots(2,1,figsize=(9,5.5),sharex=True,gridspec_kw={'height_ratios':[1.15,1]})
    for a in (ax,bx):a.grid(alpha=.22);a.set_xlim(0,end)
    t=[r[1] for r in curve]+[end];s=[r[2] for r in curve]+[curve[-1][2]]
    ax.step(t,s,where='post',color='#166d9a',lw=2);ax.set_ylabel('Fitness');ax.set_title('Best official fitness on the original optimization clock',loc='left',weight='bold')
    valid=[r for r in curve if r[2]<3895]
    bx.step([r[1] for r in valid]+[end],[r[2] for r in valid]+[valid[-1][2]],where='post',lw=2,color='#166d9a')
    bx.axhline(28,color='#b45309',ls='--',label='Public best: 28');bx.set_ylim(27.75,29.3);bx.set_yticks([28,29]);bx.set_ylabel('Feasible fitness');bx.set_xlabel('Elapsed time (s)');bx.legend(loc='upper right',frameon=False)
    bx.annotate('First 28-craft feasible fleet',xy=(valid[-1][1],28),xytext=(valid[-1][1]+50,28.6),arrowprops={'arrowstyle':'->','color':'#555'})
    fig.tight_layout();fig.savefig(c/'convergence.png',bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4.2));colors={27:'#b45309',28:'#166d9a',29:'#64748b'}
    for k,v in sorted(by.items()):
        ax.step([r[1] for r in v]+[end],[r[2] for r in v]+[v[-1][2]],where='post',color=colors[k],lw=2,label=f'{k} spacecraft')
    ax.axhline(.05,color='#333',ls='--',label='Feasibility threshold');ax.set(xlabel='Elapsed time (s)',ylabel='Mean squared waveform error',xlim=(0,end));ax.set_title('Search progress at fixed fleet sizes',loc='left',weight='bold');ax.grid(alpha=.2);ax.legend(frameon=False,ncol=2);fig.tight_layout();fig.savefig(c/'mse-convergence.png',bbox_inches='tight');plt.close(fig)
    signal=list(csv.DictReader((c/'signal.csv').open()))
    t=[float(r['days']) for r in signal];y=[float(r['target']) for r in signal];p=[float(r['reconstruction']) for r in signal]
    fig,(ax,bx)=plt.subplots(2,1,figsize=(10,5.2),gridspec_kw={'height_ratios':[1,1]})
    for a in [ax,bx]:
        a.plot(t,y,color='#94a3b8',lw=1.5,drawstyle='steps-post',label='Target')
        a.plot(t,p,color='#166d9a',lw=1.0,drawstyle='steps-post',label='Reconstructed')
        a.set_ylim(-.12,1.14);a.set_ylabel('Occultation');a.set_xlabel('Days');a.set_yticks([0,1]);a.grid(alpha=.2)
    ax.set_xlim(t[0],t[-1]);ax.set_title('28-spacecraft Morse-code advertisement',loc='left',weight='bold');ax.legend(loc='lower right',bbox_to_anchor=(1,1.02),ncol=2,frameon=False)
    bx.set_xlim(t[0],t[0]+(t[-1]-t[0])*.13);bx.set_title('Detail: start of the advertisement',loc='left',weight='bold')
    fig.tight_layout();fig.savefig(c/'signal.png',bbox_inches='tight');plt.close(fig)
if __name__=='__main__':
    main()
    from plot_website import redraw
    redraw(11)
