// Integer stage: parallel tempering with guided ejection chains.
// State = complete assignment (every asteroid -> opportunity or unassigned) for a fixed station order.
// Windows are implied by the assigned arrival times; a gap of > 1 day between consecutive
// stations is enforced exactly, so window edges drift together with the assignment.
// Energy = sum over the 36 (station, material) rows of max(0, Z - mass)^2, with Z slightly above the incumbent.
#include "lp.hpp"
#include <random>
#include <chrono>
#include <string>
#include <cstdint>
#include <unordered_map>
#include <unordered_set>
static double now(){return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();}
struct X{uint64_t s;X(uint64_t q){s=q*0x9E3779B97F4A7C15ull+88172645463325252ull;for(int i=0;i<20;i++)n();}inline uint32_t n(){s^=s<<13;s^=s>>7;s^=s<<17;return s>>32;}inline int I(int m){return ((uint64_t)n()*m)>>32;}inline float U(){return (n()|1)*(1.0f/4294967296.0f);}};
struct O2{int s,t,a,id;int m[3];};
static const int CAP=72;
#ifndef PW
#define PW 2
#endif
// penalty of a deficit of x micro-units; scaled so that a deficit of 0.01 always costs 1e-4*1e12
static inline float pf(float x){
#if PW==2
  return x*x;
#elif PW==3
  return x*x*x*1e-4f;
#else
  return x*x*x*x*1e-8f;
#endif
}
struct Prob{std::vector<O2> op;std::vector<std::vector<int>> opt;int ord[NS],pos[NS];std::vector<int> act;};
struct St{
  uint32_t touched=0;
  const Prob*P;X rg;alignas(64) int mm[NS][3][CAP];int who[NS][CAP];int tt[NS][CAP];int cnt[NS];int idx[NA];int cur[NA];int M[NS][3];float Es[NS];double E;int Z;
  int mn[NS],mx[NS],mn2[NS],mx2[NS];
  St(uint64_t s):rg(s){}
  inline float en(int a,int b,int c)const{float x=std::max(0,Z-a),y=std::max(0,Z-b),z=std::max(0,Z-c);return pf(x)+pf(y)+pf(z);}
  void ext(int s){int a=1<<29,a2=1<<29,b=-(1<<29),b2=-(1<<29);for(int i=0;i<cnt[s];i++){int t=tt[s][i];if(t<a){a2=a;a=t;}else if(t<a2)a2=t;if(t>b){b2=b;b=t;}else if(t>b2)b2=t;}mn[s]=a;mn2[s]=a2;mx[s]=b;mx2[s]=b2;}
  void rem(int a){int k=cur[a];if(k<0)return;const O2&o=P->op[k];int s=o.s,i=idx[a],l=--cnt[s];for(int j=0;j<3;j++){mm[s][j][i]=mm[s][j][l];M[s][j]-=o.m[j];}tt[s][i]=tt[s][l];int w=who[s][l];who[s][i]=w;idx[w]=i;cur[a]=-1;if(o.t<=mn2[s]||o.t>=mx2[s])ext(s);}
  void ins(int a,int k){if(k<0)return;const O2&o=P->op[k];int s=o.s,l=cnt[s]++;for(int j=0;j<3;j++){mm[s][j][l]=o.m[j];M[s][j]+=o.m[j];}tt[s][l]=o.t;who[s][l]=a;idx[a]=l;cur[a]=k;if(o.t<mn2[s]||o.t>mx2[s])ext(s);}
  void reE(){E=0;for(int s=0;s<NS;s++){Es[s]=en(M[s][0],M[s][1],M[s][2]);E+=Es[s];}}
  void load(const int*c){for(int s=0;s<NS;s++){cnt[s]=0;for(int j=0;j<3;j++)M[s][j]=0;ext(s);}for(int a=0;a<NA;a++)cur[a]=-1;for(int a=0;a<NA;a++)ins(a,c[a]);reE();}
  int minM()const{int m=1<<30;for(int s=0;s<NS;s++)for(int j=0;j<3;j++)m=std::min(m,M[s][j]);return m;}
  inline bool fits(const O2&o)const{int p=P->pos[o.s];if(p>0&&o.t<mx[P->ord[p-1]]+GAP)return false;if(p<NS-1&&o.t>mn[P->ord[p+1]]-GAP)return false;return true;}
  inline bool fits2(const O2&o)const{int p=P->pos[o.s];if(p>0&&o.t<mx2[P->ord[p-1]]+GAP)return false;if(p<NS-1&&o.t>mn2[P->ord[p+1]]-GAP)return false;return true;}
  // one chain; returns 1 if accepted
  int chain(float T,int maxlen){
    int as[10],ks[10],n=0;const auto&op=P->op;int a=P->act[rg.I(P->act.size())];const auto&oa=P->opt[a];int k=oa[rg.I(oa.size())];
    int s1=-1,m1[3]={0,0,0};if(cur[a]>=0){const O2&o=op[cur[a]];s1=o.s;for(int j=0;j<3;j++)m1[j]=o.m[j];}
    double dE=0;uint32_t vis=0;
    if(k==cur[a]){if(rg.I(4))return 0;as[0]=a;ks[0]=-1;n=1;dE=en(M[s1][0]-m1[0],M[s1][1]-m1[1],M[s1][2]-m1[2])-Es[s1];goto fin;}
    if(op[k].s==s1){const O2&o=op[k];as[0]=a;ks[0]=k;n=1;dE=en(M[s1][0]-m1[0]+o.m[0],M[s1][1]-m1[1]+o.m[1],M[s1][2]-m1[2]+o.m[2])-Es[s1];goto fin;}
    { int pend=-1,ps=-1; // pend: edge asteroid of station ps that must leave so that a window edge can move
    while(true){ // insert a via option k into station s
      const O2&o=op[k];int s=o.s;
      if(!fits(o)){ if(!fits2(o)||pend>=0)return 0;int p=P->pos[s];int lo=p>0&&o.t<mx[P->ord[p-1]]+GAP,hi=p<NS-1&&o.t>mn[P->ord[p+1]]-GAP;if(lo&&hi)return 0;
        ps=lo?P->ord[p-1]:P->ord[p+1];if(vis>>ps&1)return 0;int tv=lo?mx[ps]:mn[ps];for(int i=0;i<cnt[ps];i++)if(tt[ps][i]==tv){pend=who[ps][i];break;}
        if(pend==as[0]||pend==a){pend=-1;ps=-1;} }
      as[n]=a;ks[n]=k;n++;vis|=1u<<s;
      int b0=M[s][0]+o.m[0],b1=M[s][1]+o.m[1],b2=M[s][2]+o.m[2];
      int b;
      if(s==ps){int i=idx[pend];b=pend;dE+=en(b0-mm[s][0][i],b1-mm[s][1][i],b2-mm[s][2][i])-Es[s];pend=-1;ps=-1;if(n>=maxlen&&s1>=0&&0)return 0;}
      else{
      if(n>=maxlen||(pend<0&&rg.I(12)==0)){ // stop without ejection
        if(pend>=0)return 0;
        dE+=en(b0,b1,b2)-Es[s];if(s1>=0)dE+=en(M[s1][0]-m1[0],M[s1][1]-m1[1],M[s1][2]-m1[2])-Es[s1];goto fin;}
      float thr=Es[s]-T*logf(rg.U());int C=cnt[s];alignas(64) float ee[CAP];const int*p0=mm[s][0],*p1=mm[s][1],*p2=mm[s][2];int z0=Z-b0,z1=Z-b1,z2=Z-b2;
      for(int i=0;i<C;i++){float x=std::max(0,z0+p0[i]),y=std::max(0,z1+p1[i]),z=std::max(0,z2+p2[i]);ee[i]=pf(x)+pf(y)+pf(z);}
      int cand[CAP],nc=0;for(int i=0;i<C;i++){cand[nc]=i;nc+=ee[i]<=thr;}
      if(!nc)return 0;int i=cand[rg.I(nc)];
      if(pend>=0){ // prefer an ejected asteroid that can replace the edge asteroid
        int c2[CAP],n2=0;for(int z=0;z<nc;z++)for(int kk:P->opt[who[s][cand[z]]])if(op[kk].s==ps){c2[n2++]=cand[z];break;}
        if(n2)i=c2[rg.I(n2)];else if(n+2>maxlen)return 0;}
      b=who[s][i];dE+=ee[i]-Es[s];}
      const auto&ob=P->opt[b];
      if(pend>=0){int q=-1,c=0;for(int kk:ob)if(op[kk].s==ps&&rg.I(++c)==0)q=kk;if(q>=0&&ps!=s1){if(n>=7)return 0;a=b;k=q;continue;}}
      else if(s1<0){if(rg.I(2)||ob.size()<2){as[n]=b;ks[n]=-1;n++;goto fin;}}
      else {int q=-1;for(int kk:ob)if(op[kk].s==s1&&(q<0||rg.I(2)))q=kk;if(q>=0&&rg.I(5)<3){const O2&w=op[q];if(!fits2(w))return 0;as[n]=b;ks[n]=q;n++;dE+=en(M[s1][0]-m1[0]+w.m[0],M[s1][1]-m1[1]+w.m[1],M[s1][2]-m1[2]+w.m[2])-Es[s1];goto fin;}}
      if(ob.empty()||n>=7)return 0;int kk=ob[rg.I(ob.size())];int s3=op[kk].s;if(s3==s1||(vis>>s3&1))return 0;a=b;k=kk;
    } }
    fin:
    if(dE>0&&dE>-T*logf(rg.U()))return 0;
    int old[10];for(int i=0;i<n;i++)old[i]=cur[as[i]];for(int i=0;i<n;i++)rem(as[i]);
    int i=0;bool ok=true;for(;i<n;i++){if(ks[i]>=0&&!fits(op[ks[i]])){ok=false;break;}ins(as[i],ks[i]);}
    if(!ok){for(int h=0;h<i;h++)rem(as[h]);for(int h=0;h<n;h++)ins(as[h],old[h]);return 0;}
    touched=0;for(int h=0;h<n;h++){if(old[h]>=0)touched|=1u<<op[old[h]].s;if(ks[h]>=0)touched|=1u<<op[ks[h]].s;}
    double e=0;for(int s=0;s<NS;s++){Es[s]=en(M[s][0],M[s][1],M[s][2]);e+=Es[s];}E=e;return 1;
  }
};
// Pool of single-station loads ("columns") whose three masses all reach the target.
// ex = dual cost of the asteroids used minus the ideal dual cost of the target: by LP duality
// any complete solution at target Zt satisfies sum(ex) + unused dual value <= LP - Zt.
struct Col{float ex;int t0,t1;std::vector<int> ids;};
struct Pool{std::unordered_map<uint64_t,Col> c[NS];std::unordered_set<uint64_t> seen[NS];float lim[NS];size_t cap=40000;};
int main(int c,char**v){
  // data elite.txt seed firstIdx stride count seconds P Tmin Tmax Zoffset_from_incumbent t0epoch outprefix redmax slackms maxlen verbose [warm.sol]
  Data D;D.load(v[1]);uint64_t seed=atoll(v[3]);int first=atoi(v[4]),stride=atoi(v[5]),cnt=atoi(v[6]);double secs=atof(v[7]);int NP=atoi(v[8]);double Tmin=atof(v[9])*1e12,Tmax=atof(v[10])*1e12,off=atof(v[11]),ep=atof(v[12]);std::string pre=v[13];double redmax=atof(v[14]);int slackms=atoi(v[15]),maxlen=atoi(v[16]);bool verb=atoi(v[17]);double Zt=c>18?atof(v[18]):0;Pool pool;for(int i=0;i<NS;i++)pool.lim[i]=0.025f;if(c>19)pool.cap=atoi(v[19]);uint64_t zob[NA];{std::mt19937_64 zr(12345);for(int i=0;i<NA;i++)zob[i]=zr();} int ZtI=lrint(Zt*1e6);int Zfloor=c>20?lrint(atof(v[20])*1e6):0;
  std::vector<Sched> S;{FILE*f=fopen(v[2],"r");Sched s;double val;while(fscanf(f,"%lf",&val)==1){for(int i=0;i<NS;i++){if(fscanf(f,"%d",&s.ord[i])!=1)break;s.ord[i]--;}s.cut[0]=-GAP;s.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&s.cut[i])!=1)break;S.push_back(s);}fclose(f);}
  for(int it=0,q=first;it<cnt&&q<(int)S.size();it++,q+=stride){Sched s=S[q];LP lp(D);double zlp=lp.solve(s,-1,1e-6);Prob P;P.opt.resize(NA);
    for(int i=0;i<NS;i++){P.ord[i]=s.ord[i];P.pos[s.ord[i]]=i;}
    for(int i=0;i<NS;i++){int st=s.ord[i];for(int id:D.bySt[st]){const Opp&o=D.all[id];if(o.t<s.lo(i)-slackms||o.t>s.hi(i)+slackms)continue;double val=0;for(int j=0;j<3;j++)val+=lp.lam[3*st+j]*o.m[j];if(lp.p[o.a]-val<redmax){O2 w;w.s=st;w.t=o.t;w.a=o.a;w.id=id;for(int j=0;j<3;j++)w.m[j]=lrint(o.m[j]*1e6);P.opt[o.a].push_back(P.op.size());P.op.push_back(w);}}}
    for(int a=0;a<NA;a++)if(P.opt[a].size())P.act.push_back(a);
    int init[NA];for(int a=0;a<NA;a++){int b=-1;double bx=lp.u[a];for(int k=lp.st[a];k<lp.st[a+1];k++)if(lp.x[k]>bx){bx=lp.x[k];b=lp.oi[k];}init[a]=-1;if(b>=0)for(int k:P.opt[a])if(P.op[k].id==b)init[a]=k;}
    std::vector<St*> RP;std::vector<double> T(NP);int Z=std::max(Zfloor,(int)lrint((zlp-0.06+off)*1e6));
    for(int p=0;p<NP;p++){St*A=new St(seed*1000003+q*101+p);A->P=&P;A->Z=Z;A->load(init);RP.push_back(A);T[p]=NP>1?Tmin*pow(Tmax/Tmin,(double)p/(NP-1)):Tmin;}
    int best=RP[0]->minM();std::vector<int> bs(RP[0]->cur,RP[0]->cur+NA);double t0=now(),tb=0,lastv=t0;uint64_t mv=0,acc=0;X rx(seed+77);std::vector<long> sw(NP),at(NP);
    while(now()-t0<secs){
      for(int p=0;p<NP;p++){St&A=*RP[p];float TT=T[p];for(int i=0;i<4000;i++){mv++;if(A.chain(TT,maxlen)){acc++;int m=A.minM();if(m>best){best=m;std::copy(A.cur,A.cur+NA,bs.begin());tb=now()-t0;}
        if(ZtI&&p<NP*7/10)for(int s2=0;s2<NS;s2++)if((A.touched>>s2&1)&&A.M[s2][0]>=ZtI&&A.M[s2][1]>=ZtI&&A.M[s2][2]>=ZtI){
          uint64_t h=0;int n2=A.cnt[s2];for(int z=0;z<n2;z++)h+=zob[A.who[s2][z]]*(uint64_t)(P.op[A.cur[A.who[s2][z]]].id+1);
          if(!pool.seen[s2].insert(h).second)continue;if(pool.seen[s2].size()>3000000)pool.seen[s2].clear();
          int ids[CAP],M3[3]={A.M[s2][0],A.M[s2][1],A.M[s2][2]};for(int z=0;z<n2;z++)ids[z]=A.cur[A.who[s2][z]];
          std::sort(ids,ids+n2,[&](int x,int y){return lp.p[P.op[x].a]>lp.p[P.op[y].a];});
          double cost=0;int n3=0;for(int z=0;z<n2;z++){const O2&w=P.op[ids[z]];if(M3[0]-w.m[0]>=ZtI&&M3[1]-w.m[1]>=ZtI&&M3[2]-w.m[2]>=ZtI){for(int j=0;j<3;j++)M3[j]-=w.m[j];continue;}ids[n3++]=ids[z];cost+=lp.p[w.a];}
          for(int j=0;j<3;j++)cost-=lp.lam[3*s2+j]*Zt;if(cost>pool.lim[s2])continue;
          Col C;C.ex=cost;C.t0=1<<29;C.t1=0;h=0;for(int z=0;z<n3;z++){const O2&w=P.op[ids[z]];C.ids.push_back(w.id);C.t0=std::min(C.t0,w.t);C.t1=std::max(C.t1,w.t);h+=zob[w.a]*(uint64_t)(w.id+1);}
          auto&mp=pool.c[s2];mp.emplace(h,std::move(C));
          if(mp.size()>pool.cap*3/2){std::vector<float> e;for(auto&k:mp)e.push_back(k.second.ex);std::nth_element(e.begin(),e.begin()+pool.cap,e.end());float L=e[pool.cap];pool.lim[s2]=L;for(auto i2=mp.begin();i2!=mp.end();)if(i2->second.ex>L)i2=mp.erase(i2);else ++i2;}
        }}}}
      int Zn=std::max(Z,(int)(best+off*1e6));if(Zn!=Z){Z=Zn;for(auto*A:RP){A->Z=Z;A->reE();}}
      for(int p=0;p+1<NP;p++){at[p]++;double d=(1/T[p]-1/T[p+1])*(RP[p]->E-RP[p+1]->E);if(d>=0||rx.U()<exp(d)){sw[p]++;std::swap(RP[p],RP[p+1]);}}
      if(verb&&now()-lastv>15){lastv=now();printf("  %.0fs best %.6f Z %.4f E:",lastv-t0,best*1e-6,Z*1e-6);for(int p=0;p<NP;p++)printf(" %.1e",RP[p]->E*1e-12);printf(" sw");for(int p=0;p+1<NP;p++)printf(" %.2f",(double)sw[p]/at[p]);puts("");fflush(stdout);}
    }
    St&A=*RP[0];A.load(bs.data());bool bad=A.minM()!=best;for(int i=0;i+1<NS;i++)if(A.mn[P.ord[i+1]]-A.mx[P.ord[i]]<GAP)bad=true;if(bad){printf("INVALID\n");continue;}
    printf("idx %d LP %.5f int %.6f gap %.5f opts %zu chains %.1fM acc %.2f%% tbest %.1f |",q,zlp,best*1e-6,zlp-best*1e-6,P.op.size(),mv/1e6,100.0*acc/mv,tb);for(int i=0;i<NS;i++)printf(" %d",P.ord[i]+1);puts("");fflush(stdout);
    FILE*o=fopen((pre+".sol").c_str(),"a");fprintf(o,"%.6f %.6f %lu %d %.3f %.3f %lu",best*1e-6,zlp,(unsigned long)seed,q,now()-ep,secs,(unsigned long)mv);for(int i=0;i<NS;i++)fprintf(o," %d",P.ord[i]+1);for(int a=0;a<NA;a++)if(bs[a]>=0){const Opp&w=D.all[P.op[bs[a]].id];fprintf(o," %d:%d:%d",a+1,w.s+1,w.o);}fprintf(o,"\n");fclose(o);
    for(auto*r:RP)delete r;
  }
  if(ZtI){FILE*o=fopen((pre+".cols").c_str(),"w");for(int s=0;s<NS;s++){for(auto&k:pool.c[s]){const Col&C=k.second;fprintf(o,"%d %.6f %d %d",s+1,C.ex,C.t0,C.t1);for(int id:C.ids)fprintf(o," %d",id);fputc('\n',o);}fprintf(stderr,"station %d cols %zu lim %.4f\n",s+1,pool.c[s].size(),pool.lim[s]);}fclose(o);}
}
