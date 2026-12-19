"""Generate compact plots and milestone data directly from the user's external archive."""
import argparse, csv, gzip, io, json, math, zipfile, bisect, hashlib
from collections import Counter, deque
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
csv.field_size_limit(50_000_000)
P=Path(__file__).resolve().parents[1]
OUT=P/"docs/charts"; OUT.mkdir(exist_ok=True)
data=json.loads((P/"docs/data.json").read_text())
parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("archive",type=Path); parser.add_argument("--trappist-log",type=Path); parser.add_argument("--quantum-log",type=Path); args=parser.parse_args()
z=zipfile.ZipFile(args.archive)
class ArchiveJournal:
    """Stream a CSV or gzip-compressed CSV inside the ZIP without extracting large files."""
    def __init__(self,archive,member):
        self.archive=archive;self.member=member;self.name=member
    def open(self,mode="r",newline=None):
        raw=self.archive.open(self.member)
        if self.member.endswith(".gz"):
            # gzip.GzipFile does not own fileobj, so close both through a wrapper.
            class OwnedGzip(gzip.GzipFile):
                def close(self):
                    super().close();raw.close()
            raw_data=OwnedGzip(fileobj=raw)
        else:raw_data=raw
        if mode=="rb":return raw_data
        return io.TextIOWrapper(raw_data,encoding="utf-8-sig",newline=newline)
def find_journal(folder,required):
    # The complete archive normally places each journal in its own challenge folder.
    # Match the schema instead of assuming a particular filename.
    candidates=[n for n in z.namelist() if n.startswith("results-all-chatgpt/") and n.endswith((".csv",".csv.gz")) and "/"+folder+"/" in n]
    for n in candidates:
        j=ArchiveJournal(z,n)
        with j.open() as f:
            if required.issubset(set(next(csv.reader(f),[]))): return j
    # Some archives preserve uploaded filenames at the root rather than inside the folder.
    for n in z.namelist():
        if n.startswith("__MACOSX/") or not n.endswith((".csv",".csv.gz")):continue
        j=ArchiveJournal(z,n)
        try:
            with j.open() as f:
                if required.issubset(set(next(csv.reader(f),[]))):return j
        except (UnicodeDecodeError,csv.Error,OSError):continue
    return None
trappist_journal=args.trappist_log or find_journal("02 Trappist Tour",{"evaluation","elapsed_s","delta_v_m_s","days","ineq_m","phase","vector"})
quantum_journal=args.quantum_log or find_journal("04 Quantum Communications Constellations",{"evaluation","elapsed_s","J1","J2","completed_set_score","evaluator"})
if not trappist_journal or not quantum_journal:
    raise RuntimeError("The complete archive must contain both bi-objective search journals.")
def rows(name):
    with z.open("results-all-chatgpt/"+name) as f:
        yield from csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=f) if name.endswith(".gz") else f, encoding="utf-8-sig"))
def ts(r): return float(r.get("elapsed_seconds",r.get("elapsed_s",0)))
def yes(x): return x in ("1","True","true")
def fmt(t): return (f"{int(t//60)}m {t%60:.1f}s" if t>=60 else f"{t:.2f}s")
def phase(r):
    for k in ("method","stage","run_id","run","label","tag","representation"):
        if r.get(k):
            if k=="stage" and r[k] in ("search","ESA","verification") and r.get("run"):return r["run"]
            return r[k].replace(".json","")
    return "evaluation"
def caphv(best,n):
    # Exact capped two-objective hypervolume of the best width at each threshold seen so far.
    pts=[]; lowest=n
    for t,w in sorted(best.items()):
        if w<lowest and t<n:
            pts.append((t,w)); lowest=w
    if not pts:return 0.
    ts,ws=np.array(pts,dtype=float).T
    base=(n-ts)*(n-ws)
    # best ending in each point; transition adds the next strip.
    transition=(ws[:,None]-ws[None,:])*(n-ts[None,:])
    transition[np.tril_indices(len(ws))]=-np.inf
    dp=base; champion=dp.max()
    for _ in range(1,min(20,len(pts))):
        dp=np.maximum(dp,np.max(dp[:,None]+transition,axis=0))
        champion=max(champion,dp.max())
    return -float(champion)
def plot(p,series,notes,counts,source,kind):
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10.5,"axes.spines.top":False,"axes.spines.right":False,"axes.labelcolor":"#3f5266","xtick.color":"#526478","ytick.color":"#526478","axes.edgecolor":"#bfc9d3","grid.color":"#dce4ec"})
    fig,ax=plt.subplots(figsize=(8,4.0),dpi=150)
    colors=["#1565c0","#c4732b"]
    all_scores=[]; all_x=[]
    for j,(label,trace) in enumerate(series):
        if not trace:continue
        X,Y=np.array([(r[0],r[2]) for r in trace]).T
        all_scores+=list(Y);all_x+=list(X)
        ax.step(X,Y,where="post",color=colors[j],lw=2.1,label=label)
        ax.scatter(X[-1],Y[-1],color=colors[j],s=28,zorder=4)
    if not all_scores: raise ValueError("empty")
    leader=float(p["public_numeric"])
    ax.axhline(leader,color="#858e9b",ls="--",lw=1.2,label="Public best (18 Dec 2026)")
    # For long records use log x to show early gains; preserve the real evaluation index.
    if max(all_x)>100: ax.set_xscale("log")
    if min(all_scores)>0 and max(all_scores)/min(all_scores)>100: ax.set_yscale("log")
    ax.set_xlabel("Evaluation number (log scale)" if max(all_x)>100 else "Evaluation number")
    ax.set_ylabel("Best score reached (lower is better)")
    ax.grid(axis="y",alpha=.7)
    ax.legend(loc="best",fontsize=8,frameon=False)
    ax.ticklabel_format(axis='y',style='plain',useOffset=False) if ax.get_yscale()=="linear" else None
    # Numbered markers link exactly to the table of measured milestones beneath the chart.
    for i,r in enumerate(notes,1):
        ax.scatter(r[0],r[2],s=44,facecolor="white",edgecolor="#0d4c83",zorder=5)
        ax.annotate(str(i),(r[0],r[2]),xytext=(0,8+((i%2)*6)),textcoords="offset points",ha="center",fontsize=8,fontweight="bold",color="#0d4c83")
    fig.tight_layout(pad=1.1);fig.savefig(OUT/(p["id"]+".png"),bbox_inches="tight",facecolor="white");plt.close(fig)
    return dict(plot=p["id"]+".png",source=source,points=counts,kind=kind,milestones=[dict(evaluation=r[0],elapsed_s=r[1],score=r[2],phase=r[3]) for r in notes],best_logged=min(all_scores))
def choose(trace):
    # Select the first, final improvement, and up to three meaningful intermediate record gains.
    if len(trace)<=2:return trace
    gains=sorted(range(1,len(trace)-1),key=lambda j:trace[j-1][2]-trace[j][2],reverse=True)
    X=np.asarray([r[0] for r in trace],dtype=float)
    if max(X)>100:X=np.log10(X)
    Y=np.asarray([r[2] for r in trace],dtype=float)
    if min(Y)>0 and max(Y)/min(Y)>100:Y=np.log10(Y)
    X=(X-X.min())/max(1e-30,np.ptp(X));Y=(Y-Y.min())/max(1e-30,np.ptp(Y))
    sel={0,len(trace)-1}
    for j in gains:
        if len(sel)>=5:break
        if all(math.hypot(X[j]-X[k],Y[j]-Y[k])>.085 for k in sel):sel.add(j)
    return [trace[j] for j in sorted(sel)]
def scalar(p,name,score="score",filter_row=lambda r:True,kind="Official evaluator values; running minimum",phase_fn=phase,rove=False):
    tr=[]; fast=[]; best=math.inf; fbest=math.inf; last=None; N=0; official=0; last_eval=0
    for row in rows(name):
        N+=1; i=int(row["evaluation"]);t=ts(row);last_eval=i
        if not filter_row(row):continue
        y=float(row[score])
        if not math.isfinite(y):continue
        r=(i,t,y,phase_fn(row))
        if rove and row["method"]!="ESA.udp.fitness":
            if y<fbest:fast.append(r);fbest=y
            continue
        official+=1; last=r
        if y<best:tr.append(r);best=y
    assert tr
    chart=[("Official running best" if rove else "Running best",tr+([ (last_eval,last[1],tr[-1][2],last[3]) ] if last_eval>tr[-1][0] else []))]
    if rove and fast: chart.append(("Accelerated full-scenario mean",fast))
    m=plot(p,chart,choose(tr),N,name,kind)
    m["best_logged"]=tr[-1][2];m["first_best_evaluation"]=tr[-1][0];m["first_best_seconds"]=tr[-1][1];m["eligible_rows"]=official
    return m
class Skyline:
    def __init__(self,ref,scale):
        self.x=[];self.y=[];self.ref=ref;self.scale=scale
    def add(self,x,y):
        if not (math.isfinite(x) and math.isfinite(y) and x<self.ref[0] and y<self.ref[1]):return False
        i=bisect.bisect_left(self.x,x)
        if i and self.y[i-1]<=y:return False
        if i<len(self.x) and self.x[i]==x and self.y[i]<=y:return False
        j=i
        while j<len(self.x) and self.y[j]>=y:j+=1
        self.x[i:j]=[x]; self.y[i:j]=[y]
        return True
    def capped_score(self,k=100):
        # Pareto points in increasing x, decreasing y.
        # For a chain ending at point i with predecessor j, area gain is
        # (ref_x-x_i)*(y_j-y_i). Query maximum of linear functions at -width_i.
        n=len(self.x)
        if not n:return 0.
        w=[self.ref[0]-x for x in self.x]; h=[self.ref[1]-y for y in self.y]
        if n<=k:return -self.scale*math.fsum(w[i]*(h[i]-(h[i-1] if i else 0)) for i in range(n))
        # Monotonic hull, slopes h[j] increasing, query coordinate -w[i] increasing.
        dp=[w[i]*h[i] for i in range(n)]
        for t in range(1,k):
            cur=[-math.inf]*n; hull=deque()
            for i in range(t,n):
                j=i-1
                while len(hull)>=2:
                    a,b=hull[-2],hull[-1]
                    if (dp[a]-dp[b])*(h[j]-h[b]) >= (dp[b]-dp[j])*(h[b]-h[a]):hull.pop()
                    else:break
                hull.append(j)
                while len(hull)>=2 and dp[hull[0]]-w[i]*h[hull[0]]<=dp[hull[1]]-w[i]*h[hull[1]]:hull.popleft()
                j=hull[0];cur[i]=dp[j]+w[i]*(h[i]-h[j])
            dp=cur
        return -self.scale*max(dp)
def loghash(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def pareto_log(p,path,quantum=False):
    ref=(1.2,1.4) if quantum else (2500,4000)
    sky=Skyline(ref,10000 if quantum else 1); traces=[]; complete=[]; last=None;prev=math.inf
    counts=Counter(); phases=Counter(); feasible=0; stage_times={}; stage_scores=[]; changed=False; last_stage=None; sample=1
    def checkpoint(i,t,stage,force=False):
        nonlocal changed,prev
        if not changed and not force:return
        val=sky.capped_score()
        if not traces or val<prev-max(1e-10,abs(prev)*1e-13):traces.append((i,t,val,stage));prev=val
        if force:stage_scores.append({"phase":stage,"last_evaluation":i,"elapsed_s":t,"capped_score":val})
        changed=False
    with path.open(newline="") as f:
        for i,r in enumerate(csv.DictReader(f),1):
            t=float(r["elapsed_s"]); stage=r["stage" if quantum else "phase"]
            assert int(r["evaluation"])==i and (last is None or t>=last[1]),(i,t,last)
            if last is not None and stage!=last_stage:checkpoint(*last,True)
            last=(i,t,stage);last_stage=stage;phases[stage]+=1
            if stage not in stage_times:stage_times[stage]=[t,t,1]
            else:stage_times[stage][1]=t;stage_times[stage][2]+=1
            if quantum:
                evaluator=r["evaluator"];counts[evaluator]+=1
                good=float(r["c_rover_km"])<=0 and float(r["c_sat_km"])<=0
                x,y=float(r["J1"]),float(r["J2"])
                if good:feasible+=1
                if evaluator=="screen" and good:changed=sky.add(x,y) or changed
                if r["completed_set_score"]:complete.append((i,t,float(r["completed_set_score"]),stage+" – official 100-set"))
            else:
                counts["ESA"]+=1
                good=r["status"]=="ok" and float(r["eq"])==0 and float(r["ineq_m"])<=0
                if good:
                    feasible+=1;changed=sky.add(float(r["delta_v_m_s"]),float(r["days"])) or changed
            if i>=sample:
                checkpoint(i,t,stage);sample=max(i+1,int(i*1.09))
    checkpoint(*last,True)
    recs=traces
    assert recs, path
    if quantum:
        assert len(complete)>=1 and counts["ESA"]==206 and counts["screen"]==1013077
        assert math.isclose(complete[-1][2],float(p["local_numeric"]),rel_tol=1e-12)
        kind="Full journal. Exact 100-design capped hypervolume reconstructed from feasible accelerated objective pairs at sampled checkpoints. Separate official full-set checks use the recorded ESA score, not a mixed screening/evaluator archive."
        series=[("Accelerated capped-set score",traces),("Official 100-design checks",complete)]
        notes=choose(traces)
        # Add the first complete official validation as an unambiguous late-stage milestone.
        if complete: notes.append(complete[0])
    else:
        assert i==192718
        assert math.isclose(traces[-1][2],float(p["local_numeric"]),rel_tol=1e-11),(traces[-1],float(p["local_numeric"]))
        kind="Full journal. Exact 100-tour capped hypervolume over feasible official objective pairs at log-spaced checkpoints and stage boundaries. Not the sum of single-tour scores."
        series=[("Recomputed capped 100-tour score",traces)]
        notes=choose(traces)
    if traces[-1][0]<last[0]:series[0]=(series[0][0],traces+[(last[0],last[1],traces[-1][2],last[2])])
    m=plot(p,series,notes,i,path.name,kind)
    best=complete[0] if quantum else next(r for r in traces if math.isclose(r[2],traces[-1][2],rel_tol=0,abs_tol=1e-6))
    m.update(best_logged=complete[-1][2] if quantum else traces[-1][2],first_best_evaluation=best[0],first_best_seconds=best[1],
        best_time_kind="First recorded complete official 100-design validation; screening convergence is separate." if quantum else "First sampled checkpoint or stage boundary matching the final capped score to 1e-6 (floating-point tolerance).",
        sha256=loghash(path),evaluator_counts=dict(counts),phase_counts=dict(phases),stage_times=stage_times,stage_scores=stage_scores,feasible_rows=feasible,external_log=True)
    if quantum:m["screen_best"]=traces[-1][2]
    return m
chart_data={}
for p in data["problems"]:
    id=p["id"]; f=p["folder"]; c=int(f[:2])
    if c==5:f=f.rstrip()+" "
    if c==2 and trappist_journal:
        m=pareto_log(p,trappist_journal)
    elif c==2:
        trace=[]; count=0
        name=f+"/milestones.csv"
        for r in rows(name):
            count+=int(r["number_scored"]);trace.append((count,float(r["last_elapsed_s"]),float(r["cumulative_best_set_score"]),r["phase"]))
        m=plot(p,[("Logged capped-set score",trace)],choose(trace),len(trace),name,"Cumulative capped 100-tour score at recorded milestones only; full candidate CSV absent.")
        best=min(trace,key=lambda r:r[2]);m["first_best_evaluation"]=best[0];m["first_best_seconds"]=best[1];m["points"]=count;m["best_time_kind"]="First recorded milestone with final score, not necessarily first occurrence."
    elif c==4:
        name=f+"/frontier.csv"; a=list(rows(name)); x=[float(r["J1"]) for r in a]; y=[float(r["J2"]) for r in a]
        fig,ax=plt.subplots(figsize=(8,4),dpi=150); ax.scatter(x,y,s=17,c="#1565c0"); ax.set_xlabel("J1 – normalized communication cost (minimize)");ax.set_ylabel("J2 – infrastructure cost (minimize)");ax.grid(alpha=.22);fig.tight_layout();fig.savefig(OUT/(id+("-front.png" if quantum_journal else ".png")),bbox_inches="tight");plt.close(fig)
        if quantum_journal:
            m=pareto_log(p,quantum_journal,quantum=True);m["front_plot"]=id+"-front.png";m["front_source"]=name
        else: m=dict(plot=id+".png",source=name,points=100,kind="Final archived Pareto front; the full evaluations CSV is missing, so convergence and first-best evaluation cannot be reconstructed.",milestones=[])
    elif c==9:
        name=f+"/results/"+id.split("-")[0]+"/evaluations.csv"
        n=p["dimensions"]-1; best={}; trace=[]; N=0; prev=math.inf; last=None
        for r in rows(name):
            N+=1
            if r["stage"] not in ("search","verification","official","verify","replay"): pass
            if not r["threshold"] or not r["width"]:
                if r["stage"]=="population":
                    v=caphv(best,n)
                    if v<prev:trace.append((int(r["evaluation"]),ts(r),v,"DP population selection"));prev=v
                continue
            t,w=int(r["threshold"]),int(r["width"])
            if w<=n and t<n: best[t]=min(w,best.get(t,n))
            i=int(r["evaluation"]);last=r
            if N<=20 or N%max(1,int(N*.015))==0:
                v=caphv(best,n)
                if v<prev:trace.append((i,ts(r),v,r["method"]));prev=v
        v=caphv(best,n)
        if v<prev:trace.append((int(last["evaluation"]),ts(last),v,last["method"]))
        chart=trace+[(int(last["evaluation"]),ts(last),trace[-1][2],last["method"])]
        m=plot(p,[("Recomputed capped 20-vector set",chart)],choose(trace),N,name,"Exact capped hypervolume over logged bitset/evaluator objectives at sampled checkpoints. Timing is that of the last row in each checkpoint, not a separately measured selection time.")
        m["first_best_evaluation"]=trace[-1][0];m["first_best_seconds"]=trace[-1][1];m["best_time_kind"]="First sampled checkpoint or logged population selection attaining final reconstructed score."
    elif c==1:m=scalar(p,f+"/evaluations.csv",filter_row=lambda r:yes(r["feasible"]) and yes(r["in_bounds"]))
    elif c==3:m=scalar(p,f+"/evaluations.csv",filter_row=lambda r:float(r["equality"])==0 and float(r["max_inequality"])<=0)
    elif c==5:m=scalar(p,f+"/full_evaluations.csv",kind="Whole-mission evaluations only, retaining the original global evaluation numbers. Official and accelerated scores are separate. Individual route trials have different semantics.",rove=True,phase_fn=lambda r:r["stage"])
    elif c==6:m=scalar(p,f+"/evaluations.csv",filter_row=lambda r:yes(r["feasible"]))
    elif c==7:m=scalar(p,f+"/results/"+{"iss":"ISS","jwst":"JWST","enterprise":"Enterprise"}[id]+"_evaluations.csv",kind="Complete command vectors, including partial matches and replays. Archived report states all search scores were independently scored by the original evaluator.",phase_fn=lambda r:r["run"].split("/")[0]+"/"+r["run"].split("/")[-1])
    elif c==8:
        k={"tiny-observatory-in-dro":"tiny","large-observatory-in-dro":"dro","large-observatory-in-halo":"halo"}[id]
        m=scalar(p,f+"/logs/"+k+".csv",score="score" if k=="tiny" else "esa_score",kind="Official tiny scores." if k=="tiny" else "Search chronology with archived ESA replay score for each formation. Search used exact discrete baseline counts.",phase_fn=lambda r:r.get("run_id","sample"))
    elif c==10:m=scalar(p,f+"/results/"+id+".csv",score="score_days",filter_row=lambda r:yes(r["valid"]))
    elif c==11:m=scalar(p,f+"/evaluations.csv",kind="Official two-tier objective: infeasible signal-reconstruction scores retain their penalty. Log score axis handles the jump at feasibility.")
    elif c==12:
        name=f+"/matching/"+id+".csv.gz" if id.startswith("matching") else f+"/results/trajectory/evaluations.csv"
        m=scalar(p,name)
    if "best_logged" in m:
        assert math.isclose(m["best_logged"],float(p["local_numeric"]),rel_tol=2e-8,abs_tol=2e-7),(id,m["best_logged"],p["local_numeric"])
    chart_data[id]=m
    print(id,m.get("best_logged"),m.get("first_best_evaluation"),m["points"],flush=True)
(P/"docs/chart-data.json").write_text(json.dumps(chart_data,indent=2)+"\n")

# Final objective-pair plots are generated from independently replayed solutions.
from fronts import generate
generate()
