// Alternating hyperedge exchange kernel. Only differences in weight are used.
// Edge vertices are supplied as zero-based indices per partition.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
#include <random>

namespace {
struct Edge { int v[3],w; };
struct Walk {
    int m, nv;
    const unsigned char *initial;
    std::vector<Edge> e;
    std::vector<int> head, incident, owner;
    std::vector<unsigned char> in;
    std::vector<float> p;
    std::mt19937 rng;
    int64_t left;
    int fuel, maxdepth, cut, tol, threshold;
    int boundary[600], prev[600], rem[180], add[85];
    int numadd,numrem;

    Walk(int n, int m, const int *data, unsigned char *x, int seed):
        m(m),nv(3*n),initial(x),e(m),head(nv+1),incident(3*m),owner(nv,-1),in(x,x+m),p(nv),rng(seed) {
        for(int i=0;i<m;i++) {
            e[i].w=data[4*i+3];
            for(int j=0;j<3;j++) {
                int s=e[i].v[j]=j*n+data[4*i+j];
                head[s+1]++;
                if(in[i]) { owner[s]=i; p[s]=e[i].w/3.f; }
            }
        }
        for(int k=0;k<nv;k++) head[k+1]+=head[k];
        auto next=head;
        for(int i=0;i<m;i++) for(int s:e[i].v) incident[next[s]++]=i;
    }

    float rc(int i) const {
        auto &a=e[i];
        return a.w-p[a.v[0]]-p[a.v[1]]-p[a.v[2]];
    }

    // Redistribute each occupied edge's weight to its three endpoints.
    // The target price is the strongest competing bid conditional on the
    // other two prices. Project onto the fixed sum, nonnegative simplex.
    void price(int i) {
        float b[3]={};
        auto &a=e[i];
        for(int j=0;j<3;j++) {
            int v=a.v[j];
            for(int k=head[v]; k<head[v+1]; k++) {
                int f=incident[k];
                if(f!=i) b[j]=std::max(b[j],rc(f)+p[v]);
            }
        }
        float t=(b[0]+b[1]+b[2]-a.w)/3.f;
        float lo=std::min({b[0],b[1],b[2]}), hi=std::max({b[0],b[1],b[2]});
        if(t>lo) t=std::max((b[0]+b[1]+b[2]-lo-a.w)*0.5f,hi-a.w);
        for(int j=0;j<3;j++) p[a.v[j]]=std::max(0.f,b[j]-t);
    }

    // Each pending vertex appears on the boundary at most once.
    inline void push(int &len,int f,int u,int v,int &idx) {
        int base=idx;
        for(int s:e[f].v) {
            owner[s]=-1;
            if(s!=u && s!=v) { boundary[idx]=s; prev[idx]=len; len=idx++; }
        }
        if(idx==base+2 && p[boundary[base]]>p[boundary[base+1]])
            std::swap(boundary[base],boundary[base+1]);
    }
    inline void restore(int f) {for(int s:e[f].v) owner[s]=f;}

    // boundary[len] may be consumed, or frozen unused. A hyperedge
    // consuming it can eject up to two additional selected hyperedges.
    bool dfs(int depth,int nr,int len,int gain,float potential) {
        if(--fuel<0 || depth>=maxdepth) return false;
        while(len && owner[boundary[len]]!=-1) len=prev[len];
        if(!len) return false;
        int s=boundary[len]; len=prev[len];
        int begin=head[s], end=head[s+1];
        // Nonpositive-price vertices need not be covered. Let the search
        // close the remaining expensive vertices first on some traversals.
        bool early=p[s]<30 && len>0 && (rng()&1);
        if(early) {
            owner[s]=-2;
            if(dfs(depth,nr,len,gain,potential-p[s])) return true;
            owner[s]=-1;
            if(fuel<=0) return false;
        }
        for(int k=begin;k<end;k++) {
            int j=incident[k];
            if(in[j]) continue;
            const auto &a=e[j];
            int u=a.v[0]==s?a.v[1]:a.v[0];
            int v=a.v[2]==s?a.v[1]:a.v[2];
            int f=owner[u],g=owner[v];
            if(f< -1 || g< -1) continue;
            int localgain=gain+a.w-(f>=0?e[f].w:0)-(g>=0 && g!=f?e[g].w:0);
            float r=rc(j), next=potential+r;
            if(localgain<=threshold && (localgain< -cut || next< -tol || r< -tol*1.35f)) continue;
            add[depth]=j;
            int nb=nr;
            if(f>=0) rem[nb++]=f;
            if(g>=0 && g!=f) rem[nb++]=g;
            if(localgain>threshold) {numadd=depth+1; numrem=nb; return true;}
            // Persistent frontier lists share the unmodified suffix. Each
            // addition needs at most four slots for newly freed vertices.
            int newlen=len, idx=4+depth*4;
            for(int i=nr;i<nb;i++) push(newlen,rem[i],u,v,idx);
            owner[s]=owner[u]=owner[v]=-2;
            if(dfs(depth+1,nb,newlen,localgain,next)) return true;
            owner[s]=owner[u]=owner[v]=-1;
            for(int i=nr;i<nb;i++) restore(rem[i]);
            if(fuel<=0) return false;
        }
        if(!early && potential-p[s]>=-tol) {
            owner[s]=-2;
            if(dfs(depth,nr,len,gain,potential-p[s])) return true;
            owner[s]=-1;
        }
        return false;
    }

    int apply() {
        int delta=0;
        for(int i=0;i<numrem;i++) {
            int f=rem[i]; in[f]=0; delta-=e[f].w;
            for(int v:e[f].v) owner[v]=-1;
        }
        for(int i=0;i<numadd;i++) {
            int f=add[i]; in[f]=1; delta+=e[f].w;
            restore(f);
        }
        for(int i=0;i<numrem;i++) for(int s:e[rem[i]].v) if(owner[s]<0) p[s]=0;
        for(int i=0;i<numadd;i++) price(add[i]);
        return delta;
    }

    void run(unsigned char *best,int budget,int mode) {
        left=1000LL*budget;
        int gap=0, round=0;
        std::vector<int> roots;
        std::vector<float> order(m);
        // Fill holes in nonmaximal input matchings.
        for(int i=0;i<m;i++) {
            auto &a=e[i];
            if(owner[a.v[0]]==-1 && owner[a.v[1]]==-1 && owner[a.v[2]]==-1 && a.w>0) {
                in[i]=1; restore(i); price(i);
            }
        }
        std::copy(in.begin(),in.end(),best);
        while(left>0) {
            roots.clear();
            for(int j=0;j<m;j++) if(in[j]) roots.push_back(j);
            if(roots.empty()) return;
            for(int s=0;s<(round?2:10);s++) {
                std::shuffle(roots.begin(),roots.end(),rng);
                for(int f:roots) price(f);
            }
            float phase=float(left)/(1000.f*budget);
            int noise=round?(150+(rng()%450)):100;
            for(int i=0;i<m;i++) order[i]=rc(i)+(int(rng()%noise));
            for(int v=0;v<nv;v++)
                std::sort(incident.begin()+head[v],incident.begin()+head[v+1],
                    [&](int a,int b){return order[a]>order[b];});
            int base=round?std::min(5000,50<<(std::min(6,round/3))):16;
            maxdepth=round?60:14;
            for(int root:roots) {
                if(!in[root]) continue;
                int cap=std::min<int64_t>(base,left);
                fuel=cap;
                threshold=0;
                if(mode%3 && phase>0.15f) {
                    float temp=(mode%3==1?110.f:300.f)*(phase-0.15f);
                    threshold=int(temp*std::log((1+rng()%10000)/10000.f));
                }
                cut=round?13000+rng()%16000:15000;
                tol=round?300+rng()%1800:1250;
                int len=0;
                rem[0]=root;
                int idx=1; push(len,root,-1,-1,idx);
                int pos=1+rng()%3;
                std::swap(boundary[3],boundary[pos]);
                if(dfs(0,1,len,-e[root].w,0.f)) {
                    gap+=apply();
                    if(gap>0) {std::copy(in.begin(),in.end(),best); gap=0;}
                } else restore(root);
                left-=cap-fuel;
                if(left<=0) break;
            }
            ++round;
        }
    }
};
}
extern "C" void improve(int n,int m,const int *edges,unsigned char *x,int seed,int budget,int mode) {
    Walk(n,m,edges,x,seed).run(x,budget,mode);
}
