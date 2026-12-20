// Outer search: simulated annealing over (station order, 11 cut times).
// Objective: LP relaxation value (a true upper bound for any integer schedule
// using those windows). Every evaluation is written to a gz CSV log.
#include "lp.hpp"
#include <random>
#include <chrono>
#include <zlib.h>
#include <string>
typedef std::mt19937_64 Rng;
static double now(){return std::chrono::duration<double>(std::chrono::system_clock::now().time_since_epoch()).count();}
static const char*SC="123456789ABC";
int main(int c,char**v){
  // data seed runs evals T0 T1 t0epoch logprefix outfile [init file]
  Data D;D.load(v[1]); uint64_t seed=atoll(v[2]); int runs=atoi(v[3]); long NE=atol(v[4]); double T0=atof(v[5]),T1=atof(v[6]),ep=atof(v[7]);
  std::string lf=std::string(v[8])+".csv.gz"; gzFile g=gzopen(lf.c_str(),"ab4"); gzbuffer(g,1<<18);
  std::vector<Sched> init; if(c>10){FILE*f=fopen(v[10],"r");Sched s;double val;while(f&&fscanf(f,"%lf",&val)==1){for(int i=0;i<NS;i++){if(fscanf(f,"%d",&s.ord[i])!=1)break;s.ord[i]--;}s.cut[0]=-GAP;s.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&s.cut[i])!=1)break;init.push_back(s);}if(f)fclose(f);}
  LP lp(D); Rng rg(seed*7919+13); auto U=[&]{return std::uniform_real_distribution<double>(0,1)(rg);}; auto I=[&](int n){return (int)(rg()%n);};
  auto Nrm=[&]{return std::normal_distribution<double>(0,1)(rg);};
  for(int run=0;run<runs;run++){
    Sched cur; double len[NS];
    if(init.size()) cur=init[(run+seed)%init.size()];
    else {for(int i=0;i<NS;i++)cur.ord[i]=i;std::shuffle(cur.ord,cur.ord+NS,rg);cur.cut[0]=-GAP;cur.cut[NS]=TMAX;for(int i=1;i<NS;i++)cur.cut[i]=12000+(i-1)*6100;}
    for(int r=0;r<R;r++)lp.lam0[r]=1.0/R;
    auto logrow=[&](const Sched&s,double val,const char*st){char b[256];int n=snprintf(b,256,"%lu-%d,%.4f,",(unsigned long)seed,run,now()-ep);
      for(int i=0;i<NS;i++)b[n++]=SC[s.ord[i]]; b[n++]=',';for(int i=1;i<NS;i++)n+=snprintf(b+n,256-n,"%d%c",s.cut[i],i<NS-1?' ':',');n+=snprintf(b+n,256-n,"%.5f,%s\n",val,st);gzwrite(g,b,n);};
    double fc=lp.solve(cur); lp.keepDual(); logrow(cur,fc,"lp"); Sched best=cur; double fb=fc;
    const int NH=4; static double hist[8][R]; int nh=1,hp=0; memcpy(hist[0],lp.lam,sizeof lp.lam); long screened=0,solved=1;
    for(long e=1;e<NE;e++){
      double fr=(double)e/NE, T=T0*pow(T1/T0,fr); Sched s=cur; double sc=1500*pow(0.04,fr)+40; double r=U();
      if(r<0.34){int i=1+I(NS-1);s.cut[i]+=lrint(Nrm()*sc);}
      else if(r<0.46){int i=1+I(NS-2);int d=lrint(Nrm()*sc);s.cut[i]+=d;s.cut[i+1]+=d;}
      else if(r<0.58){int i=I(NS),j=I(NS);if(i>j)std::swap(i,j);if(i==j)continue;int d=lrint(Nrm()*sc);for(int q=i+1;q<=j;q++)s.cut[q]+=d;}
      else { for(int i=0;i<NS;i++)len[i]=s.hi(i)-s.lo(i); double w=U();
        auto rebuild=[&]{double tot=0;for(int i=0;i<NS;i++)tot+=len[i];double avail=TMAX-(NS-1)*GAP;int t=-GAP;for(int i=0;i<NS-1;i++){t+=GAP+lrint(len[i]*avail/tot);s.cut[i+1]=t;}};
        if(w<0.45){int i=I(NS-1);int j=i+1; if(U()<0.4){j=I(NS);} if(i==j)continue; std::swap(s.ord[i],s.ord[j]); if(U()<0.5){std::swap(len[i],len[j]);rebuild();}}
        else if(w<0.8){int i=I(NS),j=I(NS);if(i==j)continue;bool ml=U()<0.5;int o=s.ord[i];double L=len[i];
          if(i<j){for(int q=i;q<j;q++){s.ord[q]=s.ord[q+1];if(ml)len[q]=len[q+1];}}else for(int q=i;q>j;q--){s.ord[q]=s.ord[q-1];if(ml)len[q]=len[q-1];}
          s.ord[j]=o;if(ml){len[j]=L;rebuild();}}
        else if(w<0.9){int i=I(NS),j=I(NS);if(i>j)std::swap(i,j);if(i==j)continue;std::reverse(s.ord+i,s.ord+j+1);if(U()<0.5){std::reverse(len+i,len+j+1);rebuild();}}
        else {int a=I(NS),b=I(NS),d=I(NS);if(a==b||b==d||a==d)continue;int o=s.ord[a];s.ord[a]=s.ord[b];s.ord[b]=s.ord[d];s.ord[d]=o;}
      }
      if(!s.ok()){continue;}
      double thr=fc+T*log(U()+1e-300); lp.gather(s); bool scr=false; for(int h=0;h<nh&&!scr;h++) if(lp.dualBound(hist[h])<thr)scr=true;
      if(scr){screened++;continue;} solved++;
      double f=lp.solveGathered(thr,std::min(1e-3,T*0.05),60);
      bool rej=f<thr; logrow(s,f,rej&&lp.ub-lp.lb>1e-3?"ub":"lp");
      // remember this dual vector: it is a valid bound generator for later candidates
      {int slot=rej?1+(hp++%(NH-1)):0; memcpy(hist[slot],lp.lam,sizeof lp.lam); if(slot>=nh)nh=slot+1;}
      if(!rej){cur=s;fc=f;lp.keepDual();if(f>fb){fb=f;best=s;}}
    }
    fb=lp.solve(best,-1,1e-6);
    FILE*o=fopen(v[9],"a");fprintf(o,"%.6f",fb);for(int i=0;i<NS;i++)fprintf(o," %d",best.ord[i]+1);for(int i=1;i<NS;i++)fprintf(o," %d",best.cut[i]);fprintf(o,"\n");fclose(o);
    printf("seed %lu run %d best %.5f t %.1f solved %ld screened %ld :",(unsigned long)seed,run,fb,now()-ep,solved,screened);
    {FILE*q=fopen((std::string(v[8])+".counts").c_str(),"a");fprintf(q,"%lu-%d,%ld,%ld\n",(unsigned long)seed,run,solved,screened);fclose(q);}for(int i=0;i<NS;i++)printf(" %d",best.ord[i]+1);printf(" |");for(int i=1;i<NS;i++)printf(" %d",best.cut[i]);puts("");fflush(stdout);
  }
  gzclose(g);
}
