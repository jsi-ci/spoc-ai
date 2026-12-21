// Parallel tempering with heat-bath moves over a reduced-cost-filtered set of (orbit, phase) columns.
// usage: pt inst.txt K seed cols.bin Tlo Thi R secs log.csv epoch0 stopE [initfile] 
#include <bits/stdc++.h>
#include <chrono>
#include <immintrin.h>
using namespace std;
typedef unsigned long long u64;
static u64 rs; static inline u64 rnd(){ rs^=rs<<13; rs^=rs>>7; rs^=rs<<17; return rs*2685821657736338717ULL; }
static inline double ur(){ return (rnd()>>11)*(1.0/9007199254740992.0);} static inline int ri(int n){return rnd()%n;}
double now(){ return chrono::duration<double>(chrono::system_clock::now().time_since_epoch()).count(); }
const int PAD=16, L=10; int n,S,N,M,M32,K; vector<int>sg,orb,off,pc,lst; vector<double>phs; vector<short>pos,ovs; vector<int>cand,ooff,opc,olst;
struct St{ vector<int>cnt,useo,sol; short*g; int E;
  void init(){ cnt.assign(S,0);useo.assign(N,0);g=(short*)aligned_alloc(64,(M32*2+127)/64*64); }
  void copy(const St&o){cnt=o.cnt;useo=o.useo;sol=o.sol;memcpy(g,o.g,M32*2);E=o.E;}
  void apply(int c,int d){ useo[orb[c]]+=d; for(int k=off[c];k<off[c+1];k++){ int p=pos[k]; bool any=false; int dv[L]; for(int q=0;q<L;q++){ int s=p+q,o=cnt[s]; cnt[s]=o+d; int nw=o+d; dv[q]=(o==0)!=(nw==0)?(nw==0?sg[s]:-sg[s]):0; any|=dv[q]!=0; } if(!any)continue;
      for(int q=0;q<L;q++) if(dv[q]){ int s=p+q; for(int z=opc[s];z<opc[s+1];z++) g[olst[z]]-=dv[q]; } int pre[L+1]; pre[0]=0; for(int q=0;q<L;q++)pre[q+1]=pre[q]+dv[q];
      for(int a=-L+1;a<L;a++){ int pp=p+a; if(pp<0||pp>=S)continue; int s=pre[min(L,a+L)]-pre[max(0,a)]; if(!s)continue; const int*b=&lst[pc[pp]],*e=lst.data()+pc[pp+1]; for(;b<e;b++)g[*b]+=s; } } }
  int err(){ int e=0; for(int i=PAD;i<PAD+n;i++) e+=(cnt[i]>0)!=(sg[i]>0); return e; } };
struct Tmp{double T;int cut;double ex[256]; void set(double t){T=t;cut=t>0?min(200,(int)(t*13)+1):0; for(int i=0;i<256;i++)ex[i]=t>0?exp(-i/t):(i==0);} };
static int sample(St&s,const Tmp&t){ short*g=s.g; __m512i mx=_mm512_set1_epi16(-30000); for(int i=0;i<M32;i+=32)mx=_mm512_max_epi16(mx,_mm512_load_si512((void*)(g+i))); short tmp[32]; _mm512_storeu_si512(tmp,mx); int gm=-30000; for(int i=0;i<32;i++)gm=max(gm,(int)tmp[i]);
  __m512i th=_mm512_set1_epi16(gm-t.cut); int nc=0; int h[256]; memset(h,0,sizeof(int)*(t.cut+1)); for(int i=0;i<M32;i+=32){ __mmask32 m=_mm512_cmpge_epi16_mask(_mm512_load_si512((void*)(g+i)),th); while(m){int b=__builtin_ctz(m);m&=m-1;int id=i+b;cand[nc++]=id;h[gm-g[id]]++;} }
  double z=0; for(int k=0;k<=t.cut;k++)z+=h[k]*t.ex[k]; for(int tr=0;tr<50;tr++){ double u=ur()*z; int k=0; for(;k<t.cut;k++){u-=h[k]*t.ex[k]; if(u<0)break;} if(!h[k])continue; int r=rnd()%h[k]; int id=-1; for(int i=0;i<nc;i++) if(gm-g[cand[i]]==k){ if(!r){id=cand[i];break;} r--; } if(id>=0&&s.useo[orb[id]]<5)return id; } return cand[0]; }
static vector<vector<int>> forced; static int sampleF(St&s,const Tmp&t,const vector<int>&l){ int gm=-30000; for(int c:l)gm=max(gm,(int)s.g[c]); double z=0; for(int c:l){int k=gm-s.g[c]; if(k<256)z+=t.ex[k];} double u=ur()*z; for(int c:l){int k=gm-s.g[c]; if(k<256){u-=t.ex[k]; if(u<=0)return c;}} for(int c:l) if(s.g[c]==gm)return c; return l[0]; }
static inline void step(St&s,const Tmp&t){ int j=ri(K),o=s.sol[j]; s.apply(o,-1); int go=s.g[o]; int c=j<(int)forced.size()?sampleF(s,t,forced[j]):sample(s,t); s.E+=go-s.g[c]; s.sol[j]=c; s.apply(c,1); }
int main(int ac,char**av){ FILE*f=fopen(av[1],"r"); K=atoi(av[2]); rs=atoll(av[3])*7919+123456789; for(int i=0;i<20;i++)rnd(); double Tl=atof(av[5]),Th=atof(av[6]); int R=atoi(av[7]); double secs=atof(av[8]); FILE*lg=fopen(av[9],"w"); double T0=atof(av[10]); int stopE=atoi(av[11]); const char*init=0; vector<int>fo; for(int i=12;i<ac;i++)fo.push_back(atoi(av[i]));
  int nd,nl,na; double w; if(fscanf(f,"%d %lf %d %d %d",&n,&w,&nd,&nl,&na)!=5)return 1; double x; for(int i=0;i<n;i++)if(!fscanf(f,"%lf",&x))return 1; S=n+2*PAD; sg.assign(S,0); for(int i=0;i<n;i++){int s;if(!fscanf(f,"%d",&s))return 1;sg[i+PAD]=s?1:-1;} fclose(f); N=nd+nl+na;
  { FILE*q=fopen(av[4],"rb"); int hd[3]; if(fread(hd,4,3,q)!=3)return 1; M=hd[0]; orb.resize(M);off.resize(M+1);ooff.resize(M+1);pos.resize(hd[1]);ovs.resize(hd[2]);phs.resize(M); size_t r=fread(orb.data(),4,M,q); r+=fread(off.data(),4,M+1,q); r+=fread(ooff.data(),4,M+1,q); r+=fread(pos.data(),2,hd[1],q); r+=fread(ovs.data(),2,hd[2],q); r+=fread(phs.data(),8,M,q); fclose(q);} 
  opc.assign(S+1,0); olst.resize(ovs.size()); for(short p:ovs)opc[p+1]++; for(int i=0;i<S;i++)opc[i+1]+=opc[i]; {vector<int>q(opc.begin(),opc.end()-1); for(int c=0;c<M;c++)for(int k=ooff[c];k<ooff[c+1];k++)olst[q[ovs[k]]++]=c;}
  vector<int>W0(S,0); for(int i=0;i+L<=S;i++)for(int k=0;k<L;k++)W0[i]+=sg[i+k]; pc.assign(S+1,0); lst.resize(pos.size()); for(short p:pos)pc[p+1]++; for(int i=0;i<S;i++)pc[i+1]+=pc[i]; {vector<int>q(pc.begin(),pc.end()-1); for(int c=0;c<M;c++)for(int k=off[c];k<off[c+1];k++)lst[q[pos[k]]++]=c;} M32=(M+31)/32*32; cand.resize(M+64);
  vector<Tmp>Ts(R); for(int r=0;r<R;r++)Ts[r].set(Tl*pow(Th/Tl,R>1?(double)r/(R-1):0)); Tmp zero; zero.set(0); St base; base.init(); for(int c=0;c<M;c++){int s=0;for(int k=off[c];k<off[c+1];k++)s+=W0[pos[k]]; for(int k=ooff[c];k<ooff[c+1];k++)s-=sg[ovs[k]]; base.g[c]=s;} for(int i=M;i<M32;i++)base.g[i]=-20000; base.E=0; for(int i=0;i<S;i++)base.E+=sg[i]>0;
  for(int o:fo){ vector<int>l; for(int c=0;c<M;c++) if(orb[c]==o&&off[c+1]-off[c]>=6)l.push_back(c); if(l.empty()){fprintf(stderr,"no cols for %d\n",o);return 1;} forced.push_back(l);} vector<int>ini; if(init){FILE*q=fopen(init,"r");int o;double p;while(q&&fscanf(q,"%d:%lf",&o,&p)==2){int b=-1;double bd=1e-5;for(int c=0;c<M;c++)if(orb[c]==o&&fabs(phs[c]-p)<bd){bd=fabs(phs[c]-p);b=c;} if(b>=0)ini.push_back(b); else fprintf(stderr,"init col %d:%f missing\n",o,p);} if(q)fclose(q);}
  vector<St>st(R); for(int r=0;r<R;r++){ st[r].init(); st[r].copy(base); for(int i=0;i<K;i++){ int c=i<(int)forced.size()?sampleF(st[r],Ts[R-1],forced[i]):sample(st[r],Ts[R-1]); st[r].E-=st[r].g[c]; st[r].sol.push_back(c); st[r].apply(c,1);} if(st[r].E!=st[r].err())fprintf(stderr,"bad\n"); }
  St qs; qs.init(); long ev=0; int gb=INT_MAX; vector<int>gbs; fprintf(lg,"eval,elapsed_s,K,T,mismatches,mse,solution\n"); auto log=[&](const St&s,double Tm){ ev++; fprintf(lg,"%ld,%.3f,%d,%.3f,%d,%.6f,",ev,now()-T0,K,Tm,s.E,(double)s.E/n); for(int i=0;i<K;i++)fprintf(lg,"%s%d:%.8f",i?" ":"",orb[s.sol[i]],phs[s.sol[i]]); fputc('\n',lg); };
  double t0=now(),lp=t0; long sw=0; vector<long>acc(R,0); vector<double>sE(R,0); vector<int>mE(R,INT_MAX); vector<int>id(R); iota(id.begin(),id.end(),0); vector<int>lastdir(R,0); long rt=0; int qr=0; auto sub=[&](const St&s){ if(s.E<gb){gb=s.E;gbs=s.sol; fprintf(stderr,"t %.1f new best %d\n",now()-t0,gb); printf("%d %d",K,gb); for(int c:gbs)printf(" %d:%.8f",orb[c],phs[c]); puts(""); fflush(stdout); fflush(lg);} };
  while(now()-t0<secs&&gb>stopE){ for(int r=0;r<R;r++){ St&s=st[id[r]]; int me=s.E; for(int k=0;k<4*K;k++){ step(s,Ts[r]); if(s.E<gb){log(s,Ts[r].T);sub(s);} me=min(me,s.E);} sE[r]+=s.E; mE[r]=min(mE[r],me);} sw++;
    for(int r=sw&1;r+1<R;r+=2){ double d=(1/Ts[r].T-1/Ts[r+1].T)*(st[id[r]].E-st[id[r+1]].E); if(d>=0||ur()<exp(d)){swap(id[r],id[r+1]);acc[r]++;} }
    { int a=id[0],b=id[R-1]; if(lastdir[a]==1){rt++;} lastdir[a]=-1; if(lastdir[b]!=1)lastdir[b]=1; }
    if(sw%20==0){ int r=(qr++)%max(1,R/2); qs.copy(st[id[r]]); int no=0; while(no<2*K){ int e=qs.E; step(qs,zero); if(qs.E<e)no=0; else no++; } if(qs.E!=qs.err())fprintf(stderr,"MISMATCH\n"); log(qs,0); sub(qs); }
    if(now()-lp>30){ lp=now(); fprintf(stderr,"t %.0f sw %ld best %d rt %ld |",lp-t0,sw,gb,rt); for(int r=0;r<R;r++)fprintf(stderr," %.2f:%.0f/%d(%.2f)",Ts[r].T,sE[r]/sw,mE[r],2.0*acc[r]/sw); fprintf(stderr,"\n"); for(auto&m:mE)m=INT_MAX; }
  } fclose(lg); }
