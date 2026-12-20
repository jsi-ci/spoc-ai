#include "lp.hpp"
#include <random>
#include <chrono>
int main(int c,char**v){Data D;D.load(v[1]);LP lp(D);std::mt19937 g(1);
 for(int it=0;it<5;it++){Sched s;for(int i=0;i<NS;i++)s.ord[i]=i;std::shuffle(s.ord,s.ord+NS,g);s.cut[0]=-GAP;s.cut[NS]=TMAX;
  for(int i=1;i<NS;i++)s.cut[i]=12000+(i-1)*6100; 
  auto t0=std::chrono::steady_clock::now(); double r=0;for(int q=0;q<200;q++)r=lp.solve(s); double el=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
  printf("%.6f %.6f it %d K %d us %.1f |",r,lp.lb,lp.iters,lp.K,el/200*1e6);for(int i=0;i<NS;i++)printf(" %d",s.ord[i]+1);puts("");}
}
