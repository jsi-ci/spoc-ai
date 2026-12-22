"""Generate plot-ready, representation-free histories and detailed search figures.

Original large data are extracted with the challenge's preparation instructions in
data/README.md. Never synthesize missing points from improvement-only curves.
Default regenerates figures from committed compact data; --extract refreshes
them from available, hash-checked originals, preserving existing compact data.
"""
import argparse
import csv
import gzip
import io
import math
import hashlib
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
import numpy as np
from common import ROOT, load_json, write_json, check_sha

OUT = ROOT / 'results' / 'search-details'
from plot_style import MODELS, MARKERS, LINESTYLES, configure, model_step, incumbent_series, public_best, warm_marker, style
MO = {2: ('Total velocity change Δv (m/s)', 'Mission duration (days)'),
      4: ('Communication cost J1', 'Infrastructure cost J2'),
      9: ('Threshold t', 'Torso width w')}
FIELDS = ['x', 'y', 'phase', 'scope']
WARM = {(1, 'main', 'chatgpt'): 'Complete-schedule logging begins after LP-ranked window proposals.',
        (1, 'main', 'claude'): 'Retained integer-run results start after optimized window exploration.',
        (6, 'main', 'claude'): 'Final-run search used the previously generated cut pool.',
        (10, 'large', 'claude'): 'The first logged complete tour follows staged construction of optimized partial routes.',
        (12, 'trajectory-matching', 'chatgpt'): 'The first full-fleet evaluation follows construction of transfer libraries.'}

def paths(c, m, n):
    """Return original log path, SHA256 (if applicable), and source scope."""
    if n in (2, 3, 4, 5):
        e = next(e for e in load_json(c/'data-manifest.json')['files'] if e['model'] == m)
        return ROOT/e['repository_path'], e['sha256']
    if n == 1:
        e = next(e for e in load_json(c/'data-manifest.json')['files']
                 if e['path'] == m+'/raw/'+('evaluations.csv' if m=='chatgpt' else 'solutions_log.csv'))
        return ROOT/'data'/c.parent.parent.name/'main'/e['path'], e['sha256']
    a = load_json(c/m/'log-audit.json')
    if n == 9:
        a = a['primary'] if m=='chatgpt' else a['source_files']['log']
        if m=='claude': return ROOT/a['path'], a['sha256']
    if n == 11 and m == 'claude':
        return ROOT/'data/11-luna-tomato-advertising/original-claude/evaluations.csv', a['source_log_sha256']
    return ROOT/a['source_log'], a['source_log_sha256']

class Originals:
    """Optional read-only index of users' original per-model archives/trees.

    Only stage a member when its SHA-256 matches the pre-existing audit.
    ZIP paths are never used as filesystem extraction paths.
    """
    def __init__(self, base):
        self.base=Path(base)
        self.index={}
    def _index(self, model):
        root=self.base/model
        listing={}
        if root.is_dir():
            for p in root.rglob('*'):
                if not p.is_file():continue
                if p.suffix.lower()=='.zip':
                    with zipfile.ZipFile(p) as z:
                        for f in z.infolist():
                            if f.is_dir() or f.filename.startswith('__MACOSX/') or Path(f.filename).name.startswith('._'):continue
                            listing.setdefault(Path(f.filename).name,[]).append((p,f.filename))
                else:listing.setdefault(p.name,[]).append((p,None))
        self.index[model]=listing
    def restore(self, dest, sha, model, number):
        if dest.exists():return True
        if model not in self.index:self._index(model)
        candidates=self.index[model].get(dest.name,[])
        # Prioritize the requested challenge, then try other same-name members
        # only when the digest agrees. No guessed file can pass the audit.
        pattern=re.compile(r'(?<![0-9])'+str(number).zfill(2)+r'(?![0-9])')
        candidates=sorted(candidates,key=lambda x:not bool(pattern.search(str(x[0].relative_to(self.base))+'/'+str(x[1]))))
        for p,member in candidates:
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as tmp:
                temp=Path(tmp.name)
            try:
                if member is None:
                    with p.open('rb') as f:
                        if hashlib.file_digest(f,'sha256').hexdigest()!=sha:continue
                    shutil.copyfile(p,temp)
                else:
                    with zipfile.ZipFile(p) as z,z.open(member) as f,temp.open('wb') as out:
                        shutil.copyfileobj(f,out)
                with temp.open('rb') as f:
                    if hashlib.file_digest(f,'sha256').hexdigest()!=sha:continue
                temp.replace(dest)
                return True
            finally:
                temp.unlink(missing_ok=True)
        return False

def records(path):
    opener = gzip.open if path.suffix=='.gz' else open
    with opener(path, 'rt', newline='') as f:
        yield from csv.DictReader(f)

def pick(row, *keys):
    for k in keys:
        if k in row and row[k] not in ('', None): return row[k]
    raise KeyError(keys)

def points(c, m, n, rows):
    """Yield (x,y,phase,scope), respecting the original log's score semantics."""
    # Original accelerated rows and official replay rows share source IDs.
    # Preserve the official replay value, without adding a second candidate.
    replay={}
    if n==7 and m=='chatgpt':
        rows=list(rows)
        replay={(r['source_file'],r['source_row']):float(r['score']) for r in rows if r['stage']=='udp-replay'}
    dim=2*load_json(c/m/'official-verification.json')['grid_width']-1 if n==8 and m=='claude' else None
    if n==7 and m=='claude':
        from programmable_cubes import NAMES
        v=load_json(c/m/'metadata.json')['result']
        offset=load_json(c/'official/data/spoc3/cubes/problems'/f'{NAMES[c.name]}.json')['fitness_offset']
    for i,r in enumerate(rows,1):
        phase = r.get('stage', r.get('phase', r.get('method','')))
        if n == 1:
            if m=='chatgpt' and r['stage']=='replay': continue
            if m=='chatgpt' and not int(r['feasible']): continue
            yield float(pick(r,'elapsed_seconds','elapsed_s')), float(pick(r,'official_fitness','score')), phase, 'Complete schedules' if m=='chatgpt' else 'Retained run bests (reported fitness)'
        elif n == 2:
            if (r['status']=='ok' if m=='chatgpt' else r['feasible']=='1'):
                yield float(pick(r,'delta_v_m_s','dv_m_s')),float(pick(r,'days','time_days')),phase,'Logged feasible trajectories'
        elif n == 3:
            yield float(pick(r,'elapsed_seconds','elapsed_s')),float(r['score']),phase,'Official evaluator' if m=='chatgpt' else 'Internal simulator (rounded)'
        elif n == 4:
            if m=='chatgpt':
                if max(float(r['c_rover_km']),float(r['c_sat_km']))>0:continue
                scope='Official checks' if r['evaluator']=='ESA' else 'Feasible screening records'
            else:
                scope='Official checks' if phase=='official_code' else 'Retained internal records (reported feasible)'
            yield float(r['J1']),float(r['J2']),phase,scope
        elif n == 5:
            method=r['method'] if m=='chatgpt' else r['evaluation_type']
            if method=='ESA.udp.fitness' or method.startswith('OFFICIAL evaluator'):scope='Official aggregate'
            elif method in ('fast-mean','beam-mean','combined-mean') or (method.startswith('clean') and 'aborted' not in method):scope='Accelerated aggregate'
            else:continue
            yield float(r['elapsed_s']),float(r['score']),phase,scope
        elif n == 6:
            if int(r['feasible']):
                yield float(pick(r,'elapsed_seconds','elapsed_s')),float(r['score']),phase,'Feasible official calls'
        elif n == 7:
            if m=='chatgpt':
                # The prior audit matched every accelerated row to ESA replay.
                if r['stage'] not in ('search','official'):continue
                scope='Recorded search candidates (matched ESA score)'
                phase=r['source_file']
                score=replay[phase,r['source_row']] if r['stage']=='search' else float(r['score'])
            else:
                scope='Reported official milestones' if r['campaign']=='stage2_postprocessing' else 'C simulator formula'
                phase=r['campaign']+' / '+r['method']
                score=-(.9*int(r['correct_cubes'])/v['cube_count']+.1*(1-int(r['moves_kept'])/v['command_limit'])-offset)/(1-offset)
                assert abs(score-float(r['score']))<5.1e-9
            yield float(r['elapsed_s']),score,phase,scope
        elif n == 8:
            if m=='chatgpt':
                yield float(r['elapsed_s']),float(pick(r,'esa_score','score')),r.get('run_id','tiny'),'Recorded complete formations'
            else:
                # The stored score is the incumbent. Use the actual current
                # count instead, when recorded, so non-improving events are visible.
                if not r['current_min_count']:continue
                yield float(r['elapsed_s_since_campaign_start']),-int(r['current_min_count'])/dim**2,r['run_id']+' / '+r['event'],'Sampled current formations (trace events)'
        elif n == 9:
            if m=='chatgpt' and r['stage'] in ('search','official'):
                yield int(r['threshold']),int(r['width']),phase,'Logged objective pairs' if r['stage']=='search' else 'Official checks'
        elif n == 10:
            if m=='claude':
                if r['score_days']!='not_schedulable':
                    feasible=r['feasible_official']=='1' and r['physically_valid']=='1'
                    yield float(r['elapsed_s']),float(r['score_days']),r['run'],'Reported feasible complete tours' if feasible else 'Reported infeasible complete tours'
            elif int(r['valid']):yield float(r['elapsed_seconds']),float(r['score_days']),r['method'],'Valid complete mission evaluations'
        elif n == 11:
            yield float(pick(r,'elapsed_seconds','elapsed_s')),float(pick(r,'official_score','score')),r.get('stage',r.get('label',phase)), 'Original campaign (includes rescored prototypes)' if m=='claude' else 'Recorded official calls'
        elif n == 12:
            yield float(r['elapsed_seconds']),float(r['score']),phase,'Completed official evaluation records'

def torso_points(c, source):
    from plot_torso_claude import profile,graph_edges,WMAX
    from torso import NODES
    a=load_json(c/'claude/log-audit.json')['source_files']['orders']
    path=ROOT/a['path'];check_sha(path,a['sha256'])
    edges=graph_edges(c);n=NODES[c.name];wmax=WMAX[c.name]
    with np.load(path,allow_pickle=False) as orders:
        for r in records(source):
            t,_=profile(edges,orders[r['solution_ref']].astype(int),n,wmax)
            # Each retained full elimination order determines a nondominated
            # profile of threshold/width pairs. Show those breakpoints.
            for w in range(wmax):
                if t[w]<n and (w==0 or t[w]<t[w-1]):
                    yield int(t[w]),w,r['lineage'],'Derived profile breakpoints of logged orders'

def save_rows(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    count=0
    # Stable gzip header; compact lossless numeric series (no decision vectors).
    tmp=path.with_suffix('.tmp')
    try:
        with tmp.open('wb') as raw, gzip.GzipFile(filename='', mode='wb',fileobj=raw,mtime=0) as gz,io.TextIOWrapper(gz,encoding='utf-8',newline='') as f:
            w=csv.writer(f);w.writerow(FIELDS)
            for x,y,phase,scope in rows:
                if not math.isfinite(x) or not math.isfinite(y):raise ValueError('Non-finite plot coordinate')
                w.writerow((x,y,phase,scope));count+=1
        if not count:raise ValueError('No eligible plot points')
        tmp.replace(path)
    finally:
        if tmp.exists():tmp.unlink()
    return count

def extract(c,m,n,dest,originals=None):
    source,sha=paths(c,m,n)
    if originals and not source.exists():originals.restore(source,sha,m,n)
    if not source.exists():
        if n==5 and m=='chatgpt':
            source=c/m/'evidence/full_evaluations.csv'
            return save_rows(dest,points(c,m,n,records(source))), 'Bundled audited aggregate-evaluation subset; official and accelerated records separated.'
        if n==12 and c.name=='trajectory-matching':
            rr=load_json(c/m/'metadata.json')['evaluation_log']['records']
            return save_rows(dest,((r['elapsed_seconds'],r['official_fitness'],'','Six completed official evaluations') for r in rr)), 'Six completed records preserved in the audit metadata; interrupted evaluations omitted.'
        raise FileNotFoundError(str(source.relative_to(ROOT)))
    check_sha(source,sha)
    rr=records(source)
    if n==10:
        from itertools import islice
        rr=islice(rr,load_json(c/m/'log-audit.json')['original_search_rows'])
    if n==9 and m=='claude':
        e=load_json(c/m/'log-audit.json')['source_files']['orders']
        if originals:originals.restore(ROOT/e['path'],e['sha256'],m,n)
        rr=torso_points(c,source)
    else:rr=points(c,m,n,rr)
    count=save_rows(dest,rr)
    return count, 'Derived from SHA-256-checked original log: '+str(source.relative_to(ROOT))

def final_front(c,m,n):
    if n in (2,4):
        rows=records(c/m/'front.csv')
        keys=('delta_v_m_s','time_days') if n==2 else ('J1','J2')
        return [(float(r[keys[0]]),float(r[keys[1]])) for r in rows if r['feasible']=='True']
    return [(t,w) for w,t in load_json(c/m/'official-verification.json')['fitness_pairs']]

def draw(c,m,n,table,folder, warm):
    import matplotlib.pyplot as plt
    from matplotlib.colors import LogNorm, LinearSegmentedColormap, to_rgb
    from collections import defaultdict
    groups=defaultdict(list)
    for r in records(table):groups[r['scope']].append((float(r['x']),float(r['y']),r['phase']))
    name,col=MODELS[m]
    benchmark=float(next(r['archived_public_best'] for r in records(ROOT/'results/summary.csv')
                         if r['challenge']==c.parent.parent.name and r['problem_id']==c.name and r['model']==m))
    # One panel per score scope for SO; never merge different score semantics.
    # MO panels share objective axes but use separate scope colours/points.
    is_mo=n in MO
    fig,axes=plt.subplots(len(groups),1,figsize=(8.5,3.8*len(groups)),squeeze=False,layout='constrained')
    for ax,(scope,pts) in zip(axes[:,0],groups.items()):
        x=np.array([p[0] for p in pts]);y=np.array([p[1] for p in pts]);ph=[p[2] for p in pts]
        if len(x)>15000 and np.ptp(x)>0 and np.ptp(y)>0:
            h=ax.hexbin(x,y,gridsize=80,mincnt=1,norm=LogNorm(),cmap=LinearSegmentedColormap.from_list(m,['#f2f4f4',col]),linewidths=0)
            fig.colorbar(h,ax=ax,label='Recorded points per bin')
        else:
            # Show different documented phases with colour only when the
            # number of labels stays readable. Interleaved workers are not
            # misrepresented as sequential restart boundaries.
            unique=list(dict.fromkeys(ph))
            if not is_mo and 1<len(unique)<=8:
                for i,p in enumerate(unique):
                    # Related shades retain the model's colour; the stage
                    # label identifies the scope rather than changing identity.
                    shade=.35+.65*i/max(1,len(unique)-1)
                    colour=tuple(1-shade+shade*v for v in to_rgb(col))
                    mask=np.array([z==p for z in ph]);ax.scatter(x[mask],y[mask],s=12,alpha=.75,color=colour,marker=MARKERS[m],label=p or 'Unlabelled')
            else:ax.scatter(x,y,s=10,alpha=.4,color=col,marker=MARKERS[m],label='Recorded points')
        if is_mo:
            for model,(label,colour) in MODELS.items():
                if not (c/model/'metadata.json').exists():continue
                front=final_front(c,model,n)
                if front:
                    f=np.array(sorted(front));best=float('inf');nd=[]
                    for fx,fy in f:
                        if fy<best:nd.append((fx,fy));best=fy
                    model_step(ax,model,*zip(*nd),markers=False,linewidth=1.1,zorder=4)
                    ax.scatter(f[:,0],f[:,1],s=24,marker=MARKERS[model],facecolors='none',edgecolors=colour,linewidths=1.1,zorder=5)
            ax.set_xlabel(MO[n][0]);ax.set_ylabel(MO[n][1])
        else:
            order=np.argsort(x,kind='stable'); xx=x[order];yy=y[order]
            if not (n==10 and m=='claude' and scope=='Reported infeasible complete tours'):
                model_step(ax,m,*incumbent_series(zip(xx,yy)),markers=False,label=name+' · best recorded')
                if warm: warm_marker(ax,xx[0],yy[0],col)
                public_best(ax,benchmark)
            # Known warm restarts inside the original campaign. The marker is
            # placed at the first scored candidate, never at an invented t=0.
            warm_phases=set()
            if n==8 and m=='chatgpt' and c.name!='tiny':
                manifest=load_json(c/m/'algorithm/runs.json')
                warm_phases={k for k,v in manifest.items() if v.get('initial') is not None}
            if n==7 and m=='chatgpt':
                warm_phases={p for p in ph if p.startswith('campaign/') and p.endswith('final.csv')}
            if warm_phases:
                starts={}
                for j in order:
                    if ph[j] in warm_phases:starts.setdefault(ph[j],j)
                if starts:
                    ii=list(starts.values())
                    ax.scatter(x[ii],y[ii],s=65,marker='*',facecolors=col,edgecolors='#252525',zorder=6,label='Warm restart: first logged candidate')
            # Only mark genuinely non-overlapping phases, not arbitrary
            # changes between interleaved parallel workers.
            if n==11 and m=='claude':
                for p in list(dict.fromkeys(ph))[1:]:
                    first=min(x[j] for j,pp in enumerate(ph) if pp==p)
                    ax.axvline(first,ls=':',lw=.9,color='#555',alpha=.6)
                ax.plot([],[],ls=':',color='#555',label='Recorded campaign stage begins')
            ax.set_xlabel('Elapsed time on recorded clock (s)');ax.set_ylabel('Fitness (lower is better)')
        style(ax);ax.set_title(f'{name} · {scope} ({len(pts):,} points)',loc='left',fontsize=11,weight='medium')
        handles,labels=ax.get_legend_handles_labels()
        # A long stage name can overwhelm small figures; colours still
        # distinguish phases. Retain the full stage ID in the numeric data.
        labels=[v if len(v)<=65 else v[:62]+'…' for v in labels]
        ax.legend(handles,labels,loc='best',fontsize=7.5,frameon=False,ncol=2)
    fig.savefig(folder/'search-details.png',dpi=150);plt.close(fig)
    # Only independently supported complete, cold-start campaign here.
    count = (n==8 and c.name=='tiny' and m=='chatgpt' and len(groups)==1 and len(next(iter(groups.values())))==7)
    if count:
        pts=next(iter(groups.values())); y=np.array([p[1] for p in pts]);x=np.arange(1,len(y)+1)
        fig,ax=plt.subplots(figsize=(8,3.8),layout='constrained');ax.scatter(x,y,color=col,marker=MARKERS[m],s=30,label='All seven ESA evaluations');model_step(ax,m,x,np.minimum.accumulate(y),markers=False,label=name);ax.set(xlabel='Completed solution evaluations',ylabel='Fitness (lower is better)');ax.set_xticks(x);public_best(ax,benchmark);style(ax);ax.legend(frameon=False);fig.savefig(folder/'evaluation-count.png',dpi=150);plt.close(fig)
    return count

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--extract',action='store_true');p.add_argument('--challenge',type=int);p.add_argument('--originals',type=Path,help='Optional folder with chatgpt/ and claude/ original experiment trees or ZIPs; stage matching files by SHA-256');a=p.parse_args()
    originals=Originals(a.originals) if a.originals else None
    import matplotlib
    matplotlib.use('Agg')
    configure()
    for manifest in sorted((ROOT/'challenges').glob('*/challenge.json')):
        cid=manifest.parent.name;n=int(cid[:2])
        if a.challenge and n!=a.challenge:continue
        for pr in load_json(manifest)['problems']:
            pid=pr['problem_id'];c=manifest.parent/'problems'/pid
            for m in MODELS:
                if not (c/m/'metadata.json').exists():continue
                folder=OUT/cid/pid/m;folder.mkdir(parents=True,exist_ok=True);table=folder/'plot-points.csv.gz';meta=folder/'plot.json'
                info=load_json(meta) if meta.exists() else {}
                if a.extract:
                    try:
                        count,source=extract(c,m,n,table,originals);info.update(points=count,source=source,status='available')
                    except FileNotFoundError as e:
                        if not table.exists():info.update(status='missing_source',source=str(e))
                        print(cid,pid,m,'source unavailable:',e)
                if table.exists():
                    with table.open('rb') as f:info['plot_points_sha256']=hashlib.file_digest(f,'sha256').hexdigest()
                    known=WARM.get((n,pid,m))
                    info['warm_start']=known
                    info['evaluation_count_plot']=draw(c,m,n,table,folder,known)
                    info['status']='available'
                    print(cid,pid,m,'plotted',info.get('points'))
                else:
                    info.setdefault('status','missing_source')
                    info['warm_start']=WARM.get((n,pid,m))
                write_json(meta,info)

if __name__=='__main__':main()
