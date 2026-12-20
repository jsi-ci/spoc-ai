// Enumerate distinct window patterns around a reference schedule. For each boundary only maximal
// (last arrival of station i, first arrival of station i+1) pairs over "relevant" opportunities
// (small reduced cost) are distinct. Combinations are ranked by their LP bound.
#include "lp.hpp"
#include <map>
#include <set>
int main(int c,char**v){ // data ref idx rcmax range_ms minLP maxout out
  Data D;D.load(v[1]);FILE*f=fopen(v[2],"r");int idx=atoi(v[3]);Sched s;double val;for(int k=0;k<=idx;k++){if(fscanf(f,"%lf",&val)!=1)return 1;for(int i=0;i<NS;i++){if(fscanf(f,"%d",&s.ord[i])!=1)return 1;s.ord[i]--;}s.cut[0]=-GAP;s.cut[NS]=TMAX;for(int i=1;i<NS;i++)if(fscanf(f,"%d",&s.cut[i])!=1)return 1;}fclose(f);
  double rcm=atof(v[4]);int rg=atoi(v[5]);double mn=atof(v[6]);size_t mo=atol(v[7]);LP lp(D);double z0=lp.solve(s,-1,1e-6);std::vector<double> p(lp.p,lp.p+NA),lam(lp.lam,lp.lam+R);lp.keepDual();
  std::vector<std::vector<int>> E(NS);
  for(int i=0;i<NS-1;i++){int a=s.ord[i],b=s.ord[i+1];std::vector<int> ea,eb;auto rel=[&](int st,std::vector<int>&o){for(int id:D.bySt[st]){const Opp&q=D.all[id];if(abs(q.t-s.cut[i+1])>rg+1500)continue;double r=p[q.a];for(int j=0;j<3;j++)r-=lam[3*st+j]*q.m[j];if(r<rcm)o.push_back(q.t);}};rel(a,ea);rel(b,eb);
    std::map<int,int> best;for(int e:ea){if(abs(e-s.cut[i+1])>rg)continue;auto it=std::lower_bound(eb.begin(),eb.end(),e+GAP);int bb=it==eb.end()?1<<29:*it;best[bb]=std::max(best[bb],e);}
    for(auto&k:best)E[i].push_back(k.second);
    std::vector<int> keep;printf("boundary %d|%d:",a+1,b+1);for(int e:E[i]){Sched q=s;q.cut[i+1]=e;double z=q.ok()?lp.solve(q,-1,1e-5):0;if(z>=mn){keep.push_back(e);printf(" %d(%.4f)",e,z);}}puts("");E[i]=keep;}
  std::vector<std::pair<double,Sched>> out;long n=0;double pr=1;for(int i=0;i<NS-1;i++)pr*=E[i].size();printf("ref LP %.5f, product %.0f\n",z0,pr);
  // breadth over boundaries: keep partial choices (others at reference) whose LP stays above the limit - small margin
  std::vector<Sched> L{s};for(int i=0;i<NS-1;i++){std::vector<Sched> N;for(auto&q:L)for(int e:E[i]){Sched x=q;x.cut[i+1]=e;if(!x.ok())continue;double z=lp.solve(x,mn-0.002,1e-4);n++;if(z>=mn-0.002)N.push_back(x);}L.swap(N);printf("after boundary %d: %zu\n",i+1,L.size());fflush(stdout);if(L.size()>400000)break;}
  for(auto&x:L){double z=lp.solve(x,-1,1e-5);if(z>=mn)out.push_back({z,x});}
  std::sort(out.begin(),out.end(),[](auto&a,auto&b){return a.first>b.first;});printf("patterns %zu, LPs %ld\n",out.size(),n);if(out.size()>mo)out.resize(mo);
  FILE*o=fopen(v[8],"w");for(auto&q:out){fprintf(o,"%.6f",q.first);for(int i=0;i<NS;i++)fprintf(o," %d",q.second.ord[i]+1);for(int i=1;i<NS;i++)fprintf(o," %d",q.second.cut[i]);fprintf(o,"\n");}fclose(o);
}
