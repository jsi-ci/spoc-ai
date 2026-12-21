// Common data structures: xorshift RNG, triples, node -> triple incidence with locality-preserving relabelling.
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <cstring>
#include <vector>
#include <string>
#include <chrono>
#include <algorithm>
using namespace std;typedef uint64_t u64;typedef long long ll;
struct Rng{u64 s[2];inline u64 next(){u64 a=s[0],b=s[1];s[0]=b;a^=a<<23;s[1]=a^b^(a>>17)^(b>>26);return s[1]+b;}double u(){return (next()>>11)*0x1.0p-53;}};
struct Tri{int n[3];int w;};   // three global node ids, weight in 1/1000
struct Samp{struct Inc{int a,b,t;};struct Nd{int st,en;};int N,m;Rng g;vector<Tri>t;vector<Nd>nd;vector<Inc>in;
  void init(const vector<Tri>&t0,const vector<int>&al,int N0){m=al.size();t.resize(m);vector<int>mp(N0,-1);N=0;
    for(int i=0;i<m;i++){t[i]=t0[al[i]];}
    // BFS relabelling for locality
    vector<vector<int>> adj(N0);for(int i=0;i<m;i++)for(int j:t[i].n)adj[j].push_back(i);vector<int>que;for(int r=0;r<N0;r++){if(mp[r]>=0||adj[r].empty())continue;mp[r]=N++;que.push_back(r);for(size_t h=que.size()-1;h<que.size();h++)for(int x:adj[que[h]])for(int j:t[x].n)if(mp[j]<0){mp[j]=N++;que.push_back(j);}}
    for(auto&z:t)for(int&j:z.n)j=mp[j];
    nd.assign(N,{0,0});vector<int>st(N+1,0);for(auto&z:t)for(int j:z.n)st[j+1]++;for(int i=0;i<N;i++)st[i+1]+=st[i];in.resize(3*m);vector<int>p(st.begin(),st.end()-1);for(int i=0;i<m;i++)for(int j=0;j<3;j++)in[p[t[i].n[j]]++]={t[i].n[(j+1)%3],t[i].n[(j+2)%3],i};for(int i=0;i<N;i++)nd[i]={st[i],st[i+1]};
}
};
