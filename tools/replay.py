"""Audit saved final vectors only. No optimization, no API requests.
Usage: python replay.py ARCHIVE_ROOT PROBLEM_ID --worm-evaluator /path/to/official1.py
Consult README for dependency environments. Run in an ordinary Python process.
"""
import argparse, hashlib, importlib.util, json, math, os, sys, time, types
from pathlib import Path
import numpy as np

def hv(points, ref):
    y = ref[1]
    area = []
    for a,b in sorted(points):
        if a < ref[0] and b < y:
            area.append((ref[0]-a)*(y-b))
            y = b
    return -math.fsum(area)

def unwrap(x):
    if isinstance(x,list) and len(x)==1 and isinstance(x[0],dict): x=x[0]
    if isinstance(x,dict): return x.get("decisionVector",x.get("x"))
    return x

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_root",type=Path)
    parser.add_argument("problem_id")
    parser.add_argument("--worm-evaluator",type=Path)
    parser.add_argument("--legacy-rotation",action="store_true",help="Cast a scalar rotation angle to Python float for newer torchvision.")
    parser.add_argument("--legacy-heyoka",action="store_true",help="Only for old heyoka API: supply the zero initial state that the newer constructor defaults to.")
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    out=a.output.resolve()
    data=json.loads((Path(__file__).resolve().parents[1]/"docs/data.json").read_text())
    p=next(x for x in data["problems"] if x["id"]==a.problem_id)
    root=a.archive_root.resolve()
    if not (root/p["folder"]).exists() and (root/"results-all-chatgpt").exists(): root=root/"results-all-chatgpt"
    d=next(x for x in root.iterdir() if x.name.strip()==p["folder"].strip())
    id=p["id"]
    C=int(d.name[:2]); cwd=d
    single={
        1:("esa.py","best.json"),2:("esa.py","best.json"),3:("official.py","chromosome.json"),
        4:("udp.py","best.json"),5:("official.py","best.json"),11:("esa_udp.py","best_x.json"),
    }
    if C in single: s,v=single[C]
    elif C==6:
        if not a.worm_evaluator: raise ValueError("Wormhole evaluator and database not bundled. Supply official download path.")
        s=str(a.worm_evaluator.resolve()); cwd=Path(s).parent; v="best.json"
    elif C==7: s="official/"+id+".py"; cwd=d/"official"; v="results/"+{"iss":"ISS","jwst":"JWST","enterprise":"Enterprise"}[id]+".json"
    elif C==8: s="official/"+id+".py"; v="results/"+{"tiny-observatory-in-dro":"tiny","large-observatory-in-dro":"dro","large-observatory-in-halo":"halo"}[id]+".json"
    elif C==9:
        key=id.split("-")[0]; s="official/"+key+".py"; cwd=d/"official"; v="results/"+key+"/solution.json"
        # pygmo is only used for combining scores, never during the evaluator's fitness calls.
        # When Torch is installed without pygmo, independently integrate the area.
        try: import pygmo
        except ImportError: sys.modules["pygmo"]=types.ModuleType("pygmo")
    elif C==10: s="esa_sources/"+id+".py"; cwd=d/"esa_sources"; v="results/"+id+".json"
    elif C==12:
        s="official/"+id.replace("-","_")+".py"
        # The archive has flat input paths; construct ESA's expected layout without changing bytes.
        cwd=d
        dest=cwd/"data/spoc4/ltl"; dest.mkdir(parents=True,exist_ok=True)
        for src in (d/"official").glob("*.txt"):
            if src.name=="sha256.txt": continue
            dst=dest/src.name
            if not dst.exists(): dst.symlink_to(src)
        v="results/trajectory/006_optimized.json" if id=="trajectory-matching" else "matching/"+id+".json"
    else: raise ValueError(C)
    path=(d/s).resolve()
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest==p["source_sha256"], (digest,p["source_sha256"],str(path))
    x=unwrap(json.loads((d/v).read_text()))
    pop=x if p["objectives"]==2 else [x]
    caps={2:100,4:100,9:20}
    assert 1<=len(pop)<=caps.get(C,1)
    sys.path.insert(0,str(path.parent)); os.chdir(cwd)
    t0=time.perf_counter()
    if a.legacy_heyoka:
        import heyoka as hy
        constructor=hy.taylor_adaptive
        def compatible(dyn,*args,**kw):
            if not args and "state" not in kw: kw["state"]=[0.0]*len(dyn)
            return constructor(dyn,*args,**kw)
        hy.taylor_adaptive=compatible
    spec=importlib.util.spec_from_file_location("esa_verified",path); mod=importlib.util.module_from_spec(spec); sys.modules[spec.name]=mod; spec.loader.exec_module(mod)
    udp=mod.udp
    if a.legacy_rotation:
        rotate=mod.rotate
        def compatible_rotate(img,angle,*args,**kw): return rotate(img,float(angle),*args,**kw)
        mod.rotate=compatible_rotate
    if C in (5,9):
        import torch
        torch.set_num_threads(1)
    lo,hi=map(np.asarray,udp.get_bounds())
    nobj=p["objectives"]; neq=getattr(udp,"get_nec",lambda:0)(); ni=getattr(udp,"get_nic",lambda:0)()
    nix=getattr(udp,"get_nix",lambda:0)()
    fits=[]; eqmax=ineqmax=0.0; extra={}
    if a.legacy_rotation: extra["compatibility"]="Cast the scalar rotation angle to Python float for torchvision 0.23; no evaluator source edits."
    if a.legacy_heyoka: extra["compatibility"]="Legacy heyoka constructor supplied zero state; ESA assigns initial state immediately afterward. No scoring-code edits."
    for i,vec in enumerate(pop):
        a_vec=np.asarray(vec)
        assert len(a_vec)==p["dimensions"]==len(lo)==len(hi), (len(a_vec),len(lo))
        assert np.isfinite(a_vec).all() and (a_vec>=lo).all() and (a_vec<=hi).all(), "bounds"
        if nix: assert np.array_equal(a_vec[-nix:],np.round(a_vec[-nix:])), "integer tail"
        if C==9: assert sorted(vec[:-1])==list(range(udp.n_nodes)), "permutation"
        if C==2: assert sorted(vec[27:])==list(range(7))
        if C==10: assert sorted(vec[2*(udp.n_tomatoes-1):])==list(range(udp.n_tomatoes))
        if C==12 and id.startswith("matching"):
            assert np.isin(a_vec,[0,1]).all()
            selected=[e for b,e in zip(vec,udp.edges) if b]
            assert all(len({e[k] for e in selected})==len(selected) for k in range(3))
            extra["selected_edges"]=len(selected)
        if C==12 and id=="trajectory-matching":
            lines=a_vec.reshape(-1,21); valid=lines[lines[:,0]>=0]
            assert all(len(set(valid[:,k]))==len(valid) for k in range(3))
            assert np.array_equal(valid[:,:3],np.round(valid[:,:3])) and (valid[:,:3]<400).all() and (valid[:,:3]>=0).all()
            extra["transfers"]=len(valid)
        if C==5:
            rec=mod.Record(); f=list(map(float,udp.fitness(vec,rec)))
            delta=[]
            for j in range(30):
                q=rec[j//5][j%5]; pos=mod.SCENARIO_POSITIONS[j//5,j%5,2:].numpy()
                delta.append(float(np.linalg.norm(pos-[q["x"][-1],q["y"][-1]])))
            extra["recovered_samples"]=sum(x<=6 for x in delta)
            assert extra["recovered_samples"]==30
        elif C==11:
            ff,nn,mse=udp.fitness(vec,postprocess=True);f=list(map(float,ff));extra["spacecraft"]=float(nn);extra["mse"]=float(mse);assert mse<=udp.mse_thresh
            ints=np.asarray(vec[:udp.num_orbits]);assert np.array_equal(ints,np.round(ints))
        else: f=list(map(float,udp.fitness(a_vec if C in (6,7,9) else vec)))
        assert np.isfinite(f).all()
        eq=f[nobj:nobj+neq]; ine=f[nobj+neq:]
        assert len(eq)==neq and len(ine)==ni, (f[:10],len(f),nobj,neq,ni)
        eqmax=max(eqmax,max(map(abs,eq),default=0)); ineqmax=max(ineqmax,max(ine,default=0))
        assert eqmax<=1e-10 and ineqmax<=1e-10,(eq,ine[:10])
        fits.append(f[:nobj])
        if C==7:
            target={tuple(pos):t for pos,t in zip(udp.target_cube_positions,udp.target_cube_types)}
            extra["matched_cubes"]=sum(int(target.get(tuple(pos))==t) for pos,t in zip(udp.final_cube_positions,udp.initial_cube_types))
            assert extra["matched_cubes"]==len(target)
        print(id,i+1,f[:nobj],flush=True)
    if nobj==2:
        ref={2:(2500,4000),4:(1.2,1.4),9:(getattr(udp,"n_nodes",0),)*2}[C]
        independent=hv(fits,ref)*(10000 if C==4 else 1)
        try:
            score=float(mod.combine_scores(fits))
            assert math.isclose(score,independent,rel_tol=1e-12,abs_tol=1e-7)
            extra["aggregate"]="ESA combine_scores + independent rectangle integration"
        except AttributeError as ex:
            if C!=9 or "hypervolume" not in str(ex): raise
            score=independent
            extra["aggregate"]="Independent rectangle integration (pygmo unavailable in torch environment)"
        extra["objectives_replayed"]=fits
    else: score=fits[0][0]
    expected=float(p["local_numeric"])
    assert math.isclose(score,expected,rel_tol=2e-8,abs_tol=2e-7),(score,expected)
    result=dict(id=id,status="replayed",score=score,reported=expected,delta=score-expected,source_sha256=digest,vector=v,vector_sha256=hashlib.sha256((d/v).read_bytes()).hexdigest(),vectors=len(pop),max_abs_equality=eqmax,max_positive_inequality=max(0,ineqmax),bounds="pass",elapsed_seconds=time.perf_counter()-t0,python=sys.version, numpy=np.__version__,**extra)
    out.write_text(json.dumps(result,indent=2,default=float)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="objectives_replayed"},default=float))
if __name__=="__main__": main()
