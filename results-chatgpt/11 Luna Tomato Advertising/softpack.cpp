#define SOFT
#include "pack.cpp"
extern "C" Solver *make2(int m,int n,const i16 *r,const i8 *y,const double *c,const int *ip,const int *ix,const i8 *d){
    auto s=new Solver(m,n,r,y,c);
    for(int u=0;u<n;u++){
        for(int i=ip[u];i<ip[u+1];i++){
            auto w=s->W.data()+ix[i]*m;
            // Each pair pays the difference between summed and clipped gain.
            for(int j=ip[u];j<ip[u+1];j++){
                int x=d[i],z=d[j];
                int cost=x+z==2?2:(x+z==4?(y[u]?4:-4):(y[u]?3:-1));
                w[ix[j]]+=cost;
            }
        }
    }
    for(int i=0;i<m;i++)s->W[i*m+i]=480;
    return s;
}
