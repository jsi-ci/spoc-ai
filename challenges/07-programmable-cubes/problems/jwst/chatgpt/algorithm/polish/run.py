"""Compress a complete programmable cubes route with time-indexed motion planning."""
import base64, csv, io, json, os, subprocess, sys, time, zlib
from pathlib import Path
import numpy as np

def load_instance(problem):
    root=Path(__file__).resolve().parents[1]/'official/data/spoc3/cubes'
    cfg=json.loads((root/'problems'/f'{problem}.json').read_text())
    stream=io.StringIO()
    print(cfg['num_cubes'],file=stream)
    for k in ('Initial','Target'):
        x,c=[np.load(root/'data'/problem/f'{k}_{u}.npy') for u in ('Config','Cube_Types')]
        np.savetxt(stream,np.c_[x,c],fmt='%d')
    return cfg,stream.getvalue()

def decode(text):
    seq=np.frombuffer(zlib.decompress(base64.b64decode(text)),dtype='<u2').astype(int)
    return np.stack((seq//6,seq%6),axis=1).ravel().tolist()+[-1]

def main(problem,source,label,rounds,seed='731'):
    cfg,data=load_instance(problem)
    moves=json.loads(Path(source).read_text())
    if -1 in moves:moves=moves[:moves.index(-1)]
    seq=np.array(moves).reshape(-1,2)@[6,1]
    data += str(len(seq))+' '+' '.join(map(str,seq))+'\n'
    f0=cfg['fitness_offset']
    label=str(label)
    with open(label+'.csv','x') as out:
        wr=csv.writer(out)
        wr.writerow(['evaluation','start_unix_s','elapsed_s','problem','seed','pass','commands','matched','score','packed_moves'])
        start=time.time()
        clock=time.monotonic()
        p=subprocess.Popen([str(Path(__file__).resolve().with_name('polish')),seed,rounds],
                            text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        p.stdin.write(data);p.stdin.close()
        best=1e10
        for i,line in enumerate(p.stdout,1):
            m,*v=map(int,line.split())
            dt=time.monotonic()-clock
            score=-(0.9*(m/cfg['num_cubes'])+0.1*(1-len(v)/cfg['max_cmds'])-f0)/(1-f0)
            rep=base64.b64encode(zlib.compress(np.array(v,dtype='<u2').tobytes())).decode()
            wr.writerow([i,start,dt,problem,seed,i-1,len(v),m,score,rep])
            out.flush()
            print(label,i,dt,m,len(v),score,flush=True)
            if score<best:
                best=score
                Path(label+'.json').write_text(json.dumps(decode(rep)))
            assert m==cfg['num_cubes']
        if p.wait()!=0:raise RuntimeError('compression failed')
if __name__=='__main__':main(*sys.argv[1:])
