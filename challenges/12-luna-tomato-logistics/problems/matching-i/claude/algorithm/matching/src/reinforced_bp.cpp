// AVX-512 reinforced belief propagation. env TEND: final temperature (geometric ramp during the first half of reinforcement); env EPS,BIAS: weight bonus eps on the triples listed in file BIAS.
//  (sum-product at temperature T) for weighted 3-D matching.
// usage: bp2 instance alive.txt outprefix log.csv seed runs iters T rate damp noise [fixed.txt]
#include "common.hpp"
#include <immintrin.h>
extern "C" __m512 _ZGVeN16v_expf(__m512); extern "C" __m512 _ZGVeN16v_logf(__m512);
int main(int c,char**v){vector<Tri>t0;vector<int>al;FILE*f=fopen(v[1],"r");int a,b,d,A=0,Bm=0,D=0;double w;while(fscanf(f,"%d %d %d %lf",&a,&b,&d,&w)==4){t0.push_back({{a,b,d},(int)llround(w*1000)});A=max(A,a);Bm=max(Bm,b);D=max(D,d);}fclose(f);for(auto&x:t0){x.n[1]+=A+1;x.n[2]+=A+Bm+2;}int N0=A+Bm+D+3,k;f=fopen(v[2],"r");while(fscanf(f,"%d",&k)==1)al.push_back(k);fclose(f);
  vector<int> fix;double fw=0;if(c>12){f=fopen(v[12],"r");while(fscanf(f,"%d",&k)==1){fix.push_back(k);fw+=t0[k].w;}fclose(f);}
  Samp S;S.init(t0,al,N0);int N=S.N,m=S.m;u64 seed=atoll(v[5]);int runs=atoi(v[6]),iters=atoi(v[7]);float T=atof(v[8]);double Tend=getenv("TEND")?atof(getenv("TEND")):T;const float Tbeg=T;double rate=atof(v[9]);float damp=atof(v[10]),noise=atof(v[11]);
  // group nodes by degree into blocks of 16
  int md=0;for(auto&x:S.nd)md=max(md,x.en-x.st);vector<vector<int>> by(md+1);for(int i=0;i<N;i++)by[S.nd[i].en-S.nd[i].st].push_back(i);struct Blk{int d,base;};vector<Blk> B;int ne=0;vector<int> pos(3*(m+16),0);
  for(int dg=1;dg<=md;dg++)for(size_t q=0;q<by[dg].size();q+=16){B.push_back({dg,ne});ne+=16*dg;}
  int M=(m+31)/16*16;auto al64=[](size_t n){return (float*)aligned_alloc(64,(n*4+127)/64*64);};float*g=al64(ne+16),*H=al64(M),*F=al64(M),*W=al64(M);int*tid=(int*)al64(ne+16);for(int i=0;i<ne;i++)tid[i]=m;{int bi=0;for(int dg=1;dg<=md;dg++)for(size_t q=0;q<by[dg].size();q+=16,bi++)for(int l=0;l<16&&q+l<by[dg].size();l++){int nd=by[dg][q+l];for(int j=0;j<dg;j++){int t=S.in[S.nd[nd].st+j].t,e=B[bi].base+16*j+l;tid[e]=t;}}}
  vector<int> P0(M+16,ne),P1(M+16,ne),P2(M+16,ne);{int bi=0;for(int dg=1;dg<=md;dg++)for(size_t q=0;q<by[dg].size();q+=16,bi++)for(int l=0;l<16&&q+l<by[dg].size();l++){int nd=by[dg][q+l];for(int j=0;j<dg;j++){int e=B[bi].base+16*j+l,t=tid[e];(S.t[t].n[0]==nd?P0:S.t[t].n[1]==nd?P1:P2)[t]=e;}}}
  float eps=getenv("EPS")?atof(getenv("EPS")):0;vector<float> bias(M,0);if(eps!=0){vector<char>q(t0.size(),0);f=fopen(getenv("BIAS"),"r");while(fscanf(f,"%d",&k)==1)q[k]=1;fclose(f);for(int i=0;i<m;i++)bias[i]=q[al[i]];}
  FILE*lf=fopen(v[4],"a");auto t00=chrono::steady_clock::now();
  for(int r=0;r<runs;r++){S.g.s[0]=(seed+r)*0x9E3779B97F4A7C15ull+1;S.g.s[1]=(seed+r)*0xBF58476D1CE4E5B9ull+77;for(int i=0;i<20;i++)S.g.next();auto ts=chrono::steady_clock::now();
    for(int i=0;i<M;i++){W[i]=F[i]=i<m?S.t[i].w/1000.f+noise*(S.g.u()-.5f)+eps*bias[i]:-1e6f;H[i]=0;}for(int i=0;i<ne;i++)g[i]=0.5f+S.g.u();for(int i=ne;i<ne+16;i++)g[i]=0;
    double best=0;vector<int>bs;int it=0,same=0;double last=-1;__m512 iT=_mm512_set1_ps(T>0?1/T:0),vT=_mm512_set1_ps(T);const __m512 dm=_mm512_set1_ps(damp),dn=_mm512_set1_ps(1-damp),one=_mm512_set1_ps(1),zero=_mm512_setzero_ps();
    for(;it<iters;it++){double rrd=1-pow(1-rate,it);__m512 rr=_mm512_set1_ps((float)rrd);if(Tend!=Tbeg&&it%50==0){T=Tbeg*pow(Tend/Tbeg,min(1.,rrd/0.5));iT=_mm512_set1_ps(1/T);vT=_mm512_set1_ps(T);}
      for(int i=0;i<m;i+=16){__m512 s=_mm512_sub_ps(_mm512_load_ps(F+i),_mm512_add_ps(_mm512_add_ps(_mm512_i32gather_ps(_mm512_loadu_si512(&P0[i]),g,4),_mm512_i32gather_ps(_mm512_loadu_si512(&P1[i]),g,4)),_mm512_i32gather_ps(_mm512_loadu_si512(&P2[i]),g,4)));_mm512_store_ps(H+i,s);_mm512_store_ps(F+i,_mm512_fmadd_ps(rr,s,_mm512_load_ps(W+i)));}
      H[m]=-1e6f;
      for(const Blk&bk:B){float*G=g+bk.base;const int*I=tid+bk.base;int dg=bk.d;__m512 h[64],pre[65];
        for(int j=0;j<dg;j++)h[j]=_mm512_add_ps(_mm512_i32gather_ps(_mm512_load_si512(I+16*j),H,4),_mm512_load_ps(G+16*j));
        if(T>0){pre[0]=one;for(int j=0;j<dg;j++){h[j]=_ZGVeN16v_expf(_mm512_min_ps(_mm512_mul_ps(h[j],iT),_mm512_set1_ps(80)));pre[j+1]=_mm512_add_ps(pre[j],h[j]);}
          __m512 suf=zero;for(int j=dg-1;j>=0;j--){__m512 q=_mm512_mul_ps(vT,_ZGVeN16v_logf(_mm512_add_ps(pre[j],suf)));suf=_mm512_add_ps(suf,h[j]);_mm512_store_ps(G+16*j,_mm512_fmadd_ps(dm,_mm512_load_ps(G+16*j),_mm512_mul_ps(dn,q)));}}
        else{pre[0]=zero;for(int j=0;j<dg;j++)pre[j+1]=_mm512_max_ps(pre[j],h[j]);__m512 suf=zero;for(int j=dg-1;j>=0;j--){__m512 q=_mm512_max_ps(pre[j],suf);suf=_mm512_max_ps(suf,h[j]);_mm512_store_ps(G+16*j,_mm512_fmadd_ps(dm,_mm512_load_ps(G+16*j),_mm512_mul_ps(dn,q)));}}}
      if((it%200==199&&rrd>0.3)||it==iters-1){vector<int> o;for(int i=0;i<m;i++)if(H[i]>-2.f)o.push_back(i);sort(o.begin(),o.end(),[&](int a,int b){return H[a]>H[b];});vector<char>u(N,0);double s=0;vector<int>sl;for(int i:o){auto&z=S.t[i];if(u[z.n[0]]|u[z.n[1]]|u[z.n[2]])continue;u[z.n[0]]=u[z.n[1]]=u[z.n[2]]=1;s+=z.w;sl.push_back(i);}
        fprintf(lf,"%s,%llu,%d,%g,%g,%g,%g,%d,%.3f,%.3f\n","BP-decode",(unsigned long long)(seed+r),it+1,T,rate,damp,noise,(int)fix.size(),chrono::duration<double>(chrono::steady_clock::now()-t00).count(),(s+fw)/1000);if(s>best){best=s;bs=sl;}if(getenv("VERB")&&it%4000==3999)printf("   it %d rr %.3f decode %.3f best %.3f\n",it+1,rrd,(s+fw)/1000,(best+fw)/1000);same=s==last?same+1:0;last=s;if(same>=12&&rrd>0.5)break;}
    }
    char fn[400];snprintf(fn,400,"%s_%llu.sol",v[3],(unsigned long long)(seed+r));f=fopen(fn,"w");for(int i:fix)fprintf(f,"%d\n",i);for(int i:bs)fprintf(f,"%d\n",al[i]);fclose(f);double el=chrono::duration<double>(chrono::steady_clock::now()-ts).count();
fflush(lf);printf("%llu %.3f %.2fs it %d\n",(unsigned long long)(seed+r),(best+fw)/1000,el,it);fflush(stdout);}
}
