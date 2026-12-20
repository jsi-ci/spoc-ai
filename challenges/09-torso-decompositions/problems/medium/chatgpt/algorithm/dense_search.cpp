// Anneal orderings and separator sets on the dense induced subgraph only.
// The two searches share local vertex IDs with medium_core.py.
// The eight anchor vertices are frozen until both subgraphs are gone.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <random>
#include <vector>
#include <iostream>

using namespace std;
constexpr int N=370, M=362, W=6;
struct Bits{
    uint64_t a[W]{};
    void set(int i){ a[i>>6] |= 1ULL << (i&63); }
    void reset(int i){ a[i>>6] &= ~(1ULL <<(i&63)); }
    bool has(int i) const{return (a[i>>6]>>(i&63))&1;}
    Bits operator&(const Bits &b) const{ Bits c; for(int j=0;j<W;++j)c.a[j]=a[j]&b.a[j];return c; }
    void add(const Bits &b){for(int j=0;j<W;++j)a[j]|=b.a[j];}
    int count() const{int c=0; for(auto v:a)c+=__builtin_popcountll(v);return c;}
    template<class F> void each(F f) const{ for(int j=0;j<W;++j)for(auto x=a[j];x;x&=x-1)f((j<<6)+__builtin_ctzll(x));}
};
using Graph=array<Bits,N>;
using Seq=array<int,M>;
Graph graph;
Bits all,anchors;
mt19937 rng(2003);
double randu(){return rng()/4294967296.;}
int randint(int cap){return rng()%cap;}
void emit(int k, const Seq& seq, int cnt){
    cout<<k<<" "<<cnt;
    for(int i=0;i<cnt;i++)cout<<" "<<seq[i];
    cout<<"\n";
}
array<double,N+1> expmap;
struct State {Graph g; Bits live;};
State cached[M+1];
struct Score {double score;int peak,idx;};
Score evaluate(const Seq& seq, int left,int right,double limit, bool update, int stop=M){
    State state=cached[left]; int peak=0,idx=left; double score=0.;
    for(int i=left;i<right&&i<stop;i++){
        int v=seq[i];
        state.live.reset(v);
        Bits b=state.g[v]&state.live;
        int d=b.count();
        if(d>peak)peak=d,idx=i;
        score+=expmap[d];
        if(score>limit)return {score,peak,idx};
        b.each([&](int j){state.g[j].add(b);});
        if(update)cached[i+1]=state;
    }
    return {score,peak,idx};
}
Seq width_search(Seq seq, int trials, int start, bool refine=false){
    const int cycle = refine ? 110000 : 25000;
    const double beta = refine ? .44 : .8;
    const double temp0 = refine ? .17 : .38;
    const double cool = refine ? -4. : -5.;
    Seq annealed = seq;
    cached[0]={graph,all};
    for(int i=0;i<=N;i++)expmap[i]=exp(beta*i);
    auto cur=evaluate(seq,0,M,1e200,true);
    int best=cur.peak;
    emit(best,seq,M);
    double bestscore=cur.score;
    Seq elite=seq;
    for(int i=0;i<trials;i++){
        if(i%cycle==cycle-1){
            seq=elite;
            cur=evaluate(seq,0,M,1e200,true);
        }
        double frac=double(i%cycle)/cycle;
        double temp=temp0*exp(cool*frac);
        int right=min(M-1,cur.idx+35);
        int x=start+randint(right-start+1),y=start+randint(M-start);
        if(randu()<.25)x=max(start,cur.idx-randint(15));
        if(randu()<.25)y=start+randint(right-start+1);
        if(x==y)continue;
        int l=min(x,y),r=max(x,y)+1;
        Seq candidate=seq;
        if(randu()<.35)swap(candidate[x],candidate[y]);
        else if(y>x) rotate(candidate.begin()+x,candidate.begin()+x+1,candidate.begin()+y+1);
        else rotate(candidate.begin()+y,candidate.begin()+x,candidate.begin()+x+1);
        // A prefix determines all fill edges. Recompute just the changed interval.
        double old=evaluate(seq,l,r,1e200,false).score;
        double allowance=old - log(randu()+1e-20)*temp*cur.score;
        auto moved=evaluate(candidate,l,r,allowance,false);
        if(moved.score<=allowance){
            seq=candidate;
            evaluate(seq,l,r,1e200,true);
            cur.score+=moved.score-old;
            // Do a full refresh on changes to the peak.
            if((l<=cur.idx&&cur.idx<r)||cur.peak<=moved.peak||i%1000==0){
                cur=evaluate(seq,0,M,1e200,false);
            }
            if(cur.score<bestscore){
                elite=seq;bestscore=cur.score;
                if(cur.peak<best){
                    best=cur.peak;
                    annealed=seq;
                    emit(best,seq,M);
                    cerr<<i<<" "<<best<<"\n";
                }
            }
        }
    }
    return annealed;
}
struct Fringe {
    Seq seq;
    array<int,N> counts{};
    int covered=0;
    int delta(int v, int inc) {
        int d=0;
        graph[v].each([&](int u){
            d+=inc>0 ? counts[u]==0 : counts[u]==1;
            counts[u]+=inc;
        });
        covered+=inc*d;
        return inc*d;
    }
    void init(){
        covered=anchors.count();
        anchors.each([&](int x){counts[x]=1;});
    }
};
array<int,M+1> bestk;
array<Seq,M+1> bestseq;
void record(const Fringe &x, int b, int low){
    // Greedy minimum degree only inside the protected fringe.
    if(low>=bestk[b])return;
    State st{graph,all};
    Seq seq=x.seq;
    int k=low;
    for(int i=0;i<b;i++){
        int pick=i,min_degree=N;
        for(int j=i;j<b;j++){
            int u=seq[j];
            int deg=(st.g[u]&st.live).count()-1;
            if(deg<min_degree)pick=j,min_degree=deg;
        }
        k=max(k,min_degree);
        if(k>=bestk[b])return;
        swap(seq[pick],seq[i]);
        int v=seq[i];
        st.live.reset(v);
        Bits nbr=st.g[v]&st.live;
        nbr.each([&](int j){st.g[j].add(nbr);});
    }
    bestk[b]=k;
    bestseq[b]=seq;
}
void fringe_search(Seq start,int rounds,int steps){
    bestk.fill(N);
    for(int generation=0;generation<rounds;generation++){
        Fringe cur;cur.init();
        cur.seq=start;
        int direction = generation%2==0?1:-1;
        int b=direction==1?0:221;
        for(int i=0;i<b;i++)cur.delta(cur.seq[i],1);
        while(true){
            if(direction==1 && b==220)break;
            if(direction==-1 && b==1)break;
            if(direction==1){
                int pick=b,mc=N;
                for(int j=b;j<M;j++){
                    int v=cur.seq[j],cnt=0;
                    graph[v].each([&](int u){cnt+=!cur.counts[u];});
                    if(cnt<mc)mc=cnt,pick=j;
                }
                swap(cur.seq[pick],cur.seq[b]);
                cur.delta(cur.seq[b++],1);
            }else{
                int pick=0,mc=-1;
                for(int j=0;j<b;j++){
                    int v=cur.seq[j],cnt=0;
                    graph[v].each([&](int u){cnt+=cur.counts[u]==1;});
                    if(cnt>mc)mc=cnt,pick=j;
                }
                swap(cur.seq[pick],cur.seq[--b]);
                cur.delta(cur.seq[b],-1);
            }
            Fringe saved=cur;
            double temp0=(generation%3==0?5.0:generation%3==1?2.0:0.6);
            int budget=steps*(b%5==0?3:1);
            for(int step=0;step<budget;step++){
                int x=randint(b),y=b+randint(M-b);
                int old=cur.covered;
                int u=cur.seq[x],v=cur.seq[y];
                cur.delta(u,-1);
                cur.delta(v,1);
                int change=cur.covered-old;
                double T=temp0*(1.-double(step)/budget);
                if(change<=0 || randu()<exp(-change/T)){
                    swap(cur.seq[x],cur.seq[y]);
                    if(cur.covered<=saved.covered)saved=cur;
                }else{cur.delta(v,-1);cur.delta(u,1);}
            }
            cur=saved;
            record(cur,b,cur.covered-b-1);
        }
        start=cur.seq;
    }
    int last=N;
    for(int i=M;i>=1;i--){
        if(bestk[i]<last && bestk[i]<=125){
            emit(bestk[i],bestseq[i],i);
            last=bestk[i];
        }
    }
}

int main(int argc,char **argv){
    for(int i=0;i<N;i++){
        all.set(i);
        string r;cin>>r;
        for(int j=0;j<N;++j)if(r[j]=='1')graph[i].set(j);
    }
    anchors=all;
    Seq seq;
    for(int &v:seq){cin>>v;anchors.reset(v);}
    if(atoi(argv[1])){
        auto elite=width_search(seq,atoi(argv[1]),atoi(argv[2]));
        if(argc>5){rng.seed(12179); width_search(elite,atoi(argv[5]),34,true);}
    }
    if(argc>3){rng.seed(2003);fringe_search(seq,atoi(argv[3]),atoi(argv[4]));}
}
