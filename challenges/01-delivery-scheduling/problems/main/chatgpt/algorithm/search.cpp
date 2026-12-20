// Fast partial-schedule search. No decision vectors are evaluated in this kernel.
// The surrogate minimizes a separable Lagrangian over station prices.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <random>
#include <vector>
#include <numeric>
using namespace std;
namespace {
constexpr int N=12, A=340, H=80000;
struct Edge { int t, a; float x,y,z; };
vector<Edge> v[N];
int index0[N][H+2]; // lower_bound at each milliday
struct Window { int s[N]; int c[N]; };
struct Bid {int a,j;float w;};
struct Material {int a,j;float x,y,z;};
float multi(const Window &w,int iters,float mix,float cutoff){
    Material b[13920]; int n=1;
    b[0]={0,0,0,0,0};
    float cap=50,p[N],q[N],u[N],x[N],y[N],z[N];
    float sum=0;
    for(int j=0;j<N;j++){
        int s=w.s[j], start=j==0?0:w.c[j-1]+1000, end=w.c[j];
        if(start>=end)return -50;
        int l=index0[s][start],r=index0[s][end+1];
        float ca=0,cb=0,cc=0;
        for(int k=l;k<r;++k){
            const auto &e=v[s][k];
            b[n++]={e.a,j,e.x,e.y,e.z};
            ca+=e.x;cb+=e.y;cc+=e.z;
        }
        cap=min(cap,min(ca,min(cb,cc)));
        // Early positions favor A, late positions favor C.
        q[j]=clamp((36700.f-end)*.000058f+(mix-4)*.13f,0.f,.85f);
        p[j]=1.f+(q[j]-.15f)*.16f;sum+=p[j];
    }
    for(float &a:p)a*=N/sum;
    float d=100,first=0;
    float best[A];int win[A];
    for(int h=0;h<iters;h++){
        fill_n(best,A,0.f);fill_n(win,A,0);
        for(int j=0;j<N;j++){
            x[j]=p[j]*max(0.f,2*q[j]-1);
            z[j]=p[j]*max(0.f,1-2*q[j]);
            y[j]=p[j]-x[j]-z[j];
        }
        for(int k=1;k<n;k++){
            const Material &e=b[k];
            float val=e.x*x[e.j]+e.y*y[e.j]+e.z*z[e.j];
            if(val>best[e.a])best[e.a]=val,win[e.a]=k;
        }
        float f=0;
        for(float val:best)f+=val;
        f/=N;
        if(!h)first=f;
        d=min(f,d);
        if(.8f*d+.2f*min(cap,d)+.022f*(first-d)<cutoff)return -100;
        fill_n(x,N,0.f);fill_n(y,N,0.f);fill_n(z,N,0.f);
        for(int k:win){
            const Material &e=b[k];x[e.j]+=e.x;y[e.j]+=e.y;z[e.j]+=e.z;
        }
        float step=.042f/(1+.24f*h),amt=.28f/(1+.26f*h),tot=0;
        for(int j=0;j<N;j++){
            float a=q[j];
            float m=y[j]+max(0.f,2*a-1)*(x[j]-y[j])+max(0.f,1-2*a)*(z[j]-y[j]);
            p[j]=max(.10f,p[j]+step*(f-m));tot+=p[j];
            float diff=(x[j]-z[j]);
            // Relax the material mix more rapidly than the price level.
            q[j]=clamp(a-amt*diff,0.f,1.f);
        }
        for(float &a:p)a*=N/tot;
    }
    float spread=0;
    for(float a:p)spread+=(a-1)*(a-1);
    return .8f*d+.2f*min(cap,d)+.022f*(first-d)-.007f*spread;
}
struct Random {
    mt19937 gen;
    explicit Random(int seed):gen(seed){}
    int operator()(int b){return (uint64_t(gen())*b)>>32;}
    double u(){return (gen()+0.5)/4294967296.;}
};
// For any nonnegative station prices summing to one, sum of the highest
// weighted opportunity per asteroid bounds the common guaranteed supply.
// Projected subgradient descent tightens the dual, without building a schedule.
float bound(const Window& win,int iters,float mix){
    Bid b[13920]; int n=0;
    float cap[N]={},maxw[A]={};int prev=0;
    for(int j=0;j<N;++j){
        int s=win.s[j],end=win.c[j];
        if(end<=prev)return -50.f;
        int l=index0[s][prev],r=index0[s][end+1]; prev=end+1000;
        for(int k=l;k<r;++k){
            const auto &e=v[s][k]; float m=e.z;
            if(mix<=1) m+=mix*(e.x-e.z);
            else if(j<5){
                float alpha= j==0?.68f:j==1?.76f:j==2?.27f:j==3?.08f:.025f;
                alpha=clamp(alpha+(mix-2.f)*(j<3?.25f:.06f),0.f,1.f);
                m+=alpha*(e.x-e.z);
            }
            if(m<=0.0001f) continue;
            b[n++]={e.a,j,m}; cap[j]+=m;
            maxw[e.a]=max(maxw[e.a],m);
        }
    }
    float p[N],val=0,mn=50;
    for(float w:maxw) val+=w;
    val/=N;
    for(int j=0;j<N;j++) {mn=min(mn,cap[j]); p[j]=1;}
    // Order bids by station for fast streaming. Use only nondominated bids
    // under an intentionally wide interval of relative prices.
    int nb=0;
    for(int k=0;k<n;k++) if(b[k].w>=0.21f*maxw[b[k].a])b[nb++]=b[k];
    int who[A]; float best[A],mass[N];
    float d=val,spread=0;
    for(int h=0;h<iters;h++){
        fill_n(best,A,0.f); fill_n(who,A,0);fill_n(mass,N,0.f);
        for(int k=0;k<nb;++k){
            auto e=b[k]; float w=e.w*p[e.j];
            if(w>best[e.a]) best[e.a]=w,who[e.a]=e.j;
        }
        for(int a=0;a<A;a++)mass[who[a]]+=best[a];
        float f=0,avg=0;
        for(int j=0;j<N;j++) { f+=mass[j]; mass[j]/=p[j]; avg+=mass[j]; }
        f/=N; avg/=N;
        if(f<d)d=f;
        float step=0.036f/(1.f+.26f*h);
        float sum=0;
        for(int j=0;j<N;j++){p[j]=max(.10f,p[j]+step*(avg-mass[j]));sum+=p[j];}
        for(int j=0;j<N;j++)p[j]*=N/sum;
    }
    for(float x:p)spread+=(x-1)*(x-1);
    // Keep a weak gradient even for deficient windows.
    return .80f*d+.20f*min(mn,d)-0.011f*spread +.025f*(val-d);
}
void mutate(Window &w,Random &r,int kind){
    int i=r(N),j=(i+1+r(N-1))%N;
    if(kind<25) {
        if(kind<4){if(i>j)swap(i,j);rotate(w.s+i,w.s+i+1,w.s+j+1);}
        else if(kind<9){if(i>j)swap(i,j);reverse(w.s+i,w.s+j+1);}
        else swap(w.s[i],w.s[j]);
        if(kind<17)return;
        if(i==11)i=j;
    }else i=r(11);
    int last=i;
    if(kind>80)last=min(i+1+r(4),10);
    int lo=i==0?7000:w.c[i-1]+1900, hi=w.c[last+1]-1900;
    if(hi-lo<w.c[last]-w.c[i])return;
    int scale=(kind<39?2200:kind<60?1000:kind<80?400:900);
    int delta=(r(2)?1:-1)*(1+r(scale));
    delta=clamp(delta,lo-w.c[i],hi-w.c[last]);
    for(int k=i;k<=last;k++)w.c[k]+=delta;
    // Snap to latest available arrival to leave more room to the right.
    if(kind<81&&r(3)){
        int s=w.s[i],k=index0[s][w.c[i]+1];
        if(k>0 && v[s][k-1].t>=lo)w.c[i]=v[s][k-1].t;
    }
}
}
extern "C" void init(const double* data,int n){
    for(auto &t:v)t.clear();
    for(int i=0;i<n;++i,data+=6){
        int s=int(data[1])-1;
        v[s].push_back({int(data[2]),int(data[0])-1,float(data[3]),float(data[4]),float(data[5])});
    }
    for(int s=0;s<N;++s){
        auto &q=v[s];
        sort(q.begin(),q.end(),[](Edge a,Edge b){return a.t<b.t;});
        for(int t=0,k=0;t<=H+1;++t){
            while(k<(int)q.size() && q[k].t<t)++k;
            index0[s][t]=k;
        }
    }
}
extern "C" double anneal(int seed,int steps,int iters,double t0,double t1,double mix,int *in,int *out,int stride){
    Random r(seed);Window w={{0},{17600,23700,29600,35600,41000,46900,52200,57300,62400,67100,72100,80000}};
    if(in){
        for(int j=0;j<N;j++)w.s[j]=in[j]-1;
        copy_n(in+N,N-1,w.c);
    }else{
        iota(w.s,w.s+N,0);shuffle(w.s,w.s+N,r.gen);
    }
    float f=mix>=3?multi(w,iters,mix,-100):bound(w,iters,mix),best=f;
    Window top=w;
    double temp=t0,cool=pow(t1/t0,1./steps);
    for(int k=1;k<=steps;++k){
        Window z=w;
        mutate(z,r,r(100));
        if(r(14)==0)mutate(z,r,25+r(75));
        if(mix>=3){
            float cutoff=f+temp*log(r.u());
            float g=multi(z,iters,mix,cutoff);
            if(g>=cutoff)w=z,f=g;
        }else{
            float g=bound(z,iters,mix);
            if(g>=f || (g>f-20*temp && r.u()<exp((g-f)/temp)))w=z,f=g;
        }
        if(f>best)best=f,top=w;
        temp*=cool;
        if(k%stride==0){
            for(int j=0;j<N;j++)out[j]=top.s[j]+1;
            copy_n(top.c,N-1,out+N);
            out[23]=int(round(best*1000000));
            out+=24;top=w; best=f;
        }
    }
    return f;
}

// Refine cuts while retaining the whole order. Project to an undominated
// cut whenever possible. A later left-hand arrival earns a new choice only
// when it removes at least one right-hand opportunity.
extern "C" double fixed(int seed,int steps,int iters,double t0,double t1,double mix,int *in,int *out,int ncuts){
    Random r(seed);Window w={};
    for(int j=0;j<N;j++)w.s[j]=in[j]-1;
    copy_n(in+N,N-1,w.c);w.c[11]=H;
    auto snap=[](Window &z,int i){
        int l=z.s[i],rr=z.s[i+1], ti=z.c[i];
        int b=index0[l][ti+1]-1;
        if(b<0)return;
        int k=index0[rr][v[l][b].t+1000];
        if(k>=(int)v[rr].size())return;
        int a=index0[l][v[rr][k].t-999]-1;
        if(a>=0 && v[l][a].t<z.c[i+1]-1000 && (!i||v[l][a].t>z.c[i-1]+1000))z.c[i]=v[l][a].t;
    };
    for(int i=0;i<ncuts;i++)snap(w,i);
    float f=multi(w,iters,mix,-100),best=f;
    Window top=w;
    double temp=t0,cool=pow(t1/t0,1./steps);
    for(int k=1;k<=steps;k++,temp*=cool){
        int i=r(ncuts),end=i;
        if(r(5)==0)end=min(i+1+r(3),ncuts-1);
        int scale=i<2?4200:i<5?2300:1500;
        if(r(2))scale/=3;
        int delta=(1+r(scale))*(r(2)?1:-1);
        if(w.c[i]+delta<(i? w.c[i-1]+2000:8500)||w.c[end]+delta>w.c[end+1]-2000)continue;
        Window z=w;
        bool changed=false;
        for(int j=i;j<=end;++j){
            z.c[j]+=delta;
            snap(z,j);changed|=z.c[j]!=w.c[j];
        }
        if(!changed)continue;
        float cutoff=f+temp*log(r.u());
        float g=multi(z,iters,mix,cutoff);
        if(g>=cutoff)w=z,f=g;
        if(f>best)best=f,top=w;
    }
    for(int j=0;j<N;j++)out[j]=top.s[j]+1;
    copy_n(top.c,N-1,out+N);
    return best;
}
