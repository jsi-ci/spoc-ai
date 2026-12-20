"""Fresh-data orchestration of the archived ChatGPT C++/Python mechanisms.
Executed in a source-only staged work directory; no historical inputs available.
"""
import csv,json,math,os,subprocess,sys,time
from pathlib import Path

def main():
 work,out,cfg,start,through=sys.argv[1:];work=Path(work);out=Path(out);s=json.loads(Path(cfg).read_text());start=float(start);os.chdir(work);sys.path.insert(0,str(work));os.environ.setdefault('MPLBACKEND','Agg')
 from windows import worker,adaptive
 init=time.monotonic();seed=s['seed'];summary={'phase_wall_seconds':{}};times=summary['phase_wall_seconds'];report=out/'stage-summary.json'
 worker(1,seed,s['initial_rounds'],out,1);worker(2,seed+1,s['initial_rounds'],out,2);times['initial_annealing']=time.monotonic()-init
 sources=[out/'pool1.txt',out/'pool2.txt'];summary['fresh_initial_proposals']=sum(len(p.read_text().splitlines()) for p in sources)
 if through=='initial':report.write_text(json.dumps(summary,indent=2));return
 from screen import screen,proposals
 from refine import top
 from finish import solve
 from scoring import Log,udp
 from ordering import order_vector
 import numpy as np
 t=time.monotonic();first=out/'initial-screened.txt';screen(sources,first,limit=s['screen_limit']);seeds=top([first],70)
 if not seeds:raise RuntimeError('No initial LP-ranked proposals')
 times['initial_lp_screen']=time.monotonic()-t;t=time.monotonic();adaptive(3,seed+2,s['adaptive_rounds'],out,seeds);times['adaptive_annealing']=time.monotonic()-t
 t=time.monotonic();ranked=out/'adaptive-screened.txt';screen([out/'adaptive3.txt'],ranked,limit=s['screen_limit']);times['adaptive_lp_screen']=time.monotonic()-t
 # Choose 10 fresh LP-ranked seeds with distinct 5-station prefixes, matching the documented selection mechanism.
 fresh=[];prefix=set()
 for r,lp in sorted(proposals([first,ranked]),key=lambda q:-q[1]):
  if r[:5] in prefix or not math.isfinite(lp) or lp<=0:continue
  fresh.append((r,lp));prefix.add(r[:5]);
  if len(fresh)>=10:break
 if not fresh:raise RuntimeError('No viable three-material search seeds')
 inputfile=out/'fresh-three-seeds.txt';inputfile.write_text(''.join(' '.join(map(str,r))+f' {v}\n' for r,v in fresh));summary['fresh_three_seeds']=len(fresh)
 sys.path.insert(0,str(work/'dual'));from warm import serialize
 t=time.monotonic();edges=out/'edges.txt';serialize(work/'data/spoc/scheduling/candidates.txt',edges);three=out/'three-proposals.txt'
 with inputfile.open() as i,three.open('w') as f,(out/'logs/three-search.log').open('w') as g:subprocess.run([str(work/'three'),str(edges),str(seed+3),'12',str(s['three_steps']),'.029',str(s['three_rounds'])],cwd=work,stdin=i,stdout=f,stderr=g,check=True)
 times['three_material_annealing']=time.monotonic()-t;summary['fresh_three_proposals']=len(three.read_text().splitlines())
 t=time.monotonic();last=out/'three-screened.txt';screen([three],last,limit=s['screen_limit']);times['three_lp_screen']=time.monotonic()-t
 # Choose promising fresh cut/order pairs, up to three per station permutation.
 selected=[];per={};seen=set()
 for r,lp in sorted(proposals([first,ranked,last]),key=lambda q:-q[1]):
  if r in seen or per.get(r[:12],0)>=3 or not math.isfinite(lp) or lp<=0:continue
  selected.append((r,lp));seen.add(r);per[r[:12]]=per.get(r[:12],0)+1
  if len(selected)>=s['mip_candidates']:break
 if not selected:raise RuntimeError('No fresh candidate for integer assignment')
 logger=Log(out/'evaluations.csv',start);t=time.monotonic();bounds=[]
 try:
  for i,(r,lp) in enumerate(selected):
   logger.stage=f'fresh_fixed_window_{i}';b=solve(r[:12],r[12:],s['mip_seconds'],logger,0,seed+100+i,target=None);bounds.append({'candidate':i,'fresh_lp_estimate':lp,'milp_dual_bound':b if math.isfinite(b) else None,'order':list(r[:12]),'cuts_millidays':list(r[12:])})
  times['milp']=time.monotonic()-t
  if not (out/'evaluations.json').is_file():raise RuntimeError('No feasible MILP incumbent. Increase search limits.')
  # Select the actual bottleneck of the just-generated candidate instead of hard-coding historical station 7/material C.
  t=time.monotonic();x=json.loads((out/'evaluations.json').read_text());ts=list(zip(x[24::3],x[25::3],x[26::3]));tot=np.zeros((12,3),dtype=np.float32)
  for a,st,k in ts:
   if st:tot[st-1]+=np.array(udp.flat_db[(a,st,k-1)][1:],dtype=np.float32)
  station,material=np.unravel_index(np.argmin(tot),tot.shape);station=int(station)+1;material=int(material);n=sum(st==station for _,st,_ in ts)
  if n<=25:
   logger.stage=f'fresh_subset_dp_station{station}_{"ABC"[material]}';logger([q for q in ts if q[1]],order_vector(x,station=station,material=material));summary['rounding_substage']={'status':'run','station':station,'material':'ABC'[material],'assigned_terms':n}
  else:summary['rounding_substage']={'status':'skipped: delivered subset DP cap is 25 terms','station':station,'material':'ABC'[material],'assigned_terms':n}
  times['rounding']=time.monotonic()-t;summary['milp_candidates']=bounds;summary['complete_schedule_evaluations']=logger.n
 finally:logger.f.close()
 (out/'candidate.json').write_bytes((out/'evaluations.json').read_bytes());report.write_text(json.dumps(summary,indent=2));
if __name__=='__main__':main()
