// Heat-bath (Gibbs) simulated annealing over the complete set of distinct (orbit, phase) columns.
// usage: gibbs inst.txt K seed minGain Thi Tlo steps restarts log.csv epoch0 [maxsecs]
#include <bits/stdc++.h>
#include <chrono>
#include <immintrin.h>
using namespace std;
typedef unsigned long long u64;
static u64 rs; static inline u64 rnd(){ rs^=rs<<13; rs^=rs>>7; rs^=rs<<17; return rs*2685821657736338717ULL; }
static inline double ur(){ return (rnd()>>11)*(1.0/9007199254740992.0);} static inline int ri(int n){return rnd()%n;}
double now(){ return chrono::duration<double>(chrono::system_clock::now().time_since_epoch()).count(); }
const int PAD=16, L=10;
int main(int ac,char**av){
  FILE*f=fopen(av[1],"r"); int K=atoi(av[2]); rs=atoll(av[3])*7919+123456789; for(int i=0;i<20;i++)rnd(); int minG=atoi(av[4]); double Th=atof(av[5]),Tl=atof(av[6]); long steps=atol(av[7]); int restarts=atoi(av[8]);
  FILE*lg=fopen(av[9],"w"); double T0=atof(av[10]); double maxs=ac>11?atof(av[11]):1e18;
  int n,nd,nl,na; double w; if(fscanf(f,"%d %lf %d %d %d",&n,&w,&nd,&nl,&na)!=5)return 1;
  vector<double>T(n); for(auto&x:T)if(!fscanf(f,"%lf",&x))return 1; int S=n+2*PAD; vector<int>sg(S,0); for(int i=0;i<n;i++){int s;if(!fscanf(f,"%d",&s))return 1;sg[i+PAD]=s?1:-1;}
  int N=nd+nl+na; vector<double>f1(N),f2(N); for(int i=0;i<N;i++)if(!fscanf(f,"%lf %lf",&f1[i],&f2[i]))return 1; fclose(f);
  double dt=T[1]; const double PI=M_PI; vector<int>W0(S,0); for(int i=0;i+L<=S;i++)for(int k=0;k<L;k++)W0[i]+=sg[i+k];
  vector<int> orb,off(1,0); vector<double>phs; vector<short>pos; long tot=0,ovl=0;
  for(int o=0;o<N;o++){ int fam=o<nd?0:1; double p1=1/f1[o],p2=1/f2[o]; vector<double>b={0,2*PI};
    for(int i=0;i<n;i++){ double c=fmod(T[i]+w/2,p1); b.push_back(2*PI*(1-c/p1)); c=fmod(T[i]-w/2+10*p1,p1); b.push_back(2*PI*(1-c/p1)); }
    if(fam) for(int e=0;e<2;e++)for(int i=0;i<n;i++){ double c=(T[i]+(e?w/2:-w/2))/p2-PI; double m=ceil(-c); for(double ph=c+m;ph<2*PI;ph+=1) if(ph>=0) b.push_back(ph);}
    sort(b.begin(),b.end()); int st[128],ns;
    for(size_t q=0;q+1<b.size();q++){ if(b[q+1]-b[q]<1e-7) continue; double ph=(b[q]+b[q+1])/2; if(ph<=0||ph>=2*PI)continue; tot++; ns=0;
      auto tr=[&](double c,double p){ int k0=floor((-w/2-c)/p)-1; for(int k=k0;;k++){ double x=c+k*p; if(x-w/2>T[n-1])break; int a=ceil((x-w/2)/dt); if(a<=-L||a>=n)continue; st[ns++]=a+PAD; } };
      tr((2*PI-ph)/(2*PI)*p1,p1); if(fam) tr((ph+PI)*p2,p2); sort(st,st+ns); bool ov=false; for(int k=1;k<ns;k++) if(st[k]-st[k-1]<L)ov=true; if(ov){ovl++;continue;}
      int g=0; for(int k=0;k<ns;k++)g+=W0[st[k]]; if(g<minG)continue; orb.push_back(o); phs.push_back(ph); for(int k=0;k<ns;k++)pos.push_back(st[k]); off.push_back(pos.size()); } }
  int M=orb.size(); vector<int>pc(S+1,0),lst(pos.size()); for(short p:pos)pc[p+1]++; for(int i=0;i<S;i++)pc[i+1]+=pc[i]; { vector<int>q(pc.begin(),pc.end()-1); for(int c=0;c<M;c++)for(int k=off[c];k<off[c+1];k++)lst[q[pos[k]]++]=c; }
  int M32=(M+31)/32*32; short*g=(short*)aligned_alloc(64,M32*2+64); 
  fprintf(stderr,"cols total %ld kept %d boxes %zu overlapping(skipped) %ld\n",tot,M,pos.size(),ovl);
  vector<int>cnt(S,0),useo(N,0),sol; 
  auto apply=[&](int c,int d){ useo[orb[c]]+=d; int dv[64]; for(int k=off[c];k<off[c+1];k++){ int p=pos[k]; bool any=false; int dvv[L]; for(int q=0;q<L;q++){ int s=p+q; int o=cnt[s]; cnt[s]+=d; int nw=cnt[s]; dvv[q]= (o==0)!=(nw==0) ? (nw==0?sg[s]:-sg[s]) : 0; any|=dvv[q]!=0; } if(!any)continue;
      // W[p'] for p' in p-L+1 .. p+L-1
      for(int a=-L+1;a<L;a++){ int pp=p+a; if(pp<0||pp>=S)continue; int s=0; for(int q=max(0,a);q<min(L,a+L);q++)s+=dvv[q]; if(!s)continue; const int*b=&lst[pc[pp]],*e=&lst[0]+pc[pp+1]; for(;b<e;b++)g[*b]+=s; } } (void)dv; };
  auto err=[&](){ int e=0; for(int i=PAD;i<PAD+n;i++) e+= (cnt[i]>0)!=(sg[i]>0); return e; };
  vector<int>cand(M+64); double ex[256]; double curT=-1;
  auto sample=[&](double Tm)->int{ // Boltzmann sample
     __m512i mx=_mm512_set1_epi16(-30000); for(int i=0;i<M32;i+=32) mx=_mm512_max_epi16(mx,_mm512_load_si512((void*)(g+i))); short tmp[32]; _mm512_storeu_si512(tmp,mx); int gm=-30000; for(int i=0;i<32;i++)gm=max(gm,(int)tmp[i]);
     int cut=Tm>0?min(200,(int)(Tm*13)+1):0; if(Tm!=curT){ for(int i=0;i<256;i++)ex[i]=Tm>0?exp(-i/Tm):(i==0); curT=Tm; }
     __m512i th=_mm512_set1_epi16(gm-cut); int nc=0; long h[256]; memset(h,0,sizeof(long)*(cut+1));
     for(int i=0;i<M32;i+=32){ __mmask32 m=_mm512_cmpge_epi16_mask(_mm512_load_si512((void*)(g+i)),th); while(m){ int b=__builtin_ctz(m); m&=m-1; int id=i+b; cand[nc++]=id; h[gm-g[id]]++; } }
     double z=0; for(int k=0;k<=cut;k++)z+=h[k]*ex[k]; for(int tr=0;tr<50;tr++){ double u=ur()*z; int k=0; for(;k<cut;k++){ u-=h[k]*ex[k]; if(u<0)break; } if(!h[k])continue; long r=rnd()%h[k]; int id=-1; for(int i=0;i<nc;i++) if(gm-g[cand[i]]==k){ if(r==0){id=cand[i];break;} r--; } if(id>=0&&useo[orb[id]]<5)return id; } return cand[0]; };
  long ev=0; fprintf(lg,"eval,elapsed_s,K,T,mismatches,mse,solution\n");
  auto log=[&](int e,double Tm){ ev++; fprintf(lg,"%ld,%.3f,%d,%.3f,%d,%.6f,",ev,now()-T0,(int)sol.size(),Tm,e,(double)e/n); for(size_t i=0;i<sol.size();i++) fprintf(lg,"%s%d:%.8f",i?" ":"",orb[sol[i]],phs[sol[i]]); fputc('\n',lg); };
  int gb=INT_MAX; vector<int>gbs; double ts=now();
  for(int R=0;R<restarts&&now()-ts<maxs;R++){ sol.clear(); fill(cnt.begin(),cnt.end(),0); fill(useo.begin(),useo.end(),0); for(int c=0;c<M;c++){int s=0;for(int k=off[c];k<off[c+1];k++)s+=W0[pos[k]];g[c]=s;} for(int i=M;i<M32;i++)g[i]=-20000;
    double t0=now(); for(int i=0;i<K;i++){ int c=sample(Th); sol.push_back(c); apply(c,1);} int E=err(),rb=E; log(E,Th); long snap=max(1L,steps/200);
    for(long s=0;s<steps;s++){ double fr=(double)s/steps; double Tm=Th*pow(Tl/Th,floor(fr*400)/400); int j=ri(K); int old=sol[j]; apply(old,-1); int go=g[old]; int c=sample(Tm); E+=go-g[c]; sol[j]=c; apply(c,1);
       if((s+1)%snap==0) log(E,Tm); if(E<rb){rb=E; if(E<gb){gb=E;gbs=sol; if(fr>0.5||E*20<=n)log(E,Tm);} } }
    // zero-temperature finish
    int noimp=0; while(noimp<3*K){ int j=ri(K); int old=sol[j]; apply(old,-1); int go=g[old]; int c=sample(0); if(g[c]>go)noimp=0; else noimp++; E+=go-g[c]; sol[j]=c; apply(c,1);} int E2=err(); if(E2!=E)fprintf(stderr,"MISMATCH %d %d\n",E,E2); log(E,0); if(E<gb){gb=E;gbs=sol;}
    fprintf(stderr,"R %d final %d runbest %d best %d time %.1f (%.0f steps/s)\n",R,E,min(rb,E),gb,now()-t0,steps/(now()-t0)); fflush(lg);
    printf("%d %d",K,gb); for(int c:gbs)printf(" %d:%.8f",orb[c],phs[c]); puts(""); fflush(stdout); if(gb*20<=n)break; }
}
