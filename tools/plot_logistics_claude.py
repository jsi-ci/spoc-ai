"""Generate Claude plot inputs and images from the SHA-checked original CSV logs."""
import csv,re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import ROOT,problem_path,load_json,check_sha
from logistics import CID,IDS
def main():
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':150})
    for pid in IDS:
        c=problem_path(CID,pid);m=c/'claude';a=load_json(m/'log-audit.json');ref=load_json(m/'metadata.json')['result']
        path=ROOT/a['source_log'];check_sha(path,a['source_log_sha256'])
        with path.open() as f:
            rd=csv.DictReader(f);scorekey=rd.fieldnames[-1];rows=list(rd)
        if pid.startswith('matching'):
            runs=sorted(set(r['run(log file)'] for r in rows if 'bpbias_' in r['run(log file)']))
            fig,axes=plt.subplots(len(runs),1,figsize=(8.6,2.7*len(runs)),squeeze=False,layout='constrained')
            data=[]
            for ax,run in zip(axes[:,0],runs):
                selected=[r for r in rows if r['run(log file)']==run]
                times=np.array([float(r['elapsed_s_in_run']) for r in selected]);scores=np.array([float(r[scorekey]) for r in selected])
                target=np.array([-float(re.search(r'bias_score=([\d.]+)',r['parameters/representation']).group(1)) for r in selected])
                ax.scatter(times,scores,s=15,color='#b56b38',alpha=.65,label='BP candidate before recombination')
                ax.plot(times,target,'.-',ms=3,lw=.8,color='#344d66',label='Recorded incumbent used as bias')
                ax.scatter(times[0],target[0],s=115,marker='*',color='#344d66',zorder=5,label='First recorded optimized bias target')
                ax.axhline(ref['official_fitness'],color='#555',ls='--',lw=.8,label='Submitted fitness')
                ax.set(title=run.rsplit('/',1)[-1],xlabel='Elapsed time within source run (s)',ylabel='Fitness')
                ax.ticklabel_format(useOffset=False,axis='y')
                for r,t,s,b in zip(selected,times,scores,target):data.append([r['evaluation'],run,t,s,b])
            axes[0,0].legend(loc='best',fontsize=8)
            header=['record','run','elapsed_seconds_in_run','pre_recombination_candidate_fitness','bias_target_fitness']
        else:
            ss=[r for r in rows if r['method'].startswith('OFFICIAL')]
            data=[[i,r['run(log file)'],float(r[scorekey])] for i,r in enumerate(ss,1)]
            header=['assembly_record','run','official_fitness']
            fig,ax=plt.subplots(figsize=(8.8,4.2),layout='constrained')
            xx=[d[0] for d in data];yy=[d[2] for d in data]
            ax.plot(xx,yy,'o-',color='#b56b38');ax.scatter(xx[0],yy[0],marker='*',s=130,color='#b56b38',zorder=4)
            ax.axhline(load_json(c/'chatgpt/metadata.json')['leaderboard']['best_official_fitness'],color='#555',ls='--',lw=.8,label='Public best')
            ax.set(xticks=xx,xlabel='Recorded full-fleet assembly (not total evaluations)',ylabel='Fitness');ax.legend()
        with (m/'plot-data.csv').open('w',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(data)
        fig.savefig(m/'search-history.png',bbox_inches='tight');plt.close(fig)
        if pid=='trajectory-matching':
            with (m/'transfers.csv').open() as f:tr=list(csv.DictReader(f))
            fig,ax=plt.subplots(figsize=(8.8,4.2),layout='constrained')
            for limited,color,label in [('True','#b56b38','Route-capacity limited'),('False','#344d66','Payload limited')]:
                st=[r for r in tr if r['capacity_limited']==limited]
                ax.scatter([float(r['duration_days']) for r in st],[float(r['delivered_mass_kg']) for r in st],s=14,alpha=.6,color=color,label=label)
            ax.set(xlabel='Earth–Moon flight duration (days)',ylabel='Delivered mass (kg)');ax.legend()
            fig.savefig(m/'flight-tradeoff.png',bbox_inches='tight');plt.close(fig)
if __name__=='__main__':
    main()
    from plot_website import redraw
    redraw(12)
