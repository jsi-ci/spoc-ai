// Fast local search over a weighted graph. Its energy is a guide, not a fitness call.
#include <cstdint>
#include <random>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdio>
using namespace std;
using i8=int8_t; using i16=int16_t;
using IR=pair<int,int>;
struct Solver {
    int m,n,k;
    const i16 *rows;
    const double *rc;
    
#ifdef SOFT
    using Penalty=i16;
    static constexpr int scale=4;
#else
    using Penalty=i8;
    static constexpr int scale=1;
#endif
    vector<Penalty> W;
    vector<int> val,orb;
    mt19937 gen;
    int randn(int n){return gen()%n;}
    double randf(){return (gen()+.5)/4294967296.;}
    int weight(int a,int b){return W[a*m+b];}
    Solver(int m,int n,const i16 *r,const i8 *y,const double *c):m(m),n(n),rows(r),rc(c),W(size_t(m)*m),val(m),orb(m) {
        for(int j=0;j<m;j++)orb[j]=rows[j*60];
#ifdef SOFT
        return;
#endif
        vector<vector<int>> lst(n);
        for(int i=0;i<m;i++) {
            const i16 *line=rows+60*i;
            orb[i]=line[0];
            int prev=0;
            for(int j=0;j<line[2];j++) {
                int start=line[3+j], end=min(n,start+10);
                for(int u=max(start,prev);u<end;u++)lst[u].push_back(i);
                prev=end;
            }
        }
        // Signed intersections. A small negative pulse overlap is useful, but
        // repeated credit for the same off-sample must be limited.
        for(int u=0;u<n;u++) {
            int v=2*y[u]-1;
            for(int i:lst[u]) {
                Penalty *w=W.data()+i*m;
                for(int j:lst[u]) w[j]+=v;
            }
        }
        for(int i=0;i<m;i++)W[i*m+i]=120;
    }
    int z[48],best[48],occ[800],cnt;
    vector<int> marg;
    int value;
    void add(int a) {
        value+=marg[a];z[cnt++]=a;occ[orb[a]]++;
        const Penalty *w=W.data()+a*m;
        for(int j=0;j<m;j++)marg[j]-=(32/scale)*w[j];
    }
    void del(int t) {
        int a=z[t];occ[orb[a]]--;z[t]=z[--cnt];
        const Penalty *w=W.data()+a*m;
        for(int j=0;j<m;j++)marg[j]+=(32/scale)*w[j];
        value-=marg[a];
    }
    // Find a profitable exchange of up to four vertices in a pruned neighborhood.
    int where[5],path[5],top,limit;
    struct Hit{int cost,idx;};
    Hit pool[5][512];
    void extend(int d,int rem,int size,int gain){
        auto h=pool[d];
        if(!size||gain+h[0].cost*rem<=top || --limit<0)return;
        if(rem==1){
            top=gain+h[0].cost;
            copy(path,path+d,where);where[d]=h[0].idx;
            return;
        }
        for(int i=0;i<=size-rem;i++){
            int v=h[i].idx,score=h[i].cost;
            if(gain+score*rem<=top || limit<=0) break;
            if(occ[orb[v]]>=5) continue;
            const Penalty *w=W.data()+v*m;
            int s=0; auto hh=pool[d+1];
            for(int j=i+1;j<size;j++){
                if(gain+score+h[j].cost*(rem-1)<=top)break;
                int a=h[j].idx;
                if(orb[a]==orb[v] && occ[orb[a]]==4)continue;
                int tmp=h[j].cost-(32/scale)*max(0,(int)w[a]);
                if(gain+score+tmp*(rem-1)>top)hh[s++]={tmp,a};
            }
            if(s>=rem-1){
                sort(hh,hh+s,[](auto x,auto y){return x.cost>y.cost;});
                path[d]=v;occ[orb[v]]++;
                extend(d+1,rem-1,s,gain+score);
                occ[orb[v]]--;
            }
        }
    }
    vector<Hit> nodes;
    void repair(int rem,double jiggle){
        int num=0;
        int mx=-100000;
        for(int i=0;i<m;i++)mx=max(mx,marg[i]);
        int cutoff=min(mx-280,32*22);
        for(int i=0;i<m;i++)if(marg[i]>=cutoff&&occ[orb[i]]<5){
            nodes[num++]={marg[i]+int(jiggle*32*(randf()+randf()-1)+randf()*3),i};
        }
        if(num<rem){
            num=0;
            for(int i=0;i<m;i++)if(occ[orb[i]]<5)nodes[num++]={marg[i],i};
        }
        int s=min(num,rem==1?1:(rem==2?140:220));
        partial_sort(nodes.begin(),nodes.begin()+s,nodes.begin()+num,[](auto x,auto y){return x.cost>y.cost;});
        copy_n(nodes.data(),s,pool[0]);top=-1000000;limit=350;
        extend(0,rem,s,0);
        if(top>-1000000)for(int j=0;j<rem;j++)add(where[j]);
        else for(int j=0;j<rem;j++)repair(1,jiggle);
    }
    int run(int seed,int K,int steps,double bias,double temp,int *start,int ninit,int *out) {
        gen.seed(seed);k=K;
        for(int i=0;i<m;i++)val[i]=int(round(32*(double(rows[i*60+1])/scale-bias*rc[i])));
        marg=val;value=0;cnt=0;nodes.resize(m);
        memset(occ,0,sizeof(occ));
        for(int i=0;i<ninit;i++)add(start[i]);
        while(cnt<k)repair(1,3.0);
        int optimal=value;
        copy_n(z,k,best);
        int old[48];
        for(int it=0;it<steps;it++){
            double ratio=double(it)/steps;
            double T=temp*exp(-2.6*ratio);
            int before=value;
            copy_n(z,k,old);
            int q=randn(100);
            int anchor=-1;
            int left=1+randn(4);
            if(q<58){
                anchor=randn(1+int((m-1)*randf()));
                if(occ[orb[anchor]]>=5)continue;
                int ix[48], nn=0;
                for(int j=0;j<k;j++){
                    int p=weight(anchor,z[j]);
                    if(p>0)ix[nn++]=j;
                }
                if(nn>5|| (nn==1&&weight(anchor,z[ix[0]])>85*scale))continue;
                for(int j=nn-1;j>=0;j--)del(ix[j]);
                left=max(nn,min(nn+randn(3),5));
                left=max(left,1);
            } else if(q<76) {
                int a=randn(k);
                int cand=-1, mx=0;
                for(int rep=0;rep<95;rep++){
                    int b=randn(m);
                    if(weight(z[a],b)<2*scale||occ[orb[b]]>=5) continue;
                    int w=marg[b]+(32/scale)*weight(z[a],b)+randn(220);
                    if(w>mx){mx=w;cand=b;}
                }
                if(cand<0)continue;
                del(a);
                anchor=cand;
            }
            while(cnt>k-left)del(randn(cnt));
            if(anchor>=0)add(anchor);
            int removed=k-left;
            if(cnt<k)repair(k-cnt, T*(.2+1.6*randf()));
            if(value>optimal){optimal=value;copy_n(z,k,best);}
            if(value<before && log(randf())*32*T>value-before){
                while(cnt>removed)del(cnt-1);
                for(int i=0;i<k;i++){
                    if(find(z,z+removed,old[i])==z+removed)add(old[i]);
                }
            }
        }
        copy_n(best,k,out);
        return optimal;
    }
};
extern "C" Solver *make(int m,int n,const i16 *r,const i8 *y,const double *c){return new Solver(m,n,r,y,c);}
extern "C" int run(Solver *s,int seed,int k,int steps,double bias,double temp,int *start,int cnt,int *out){return s->run(seed,k,steps,bias,temp,start,cnt,out);}
extern "C" void drop(Solver *s){delete s;}
