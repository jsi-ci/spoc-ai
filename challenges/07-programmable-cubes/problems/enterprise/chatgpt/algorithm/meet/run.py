"""Generate and score trajectories locally. One CSV record per completed trial."""
import numpy as np,subprocess,csv,json,sys,time,os,base64,zlib
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
def data(name):
    root=Path('../official/data/spoc3/cubes')
    setup=json.loads((root/'problems'/f'{name}.json').read_text())
    path=root/'data'/name
    ar=[np.load(path/(x+'.npy')) for x in ('Initial_Config','Target_Config','Initial_Cube_Types','Target_Cube_Types')]
    return setup,ar
def pack(v):
    return base64.b64encode(zlib.compress(np.array(v,dtype='<u2').tobytes())).decode()
def unpack(v):
    a=np.frombuffer(zlib.decompress(base64.b64decode(v)),dtype='<u2').astype(int)
    return np.stack((a//6,a%6),axis=1).ravel().tolist()+[-1]
def run(name,start,count,label,limit,verbose=False):
    cfg,(X,Y,T,U)=data(name)
    n=cfg['num_cubes']; off=cfg['fitness_offset']
    process=subprocess.Popen([os.environ.get('ENGINE','./engine'),str(start),str(count),str(limit)]+(['v'] if verbose else []),stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    t0=time.time(); st=time.monotonic()
    process.stdin.write(f"{n} {cfg['num_cube_types']}\n")
    for P,C in [(X,T),(Y,U)]:np.savetxt(process.stdin,np.c_[P,C],fmt='%d')
    process.stdin.close()
    with open(f'{name}_{label}.csv','x') as out:
        w=csv.writer(out)
        w.writerow(['evaluation','start_unix_s','elapsed_s','seed','residual_between_fronts','forward','reverse','commands','matched','score','packed_moves'])
        best=1e6
        for i,line in enumerate(process.stdout,1):
            seed,r,na,nb,*v=map(int,line.split())
            # If only the forward route is usable, replay its geometry separately.
            if r:
                a=np.array(v,dtype=np.int32)
                # the engine returns the forward match count on an incomplete join
                m=int(a[-1]); v=v[:-1]
            else:m=n
            assert len(v)==na+(0 if r else nb) and len(v)<=cfg['max_cmds']
            score=-((0.9*(m/n)+0.1*(1-len(v)/cfg['max_cmds']))-off)/(1-off)
            w.writerow([i,t0,time.monotonic()-st,seed,r,na,nb,len(v),m,score,pack(v)])
            out.flush()
            if score<best:
                best=score
                print(name,i,seed,r,na,nb,len(v),m,score,round(time.monotonic()-st,3),flush=True)
                Path(f'{name}_{label}.json').write_text(json.dumps(unpack(pack(v))))
    if process.wait():raise RuntimeError('planning engine failed')
if __name__=='__main__':
    name,s,c,l,b,*more=sys.argv[1:]
    run(name,int(s),int(c),l,int(b),bool(more))
