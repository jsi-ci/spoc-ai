// Parallel tempering over (station order, cut times); same objective and moves as outer_sa.
#include "lp.hpp"
#include <random>
#include <chrono>
#include <zlib.h>
#include <string>
#include <map>
typedef std::mt19937_64 Rng;
static double now(){return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();}
static const char*SC="123456789ABC";
struct Rep{Sched s;double f;double hist[6][R];int nh,hp;double T;};
int main(int c,char**v){
  // data seed nrep Tmin Tmax seconds t0epoch logprefix outfile [initfile]
  Data D;D.load(v[1]);uint64_t seed=atoll(v[2]);int P=atoi(v[3]);double Tmin=atof(v[4]),Tmax=atof(v[5]),secs=atof(v[6]),ep=atof(v[7]);
  gzFile g=gzopen((std::string(v[8])+".csv.gz").c_str(),"ab4");gzbuffer(g,1<<18);
  LP lp(D);Rng rg(seed*104729+7);auto U=[&]{return std::uniform_real_distribution<double>(0,1)(rg);};auto I=[&](int n){return (int)(rg()%n);};auto Nrm=[&]{return std::normal_distribution<double>(0,1)(rg);};
  auto logrow=[&](const Sched&s,double val,const char*st){char b[256];int n=snprintf(b,256,"pt%lu,%.4f,",(unsigned long)seed,now()-ep);for(int i=0;i<NS;i++)b[n++]=SC[s.ord[i]];b[n++]=',';for(int i=1;i<NS;i++)n+=snprintf(b+n,256-n,"%d%c",s.cut[i],i<NS-1?' ':',');n+=snprintf(b+n,256-n,"%.5f,%s\n",val,st);gzwrite(g,b,n);};
  std::vector<Sched> init;if(c>10){FILE*f=fopen(v[10],"r");Sched s;double val;while(f&&fscanf(f,"%lf",&val)==1){for(int i=0;i<NS;i++){if(fscanf(f,"%d",&s.ord[i])!=1)break;s.ord[i]--;}s.cut[0]=-GAP;s.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&s.cut[i])!=1)break;init.push_back(s);}if(f)fclose(f);}
  std::vector<Rep> rp(P);long solved=0,screened=0;
  for(int p=0;p<P;p++){Rep&r=rp[p];if(init.size())r.s=init[p%init.size()];else{for(int i=0;i<NS;i++)r.s.ord[i]=i;std::shuffle(r.s.ord,r.s.ord+NS,rg);r.s.cut[0]=-GAP;r.s.cut[NS]=TMAX;for(int i=1;i<NS;i++)r.s.cut[i]=12000+(i-1)*6100;}
    for(int q=0;q<R;q++)lp.lam0[q]=1.0/R;r.f=lp.solve(r.s);solved++;logrow(r.s,r.f,"lp");memcpy(r.hist[0],lp.lam,sizeof lp.lam);r.nh=1;r.hp=0;r.T=P>1?Tmin*pow(Tmax/Tmin,(double)p/(P-1)):Tmin;}
  // best schedule per station order
  std::map<std::string,std::pair<double,Sched>> arch;double fb=0;double tst=now(),lastp=tst;std::vector<long> sw(P),st(P);
  auto record=[&](const Sched&s,double f){if(f<fb-0.12)return;std::string k;for(int i=0;i<NS;i++)k+=SC[s.ord[i]];auto it=arch.find(k);if(it==arch.end()||it->second.first<f)arch[k]={f,s};if(f>fb)fb=f;};
  while(now()-tst<secs){
    for(int p=0;p<P;p++){Rep&r=rp[p];double T=r.T;double sc=std::min(1500.0,40+T*12000);
      for(int mv=0;mv<60;mv++){Sched s=r.s;double len[NS];double q0=U();
        if(q0<0.34){int i=1+I(NS-1);s.cut[i]+=lrint(Nrm()*sc);}
        else if(q0<0.46){int i=1+I(NS-2);int d=lrint(Nrm()*sc);s.cut[i]+=d;s.cut[i+1]+=d;}
        else if(q0<0.58){int i=I(NS),j=I(NS);if(i>j)std::swap(i,j);if(i==j)continue;int d=lrint(Nrm()*sc);for(int q=i+1;q<=j;q++)s.cut[q]+=d;}
        else{for(int i=0;i<NS;i++)len[i]=s.hi(i)-s.lo(i);double w=U();
          auto rebuild=[&]{double tot=0;for(int i=0;i<NS;i++)tot+=len[i];double avail=TMAX-(NS-1)*GAP;int t=-GAP;for(int i=0;i<NS-1;i++){t+=GAP+lrint(len[i]*avail/tot);s.cut[i+1]=t;}};
          if(w<0.45){int i=I(NS-1);int j=i+1;if(U()<0.4)j=I(NS);if(i==j)continue;std::swap(s.ord[i],s.ord[j]);if(U()<0.5){std::swap(len[i],len[j]);rebuild();}}
          else if(w<0.8){int i=I(NS),j=I(NS);if(i==j)continue;bool ml=U()<0.5;int o=s.ord[i];double L=len[i];
            if(i<j){for(int q=i;q<j;q++){s.ord[q]=s.ord[q+1];if(ml)len[q]=len[q+1];}}else for(int q=i;q>j;q--){s.ord[q]=s.ord[q-1];if(ml)len[q]=len[q-1];}s.ord[j]=o;if(ml){len[j]=L;rebuild();}}
          else if(w<0.9){int i=I(NS),j=I(NS);if(i>j)std::swap(i,j);if(i==j)continue;std::reverse(s.ord+i,s.ord+j+1);if(U()<0.5){std::reverse(len+i,len+j+1);rebuild();}}
          else{int a=I(NS),b=I(NS),d=I(NS);if(a==b||b==d||a==d)continue;int o=s.ord[a];s.ord[a]=s.ord[b];s.ord[b]=s.ord[d];s.ord[d]=o;}}
        if(!s.ok())continue;double thr=r.f+T*log(U()+1e-300);lp.gather(s);bool scr=false;for(int h=0;h<r.nh&&!scr;h++)if(lp.dualBound(r.hist[h])<thr)scr=true;
        if(scr){screened++;continue;}solved++;memcpy(lp.lam0,r.hist[0],sizeof lp.lam0);
        double f=lp.solveGathered(thr,std::min(1e-3,T*0.05),60);bool rej=f<thr;logrow(s,f,rej&&lp.ub-lp.lb>1e-3?"ub":"lp");
        {int slot=rej?1+(r.hp++%5):0;memcpy(r.hist[slot],lp.lam,sizeof lp.lam);if(slot>=r.nh)r.nh=slot+1;}
        if(!rej){r.s=s;r.f=f;if(p<P/2)record(s,f);}
      }}
    for(int p=0;p+1<P;p++){st[p]++;double d=(1/rp[p].T-1/rp[p+1].T)*(rp[p+1].f-rp[p].f);if(d>=0||U()<exp(d)){sw[p]++;std::swap(rp[p],rp[p+1]);std::swap(rp[p].T,rp[p+1].T);}}
    if(now()-lastp>60){lastp=now();printf("pt%lu t %.0f best %.4f solved %ld scr %ld |",(unsigned long)seed,now()-ep,fb,solved,screened);for(auto&r:rp)printf(" %.3f",r.f);printf(" | sw");for(int p=0;p+1<P;p++)printf(" %.2f",(double)sw[p]/st[p]);puts("");fflush(stdout);}
  }
  std::vector<std::pair<double,Sched>> L;for(auto&k:arch)L.push_back(k.second);std::sort(L.begin(),L.end(),[](auto&a,auto&b){return a.first>b.first;});
  FILE*o=fopen(v[9],"a");for(size_t k=0;k<L.size()&&k<25;k++){auto&s=L[k].second;fprintf(o,"%.6f",lp.solve(s,-1,1e-6));for(int i=0;i<NS;i++)fprintf(o," %d",s.ord[i]+1);for(int i=1;i<NS;i++)fprintf(o," %d",s.cut[i]);fprintf(o,"\n");}fclose(o);
  FILE*q=fopen((std::string(v[8])+".counts").c_str(),"a");fprintf(q,"pt%lu,%ld,%ld\n",(unsigned long)seed,solved,screened);fclose(q);
  printf("pt%lu final %.5f :",(unsigned long)seed,L[0].first);for(int i=0;i<NS;i++)printf(" %d",L[0].second.ord[i]+1);printf(" |");for(int i=1;i<NS;i++)printf(" %d",L[0].second.cut[i]);puts("");gzclose(g);
}
