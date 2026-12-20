#include "board.h"
// Replan a single module through a timeline of prescribed events on other modules.
// Connectivity is imposed lazily. Test the transition on the first invalid layer,
// then retry with this extra constraint. Only complete passes are scored.
using Route=vector<Step>;
inline bool possible(Board&g,Step s){
 if(!g.at[s.a] || g.at[s.b])return false;
 Edge e[12];int m=g.edges(s.a,e);
 for(int j=0;j<m;j++)if(e[j].cmd==s.cmd&&e[j].p==s.b)return true;
 return false;
}
Route inverse(Route const&v){
 Route res;
 for(auto i=v.rbegin();i!=v.rend();i++)res.push_back({i->b,i->a,i->cmd^1});
 return res;
}
struct Record{int t,par; Step s;};
const int INF=10000000;
int distp[S],parent[S];
vector<int> active,que,seeds;
vector<Record> trace;
int attempts,retries,updates;
struct Plan{
 Board& g; int id,a,b,cap;
 Route ev;
 vector<char> hard,still;
 bool novel;int margin;
 void relax(int t){
  que.clear();
  for(int p:seeds)if(distp[p]<cap+margin)que.push_back(p);
  for(unsigned j=0;j<que.size();j++){
   int u=que[j],d=distp[u]+1;
   Edge es[12];int m=g.edges(u,es);
   for(int l=0;l<m;l++){
    int v=es[l].p;
    if(d>distp[v]||d+metric(v,b)>cap+margin||metric(a,v)+metric(v,b)>cap+margin+2)continue;
    if(d==distp[v] && (!novel || randn(5)))continue;
    if(distp[v]==INF)active.push_back(v);
    if(d<cap+margin && d<distp[v])que.push_back(v);
    distp[v]=d;
    parent[v]=trace.size();
    trace.push_back({t,parent[u],{u,v,es[l].cmd}});
   }
  }
 }
 bool generate(vector<Record>&results){
  trace.clear();active.clear();active.push_back(a);distp[a]=0;parent[a]=-1;
  int pfx=g.path.size();
  g.at[a]=0;
  seeds=active;
  int N=ev.size();
  for(int t=0;t<=N;t++){
   if(!seeds.empty() && !still[t])relax(t);
   if(t==N)break;
   Step s=ev[t];
   seeds.clear();
   // The search limits m(a,z)+m(z,b) to cap+margin+2.
   // Edges only depend on sites at distance <=2 from their source.
   bool near=metric(a,s.a)+metric(s.a,b)<=cap+8+margin;
   if(near||hard[t]){
    int h=0;
    // A role exchange leaves both modules in place, saving one event.
    int credit=g.col(s.a)==g.t[id]?distp[s.b]-1:INF;
    int par=parent[s.b];
    bool ok=possible(g,s);
    for(int p:active){
     bool good;
     if(p==s.b)good=false;
     else if(metric(p,s.a)>2 && !hard[t])good=ok;
     else{
      assert(!g.at[p]);g.at[p]=id;
      good=possible(g,s)&&(!hard[t]||g.free(s.a));g.at[p]=0;
     }
     if(good){
      active[h++]=p;
      if(metric(p,s.a)<=3 || metric(p,s.b)<=2)seeds.push_back(p);
     }
     else distp[p]=INF;
    }
    if(credit<INF-1 && metric(a,s.a)+metric(s.a,b)<=cap+margin+2){
     assert(distp[s.a]==INF);
     distp[s.a]=credit;parent[s.a]=trace.size();
     trace.push_back({t,par,{s.b,s.a,-1}});
     active[h++]=s.a;seeds.push_back(s.a);
    }
    active.resize(h);
    if(!h)break;
   }
   g.move(s);
   if(still[t])seeds=active;
  }
  g.undo(pfx);g.at[a]=id;
  int len=distp[b];
  for(int p:active)distp[p]=INF;
  if(len>cap)return false;
  results.clear();
  for(int j=parent[b];j!=-1;j=trace[j].par)results.push_back(trace[j]);
  reverse(results.begin(),results.end());return true;
 }
 bool solve(Route&result){
  attempts++;
  hard.resize(ev.size());still.resize(ev.size()+1);
  vector<Record> steps;
  int pfx=g.path.size();
  for(int round=0;round<12;round++){
   if(!generate(steps))return false;
   int t=0;bool valid=true;
   auto forward=[&](int limit){
    while(t<limit){
     auto s=ev[t];
     if(!g.free(s.a)){valid=false;hard[t]=1;return;}
     g.move(s);t++;
    }
   };
   for(auto r:steps){
    forward(r.t);if(!valid)break;
    if(r.s.cmd<0){t++;continue;}
    if(!g.free(r.s.a)){valid=false;still[t]=1;break;}
    g.move(r.s);
   }
   if(valid)forward(ev.size());
   if(valid){
    result.assign(g.path.begin()+pfx,g.path.end());
    g.undo(pfx);return true;
   }
   retries++;g.undo(pfx);
  }
  return false;
 }
};
void optimize(Board&g,Route&path,int id,int pad,bool equal,int split,int margin){
 int a=g.p[id],b=a;
 int left=-1,right=-1,len=0;
 vector<int> times;
 for(int j=0;j<(int)path.size();j++)if(path[j].a==b){
  times.push_back(j);b=path[j].b;
 }
 len=times.size();
 if(!len)return;
 int first=0,last=len-1;
 if(split && len>split){
  first=randn(len-split+1);last=first+split-1;len=split;
  a=path[times[first]].a;b=path[times[last]].b;
 }
 if(metric(a,b)>len-1+int(equal)+margin)return;
 left=max(first>0?times[first-1]+1:0,times[first]-pad);
 right=min(last+1<(int)times.size()?times[last+1]:(int)path.size(),times[last]+pad+1);
 for(int t=0;t<left;t++)g.move(path[t]);
 assert(g.p[id]==a);
 Plan plan{g,id,a,b,len-1+int(equal)};plan.novel=equal;plan.margin=margin;
 int v=a;
 for(int t=left;t<right;t++){
  if(path[t].a==v)v=path[t].b;
  else plan.ev.push_back(path[t]);
 }
 assert(v==b);
 Route segment;
 if(plan.solve(segment)){
  updates++;
  assert((int)segment.size()<=right-left);
  copy(segment.begin(),segment.end(),path.begin()+left);
  path.erase(path.begin()+left+segment.size(),path.begin()+right);
 }
 g.undo(0);
}
Route read_path(){
 int h;cin>>h;
 for(int t=0;t<h;t++){
  int code;cin>>code;
  int id=code/6+1,cmd=code%6,a=A.p[id];
  Edge es[12];int m=A.edges(a,es);int b=-1;
  for(int i=0;i<m;i++)if(es[i].cmd==cmd)b=es[i].p;
  if(!(b>0&&A.free(a))){cerr<<"illegal step "<<t<<" of "<<h<<endl;abort();}
  A.move({a,b,cmd});
 }
 Route p=A.path;
 A.undo(0);return p;
}
void emit(Route const&path){
 vector<int> cv;
 for(auto s:path){
  if(!(possible(A,s)&&A.free(s.a))){cerr<<"invalid step "<<cv.size()<<endl;abort();}
  cv.push_back(6*(A.at[s.a]-1)+s.cmd);A.move(s);
 }
 int matched=0;
 for(int j=1;j<=n;j++)matched+=A.col(B.p[j])==B.t[j];
 A.undo(0);
 cout<<matched;
 for(int c:cv)cout<<' '<<c;
 cout<<endl;
}
int main(int argc,char**argv){
 fill(distp,distp+S,INF);
 cin>>n;A.read();B.read();
 rng.seed(atoi(argv[1]));int rounds=atoi(argv[2]);
 Route path=read_path();
 emit(path);
 vector<int> ids(n);iota(ids.begin(),ids.end(),1);
 for(int iter=0;iter<rounds;iter++){
  attempts=retries=updates=0;
  bool rev=iter%2;bool equal=iter>=2;
  Board&g=rev?B:A;
  if(rev)path=inverse(path);
  int margin=iter<2?0:1+randn(2);
  int pad=iter==0?30:iter==1?1000000:randn(3)?200:1000000;
  int split=iter>=3 && !randn(3)?randn(8)+2:0;
  shuffle(ids.begin(),ids.end(),rng);
  for(int id:ids)optimize(g,path,id,pad,equal,split,margin);
  if(rev)path=inverse(path);
  emit(path);
  cerr<<iter<<" attempts="<<attempts<<" retries="<<retries<<" updates="<<updates<<endl;
 }
}
