#include <algorithm>
#include <vector>
#include <numeric>
using namespace std;
// Exact recombination via min weighted vertex cover on a bipartite graph.
struct Flow {
 struct Arc {int to,rev,cap;};
 vector<vector<Arc>> adj;
 int t;
 vector<int> d,it,q;
 Flow(int k):adj(k+2),t(k+1),d(k+2),it(k+2),q(k+2){}
 void arc(int i,int j,int c) {
    adj[i].push_back({j,(int)adj[j].size(),c});
    adj[j].push_back({i,(int)adj[i].size()-1,0});
 }
 bool bfs() {
    fill(d.begin(),d.end(),-1);
    fill(it.begin(),it.end(),0);
    int h=0,l=1; q[0]=0; d[0]=0;
    while(h!=l) {
      int i=q[h++];
      for(auto &a:adj[i]) if(a.cap && d[a.to]<0) d[a.to]=d[i]+1,q[l++]=a.to;
    }
    return d[t]>=0;
 }
 int dfs(int i,int cap) {
   if(i==t) return cap;
   for(int &j=it[i];j<(int)adj[i].size();j++) {
      auto &a=adj[i][j];
      if(!a.cap || d[a.to]!=d[i]+1) continue;
      int f=dfs(a.to,min(cap,a.cap));
      if(!f) continue;
      a.cap-=f; adj[a.to][a.rev].cap+=f; return f;
   }
   return 0;
 }
 void solve() { while(bfs()) while(dfs(0,100000000)); }
};
extern "C" void merge_pair(int n,int m,int const *A, unsigned char const *x, unsigned char const *y, unsigned char *out) {
 vector<int> ids,left(3*n,0);
 for(int i=0;i<m;i++) {
   out[i]=x[i]&y[i];
   if(x[i]!=y[i]) ids.push_back(i);
 }
 Flow f(ids.size());
 int id=0;
 for(int i:ids) {
   id++;
   if(x[i]) {
      f.arc(0,id,A[4*i+3]);
      for(int j=0;j<3;j++) left[j*n+A[4*i+j]]=id;
   } else f.arc(id,f.t,A[4*i+3]);
 }
 id=0;
 for(int i:ids) {
   id++;
   if(y[i]) for(int j=0;j<3;j++) {int u=left[j*n+A[4*i+j]]; if(u) f.arc(u,id,100000000);}
 }
 f.solve();
 id=0;
 for(int i:ids) {id++; out[i]=(x[i]==(f.d[id]>=0));}
}
