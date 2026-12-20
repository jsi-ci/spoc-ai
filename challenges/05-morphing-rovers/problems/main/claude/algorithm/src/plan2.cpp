// Lock-aware route planner. State = (grid node, active mask, remaining morph cooldown). Costs are simulated steps,
// sampled every few pixels along each edge. Label-setting with buckets narrower than the cheapest edge (exact).
#include "shared.h"
#include <numeric>
int gST=8;static int ND,NS=4;static int DX[64],DY[64];static f32 LEN[64];static double ANG[64];
struct Off{int id[121];f32 a[121],b[121];};static Off OF[64];
static int GH[6],GW[6];static const int B=53;static vector<int> NID[6];/*node->compact id or -1*/static vector<int> NODE[6];static vector<char> CORR[6];
static vector<f32> TE[6];/*[cid][d][4] edge time*/static vector<f32> VN[6];/*[cid][d][4] velocity at node*/static vector<unsigned char> BM[6];
static int KK=4;
struct Sol{vector<f32> V;/*[cid*36 + k*9+L]*/};static Sol SOL[30];
static inline void setoff(double al,Off&O){for(int r=0;r<11;r++)for(int c=0;c<11;c++){double fw=5-r,rt=c-5;double dx=fw*cos(al)+rt*sin(al),dy=fw*sin(al)-rt*cos(al);double dc=dx,dr=-dy;int ic=floor(dc),ir=floor(dr);O.id[r*11+c]=(ir+8)*18+(ic+8);O.a[r*11+c]=dc-ic;O.b[r*11+c]=dr-ir;}}
static inline void vw(const Map&mp,int row,int col,const Off&O,f32*m){f32 p[18*18];const f32*h=&mp.h[(size_t)(row-8)*mp.W+col-8];f32 h0=h[(size_t)8*mp.W+8];for(int i=0;i<18;i++)memcpy(p+i*18,h+(size_t)i*mp.W,72);
 #pragma omp simd
 for(int k=0;k<121;k++){int id=O.id[k];f32 a=O.a[k],b=O.b[k];m[k]=(p[id]*(1-a)+p[id+1]*a)*(1-b)+(p[id+18]*(1-a)+p[id+19]*a)*b-h0+1;}}
static f32 FN[4];static inline void vels4(const f32*x,const f32*m,f32*v){f32 mn2=0;
 #pragma omp simd reduction(+:mn2)
 for(int q=0;q<121;q++)mn2+=m[q]*m[q];
 for(int k=0;k<4;k++)v[k]=k<KK?vel(x+k*121,FN[k],m,mn2,nullptr,nullptr,nullptr):0.f;}
extern "C" void p2_setup(int st,int ring,int ns){gST=st;NS=ns;ND=0;for(int a=-ring;a<=ring;a++)for(int b=-ring;b<=ring;b++){if(!a&&!b)continue;if(__gcd(abs(a),abs(b))!=1)continue;DX[ND]=a;DY[ND]=b;LEN[ND]=st*hypot(a,b);ANG[ND]=atan2(b,a);setoff(ANG[ND],OF[ND]);ND++;}
 for(int m=0;m<6;m++){GW[m]=(M[m].W-2*B)/st+1;GH[m]=(M[m].H-2*B)/st+1;CORR[m].assign((size_t)GW[m]*GH[m],1);NID[m].resize(CORR[m].size());NODE[m].resize(CORR[m].size());iota(NID[m].begin(),NID[m].end(),0);iota(NODE[m].begin(),NODE[m].end(),0);}}
extern "C" void p2_edges(const f32*x,int K){KK=K;for(int k=0;k<4;k++){f32 s=0;for(int q=0;q<121;q++)s+=x[k*121+q]*x[k*121+q];FN[k]=sqrtf(s);}
 for(int m=0;m<6;m++){int N=NODE[m].size();TE[m].assign((size_t)N*ND*4,1e9f);VN[m].assign((size_t)N*ND*4,0);BM[m].assign((size_t)N*ND,0);
 #pragma omp parallel for schedule(dynamic,64)
 for(int c=0;c<N;c++){int u=NODE[m][c],i=u/GW[m],j=u%GW[m];f32 v[121];for(int d=0;d<ND;d++){f32 x0=B+j*gST,y0=B+i*gST;size_t id=((size_t)c*ND+d)*4;vw(M[m],M[m].H-(int)y0,(int)x0,OF[d],v);f32 q[4];vels4(x,v,q);int b=0;for(int k=0;k<4;k++){VN[m][id+k]=q[k];if(q[k]>q[b])b=k;}BM[m][(size_t)c*ND+d]=b;
   int ni=i+DY[d],nj=j+DX[d];if(ni<0||nj<0||ni>=GH[m]||nj>=GW[m])continue;f32 t[4]={0};for(int s=0;s<NS;s++){f32 f=(s+0.5f)/NS;int cx=lround(x0+f*DX[d]*gST),cy=lround(y0+f*DY[d]*gST);vw(M[m],M[m].H-cy,cx,OF[d],v);vels4(x,v,q);for(int k=0;k<KK;k++)t[k]+=1/q[k];}
   for(int k=0;k<KK;k++)TE[m][id+k]=t[k]*LEN[d]/(11.f*NS);}}}}
static void nearest(int m,f32 x,f32 y,int&i,int&j){j=min(GW[m]-1,max(0,(int)lround((x-B)/gST)));i=min(GH[m]-1,max(0,(int)lround((y-B)/gST)));}
// solve one scenario backward from the target. lock=0 ignores the cooldown. returns cost from start (mode 0, free)
extern "C" double p2_solve(int s,int lock,f32 margin,f32 slack){int m=s/5;const f32*sc=SC[m][s%5];int W=GW[m],H=GH[m],N=NODE[m].size();int si,sj,ti,tj;nearest(m,sc[0],sc[1],si,sj);nearest(m,sc[2],sc[3],ti,tj);int src=NID[m][ti*W+tj],dst=NID[m][si*W+sj];
 vector<f32>&V=SOL[s].V;V.assign((size_t)N*36,1e9f);if(src<0||dst<0)return 1e9;f32 bw=gST/11.f*0.98f;vector<vector<pair<int,f32>>> bk(4096);auto push=[&](int st,f32 c){if(c<V[st]-1e-6f){V[st]=c;int b=(int)(c/bw);if(b<4096)bk[b].push_back({st,c});}};for(int k=0;k<KK;k++)for(int L=0;L<9;L++)push(src*36+k*9+L,0);f32 lim=1e9;
 for(int b=0;b<4096;b++){if(b*bw>lim)break;for(size_t z=0;z<bk[b].size();z++){auto [st,c0]=bk[b][z];if(c0>V[st]+1e-6f)continue;int w=st/36,k2=(st%36)/9,L2=st%9;if(st==dst*36&&lim>1e8)lim=c0*margin+slack;int nw=NODE[m][w],i=nw/W,j=nw%W;
  for(int d=0;d<ND;d++){int pi=i-DY[d],pj=j-DX[d];if(pi<0||pj<0||pi>=H||pj>=W)continue;int u=NID[m][pi*W+pj];if(u<0)continue;size_t e=((size_t)u*ND+d);f32 c=TE[m][e*4+k2];
   if(!lock){if(L2)continue;int bb=BM[m][e];if(bb!=k2)continue;for(int k=0;k<KK;k++)push(u*36+k*9,c0+c);continue;}
   if(L2==0){int hi=min(8,(int)floorf(c+0.5f));for(int L=0;L<=hi;L++)push(u*36+k2*9+L,c0+c);}else{int a=(int)floorf(L2+c);for(int L=a;L<=a+1&&L<=8;L++)if((int)lroundf(L-c)==L2)push(u*36+k2*9+L,c0+c);}
   if(BM[m][e]==k2){int r=max(0,(int)lroundf(8-c));if(r==L2)for(int k=0;k<KK;k++)if(k!=k2){f32 pen=0.5f*(1-VN[m][e*4+k]/VN[m][e*4+k2]);push(u*36+k*9,c0+c+pen);}}
  }}vector<pair<int,f32>>().swap(bk[b]);}
 return V[dst*36];}
// restrict to nodes whose unconstrained detour cost is small for some scenario (needs lock=0 solution from both ends)
extern "C" int p2_corridor(f32 margin,f32 slack){vector<char> keep[6];for(int m=0;m<6;m++)keep[m].assign(CORR[m].size(),0);
 #pragma omp parallel for schedule(dynamic,1)
 for(int s=0;s<30;s++){int m=s/5;const f32*sc=SC[m][s%5];int W=GW[m],H=GH[m];int si,sj,ti,tj;nearest(m,sc[0],sc[1],si,sj);nearest(m,sc[2],sc[3],ti,tj);double v0=p2_solve(s,0,margin,slack);vector<f32>&V=SOL[s].V;int N=NODE[m].size();/*forward from start*/vector<f32>F(N,1e9f);f32 bw=gST/11.f*0.98f;vector<vector<pair<int,f32>>> bk(4096);int a=NID[m][si*W+sj];F[a]=0;bk[0].push_back({a,0});f32 lim=v0*margin+slack;for(int b=0;b<4096&&b*bw<=lim;b++)for(size_t z=0;z<bk[b].size();z++){auto [u,c0]=bk[b][z];if(c0>F[u]+1e-6f)continue;int n=NODE[m][u],i=n/W,j=n%W;for(int d=0;d<ND;d++){int pi=i+DY[d],pj=j+DX[d];if(pi<0||pj<0||pi>=H||pj>=W)continue;int w=NID[m][pi*W+pj];if(w<0)continue;size_t e=((size_t)u*ND+d);f32 c=c0+TE[m][e*4+BM[m][e]];if(c<F[w]-1e-6f){F[w]=c;int bb=c/bw;if(bb<4096)bk[bb].push_back({w,c});}}}
  for(int u=0;u<N;u++)if(F[u]+V[(size_t)u*36]<=lim){
   #pragma omp atomic write
   keep[m][NODE[m][u]]=1;}}
 int tot=0;for(int m=0;m<6;m++){NODE[m].clear();for(size_t u=0;u<keep[m].size();u++){CORR[m][u]=keep[m][u];NID[m][u]=keep[m][u]?(int)NODE[m].size():-1;if(keep[m][u])NODE[m].push_back(u);}tot+=NODE[m].size();}return tot;}
// follow the optimal policy from the start; out rows: x,y,heading,mode,edge length ; returns count
extern "C" int p2_path(int s,int lock,f32*out,int maxn){int m=s/5;const f32*sc=SC[m][s%5];int W=GW[m],H=GH[m];int si,sj,ti,tj;nearest(m,sc[0],sc[1],si,sj);nearest(m,sc[2],sc[3],ti,tj);int u=NID[m][si*W+sj],src=NID[m][ti*W+tj],k=0,L=0,n=0;vector<f32>&V=SOL[s].V;
 while(u!=src&&n<maxn){int nn=NODE[m][u],i=nn/W,j=nn%W;f32 bc=1e9;int bd=0,bk=0,bL=0;for(int d=0;d<ND;d++){int pi=i+DY[d],pj=j+DX[d];if(pi<0||pj<0||pi>=H||pj>=W)continue;int w=NID[m][pi*W+pj];if(w<0)continue;size_t e=((size_t)u*ND+d);int b=BM[m][e];if(!lock){f32 c=TE[m][e*4+b]+V[(size_t)w*36+b*9];if(c<bc){bc=c;bd=d;bk=b;bL=0;}continue;}f32 c=TE[m][e*4+k];int r=max(0,(int)lroundf(L-c));f32 t=c+V[(size_t)w*36+k*9+r];if(t<bc){bc=t;bd=d;bk=k;bL=r;}if(L==0&&b!=k){c=TE[m][e*4+b];r=max(0,(int)lroundf(8-c));t=c+0.5f*(1-VN[m][e*4+k]/VN[m][e*4+b])+V[(size_t)w*36+b*9+r];if(t<bc){bc=t;bd=d;bk=b;bL=r;}}}
  if(bc>1e8)break;f32*o=out+n*5;o[0]=B+j*gST;o[1]=B+i*gST;o[2]=ANG[bd];o[3]=bk;o[4]=LEN[bd];n++;u=NID[m][(i+DY[bd])*W+j+DX[bd]];k=bk;L=bL;}return n;}
extern "C" void p2_viewxy(int m,int cx,int cy,double al,f32*o){Off O;setoff(al,O);vw(M[m],M[m].H-cy,cx,O,o);}
// value lookup (bilinear over available nodes); returns large values off the corridor
f32 p2_value(int s,f32 x,f32 y,int k,int L){int m=s/5;const vector<f32>&V=SOL[s].V;if(V.empty())return 1e9;const f32*sc=SC[m][s%5];f32 d=hypotf(sc[2]-x,sc[3]-y);if(d<1.5f*gST)return max(0.f,(d-6)/8);f32 gx=(x-B)/gST,gy=(y-B)/gST;int j=floorf(gx),i=floorf(gy);f32 a=gx-j,b=gy-i,sw=0,sv=0;for(int di=0;di<2;di++)for(int dj=0;dj<2;dj++){int ii=i+di,jj=j+dj;if(ii<0||jj<0||ii>=GH[m]||jj>=GW[m])continue;int c=NID[m][ii*GW[m]+jj];if(c<0)continue;f32 v=V[(size_t)c*36+k*9+L];if(v>1e8f)continue;f32 w=(di?b:1-b)*(dj?a:1-a);sw+=w;sv+=w*v;}return sw>0.2f?sv/sw+(1-sw)*10:1e6f;}

extern "C" void p2_startvals(f32*o){for(int s=0;s<30;s++){int m=s/5,si,sj;nearest(m,SC[m][s%5][0],SC[m][s%5][1],si,sj);int u=NID[m][si*GW[m]+sj];for(int k=0;k<4;k++)o[s*4+k]=SOL[s].V[(size_t)u*36+k*9];}}
