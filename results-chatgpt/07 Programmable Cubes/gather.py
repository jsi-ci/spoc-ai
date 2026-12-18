"""Consolidate independent experiments, retaining the original event times and order."""
from pathlib import Path
import base64,zlib,csv,json,sys,time,os,datetime
import numpy as np
from verify import verify
names=['ISS','JWST','Enterprise']
def pack(codes):
    return base64.b64encode(zlib.compress(np.asarray(codes,dtype='<u2').tobytes())).decode()
def unpack(rep):
    a=np.frombuffer(zlib.decompress(base64.b64decode(rep)),dtype='<u2').astype(int)
    return np.stack((a//6,a%6),axis=1).ravel().tolist()+[-1]
def flat(v):
    assert v[-1]==-1
    return pack(np.array(v[:-1],dtype=int).reshape(-1,2)@[6,1])
def events():
    for path in sorted(Path('iss_search').glob('*.csv')):
        header=json.loads(path.with_suffix('.json').read_text())
        for row in csv.DictReader(path.open()):
            yield 'ISS',str(path),int(row['evaluation']),header['start'],float(row['elapsed_s']),int(row['matches']),int(row['moves']),float(row['score']),pack(list(map(int,row['representation'].split())))
    for path in sorted(Path('reverse').glob('*/evaluations.csv')):
        f=path.parent
        header=json.loads((f/'run.json').read_text())
        with (f/'sequences.bin').open('rb') as binary:
            for row in csv.DictReader(path.open()):
                binary.seek(int(row['offset']))
                data=np.frombuffer(zlib.decompress(binary.read(int(row['bytes']))),dtype='<u2').astype(int)
                yield header['problem'],str(path),int(row['evaluation']),header['start_time'],float(row['elapsed_seconds']),int(row['matched']),int(row['commands']),float(row['score']),pack(data.reshape(-1,2)@[6,1])
    for pattern in ['meet/*.csv','polish/*.csv','checks/*.csv','campaign/*.csv']:
        for path in sorted(Path().glob(pattern)):
            for row in csv.DictReader(path.open()):
                if not row.get('score'):continue
                rep=row.get('packed_moves') or flat(json.loads(row['moves']))
                yield row.get('problem') or path.stem.split('_')[0],str(path),int(row['evaluation']),float(row['start_unix_s']),float(row['elapsed_s']),int(row['matched']),int(row['commands']),float(row['score']),rep
def audit(problem,tag,frac=1,rank=0):
    # Replay every as-yet unchecked optimization candidate using the published UDP.
    wd=Path('audit'); wd.mkdir(exist_ok=True)
    records=set()
    for path in wd.glob('*.csv'):
        for r in csv.DictReader(path.open()):
            if r.get('score'):records.add((r['file'],int(r['row'])))
    start=time.time();st=time.monotonic()
    with (wd/f'{tag}.csv').open('x') as out:
        w=csv.writer(out);w.writerow(['file','row','start_unix_s','elapsed_s','matched','commands','score'])
        for name,path,i,_,_,m,n,score,rep in events():
            if name!=problem or path.startswith(('checks/','campaign/')) or (path,i) in records or i%frac!=rank:continue
            v=unpack(rep)
            f,q,l,_=verify(name,v)
            w.writerow([path,i,start,time.monotonic()-st,q,l,f]);out.flush()
            if abs(f-score)>1e-13 or q!=m or l!=n:print('DISAGREE',path,i,f,score,q,m,n,l,flush=True)
            if i%100==rank:print('audit',name,path,i,time.monotonic()-st,flush=True)
    print(tag,'done',time.monotonic()-st,flush=True)
if __name__=='__main__':audit(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:]))
