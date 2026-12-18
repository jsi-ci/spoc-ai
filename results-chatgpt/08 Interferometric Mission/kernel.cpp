// Fast primitives for Python's evolutionary search. No Python extension ABI required.
#include <cstdint>
#include <cmath>
#include <algorithm>
#include <vector>
#include <array>
#include <cstring>
using namespace std;
using byte_t=uint8_t;
constexpr int G=21, S=G*G, V=S*G, R=41, D=R*R, MID=D/2;
struct Gen {
    uint64_t x;
    uint32_t operator()(){x^=x<<13; x^=x>>7; x^=x<<17; return x>>16;}
    float uniform(){return ((*this)()>>8)*(1.f/(1<<24));}
};
struct Plane {
    int nh,sites[40];
    byte_t freq[D], seen[S], holes[D];
    int make(const byte_t *p, int a,int b,int omit) {
        memset(freq,0,D); memset(seen,0,S);
        int score=0; nh=0;
        for(int i=0;i<40;i++) if(i!=omit){
            int x=p[9*i+a], y=p[9*i+b];
            if(x==21) continue;
            if(seen[G*x+y]++) continue;
            int id=x*R+y;
            for(int j=0;j<nh;j++){
                int k=id-sites[j];
                score+=freq[MID+k]++==0;
                freq[MID-k]++;
            }
            sites[nh++]=id;
        }
        return score;
    }
    void marginal(byte_t *gain) {
        // For each cell, count missing baselines to the pinned points.
        for(int i=0;i<D;i++) holes[i]=freq[i]==0;
        holes[MID]=0;
        memset(gain,0,S);
        for(int j=0;j<nh;j++){
            auto base=holes+MID-sites[j];
            for(int x=0;x<G;x++)
                for(int y=0;y<G;y++) gain[x*G+y]+=base[x*R+y];
        }
        // Opposite displacements coincide at a midpoint.
        for(int j=0;j<nh;j++) for(int k=0;k<j;k++){
            int h=sites[j]+sites[k];
            if((h&1)==0 && (h%R%2)==0 && holes[MID+(sites[j]-sites[k])/2])
                gain[(h/R/2)*G+h%R/2]--;
        }
    }
};
static int dim[3][2]={{0,1},{0,2},{1,2}};
extern "C" void counts(const byte_t *p, int *out){
    Plane plane;
    for(int t=0;t<3;t++) for(int d=0;d<3;d++)
        out[t*3+d]=plane.make(p+3*t,dim[d][0],dim[d][1],-1);
}
struct Entry {
    float val;
    int id;
    bool operator<(const Entry &b)const {return val>b.val;}
};
struct Bank {
    double hi[V*3][40],lo[V*3][40];
    vector<int> allowed[3];
    int K;
    static constexpr int words=(V+63)/64;
    uint64_t compatible[V][words];
    bool project;
    bool pair_ok(int b, int c)const{
        return compatible[b][c/64]>>(c%64)&1;
    }
    void init(const double* mat,int k,const byte_t *possible){
        K=k;
        for(int t=0;t<3;t++) for(int id=0;id<V;id++) if(possible[t*V+id]){
            allowed[t].push_back(id);
            int i=t*V+id;
            for(int f=0;f<K;f++){
                double a=0,b=0;
                for(int u=0;u<3;u++){
                    int j=id/(u==0 ? S:u==1 ? G:1)%G;
                    double l=(j==0 ? -1. : (j-10)/10.5)+1.e-5;
                    double h=(j==20 ? 1. : (j-9)/10.5)-1.e-5;
                    double m=mat[9*f+3*t+u];
                    a+=min(l*m,h*m); b+=max(l*m,h*m);
                }
                lo[i][f]=a; hi[i][f]=b;
            }
        }
        project=K>10;
        if(!project)return;
        // Project the whole epoch-zero cube away. A pair passing this
        // necessary test can be searched further in the epoch-zero list.
        memset(compatible,0,sizeof compatible);
        double width[40]={};
        for(int f=0;f<K;f++)
            for(int j=0;j<3;j++) width[f]+=abs(mat[9*f+j])*.99999;
        for(int b:allowed[1]) for(int c:allowed[2]){
            bool ok=true;
            for(int f=0;f<K;f++){
                if(lo[b+V][f]+lo[c+2*V][f]>=width[f] ||
                   hi[b+V][f]+hi[c+2*V][f]<=-width[f]){ok=false;break;}
            }
            if(ok)compatible[b][c/64] |= 1ULL<<(c%64);
        }
    }
    bool ok(int a,int b,int c)const{
        for(int k=0;k<K;k++) {
            if(lo[a][k]+lo[b+V][k]+lo[c+2*V][k]>-1e-12 ||
               hi[a][k]+hi[b+V][k]+hi[c+2*V][k]<1e-12) return false;
        }
        return true;
    }
} bank;
extern "C" void init(const double *mat,int k,const byte_t *possible){
    for(auto &v:bank.allowed) v.clear();
    bank.init(mat,k,possible);
}
static Entry opts[3][V];
// Each component of the merit function belongs to a single observation.
// Join three shortlists under geometric constraints. Only the resulting
// replacement is constructed and evaluated as a new constellation.
extern "C" int propose(const byte_t *p,int omit,const double *w,double smooth,
                       float noise,int disallow,int limit,uint64_t seed,byte_t *result){
    Gen gen{seed};
    Plane plane;
    int rem[3]={},old[3]={};
    byte_t g[3][3][S];
    for(int t=0;t<3;t++){
        const byte_t* r=p+9*omit+t*3;
        old[t]=r[0]*S+r[1]*G+r[2];
        for(int d=0;d<3;d++){
            rem[t]+=plane.make(p+3*t,dim[d][0],dim[d][1],omit);
            plane.marginal(g[t][d]);
        }
    }
    bool escape=p[9*omit+6]==21;
    double mu=(rem[0]+rem[1]+rem[2])/3.;
    int len[3]={};
    for(int t=0;t<(escape ? 2:3);t++){
        float val[119];
        for(int i=0;i<119;i++){
            double dev=rem[t]+i-mu-56;
            double z=std::min(std::abs(dev),23.);
            val[i]=w[t]*i - smooth*z*(2*std::abs(dev)-z);
        }
        Entry* o=opts[t]; int n=0;
        if(escape){
            float top=-1e30f;int found=-1;
            for(int id=0;id<V;id++){
                if((disallow>>t&1) && id==old[t])continue;
                int x=id/S,y=id/G%G,z=id%G;
                int v=g[t][0][x*G+y]+g[t][1][x*G+z]+g[t][2][y*G+z];
                float a=val[v]+noise*gen.uniform();
                if(a>top) {top=a;found=id;}
            }
            result[t*3]=found/S;result[t*3+1]=found/G%G;result[t*3+2]=found%G;
            continue;
        }
        for(int id:bank.allowed[t]){
            if((disallow>>t&1) && id==old[t])continue;
            int x=id/S,y=id/G%G,z=id%G;
            int v=g[t][0][x*G+y]+g[t][1][x*G+z]+g[t][2][y*G+z];
            o[n++]={val[v]+noise*gen.uniform(),id};
        }
        if(bank.project && t==0){
            // Bucket sorting the initial epoch would also work here.
            // Keep the entire list so later observations can dictate the motion.
            sort(o,o+n);
            len[t]=n;
            continue;
        }
        if(n>limit) {
            nth_element(o,o+limit,o+n);
            n=limit;
        }
        sort(o,o+n);
        len[t]=n;
    }
    if(escape){
        result[6]=result[7]=result[8]=21;
        return memcmp(result,p+omit*9,6)!=0;
    }
    float incumbent=-1.e30f;
    int picked[3]={-1,-1,-1};
    for(int i=0;i<len[1];i++){
        auto [bval,b]=opts[1][i];
        if(bval+opts[2][0].val+opts[0][0].val<=incumbent)break;
        for(int j=0;j<len[2];j++){
            auto [cval,c]=opts[2][j];
            float bc=bval+cval;
            if(bc+opts[0][0].val<=incumbent) break;
            if(bank.project && !bank.pair_ok(b,c))continue;
            for(int k=0;k<len[0];k++){
                auto [aval,a]=opts[0][k];
                if(bc+aval<=incumbent) break;
                if(a==old[0] && b==old[1] && c==old[2])continue;
                if(bank.ok(a,b,c)){
                    incumbent=bc+aval;
                    picked[0]=a;picked[1]=b;picked[2]=c;
                    break;
                }
            }
        }
    }
    if(picked[0]<0)return 0;
    for(int t=0;t<3;t++){
        result[3*t]=picked[t]/S;
        result[3*t+1]=picked[t]/G%G;
        result[3*t+2]=picked[t]%G;
    }
    return 1;
}
