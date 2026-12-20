// Integer stage: joint parallel tempering over the actual assignment. The station order is fixed,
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

struct Best{double m;std::vector<int> x;double t;};
int main(int c,char**v){
  // data elite.txt seed firstIdx count seconds P Tmin Tmax margin t0epoch outprefix redmax slackms
  Data D;D.load(v[1]);uint64_t seed=atoll(v[3]);int first=atoi(v[4]),cnt=atoi(v[5]);double secs=atof(v[6]);int P=atoi(v[7]);double Tmin=atof(v[8]),Tmax=atof(v[9]),marg=atof(v[10]),ep=atof(v[11]);std::string pre=v[12];
  double redmax=c>13?atof(v[13]):0.02;int slackms=c>14?atoi(v[14]):600;double adapt=c>15?atof(v[15]):0.02;bool verb=c>16&&atoi(v[16]);
  std::vector<Sched> S;{FILE*f=fopen(v[2],"r");Sched s;double val;while(fscanf(f,"%lf",&val)==1){for(int i=0;i<NS;i++){if(fscanf(f,"%d",&s.ord[i])!=1)break;s.ord[i]--;}s.cut[0]=-GAP;s.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&s.cut[i])!=1)break;S.push_back(s);}fclose(f);}
  for(int q=first;q<first+cnt&&q<(int)S.size();q++){Sched s=S[q];LP lp(D);double zlp=lp.solve(s,-1,1e-6);
    std::vector<Int*> RP;std::vector<double> T(P),E(P);std::vector<std::vector<int>> opt(NA);size_t tot=0;
    for(int i=0;i<NS;i++){int st=s.ord[i];for(int id:D.bySt[st]){const Opp&o=D.all[id];if(o.t<s.lo(i)-slackms||o.t>s.hi(i)+slackms)continue;double val=0;for(int j=0;j<3;j++)val+=lp.lam[3*st+j]*o.m[j];if(lp.p[o.a]-val<redmax){opt[o.a].push_back(id);tot++;}}}
    std::vector<int> act;for(int a=0;a<NA;a++)if(opt[a].size())act.push_back(a);
    double Z=zlp-marg;
    for(int p=0;p<P;p++){Int*A=new Int(D,seed*1000003+q*101+p);RP.push_back(A);A->pw=2;A->Z=Z;A->opt=opt;for(int i=0;i<NS;i++){A->ord[i]=s.ord[i];A->pos[s.ord[i]]=i;}
      for(int a=0;a<NA;a++){int b=-1;double bx=lp.u[a];for(int k=lp.st[a];k<lp.st[a+1];k++)if(lp.x[k]>bx){bx=lp.x[k];b=lp.oi[k];}A->cur[a]=b;}
      A->recompute();E[p]=A->energy();T[p]=P>1?Tmin*pow(Tmax/Tmin,(double)p/(P-1)):Tmin;}
    double best=RP[0]->minM();std::vector<int> bs(RP[0]->cur,RP[0]->cur+NA);double t0=now(),tb=0;uint64_t mv=0,acc=0;X rx(seed+77);std::vector<long> sw(P),at(P);double lastv=t0;
    while(now()-t0<secs){
      for(int p=0;p<P;p++){Int&A=*RP[p];double TT=T[p];double loc=-1;
        for(int it=0;it<20000;it++){mv++;int ty=A.rg.I(100);int as[3],ks[3],n=0;
          if(ty<15){int a=act[A.rg.I(act.size())];int k=A.opt[a][A.rg.I(A.opt[a].size())];if(k==A.cur[a])k=-1;as[0]=a;ks[0]=k;n=1;}
          else{int a=act[A.rg.I(act.size())];int k=A.opt[a][A.rg.I(A.opt[a].size())];if(k==A.cur[a])continue;int s2=D.all[k].s;if(A.mem[s2].empty())continue;
            int b=A.mem[s2][A.rg.I(A.mem[s2].size())];if(b==a)continue;as[0]=a;ks[0]=k;as[1]=b;int s1=A.cur[a]>=0?D.all[A.cur[a]].s:-1;const auto&ob=A.opt[b];if(ob.empty())continue;int k2;
            if(ty<60){if(s1<0)k2=-1;else{int st0=A.rg.I(ob.size());k2=-2;for(size_t z=0;z<ob.size();z++){int kk=ob[(st0+z)%ob.size()];if(D.all[kk].s==s1&&kk!=A.cur[b]){k2=kk;break;}}if(k2==-2)continue;}ks[1]=k2;n=2;}
            else{k2=ob[A.rg.I(ob.size())];if(k2==A.cur[b])continue;ks[1]=k2;n=2;int s3=D.all[k2].s;
              if(s3!=s1&&s3!=s2&&!A.mem[s3].empty()&&ty>=70){int d=A.mem[s3][A.rg.I(A.mem[s3].size())];if(d==a||d==b)continue;const auto&od=A.opt[d];if(od.empty())continue;int k3=-2;if(s1<0)k3=-1;else{int st0=A.rg.I(od.size());for(size_t z=0;z<od.size();z++){int kk=od[(st0+z)%od.size()];if(D.all[kk].s==s1){k3=kk;break;}}if(k3==-2)continue;}as[2]=d;ks[2]=k3;n=3;}}}
          A.nd=0;for(int i=0;i<n;i++){A.add(A.cur[as[i]],-1);A.add(ks[i],1);}
          double dE=A.delta();if(dE>0&&A.rg.U()>=exp(-dE/TT))continue;
          bool ok=true;if(n==1){if(ks[0]>=0&&!A.fits(D.all[ks[0]]))continue;A.setopt(as[0],ks[0]);}
          else{int old[3];for(int i=0;i<n;i++)old[i]=A.cur[as[i]];for(int i=0;i<n;i++)A.setopt(as[i],-1);
            int i=0;for(;i<n;i++){if(ks[i]>=0&&!A.fits(D.all[ks[i]])){ok=false;break;}A.setopt(as[i],ks[i]);}
            if(!ok){for(int h=0;h<i;h++)A.setopt(as[h],-1);for(int h=0;h<n;h++)A.setopt(as[h],old[h]);continue;}}
          E[p]+=dE;acc++;
          double m=A.minM();if(m>best){best=m;for(int a=0;a<NA;a++)bs[a]=A.cur[a];tb=now()-t0;}
        }
        A.recompute();E[p]=A.energy();}
      if(best>Z-adapt&&adapt>0){Z=best+adapt;for(int p=0;p<P;p++){RP[p]->Z=Z;E[p]=RP[p]->energy();}}
      for(int p=0;p+1<P;p++){at[p]++;double d=(1/T[p]-1/T[p+1])*(E[p]-E[p+1]);if(d>=0||rx.U()<exp(d)){sw[p]++;std::swap(RP[p],RP[p+1]);std::swap(E[p],E[p+1]);}}
      if(verb&&now()-lastv>10){lastv=now();printf("  %.0fs best %.5f Z %.4f E:",lastv-t0,best,Z);for(int p=0;p<P;p++)printf(" %.1e",E[p]);printf(" sw");for(int p=0;p+1<P;p++)printf(" %.2f",(double)sw[p]/at[p]);puts("");fflush(stdout);}
    }
    Int&A=*RP[0];for(int a=0;a<NA;a++)A.cur[a]=bs[a];A.recompute();best=A.minM();bool bad=false;
    for(int i=0;i+1<NS;i++)if(A.mn[A.ord[i+1]]-A.mx[A.ord[i]]<GAP)bad=true; if(bad){printf("GAP VIOLATION\n");continue;}
    printf("idx %d LP %.5f int %.5f gap %.5f opts %zu moves %.1fM acc %.2f%% tbest %.1f Z %.4f\n",q,zlp,best,zlp-best,tot,mv/1e6,100.0*acc/mv,tb,Z);fflush(stdout);
    FILE*o=fopen((pre+".sol").c_str(),"a");fprintf(o,"%.6f %.6f %lu %d %.3f %.3f %lu",best,zlp,(unsigned long)seed,q,now()-ep,secs,(unsigned long)mv);for(int i=0;i<NS;i++)fprintf(o," %d",A.ord[i]+1);for(int a=0;a<NA;a++)if(bs[a]>=0)fprintf(o," %d:%d:%d",a+1,D.all[bs[a]].s+1,D.all[bs[a]].o);fprintf(o,"\n");fclose(o);
    for(auto*r:RP)delete r;
  }
}
