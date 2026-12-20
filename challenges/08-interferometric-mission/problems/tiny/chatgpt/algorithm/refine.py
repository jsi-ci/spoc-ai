"""Perturb a small elite archive and repair the weakest observations."""
import json, random, sys
from pathlib import Path
from search import Moves, History, decode

def refine(key,run,seed,steps,initial,weights,amplitude,limit,depth,out='runs'):
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    mv=Moves(key)
    rng=random.Random(seed)
    hist=History(out,key,str(run),dict(method='repair',seed=seed,steps=steps,initial=initial,
                                      weights=weights,amplitude=amplitude,limit=limit,depth=depth))
    def assess(p):
        v,s=mv.score(p)
        hist.record(p,v,s)
        # Preserve slack up to a point, to leave room for subsequent mutations.
        floor=min(v)
        penalty=sum(w*min(a-floor,22) for w,a in zip(weights,v))
        return floor+.21*penalty,p,v
    archive=[assess(decode(initial).astype('u1'))]
    for cycle in range(steps):
        obj,p,v=archive[int(rng.random()**2*len(archive))]
        best=None
        kicks=rng.randint(1,depth)
        agenda=rng.sample(range(40),kicks)
        for t in range(3):
            block=list(range(40))
            rng.shuffle(block)
            agenda.extend(block)
        for n,i in enumerate(agenda):
            kick=n<kicks
            heat=amplitude*(1. if kick else .22 if n<kicks+40 else .115 if n<kicks+80 else .02)
            force=7 if kick else rng.choice([0,1,2,4,7])
            avg=min(v)+6
            w=[max(.04,a*max(.3,min(1.3,1+.023*(avg-b)))) for a,b in zip(weights,v)]
            cand=mv.move(p,i,w,.0003,heat,force,limit,1+rng.getrandbits(62))
            if cand is None:continue
            val,trial,nv=assess(cand)
            if kick or val>obj-.01:
                p,v,obj=trial,nv,val
                if best is None or val>best[0]:best=(val,trial,nv)
        if best and all(best[2]!=e[2] for e in archive):
            archive.append(best)
            archive.sort(key=lambda t:-t[0])
            del archive[6:]
    hist.finish()
    print('done',hist.name,hist.i,hist.best,flush=True)

if __name__=='__main__':
    refine(**json.loads(sys.argv[1]))
