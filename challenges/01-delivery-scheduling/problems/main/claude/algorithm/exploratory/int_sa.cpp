// Integer stage: joint simulated annealing over the actual assignment. The station order is fixed,
// the windows are implied by the assigned arrival times and may drift (gap > 1 day always enforced).
#include "lp.hpp"
#include <random>
#include <chrono>
#include <string>
#include <cstdint>
static double now(){return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();}
struct X{uint64_t s;X(uint64_t q):s(q*0x9E3779B97F4A7C15ull+88172645463325252ull){}inline uint32_t n(){s^=s<<13;s^=s>>7;s^=s<<17;return s>>32;}inline int I(int m){return ((uint64_t)n()*m)>>32;}inline double U(){return n()*(1.0/4294967296.0);}};
struct Int{
  const Data&D;X rg;int ord[NS],pos[NS];std::vector<std::vector<int>> opt; // opt[a]: candidate option ids
  int cur[NA];double M[R];int mn[NS],mx[NS];double Z;int pw;double w[R];
  std::vector<int> mem[NS];int idx[NA];
  Int(const Data&d,uint64_t s):D(d),rg(s),opt(NA){for(int r=0;r<R;r++)w[r]=1;}
  inline double g(int r,double m)const{double d=Z-m;if(d<=0)return 0;if(pw==1)return d;if(pw==2)return d*d;if(pw==3)return d*d*d;return d*d*d*d;}
  double energy()const{double e=0;for(int r=0;r<R;r++)e+=g(r,M[r]);return e;}
  double minM()const{double m=1e9;for(int r=0;r<R;r++)m=std::min(m,M[r]);return m;}
  void ext(int s){mn[s]=1<<29;mx[s]=-(1<<29);for(int a:mem[s]){int t=D.all[cur[a]].t;mn[s]=std::min(mn[s],t);mx[s]=std::max(mx[s],t);}}
  void recompute(){for(int r=0;r<R;r++)M[r]=0;for(int s=0;s<NS;s++)mem[s].clear();for(int a=0;a<NA;a++)if(cur[a]>=0){const Opp&o=D.all[cur[a]];for(int j=0;j<3;j++)M[3*o.s+j]+=o.m[j];idx[a]=mem[o.s].size();mem[o.s].push_back(a);}for(int s=0;s<NS;s++)ext(s);}
  // limits for station s given the current neighbours
  inline bool fits(const Opp&o)const{int p=pos[o.s];if(p>0&&o.t<mx[ord[p-1]]+GAP)return false;if(p<NS-1&&o.t>mn[ord[p+1]]-GAP)return false;return true;}
  void setopt(int a,int k){int old=cur[a];if(old>=0){const Opp&o=D.all[old];for(int j=0;j<3;j++)M[3*o.s+j]-=o.m[j];auto&v=mem[o.s];int b=v.back();v[idx[a]]=b;idx[b]=idx[a];v.pop_back();}
    cur[a]=k;if(k>=0){const Opp&o=D.all[k];for(int j=0;j<3;j++)M[3*o.s+j]+=o.m[j];idx[a]=mem[o.s].size();mem[o.s].push_back(a);}
    if(old>=0){int s=D.all[old].s;int t=D.all[old].t;if(t==mn[s]||t==mx[s])ext(s);}if(k>=0){int s=D.all[k].s;int t=D.all[k].t;mn[s]=std::min(mn[s],t);mx[s]=std::max(mx[s],t);}}
  // delta energy for changing up to 3 asteroids
  int ds[8];double dm[8][3];int nd;
  inline void add(int k,double sg){if(k<0)return;const Opp&o=D.all[k];int i=0;for(;i<nd;i++)if(ds[i]==o.s)break;if(i==nd){ds[nd]=o.s;dm[nd][0]=dm[nd][1]=dm[nd][2]=0;nd++;}for(int j=0;j<3;j++)dm[i][j]+=sg*o.m[j];}
  inline double delta()const{double e=0;for(int i=0;i<nd;i++)for(int j=0;j<3;j++){int r=3*ds[i]+j;e+=g(r,M[r]+dm[i][j])-g(r,M[r]);}return e;}
};
int main(int c,char**v){
  // data elite.txt seed firstIdx count seconds_per pw T0 T1 margin ep outprefix
  Data D;D.load(v[1]);uint64_t seed=atoll(v[3]);int first=atoi(v[4]),cnt=atoi(v[5]);double secs=atof(v[6]);int pw=atoi(v[7]);double T0=atof(v[8]),T1=atof(v[9]),marg=atof(v[10]),ep=atof(v[11]);std::string pre=v[12];
  double redmax=c>13?atof(v[13]):0.02; int slackms=c>14?atoi(v[14]):600; int cyc=c>15?atoi(v[15]):1;
  std::vector<Sched> S;{FILE*f=fopen(v[2],"r");Sched s;double val;while(fscanf(f,"%lf",&val)==1){for(int i=0;i<NS;i++){if(fscanf(f,"%d",&s.ord[i])!=1)break;s.ord[i]--;}s.cut[0]=-GAP;s.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&s.cut[i])!=1)break;S.push_back(s);}fclose(f);}
  for(int q=first;q<first+cnt&&q<(int)S.size();q++){Sched s=S[q];LP lp(D);double zlp=lp.solve(s,-1,1e-6);
    Int A(D,seed*1000+q);A.pw=pw;for(int i=0;i<NS;i++){A.ord[i]=s.ord[i];A.pos[s.ord[i]]=i;}
    // start: largest LP weight
    for(int a=0;a<NA;a++){int b=-1;double bx=lp.u[a];for(int k=lp.st[a];k<lp.st[a+1];k++)if(lp.x[k]>bx){bx=lp.x[k];b=lp.oi[k];}A.cur[a]=b;}
    // candidate options: inside windows enlarged by slack, small reduced cost
    size_t tot=0;for(int i=0;i<NS;i++){int st=s.ord[i];for(int id:D.bySt[st]){const Opp&o=D.all[id];if(o.t<s.lo(i)-slackms||o.t>s.hi(i)+slackms)continue;double val=0;for(int j=0;j<3;j++)val+=lp.lam[3*st+j]*o.m[j];if(lp.p[o.a]-val<redmax){A.opt[o.a].push_back(id);tot++;}}}
    A.recompute();A.Z=zlp-marg;
    std::vector<int> act;for(int a=0;a<NA;a++)if(A.opt[a].size()>0)act.push_back(a);
    double best=A.minM();std::vector<int> bs(A.cur,A.cur+NA);double E=A.energy(),Emin=E;double t0=now(),el=0;double T=T0;uint64_t mv=0,acc=0;double tb=0;
    while(true){ if((mv&4095)==0){el=now()-t0;if(el>secs)break;{double fr=el/secs*cyc;fr-=floor(fr);T=T0*pow(T1/T0,fr);}}
      mv++;int ty=A.rg.I(100);int as[3],ks[3],n=0;
      if(ty<15){int a=act[A.rg.I(act.size())];int k=A.opt[a][A.rg.I(A.opt[a].size())];if(k==A.cur[a])k=-1;as[0]=a;ks[0]=k;n=1;}
      else { int a=act[A.rg.I(act.size())];int k=A.opt[a][A.rg.I(A.opt[a].size())];if(k==A.cur[a])continue;int s2=D.all[k].s;if(A.mem[s2].empty())continue;
        int b=A.mem[s2][A.rg.I(A.mem[s2].size())];if(b==a)continue;as[0]=a;ks[0]=k;as[1]=b;int s1=A.cur[a]>=0?D.all[A.cur[a]].s:-1;
        // b goes to a's old station (swap) or anywhere (chain)
        const auto&ob=A.opt[b];if(ob.empty())continue;int k2;
        if(ty<60){ if(s1<0)k2=-1;else{int st0=A.rg.I(ob.size());k2=-2;for(size_t z=0;z<ob.size();z++){int kk=ob[(st0+z)%ob.size()];if(D.all[kk].s==s1&&kk!=A.cur[b]){k2=kk;break;}}if(k2==-2)continue;}ks[1]=k2;n=2;}
        else {k2=ob[A.rg.I(ob.size())];if(k2==A.cur[b])continue;ks[1]=k2;n=2;int s3=D.all[k2].s;
          if(s3!=s1&&s3!=s2&&!A.mem[s3].empty()&&ty>=70){int d=A.mem[s3][A.rg.I(A.mem[s3].size())];if(d==a||d==b)continue;const auto&od=A.opt[d];if(od.empty())continue;int k3=-2;if(s1<0)k3=-1;else{int st0=A.rg.I(od.size());for(size_t z=0;z<od.size();z++){int kk=od[(st0+z)%od.size()];if(D.all[kk].s==s1){k3=kk;break;}}if(k3==-2)continue;}as[2]=d;ks[2]=k3;n=3;}}
      }
      A.nd=0;for(int i=0;i<n;i++){A.add(A.cur[as[i]],-1);A.add(ks[i],1);}
      double dE=A.delta();if(dE>0&&A.rg.U()>=exp(-dE/T))continue;
      bool ok=true;for(int i=0;i<n&&ok;i++)if(ks[i]>=0&&!A.fits(D.all[ks[i]]))ok=false;if(!ok)continue;
      int old[3];for(int i=0;i<n;i++)old[i]=A.cur[as[i]];
      for(int i=0;i<n;i++)A.setopt(as[i],ks[i]);
      if(n>1){ // new options could conflict with each other
        for(int i=0;i<n&&ok;i++)if(ks[i]>=0&&!A.fits(D.all[ks[i]]))ok=false;if(!ok){for(int i=0;i<n;i++)A.setopt(as[i],old[i]);continue;}}
      E+=dE;acc++;if((acc&0xfffff)==0){A.recompute();E=A.energy();}
      if(E<Emin)Emin=E;
      double m=A.minM();if(m>best){best=m;for(int a=0;a<NA;a++)bs[a]=A.cur[a];tb=el;if(best>=A.Z)A.Z=best+0.002,E=A.energy();}
    }
    for(int a=0;a<NA;a++)A.cur[a]=bs[a];A.recompute();best=A.minM();
    for(int i=0;i+1<NS;i++)if(A.mn[A.ord[i+1]]-A.mx[A.ord[i]]<GAP){printf("GAP VIOLATION\n");}
    printf("idx %d LP %.5f int %.5f gap %.5f opts %zu moves %.1fM acc %.2f%% Emin %.2e tbest %.1f Z %.4f\n",q,zlp,best,zlp-best,tot,mv/1e6,100.0*acc/mv,Emin,tb,A.Z);fflush(stdout);
    FILE*o=fopen((pre+".sol").c_str(),"a");fprintf(o,"%.6f %.6f %lu %d %.3f %.3f %lu",best,zlp,(unsigned long)seed,q,now()-ep,secs,(unsigned long)mv);for(int i=0;i<NS;i++)fprintf(o," %d",A.ord[i]+1);for(int a=0;a<NA;a++)if(bs[a]>=0)fprintf(o," %d:%d:%d",a+1,D.all[bs[a]].s+1,D.all[bs[a]].o);fprintf(o,"\n");fclose(o);
  }
}
