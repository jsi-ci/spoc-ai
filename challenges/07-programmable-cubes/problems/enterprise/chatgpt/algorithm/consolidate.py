import sys,os,glob,collections,time,hashlib,datetime,itertools,shutil
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
from gather import *
from replay import expand
def utc(t):
    return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat(timespec='microseconds').replace('+00:00','Z')
def fmt(n):return f'{n:.6f}'
base=Path('results')
audits={}
for f in sorted(Path('audit').glob('*.csv')):
    for r in csv.DictReader(f.open()):
        key=(r['file'],int(r['row']))
        assert key not in audits
        audits[key]=(f.name,float(r['start_unix_s']),float(r['elapsed_s']),int(r['matched']),int(r['commands']),float(r['score']))
boards=json.load(open('boards.json'))
start=1797621504.462
impl=1797621669.390
data=list(events())
summary={}
times={}
for name in names:
    runs=[e for e in data if e[0]==name]
    t0=min(e[3] for e in runs)
    times[name]=[t0,max(e[3]+e[4] for e in runs if not e[1].startswith('checks/'))]
    rows=[]
    for _,file,i,t,d,m,n,s,rep in runs:
        assert d>=0
        key=(file,i)
        is_udp=file.startswith(('campaign/','checks/'))
        origin='official' if is_udp else 'search'
        if file.startswith('checks/'):origin='verification'
        if not is_udp:
            tag,t2,d2,m2,n2,s2=audits.pop(key)
            assert m2==m and n2==n and abs(s2-s)<1e-13,(name,key,s,s2)
            rows.append((t2+d2,'udp-replay',tag,i,t2,d2,m,n,s2,rep,file))
        rows.append((t+d,origin,file,i,t,d,m,n,s,rep,file))
    rows.sort()
    snapshot=next(b for b in boards['problems'] if b['name']==name)
    scores=[r['score'] for r in snapshot['solutions']]
    best=min((e for e in rows if e[1]!='search'),key=lambda e:e[8])
    score=best[8]
    cfg=json.loads(Path(f'official/data/spoc3/cubes/problems/{name}.json').read_text())
    assert best[6]==cfg['num_cubes']
    bound=round((1+scores[0])*(1-cfg['fitness_offset'])*cfg['max_cmds']*10)
    sumrow=dict(typed=best[6],commands=best[7],score=score,leader=scores[0],rank=1+sum(v<score for v in scores),
                leader_equivalent=bound,events=len(rows),udp_calls=sum(r[1]!='search' for r in rows),
                first_start_utc=utc(t0),last_search_utc=utc(times[name][1]),best_elapsed_s=best[0]-t0,
                best_evaluation=rows.index(best)+1,first_beat_leader_s=min(r[0]-t0 for r in rows if r[8]<scores[0]),
                url=snapshot['url'],entries=len(scores))
    summary[name]=sumrow
    print(name,sumrow)
    vec=unpack(best[9]);maxcmd=cfg['max_cmds']
    full=vec[:-1]+[-1,0]*(maxcmd-best[7])+[-1]
    assert len(full)==2*maxcmd+1
    (base/f'{name}.json').write_text(json.dumps(full,separators=(',',':'))+'\n')
    (base/f'{name}_compact.json').write_text(json.dumps(vec,separators=(',',':'))+'\n')
    if '--vectors' in sys.argv:continue
    dest=base/f'{name}_evaluations.csv'
    with dest.open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['evaluation','elapsed_s','score','matched','commands','stage','utc','run','source_row','run_elapsed_s','source_file','move_codes'])
        for idx,(t,kind,file,i,epoch,dt,m,n,s,rep,src) in enumerate(rows,1):
            codes=np.frombuffer(zlib.decompress(base64.b64decode(rep)),dtype='<u2')
            assert len(codes)==n and (len(codes)==0 or codes.max()<6*cfg['num_cubes'])
            text=' '.join(map(str,codes.tolist()))
            w.writerow([idx,fmt(t-t0),repr(s),m,n,kind,utc(t),file,i,fmt(dt),src,text])
    with dest.open() as check:
        dt=0
        for j,r in enumerate(csv.DictReader(check),1):
            assert int(r['evaluation'])==j and float(r['elapsed_s'])>=dt
            dt=float(r['elapsed_s'])
            assert expand(r['move_codes'])==unpack(rows[j-1][9])
        assert j==len(rows)
assert not audits
a=min(e[0] for e in times.values());b=max(e[1] for e in times.values())
milestones=dict(task_start=start,implementation_start=impl,optimization_start=a,optimization_end=b)
print(milestones,impl-start,a-impl,b-a)
out=dict(leaderboard_utc=boards['retrieved_utc'],problems=summary,phase_boundaries_utc={k:utc(v) for k,v in milestones.items()},phase_seconds=dict(research=impl-start,implementation=a-impl,optimization=b-a))
(base/'scores.json').write_text(json.dumps(out,indent=2)+'\n')
