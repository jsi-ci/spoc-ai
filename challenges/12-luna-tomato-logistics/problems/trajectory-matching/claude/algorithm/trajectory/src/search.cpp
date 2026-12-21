// Massive random backward search: lunar orbit (tangential burn at periselene) -> backward in the BCP -> Earth perigee.
// MAP-Elites variant. J is stored as X = dV - [dV_dep(C3=-2) + dV_arr(C3=0)] (km/s).
// usage: search lfile(lines: id a e i) out.bin seed seconds dtmax C3lo C3hi perBin [in.bin ...]
#include "bcp.hpp"
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <chrono>
using namespace std;
struct Rng{uint64_t s[2];uint64_t next(){uint64_t a=s[0],b=s[1];s[0]=b;a^=a<<23;s[1]=a^b^(a>>17)^(b>>26);return s[1]+b;}double u(){return (next()>>11)*0x1.0p-53;}};
struct Orb{int id;double a,e,i;};
struct Rec{float l,tf,Om,om,C3m,dt,C3e,rp,inc,J;};  // rp in Mm, dt days, C3 km2/s2, inc rad
static const double KV=Vm/1e3; // km/s
int main(int c,char**v){
  vector<Orb>L;vector<int>idx(400,-1);FILE*f=fopen(v[1],"r");Orb o;while(fscanf(f,"%d %lf %lf %lf",&o.id,&o.a,&o.e,&o.i)==4){idx[o.id]=L.size();L.push_back(o);}fclose(f);
  Rng g;uint64_t seed=atoll(v[3]);g.s[0]=seed*0x9E3779B97F4A7C15ull+1;g.s[1]=seed*0xBF58476D1CE4E5B9ull+7;for(int i=0;i<20;i++)g.next();
  double secs=atof(v[4]),dtmax=atof(v[5])*DAY,C0=atof(v[6]),C1=atof(v[7]),dJ=0;int PB=atoi(v[8]);
  const double rtol=1e-9,atol=1e-10,Tsun=2*M_PI/fabs(oms);
  v8 y[6],k[13][6],yn[6],t,h;double tf[8];Rec cur[8];int nst[8];bool done[8];double dv2[8];
  long nS=0,nTraj=0,nHit=0,nGeo=0,nKeep=0,nI[6]={0};
  auto T0=chrono::steady_clock::now();
  vector<double> bestJ(41,9),bestG(41,9);
  const int ND=46,NI=9,NB=ND*NI*2;vector<vector<Rec>> El(NB);vector<int> act; // elites: dt 4d x inc 10deg x {LEO,GEO}
  auto bin=[&](const Rec&R){int d=min(ND-1,(int)(R.dt/4)),i=min(NI-1,(int)(R.inc/(M_PI/18)));return (d*NI+i)*2+(R.rp>9);};
  auto ins=[&](const Rec&R){int b=bin(R);auto&V=El[b];if((int)V.size()>=PB&&R.J>=V.back().J)return false;
    for(auto&x:V)if(fabs(x.tf-R.tf)<2e-3&&fabs(x.dt-R.dt)<0.3&&fabs(x.C3m-R.C3m)<2e-3&&fabs(x.rp-R.rp)<0.3&&fabs(x.inc-R.inc)<0.05){if(R.J<x.J){x=R;sort(V.begin(),V.end(),[](const Rec&a,const Rec&b){return a.J<b.J;});}return false;}
    if(V.empty())act.push_back(b);V.push_back(R);sort(V.begin(),V.end(),[](const Rec&a,const Rec&b){return a.J<b.J;});if((int)V.size()>PB)V.pop_back();return true;};
  for(int k=9;k<c;k++){FILE*fi=fopen(v[k],"rb");Rec R;while(fi&&fread(&R,sizeof R,1,fi)==1)if(idx[(int)R.l]>=0&&R.dt*DAY<=dtmax)ins(R);if(fi)fclose(fi);}
  vector<double> ref(L.size());for(size_t j=0;j<L.size();j++){double r=L[j].a*(1-L[j].e);ref[j]=(sqrt(2*MUM/r)-sqrt(MUM*(2/r-1/L[j].a)))/1e3;}
  auto init=[&](int q){
    int li=g.next()%L.size();double C3=C0+(C1-C0)*g.u();double Om=2*M_PI*g.u(),om=2*M_PI*g.u();tf[q]=Tsun*g.u();
    if(act.size()>5&&g.u()<0.7){auto&V=El[act[g.next()%act.size()]];const Rec&R=V[min((size_t)(V.size()*g.u()*g.u()),V.size()-1)];double sg=pow(10.,-4+3.5*g.u());auto ga=[&](){return sqrt(-2*log(g.u()+1e-300))*cos(2*M_PI*g.u());};
      if(g.u()<0.7)li=idx[(int)R.l];C3=R.C3m+0.3*sg*ga();Om=R.Om+sg*ga();om=R.om+sg*ga();tf[q]=fmod(R.tf+sg*ga()+Tsun,Tsun);if(C3<-0.4)C3=-0.4;}
    const Orb&b=L[li];
    double s[6];el2rot(b.a/Lm,b.e,b.i,Om,om,0,gM,1-mu,s);double r=b.a*(1-b.e);
    double r_[6];rot2rel(s,1-mu,r_);double vo=sqrt(r_[3]*r_[3]+r_[4]*r_[4]+r_[5]*r_[5]);double vh=sqrt(C3*1e6+2*MUM/r)/Vm;
    double fac=vh/vo;s[3]+=r_[3]*(fac-1);s[4]+=r_[4]*(fac-1);s[5]+=r_[5]*(fac-1);
    dv2[q]=(vh-vo)*KV-ref[li];cur[q].l=b.id;cur[q].tf=tf[q];cur[q].Om=Om;cur[q].om=om;cur[q].C3m=C3;
    for(int j=0;j<6;j++)y[j][q]=s[j];t[q]=tf[q];h[q]=-1e-4;nst[q]=0;done[q]=false;nTraj++;};
  for(int q=0;q<8;q++)init(q);
  rhs8(y,t,k[0]);
  while(true){
    v8 err=step8(y,t,h,k,yn,rtol,atol);nS++;
    bool re=false;
    for(int q=0;q<8;q++){
      double er=err[q];double fac=er>0?0.9*pow(er,-0.125):5;if(!(fac>0.2))fac=0.2;if(fac>5)fac=5;
      if(!(er<1)){h[q]*=min(fac,1.0);nst[q]++;if(nst[q]>1500){init(q);re=true;}continue;}
      for(int j=0;j<6;j++){y[j][q]=yn[j][q];k[0][j][q]=k[12][j][q];}
      t[q]+=h[q];h[q]*=fac;nst[q]++;double el=tf[q]-t[q];
      if(-h[q]>0.3)h[q]=-0.3;
      double s[6]={y[0][q],y[1][q],y[2][q],y[3][q],y[4][q],y[5][q]};
      double xe=s[0]+mu,xm=s[0]-(1-mu),yz=s[1]*s[1]+s[2]*s[2];double r1=xe*xe+yz,r2=xm*xm+yz;
      bool stop=false;
      if(el>dtmax||r1>25){stop=true;nI[0]++;}
      else if(nst[q]>800){stop=true;nI[1]++;}
      else if(r2<0.03*0.03&&nst[q]>12){ // near the Moon: osculating periselene impact check when approaching (backward)
        double p[6];rot2rel(s,1-mu,p);double rv=p[0]*p[3]+p[1]*p[4]+p[2]*p[5];
        if(rv>0){double r=sqrt(r2),v2=p[3]*p[3]+p[4]*p[4]+p[5]*p[5];double h2=r2*v2-rv*rv,E=v2/2-gM/r;double e=sqrt(max(0.,1+2*E*h2/(gM*gM)));double rp=h2/gM/(1+e);if(rp<RM_IMP*1.003){stop=true;nI[2]++;}}
      } else if(r1<0.15*0.15){
        double p[6];rot2rel(s,-mu,p);double rv=p[0]*p[3]+p[1]*p[4]+p[2]*p[5];
        if(rv>0){double r=sqrt(r1),v2=p[3]*p[3]+p[4]*p[4]+p[5]*p[5];double h2=r1*v2-rv*rv,E=v2/2-gE/r;double e=sqrt(max(0.,1+2*E*h2/(gE*gE)));double rp=h2/gE/(1+e)*Lm/1e6;
          if(rp<6.49){stop=true;nI[3]++;}
          else if(rp<8.4||(rp>41.8&&rp<43.2)){
            // time to perigee (Kepler)
            double a=-gE/(2*E),dtp=0;if(e<1){double cE=(1-r/a)/e;cE=max(-1.,min(1.,cE));double EE=acos(cE);dtp=(EE-e*sin(EE))*sqrt(a*a*a/gE);}else{double cH=(1-r/a)/e;double H=acosh(max(1.,cH));dtp=(e*sinh(H)-H)*sqrt(-a*a*a/gE);}
            double hz=p[0]*p[4]-p[1]*p[3];Rec R=cur[q];R.dt=(el+dtp)/DAY;R.C3e=2*E*KV*KV;R.rp=rp;R.inc=acos(max(-1.,min(1.,hz/sqrt(h2))));
            double mE=MUE/1e9;double vp=sqrt(max(0.,R.C3e+2*mE/(rp*1e3))),v0=sqrt(-2+2*mE/(rp*1e3));R.J=dv2[q]+vp-v0;
            if(R.dt*DAY<=dtmax&&R.inc<M_PI/2){int b=min(40,(int)(R.dt/5));if(rp<9){nHit++;bestJ[b]=min(bestJ[b],(double)R.J);}else{nGeo++;bestG[b]=min(bestG[b],(double)R.J);}
              if(ins(R))nKeep++;}
            if(rp<9)stop=true;else{ // avoid double counting of the same GEO passage: jump flag by requiring outgoing
              y[0][q]=y[0][q];}
          }}
      }
      if(stop){init(q);re=true;}
    }
    if(re)rhs8(y,t,k[0]);
    if((nS&4095)==0&&chrono::duration<double>(chrono::steady_clock::now()-T0).count()>secs)break;
  }
  FILE*out=fopen(v[2],"wb");for(auto&V:El)for(auto&R:V)fwrite(&R,sizeof R,1,out);fclose(out);double el=chrono::duration<double>(chrono::steady_clock::now()-T0).count();
  printf("traj %ld (%.0f/s) steps/traj %.0f hits %ld geo %ld kept %ld stop[tmax %ld steps %ld moon %ld earth %ld]\n",nTraj,nTraj/el,8.0*nS/nTraj,nHit,nGeo,nKeep,nI[0],nI[1],nI[2],nI[3]);
  printf("dt-bin(5d) best J LEO:");for(int b=0;b<40;b++)if(bestJ[b]<9)printf(" %d:%.3f",b*5,bestJ[b]);printf("\n best J GEO:");for(int b=0;b<40;b++)if(bestG[b]<9)printf(" %d:%.3f",b*5,bestG[b]);printf("\n");
}
