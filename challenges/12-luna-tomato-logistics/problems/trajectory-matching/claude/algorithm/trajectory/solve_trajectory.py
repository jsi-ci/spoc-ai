#!/usr/bin/env python3
"""End-to-end solver for SpOC-4 "Trajectory Matching" (see TRAJECTORY_MATCHING.md).

  search   : MAP-Elites random/perturbative backward integration Moon -> Earth in the BCP (AVX-512, ~40k trajectories/s/core)
  refine   : multiple-shooting trust-region SQP on the elites
  pairs    : continuation of refined families to the assigned (Earth orbit, Moon orbit) pairs, 2/3-impulse optimisation under the depot capacity
  assemble : joint E-L-D assignment, high-precision finalisation with the evaluator's own integrator, official evaluation

Example: python solve_trajectory.py --out results --search-seconds 600 --passes 2 --procs 2
Environment: see environment.yml (pykep 2.6, heyoka, numpy, scipy, eigen) plus g++ with AVX-512 and libmvec."""
import argparse,os,subprocess,time,glob,csv,sys
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(HERE,'..','official_evaluators','data','spoc4','ltl')
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--out',default='results'); ap.add_argument('--search-seconds',type=float,default=600,help='per lunar orbit class'); ap.add_argument('--per-bin',type=int,default=12); ap.add_argument('--passes',type=int,default=2); ap.add_argument('--seeds-per-pair',type=int,default=8); ap.add_argument('--procs',type=int,default=os.cpu_count()); ap.add_argument('--eigen',default=os.path.join(sys.prefix,'include','eigen3')); ap.add_argument('--archive',nargs='*',default=[],help='existing .sols files used as additional seeds/candidates'); ap.add_argument('--skip-search',action='store_true')
    a=ap.parse_args(); out=os.path.abspath(a.out); os.makedirs(out,exist_ok=True); t0=time.time(); el=lambda: time.time()-t0; os.environ['LUNA_DATA']=os.path.abspath(DATA); B=lambda n: os.path.join(out,'bin_'+n)
    subprocess.run(['g++','-Ofast','-march=native','-mprefer-vector-width=512','-o',B('search'),os.path.join(HERE,'src','search.cpp'),'-lmvec','-lm'],check=True)
    for n in ('refine','pairs','reduce'): subprocess.run(['g++','-O3','-march=native','-fno-math-errno','-I',a.eigen,'-o',B(n),os.path.join(HERE,'src',n+'.cpp'),'-lmvec','-lm'],check=True)
    import model
    M=np.loadtxt(os.path.join(DATA,'Moon_orbits.txt'),skiprows=1); fm=['%d','%.17g','%.17g','%.17g']; J=[]
    for n,s,dt,lo,hi in (('llo',np.arange(150),190,-.25,.9),('elfo',np.arange(150,300),190,-.25,.9),('circ',np.arange(300,400),190,-.25,.9),('mid',np.where(model.cls==1)[0],64,-.15,.9)): np.savetxt(os.path.join(out,f'L_{n}.txt'),M[s],fmt=fm); J.append((n,dt,lo,hi))
    def par(cmds):
        q=list(cmds); run=[]
        while q or run:
            while q and len(run)<a.procs: c,o=q.pop(0); run.append(subprocess.Popen(c,stdout=open(o,'a')))
            run=[p for p in run if p.poll() is None]; time.sleep(0.2)
    arch=[os.path.abspath(f) for f in a.archive]
    if not a.skip_search:
        par([([B('search'),f'{out}/L_{n}.txt',f'{out}/e_{n}.bin',str(i+1),str(a.search_seconds),str(dt),str(lo),str(hi),'60'],f'{out}/search_{n}.txt') for i,(n,dt,lo,hi) in enumerate(J)]); print(f'{el():.0f}s search done',flush=True)
        c=[]
        for n,dt,lo,hi in J:
            c.append(([B('refine'),f'{out}/e_{n}.bin',f'{out}/L_{n}.txt',f'{out}/r_{n}.sols',str(a.per_bin),'0','190','0'],f'{out}/refine.txt'))
            if n in('elfo','llo'): c.append(([B('refine'),f'{out}/e_{n}.bin',f'{out}/L_{n}.txt',f'{out}/rg_{n}.sols',str(max(2,a.per_bin//2)),'0','190','1'],f'{out}/refine.txt'))
        par(c); arch+=sorted(glob.glob(f'{out}/r_*.sols')+glob.glob(f'{out}/rg_*.sols')); print(f'{el():.0f}s refine done',flush=True)
    pf=f'{out}/pairs.txt'; print('model total',model.write_pairs(pf)); allf=f'{out}/archive.sols'; best=None
    for k in range(a.passes):
        with open(allf,'w') as g:
            for f in arch: g.write(open(f).read())
        P=[f'{out}/pass{k}_{p}.sols' for p in range(a.procs)]; par([([B('pairs'),pf,allf,P[p],str(a.seeds_per_pair),str(p),str(a.procs),str(100*k+p+1)]+([f'{out}/prev.sols'] if k else []),f'{out}/pass{k}.txt') for p in range(a.procs)])
        with open(f'{out}/raw{k}.sols','w') as g:
            for f in P: g.write(open(f).read())
        subprocess.run([B('reduce'),f'{out}/raw{k}.sols',pf,f'{out}/pass{k}.sols'],check=True,stdout=subprocess.DEVNULL); arch.append(f'{out}/pass{k}.sols'); open(f'{out}/prev.sols','w').write(open(f'{out}/pass{k}.sols').read())
        import assemble; f,n,bad,tm=assemble.assemble(arch,f'{out}/submission_trajectory-matching.json'); print(f'{el():.0f}s pass {k}: official fitness {f:.3f} with {n} transfers (rejected {len(bad)}), min leg duration {tm:.3g}',flush=True)
if __name__=='__main__': main()
