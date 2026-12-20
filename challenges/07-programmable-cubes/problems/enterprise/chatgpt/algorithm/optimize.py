"""Variable-neighborhood optimization of reversible ESA cube trajectories."""
import argparse, csv, io, json, os, random, subprocess, time, sys, tempfile
from pathlib import Path
import numpy as np
from verify import verify
from gather import pack, unpack, flat, names

ROOT = Path(__file__).resolve().parent
NATIVE = ROOT/'native'


def build(kernel):
    binary = NATIVE/kernel
    source = binary.with_suffix('.cpp')
    if not binary.exists() or binary.stat().st_mtime < max(source.stat().st_mtime, (NATIVE/'grid.h').stat().st_mtime):
        tmp = str(binary)+f'.{os.getpid()}'
        subprocess.run([os.environ.get('CXX','g++'),'-O3','-std=c++20','-march=native',
                        str(source),'-o',tmp],check=True)
        os.replace(tmp,binary)
    return str(binary)


class Instance:
    def __init__(self,name):
        self.name=name
        root=ROOT/'official/data/spoc3/cubes'
        self.cfg=json.loads((root/'problems'/f'{name}.json').read_text())
        self.n=self.cfg['num_cubes']
        text=io.StringIO()
        for stage in ['Initial','Target']:
            pos,typ=[np.load(root/'data'/name/(stage+'_'+v+'.npy')) for v in ['Config','Cube_Types']]
            np.savetxt(text,np.column_stack([pos,typ]),fmt='%d')
        self.rows=text.getvalue()
        self.body=str(self.n)+'\n'+self.rows

    def construct(self,seed):
        # The ISS beam uses a one-trial driver. Its internal match count is checked by Python.
        if self.name=='ISS':
            p=subprocess.run([build('beam'),str(seed)],input=self.rows,capture_output=True,text=True,check=True)
            codes=np.fromstring(p.stdout,dtype=int,sep=' ')
            return unpack(pack(codes))
        args=[build('construct'),str(seed),'0','96','.6','1','.7','.5','.4','0']
        p=subprocess.run(args,input=self.body,text=True,capture_output=True,check=True)
        return list(map(int,p.stdout.split()[1:]))+[-1]

    def proposal(self,solution,seed,orders):
        packed=np.array(solution[:-1]).reshape(-1,2)@[6,1]
        data=[self.body, f'{seed} {len(orders)}',str(len(packed)), ' '.join(map(str,packed))]
        for rev,margin,pad,split,ids in orders:
            data.append(f'{rev} {margin} {pad} {split} {len(ids)}')
            data.append(' '.join(str(j+1) for j in ids))
        p=subprocess.run([build('timeline')],input='\n'.join(data)+'\n',text=True,capture_output=True)
        if p.returncode:raise RuntimeError(p.stderr)
        return unpack(pack(np.fromstring(p.stdout,dtype=int,sep=' ')))


class Search:
    """Choose replanning scales adaptively and retain diverse equal-cost orderings."""
    def __init__(self,inst,folder,seed):
        self.p=inst
        self.rand=random.Random(seed)
        self.path=folder
        self.serial=0
        self.pool=[]
        self.best=float('inf')
        self.log=folder.with_suffix('.csv').open('x',newline='')
        self.writer=csv.writer(self.log)
        self.writer.writerow(['evaluation','start_unix_s','elapsed_s','problem','seed','operator',
                              'commands','matched','score','packed_moves'])
        self.t0=time.time()
        self.st=time.monotonic()

    def evaluate(self,v,seed,op):
        score,m,num,_=verify(self.p.name,v)
        self.serial+=1
        t=time.monotonic()-self.st
        self.writer.writerow([self.serial,self.t0,t,self.p.name,seed,op,num,m,score,flat(v)])
        self.log.flush()
        delta=0
        if score < self.best:
            if self.pool:delta=max(0,(len(self.pool[0])-len(v))//2)
            self.best=score
            self.path.with_suffix('.json').write_text(json.dumps(v))
        if m==self.p.n:
            if self.pool and len(v)<len(self.pool[0]):self.pool=[]
            if not self.pool or (len(v)==len(self.pool[0]) and v not in self.pool):
                self.pool=[v]+self.pool[:3]
        print(self.p.name,self.serial,op,m,num,score,round(t,3),flush=True)
        return delta

    def schedule(self,parent,arm,phase):
        # Partition work by chain length. Wide rescheduling changes the relative clock
        # of distant chains. Short windows offer cheap local changes at higher frequency.
        r=self.rand
        ids=list(range(self.p.n))
        r.shuffle(ids)
        rev=phase%2
        if not rev:
            count=np.bincount(np.asarray(parent[0:-1:2]),minlength=self.p.n)
            if r.random()<.65:
                ids.sort(key=lambda i:count[i]*(.5+r.random()),reverse=True)
            if arm==3:ids=[i for i in ids if count[i]<=3]
        if arm==0:return rev,1,100000,0,ids
        if arm==1:return rev,2,100,0,ids
        if arm==2:return rev,2,200,r.randint(2,6),ids
        if arm==3:return rev,3,300,0,ids
        return rev,0,100000,r.randint(3,8),ids

    def solve(self,seed,rounds,warm=None,tries=3):
        if warm:
            v=json.loads(Path(warm).read_text())
            self.evaluate(v[:v.index(-1)+1],seed,'warm-start')
        for i in range(tries):
            if self.pool:break
            self.evaluate(self.p.construct(seed+i),seed+i,'construction')
        if not self.pool:raise RuntimeError('No meeting in these trials. Increase --tries or use a saved warm start.')
        gains=np.zeros(5)
        tries=np.zeros(5)
        for t in range(rounds):
            # Score the arms by discounted improvement and a bonus for less-used arms.
            if t<5:arm=t
            else:
                value=gains/(tries+.05)+2.5*np.sqrt(np.log(t+1)/(tries+.2))
                arm=int(np.argmax(value+self.rand.random()*np.arange(5)*.12))
            parent=self.rand.choice(self.pool)
            orders=[self.schedule(parent,arm,t)]
            token=self.rand.randint(1,2**31-1)
            child=self.p.proposal(parent,token,orders)
            saved=self.evaluate(child,token,f'window-{arm}')
            gains*=.83;tries*=.83
            gains[arm]+=np.log1p(saved)
            tries[arm]+=1
        self.log.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('problem',choices=names)
    parser.add_argument('output',type=Path,help='new output stem, e.g. run1')
    parser.add_argument('--seed',type=int,default=1)
    parser.add_argument('--tries',type=int,default=4)
    parser.add_argument('--rounds',type=int,default=12)
    parser.add_argument('--warm',type=Path,help='optional JSON vector')
    a=parser.parse_args()
    a.output.parent.mkdir(exist_ok=True,parents=True)
    instance=Instance(a.problem)
    build('timeline')
    if not a.warm:build('beam' if a.problem=='ISS' else 'construct')
    search=Search(instance,a.output,a.seed)
    search.solve(a.seed,a.rounds,a.warm,a.tries)
