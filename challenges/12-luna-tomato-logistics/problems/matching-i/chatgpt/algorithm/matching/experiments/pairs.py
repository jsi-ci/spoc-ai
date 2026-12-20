from neighborhood import *
r=Evolution(*sys.argv[1:3])
parents=list(loadpool(r,sys.argv[3:]))
champion=parents[0]
used=[]
for p in parents[1:]:
    if any(np.sum(y!=p[2])<180 for y in used): continue
    used.append(p[2])
    if len(used)>20: break
    champion=optimize(r,champion,[p],250)
    if -champion[0]>33567.6: break
