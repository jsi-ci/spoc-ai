// Fast replica of ESA's Morphing Rovers evaluator + hand-written backpropagation through the full rollout.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <cstring>
#include <algorithm>
#include <random>
#include <omp.h>
using namespace std;
#include "shared.h"
// ---- chromosome layout (floats) ----
enum{MASK=0,BIN=484,BC1=BIN+40,BC2=BC1+8,BL3=BC2+16,BL4=BL3+40,BO=BL4+40,WI=BO+2,WC1=WI+360,WC2=WC1+968,WL2=WC2+2048,WL3=WL2+10240,WL4=WL3+1600,WR=WL4+1600,WO=WR+1600,NP=WO+80}; // NP=19126 then 7 ints
Map M[6];f32 SC[6][5][4];
static vector<f32> FM[6]; static bool haveF=false; // dense features [r][c][16], window anchored top-left
static int A1=2,A2=2,A3=2,A4=2,A5=2,P1=1,P2=1;
extern "C" int rv_load(const char*fn){FILE*f=fopen(fn,"rb");if(!f)return -1;int n;if(!fread(&n,4,1,f))return -1;for(int i=0;i<6;i++){int s[2];if(!fread(s,4,2,f))return -1;M[i].H=s[0];M[i].W=s[1];M[i].h.resize((size_t)s[0]*s[1]);if(!fread(M[i].h.data(),4,M[i].h.size(),f))return -1;}if(!fread(SC,4,120,f))return -1;fclose(f);return 0;}
static inline void act(int t,f32*x,int n){switch(t){case 0:
#pragma omp simd
 for(int i=0;i<n;i++)x[i]=1/(1+expf(-x[i]));break;case 1:for(int i=0;i<n;i++)x[i]=min(1.f,max(0.f,x[i]/6+0.5f));break;case 2:
#pragma omp simd
 for(int i=0;i<n;i++)x[i]=tanhf(x[i]);break;case 3:for(int i=0;i<n;i++)x[i]=min(1.f,max(-1.f,x[i]));break;case 4:for(int i=0;i<n;i++)x[i]=x[i]/(1+fabsf(x[i]));break;case 5:for(int i=0;i<n;i++)x[i]=x[i]>20?x[i]:log1pf(expf(x[i]));break;case 6:for(int i=0;i<n;i++)x[i]=max(0.f,x[i]);break;}}
// derivative as a function of the output y
static inline void dact(int t,const f32*y,f32*g,int n){switch(t){case 0:for(int i=0;i<n;i++)g[i]*=y[i]*(1-y[i]);break;case 1:for(int i=0;i<n;i++)g[i]*=(y[i]>0&&y[i]<1)?1/6.f:0;break;case 2:for(int i=0;i<n;i++)g[i]*=1-y[i]*y[i];break;case 3:for(int i=0;i<n;i++)g[i]*=(y[i]>-1&&y[i]<1)?1.f:0.f;break;case 4:for(int i=0;i<n;i++){f32 a=1-fabsf(y[i]);g[i]*=a*a;}break;case 5:for(int i=0;i<n;i++)g[i]*=1-expf(-y[i]);break;case 6:for(int i=0;i<n;i++)g[i]*=y[i]>0?1.f:0.f;break;}}
extern "C" void rv_arch(const int*a){P1=a[0];P2=a[1];A1=a[2];A2=a[3];A3=a[4];A4=a[5];A5=a[6];}
// Dense convolutional features. Requires zero-sum conv1 filters (then the centre-height subtraction cancels).
extern "C" void rv_features(const f32*x){
 for(int m=0;m<6;m++){int H=M[m].H,W=M[m].W;const f32*h=M[m].h.data();int H1=H-10,W1=W-10;vector<f32> C((size_t)H1*W1*8);
  #pragma omp parallel for schedule(static)
  for(int r=0;r<H1;r++){vector<f32> row(W1);for(int k=0;k<8;k++){f32 b=x[BC1+k];fill(row.begin(),row.end(),0.f);const f32*K=x+WC1+k*121;for(int i=0;i<11;i++)for(int j=0;j<11;j++){f32 w=K[i*11+j]/255.f;const f32*p=h+(size_t)(r+i)*W+j;const f32*p0=h+(size_t)r*W; 
     #pragma omp simd
     for(int c=0;c<W1;c++)row[c]+=w*(p[c]-p0[c]);}
    for(int c=0;c<W1;c++)row[c]+=b;act(A1,row.data(),W1);for(int c=0;c<W1;c++)C[((size_t)r*W1+c)*8+k]=row[c];}}
  // pool1 (offset 2)
  int H2=H1-2,W2=W1-2;vector<f32> P((size_t)H2*W2*8);
  #pragma omp parallel for schedule(static)
  for(int r=0;r<H2;r++)for(int c=0;c<W2;c++){const f32*a=&C[((size_t)r*W1+c)*8],*b=a+16,*d=a+(size_t)2*W1*8,*e=d+16;f32*o=&P[((size_t)r*W2+c)*8];if(P1)for(int k=0;k<8;k++)o[k]=0.25f*(a[k]+b[k]+d[k]+e[k]);else for(int k=0;k<8;k++)o[k]=max(max(a[k],b[k]),max(d[k],e[k]));}
  vector<f32>().swap(C);
  int H3=H2-12,W3=W2-12;vector<f32> D((size_t)H3*W3*16);f32 w2[4][4][8][16];for(int o=0;o<16;o++)for(int k=0;k<8;k++)for(int i=0;i<4;i++)for(int j=0;j<4;j++)w2[i][j][k][o]=x[WC2+((o*8+k)*4+i)*4+j];
  #pragma omp parallel for schedule(static)
  for(int r=0;r<H3;r++)for(int c=0;c<W3;c++){f32 o[16];for(int q=0;q<16;q++)o[q]=x[BC2+q];for(int i=0;i<4;i++)for(int j=0;j<4;j++){const f32*p=&P[((size_t)(r+4*i)*W2+c+4*j)*8];for(int k=0;k<8;k++){f32 pk=p[k];const f32*w=w2[i][j][k];
     #pragma omp simd
     for(int q=0;q<16;q++)o[q]+=pk*w[q];}}act(A3,o,16);memcpy(&D[((size_t)r*W3+c)*16],o,64);}
  vector<f32>().swap(P);
  FM[m].assign((size_t)H*W*16,0);int H4=H3-8,W4=W3-8;
  #pragma omp parallel for schedule(static)
  for(int r=0;r<H4;r++)for(int c=0;c<W4;c++){const f32*a=&D[((size_t)r*W3+c)*16],*b=a+8*16,*d=a+(size_t)8*W3*16,*e=d+8*16;f32*o=&FM[m][((size_t)r*W+c)*16];if(P2)for(int k=0;k<16;k++)o[k]=0.25f*(a[k]+b[k]+d[k]+e[k]);else for(int k=0;k<16;k++)o[k]=max(max(a[k],b[k]),max(d[k],e[k]));}
 }haveF=true;}
static inline void getF(int m,int row,int col,f32*F){const Map&mp=M[m];for(int i=0;i<4;i++)for(int j=0;j<4;j++){const f32*p=&FM[m][((size_t)(row-44+16*i)*mp.W+(col-44+16*j))*16];for(int k=0;k<16;k++)F[k*16+i*4+j]=p[k];}}
// Direct conv network on the 89x89 window (exact path, any filters). Optionally keeps activations for backprop.
struct ConvTape{f32 in[89*89];f32 c1[8][40*40];f32 p1[8][20*20];f32 c2[16][81];};
static void convF(const f32*x,int m,int row,int col,f32*F,ConvTape&T){const Map&mp=M[m];f32 h0=mp.h[(size_t)row*mp.W+col];for(int i=0;i<89;i++){const f32*p=&mp.h[(size_t)(row-44+i)*mp.W+col-44];for(int j=0;j<89;j++)T.in[i*89+j]=(p[j]-h0)/255.f;}
 for(int k=0;k<8;k++){const f32*K=x+WC1+k*121;f32*o=T.c1[k];for(int i=0;i<1600;i++)o[i]=x[BC1+k];
  // even-column compaction so the inner loop vectorises
  static thread_local f32 ev[2][89*45];if(k==0)for(int i=0;i<89;i++)for(int j=0;j<89;j++)ev[j&1][i*45+(j>>1)]=T.in[i*89+j];
  for(int r=0;r<40;r++){f32*oo=o+r*40;for(int i=0;i<11;i++)for(int j=0;j<11;j++){f32 w=K[i*11+j];const f32*p=ev[j&1]+(2*r+i)*45+(j>>1);
    #pragma omp simd
    for(int c=0;c<40;c++)oo[c]+=w*p[c];}}act(A1,o,1600);
  for(int r=0;r<20;r++)for(int c=0;c<20;c++){f32 a=o[2*r*40+2*c],b=o[2*r*40+2*c+1],d=o[(2*r+1)*40+2*c],e=o[(2*r+1)*40+2*c+1];T.p1[k][r*20+c]=P1?0.25f*(a+b+d+e):max(max(a,b),max(d,e));}}
 for(int q=0;q<16;q++){f32*o=T.c2[q];for(int r=0;r<9;r++)for(int c=0;c<9;c++){f32 s=x[BC2+q];for(int k=0;k<8;k++){const f32*w=x+WC2+(q*8+k)*16;const f32*p=T.p1[k]+2*r*20+2*c;for(int i=0;i<4;i++)for(int j=0;j<4;j++)s+=w[i*4+j]*p[i*20+j];}o[r*9+c]=s;}act(A3,o,81);
  for(int i=0;i<4;i++)for(int j=0;j<4;j++){f32 a=o[2*i*9+2*j],b=o[2*i*9+2*j+1],d=o[(2*i+1)*9+2*j],e=o[(2*i+1)*9+2*j+1];F[q*16+i*4+j]=P2?0.25f*(a+b+d+e):max(max(a,b),max(d,e));}}}
static void convB(const f32*x,const f32*gF,ConvTape&T,f32*G){f32 g2[16][81];f32 gp[8][400];memset(gp,0,sizeof gp);memset(g2,0,sizeof g2);
 for(int q=0;q<16;q++){f32*g=g2[q];const f32*o=T.c2[q];for(int i=0;i<4;i++)for(int j=0;j<4;j++){f32 v=gF[q*16+i*4+j];int id[4]={2*i*9+2*j,2*i*9+2*j+1,(2*i+1)*9+2*j,(2*i+1)*9+2*j+1};if(P2)for(int z=0;z<4;z++)g[id[z]]+=0.25f*v;else{int b=0;for(int z=1;z<4;z++)if(o[id[z]]>o[id[b]])b=z;g[id[b]]+=v;}}dact(A3,o,g,81);
  for(int r=0;r<9;r++)for(int c=0;c<9;c++){f32 v=g[r*9+c];if(v==0)continue;G[BC2+q]+=v;for(int k=0;k<8;k++){const f32*w=x+WC2+(q*8+k)*16;f32*gw=G+WC2+(q*8+k)*16;const f32*p=T.p1[k]+2*r*20+2*c;f32*gg=gp[k]+2*r*20+2*c;for(int i=0;i<4;i++)for(int j=0;j<4;j++){gw[i*4+j]+=v*p[i*20+j];gg[i*20+j]+=v*w[i*4+j];}}}}
 static thread_local f32 ev[2][89*45];for(int i=0;i<89;i++)for(int j=0;j<89;j++)ev[j&1][i*45+(j>>1)]=T.in[i*89+j];
 for(int k=0;k<8;k++){f32 g[1600]={0};const f32*o=T.c1[k];for(int r=0;r<20;r++)for(int c=0;c<20;c++){f32 v=gp[k][r*20+c];int id[4]={2*r*40+2*c,2*r*40+2*c+1,(2*r+1)*40+2*c,(2*r+1)*40+2*c+1};if(P1)for(int z=0;z<4;z++)g[id[z]]+=0.25f*v;else{int b=0;for(int z=1;z<4;z++)if(o[id[z]]>o[id[b]])b=z;g[id[b]]+=v;}}dact(A1,o,g,1600);
  f32 s=0;for(int i=0;i<1600;i++)s+=g[i];G[BC1+k]+=s;f32*gk=G+WC1+k*121;for(int i=0;i<11;i++)for(int j=0;j<11;j++){f32 a=0;for(int r=0;r<40;r++){const f32*p=ev[j&1]+(2*r+i)*45+(j>>1);const f32*gr=g+r*40;
     #pragma omp simd reduction(+:a)
     for(int c=0;c<40;c++)a+=gr[c]*p[c];}gk[i*11+j]+=a;}}}
void view_core(const f32*hm,int W,int row,int col,double alpha,f32*m,f32*gc,f32*gr,f32*ox,f32*oy);
void view_lite(const f32*hm,int W,int row,int col,double alpha,f32*m);
static inline void view(const Map&mp,int row,int col,double alpha,f32*m,f32*gc,f32*gr,f32*ox,f32*oy){view_core(mp.h.data(),mp.W,row,col,alpha,m,gc,gr,ox,oy);}
// label fields from the planner
struct Field{int st,gw,gh;vector<f32> head,V;};static Field FL[30];
extern "C" void rv_field(int s,int st,int gw,int gh,const f32*head,const f32*V){FL[s].st=st;FL[s].gw=gw;FL[s].gh=gh;FL[s].head.assign(head,head+gw*gh);FL[s].V.assign(V,V+gw*gh);}
static bool label(int s,f32 x,f32 y,double&th){const Field&F=FL[s];if(!F.gw)return false;double c=0,q=0;f32 gx=(x-53)/F.st,gy=(y-53)/F.st;int j=floorf(gx),i=floorf(gy);f32 a=gx-j,b=gy-i;for(int di=0;di<2;di++)for(int dj=0;dj<2;dj++){int ii=i+di,jj=j+dj;if(ii<0||jj<0||ii>=F.gh||jj>=F.gw)continue;f32 h=F.head[ii*F.gw+jj];if(h>50)continue;f32 w=(di?b:1-b)*(dj?a:1-a);c+=w*cos(h);q+=w*sin(h);}if(c==0&&q==0)return false;th=atan2(q,c);return true;}

// ---- look-ahead expert: exact dynamics for h steps per candidate turn x {hold, morph}, then planner time-to-go ----
static const int NQ=17;struct Exp{f32 q[2][NQ];f32 qb;int wb,sb;bool can;};
static void simviews(const Map&mp,f32 px,f32 py,double al,f32*m,f32&mn2){view_lite(mp.h.data(),mp.W,mp.H-(int)nearbyintf(py),(int)nearbyintf(px),al,m);mn2=0;for(int q=0;q<121;q++)mn2+=m[q]*m[q];}
static void expert(const f32*x,const f32*fn,int sc,f32 px,f32 py,double al,f32 v0,int mode,int cd,int best,int h,Exp&E){int m=sc/5;const Map&mp=M[m];const f32*S=SC[m][sc%5];f32 tx=S[2],ty=S[3];f32 lo=52,hx=mp.W-52,hy=mp.H-52;
 f32 x1=px+11*v0*(f32)cos(al),y1=py+11*v0*(f32)sin(al);E.can=cd==0&&best!=mode;E.qb=1e9;E.wb=NQ/2;E.sb=0;bool in1=lo<=x1&&x1<=hx&&lo<=y1&&y1<=hy;
 for(int i=0;i<NQ;i++){double a1=al+(M_PI/4)*(-1+2.0*i/(NQ-1));f32 ca=cos(a1),sa=sin(a1);f32 vw[121],mn2;if(in1)simviews(mp,x1,y1,a1,vw,mn2);
  for(int sw=0;sw<=(E.can?1:0);sw++){int k=sw?best:mode,c=sw?8:max(0,cd-1);f32 X=x1,Y=y1;f32 cost=1;bool done=false;if(!in1){E.q[sw][i]=1e4;continue;}
   for(int j=0;j<h;j++){f32 v;if(j==0)v=vel(x+k*121,fn[k],vw,mn2,nullptr,nullptr,nullptr);else{f32 w2[121],n2;simviews(mp,X,Y,a1,w2,n2);v=vel(x+k*121,fn[k],w2,n2,nullptr,nullptr,nullptr);}X+=11*v*ca;Y+=11*v*sa;if(c>0)c--;if(!(lo<=X&&X<=hx&&lo<=Y&&Y<=hy)){cost+=1e4;done=true;break;}f32 d=hypotf(tx-X,ty-Y);if(d<=6){cost+=j;done=true;break;}cost+=1;}
   if(!done)cost+=tube_value(sc,X,Y,k,c);E.q[sw][i]=cost;if(cost<E.qb){E.qb=cost;E.wb=i;E.sb=sw;}}}
 if(!E.can)memcpy(E.q[1],E.q[0],sizeof E.q[0]);}

// ---- local beam expert: for every first action (turn x {hold,morph}) an independent small beam in exact dynamics ----
struct EN{f32 x,y;double al;int k,c,b;f32 g,f,X,Y;};
static inline bool evalnode(const f32*x,const f32*fn,const Map&mp,int sc,f32 tx,f32 ty,EN&n){f32 m[121],mn2;simviews(mp,n.x,n.y,n.al,m,mn2);f32 v;if(n.c==0){f32 bv=-1;v=0;for(int k=0;k<4;k++){f32 a=vel(x+k*121,fn[k],m,mn2,nullptr,nullptr,nullptr);if(k==n.k)v=a;if(a>bv){bv=a;n.b=k;}}}else{v=vel(x+n.k*121,fn[n.k],m,mn2,nullptr,nullptr,nullptr);n.b=n.k;}
 n.X=n.x+11*v*(f32)cos(n.al);n.Y=n.y+11*v*(f32)sin(n.al);if(!(52<=n.X&&n.X<=mp.W-52&&52<=n.Y&&n.Y<=mp.H-52)){n.f=1e6;return false;}f32 d=hypotf(tx-n.X,ty-n.Y);if(d<=6){n.f=n.g;return true;}n.f=n.g+1+tube_value(sc,n.X,n.Y,n.k,max(0,n.c-1));return false;}
static int HOLD=0;extern "C" void rv_hold(int h){HOLD=h;}
static void expert2(const f32*x,const f32*fn,int sc,f32 px,f32 py,double al,f32 v0,int mode,int cd,int best,int D,int nb,int nq2,Exp&E){int m=sc/5;const Map&mp=M[m];const f32*S=SC[m][sc%5];f32 tx=S[2],ty=S[3];f32 x1=px+11*v0*(f32)cos(al),y1=py+11*v0*(f32)sin(al);E.can=cd==0&&best!=mode;E.qb=1e9;E.wb=NQ/2;E.sb=0;
 if(!(52<=x1&&x1<=mp.W-52&&52<=y1&&y1<=mp.H-52)){for(int i=0;i<NQ;i++)E.q[0][i]=E.q[1][i]=1e4;return;}
 EN bm[16],ch[16*2*16];EN rt[2][NQ];bool done0[2][NQ];f32 fm=1e9;for(int sw=0;sw<=(E.can?1:0);sw++)for(int i=0;i<NQ;i++){EN&n=rt[sw][i];n.x=x1;n.y=y1;n.al=al+(M_PI/4)*(-1+2.0*i/(NQ-1));n.k=sw?best:mode;n.c=sw?8:max(0,cd-1);n.g=1;done0[sw][i]=evalnode(x,fn,mp,sc,tx,ty,n);fm=min(fm,n.f);}
 for(int sw=0;sw<=(E.can?1:0);sw++)for(int i=0;i<NQ;i++){EN r=rt[sw][i];f32 bestf=r.f;if(!done0[sw][i]&&r.f<fm+6&&D>1){int nbm=1;bm[0]=r;f32 fin=1e9;f32 lastbest=r.f;
   for(int d=1;d<D;d++){int nc=0;for(int z=0;z<nbm;z++){EN&p=bm[z];const bool hold=d<=HOLD;for(int s=0;s<=((p.c==0&&p.b!=p.k)?1:0);s++)for(int q=0;q<(hold?1:nq2);q++){EN&c=ch[nc];c.x=p.X;c.y=p.Y;c.al=hold?p.al:p.al+(M_PI/4)*(nq2>1?-1+2.0*q/(nq2-1):0);c.k=s?p.b:p.k;c.c=s?8:max(0,p.c-1);c.g=p.g+1;if(evalnode(x,fn,mp,sc,tx,ty,c)){fin=min(fin,c.f);continue;}if(c.f<1e5f)nc++;}}
    if(fin<1e8)break;if(!nc)break;int kn=min(nb,nc);partial_sort(ch,ch+min(nc,nb*3),ch+nc,[](const EN&a,const EN&b){return a.f<b.f;});nbm=0;for(int z=0;z<min(nc,nb*3)&&nbm<kn;z++){bool dup=false;for(int y=0;y<nbm;y++)if(fabsf(bm[y].X-ch[z].X)+fabsf(bm[y].Y-ch[z].Y)<2&&bm[y].k==ch[z].k)dup=true;if(!dup)bm[nbm++]=ch[z];}lastbest=bm[0].f;}
   bestf=fin<1e8?fin:lastbest;}
  else if(!done0[sw][i]&&r.f<1e5f)bestf=r.f+0.5f;
  E.q[sw][i]=bestf;if(bestf<E.qb){E.qb=bestf;E.wb=i;E.sb=sw;}}
 if(!E.can)memcpy(E.q[1],E.q[0],sizeof E.q[0]);}
struct Step{f32 s[9];f32 h1[40],F[256],h2[40],h3[40];f32 m[121],gc[121],gr[121],ox[121],oy[121];f32 o0,o1raw;double alpha;f32 px,py,v,va,vb,vc;int row,col,mode,nmode,cd,sw;f32 im,iw,gap;f32 q[NQ];f32 l0,w0,qreg;};
struct Rec{f32 s[9];int row,col;f32 im,l0,w0;f32 q[NQ];};struct Seq{int sc;vector<Rec> r;};static vector<Seq> BUF;static size_t BUFCAP=3000,BUFPOS=0;static f32 SW[30]={0};static int SUBN=30,SUB[30];
struct Opt{int conv;      // 1: evaluate conv directly (exact), 0: dense cache
 int grad;                // 0 none,1 task (through dynamics), 2 imitation, 3 both
 int fgrad;               // include d(features)/d(position)
 f32 beta;                // expert mixing
 f32 noise;               // heading noise std (rad)
 f32 lam;                 // clip of adjoint norm on (pos,angle)
 f32 imw;                 // imitation weight
 f32 disc;                // adjoint decay per step
 f32 modew;               // weight of mode-command supervision
 int trainconv;f32 pad;int look;f32 qw;int xp;int msup;f32 smooth;int store;int nb;int nq2; // pad>0: horizon limit (debug)
};
static inline void mv(const f32*W,const f32*x,f32*y,int r,int c){for(int i=0;i<r;i++){f32 s=0;const f32*w=W+(size_t)i*c;
 #pragma omp simd reduction(+:s)
 for(int j=0;j<c;j++)s+=w[j]*x[j];y[i]+=s;}}
static inline void mtv(const f32*W,const f32*g,f32*y,int r,int c){for(int i=0;i<r;i++){f32 v=g[i];const f32*w=W+(size_t)i*c;
 #pragma omp simd
 for(int j=0;j<c;j++)y[j]+=v*w[j];}}
static inline void outer(f32*G,const f32*g,const f32*x,int r,int c){for(int i=0;i<r;i++){f32 v=g[i];f32*w=G+(size_t)i*c;
 #pragma omp simd
 for(int j=0;j<c;j++)w[j]+=v*x[j];}}
// one scenario. returns fitness; T = steps (or 500); grad accumulates into G
static double run(const f32*x,int sc,const Opt&o,unsigned seed,f32*G,int*Tout,f32*traj,vector<Step>&tp,f32*dend,double*imloss,vector<ConvTape>*ct){
 int m=sc/5;const Map&mp=M[m];const f32*S=SC[m][sc%5];f32 px=S[0],py=S[1];f32 tx=S[2],ty=S[3];f32 dx=tx-px,dy=ty-py;f32 d0=sqrtf(dx*dx+dy*dy);f32 tmin=d0/11.f;double al=0;f32 eff=0;int mode=0,cd=0;f32 h[40]={0};
 f32 fn[4];for(int k=0;k<4;k++){f32 s=0;for(int q=0;q<121;q++)s+=x[k*121+q]*x[k*121+q];fn[k]=sqrtf(s);}
 f32 lo=52,hx=mp.W-52,hy=mp.H-52;mt19937 rg(seed*7919u+sc*104729u+1);normal_distribution<f32> nd(0,1);
 int n=0;double fit=0;bool ok=false,out=false;f32 dist=d0;int T=500;static thread_local Step tmp;static thread_local ConvTape ctmp;
 const int HZ=o.pad>0?(int)o.pad:500;for(int t=0;t<HZ;t++){Step&z=G?tp[t]:tmp;
  z.px=px;z.py=py;z.alpha=al;z.mode=mode;int col=(int)nearbyintf(px),row=mp.H-(int)nearbyintf(py);z.row=row;z.col=col;
  view(mp,row,col,al,z.m,z.gc,z.gr,z.ox,z.oy);
  double ats=atan2((double)dy,(double)dx);double ad=ats-al;ad=fmod(ad+M_PI,2*M_PI);if(ad<0)ad+=2*M_PI;ad-=M_PI;
  z.s[0]=eff;z.s[1]=cd/8.f;z.s[2]=(f32)(ad/M_PI);z.s[3]=sqrtf(dx*dx+dy*dy)/d0;z.s[4]=(f32)(al/M_PI/2);for(int k=0;k<4;k++)z.s[5+k]=k==mode;z.cd=cd;
  if(o.conv)convF(x,m,row,col,z.F,ct?(*ct)[t]:ctmp);else getF(m,row,col,z.F);
  memcpy(z.h1,x+BIN,160);mv(x+WI,z.s,z.h1,40,9);act(A2,z.h1,40);
  memcpy(z.h2,x+BL3,160);mv(x+WL2,z.F,z.h2,40,256);mv(x+WL3,z.h1,z.h2,40,40);act(A4,z.h2,40);
  memcpy(z.h3,x+BL4,160);mv(x+WL4,z.h2,z.h3,40,40);mv(x+WR,h,z.h3,40,40);act(A5,z.h3,40);memcpy(h,z.h3,160);
  f32 o0=x[BO],o1=x[BO+1];for(int k=0;k<40;k++){o0+=x[WO+k]*h[k];o1+=x[WO+40+k]*h[k];}z.o0=o0;z.o1raw=o1;f32 w=min(1.f,max(-1.f,o1));
  f32 mn2=0;for(int q=0;q<121;q++)mn2+=z.m[q]*z.m[q];
  f32 v=vel(x+mode*121,fn[mode],z.m,mn2,&z.va,&z.vb,&z.vc);z.v=v;eff=v;z.sw=0;z.gap=0;
  int bst=mode;if(cd==0){int b=0;f32 bv=-1,cv=0;for(int k=0;k<4;k++){f32 a,bb,c;f32 vk=vel(x+k*121,fn[k],z.m,mn2,&a,&bb,&c);if(vk>bv){bv=vk;b=k;}if(k==mode)cv=vk;}z.gap=bv-cv;bst=b;if(b!=mode)z.sw=1;}
  bool morph=o0>0;z.iw=0;z.w0=0;z.l0=0;if(o.beta>0||o.imw>0||o.qw>0){z.iw=1;double th;if(o.xp){Exp E;if(o.nb>0)expert2(x,fn,sc,px,py,al,v,mode,cd,bst,o.look,o.nb,o.nq2,E);else expert(x,fn,sc,px,py,al,v,mode,cd,bst,o.look,E);z.im=-1+2.f*E.wb/(NQ-1);
     bool useS=o.msup&&E.can;f32 b0=1e9,b1=1e9;for(int i=0;i<NQ;i++){b0=min(b0,E.q[0][i]);b1=min(b1,E.q[1][i]);}if(useS){z.l0=b1<b0?1:-1;z.w0=min(5.f,fabsf(b1-b0));}
     bool xb=o.beta>0&&uniform_real_distribution<f32>(0,1)(rg)<o.beta;if(xb){w=z.im;if(o.msup)morph=E.sb;}if(o.xp&2)w=z.im;if(o.xp&4)morph=E.sb;
     const f32*Q=E.q[(morph&&E.can)?1:0];f32 mq=1e9;for(int i=0;i<NQ;i++){f32 a=Q[max(0,i-1)],b=Q[i],c=Q[min(NQ-1,i+1)];z.q[i]=0.25f*a+0.5f*b+0.25f*c;mq=min(mq,z.q[i]);}for(int i=0;i<NQ;i++)z.q[i]=min(z.q[i]-mq,20.f);
     if(!xb||true){f32 g=(min(1.f,max(-1.f,o1))+1)*0.5f*(NQ-1);int i=min(NQ-2,(int)g);z.qreg=z.q[i]+(g-i)*(z.q[i+1]-z.q[i]);}
    }else{if(!label(sc,px,py,th))th=ats;double e=fmod(th-al+M_PI,2*M_PI);if(e<0)e+=2*M_PI;e-=M_PI;f32 lb=(f32)min(1.0,max(-1.0,e/(M_PI/4)));z.im=lb;if(o.beta>0&&uniform_real_distribution<f32>(0,1)(rg)<o.beta)w=lb;}}
  if(cd==0&&morph){if(bst!=mode)cd=9;mode=bst;}
  z.nmode=mode;if(cd>0)cd--;
  px=px+(11.f*v)*(f32)cos(al);py=py+(11.f*v)*(f32)sin(al);al=al+(M_PI/4)*(double)w;if(o.noise>0)al+=o.noise*nd(rg);
  if(traj){traj[t*6]=px;traj[t*6+1]=py;traj[t*6+2]=al;traj[t*6+3]=mode;traj[t*6+4]=v;traj[t*6+5]=o0;}
  n=t+1;dx=tx-px;dy=ty-py;dist=sqrtf(dx*dx+dy*dy);
  if(!(lo<=px&&px<=hx&&lo<=py&&py<=hy)){out=true;break;}
  if(dist<=6.f){ok=true;T=t;break;}}
 if(ok)fit=T/tmin;else{T=500;fit=(1+dist/d0)*500/tmin;}
 *Tout=ok?T:-n;*dend=dist;
 if(o.store==1&&G){Seq q;q.sc=sc;q.r.resize(n);for(int t=0;t<n;t++){Step&z=tp[t];Rec&r=q.r[t];memcpy(r.s,z.s,36);r.row=z.row;r.col=z.col;r.im=z.im;r.l0=z.l0;r.w0=z.w0;memcpy(r.q,z.q,sizeof r.q);}
  #pragma omp critical
  {if(BUF.size()<BUFCAP)BUF.push_back(move(q));else{BUF[BUFPOS]=move(q);BUFPOS=(BUFPOS+1)%BUFCAP;}}}
 if(o.store==2)return fit;
 if(!G)return fit;
 // ------- backward -------
 f32 wt=1.f/(30*tmin);f32 lpx=0,lpy=0,lal=0,lef=0;f32 lh[40]={0};bool task=o.grad&1,imi=o.grad&2;
 if(task){Step&z=tp[n-1];f32 ux=-dx/dist,uy=-dy/dist;f32 sp=11*z.v;if(ok){f32 cosp=-(ux*(f32)cos(z.alpha)+uy*(f32)sin(z.alpha));f32 eff_sp=max(0.3f*sp,sp*cosp);lpx=wt*ux/eff_sp;lpy=wt*uy/eff_sp;}else{lpx=wt*ux/4;lpy=wt*uy/4;}}
 const f32 q4=(f32)(M_PI/4);double il=0;
 for(int t=n-1;t>=0;t--){Step&z=tp[t];f32 ca=cos(z.alpha),sa=sin(z.alpha);
  // reverse: al' = al + q4*w ; p' = p + 11 v dir(al); eff'=v
  f32 g1=0,g0=0;if(task){g1=lal*q4;if((z.o1raw>=1&&g1<0)||(z.o1raw<=-1&&g1>0))g1=0;}
  const f32 sw_=SW[sc]>0?SW[sc]:1.f;if(imi&&z.iw>0){if(o.imw>0){f32 e=z.o1raw-z.im;if((z.im>=1&&e>0)||(z.im<=-1&&e<0))e=0;il+=e*e;g1+=sw_*o.imw*2*e;}
   if(o.qw>0){f32 c=min(1.f,max(-1.f,z.o1raw));f32 g=(c+1)*0.5f*(NQ-1);int i=min(NQ-2,max(0,(int)g));f32 sl=(z.q[i+1]-z.q[i])*0.5f*(NQ-1);sl=min(4.f,max(-4.f,sl));if((z.o1raw>=1&&sl<0)||(z.o1raw<=-1&&sl>0))sl=0;else if(fabsf(z.o1raw)>1)sl+=(z.o1raw>0?1.f:-1.f);g1+=sw_*o.qw*sl;if(o.imw<=0)il+=z.qreg;}
   if(o.msup&&z.w0>0){f32 p=1/(1+expf(-z.l0*z.o0*2));g0-=sw_*o.modew*z.w0*z.l0*(1-p)*2;}}
  f32 gv=0;if(task){gv=11*(lpx*ca+lpy*sa)+lef;}
  f32 npx=lpx,npy=lpy,nal=lal+11*z.v*(-lpx*sa+lpy*ca),nef=0;
  if(task){ // velocity wrt mask, view
   const f32*f=x+z.mode*121;f32*gm=G+z.mode*121;f32 a=gv*z.va,b=gv*z.vb,c=gv*z.vc;f32 gx=0,gy=0,ga=0;
   // dm_k = grad h(p+off) - grad h(p) ; off rotates with alpha: d(col)/da = -row_off... (x=col, y=-row)
   f32 c0=z.gc[60],r0=z.gr[60];
   #pragma omp simd reduction(+:gx,gy,ga)
   for(int q=0;q<121;q++){f32 gmq=a*f[q]+b*z.m[q];gx+=gmq*(z.gc[q]-c0);gy+=gmq*(z.gr[q]-r0);ga+=gmq*(z.gc[q]*z.oy[q]-z.gr[q]*z.ox[q]);}
   for(int q=0;q<121;q++)gm[q]+=a*z.m[q]+c*f[q];
   npx+=gx;npy-=gy;nal+=ga;}
  // network
  f32 d3[40];for(int k=0;k<40;k++)d3[k]=lh[k]+g1*x[WO+40+k]+g0*x[WO+k];
  G[BO]+=g0;G[BO+1]+=g1;for(int k=0;k<40;k++){G[WO+k]+=g0*z.h3[k];G[WO+40+k]+=g1*z.h3[k];}
  dact(A5,z.h3,d3,40);for(int k=0;k<40;k++)G[BL4+k]+=d3[k];outer(G+WL4,d3,z.h2,40,40);static const f32 zero[40]={0};const f32*hp=t?tp[t-1].h3:zero;outer(G+WR,d3,hp,40,40);
  f32 nh[40]={0};mtv(x+WR,d3,nh,40,40);f32 d2[40]={0};mtv(x+WL4,d3,d2,40,40);dact(A4,z.h2,d2,40);for(int k=0;k<40;k++)G[BL3+k]+=d2[k];outer(G+WL2,d2,z.F,40,256);outer(G+WL3,d2,z.h1,40,40);
  f32 d1[40]={0};mtv(x+WL3,d2,d1,40,40);dact(A2,z.h1,d1,40);for(int k=0;k<40;k++)G[BIN+k]+=d1[k];outer(G+WI,d1,z.s,40,9);
  if(o.trainconv&&ct){f32 gF[256]={0};mtv(x+WL2,d2,gF,40,256);convB(x,gF,(*ct)[t],G);
   }
  if(task){f32 gs[9]={0};mtv(x+WI,d1,gs,40,9);nef=gs[0];f32 ddx=tx-z.px,ddy=ty-z.py;f32 r2=ddx*ddx+ddy*ddy+1e-6f,r=sqrtf(r2);
   // s2 = wrap(atan2(dy,dx)-al)/pi ; d atan2/dpx = ddy/r2, d/dpy = -ddx/r2
   f32 k2=gs[2]/(f32)M_PI;npx+=k2*ddy/r2;npy-=k2*ddx/r2;nal-=k2;npx-=gs[3]*ddx/(r*d0);npy-=gs[3]*ddy/(r*d0);nal+=gs[4]/(2*(f32)M_PI);
   if(o.fgrad&&haveF){f32 gF[256]={0};mtv(x+WL2,d2,gF,40,256);f32 a[256],b[256];const int e=2;getF(m,z.row,z.col+e,a);getF(m,z.row,z.col-e,b);f32 s=0;for(int k=0;k<256;k++)s+=gF[k]*(a[k]-b[k]);npx+=s/(2*e);getF(m,z.row-e,z.col,a);getF(m,z.row+e,z.col,b);s=0;for(int k=0;k<256;k++)s+=gF[k]*(a[k]-b[k]);npy+=s/(2*e);}
   if(o.lam>0){f32 nn=sqrtf(npx*npx+npy*npy)/wt; if(nn>o.lam){f32 c=o.lam/nn;npx*=c;npy*=c;}f32 an=fabsf(nal)/wt/20;if(an>o.lam)nal*=o.lam/an;}
   lpx=npx*o.disc;lpy=npy*o.disc;lal=nal*o.disc;lef=nef*o.disc;}
  f32 hn=0;for(int k=0;k<40;k++)hn+=nh[k]*nh[k];hn=sqrtf(hn);f32 hc=1;if(task&&o.lam>0&&hn/wt>20*o.lam)hc=20*o.lam*wt/hn;for(int k=0;k<40;k++)lh[k]=nh[k]*hc;}
 *imloss+=il;return fit;}
// batch over scenarios. x float[NP]
extern "C" double rv_eval(const f32*x,const Opt*o,unsigned seed,f32*grad,double*fit,int*T,f32*traj,double*imloss){
 static vector<vector<Step>> tps;static vector<vector<ConvTape>> cts;int nt=omp_get_max_threads();static vector<vector<f32>> Gs;if((int)tps.size()<nt){tps.resize(nt);Gs.resize(nt);cts.resize(nt);}double tot=0,il=0;bool g=grad&&o->grad;
 if(g)for(auto&v:Gs)v.assign(NP,0);static const int order[30]={5,12,3,0,1,2,4,6,7,8,25,26,27,28,29,10,11,13,14,15,16,17,18,19,20,21,22,23,24,9};
 #pragma omp parallel for schedule(dynamic,1) reduction(+:tot,il)
 for(int i=0;i<(SUBN<30?SUBN:30);i++){int s=SUBN<30?SUB[i]:order[i];int th=omp_get_thread_num();if(g&&tps[th].empty())tps[th].resize(500);if(g&&o->trainconv&&cts[th].empty())cts[th].resize(500);f32 de;double l=0;fit[s]=run(x,s,*o,seed,g?Gs[th].data():nullptr,&T[s],traj?traj+s*3000:nullptr,tps[th],&de,&l,(g&&o->trainconv)?&cts[th]:nullptr);tot+=fit[s];il+=l;}
 if(g){memset(grad,0,sizeof(f32)*NP);for(auto&v:Gs)for(int i=0;i<NP;i++)grad[i]+=v[i];}
 if(imloss)*imloss=il;return tot/(SUBN<30?SUBN:30);}
extern "C" void rv_view(int m,f32 px,f32 py,double al,f32*o){f32 a[121],b[121],c[121],d[121];view(M[m],M[m].H-(int)nearbyintf(py),(int)nearbyintf(px),al,o,a,b,c,d);}
extern "C" int rv_np(){return NP;}

extern "C" void rv_subset(int n,const int*id){SUBN=n;for(int i=0;i<n&&i<30;i++)SUB[i]=id[i];}
extern "C" void rv_weights(const f32*w){memcpy(SW,w,120);}
extern "C" void rv_buf(int cap,int clear){if(clear){BUF.clear();BUFPOS=0;}BUFCAP=cap;}
extern "C" int rv_bufn(){return BUF.size();}
// supervised update on stored sequences (network only: no terrain physics, no expert)
static double replay1(const f32*x,const Seq&Q,const Opt&o,f32*G,vector<Step>&tp,vector<ConvTape>*ct){int n=Q.r.size(),m=Q.sc/5;f32 h[40]={0};const f32 W=SW[Q.sc]>0?SW[Q.sc]:1.f;static thread_local ConvTape ctmp;
 for(int t=0;t<n;t++){Step&z=tp[t];const Rec&r=Q.r[t];memcpy(z.s,r.s,36);if(o.conv)convF(x,m,r.row,r.col,z.F,ct?(*ct)[t]:ctmp);else getF(m,r.row,r.col,z.F);
  memcpy(z.h1,x+BIN,160);mv(x+WI,z.s,z.h1,40,9);act(A2,z.h1,40);memcpy(z.h2,x+BL3,160);mv(x+WL2,z.F,z.h2,40,256);mv(x+WL3,z.h1,z.h2,40,40);act(A4,z.h2,40);
  memcpy(z.h3,x+BL4,160);mv(x+WL4,z.h2,z.h3,40,40);mv(x+WR,h,z.h3,40,40);act(A5,z.h3,40);memcpy(h,z.h3,160);f32 o0=x[BO],o1=x[BO+1];for(int k=0;k<40;k++){o0+=x[WO+k]*h[k];o1+=x[WO+40+k]*h[k];}z.o0=o0;z.o1raw=o1;}
 f32 lh[40]={0};double il=0;for(int t=n-1;t>=0;t--){Step&z=tp[t];const Rec&r=Q.r[t];f32 g0=0,g1=0;
  if(o.imw>0){f32 e=z.o1raw-r.im;if((r.im>=1&&e>0)||(r.im<=-1&&e<0))e=0;g1+=W*o.imw*2*e;}
  if(o.qw>0){f32 c=min(1.f,max(-1.f,z.o1raw));f32 g=(c+1)*0.5f*(NQ-1);int i=min(NQ-2,max(0,(int)g));f32 sl=(r.q[i+1]-r.q[i])*0.5f*(NQ-1);il+=W*(r.q[i]+(g-i)*(r.q[i+1]-r.q[i]));sl=min(4.f,max(-4.f,sl));if((z.o1raw>=1&&sl<0)||(z.o1raw<=-1&&sl>0))sl=0;else if(fabsf(z.o1raw)>1)sl+=(z.o1raw>0?1.f:-1.f);g1+=W*o.qw*sl;}
  if(r.w0>0){f32 p=1/(1+expf(-r.l0*z.o0*2));g0-=W*o.modew*r.w0*r.l0*(1-p)*2;if(r.l0*z.o0<=0)il+=W*r.w0;}
  f32 d3[40];for(int k=0;k<40;k++)d3[k]=lh[k]+g1*x[WO+40+k]+g0*x[WO+k];G[BO]+=g0;G[BO+1]+=g1;for(int k=0;k<40;k++){G[WO+k]+=g0*z.h3[k];G[WO+40+k]+=g1*z.h3[k];}
  dact(A5,z.h3,d3,40);for(int k=0;k<40;k++)G[BL4+k]+=d3[k];outer(G+WL4,d3,z.h2,40,40);static const f32 zero[40]={0};outer(G+WR,d3,t?tp[t-1].h3:zero,40,40);f32 nh[40]={0};mtv(x+WR,d3,nh,40,40);f32 d2[40]={0};mtv(x+WL4,d3,d2,40,40);dact(A4,z.h2,d2,40);for(int k=0;k<40;k++)G[BL3+k]+=d2[k];outer(G+WL2,d2,z.F,40,256);outer(G+WL3,d2,z.h1,40,40);f32 d1[40]={0};mtv(x+WL3,d2,d1,40,40);dact(A2,z.h1,d1,40);for(int k=0;k<40;k++)G[BIN+k]+=d1[k];outer(G+WI,d1,z.s,40,9);
  if(o.trainconv&&ct){f32 gF[256]={0};mtv(x+WL2,d2,gF,40,256);convB(x,gF,(*ct)[t],G);}
  memcpy(lh,nh,160);}
 return il;}
extern "C" double rv_replay(const f32*x,const Opt*o,const int*ids,int n,f32*grad){int nt=omp_get_max_threads();static vector<vector<Step>> tps;static vector<vector<ConvTape>> cts;static vector<vector<f32>> Gs;if((int)tps.size()<nt){tps.resize(nt);Gs.resize(nt);cts.resize(nt);}for(auto&v:Gs)v.assign(NP,0);double L=0;
 #pragma omp parallel for schedule(dynamic,1) reduction(+:L)
 for(int i=0;i<n;i++){int th=omp_get_thread_num();if(tps[th].empty())tps[th].resize(500);if(o->trainconv&&cts[th].empty())cts[th].resize(500);L+=replay1(x,BUF[ids[i]%BUF.size()],*o,Gs[th].data(),tps[th],o->trainconv?&cts[th]:nullptr);}
 memset(grad,0,sizeof(f32)*NP);for(auto&v:Gs)for(int i=0;i<NP;i++)grad[i]+=v[i];return L;}

// Global beam search in the exact dynamics with the planner's time-to-go as heuristic. Returns arrival step.
struct BN{f32 x,y;double al;signed char mode,cd;int par;f32 f;f32 w;signed char sw;};
static void beam1(const f32*x,int sc,int N,int nq,f32 cell,int*Tout,f32*traj){int m=sc/5;const Map&mp=M[m];const f32*S=SC[m][sc%5];f32 tx=S[2],ty=S[3];f32 lo=52,hx=mp.W-52,hy=mp.H-52;f32 fn[4];for(int k=0;k<4;k++){f32 s=0;for(int q=0;q<121;q++)s+=x[k*121+q]*x[k*121+q];fn[k]=sqrtf(s);}
 vector<vector<BN>> lv;lv.push_back({BN{S[0],S[1],0,0,0,-1,0,0,0}});int T=-1,bi=-1;
 for(int t=0;t<500;t++){auto&cur=lv.back();vector<BN> ch;ch.reserve(cur.size()*nq*2);int fin=-1;f32 fd=1e9;
  for(int i=0;i<(int)cur.size();i++){BN&b=cur[i];f32 vw[121],mn2;simviews(mp,b.x,b.y,b.al,vw,mn2);f32 v[4];int bs=0;for(int k=0;k<4;k++){v[k]=vel(x+k*121,fn[k],vw,mn2,nullptr,nullptr,nullptr);if(v[k]>v[bs])bs=k;}f32 X=b.x+11*v[b.mode]*(f32)cos(b.al),Y=b.y+11*v[b.mode]*(f32)sin(b.al);if(!(lo<=X&&X<=hx&&lo<=Y&&Y<=hy))continue;f32 d=hypotf(tx-X,ty-Y);if(d<=6&&d<fd){fd=d;fin=i;}
   bool can=b.cd==0&&bs!=b.mode;for(int s=0;s<=(can?1:0);s++){int k=s?bs:b.mode,c=s?8:max(0,b.cd-1);
     // all turn children share position; evaluate next-step progress per heading
     for(int q=0;q<nq;q++){f32 w=-1+2.f*q/(nq-1);double a=b.al+(M_PI/4)*w;f32 v2[121],n2;simviews(mp,X,Y,a,v2,n2);f32 vv=vel(x+k*121,fn[k],v2,n2,nullptr,nullptr,nullptr);f32 X2=X+11*vv*(f32)cos(a),Y2=Y+11*vv*(f32)sin(a);f32 h=(lo<=X2&&X2<=hx&&lo<=Y2&&Y2<=hy)?1+tube_value(sc,X2,Y2,k,max(0,c-1)):1e5f;if(h>1e4f)continue;ch.push_back(BN{X,Y,a,(signed char)k,(signed char)c,i,h,w,(signed char)s});}}}
  if(fin>=0){T=t;bi=fin;break;}if(ch.empty())break;
  // dedupe by cell/heading/mode/cooldown, keep the N best
  sort(ch.begin(),ch.end(),[](const BN&a,const BN&b){return a.f<b.f;});vector<BN> nx;nx.reserve(N);static thread_local vector<unsigned long long> seen;seen.assign(1<<16,0);for(auto&c:ch){unsigned long long key=1+(unsigned long long)(int)(c.x/cell)+((unsigned long long)(int)(c.y/cell)<<16)+((unsigned long long)(((int)floor(c.al*16/(2*M_PI)))&15)<<32)+((unsigned long long)c.mode<<40)+((unsigned long long)c.cd<<44);unsigned h=(key*0x9E3779B97F4A7C15ull)>>48;bool dup=false;while(seen[h]){if(seen[h]==key){dup=true;break;}h=(h+1)&65535;}if(dup)continue;seen[h]=key;nx.push_back(c);if((int)nx.size()>=N)break;}
  lv.push_back(move(nx));}
 *Tout=T;if(T>=0&&traj){int i=bi;for(int t=T;t>=0;t--){BN&b=lv[t][i];f32*o=traj+t*6;o[0]=b.x;o[1]=b.y;o[2]=b.al;o[3]=b.mode;o[4]=b.w;o[5]=b.cd;i=b.par;}}}
extern "C" void rv_beam(const f32*x,int N,int nq,f32 cell,int*T,f32*traj){
 #pragma omp parallel for schedule(dynamic,1)
 for(int s=0;s<30;s++)beam1(x,s,N,nq,cell,&T[s],traj?traj+s*3000:nullptr);}
extern "C" int rv_bufget(int i,int*sc,f32*o,int maxn){const Seq&q=BUF[i];*sc=q.sc;int n=min((int)q.r.size(),maxn);for(int t=0;t<n;t++){const Rec&r=q.r[t];f32*z=o+t*(14+NQ);memcpy(z,r.s,36);z[9]=r.im;z[10]=r.l0;z[11]=r.w0;z[12]=r.row;z[13]=r.col;memcpy(z+14,r.q,sizeof r.q);}return n;}
// ---- helpers for localised-edit hill climbing ----
static Opt clean0(){Opt o;memset(&o,0,sizeof o);o.disc=1;o.look=1;return o;}
static double one(const f32*x,int sc,int*T,f32*frac){static thread_local vector<f32> tj;if(tj.empty())tj.resize(3000);static thread_local vector<Step> tp;Opt o=clean0();f32 de;double l=0;double f=run(x,sc,o,0,nullptr,T,tj.data(),tp,&de,&l,nullptr);*frac=0;if(*T>0){const f32*S=SC[sc/5][sc%5];int t=*T;f32 d1=hypotf(S[2]-tj[t*6],S[3]-tj[t*6+1]),d0=hypotf(S[2]-tj[(t-1)*6],S[3]-tj[(t-1)*6+1]);*frac=min(0.f,max(-1.f,-(6-d1)/max(d0-d1,0.1f)));}return f;}
extern "C" double rv_one(const f32*x,int sc,int*T,f32*frac){return one(x,sc,T,frac);}
// evaluates every other scenario; aborts as soon as the accumulated loss exceeds the gain already made. returns 1 if completed
extern "C" int rv_check(const f32*x,int skip,const double*base,double gain,double*fit,int*T,f32*frac,const int*order){double acc=0;int bad=0;
 #pragma omp parallel for schedule(dynamic,1)
 for(int i=0;i<30;i++){int s=order[i],stop;if(s==skip)continue;
  #pragma omp atomic read
  stop=bad;
  if(stop)continue;double f=one(x,s,&T[s],&frac[s]);fit[s]=f;
  #pragma omp critical
  {acc+=f-base[s];if(acc>=gain+0.12)bad=1;}}
 return !bad;}
// activations along the clean rollout of one scenario: per step s(9) F(256) h1(40) h2(40) h3(40) o0 o1 cd sw
extern "C" int rv_act(const f32*x,int sc,f32*out){static thread_local vector<Step> tp;if(tp.empty())tp.resize(500);static thread_local vector<f32> G(NP);Opt o=clean0();o.store=2;f32 de;double l=0;int T;size_t bn=BUF.size();(void)bn;Opt q=o;q.store=2;int save=0;(void)save;
 // run with tape
 double f=run(x,sc,q,0,G.data(),&T,nullptr,tp,&de,&l,nullptr);(void)f;int n=T>0?T+1:-T;for(int t=0;t<n;t++){Step&z=tp[t];f32*p=out+t*389;memcpy(p,z.s,36);memcpy(p+9,z.F,1024);memcpy(p+265,z.h1,160);memcpy(p+305,z.h2,160);memcpy(p+345,z.h3,160);p[385]=z.o0;p[386]=z.o1raw;p[387]=z.cd;p[388]=z.sw;}return n;}
