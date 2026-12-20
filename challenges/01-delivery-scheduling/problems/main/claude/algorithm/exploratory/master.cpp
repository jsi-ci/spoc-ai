// Exact recombination: choose one harvested load per station so that all loads are
// asteroid-disjoint and the windows are compatible; maximise the minimum mass.
// Depth-first branch and bound with forward checking on 340-bit sets.
#include "lp.hpp"
#include <chrono>
#include <string>
#include <cstdint>
#include <unordered_set>
#include <fstream>
#include <sstream>
#include <random>
static double now(){return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();}
struct C{uint64_t b[6];int t0,t1,val;float ex;int ref;};
static std::vector<C> col[NS];static std::vector<std::vector<int>> ids;static int ord_[NS],pos_[NS];
static int inc;static double tl,t0g;static uint64_t nodes=0;static bool timeout_=false;static int chosen[NS];static int bestc[NS];static bool found=false;static float budget;
static std::vector<int> lst[NS+1][NS];
static int stopAt=1<<30;static double pa[NA];static uint64_t nlim=1ull<<60,nstart=0;static float noise=0;static int maxd=0;
static bool compat(const C&x,int s,const C&y,int r){for(int i=0;i<6;i++)if(x.b[i]&y.b[i])return false;int ps=pos_[s],pr=pos_[r];if(pr>ps)return y.t0-x.t1>=GAP*(pr-ps);return x.t0-y.t1>=GAP*(ps-pr);}
static std::mt19937_64 rg;
static void dfs(int d,uint32_t left,float ex,const uint64_t*used){
  if(d>maxd)maxd=d;
  if(!left){int v=1<<30;for(int s=0;s<NS;s++)v=std::min(v,col[s][chosen[s]].val);if(v>inc){inc=v;found=true;std::copy(chosen,chosen+NS,bestc);printf("  %.1fs solution %.6f nodes %.1fM ex %.4f\n",now()-t0g,v*1e-6,nodes/1e6,ex);fflush(stdout);}return;}
  if(((++nodes)&255)==0&&now()-t0g>tl){timeout_=true;return;}
  if(nodes-nstart>nlim)return;
  int bs=-1;size_t bn=1e9;for(int s=0;s<NS;s++)if(left>>s&1)if(lst[d][s].size()<bn){bn=lst[d][s].size();bs=s;}
  std::vector<int> L=lst[d][bs];if(noise>0){std::vector<std::pair<float,int>> w;for(int i:L)w.push_back({col[bs][i].ex-noise*logf((rg()%1000000+1)*1e-6f),i});std::sort(w.begin(),w.end());for(size_t i=0;i<L.size();i++)L[i]=w[i].second;}
  for(int ci:L){ if(timeout_||nodes-nstart>nlim)return; const C&x=col[bs][ci];if(x.val<=inc)continue;chosen[bs]=ci;uint32_t nl=left&~(1u<<bs);bool ok=true;float mr=0;
    uint64_t un[6];for(int i=0;i<6;i++)un[i]=used[i]|x.b[i];uint64_t us[6];for(int i=0;i<6;i++)us[i]=un[i];
    for(int s=0;s<NS&&ok;s++)if(nl>>s&1){auto&o=lst[d+1][s];o.clear();float me=1e9;float cap=budget-ex-x.ex;for(int cj:lst[d][s]){const C&y=col[s][cj];if(y.val>inc&&y.ex<=cap&&compat(x,bs,y,s)){o.push_back(cj);me=std::min(me,y.ex);for(int i=0;i<6;i++)un[i]|=y.b[i];}}if(o.empty())ok=false;else mr+=me;}
    if(!ok)continue;float lost=0;for(int i=0;i<6;i++){uint64_t m=~un[i];while(m){int a=i*64+__builtin_ctzll(m);m&=m-1;if(a<NA)lost+=pa[a];}}
    if(ex+x.ex+mr+lost<=budget)dfs(d+1,nl,ex+x.ex,us);}
}
// Knuth-style estimate of the number of nodes per depth
static void probe(int N){double est[NS+1]={0};int reach[NS+1]={0};for(int q=0;q<N;q++){uint32_t left=(1u<<NS)-1;double w=1;int d=0;
  while(left){int bs=-1;size_t bn=1e9;for(int s=0;s<NS;s++)if(left>>s&1)if(lst[d][s].size()<bn){bn=lst[d][s].size();bs=s;}if(!bn)break;w*=bn;int ci=lst[d][bs][rg()%bn];const C&x=col[bs][ci];left&=~(1u<<bs);
    for(int s=0;s<NS;s++)if(left>>s&1){auto&o=lst[d+1][s];o.clear();for(int cj:lst[d][s])if(compat(x,bs,col[s][cj],s))o.push_back(cj);}d++;est[d]+=w;reach[d]++;}}
  printf("estimated partial solutions by depth:");for(int d=1;d<=NS;d++)printf(" %d:%.2e(%d)",d,est[d]/N,reach[d]);puts("");fflush(stdout);}
int main(int c,char**v){
  // data order(comma list) minZ budget timelimit maxPerStation outsol t0epoch files...
  Data D;D.load(v[1]);{std::stringstream ss(v[2]);std::string t;int i=0;while(std::getline(ss,t,',')){ord_[i]=atoi(t.c_str())-1;pos_[ord_[i]]=i;i++;}if(i!=NS)return 1;}
  inc=lrint(atof(v[3])*1e6)-1;budget=atof(v[4]);tl=atof(v[5]);size_t mx=atol(v[6]);t0g=now();double ep=atof(v[8]);
  double Zt=atof(v[3]);double lamr[R];{const char*ef=getenv("REF");FILE*f=fopen(ef,"r");Sched q;double val;if(fscanf(f,"%lf",&val)!=1)return 1;for(int i=0;i<NS;i++){if(fscanf(f,"%d",&q.ord[i])!=1)return 1;q.ord[i]--;}q.cut[0]=-GAP;q.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&q.cut[i])!=1)return 1;fclose(f);LP lp(D);double zz=lp.solve(q,-1,1e-7);for(int a=0;a<NA;a++)pa[a]=lp.p[a];for(int r=0;r<R;r++)lamr[r]=lp.lam[r];printf("reference LP %.5f\n",zz);}
  std::unordered_set<uint64_t> seen[NS];std::mt19937_64 zr(999);std::vector<uint64_t> z(D.all.size());for(auto&q:z)q=zr();
  for(int f=9;f<c;f++){std::ifstream in(v[f]);std::string l;while(std::getline(in,l)){std::stringstream ss(l);int s;double ex;C x;memset(x.b,0,sizeof x.b);ss>>s>>ex>>x.t0>>x.t1;s--;std::vector<int> I;int id;double M[3]={0,0,0};uint64_t h=0;while(ss>>id){I.push_back(id);h+=z[id];const Opp&o=D.all[id];x.b[o.a>>6]|=1ull<<(o.a&63);for(int j=0;j<3;j++)M[j]+=o.m[j];}
    if(!seen[s].insert(h).second)continue;x.val=lrint(std::min(M[0],std::min(M[1],M[2]))*1e6);{double e=0;for(int id:I)e+=pa[D.all[id].a];for(int j=0;j<3;j++)e-=lamr[3*s+j]*Zt;x.ex=e;}if(x.ex>budget)continue;if(x.val<=inc)continue;x.ref=ids.size();ids.push_back(I);col[s].push_back(x);}}
  uint32_t left=(1u<<NS)-1;for(int s=0;s<NS;s++){std::sort(col[s].begin(),col[s].end(),[](const C&a,const C&b){return a.ex<b.ex;});if(col[s].size()>mx)col[s].resize(mx);printf("st %d: %zu  ",s+1,col[s].size());}puts("");
  // arc-consistency style pruning: drop loads that have no compatible partner at some other station
  for(int s=0;s<NS;s++){lst[0][s].resize(col[s].size());for(size_t i=0;i<col[s].size();i++)lst[0][s][i]=i;}
  for(int pass=0;pass<3;pass++){size_t rem=0;for(int s=0;s<NS;s++){std::vector<int> k;for(int i:lst[0][s]){bool ok=true;for(int r=0;r<NS&&ok;r++)if(r!=s){bool any=false;for(int j:lst[0][r])if(compat(col[s][i],s,col[r][j],r)){any=true;break;}ok=any;}if(ok)k.push_back(i);}rem+=lst[0][s].size()-k.size();lst[0][s]=k;}if(!rem)break;}
  printf("after pruning:");for(int s=0;s<NS;s++)printf(" %zu",lst[0][s].size());printf(" (%.1fs)\n",now()-t0g);fflush(stdout);
  if(getenv("PROBE")){probe(atoi(getenv("PROBE")));return 0;}
  uint64_t z6[6]={0};if(getenv("RESTART")){nlim=atol(getenv("RESTART"));noise=getenv("NOISE")?atof(getenv("NOISE")):0.002;rg.seed(getenv("SEED")?atoi(getenv("SEED")):1);long rs=0;int hist[NS+1]={0};while(!timeout_){nstart=nodes;maxd=0;dfs(0,left,0,z6);hist[maxd]++;rs++;}printf("restarts %ld max depth histogram:",rs);for(int i=0;i<=NS;i++)printf(" %d:%d",i,hist[i]);puts("");}
  else dfs(0,left,0,z6);printf("%s nodes %.2fM time %.1f best %.6f%s\n",timeout_?"TIMEOUT":"COMPLETE",nodes/1e6,now()-t0g,found?inc*1e-6:0.0,timeout_?"":" (proved optimal over the pool)");
  if(found){FILE*o=fopen(v[7],"a");fprintf(o,"%.6f 0 0 0 %.3f %.3f %lu",inc*1e-6,now()-ep,now()-t0g,(unsigned long)nodes);for(int i=0;i<NS;i++)fprintf(o," %d",ord_[i]+1);for(int s=0;s<NS;s++)for(int id:ids[col[s][bestc[s]].ref]){const Opp&w=D.all[id];fprintf(o," %d:%d:%d",w.a+1,w.s+1,w.o);}fprintf(o,"\n");fclose(o);}
}
