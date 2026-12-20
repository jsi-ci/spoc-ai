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
struct Reach{
 int mark[S],d[S],prev[S],cmd[S],q[S],stamp=0,h=0;
 void bfs(Board& b,int a,int maxd){
  ++stamp;mark[a]=stamp;d[a]=0;q[0]=a;h=1;
  int i=b.at[a];b.at[a]=0;
  for(int l=0;l<h;l++){
   int u=q[l];if(d[u]>=maxd)break;
   Edge es[12];int m=b.edges(u,es);
   for(int j=0;j<m;j++){
    int v=es[j].p;if(mark[v]==stamp)continue;
    q[h++]=v;mark[v]=stamp;prev[v]=u;cmd[v]=es[j].cmd;d[v]=d[u]+1;
   }
  }
  b.at[a]=i;
 }
 bool has(int a){return mark[a]==stamp;}
 vector<Step> route(int a){
  assert(has(a)); vector<Step> v;
  while(d[a]){v.push_back({prev[a],a,cmd[a]});a=prev[a];}
  reverse(v.begin(),v.end());return v;
 }
} reach[2];
int length(){return A.path.size()+B.path.size();}
int residual(){int c=0;for(int i=1;i<=n;i++)c+=B.col(A.p[i])!=A.t[i];return c;}
void print_result(){
 // Join identical configurations by position, permuting IDs inside each type.
 vector<int> out;vector<int> idx(S);
 for(int i=1;i<=n;i++)idx[A.initial[i]]=i;
 auto emit=[&](int a,int b,int m){
   assert(idx[a]&&!idx[b]);out.push_back((idx[a]-1)*6+m);idx[b]=idx[a];idx[a]=0;
 };
 for(auto s:A.path)emit(s.a,s.b,s.cmd);
 if(!residual())for(int j=int(B.path.size())-1;j>=0;j--){
  auto s=B.path[j];emit(s.b,s.a,s.cmd^1);
 }
 cout<<uid<<' '<<residual()<<' '<<A.path.size()<<' '<<B.path.size();
 for(int i:out)cout<<' '<<i;
 if(residual()){int c=0;for(int j=1;j<=n;j++)c+=A.col(B.initial[j])==B.t[j];cout<<" "<<c;}
 cout<<endl;
}
struct Option{
 double cost;
 int i,j,v,fromA,fromB,depth;
 bool operator<(const Option &o)const{return cost<o.cost;}
};
int tag[12][S],who[12][S],dist0[12][S],seq;
double reward,noise,penalty,openbias,opp;
int recent[2][M],turn;
int progress(int depth){
 A.cuts();B.cuts();
 ++seq;
 vector<Option> options;
 for(int i=1;i<=n;i++){
  int a=A.p[i],c=A.t[i];
  if(B.col(a)==c)continue;
  auto &r=reach[0];
  r.bfs(A,a,A.cut[i]?0:depth);
  for(int z=0;z<r.h;z++){
   int u=r.q[z],d=r.d[u];
   if(tag[c][u]!=seq||dist0[c][u]>d){
    who[c][u]=i;tag[c][u]=seq;dist0[c][u]=d;
   }
  }
 }
 for(int j=1;j<=n;j++){
  int b=B.p[j],c=B.t[j];if(A.col(b)==c)continue;
  auto &r=reach[1];r.bfs(B,b,B.cut[j]?0:depth);
  for(int z=0;z<r.h;z++){
   int u=r.q[z],db=r.d[u];if(tag[c][u]!=seq)continue;
   int da=dist0[c][u],i=who[c][u],a=A.p[i],d=da+db;
   if(d>depth)continue;
   double gain=reward*(0.6*metric(a,b)+0.4*man(a,b));
   double val=d-gain+noise*rand01()+penalty*(da&&db);
   val-=openbias*((da?A.degree(a)-A.degree(u):0)+(db?B.degree(b)-B.degree(u):0));
   val-=opp*((da&&B.at[a])+(db&&A.at[b]));
   options.push_back({val,i,j,u,a,b,d});
  }
 }
 sort(options.begin(),options.end());int h=0;
 for(auto &o:options){
  int i=o.i,j=o.j,v=o.v,a=o.fromA,b=o.fromB;
  if(A.p[i]!=a||B.p[j]!=b||A.col(b)==B.t[j]||B.col(a)==A.t[i])continue;
  if((a!=v&&(A.at[v]||!A.free(a)))||(b!=v&&(B.at[v]||!B.free(b))))continue;
  auto &r=reach[0],&s=reach[1];
  r.bfs(A,a,a==v?0:o.depth);if(!r.has(v))continue;
  s.bfs(B,b,o.depth-r.d[v]);if(!s.has(v))continue;
  for(auto e:r.route(v))A.move(e);
  for(auto e:s.route(v))B.move(e);
  ++h;
  if(h>=(residual()/8+2))break;
 }
 return h;
}
// Randomized unblocking. Move either a loose end or the same support on both sides.
int unstick(int count){
 int done=0;
 for(int iter=0;iter<count;iter++){
  int side=randn(2);auto &a=board[side],&b=board[1-side];
  a.cuts();b.cuts();
  double best=-1e9;
  Step step;int mode=0;
  vector<int> bad;
  for(int i=1;i<=n;i++)if(b.col(a.p[i])!=a.t[i])bad.push_back(a.p[i]);
  for(int i=1;i<=n;i++){
   int u=a.p[i],t=a.t[i]; if(a.cut[i])continue;
   bool matched=b.col(u)==t;
   Edge es[12],fs[12];int m=a.edges(u,es);if(!m)continue;
   if(matched){
    bool near=false;for(int p:bad)if(man(u,p)<=2){near=true;break;}if(!near)continue;
   }
   int f=matched&&!b.cut[b.at[u]]?b.edges(u,fs):0;
   for(int z=0;z<m;z++){
    int v=es[z].p; bool common=false;
    for(int w=0;w<f;w++)if(fs[w].p==v&&fs[w].cmd==es[z].cmd)common=true;
    double score=rand01()*3.5;
    if(matched&&!common)score-=2.2;
    if(matched&&common)score-=0.5;
    if(turn-recent[side][i]<3)score-=2;
    if(!matched){
     int old=500,post=500;
     for(int j=1;j<=n;j++)if(b.t[j]==t&&a.col(b.p[j])!=t){
      old=min(old,man(u,b.p[j]));post=min(post,man(v,b.p[j]));
     }
     score+=0.53*(old-post);
    }
    score+=0.45*(a.degree(u)-a.degree(v)+1);
    if(score>best){best=score;mode=1+common;step={u,v,es[z].cmd};}
   }
  }
  if(!mode)break;
  recent[side][a.at[step.a]]=++turn;a.move(step);
  if(mode==2){recent[1-side][b.at[step.a]]=turn;b.move(step);}
  done++;
 }
 return done;
}
void solve(int verbose){
 rng.seed(uid);memset(recent,0,sizeof(recent));turn=4;
 A.undo(0);B.undo(0);
 reward=0.25+rand01()*.6;noise=0.45+rand01()*1.7;penalty=rand01()*.8-.25;openbias=rand01()*.45;opp=rand01()*.8;
 int stall=0,best=n;
 int D=4;
 for(int cycle=0;cycle<5000;cycle++){
  int r=residual();
  if(verbose&&(cycle<30||cycle%15==0||!r))cerr<<uid<<" cycle "<<cycle<<" r "<<r<<" moves "<<length()<<" depth "<<D<<" min "<<best<<endl;
  if(r<best)best=r,stall=0;else stall++;
  if(!r||length()>=limit||stall>160)break;
  int h=progress(D);
  if(!h){
   if(D<64){D*=2;continue;}
   unstick(min(6,1+r/5));D=r<20?64:12;
  }else if(h>=2)D=4;
 }
 print_result();
}
int main(int argc,char**argv){
 cin>>n>>k;A.read();B.read();
 limit=atoi(argv[3]);
 for(uid=atoi(argv[1]);uid<atoi(argv[1])+atoi(argv[2]);uid++)solve(argc>4);
}
