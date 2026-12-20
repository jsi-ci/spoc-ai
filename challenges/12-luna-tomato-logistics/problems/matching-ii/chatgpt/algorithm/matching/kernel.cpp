// Max-sum cavity fields for weighted 3-partite matchings.
#include <algorithm>
#include <random>
#include <array>
#include <vector>
#include <cmath>
#include <numeric>
using namespace std;
struct Edge { int v[3]; float w; };
struct Prices {float p[3];};
struct Auction {float hi, second; int id;};
extern "C" int auction(int n, int m, int const* A, float const *prior, unsigned char *x, int seed,
                       int rounds, float noise, float inertia, float strength, float scale, int mode, float *scores) {
 mt19937 gen(seed); normal_distribution<float> z;
 vector<Edge> e; vector<int> idx;
 for(int i=0;i<m;i++) if(prior[i]>-1e5f) {
   e.push_back(Edge{{A[4*i],n+A[4*i+1],2*n+A[4*i+2]},A[4*i+3]+noise*z(gen)+prior[i]});
   idx.push_back(i);
 }
 int k=e.size();
 vector<float> bias(k), margin(k), avg(k), fading(k);
 if(mode&32) for(int i=0;i<k;i++) fading[i]=prior[idx[i]];
 vector<Prices> msgs(k);
 // Remove persistently uncompetitive alternatives after the transient.
 auto prune = [&](float cutoff) {
   int j=0;
   for (int i=0;i<k;i++) if(fading[i]>0 || max(avg[i],margin[i])>=cutoff) {
      e[j]=e[i]; idx[j]=idx[i]; bias[j]=bias[i]; avg[j]=avg[i]; margin[j]=margin[i];
      fading[j]=fading[i]; msgs[j]=msgs[i];
      j++;
   }
   k=j;
 };
  vector<Auction> a(3*n);
 int stable=0,it=0;
 for(;it<rounds;it++) {
    int flip=0;
    float t=float(it)/rounds, b=max(0.f,(t-.15f)/.85f)*strength;
    if (mode&8) b*=t;
    if ((mode&64) && it==80) prune(mode&128?-2000.f:-3500.f);
    if ((mode&64) && it==160) prune(mode&128?-1300.f:-2300.f);
    if (mode&32) {
       float progress=min(1.f,t/.55f);
       b=max(0.f,(t-.44f)/.56f)*strength*((mode&8)?t:1.f);
       if(progress<1 || it==int(.55f*rounds)+1)
         for (int i=0;i<k;i++) if(fading[i]) e[i].w-=fading[i]/(.55f*rounds);
    }
    fill(a.begin(),a.end(),Auction{0,0,-1});
    for(int i=0;i<k;i++) {
       auto &p=msgs[i].p;
       float h=e[i].w+bias[i]-(p[0]+p[1]+p[2]);
       for(int j=0;j<3;j++) {
         float v=h+p[j]; auto &u=a[e[i].v[j]];
         u.second=max(u.second,min(v,u.hi));
         if(v>u.hi) {u.id=i; u.hi=v;}
       }
    }
    for(int i=0;i<k;i++) {
       auto &p=msgs[i].p;
       for(int j=0;j<3;j++) {
         auto &u=a[e[i].v[j]];
         float q=(u.id==i?u.second:u.hi);
         p[j]+=inertia*(q-p[j]);
       }
       float h=e[i].w+bias[i]-(p[0]+p[1]+p[2]);
       flip+=((h>0)!=(margin[i]>0)); margin[i]=h;
       avg[i]+=(h-avg[i])*.1f;
       float s=(mode&1)?avg[i]:h;
       float q=(mode&2)?(s>0?scale:0):min(scale,max(-scale,s));
       if(mode&4) q=max(0.f,q);
       bias[i]+=inertia*(b*q-bias[i]);
    }
    if(flip==0 && it>20 && (!(mode&32) || t>.56f)) {if(++stable>10) break;} else stable=0;
 }
 vector<int> order(k); iota(order.begin(),order.end(),0);
 if(mode&16) margin.swap(avg);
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
