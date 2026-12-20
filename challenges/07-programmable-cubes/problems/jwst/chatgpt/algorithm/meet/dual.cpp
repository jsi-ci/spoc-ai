#define main first_main
#include "core.cpp"
#undef main
using H=uint64_t;
struct Action{int s;Step e;double key;H hash;};
int ds[2*S];
int nexti[2][M],first[12][2],cnt[12],which[2][M],ids[2][M];
H keys[2][12][S]; // constant salt indexed by side, type and position
struct Dual{
 int mate[2][M],u[2][M],value;
 int d(int s,int x,int j){return ds[S+x-board[1-s].p[j]];}
 int lb(int s,int i,int y){
  int mn=INT_MAX,c=board[s].t[i],l=first[c][1-s];
  for(int jj=l;jj<l+cnt[c];jj++){int j=ids[1-s][jj];mn=min(mn,d(s,y,j)-u[1-s][j]);}
  return mn-u[s][i];
 }
 int ub(int s,int i,int y){
  int j=mate[s][i];return d(s,y,j)-d(s,board[s].p[i],j);
 }
 void augment(int s,int i){
  int c=board[s].t[i],l=first[c][1-s],r=l+cnt[c];
  int last[M],mv[M];bool use[M];
  for(int j=l;j<r;j++){mv[j]=100000000;use[j]=false;}
  int a=i,b=-1;
  int* U=u[s]; int* V=u[1-s]; auto X=mate[s],Y=mate[1-s];
  while(true){
   int mn=100000000,j1=-1,x=board[s].p[a];
   for(int jj=l;jj<r;jj++)if(!use[jj]){
    int j=ids[1-s][jj],v=d(s,x,j)-U[a]-V[j];
    if(v<mv[jj])mv[jj]=v,last[jj]=b;
    if(mv[jj]<mn||(mv[jj]==mn&&(!Y[j]||Y[j]==i)))mn=mv[jj],j1=jj;
   }
   for(int jj=l;jj<r;jj++)if(use[jj]){int j=ids[1-s][jj];U[Y[j]]+=mn;V[j]-=mn;}else mv[jj]-=mn;
   U[i]+=mn;value+=mn;b=j1;
   int j=ids[1-s][b];
   if(!Y[j]||Y[j]==i)break;
   a=Y[j];use[b]=true;
  }
  while(b!=-1){
   int j=ids[1-s][b];a=last[b]==-1?i:Y[ids[1-s][last[b]]];Y[j]=a;X[a]=j;b=last[b];
  }
 }
 void init(){
  memset(this,0,sizeof(*this));
  for(int i=1;i<=n;i++)augment(0,i);
 }
};
int verbosity;
double lockp,cover,clash,jitter,blend;
void prepare(){
 for(int s=0;s<2;s++){
  int h=0;
  for(int c=0;c<k;c++){
   first[c][s]=h;
   for(int i=1;i<=n;i++)if(board[s].t[i]==c)ids[s][h++]=i;
   cnt[c]=h-first[c][s];
  }
 }
 for(auto &side:keys)for(auto &tp:side)for(auto &z:tp)z=(H(rng())<<32)|rng();
}
void metric_init(double line,double square){
 for(int i=-31;i<=31;i++)for(int j=-31;j<=31;j++)for(int w=-31;w<=31;w++){
  int a=abs(i),b=abs(j),c=abs(w),md=a+b+c;
  ds[S+i+64*j+4096*w]=round(md*line+max({a,b,c,(md+1)/2})*(140-line)+square*(a*a+b*b+c*c));
 }
}
struct Node{
 Dual dual;
 int p[2][M];
 int r,conflict,locked;
 double cost;
 H hash;
 int pred;
 Action last;
 void load(){
  for(int s=0;s<2;s++){
   Board &b=board[s];for(int i=1;i<=n;i++)b.at[b.p[i]]=0;
   for(int i=1;i<=n;i++){b.p[i]=p[s][i];b.at[p[s][i]]=i;}
  }
 }
 void root(){
  hash=0;pred=-1;
  for(int s=0;s<2;s++)for(int i=1;i<=n;i++){
   p[s][i]=board[s].p[i];hash^=keys[s][board[s].t[i]][p[s][i]];
  }
  dual.init();
 }
 void advance(Action a){
  auto &b=board[a.s];auto e=a.e;int i=b.at[e.a];
  hash=a.hash;last=a;p[a.s][i]=e.b;
  b.at[e.b]=i;b.at[e.a]=0;b.p[i]=e.b;
  dual.augment(a.s,i);
 }
 void analyze(){
  r=conflict=locked=0;
  for(int s=0;s<2;s++){
   auto &b=board[s],&o=board[1-s];b.cuts();
   for(int i=1;i<=n;i++){
    int u=b.p[i],c=b.t[i]; if(o.col(u)==c)continue;
    if(!s){r++;conflict+=o.at[u]!=0;}
    Edge es[12];int m=b.cut[i]?0:b.edges(u,es);
    locked+=m==0?4:m==1?1:0;
   }
  }
  cost=dual.value+cover*r+clash*conflict+lockp*locked*.25;
 }
 void actions(vector<Action>& list,double noise){
  list.clear();
  for(int s=0;s<2;s++){
   auto &b=board[s],&o=board[1-s];
   b.cuts();
   for(int i=1;i<=n;i++)if(!b.cut[i]){
    int a=b.p[i],c=b.t[i];bool wrong=o.col(a)!=c;
    if(!wrong&&r<150){
     bool near=false;
     for(int d:face)if(b.col(a+d)!=o.col(a+d)){near=true;break;}
     if(!near)for(int d:face)for(int e:face)if(b.col(a+d+e)!=o.col(a+d+e)){near=true;break;}
     if(!near&&rand01()>.04)continue;
    }
    Edge es[12];int m=b.edges(a,es);
    for(int j=0;j<m;j++){
     int v=es[j].p;
     bool after=o.col(v)!=c;
     int high=dual.ub(s,i,v);
     double merit=high+cover*(after-wrong)+clash*((after&&o.at[v])-(wrong&&o.at[a]));
     H nh=hash^keys[s][c][a]^keys[s][c][v];
     merit+=noise*(rand01()+rand01());
     list.push_back({s,{a,v,es[j].cmd},merit,nh});
    }
   }
  }
  int top=min(80,int(list.size()));
  if(top<list.size())nth_element(list.begin(),list.begin()+top,list.end(),[](auto&a,auto&b){return a.key<b.key;});
  for(int j=0;j<top;j++){
   auto &m=list[j];int i=board[m.s].at[m.e.a];
   m.key+=blend*(dual.lb(m.s,i,m.e.b)-dual.ub(m.s,i,m.e.b));
  }
 }
};
double now(){return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();}
struct Trace{int prev;Action a;};
vector<Trace> trace;
void join(Node& nd){
 vector<Action> chain;
 for(int h=nd.pred;h>=0;h=trace[h].prev)chain.push_back(trace[h].a);
 reverse(chain.begin(),chain.end());
 for(auto &b:board){
  memset(b.at,0,sizeof(b.at));
  for(int i=1;i<=n;i++)b.at[b.p[i]=b.initial[i]]=i;
  b.path.clear();
 }
 for(auto& m:chain)board[m.s].move(m.e);
}
void optimize(int width,int branch){
 rng.seed(uid);A.undo(0);B.undo(0);
 lockp=65+rand01()*74;cover=rand01()*60;clash=42+rand01()*92;jitter=55+rand01()*68;blend=rand01()*.6;
 metric_init(26+rand01()*42,1.+rand01()*4);
 if(uid==1){lockp=100;cover=40;clash=100;jitter=90;blend=.5;metric_init(36,4);}
 trace.clear();double start=now();
 vector<Node> nodes(1),next,children;
 nodes[0].root();nodes[0].analyze();
 Node best=nodes[0];int bestd=0;
 vector<Action> moves;
 unordered_set<H> seen;seen.reserve(250000);seen.insert(best.hash);
 for(int depth=1;depth<=limit;depth++){
  int w=width,b=branch;
  int r=nodes.front().r;
  if(r>85){w=1;b=2;}else if(r>32){w=min(width,2);b=min(branch,3);}else if(r>12){w=min(width,4);b=min(branch,4);}
  else if(r>5){w=min(width,10);b=min(branch,6);}
  children.clear();children.reserve(w*b*2);
  vector<pair<double,int>> scores;
  double noise=jitter*(.4+rand01()*.8);
  for(auto &nd:nodes){
   nd.load();nd.actions(moves,noise);
   int top=min(int(moves.size()),b*5);
   partial_sort(moves.begin(),moves.begin()+top,moves.end(),[](auto &a,auto &b){return a.key<b.key;});
   int h=0;
   for(int j=0;j<top&&h<b;j++){
    auto m=moves[j];if(!seen.insert(m.hash).second)continue;
    if(h)nd.load();
    h++;auto &ch=children.emplace_back(nd);ch.advance(m);ch.analyze();
    ch.pred=trace.size();trace.push_back({nd.pred,m});
    if(ch.cost<best.cost){
     best=ch;bestd=depth;
     if(!ch.r)goto finish;
    }
    scores.push_back({ch.cost+noise*.42*rand01(),children.size()-1});
   }
  }
  if(scores.empty()||depth-bestd>100)break;
  int take=min(w,int(scores.size()));
  partial_sort(scores.begin(),scores.begin()+take,scores.end());
  nodes.clear();
  for(int j=0;j<take;j++)nodes.push_back(children[scores[j].second]);
  if(verbosity&&depth%100==0)cerr<<"d "<<depth<<" r "<<best.r<<" locked "<<best.locked<<" conf "<<best.conflict<<" cost "<<best.cost<<" t "<<now()-start<<endl;
 }
 finish:
 join(best);
 if(verbosity)cerr<<"finish "<<bestd<<" r "<<best.r<<" cost "<<best.cost<<" time "<<now()-start<<endl;
 print_result();
}
int main(int argc,char**argv){
 cin>>n>>k;A.read();B.read();prepare();
 limit=atoi(argv[3]);verbosity=argc>4;
 for(uid=atoi(argv[1]);uid<atoi(argv[1])+atoi(argv[2]);uid++)optimize(22,10);
}
