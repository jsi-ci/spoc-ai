#include <bits/stdc++.h>
using namespace std;
using U=uint64_t;
constexpr int N=148, S=32, M=32*32*32, H=14, INF=1e8;
constexpr int D[6]={1,-1,S,-S,S*S,-S*S},du[3]={1,S,S*S};
constexpr int orient[3][2]={{1,S},{S,S*S},{1,S*S}};
U z[2][3][M],seedval=1238478321;
inline U rng(){seedval^=seedval<<7;seedval^=seedval>>9; return seedval;}
double unif(){return (rng() & ((1u<<30)-1))*(1./(1<<30));}
int typ[N],from[N],to[N],cubeid[N],dist[2*M];
int px[2][N],indexof[2][N];
struct Step{short src,dst; unsigned char side,id,cmd;};
using Path=vector<Step>;
struct State{
 int16_t p[2][N]; // physical locations, sorted by category
 uint8_t m[2][N]; // dual matching
 int u[2][N];
 int value;
 U hash;
 void init(){
  hash=value=0;
  memset(u,0,sizeof u);
  memset(m,255,sizeof m);
  for(int s=0;s<2;s++)for(int i=0;i<N;i++){p[s][i]=px[s][i];hash^=z[s][typ[i]][p[s][i]];}
  for(int i=0;i<N;i++)augment(0,i);
 }
 inline int d(int s,int x,int j)const{return dist[M+x-p[s^1][j]];}
 // Repair a minimum-cost matching after replacing one row.
 void augment(int s,int i){
  int l=from[i],r=to[i];
  int last[N],minv[N]; bool done[N];
  for(int j=l;j<r;j++){minv[j]=INF;done[j]=false;}
  int a=i,b=-1;
  int* U=u[s]; int* V=u[s^1]; auto A=m[s],B=m[s^1];
  while(true){
   int mn=INF,j1=-1,x=p[s][a];
   for(int j=l;j<r;j++)if(!done[j]){
    int v=d(s,x,j)-U[a]-V[j];
    if(v<minv[j])minv[j]=v,last[j]=b;
    if(minv[j]<mn)mn=minv[j],j1=j;
   }
   for(int j=l;j<r;j++)if(done[j])U[B[j]]+=mn,V[j]-=mn; else minv[j]-=mn;
   U[i]+=mn; value+=mn; b=j1;
   if(B[b]==255||B[b]==i)break;
   a=B[b];done[b]=true;
  }
  while(b!=-1){
   a=last[b]==-1?i:B[last[b]];B[b]=a;A[a]=b;b=last[b];
  }
 }
 inline int lb(int s,int i,int y)const{
  int mn=INF;
  for(int j=from[i];j<to[i];j++)mn=min(mn,d(s,y,j)-u[s^1][j]);
  return mn-u[s][i];
 }
 inline int ub(int s,int i,int y)const{
  int j=m[s][i];return d(s,y,j)-d(s,p[s][i],j);
 }
 void move(Step t){
  p[t.side][t.id]=t.dst; hash^=z[t.side][typ[t.id]][t.src]^z[t.side][typ[t.id]][t.dst];
  augment(t.side,t.id);
 }
};
int oc[2][M];
int vis[N],tic,low[N];bool cut[N];
void visit(int side, int i,int par,const State& st){
 int p=st.p[side][i];vis[i]=low[i]=++tic;cut[i]=false;int nc=0;
 for(int k:D){
  int j=oc[side][p+k]-1;
  if(j<0||j==par)continue;
  if(!vis[j]){
   visit(side,j,i,st);nc++;
   if(par>=0&&low[j]>=vis[i])cut[i]=true;
   low[i]=min(low[i],low[j]);
  }else low[i]=min(low[i],vis[j]);
 }
 if(par<0&&nc>1)cut[i]=true;
}
// u is the outward direction of motion, v is the required support.
template<int u,int v> inline int rot(int *g){
 if(!g[v]||g[u]||g[-v]||g[u-v])return 0;
 if(g[u+v])return u;
 if(g[2*u]||g[2*u+v])return 0;
 return u+v;
}
template<int a,int b> inline int swing(int *g){
 int r;
 if((r=rot<a,b>(g)))return r;
 if((r=rot<b,-a>(g)))return r;
 if((r=rot<-a,-b>(g)))return r;
 return rot<-b,a>(g);
}
inline int delta(int *g,int cmd){
 switch(cmd){
 case 0:return swing<1,S>(g); case 1:return swing<S,1>(g);
 case 2:return swing<S,S*S>(g); case 3:return swing<S*S,S>(g);
 case 4:return swing<1,S*S>(g);default:return swing<S*S,1>(g);
 }
}
struct Next{Step t; float merit; U h; bool operator<(const Next&b)const{return merit<b.merit;}};
struct Node{
 State st;
 int len=0,par=-1,mis=0; Step t{};
 float h;
};
struct Trace{int par; Step t;};
float lockcost=100,cover=40,clash=100,noise=90;
inline void grid(const State& st,int v){
 for(int s=0;s<2;s++)for(int i=0;i<N;i++)oc[s][st.p[s][i]]=v?i+1:0;
}
int inspect(Node&nd, Next* moves){
 auto& st=nd.st;
 grid(st,1);
 int ct=0,mis=0,conflict=0,blocked=0;
 int obstacles=0;
 int nearby[128],nnear=0;
 if(nd.mis<=25)for(int s=0;s<2;s++)for(int i=0;i<N;i++){
  int x=st.p[s][i],j=oc[s^1][x]-1;
  if((j<0||typ[i]!=typ[j])&&nnear<128)nearby[nnear++]=x;
 }
 for(int s=0;s<2;s++){
  memset(vis,0,sizeof(vis));tic=0;visit(s,0,-1,st);assert(tic==N);
  for(int i=0;i<N;i++){
   int x=st.p[s][i],j=oc[s^1][x]-1;
   bool wrong=j<0||typ[i]!=typ[j];
   if(wrong){mis++;if(j>=0)conflict++;}
   int n=0,adv=INF;
   if(!cut[i]){
    int *g=oc[s]+x;
    for(int cmd=0;cmd<6;cmd++){
     int a=delta(g,cmd);if(!a)continue;
     int y=x+a;
     n++;
     if(wrong)adv=min(adv,st.ub(s,i,y));
     if(moves){
      Step t={(short)x,(short)y,(unsigned char)s,(unsigned char)i,(unsigned char)cmd};
      int jj=oc[s^1][y]-1;
      bool wrong2=jj<0||typ[i]!=typ[jj];
      int hi=st.ub(s,i,y),lo=st.lb(s,i,y);
      float merit=lo*.5+hi*.5 + cover*(wrong2-wrong)+clash*((wrong2&&jj>=0)-(wrong&&j>=0));
      if(nnear&&!wrong){
       int dd=INF;
       for(int a=0;a<nnear;a++)dd=min(dd,min(dist[M+x-nearby[a]],dist[M+y-nearby[a]]));
       merit+=max(0,dd-140)*.65f;
      }
      moves[ct++]={t,merit,st.hash^z[s][typ[i]][x]^z[s][typ[i]][y]};
     }
    }
   }
   if(wrong){
      blocked+=n==0?4:n==1?1:0;
      obstacles+=adv>=100?3:adv>=0?2:adv>=-100?1:0;
   }
  }
 }
 grid(st,0);
 nd.mis=mis/2;
 nd.h=st.value+cover*mis*.5+clash*conflict*.5+lockcost*(blocked*.18+obstacles*.25);
 return ct;
}
struct Record{float cost; int id;bool operator<(const Record&b)const{return cost<b.cost;}};
int Width,branch,limit;
double deadline;
double now(){return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();}
Path solve(){
 vector<Node>beam(1);
 beam[0].st.init();
 inspect(beam[0],nullptr);
 unordered_set<U>seen;seen.reserve(1000000);
 seen.insert(beam[0].st.hash);
 vector<Trace>trace;
 auto getpath=[&](Node a){
  Path p;
  if(a.len>0)p.push_back(a.t);
  for(int i=a.par;i>=0;i=trace[i].par)p.push_back(trace[i].t);
  reverse(p.begin(),p.end());return p;
 };
 Node best=beam[0]; float bestval=best.h;
 double t0=now();
 for(int d=1;d<=limit;d++){
  vector<Node> kids;kids.reserve(beam.size()*branch);
  vector<Record> scores;
  float jitter=noise*(.3+.7*unif());
  for(Node& nd:beam){
   Next cand[12*N]; int n=inspect(nd,cand);
   int p=nd.len?trace.size():-1;
   if(nd.len)trace.push_back({nd.par,nd.t});
   for(int k=0;k<n;k++)cand[k].merit+=jitter*(unif()+unif());
   int end=min(n,branch*4);
   partial_sort(cand,cand+end,cand+n);
   int kept=0;
   for(int k=0;k<end&&kept<branch;k++){
    Next c=cand[k];
    if(!seen.insert(c.h).second)continue;
    kept++;
    Node& child=kids.emplace_back(nd);
    child.par=p;child.t=c.t;child.len=d;
    child.st.move(c.t);
    inspect(child,nullptr);
    if(child.h<bestval){
     best=child;bestval=child.h;
     if(!best.mis)return getpath(best);
    }
    scores.push_back({float(child.h+jitter*.5*unif()),int(kids.size()-1)});
   }
  }
  if(kids.empty())break;
  int cnt=min(Width,(int)scores.size());
  partial_sort(scores.begin(),scores.begin()+cnt,scores.end());
  beam.clear();beam.reserve(cnt);
  for(int k=0;k<cnt;k++)beam.push_back(kids[scores[k].id]);
  if(d%25==0){
   auto& b=beam.front();
   cerr<<d<<" dt="<<now()-t0<<" mis="<<b.mis<<" value="<<b.st.value<<" h="<<b.h<<" best="<<best.mis<<"/"<<best.len<<endl;
  }
  if(now()>=deadline||d-best.len>45)break;
 }
 return getpath(best);
}
void read(){
 for(int s=0;s<2;s++){
  vector<tuple<int,int,int>>a;
  for(int i=0;i<N;i++){
   int x,y,k,c;cin>>x>>y>>k>>c;
   a.push_back({c,i,(x+H)+S*(y+H)+S*S*(k+H)});
  }
  sort(a.begin(),a.end());
  for(int i=0;i<N;i++){
   auto [c,id,p]=a[i]; typ[i]=c;px[s][i]=p;indexof[s][i]=id;
   if(!s)cubeid[i]=id;
  }
 }
 for(int i=0;i<N;i++)from[i]=lower_bound(typ,typ+N,typ[i])-typ,to[i]=upper_bound(typ,typ+N,typ[i])-typ;
 for(int i=-15;i<=15;i++)for(int j=-15;j<=15;j++)for(int k=-15;k<=15;k++){
  int x=abs(i),y=abs(j),z=abs(k),md=x+y+z;
  dist[M+i+j*S+k*S*S]=md*36+max({x,y,z,(md+1)/2})*104+4*(x*x+y*y+z*z);
 }
 for(auto&side:z)for(auto&t:side)for(auto&h:t)h=rng();
}
string replay(const Path& path,int &matches,int&len){
 State st;st.init();grid(st,1);
 map<int,int>id;for(int i=0;i<N;i++)id[st.p[0][i]]=cubeid[i];
 ostringstream out;len=0;
 auto step=[&](int p,int q,int cmd){
  assert(oc[0][p]&&!oc[0][q]&&p+delta(oc[0]+p,cmd)==q);
  int i=oc[0][p]-1;
  memset(vis,0,sizeof vis);tic=0;visit(0,0,-1,st);assert(tic==N&&!cut[i]);
  oc[0][q]=i+1;oc[0][p]=0;st.p[0][i]=q;
  out<<cubeid[i]*6+cmd<<" ";len++;
 };
 for(auto t:path)if(!t.side)step(t.src,t.dst,t.cmd);
 bool meeting=true;
 for(int i=0;i<N;i++){
  int q=st.p[1][i];for(auto t:path)if(t.side&&t.id==i)q=t.dst;
  if(!oc[0][q]||typ[oc[0][q]-1]!=typ[i])meeting=false;
 }
 if(meeting)for(auto i=path.rbegin();i!=path.rend();i++)if(i->side)step(i->dst,i->src,i->cmd^1);
 matches=0;
 for(int i=0;i<N;i++){int j=oc[1][st.p[0][i]]-1;if(j>=0&&typ[i]==typ[j])matches++;}
 grid(st,0);return out.str();
}

int main(int argc,char**argv){
 read();
 seedval=stoull(argv[1]);Width=20;branch=6;limit=620;deadline=now()+120;
 Path p=solve();int matches,len;
 cout<<replay(p,matches,len)<<endl;
}
