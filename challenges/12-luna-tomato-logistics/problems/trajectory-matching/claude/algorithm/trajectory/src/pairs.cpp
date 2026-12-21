// Optimise given (e,l) pairs. pairs file: e l c Dmax mode ; archive: solution file(s). Writes best solution per pair.
// usage: pairs pairs.txt archive.sols out.sols K part nparts [seed] [cur.sols]
#include "finish.hpp"
#include <chrono>
#include <map>
#include <array>
struct It{Sol S;double X;int l;};
int main(int c,char**v){string D=string(getenv("LUNA_DATA"))+"/";vector<Elem>Eo(400),Mo(400);for(int k=0;k<2;k++){FILE*f=fopen((D+(k?"Moon_orbits.txt":"Earth_orbits.txt")).c_str(),"r");char b[400];if(!fgets(b,400,f))return 1;int id;Elem o;while(fscanf(f,"%d %lf %lf %lf",&id,&o.a,&o.e,&o.i)==4)(k?Mo:Eo)[id]=o;fclose(f);}
  struct Pr{int e,l;double c,Dm;int mode;};vector<Pr>P;Pr p;FILE*f=fopen(v[1],"r");while(fscanf(f,"%d %d %lf %lf %d",&p.e,&p.l,&p.c,&p.Dm,&p.mode)==5)P.push_back(p);fclose(f);
  vector<It>A;{Sol S;double X;int e,l;f=fopen(v[2],"r");while(readSol(f,e,l,S,X)){X=S.DV()/1e3-dvref(S.E,S.M);A.push_back({S,X,l});}fclose(f);}
  int K=atoi(v[4]),part=atoi(v[5]),np=atoi(v[6]);mt19937_64 g(c>7?atoi(v[7]):1);auto U=[&](){return uniform_real_distribution<double>(0,1)(g);};
  map<pair<int,int>,Sol> cur;if(c>8&&(f=fopen(v[8],"r"))){Sol S;double X;int e,l;while(readSol(f,e,l,S,X))cur[{e,l}]=S;fclose(f);}
  FILE*out=fopen(v[3],"a");FILE*csv=fopen((string(v[3])+".csv").c_str(),"a");long nev=0;if(ftell(csv)==0)fprintf(csv,"eval,e_id,l_id,rate_kg_per_day,seed_dt_days,impulses,dV_m_per_s,flight_time_days,mass_kg,delivered_kg,elapsed_s\n");auto t0=chrono::steady_clock::now();
  for(size_t ip=part;ip<P.size();ip+=np){p=P[ip];Elem E=Eo[p.e],M=Mo[p.l];double rE=E.a*(1-E.e),rM=M.a*(1-M.e);bool geo=rE>3e7;double w=2*M_PI;(void)w;
    double best=-1;Sol bs;if(cur.count({p.e,p.l})){bs=cur[{p.e,p.l}];best=valueOf(bs,p.c);}double b0=best;
    vector<pair<double,int>> r;for(size_t k=0;k<A.size();k++){auto&a=A[k];double re=a.S.E.a*(1-a.S.E.e),rm=a.S.M.a*(1-a.S.M.e);if((re>3e7)!=geo)continue;double dt=a.S.dt();if(dt>p.Dm+6)continue;
        double dE=fabs(a.S.E.i-E.i),dM=fabs(a.S.M.i-M.i);double pen=0.015*dE+0.015*dM+0.004*fabs(re-rE)/1e6+(fabs(a.S.M.e-M.e)>0.2?0.008:0)+(fabs(rm-rM)>0.5e6?0.008:0);
        double X=a.X+pen;double dv=dvref(E,M)+X;double val=min(5000*exp(-dv*1e3/VEk)-500,(200-min(dt,p.Dm))*p.c);r.push_back({-val*(1+0.01*(p.mode==9?1:0))+6*U(),(int)k});}
    sort(r.begin(),r.end());if(p.mode==1){vector<pair<double,int>> G[3],o;for(auto&x:r){double d=A[x.second].S.dt();G[d<36?0:d<50?1:2].push_back(x);}for(size_t k=0;k<r.size();k++)for(int j=0;j<3;j++)if(k<G[j].size())o.push_back(G[j][k]);r=o;}int n=0,okc=0;vector<std::array<double,3>> tried;const double Tsn=2*M_PI/fabs(oms);
    for(auto&x:r){if(n>=K)break;auto&a=A[x.second];bool dup=false;double ph=fmod(fmod(a.S.t0,Tsn)+Tsn,Tsn),dtt=a.S.dt();for(auto&q:tried){double dp=fabs(q[1]-ph);dp=min(dp,Tsn-dp);dup|=fabs(q[0]-dtt)<0.8&&dp<0.12;}if(dup)continue;tried.push_back({dtt,ph,0.});n++;
      Sol S=a.S;if(!retarget(S,E,M))continue;okc++;remeshSol(S);double val=-1;Sol q=S;
      Sol u=S;if(!finish(u,1e4,p.Dm+20))continue;                      // unconstrained minimum-dV member of the family
      {Sol t=u;if(finish(t,p.c,p.Dm)){double vv=valueOf(t,p.c);if(vv>val){val=vv;q=t;}}}
      if(u.nimp==2&&p.c>4){int nd=1;V3 d;double pm=primerMax(u,nd,d);if(pm>1.01)for(double mg:{0.003,0.03}){Sol t=split(u,nd,d,mg);if(!finish(t,p.c,p.Dm))continue;double vv=valueOf(t,p.c);if(vv>val){val=vv;q=t;}}}
      if(u.nimp==3&&u.dv1.norm()*Vm<0.05){/* negligible third impulse kept: harmless */}
      if(val>0&&q.nimp==3&&q.dv1.norm()*Vm<12&&reduce3(q,p.c,p.Dm))val=valueOf(q,p.c);
      nev++;fprintf(csv,"%ld,%d,%d,%.3f,%.2f,%d,%.4f,%.5f,%.4f,%.4f,%.2f\n",nev,p.e,p.l,p.c,a.S.dt(),q.nimp,q.DV(),q.dt(),massOf(q),val,chrono::duration<double>(chrono::steady_clock::now()-t0).count());fflush(csv);
      if(getenv("VERB"))printf("   seed X %.4f dt %.1f iE %.2f nimp %d -> val %.2f X %.4f dt %.2f dv1 %.1f\n",a.X,a.S.dt(),a.S.E.i,a.S.nimp,val,q.DV()/1e3-dvref(q.E,q.M),q.dt(),q.nimp==3?q.dv1.norm()*Vm:0.);
      if(val>best){best=val;bs=q;}}
    if(best>0){double X=bs.DV()/1e3-dvref(bs.E,bs.M);if(best>b0+1e-6)writeSol(out,p.e,p.l,bs,X);fflush(out);printf("pair %zu e%d l%d mode%d c%.1f | tried %d ok %d | val %.2f (was %.2f) m %.2f X %.4f dt %.2f | t=%.0f\n",ip,p.e,p.l,p.mode,p.c,n,okc,best,b0,massOf(bs),X,bs.dt(),chrono::duration<double>(chrono::steady_clock::now()-t0).count());}
    else printf("pair %zu e%d l%d FAILED tried %d ok %d\n",ip,p.e,p.l,n,okc);fflush(stdout);}
}
