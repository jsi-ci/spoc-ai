// Simulated annealing for weighted elimination of a single induced region.
// Connected components of prior vertices carry the filled neighbourhood.
#include <cstdint>
#include <random>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <vector>
#include <cstdio>
using namespace std;
namespace {
constexpr int N=576, L=N/64;
struct Row{
    uint64_t a[L];
    inline void set(int j){a[j>>6]|=1ull<<(j&63);}
    inline void reset(int j){a[j>>6]&=~(1ull<<(j&63));}
    inline void add(const Row& r){for(int i=0;i<L;++i)a[i]|=r.a[i];}
    inline int count()const{int s=0;for(int j=0;j<L;++j)s+=__builtin_popcountll(a[j]);return s;}
};
struct Solver{
    int n,m,*offset,*adj,*weight;
    Row row[N]={},bag[N]={},one={},four={};
    int par[N];
    double energy[1200]={};
    int *p,*pos;
    int peak,lastloc;
    double beta;
    inline int root(int v){
        int w=v;
        while(par[w]!=w)w=par[w];
        while(v!=w){int u=par[v];par[v]=w;v=u;}
        return w;
    }
    inline int width(const Row& b){
        int s=2*b.count();
        for(int j=0;j<L;++j){
            s-=__builtin_popcountll(b.a[j]&one.a[j]);
            s+=2*__builtin_popcountll(b.a[j]&four.a[j]);
        }
        return s;
    }
    double calc(int *q, double bound){
        memset(par,-1,sizeof(par));
        int maxw=-1,loc=0,remain=0;
        double sum=0;
        Row live={};
        for(int j=0;j<m;++j){live.set(j);remain+=weight[j];}
        for(int i=0;i<n;++i){
            int v=q[i];
            if(remain<=maxw)break;
            remain-=weight[v];
            live.reset(v);
            Row b=row[v];
            par[v]=v;
            for(int j=offset[v];j<offset[v+1];++j){
                int z=adj[j];
                if(par[z]<0)continue;
                int u=root(z);
                if(u==v)continue;
                b.add(bag[u]);
                par[u]=v;
            }
            for(int j=0;j<L;++j)b.a[j]&=live.a[j];
            bag[v]=b;
            int w=width(b)+weight[v]-1;
            if(w>maxw){maxw=w;loc=i;}
            sum+=energy[w];
            if(sum>=bound)return sum;
        }
        peak=maxw;lastloc=loc;
        return sum;
    }
};
}
extern "C" int improve(int n,int m,int *offset,int *adj,int *weight,int *order,int seed,
                  int iterations,double t0,double t1,double beta,int method) {
    Solver s;
    s.n=n;s.m=m;s.offset=offset;s.adj=adj;s.weight=weight;s.beta=beta;
    for(int i=0;i<n;++i)for(int j=offset[i];j<offset[i+1];++j)s.row[i].set(adj[j]);
    for(int i=0;i<m;++i){
        if(weight[i]==1)s.one.set(i);
        if(weight[i]==4)s.four.set(i);
    }
    for(int i=0;i<1200;++i)s.energy[i]=exp(min(650.,(i-180)*beta));
    int q[N],p[N];
    memcpy(p,order,n*4);
    mt19937 gen(seed);
    auto pick=[&](int limit){return int((uint64_t(gen())*limit)>>32);};
    double val=s.calc(p,1e300),best=val;
    int bestwidth=s.peak,loc=s.lastloc;
    double temp=t0;
    double cool=pow(t1/t0,1000./iterations);
    for(int step=0;step<iterations;++step){
        if(step%1000==0) temp*=cool;
        int i=pick(n),j=pick(n);
        int typ=pick(100);
        if(typ<28){
            i=loc;
            if(pick(2))i=max(0,loc-pick(15));
            j=pick(n);
        } else if(typ<65){
            i=min(n-1,max(0,loc+pick(160)-80));
        } else if(typ<85 && method){
            j=loc+pick(n-loc);
            i=pick(loc+1);
        }
        if(i==j)continue;
        memcpy(q,p,n*4);
        int op=pick(10);
        if(op<4)swap(q[i],q[j]);
        else if(i<j)rotate(q+i,q+i+1,q+j+1);
        else rotate(q+j,q+i,q+i+1);
        double limit=val*exp(-log((gen()+1.)/4294967297.)*temp*beta);
        double score=s.calc(q,limit);
        if(score<limit){
            memcpy(p,q,n*4);
            val=score;
            loc=s.lastloc;
            if(s.peak<bestwidth || (s.peak==bestwidth && val<best)){
                best=val;
                bestwidth=s.peak;
                memcpy(order,q,n*4);
            }
        }
    }
    return bestwidth;
}
