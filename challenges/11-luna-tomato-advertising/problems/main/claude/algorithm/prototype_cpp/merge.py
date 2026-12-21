"""Merge every search log into one CSV and score every logged fleet with the official evaluator."""
import csv,glob,sys,os,numpy as np,time,multiprocessing as mp
sys.path.insert(0,'official')
def rows():
    T0=float(open('OPT0.txt').read())
    for fn in sorted(glob.glob('logs/*.csv')):
        with open(fn,newline='') as f:
            for r in csv.DictReader(f):
                if r.get('solution') is None or r['solution'].count(' ')!=int(r['K'])-1 or len(r['solution'].split(' ')[-1].split(':')[-1])<9: continue   # truncated last line of a stopped run
                yield (float(r['elapsed_s']),'exploration (C++ prototype)',os.path.basename(fn)[:-4],int(r['K']),int(r['mismatches']),r['solution'])
    for fn,off,name in FINAL:
        with open(fn,newline='') as f:
            for r in csv.DictReader(f): 
                if r['solution_orbit:phase'] and None not in r.values(): yield (float(r['elapsed_s'])+off,name,f"worker{r['worker']}_{r['phase_of_search']}",int(r['spacecraft']),int(r['mismatched_samples']),r['solution_orbit:phase'])
FINAL=[]
def ev(a):
    global U
    try: U
    except NameError:
        import lta_udp; U=lta_udp.udp
    N=U.num_orbits; x=np.zeros(N*6)
    for c in a[5].split(' '):
        o,p=c.split(':'); o=int(o); k=int(x[o]); assert k<5; x[N+5*o+k]=float(p); x[o]+=1
    ob,num,mse=U.fitness(x,postprocess=True); return float(ob[0]),int(num),float(mse)
if __name__=='__main__':
    T0=float(open('OPT0.txt').read())
    for l in open('final_runs.txt'):
        fn,st,name=l.rstrip('\n').split('|'); FINAL.append((fn,float(st)-T0,name))
    R=sorted(rows(),key=lambda r:r[0]); print('rows',len(R),flush=True); t=time.time(); bad=0; best={}
    with mp.Pool(int(sys.argv[2])) as pool, open(sys.argv[1],'w',newline='') as f:
        w=csv.writer(f); w.writerow(['evaluation','elapsed_s','stage','run','spacecraft','internal_mismatches','official_mse','official_score','feasible','solution_orbit:phase'])
        for i,(r,(ob,num,mse)) in enumerate(zip(R,pool.imap(ev,R,chunksize=64)),1):
            bad+=abs(mse*2710-r[4])>1e-3; w.writerow([i,f'{r[0]:.3f}',r[1],r[2],r[3],r[4],f'{mse:.8f}',f'{ob:.6f}',int(mse<=0.05),r[5]])
            if mse<=0.05: best.setdefault(num,(i,r[0],r[1]))
            m=best.setdefault('min%d'%num,1); best['min%d'%num]=min(m,mse)
    print('done %.0fs; rows where internal and official differ by >0.001 sample: %d'%(time.time()-t,bad)); print(best)
