// Softened max-sum variant. Approximate the log-sum-exp near two tied bids
// by locally smoothing the maximum of the strongest two alternatives.
// As temperature drops, the update becomes ordinary max-sum.
#include <algorithm>
#include <random>
#include <vector>
#include <numeric>
using namespace std;
struct Edge {int v[3]; float w;};
struct Prices {float p[3];};
struct Auction {float hi, second, third;};
extern "C" int auction(int n, int m, int const* A, float const *prior, unsigned char *x, int seed,
                    int rounds, float noise, float inertia, float strength, float scale, int mode, float *scores) {
 mt19937 gen(seed); normal_distribution<float> z;
 vector<Edge> e; vector<int> idx;
 for(int i=0;i<m;i++) if(prior[i]>-1e5f) {
   e.push_back(Edge{{A[4*i],n+A[4*i+1],2*n+A[4*i+2]},A[4*i+3]+noise*z(gen)+prior[i]});
   idx.push_back(i);
 }
 int k=e.size();
 vector<float> bias(k), margin(k), avg(k);
 vector<Prices> msgs(k),bid(k);
 vector<Auction> a(3*n);
 int stable=0,it=0;
 for(;it<rounds;it++) {
    int flip=0;
    float t=float(it)/rounds, b=t*strength;
    if (mode&8) b*=t;
    float tau=(mode>>8)*max(0.f,1.f-t/.68f);
    float radius=2.77f*tau, factor=.25f/max(radius,1e-8f);
    fill(a.begin(),a.end(),Auction{0,-1e8f,-1e8f});
    for(int i=0;i<k;i++) {
       auto &p=msgs[i].p;
       float h=e[i].w+bias[i]-(p[0]+p[1]+p[2]);
       for(int j=0;j<3;j++) {
         float v=bid[i].p[j]=h+p[j]; auto &u=a[e[i].v[j]];
         float left=min(v,u.hi); u.hi=max(u.hi,v);
         u.third=max(u.third,min(left,u.second)); u.second=max(u.second,left);
       }
    }
    for(int i=0;i<k;i++) {
       auto &p=msgs[i].p;
       for(int j=0;j<3;j++) {
         auto &u=a[e[i].v[j]];
         float v=bid[i].p[j];
         float q=(v==u.hi?u.second:u.hi);
         float q2=(v>=u.second?u.third:u.second);
         float r=max(0.f,radius-(q-q2));
         p[j]+=inertia*(q+r*r*factor-p[j]);
       }
       float h=e[i].w+bias[i]-(p[0]+p[1]+p[2]);
       flip+=((h>0)!=(margin[i]>0)); margin[i]=h;
       avg[i]+=(h-avg[i])*.1f;
       float s=(mode&1)?avg[i]:h;
       float q=(mode&2)?(s>0?scale:0):min(scale,max(-scale,s));
       if(mode&4) q=max(0.f,q);
       bias[i]+=((mode&16)?.04f:inertia)*(b*q-bias[i]);
    }
    if(flip==0 && t>.61f) {if(++stable>10) break;} else stable=0;
 }
 vector<int> order(k); iota(order.begin(),order.end(),0);
 for(int i=0;i<k;i++) scores[idx[i]]=margin[i];
 sort(order.begin(),order.end(),[&](int i,int j){return margin[i]>margin[j];});
 vector<bool> used(3*n);
 fill(x,x+m,0);
 for(int i : order) {
    auto v=e[i].v;
    if(used[v[0]] || used[v[1]] || used[v[2]]) continue;
    used[v[0]]=used[v[1]]=used[v[2]]=true; x[idx[i]]=1;
 }
 return it;
}
