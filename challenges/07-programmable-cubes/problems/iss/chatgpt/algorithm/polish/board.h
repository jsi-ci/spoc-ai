// Surface routing engine. Position indices use x + 64*y + 4096*z, with padding.
#include <bits/stdc++.h>
using namespace std;
constexpr int S=64*64*64, M=1600, O=12*4161;
constexpr int face[]={1,-1,64,-64,4096,-4096};
int n,k,limit,uid;
mt19937 rng;
double rand01(){return rng()*(1./4294967296.);}
int randn(int n){return uint64_t(rng())*n>>32;}
int x(int p){return p&63;} int y(int p){return (p>>6)&63;} int z(int p){return p>>12;}
int man(int a,int b){return abs(x(a)-x(b))+abs(y(a)-y(b))+abs(z(a)-z(b));}
int metric(int a,int b){
 int i=abs(x(a)-x(b)),j=abs(y(a)-y(b)),l=abs(z(a)-z(b));
 return max({i,j,l,(i+j+l+1)/2});
}
struct Step{int a,b,cmd;};
struct Edge{int p,cmd;};
struct Board{
 int t[M],p[M],at[S],initial[M];
 int degree(int q){int a=0; for(int u:face)a+=at[q+u]!=0;return a;}
 vector<Step> path;
 int seen[S],q[S],time=0;
 bool free(int a){
  int neigh[6],nn=0;
  for(int u:face)if(at[a+u])neigh[nn++]=a+u;
  if(nn<=1)return nn==1;
  ++time;seen[a]=seen[q[0]=neigh[0]]=time;int N=1;
  for(int j=0;j<N;j++)for(int u:face){
    int v=q[j]+u;
    if(at[v]&&seen[v]!=time){
     seen[v]=time;q[N++]=v;
     if(man(a,v)==1&&--nn==1)return true;
    }
  }
  return false;
 }
 // s is a unit vector to the supporting cube; d points along the traversal.
 template<int s,int d,int m> inline void trydir(int a,Edge *r,int& h){
  if(at[a+d]||at[a-s]||at[a+d-s])return;
  if(at[a+s+d])r[h++]={a+d,m};
  else if(!at[a+2*d]&&!at[a+2*d+s])r[h++]={a+s+d,m};
 }
 template<int u,int v,int m> inline void plane(int a,Edge *r,int& h){
  if(at[a+v]){trydir<v,u,m>(a,r,h);trydir<v,-u,m+1>(a,r,h);}
  if(at[a-u]){trydir<-u,v,m>(a,r,h);trydir<-u,-v,m+1>(a,r,h);}
  if(at[a-v]){trydir<-v,-u,m>(a,r,h);trydir<-v,u,m+1>(a,r,h);}
  if(at[a+u]){trydir<u,-v,m>(a,r,h);trydir<u,v,m+1>(a,r,h);}
 }
 int edges(int a,Edge *r){
  int h=0;
  plane<1,64,0>(a,r,h);plane<64,4096,2>(a,r,h);plane<1,4096,4>(a,r,h);
  return h;
 }
 int col(int a){return t[at[a]];}
 void move(Step b){
  int i=at[b.a];assert(i && !at[b.b]);
  p[i]=b.b;at[b.b]=i;at[b.a]=0;
  path.push_back(b);
 }
 void undo(int pos){
  while(int(path.size())>pos){
    auto b=path.back();path.pop_back();int i=at[b.b];p[i]=b.a;at[b.a]=i;at[b.b]=0;
  }
 }
 void read(){
  t[0]=-1;
  for(int i=1;i<=n;i++){int a,b,c;cin>>a>>b>>c>>t[i];initial[i]=p[i]=a+64*b+4096*c+O;at[p[i]]=i;}
 }
 int tin[M],low[M],T; bool cut[M];
 void dfs(int i,int par){
  low[i]=tin[i]=++T;int kids=0;cut[i]=false;
  for(int u:face){
   int j=at[p[i]+u];if(!j||j==par)continue;
   if(tin[j])low[i]=min(low[i],tin[j]);
   else{dfs(j,i);kids++;low[i]=min(low[i],low[j]);if(par&&low[j]>=tin[i])cut[i]=true;}
  }
  if(!par&&kids>1)cut[i]=true;
 }
 void cuts(){memset(tin,0,sizeof(tin));T=0;dfs(1,0);assert(T==n);}
} board[2];
auto& A=board[0];auto& B=board[1];
