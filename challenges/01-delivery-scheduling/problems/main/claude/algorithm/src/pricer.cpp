// Exact pricing for one station: enumerate subsets of asteroids whose delivered masses all reach Z
// and whose dual cost is below a threshold. Depth-first search ordered by Lagrangian reduced cost.
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <cstdint>
#include <cstdio>
#include <unordered_set>
struct Op{int a,s,o,t;int m[3];};
static std::vector<Op> ops;static std::vector<int> byst[13];
extern "C" int load_opps(const char*fn){FILE*f=fopen(fn,"r");int na,n;if(!f||fscanf(f,"%d %d",&na,&n)!=2)return -1;ops.resize(n);for(int i=0;i<n;i++){Op&p=ops[i];if(fscanf(f,"%d %d %d %d %d %d %d",&p.a,&p.s,&p.o,&p.t,p.m,p.m+1,p.m+2)!=7)return -1;byst[p.s].push_back(i);}fclose(f);return n;}
struct Item{int a,nk;int id[6];double ml[6];double y,d;bool forced;};
static std::vector<Item> it;static std::vector<double> suf;static std::vector<double> sm[3];static double mu[3];static double thr;static long nodes,maxnodes;
struct Out{double c;std::vector<int> ids;};static std::vector<Out> outv;static size_t maxout;static int cur[400];static int ncur;static std::unordered_set<uint64_t> seen;
static int forcedAfter(int i){for(size_t q=i;q<it.size();q++)if(it[q].forced)return 1;return 0;}
static std::vector<char> fsuf;
static void rec(size_t i,double cost,double n0,double n1,double n2){
  if(++nodes>maxnodes)return;
  if(n0<=0&&n1<=0&&n2<=0&&!fsuf[i]){if(cost>=thr)return;
    outv.push_back({cost,std::vector<int>(cur,cur+ncur)});if(outv.size()>=2*maxout){std::nth_element(outv.begin(),outv.begin()+maxout,outv.end(),[](const Out&a,const Out&b){return a.c<b.c;});thr=std::min(thr,outv[maxout].c+1e-12);outv.resize(maxout);}return;}
  if(i==it.size())return;
  if(cost+mu[0]*n0+mu[1]*n1+mu[2]*n2+suf[i]>=thr)return;
  if(n0>sm[0][i]||n1>sm[1][i]||n2>sm[2][i])return;
  Item&t=it[i];double skip=0;int ord[7],no=0;double v[7];for(int k=0;k<t.nk;k++){v[no]=t.y-t.ml[k];ord[no]=k;no++;}if(!t.forced){v[no]=skip;ord[no]=-1;no++;}
  for(int x=1;x<no;x++)for(int z=x;z>0&&v[z]<v[z-1];z--){std::swap(v[z],v[z-1]);std::swap(ord[z],ord[z-1]);}
  for(int x=0;x<no;x++){int k=ord[x];if(k<0)rec(i+1,cost,n0,n1,n2);else{const Op&o=ops[t.id[k]];cur[ncur++]=t.id[k];rec(i+1,cost+t.y,n0-o.m[0],n1-o.m[1],n2-o.m[2]);ncur--;}}
}
// y: cost per asteroid (1..340); status: 0 free, 1 forced here, -1 banned. lo/hi: window breakpoints with costs.
// thr0: columns with total cost < thr0 are wanted. Output: flat ids with -1 separators; costs.
extern "C" int price(int s,int Z,const double*y,const int*status,int nlo,const int*lot,const double*loc,int nhi,const int*hit,const double*hic,double thr0,int maxo,long maxn,int*outids,int outcap,double*outc,long*nodesout,double*lbout,int*trunc){
  outv.clear();maxout=maxo;*trunc=0;long tot=0;double bestlb=1e9;double gthr=thr0;
  std::vector<Out> all;
  for(int A=0;A<nlo;A++)for(int B=0;B<nhi;B++){double base=loc[A]+hic[B];double T=gthr-base;if(T<=0||lot[A]>hit[B])continue;
    static int where[341];memset(where,-1,sizeof where);it.clear();double cap[3]={0,0,0};
    for(int id:byst[s]){const Op&o=ops[id];if(o.t<lot[A]||o.t>hit[B]||status[o.a]<0)continue;int w=where[o.a];if(w<0){w=where[o.a]=it.size();Item t;t.a=o.a;t.nk=0;t.y=y[o.a];t.forced=status[o.a]>0;it.push_back(t);}if(it[w].nk<6)it[w].id[it[w].nk++]=id;}
    int nf=0,need=0;for(int a=1;a<=340;a++)if(status[a]>0){need++;if(where[a]>=0)nf++;}if(nf<need)continue;
    for(auto&t:it)for(int j=0;j<3;j++){int m=0;for(int k=0;k<t.nk;k++)m=std::max(m,ops[t.id[k]].m[j]);cap[j]+=m;}
    if(cap[0]<Z||cap[1]<Z||cap[2]<Z)continue;
    // Lagrangian multipliers: maximise the concave dual in 3 dimensions with the ellipsoid method (masses in units of 1)
    double bm[3]={0,0,0},bl=-1e9;{double c[3]={0.1,0.1,0.1},E[3][3]={{0.25,0,0},{0,0.25,0},{0,0,0.25}};
      for(int q=0;q<420;q++){double g[3];int neg=-1;for(int j=0;j<3;j++)if(c[j]<0)neg=j;
        if(neg>=0){for(int j=0;j<3;j++)g[j]=j==neg?1:0;}
        else{double L=0;for(int j=0;j<3;j++){g[j]=Z*1e-6;L+=c[j]*Z*1e-6;}
          for(auto&t:it){double bv=1e9;int bk=-1;for(int k=0;k<t.nk;k++){const int*m=ops[t.id[k]].m;double v=t.y-1e-6*(c[0]*m[0]+c[1]*m[1]+c[2]*m[2]);if(v<bv){bv=v;bk=k;}}if(bv<0||t.forced){L+=bv;const int*m=ops[t.id[bk]].m;for(int j=0;j<3;j++)g[j]-=1e-6*m[j];}}
          if(L>bl){bl=L;for(int j=0;j<3;j++)bm[j]=c[j];}}
        double Eg[3],q0=0;for(int j=0;j<3;j++){Eg[j]=E[j][0]*g[0]+E[j][1]*g[1]+E[j][2]*g[2];q0+=g[j]*Eg[j];}if(q0<1e-20)break;double r=1/sqrt(q0);if(neg<0&&sqrt(q0)<1e-8)break;
        for(int j=0;j<3;j++)c[j]+=Eg[j]*r/4;for(int i=0;i<3;i++)for(int j=0;j<3;j++)E[i][j]=9.0/8*(E[i][j]-0.5*Eg[i]*Eg[j]*r*r);}}
    bestlb=std::min(bestlb,bl+base);if(bl>=T)continue;
    for(int j=0;j<3;j++)mu[j]=bm[j]*1e-6;
    for(auto&t:it){double bv=1e9;for(int k=0;k<t.nk;k++){const int*m=ops[t.id[k]].m;t.ml[k]=mu[0]*m[0]+mu[1]*m[1]+mu[2]*m[2];bv=std::min(bv,t.y-t.ml[k]);}t.d=bv;}
    std::sort(it.begin(),it.end(),[](const Item&a,const Item&b){if(a.forced!=b.forced)return a.forced;return fabs(a.d)>fabs(b.d);});
    size_t n=it.size();suf.assign(n+1,0);fsuf.assign(n+1,0);for(int j=0;j<3;j++)sm[j].assign(n+1,0);
    for(int i=n-1;i>=0;i--){suf[i]=suf[i+1]+(it[i].forced?it[i].d:std::min(0.0,it[i].d));fsuf[i]=fsuf[i+1]|it[i].forced;for(int j=0;j<3;j++){int m=0;for(int k=0;k<it[i].nk;k++)m=std::max(m,ops[it[i].id[k]].m[j]);sm[j][i]=sm[j][i+1]+m;}}
    outv.clear();thr=T;nodes=0;maxnodes=maxn;ncur=0;rec(0,0,Z,Z,Z);tot+=nodes;if(nodes>maxn)*trunc=1;
    for(auto&o:outv){o.c+=base;all.push_back(std::move(o));}
    if(all.size()>(size_t)maxo){std::nth_element(all.begin(),all.begin()+maxo,all.end(),[](const Out&a,const Out&b){return a.c<b.c;});gthr=std::min(gthr,all[maxo].c);all.resize(maxo);}
  }
  std::sort(all.begin(),all.end(),[](const Out&a,const Out&b){return a.c<b.c;});int p=0,n=0;
  for(auto&o:all){if(p+(int)o.ids.size()+1>outcap)break;for(int id:o.ids)outids[p++]=id;outids[p++]=-1;outc[n++]=o.c;}
  *nodesout=tot;*lbout=bestlb;return n;
}
