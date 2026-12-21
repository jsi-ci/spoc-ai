// Partition-crossover annealing for weighted 3-D matching.
// incumbent B -> reheated copy X (short SA) -> connected components of the conflict graph on X^B are independent -> keep each component's better side.
// usage: pxsa instance alive.txt start.sol|- out.sol log.csv seed seconds [outerT] [Tlo Thi]
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <vector>
#include <string>
#include <chrono>
#include <algorithm>
using namespace std;typedef uint64_t u64;typedef long long ll;
struct Rng{u64 s[2];u64 next(){u64 a=s[0],b=s[1];s[0]=b;a^=a<<23;s[1]=a^b^(a>>17)^(b>>26);return s[1]+b;}double u(){return (next()>>11)*0x1.0p-53;}}g;
struct Tri{int n[3];int w;};
vector<Tri>t;vector<int>al;int N,ma;double lg[65536];
vector<int> st_,in_;
static void buildinc(){st_.assign(N+1,0);for(int k:al)for(int j:t[k].n)st_[j+1]++;for(int i=0;i<N;i++)st_[i+1]+=st_[i];in_.resize(3*ma);vector<int>p(st_.begin(),st_.end()-1),o=al;sort(o.begin(),o.end(),[&](int a,int b){return t[a].w>t[b].w;});for(int i:o)for(int j:t[i].n)in_[p[j]++]=i;}
// compound move annealing: force triple in, evict, greedy refill, Metropolis. sweeps = moves per alive triple
static ll anneal(vector<int>&occ,double sweeps,double Th,double Tl){ll cur=0;ll tot=(ll)(sweeps*ma)+1;double T=Th*1000;
  for(ll s=0;s<tot;s++){if((s&1023)==0)T=1000*Th*pow(Tl/Th,(double)s/tot);
    u64 x=g.next();int q=al[((x>>32)*(u64)ma)>>32];const Tri&z=t[q];if(occ[z.n[0]]==q)continue;
    int ev[3],ne=0,fn[9],nf=0;int dl=z.w;for(int j:z.n){int o=occ[j];if(o>=0){bool e_=false;for(int e=0;e<ne;e++)e_|=ev[e]==o;if(!e_){ev[ne++]=o;dl-=t[o].w;}}}
    double lim=T*lg[x&65535];if(ne==0){for(int j:z.n)occ[j]=q;cur+=dl;continue;}
    for(int e=0;e<ne;e++)for(int j:t[ev[e]].n)occ[j]=-1;for(int j:z.n)occ[j]=q;for(int e=0;e<ne;e++)for(int j:t[ev[e]].n)if(occ[j]<0)fn[nf++]=j;
    int ad[6],na=0;while(na<6){int bw=0,bi=-1;for(int i=0;i<nf;i++){int j=fn[i];if(occ[j]>=0)continue;for(int p=st_[j];p<st_[j+1];p++){int y=in_[p];const Tri&u=t[y];if(u.w<=bw)break;if(occ[u.n[0]]<0&&occ[u.n[1]]<0&&occ[u.n[2]]<0){bool isv=false;for(int e=0;e<ne;e++)isv|=ev[e]==y;if(isv)continue;bw=u.w;bi=y;break;}}}
      if(bi<0)break;for(int j:t[bi].n)occ[j]=bi;ad[na++]=bi;dl+=bw;}
    if(dl>=0||dl>=lim)cur+=dl;else{for(int e=0;e<na;e++)for(int j:t[ad[e]].n)occ[j]=-1;for(int j:z.n)occ[j]=-1;for(int e=0;e<ne;e++)for(int j:t[ev[e]].n)occ[j]=ev[e];}}
  return cur;}
vector<int> uf;static int fnd(int x){while(uf[x]!=x){uf[x]=uf[uf[x]];x=uf[x];}return x;}
// merge X into B; returns gain. components via shared nodes (each node touched by at most one triple of each solution)
static ll pmerge(vector<int>&B,const vector<int>&X,double oT,int&ncomp,int&nacc,int&big){
  static vector<int> stampcnt;static vector<ll> d;d.assign(N,0);uf.resize(N);for(int i=0;i<N;i++)uf[i]=i;static vector<int> sz;sz.assign(N,0);
  auto un=[&](int a,int b){a=fnd(a);b=fnd(b);if(a!=b)uf[a]=b;};
  for(int i=0;i<N;i++)if(B[i]!=X[i]){if(B[i]>=0){auto&z=t[B[i]];un(z.n[0],z.n[1]);un(z.n[0],z.n[2]);}if(X[i]>=0){auto&z=t[X[i]];un(z.n[0],z.n[1]);un(z.n[0],z.n[2]);}}
  for(int i=0;i<N;i++)if(B[i]!=X[i]){int r=fnd(i);if(B[i]>=0&&t[B[i]].n[0]==i){d[r]-=t[B[i]].w;sz[r]++;}if(X[i]>=0&&t[X[i]].n[0]==i){d[r]+=t[X[i]].w;sz[r]++;}}
  static vector<char> ac;ac.assign(N,0);ll gain=0;ncomp=nacc=big=0;for(int i=0;i<N;i++)if(sz[i]){ncomp++;big=max(big,sz[i]);if(d[i]>=0||(oT>0&&d[i]>oT*1000*log(g.u()+1e-300))){ac[i]=1;gain+=d[i];nacc+=d[i]>0;}}
  for(int i=0;i<N;i++)if(B[i]!=X[i]&&ac[fnd(i)])B[i]=X[i];
  return gain;}
static ll weight(const vector<int>&o){ll s=0;for(int i=0;i<N;i++)if(o[i]>=0&&t[o[i]].n[0]==i)s+=t[o[i]].w;return s;}
static bool valid(const vector<int>&o){for(int i=0;i<N;i++)if(o[i]>=0){auto&z=t[o[i]];for(int j=0;j<3;j++)if(o[z.n[j]]!=o[i])return false;}return true;}
int main(int c,char**v){FILE*f=fopen(v[1],"r");int a,b,d,A=0,Bm=0,D=0;double w;while(fscanf(f,"%d %d %d %lf",&a,&b,&d,&w)==4){t.push_back({{a,b,d},(int)llround(w*1000)});A=max(A,a);Bm=max(Bm,b);D=max(D,d);}fclose(f);for(auto&x:t){x.n[1]+=A+1;x.n[2]+=A+Bm+2;}N=A+Bm+D+3;
  f=fopen(v[2],"r");int k;while(fscanf(f,"%d",&k)==1)al.push_back(k);fclose(f);ma=al.size();buildinc();u64 seed=atoll(v[6]);g.s[0]=seed*0x9E3779B97F4A7C15ull+1;g.s[1]=seed*0xBF58476D1CE4E5B9ull+77;for(int i=0;i<20;i++)g.next();for(int i=0;i<65536;i++)lg[i]=log((i+.5)/65536);
  double secs=atof(v[7]),oT0=c>8?atof(v[8]):0,Tlo=c>9?atof(v[9]):0.35,Thi=c>10?atof(v[10]):0.8;
  vector<int>B(N,-1);if(v[3][0]!='-'){f=fopen(v[3],"r");while(fscanf(f,"%d",&k)==1)for(int j=0;j<3;j++)B[t[k].n[j]]=k;fclose(f);}else anneal(B,8000,1.6,0.5);
  ll cur=weight(B),best=cur;vector<int>Bb=B;auto t0=chrono::steady_clock::now();auto el=[&](){return chrono::duration<double>(chrono::steady_clock::now()-t0).count();};
  // bandit over (Th, sweeps)
  const int nT=6,nS=5;double Tg[nT];for(int i=0;i<nT;i++)Tg[i]=Tlo*pow(Thi/Tlo,i/(nT-1.));double Sg[nS]={10,30,100,300,1000};double rew[nT][nS],cst[nT][nS];for(int i=0;i<nT;i++)for(int j=0;j<nS;j++){rew[i][j]=1;cst[i][j]=1e-3;}
  FILE*lf=fopen(v[5],"a");if(ftell(lf)==0)fprintf(lf,"eval,method,parameters,elapsed_s,score,best_score\n");ll ev=0;double lastp=0;
  while(el()<secs){double fr=el()/secs,oT=oT0*max(0.,1-fr*1.15);int bi=0,bj=0;if(g.u()<0.15){bi=g.next()%nT;bj=g.next()%nS;}else{double bv=-1;for(int i=0;i<nT;i++)for(int j=0;j<nS;j++){double q=rew[i][j]/cst[i][j]*(0.7+0.6*g.u());if(q>bv){bv=q;bi=i;bj=j;}}}
    double e0=el();vector<int>X=B;anneal(X,Sg[bj],Tg[bi],min(0.5,Tg[bi]*0.6));int nc,na,big;ll G=pmerge(B,X,oT,nc,na,big);cur+=G;double e1=el();rew[bi][bj]=rew[bi][bj]*0.97+max(0ll,G)*1.0;cst[bi][bj]=cst[bi][bj]*0.97+(e1-e0);ev++;
    if(cur>best){best=cur;Bb=B;}
    fprintf(lf,"%lld,PX-SA2,\"seed=%llu;Th=%.3f;sweeps=%g;components=%d;accepted=%d;largest=%d\",%.3f,%.3f,%.3f\n",ev,(unsigned long long)seed,Tg[bi],Sg[bj],nc,na,big,e1,-cur/1000.,-best/1000.);
    if(e1-lastp>secs/12){lastp=e1;printf("%.0fs ev %lld cur %.3f best %.3f | arm T%.2f S%g nc %d big %d\n",e1,ev,cur/1000.,best/1000.,Tg[bi],Sg[bj],nc,big);fflush(stdout);fflush(lf);}}
  if(!valid(Bb)||weight(Bb)!=best){printf("INTERNAL ERROR\n");return 1;}
  f=fopen(v[4],"w");for(int i=0;i<N;i++)if(Bb[i]>=0&&t[Bb[i]].n[0]==i)fprintf(f,"%d\n",Bb[i]);fclose(f);fclose(lf);printf("final %.3f\n",best/1000.);
  for(int i=0;i<nT;i++){for(int j=0;j<nS;j++)printf("%9.1f",rew[i][j]/cst[i][j]);printf("   T=%.2f\n",Tg[i]);}
}
