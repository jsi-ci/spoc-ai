"""Merge all per-run logs into one CSV (global numbering, time-ordered) and compute the measured time breakdown."""
import csv,glob,os,sys,json,time,datetime as dt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T0=float(open(R+'/logs/t0.txt').read()); TO=float(open(R+'/logs/opt_t0.txt').read()); out=sys.argv[1]
rows=[];iv=[]
for f in sorted(glob.glob(R+'/logs/evals_*.csv')):
    r=list(csv.DictReader(open(f))); r=[q for q in r if q.get('score') and q.get('elapsed_s')]
    if not r: continue
    t=[float(q['elapsed_s']) for q in r]; iv.append((min(t),max(t),r[0]['run'],len(r))); rows+=r
rows.sort(key=lambda q:float(q['elapsed_s'])); cols=['evaluation','elapsed_s','run','stage','evaluation_type','score','scenarios_reached','parameter_hash','representation','saved_checkpoint']
with open(out,'w',newline='') as g:
    w=csv.writer(g); w.writerow(cols)
    for i,q in enumerate(rows,1): w.writerow([i,q['elapsed_s'],q['run'],q['stage'],q['kind'],q['score'],q['n_reached'],q['param_hash'],q['representation'],q['checkpoint']])
iv.sort(); m=[]
for a,b,*_ in iv:
    if m and a<=m[-1][1]: m[-1][1]=max(m[-1][1],b)
    else: m.append([a,b])
opt=sum(b-a for a,b in m); ph=dict(l.strip().split(',') for l in open(R+'/logs/phases.csv')); end=float(sys.argv[2]) if len(sys.argv)>2 else time.time(); tot=end-T0; res=float(ph['research_end'])-T0
kinds={}
for q in rows: kinds[q['kind'].split(' subset')[0].split(' beta')[0].split(' noise')[0].split(' %')[0][:40]]=kinds.get(q['kind'].split(' subset')[0].split(' beta')[0].split(' noise')[0][:40],0)+1
print(json.dumps(dict(rows=len(rows),total_s=tot,research_s=res,optimisation_s=opt,implementation_s=tot-res-opt,opt_t0_after_start_s=TO-T0,runs=[(n,round(a),round(b),c) for a,b,n,c in iv],kinds=kinds),indent=1))
