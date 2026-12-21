#!/usr/bin/env python3
"""Weighted 3-dimensional matching solver for SpOC-4 "Matching I" and "Matching II".

Pipeline (see MATCHING_I.md / MATCHING_II.md):
  1. LP relaxation by PDLP -> reduced costs -> discard hopeless triples (heuristic filter).
  2. Pool of independent reinforced belief-propagation (BP) solutions (C++/AVX-512 kernel).
  3. Evolution (first part of the remaining time): fix the triples shared by several elite parents, re-solve the disagreement core with BP and fresh noise,
     polish with partition-crossover annealing, recombine exactly with a parent (HiGHS on the union).
  4. Incumbent-biased BP: tiny weight bonus on an elite's triples + noise, global BP re-solve, exact union-MIP recombination (rest of the time).
  5. Validate with the unmodified official evaluator and write submission JSON + CSV log.

Example:  python solve_matching.py --problem ii --seconds 900 --out results_ii
Needs: numpy, scipy, highspy, ortools, g++ with AVX-512 and glibc libmvec (Linux x86-64)."""
import argparse, csv, glob, json, os, random, subprocess, sys, time
import numpy as np, highspy, scipy.sparse as sp
HERE=os.path.dirname(os.path.abspath(__file__)); EVAL=os.path.join(HERE,'..','official_evaluators')
CFG={'i':dict(file='random_harder_5000.txt',udp='matching_i_udp.py',id='matching-i',T=(0.3,0.8),TB=[(0.3,0.8),(0.3,0.8),(0.4,1.0),(0.3,0.6)],polish=1.5),
     'ii':dict(file='random_hard_10000.txt',udp='matching_ii_udp.py',id='matching-ii',T=(0.6,1.0),TB=[(0.6,1.0),(0.85,0.85),(0.5,1.2)],polish=2.5)}

def lp_reduced_costs(N,w):
    from ortools.pdlp import solvers_pb2
    from ortools.pdlp.python import pdlp
    m=len(w); R=int(N.max())+1; lp=pdlp.QuadraticProgram(); lp.resize_and_initialize(m,R); lp.objective_vector=-w
    lp.constraint_lower_bounds=np.full(R,-np.inf); lp.constraint_upper_bounds=np.ones(R); lp.variable_lower_bounds=np.zeros(m); lp.variable_upper_bounds=np.full(m,np.inf)
    lp.constraint_matrix=sp.csc_matrix((np.ones(3*m),(N.ravel(),np.repeat(np.arange(m),3))),shape=(R,m))
    p=solvers_pb2.PrimalDualHybridGradientParams(); c=p.termination_criteria.simple_optimality_criteria; c.eps_optimal_relative=c.eps_optimal_absolute=1e-6; p.num_threads=1; p.termination_criteria.time_sec_limit=300
    r=pdlp.primal_dual_hybrid_gradient(lp,p); y=np.maximum(0,-np.array(r.dual_solution)); rc=w-y[N].sum(1)
    for k in np.where(rc>0)[0]:                       # repair to a dual-feasible point => valid upper bound
        s=w[k]-y[N[k]].sum()
        if s>0: y[N[k]]+=s/3
    return w-y[N].sum(1), float(y.sum())

def union_mip(N,W,cs,start,tl):
    q=len(cs); nodes,ix=np.unique(N[cs],return_inverse=True); inf=highspy.kHighsInf; h=highspy.Highs()
    for k,v in dict(output_flag=False,time_limit=float(tl),threads=1,mip_rel_gap=0.0,mip_abs_gap=0.9).items(): h.setOptionValue(k,v)
    lp=highspy.HighsLp(); lp.num_col_=q; lp.num_row_=len(nodes); lp.col_cost_=-W[cs].astype(float); lp.col_lower_=np.zeros(q); lp.col_upper_=np.ones(q); lp.row_lower_=np.full(len(nodes),-inf); lp.row_upper_=np.ones(len(nodes))
    lp.a_matrix_.format_=highspy.MatrixFormat.kColwise; lp.a_matrix_.start_=np.arange(0,3*q+1,3); lp.a_matrix_.index_=ix.ravel(); lp.a_matrix_.value_=np.ones(3*q); lp.integrality_=[highspy.HighsVarType.kInteger]*q
    h.passModel(lp); so=highspy.HighsSolution(); so.col_value=[1.0 if int(k) in start else 0.0 for k in cs]; h.setSolution(so); h.run(); x=np.array(h.getSolution().col_value); return frozenset(int(k) for k in cs[x>.5])

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--problem',choices=['i','ii'],required=True); ap.add_argument('--seconds',type=float,default=900); ap.add_argument('--pool-seconds',type=float,default=None)
    ap.add_argument('--pool-size',type=int,default=24); ap.add_argument('--seed',type=int,default=1); ap.add_argument('--out',default=None); ap.add_argument('--warm-start',nargs='*',default=[],help='files with selected triple indices (0-based, one per line)')
    ap.add_argument('--rate',type=float,default=1e-5); ap.add_argument('--rc-cut',type=float,default=1e9,help='drop triples with LP reduced cost below -cut (default: keep all, best for BP)'); ap.add_argument('--evo-fraction',type=float,default=0.35); a=ap.parse_args(); cfg=CFG[a.problem]; out=os.path.abspath(a.out or f'results_{a.problem}'); wd=os.path.join(out,'work'); os.makedirs(wd,exist_ok=True); random.seed(a.seed)
    t0=time.time(); el=lambda: time.time()-t0; inst=os.path.join(EVAL,'data/spoc4/ltl',cfg['file'])
    for exe,src,ex in (('bp','reinforced_bp.cpp',['-ffast-math']),('px','partition_crossover.cpp',[])): subprocess.run(['g++','-O3','-march=native',*ex,'-o',os.path.join(wd,exe),os.path.join(HERE,'src',src),'-lmvec','-lm'],check=True)
    A=[l.split() for l in open(inst) if l.strip()]; T=np.array([[int(x) for x in r[:3]] for r in A]); W=np.array([int(round(float(r[3])*1000)) for r in A]); n=T.max(0)+1; N=T+np.array([0,n[0],n[0]+n[1]]); R=int(N.max())+1
    log=open(os.path.join(out,'evaluations.csv'),'w',newline=''); wr=csv.writer(log); wr.writerow(['evaluation','method','parameters','elapsed_s','score']); nev=0; best=0
    def rec(m,p,t,s):
        nonlocal nev; nev+=1; wr.writerow([nev,m,p,f'{t:.2f}',f'{-s:.3f}'])
    val=lambda s:int(W[list(s)].sum())/1000; rd=lambda f: frozenset(int(l) for l in open(f))
    def save(f,s): np.savetxt(f,np.array(sorted(s),int),fmt='%d')
    rc,bound=lp_reduced_costs(N,W/1000); al=rc>-a.rc_cut; full=os.path.join(wd,'full.txt'); np.savetxt(full,np.where(al)[0],fmt='%d'); print(f'{el():.0f}s LP bound {bound:.3f}, kept {al.sum()} of {len(W)} triples',flush=True); rec('LP-relaxation (PDLP) upper bound','',el(),bound)
    def bp(alive,T_,rate,noise,sd,fixed=None,bias=None,eps=0):
        f=os.path.join(wd,'bp.csv'); open(f,'w').close(); st=el(); cmd=[os.path.join(wd,'bp'),inst,alive,os.path.join(wd,'b'),f,str(sd),'1','1000000',str(T_[0]),str(rate),'0.3',str(noise)]+([fixed] if fixed else []); env=dict(os.environ,TEND=str(T_[1]))
        if bias: bf=os.path.join(wd,'bias.sol'); save(bf,bias); env.update(EPS=str(eps),BIAS=bf)
        subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL,env=env)
        for r in csv.reader(open(f)): rec(r[0],f'seed={r[1]};iteration={r[2]};T={r[3]};rate={r[4]};damping={r[5]};noise={r[6]};fixed={r[7]}',st+float(r[8]),float(r[9]))
        g=os.path.join(wd,f'b_{sd}.sol'); s=rd(g); os.remove(g); return s
    def px(s,sd,sec):
        p,q,f=(os.path.join(wd,x) for x in ('p.sol','q.sol','px.csv')); save(p,s); open(f,'w').close(); st=el(); subprocess.run([os.path.join(wd,'px'),inst,full,p,q,f,str(sd),str(sec),'0','0.4','1.0'],check=True,stdout=subprocess.DEVNULL)
        for r in list(csv.reader(open(f)))[1:]: rec(r[1],r[2],st+float(r[3]),-float(r[4]))
        return rd(q)
    pool=[]
    def insert(s):
        near=[p for p in pool if len(p^s)<=24]
        if near and val(s)<=max(map(val,near)): return False
        for p in near: pool.remove(p)
        pool.append(s); pool.sort(key=lambda q:-val(q)); del pool[a.pool_size:]; return s in pool
    def checkpoint(): save(os.path.join(out,'best.sol'),pool[0]); log.flush()
    for f in a.warm_start:
        for g in glob.glob(f): s=rd(g); rec('warm-start',os.path.basename(g),el(),val(s)); insert(s)
    ps=a.pool_seconds if a.pool_seconds is not None else a.seconds*0.4; sd=a.seed*1000000; g=0
    while not pool or el()<ps or len(pool)<2:
        sd+=1; s=bp(full,cfg['T'],a.rate,0.02,sd); insert(s); checkpoint(); print(f'{el():.0f}s pool {len(pool)} new {val(s):.3f} best {val(pool[0]):.3f}',flush=True)
    evo_end=ps+(a.seconds-ps)*a.evo_fraction
    while el()<evo_end:
        g+=1; sd+=1; k=min(len(pool),random.choice([2,3,3,4,5,6,8])); p0=pool[int(len(pool)*random.random()**1.5)]; P=[p0]+random.sample([p for p in pool if p is not p0],k-1); F=frozenset.intersection(*P); u=np.zeros(R,bool); u[N[np.array(sorted(F),int)].ravel()]=True
        fr=os.path.join(wd,'free.txt'); fx=os.path.join(wd,'fixed.txt'); np.savetxt(fr,np.where((~u[N].any(1))&al)[0],fmt='%d'); save(fx,F)
        s=bp(fr,random.choice(cfg['TB']),random.choice([3e-5,1e-5,1e-5]),random.choice([0.02,0.05,0.1,0.2]),sd,fx); s=px(s,sd,cfg['polish']); U=np.array(sorted(s|p0)); r=union_mip(N,W,U,max((s,p0),key=val),5); rec('union-MIP',f'parents={k};fixed={len(F)};union={len(U)}',el(),val(r)); insert(s); insert(r); checkpoint()
        if g%10==0 or val(r)>best: best=max(best,val(pool[0])); print(f'{el():.0f}s gen {g} child {val(s):.3f} merged {val(r):.3f} best {val(pool[0]):.3f} pool mean {np.mean([val(p) for p in pool]):.2f}',flush=True)
    while el()<a.seconds:   # incumbent-biased BP
        g+=1; sd+=1; b=pool[min(len(pool)-1,int(random.expovariate(0.7)))]; eps=random.choice([0.004,0.006,0.008,0.01,0.012,0.015]); nz=random.choice([0.02,0.05,0.1,0.1,0.15,0.2])
        s=bp(full,random.choice(cfg['TB']),a.rate,nz,sd,bias=b,eps=eps); r=s
        for q in [b]+random.sample(pool,min(3,len(pool))):
            U=np.array(sorted(r|q)); x=union_mip(N,W,U,max((r,q),key=val),4); r=x if val(x)>val(r) else r
        rec('union-MIP',f'biased BP eps={eps} noise={nz}, recombined with elites',el(),val(r)); insert(s); insert(r); checkpoint()
        if g%10==0 or val(r)>best: best=max(best,val(pool[0])); print(f'{el():.0f}s biased {g} bp {val(s):.3f} merged {val(r):.3f} best {val(pool[0]):.3f}',flush=True)
    x=np.zeros(len(W),int); x[list(pool[0])]=1
    cwd=os.getcwd(); os.chdir(EVAL); ns={}; exec(compile(open(cfg['udp']).read(),cfg['udp'],'exec'),ns); f=ns['udp'].fitness(x.tolist())[0]; os.chdir(cwd); rec('OFFICIAL-EVALUATOR','final best',el(),-f); log.close()
    json.dump([{'decisionVector':x.tolist(),'problem':cfg['id'],'challenge':'spoc-4-luna-tomato-logistics'}],open(os.path.join(out,f"submission_{cfg['id']}.json"),'w')); print(f'official fitness {f}  ({el():.0f}s, {nev} logged evaluations)')
if __name__=='__main__': main()
