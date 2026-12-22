"""Generate compact Claude advertising convergence and waveform plots from verified source data."""
import csv,math
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import ROOT,problem_path,load_json,check_sha
from advertising import CID

def main():
    m=problem_path(CID,'main')/'claude';a=ROOT/'data'/CID/'original-claude';audit=load_json(m/'log-audit.json')
    paths={'campaign':a/'evaluations.csv','final':a/'final_run_evaluations.csv'}
    check_sha(paths['campaign'],audit['source_log_sha256']);check_sha(paths['final'],audit['source_final_log_sha256'])
    curves={};mse_curves=defaultdict(list);ends={}
    for name,p in paths.items():
        rows=sorted(csv.DictReader(p.open()),key=lambda r:(float(r['elapsed_s']),int(r['evaluation'])))
        best=math.inf;curve=[]
        low=defaultdict(lambda:math.inf)
        for r in rows:
            i,t,k,s,e=int(r['evaluation']),float(r['elapsed_s']),int(r['spacecraft']),float(r['official_score']),float(r['official_mse'])
            if s<best:best=s;curve.append((i,t,s,k,e))
            if e<low[k]:low[k]=e;mse_curves[name,k].append((i,t,e,s))
        curves[name]=curve;ends[name]=float(rows[-1]['elapsed_s'])
    def write(name,header,rows):
        with (m/name).open('w',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
    write('convergence.csv',['scope','evaluation','elapsed_seconds','official_fitness','spacecraft','mse'],[(name,*row) for name,v in curves.items() for row in v])
    write('mse-convergence.csv',['scope','spacecraft','evaluation','elapsed_seconds','mse','official_fitness'],[(name,k,*row) for (name,k),v in sorted(mse_curves.items()) for row in v])
    plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
    orange='#ac5d37';fig,(ax,bx)=plt.subplots(2,1,figsize=(9,5.6),gridspec_kw={'height_ratios':[1.15,1]})
    for a0 in (ax,bx):a0.grid(alpha=.22)
    v=curves['campaign'];end=ends['campaign']
    ax.step([r[1] for r in v]+[end],[r[2] for r in v]+[v[-1][2]],where='post',color=orange,lw=2)
    ax.set(xlim=(0,end),ylabel='Fitness',xlabel='Elapsed time (s), merged campaign clock')
    ax.set_title('Campaign: selected fleets, including retrospectively rescored prototypes',loc='left',weight='bold',fontsize=11)
    ax.axvline(2089.103,color='#667780',lw=1,ls='--');ax.text(2089.103+120,900,'First feasible 28',fontsize=9)
    v=[r for r in curves['final'] if r[2]<3895];end=ends['final']
    bx.step([r[1] for r in v]+[end],[r[2] for r in v]+[v[-1][2]],where='post',lw=2,color=orange)
    bx.axhline(28,color='#64748b',ls='--',label='Public best: 28');bx.set(xlim=(0,end),ylim=(27.7,32.4),yticks=[28,29,30,31,32],ylabel='Feasible fitness',xlabel='Elapsed time (s), final fresh run')
    bx.set_title('Final delivered optimizer: progressively reduce fleet size',loc='left',weight='bold',fontsize=11);bx.legend(loc='upper right',frameon=False)
    fig.tight_layout();fig.savefig(m/'convergence.png',bbox_inches='tight');plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,4.2));colors={27:'#b45309',28:orange,29:'#64748b'}
    for k in (27,28,29):
        v=mse_curves['campaign',k];end=ends['campaign']
        ax.step([r[1] for r in v]+[end],[r[2] for r in v]+[v[-1][2]],where='post',color=colors[k],lw=2,label=f'{k} spacecraft')
    ax.axhline(.05,color='#333',ls='--',label='Feasibility threshold');ax.set(xlabel='Elapsed time (s), merged campaign clock',ylabel='Mean squared waveform error',xlim=(0,ends['campaign']))
    ax.set_title('Search progress at fixed fleet sizes',loc='left',weight='bold');ax.grid(alpha=.2);ax.legend(frameon=False,ncol=2);fig.tight_layout();fig.savefig(m/'mse-convergence.png',bbox_inches='tight');plt.close(fig)
    signal=list(csv.DictReader((m/'signal.csv').open()))
    t=[float(r['days']) for r in signal];y=[float(r['target']) for r in signal];p=[float(r['reconstruction']) for r in signal]
    fig,(ax,bx)=plt.subplots(2,1,figsize=(10,5.2))
    for aa in [ax,bx]:
        aa.plot(t,y,color='#94a3b8',lw=1.5,drawstyle='steps-post',label='Target')
        aa.plot(t,p,color=orange,lw=1,drawstyle='steps-post',label='Reconstructed')
        aa.set_ylim(-.12,1.14);aa.set_ylabel('Occultation');aa.set_xlabel('Days');aa.set_yticks([0,1]);aa.grid(alpha=.2)
    ax.set_xlim(t[0],t[-1]);ax.set_title('Claude: 28-spacecraft Morse-code advertisement',loc='left',weight='bold');ax.legend(loc='lower right',bbox_to_anchor=(1,1.02),ncol=2,frameon=False)
    bx.set_xlim(t[0],t[0]+(t[-1]-t[0])*.13);bx.set_title('Detail: start of the advertisement',loc='left',weight='bold');fig.tight_layout();fig.savefig(m/'signal.png',bbox_inches='tight');plt.close(fig)
if __name__=='__main__':
    main()
    from plot_website import redraw
    redraw(11)
