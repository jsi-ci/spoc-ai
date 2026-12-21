// NLP-refine search elites at their own departure radius/inclination. usage: refine elites.bin Lfile out.sols topPerDtBin dtlo dthi [geo] 
#include "ms.hpp"
#include "solio.hpp"
#include <chrono>
#include <map>
struct Rec{float l,tf,Om,om,C3m,dt,C3e,rp,inc,J;};
int main(int c,char**v){map<int,Elem> L;FILE*f=fopen(v[2],"r");int id;Elem o;while(fscanf(f,"%d %lf %lf %lf",&id,&o.a,&o.e,&o.i)==4)L[id]=o;fclose(f);
  int top=atoi(v[4]);double lo=atof(v[5]),hi=atof(v[6]);bool geo=c>7&&atoi(v[7]);int maxit=c>8?atoi(v[8]):40;
  vector<Rec>R;Rec r;f=fopen(v[1],"rb");while(fread(&r,sizeof r,1,f)==1)if((r.rp>9)==geo&&r.dt>=lo&&r.dt<hi)R.push_back(r);fclose(f);sort(R.begin(),R.end(),[](const Rec&a,const Rec&b){return a.J<b.J;});
  map<int,int> cnt;FILE*out=fopen(v[3],"a");auto t0=chrono::steady_clock::now();int n=0;map<int,double> b0,b1;
  for(auto&r:R){int b=(int)(r.dt/5);if(cnt[b]>=top)continue;cnt[b]++;Seed S{L[(int)r.l],r.tf,r.Om,r.om,r.C3m,r.dt};Sol s;if(!seed2sol(S,s))continue;MS m;m.load(s);int it=m.solve(maxit,0.1,1e-9,1e-6);if(m.cn>1e-7)continue;Sol q=m.dump();n++;double X=q.DV()/1e3-dvref(q.E,q.M);
    writeSol(out,(int)-1,(int)r.l,q,X);int b2=(int)(q.dt()/5);if(!b0.count(b)||r.J<b0[b])b0[b]=r.J;if(!b1.count(b2)||X<b1[b2])b1[b2]=X;}
  fclose(out);printf("refined %d in %.1fs\n",n,chrono::duration<double>(chrono::steady_clock::now()-t0).count());for(auto&k:b1)printf(" %d:%.3f/%.3f",k.first*5,b0.count(k.first)?b0[k.first]:9,k.second);printf("\n");}
