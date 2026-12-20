// Block Gauss-Seidel max-sum. Each block contains a whole vertex class.
#include <vector>
#include <random>
#include <numeric>
#include <algorithm>
#include <cmath>
using namespace std;
struct Bid {float hi,lo;};
extern "C" int auction(int n,int m,const int*A,const float*prior,unsigned char*x,int seed,
 int steps,float noise,float damp,float strength,float scale,int mode,float*score){
    mt19937 gen(seed); normal_distribution<float> z;
    vector<int> idx,ids[3];
    vector<float> w,adv;
    for(int e=0;e<m;e++) if(prior[e]>-1e5f){
        for(int d=0;d<3;d++) ids[d].push_back(A[e*4+d]);
        w.push_back(A[4*e+3]+z(gen)*noise);
        adv.push_back(prior[e]);idx.push_back(e);
    }
    int k=w.size(),fixed=0,it=0;
    vector<float> p[3],bias(k),avg(k),field(k),offers(k);
    for(auto &t:p)t.resize(k);
    vector<Bid>a(n);
    int order[3]={0,1,2};
    for(;it<steps;it++){
        float f=float(it)/steps;
        float rho=strength*((mode&1)?f*f:f);
        float rate=(mode&2)?.05f:((mode&16)?.015f:.25f);
        float fade=(mode&4)?max(0.f,1.f-2*f):1.f;
        if(mode&8) shuffle(order,order+3,gen);
        for(int d:order){
            auto &u=ids[d];
            auto &dst=p[d],&p1=p[(d+1)%3],&p2=p[(d+2)%3];
            fill(a.begin(),a.end(),Bid{0,0});
            for(int j=0;j<k;j++){
                float h=offers[j]=w[j]+adv[j]*fade+bias[j]-p1[j]-p2[j];
                auto &r=a[u[j]];r.lo=max(r.lo,min(r.hi,h));r.hi=max(h,r.hi);
            }
            for(int j=0;j<k;j++){
                auto r=a[u[j]];float v=(r.hi==offers[j]?r.lo:r.hi);
                dst[j]+=damp*(v-dst[j]);
            }
        }
        int flip=0;
        for(int j=0;j<k;j++){
            float h=w[j]+adv[j]*fade+bias[j]-p[0][j]-p[1][j]-p[2][j];
            flip+=((h>0)!=(field[j]>0));field[j]=h;
            float val=mode&32?h:(h>0?1.f:0.f);
            avg[j]+=rate*(val-avg[j]);
            float reward=mode&32?(avg[j]>0?1.f:0.f):avg[j];
            float target=scale*rho*reward;
            bias[j]+=(target-bias[j])*((mode&64)?.02f:damp);
        }
        if(flip==0 && it>80 && (!(mode&4)||f>.52f)){if(++fixed==14)break;}else fixed=0;
    }
    vector<int> perm(k);iota(perm.begin(),perm.end(),0);
    sort(perm.begin(),perm.end(),[&](int a,int b){return field[a]>field[b];});
    vector<char> busy(3*n);fill(x,x+m,0);
    for(int j:perm){
        score[idx[j]]=field[j];
        int i=ids[0][j],l=n+ids[1][j],r=2*n+ids[2][j];
        if(!busy[i]&&!busy[l]&&!busy[r])x[idx[j]]=busy[i]=busy[l]=busy[r]=1;
    }
    return it;
}
