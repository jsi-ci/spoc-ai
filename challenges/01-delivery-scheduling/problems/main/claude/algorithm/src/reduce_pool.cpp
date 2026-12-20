// Pool reduction. For target Z keep, per station, only non-dominated loads: load c is dominated by d if
// contested(d) is a subset of contested(c) and window(d) lies inside window(c). "contested" = asteroid
// that occurs in pooled loads of at least two stations.
#include "lp.hpp"
#include <cstdint>
#include <string>
#include <fstream>
#include <sstream>
#include <unordered_set>
struct C{uint64_t b[6];int t0,t1,val,n;std::vector<int> ids;};
int main(int c,char**v){ // data Z out maxout_per_station files...
  Data D;D.load(v[1]);int Z=lrint(atof(v[2])*1e6);std::vector<C> P[NS];std::unordered_set<uint64_t> seen;
  for(int f=4;f<c;f++){std::ifstream in(v[f]);std::string l;while(std::getline(in,l)){std::istringstream ss(l);int s,id;double e;C x;memset(x.b,0,sizeof x.b);ss>>s>>e>>x.t0>>x.t1;double M[3]={0,0,0};uint64_t h=0;while(ss>>id){x.ids.push_back(id);uint64_t q=(id+1)*0x9E3779B97F4A7C15ull;q^=q>>31;q*=0xBF58476D1CE4E5B9ull;q^=q>>29;h+=q;const Opp&o=D.all[id];x.b[o.a>>6]|=1ull<<(o.a&63);for(int j=0;j<3;j++)M[j]+=o.m[j];}
    x.val=lrint(std::min(M[0],std::min(M[1],M[2]))*1e6);if(x.val<Z||!seen.insert(h).second)continue;P[s-1].push_back(x);}}
  uint64_t in1[6]={0},in2[6]={0};for(int s=0;s<NS;s++){uint64_t u[6]={0};for(auto&x:P[s])for(int i=0;i<6;i++)u[i]|=x.b[i];for(int i=0;i<6;i++){in2[i]|=in1[i]&u[i];in1[i]|=u[i];}}
  int nc=0;for(int i=0;i<6;i++)nc+=__builtin_popcountll(in2[i]);fprintf(stderr,"contested asteroids %d\n",nc);
  FILE*o=fopen(v[3],"w");size_t tot=0;
  for(int s=0;s<NS;s++){for(auto&x:P[s]){x.n=0;for(int i=0;i<6;i++){x.b[i]&=in2[i];x.n+=__builtin_popcountll(x.b[i]);}}
    std::sort(P[s].begin(),P[s].end(),[](const C&a,const C&b){if(a.n!=b.n)return a.n<b.n;if(a.t1-a.t0!=b.t1-b.t0)return a.t1-a.t0<b.t1-b.t0;return a.val>b.val;});
    std::vector<C*> K;for(auto&x:P[s]){bool dom=false;for(C*d:K){if((d->b[0]&~x.b[0])|(d->b[1]&~x.b[1])|(d->b[2]&~x.b[2])|(d->b[3]&~x.b[3])|(d->b[4]&~x.b[4])|(d->b[5]&~x.b[5]))continue;if(d->t0>=x.t0&&d->t1<=x.t1){dom=true;break;}}if(!dom)K.push_back(&x);}
    fprintf(stderr,"station %d: %zu -> %zu\n",s+1,P[s].size(),K.size());tot+=K.size();for(C*x:K){fprintf(o,"%d 0 %d %d",s+1,x->t0,x->t1);for(int id:x->ids)fprintf(o," %d",id);fputc('\n',o);}}
  fclose(o);fprintf(stderr,"total %zu\n",tot);
}
