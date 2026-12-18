#include <bits/stdc++.h>
using namespace std;
constexpr int N=340,S=12,H=80000;
struct E{int a,t;float x,y,z;};
vector<E> db[S];
int index0[S][H+2];
struct Window{array<int,S> ids,ends;bool operator<(const Window&o)const{return ids<o.ids||(ids==o.ids&&ends<o.ends);}};
mt19937 rng;
int ri(int n){return (uint64_t(rng())*n)>>32;}
struct Price{
    float p[S],q[S],h[S]={};
    Price(){fill_n(p,S,1.f);fill_n(q,S,.02f);q[0]=.6f;q[1]=.5f;q[2]=.3f;q[3]=.25f;}
};
struct Node{Window w;Price u;float f;bool operator<(const Node&o)const{return f>o.f;}};
struct Bid{int a,j;float z,d,g;};
float proxy(Window &w,Price &u,int iters,float cutoff){
    Bid b[2700]; int n=1;b[0]={0,0,0.f,0.f};
    float cap=50.f;
    for(int j=0;j<S;j++){
        int id=w.ids[j],lo=j?w.ends[j-1]+1000:0,hi=w.ends[j];
        if(lo>hi)return -1.f;
        float x=0,z=0;
        for(int i=index0[id][lo];i<index0[id][hi+1];i++){
            auto &e=db[id][i]; x+=e.x;z+=e.z;
            b[n++]={e.a,j,e.z,e.x-e.z,e.y-.5f*(e.z+e.x)};
        }
        cap=min(cap,min(x,z));
        if(cap<cutoff)return -1.f;
    }
    Price price=u;
    float best=1e5f;
    for(int h=0;h<iters;++h){
        float mv[N]={},cz[S]={},cd[S]={},cg[S]={};
        int who[N]={};
        for(int i=1;i<n;i++){
            auto &e=b[i]; float v=price.p[e.j]*e.z+price.q[e.j]*e.d+price.h[e.j]*e.g;
            if(v>mv[e.a])mv[e.a]=v,who[e.a]=i;
        }
        for(int a=0;a<N;a++){auto &e=b[who[a]]; cz[e.j]+=e.z;cd[e.j]+=e.d;cg[e.j]+=e.g;}
        float val=0;
        for(int j=0;j<S;j++)val+=price.p[j]*cz[j]+price.q[j]*cd[j]+price.h[j]*cg[j];
        val/=S;
        if(val<cutoff)return -1.f;
        if(val<best)best=val,u=price;
        float step=.022f/(1+.17f*h),step2=step*11.f;
        float sum=0;
        for(int j=0;j<S;j++){
            float z=cz[j],d=cd[j],g=cg[j];
            if(g<0){
                if(price.q[j]<=price.p[j]*.5f)d+=2*g;
                else d-=2*g,z+=2*g;
            }
            float q=price.q[j]-step2*d;
            float p=price.p[j]-step*(z-val+min(0.f,(price.p[j]-q)/step2));
            p=max(.03f,p);
            sum+=p;
            price.q[j]=clamp(q,0.f,p);price.p[j]=p;
            price.h[j]=clamp(price.h[j]-step2*6*cg[j],0.f,2*min(price.q[j],p-price.q[j]));
        }
        for(int j=0;j<S;j++)price.p[j]*=S/sum,price.q[j]*=S/sum,price.h[j]*=S/sum;
    }
    return min(best,cap);
}
void display(Node &q){
    for(auto x:q.w.ids)cout<<x+1<<" ";
    for(int k=0;k<11;k++)cout<<q.w.ends[k]<<" ";
    cout<<fixed<<setprecision(7)<<q.f<<endl;
}
void canon(Window &w){
    // Shift each cut left to the last arrival, then right if that extends
    // opportunities without loss to the next station.
    for(int j=10;j>=0;--j){
        int i=w.ids[j],n=w.ids[j+1],&t=w.ends[j];
        int b=index0[i][t+1]-1;
        if(b<0)continue;
        int next=index0[n][db[i][b].t+1000];
        if(next>=(int)db[n].size())continue;
        t=db[i][index0[i][db[n][next].t-999]-1].t;
    }
}
float different(Window &a,Window &b){
    float d=0;
    for(int j=0;j<S;j++)d+=int(a.ids[j]!=b.ids[j])+min(1.f,.0016f*abs(a.ends[j]-b.ends[j]));
    return d;
}
int main(int argc,char**argv){
    int s; E e;
    ifstream in(argv[1]);
    while(in>>e.a>>s>>e.t>>e.x>>e.y>>e.z) db[s].push_back(e);
    for(int j=0;j<S;j++){
        auto &d=db[j]; sort(d.begin(),d.end(),[](auto &x,auto &y){return x.t<y.t;});
        for(int t=0,k=0;t<H+2;t++){while(k<(int)d.size()&&d[k].t<t)++k;index0[j][t]=k;}
    }
    int seed=atoi(argv[2]),keep=atoi(argv[3]),steps=atoi(argv[4]);rng.seed(seed);
    vector<Node> v;
    Node a;
    while(cin>>a.w.ids[0]){
        for(int j=1;j<S;j++)cin>>a.w.ids[j];
        for(auto &x:a.w.ids)--x;
        for(int j=0;j<11;j++)cin>>a.w.ends[j];
        cin>>a.f;
        a.w.ends[11]=H;
        a.u=Price();a.f=proxy(a.w,a.u,60,-100);v.push_back(a);
        if(steps==0)display(a);
    }
    if(steps==0||v.empty())return 0;
    sort(v.begin(),v.end());
    vector<Node> seeds=v;
    double start=atof(argv[5]);int nrounds=atoi(argv[6]);
    int index=atoi(argv[7]),ncores=atoi(argv[8]);
    vector<array<int,4>> tails;
    for(int a=0;a<12;a++)for(int b=0;b<12;b++)if(a!=b)for(int c=0;c<12;c++)if(c!=a&&c!=b)for(int d=0;d<12;d++)if(d!=a&&d!=b&&d!=c)tails.push_back({a,b,c,d});
    shuffle(tails.begin(),tails.end(),rng);
    for(int r=index;r<(int)tails.size();r+=ncores){
        int free=8;
        Node q;
        auto tail=tails[r];
        auto fix=[&](Window &w){
            for(int j=8;j<12;j++){
                int k=find(w.ids.begin(),w.ids.end(),tail[j-8])-w.ids.begin();
                swap(w.ids[j],w.ids[k]);
            }
        };
        q.f=-1;
        for(int z=0;z<12;z++){
            Node p=seeds[ri(seeds.size())];fix(p.w);
            p.f=proxy(p.w,p.u,4,q.f);
            if(p.f>q.f)q=p;
        }
        float T=.102f;
                Node top=q; top.f=-100;
        float rate=pow(.001f/T,1.f/steps);
        int itr=keep+ri(4);
        for(int i=0;i<steps;i++,T*=rate){
            Node z=q;
            auto &w=z.w;
            int k=ri(120),j=ri(11),l=j;
            if(k>=100&&free==12){
                int a=ri(12),b=(a+1+ri(11))%12;if(a>b)swap(a,b);
                if(k>=112){
                    int shift=(ri(2)?1:-1)*(ri(3)+1);
                    for(int i=a;i<=b;i++){
                        if(ri(5)==0)continue;
                        int target=(q.w.ids[i]+shift+12)%12,h=find(w.ids.begin(),w.ids.end(),target)-w.ids.begin();
                        swap(w.ids[i],w.ids[h]);
                    }
                } else swap(w.ids[a],w.ids[b]);
                auto orig=w.ends;
                for(int i=0;i<12;i++){
                    int d=(q.w.ids[i]-w.ids[i]+18)%12-6;
                    if(!d)continue;
                    int delta=d*(550+ri(500));
                    if(i>=1&&w.ends[i-1]==orig[i-1]&&ri(5))w.ends[i-1]+=delta;
                    if(i<11&&ri(5))w.ends[i]+=delta;
                }
                bool valid=w.ends[0]>=7000;
                for(int i=1;i<12;i++)if(w.ends[i]<w.ends[i-1]+1600)valid=false;
                if(!valid)continue;
                k=0;
            }else
            if(k<30){
                int a=ri(free),b=(a+1+ri(free-1))%free;if(a>b)swap(a,b);
                if(k<4) reverse(w.ids.begin()+a,w.ids.begin()+b+1);
                else if(k<9)rotate(w.ids.begin()+a,w.ids.begin()+a+1,w.ids.begin()+b+1);
                else if(k<11){
                    int c=ri(free);swap(w.ids[c],w.ids[b]);swap(w.ids[a],w.ids[b]);
                }else swap(w.ids[a],w.ids[b]);
                j=ri(2)?a:min(b,10);l=j;
            }
            if(k>=17){
                if(k>=78)l=min(j+1+ri(6),10);
                int mag=ri(5);
                int size=mag<1?2400:mag<3?1100:mag<4?600:200;
                if(j<3)size*=2;
                int low=(j?w.ends[j-1]+1600:7000)-w.ends[j],high=w.ends[l+1]-1600-w.ends[l];
                if(low>high)continue;
                int delta=clamp(ri(2*size+1)-size,low,high);
                for(int h=j;h<=l;h++)w.ends[h]+=delta;
            }
            if(ri(3)==0)canon(w);
            if(w.ids==q.w.ids&&w.ends==q.w.ends)continue;
            float threshold=q.f+T*logf((rng()+1.)/4294967297.);
            z.f=proxy(w,z.u,itr,threshold);
            if(z.f>=threshold){
                q=z;
                if(q.f>top.f-.002f || i%120==0)q.f=proxy(q.w,q.u,48,-100);
                if(q.f>top.f)top=q;
            }
        }
        if(top.f>8.95f)display(top);
        if(r%400==index)cerr<<r<<" sec="<<(double)clock()/CLOCKS_PER_SEC<<"\n";
    }
}
