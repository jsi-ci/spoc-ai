// Exact-pricing iterated local search for Luna Tomato Advertising.
// usage: lns inst.txt K seed seconds minGain log.csv [T0 epoch] [temp] [init file]
#include <bits/stdc++.h>
#include <chrono>
using namespace std;
typedef unsigned long long u64;
static u64 rs; static inline u64 rnd(){ rs^=rs<<13; rs^=rs>>7; rs^=rs<<17; return rs*2685821657736338717ULL; }
static inline double ur(){ return (rnd()>>11)*(1.0/9007199254740992.0);} static inline int ri(int n){return rnd()%n;}
double now(){ return chrono::duration<double>(chrono::system_clock::now().time_since_epoch()).count(); }
const int PAD=16, L=10;
int n; vector<int> sg; // padded target: +1 ON, -1 OFF, 0 pad
struct Grp{ int m; vector<int> orb; vector<double> ph; vector<vector<short>> pos; };
vector<Grp> G; // groups by number of boxes; only non-overlapping columns
struct Col{int g,i;};
vector<int> bufs;
int main(int ac,char**av){
  FILE*f=fopen(av[1],"r"); int K=atoi(av[2]); rs=atoll(av[3])*7919+123456789; double secs=atof(av[4]); int minG=atoi(av[5]);
  FILE*lg=fopen(av[6],"w"); double T0=ac>7?atof(av[7]):now(); double temp=ac>8?atof(av[8]):2.0; const char*init=ac>9?av[9]:0;
  if(T0<=0)T0=now(); int nd,nl,na; double w; fscanf(f,"%d %lf %d %d %d",&n,&w,&nd,&nl,&na);
  vector<double>T(n); for(auto&x:T)fscanf(f,"%lf",&x); sg.assign(n+2*PAD,0); int ON=0; for(int i=0;i<n;i++){int s;fscanf(f,"%d",&s);sg[i+PAD]=s?1:-1;ON+=s;}
  int N=nd+nl+na; vector<double>f1(N),f2(N); for(int i=0;i<N;i++)fscanf(f,"%lf %lf",&f1[i],&f2[i]); fclose(f);
  double dt=T[1]; const double PI=M_PI; vector<int>W0(n+2*PAD,0); for(int i=0;i+L<=n+2*PAD;i++)for(int k=0;k<L;k++)W0[i]+=sg[i+k];
  G.resize(80); for(int m=0;m<80;m++){G[m].m=m;G[m].pos.resize(m);} long tot=0,kept=0,ovl=0;
  for(int o=0;o<N;o++){ int fam=o<nd?0:1; double p1=1/f1[o],p2=1/f2[o]; vector<double>b={0,2*PI};
    for(int i=0;i<n;i++){ double c=fmod(T[i]+w/2,p1); b.push_back(2*PI*(1-c/p1)); c=fmod(T[i]-w/2+10*p1,p1); b.push_back(2*PI*(1-c/p1)); }
    if(fam) for(int e=0;e<2;e++)for(int i=0;i<n;i++){ double c=(T[i]+(e?w/2:-w/2))/p2-PI; double m=ceil(-c); for(double ph=c+m;ph<2*PI;ph+=1) if(ph>=0) b.push_back(ph);}
    sort(b.begin(),b.end()); int st[128],ns;
    for(size_t q=0;q+1<b.size();q++){ if(b[q+1]-b[q]<1e-7) continue; double ph=(b[q]+b[q+1])/2; if(ph<=0||ph>=2*PI)continue; tot++; ns=0;
      auto tr=[&](double c,double p){ int k0=floor((-w/2-c)/p)-1; for(int k=k0;;k++){ double x=c+k*p; if(x-w/2>T[n-1])break; int a=ceil((x-w/2)/dt); if(a<=-L||a>=n)continue; st[ns++]=a+PAD; } };
      tr((2*PI-ph)/(2*PI)*p1,p1); if(fam) tr((ph+PI)*p2,p2); sort(st,st+ns); bool ov=false; for(int k=1;k<ns;k++) if(st[k]-st[k-1]<L)ov=true; if(ov){ovl++;continue;}
      int g=0; for(int k=0;k<ns;k++)g+=W0[st[k]]; if(g<minG||ns>=80)continue; kept++; auto&gr=G[ns]; gr.orb.push_back(o); gr.ph.push_back(ph); for(int k=0;k<ns;k++)gr.pos[k].push_back(st[k]); } }
  fprintf(stderr,"cols total %ld kept %ld overlapping(skipped) %ld\n",tot,kept,ovl);
  int S=n+2*PAD; vector<int>cnt(S,0),W(S,0),w1(S,0); vector<Col>sol; vector<int>useo(N,0); size_t mx=0; for(auto&g:G)mx=max(mx,g.orb.size()); vector<vector<int>>gb(G.size()); for(auto&g:G)gb[g.m].resize(g.orb.size());
  auto apply=[&](Col c,int d){ auto&g=G[c.g]; for(int k=0;k<g.m;k++){int p=g.pos[k][c.i]; for(int q=0;q<L;q++)cnt[p+q]+=d;} useo[g.orb[c.i]]+=d; };
  auto err=[&](){ int e=0; for(int i=PAD;i<PAD+n;i++) e+= (cnt[i]>0)!=(sg[i]>0); return e; };
  auto weights=[&](double noise){ for(int i=0;i<S;i++) w1[i]= cnt[i]?0:sg[i]*64; int s=0; for(int i=0;i<L;i++)s+=w1[i]; for(int i=0;i+L<=S;i++){ W[i]=s; if(i+L<S)s+=w1[i+L]-w1[i]; } 
     if(noise>0){ // correlated multiplicative noise per 20-sample zone
       double z=1; for(int i=0;i<S;i++){ if(i%10==0) z=1+noise*(2*ur()-1); W[i]=(int)(W[i]*z);} } };
  long scans=0;
  auto scan=[&](int&bestg)->Col{ scans++; int bg=INT_MIN; vector<pair<int,int>>gm; const int*Wp=W.data();
     for(auto&g:G){ int nc=g.orb.size(); if(!nc||!g.m)continue; int*bf=gb[g.m].data(); const int B=4096; int gmax=INT_MIN;
       for(int s=0;s<nc;s+=B){ int e=min(nc,s+B); for(int i=s;i<e;i++)bf[i]=0; for(int k=0;k<g.m;k++){ const short*__restrict p=g.pos[k].data(); int*__restrict q=bf; for(int i=s;i<e;i++) q[i]+=Wp[p[i]]; } int mm=INT_MIN; for(int i=s;i<e;i++) mm=max(mm,bf[i]); gmax=max(gmax,mm);} gm.push_back({gmax,g.m}); bg=max(bg,gmax);} 
     // choose uniformly among ties, respecting max 5 per orbit
     Col r{-1,-1}; long c=0; for(auto&x:gm) if(x.first==bg){ auto&g=G[x.second]; int*bf=gb[g.m].data(); int nc=g.orb.size(); for(int i=0;i<nc;i++) if(bf[i]==bg&&useo[g.orb[i]]<5){ c++; if(rnd()%c==0) r={g.m,i}; } }
     if(r.g<0){ // all best at capacity: fallback slower
       int b2=INT_MIN; for(auto&g:G){int nc=g.orb.size(); if(!nc||!g.m)continue; int*bf=gb[g.m].data(); for(int i=0;i<nc;i++) if(bf[i]>b2&&useo[g.orb[i]]<5){b2=bf[i];r={g.m,i};}} bg=b2; }
     bestg=bg; return r; };
  auto marg=[&](Col c){ // gain of column given cnt (column not applied)
     auto&g=G[c.g]; int s=0; for(int k=0;k<g.m;k++){int p=g.pos[k][c.i]; for(int q=0;q<L;q++) if(!cnt[p+q]) s+=sg[p+q];} return s; };
  auto ls=[&](){ int noimp=0; int j=0; vector<int>ord(sol.size()); iota(ord.begin(),ord.end(),0); while(noimp<(int)sol.size()){ if(j==0) for(int a=ord.size()-1;a>0;a--)swap(ord[a],ord[ri(a+1)]);
       int q=ord[j]; j=(j+1)%sol.size(); apply(sol[q],-1); int m0=marg(sol[q]); weights(0); int bg; Col c=scan(bg); bg/=64; if(bg>m0){noimp=0; sol[q]=c;} else { noimp++; if(bg==m0) sol[q]=c; } apply(sol[q],1);} };
  long ev=0; int gbest=INT_MAX; double t0=now();
  fprintf(lg,"eval,elapsed_s,K,mismatches,mse,solution\n");
  auto log=[&](int e){ ev++; fprintf(lg,"%ld,%.3f,%d,%d,%.6f,",ev,now()-T0,(int)sol.size(),e,(double)e/n); for(size_t i=0;i<sol.size();i++){auto&g=G[sol[i].g]; fprintf(lg,"%s%d:%.8f",i?" ":"",g.orb[sol[i].i],g.ph[sol[i].i]);} fputc('\n',lg); };
  if(init){ // init: lines "orb phase"
    FILE*q=fopen(init,"r"); int o; double p; while(q&&fscanf(q,"%d:%lf",&o,&p)==2){ Col b{-1,-1}; double bd=1e9; for(auto&g:G)for(size_t i=0;i<g.orb.size();i++) if(g.orb[i]==o&&fabs(g.ph[i]-p)<bd){bd=fabs(g.ph[i]-p);b={g.m,(int)i};} if(b.g>=0&&(int)sol.size()<K){sol.push_back(b);apply(b,1);} } if(q)fclose(q); }
  while((int)sol.size()<K){ weights(init?0:0.3); int bg; Col c=scan(bg); sol.push_back(c); apply(c,1);} ls(); int cur=err(); log(cur); vector<Col>best=sol,cs=sol; gbest=cur; double lastp=now(); long it=0,stall=0;
  fprintf(stderr,"init E=%d t=%.1f\n",cur,now()-t0);
  while(now()-t0<secs){ it++; int r=2+ri(5); if(ur()<0.1)r+=ri(5); 
     vector<int> rem; if(ur()<0.5){ // spatial: remove columns touching a window
        int c0=PAD+ri(n),wd=60+ri(200); vector<int>cand; for(int j=0;j<K;j++){auto&g=G[sol[j].g]; for(int k=0;k<g.m;k++) if(abs(g.pos[k][sol[j].i]-c0)<wd){cand.push_back(j);break;}} while((int)rem.size()<r&&cand.size()){int a=ri(cand.size()); rem.push_back(cand[a]); cand[a]=cand.back();cand.pop_back();} }
     while((int)rem.size()<r){int a=ri(K); if(find(rem.begin(),rem.end(),a)==rem.end())rem.push_back(a);} 
     for(int j:rem)apply(sol[j],-1); double nz=ur()<0.3?0:0.4*ur(); for(int j:rem){ weights(nz); int bg; sol[j]=scan(bg); apply(sol[j],1);} ls(); int e=err(); log(e);
     if(e<=cur||ur()<exp((cur-e)/temp)){ if(e<cur)stall=0; cur=e; cs=sol; } else { for(auto&c:sol)apply(c,-1); sol=cs; for(auto&c:sol)apply(c,1); stall++; }
     if(e<gbest){ gbest=e; best=cs; fprintf(stderr,"it %ld t %.1f K %d E %d mse %.5f scans %ld\n",it,now()-t0,K,gbest,(double)gbest/n,scans); fflush(lg); }
     if(gbest*20<=n && ac>10) break;
     if(now()-lastp>60){ lastp=now(); fprintf(stderr,"  .. it %ld t %.0f cur %d best %d scans %ld\n",it,now()-t0,cur,gbest,scans);} }
  fclose(lg); printf("%d %d",K,gbest); for(auto&c:best){auto&g=G[c.g];printf(" %d:%.8f",g.orb[c.i],g.ph[c.i]);} puts("");
}
