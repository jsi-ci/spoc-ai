// Joint planning surrogate: anisotropic shortest paths over the terrain for a given set of 4 masks.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <queue>
#include <cstring>
#include <algorithm>
#include <omp.h>
using namespace std;
struct Map{int H,W; vector<float> h;};
static Map M[6]; static float SC[6][5][4];
static const int NDMAX=64; static int ND=0; static int DX[NDMAX],DY[NDMAX]; static float LEN[NDMAX]; static double ANG[NDMAX];
static int ST=8; static int GH[6],GW[6]; static const int B=53;
static vector<float> NRM[6]; // squared norm of mode view per node x dir
static vector<float> VEL[6]; // best velocity per node x dir
static vector<unsigned char> BM[6];
extern "C" int load_maps(const char*fn){FILE*f=fopen(fn,"rb"); if(!f) return -1; int n; if(!fread(&n,4,1,f))return -1; for(int i=0;i<6;i++){int s[2]; if(!fread(s,4,2,f))return -1; M[i].H=s[0];M[i].W=s[1];M[i].h.resize((size_t)s[0]*s[1]); if(!fread(M[i].h.data(),4,M[i].h.size(),f))return -1;} if(!fread(SC,4,120,f))return -1; fclose(f); return 0;}
// node (i,j): x = B + j*ST , y = B + i*ST
static inline void offs(double a,int r,int c,float&dc,float&dr){ // mask cell (r,c): forward 5-r, right c-5
  double fw=5-r, rt=c-5; double dx=fw*cos(a)+rt*sin(a), dy=fw*sin(a)-rt*cos(a); dc=dx; dr=-dy; }
static void kernel(double a,const float*f,float K[17][17]){ memset(K,0,sizeof(float)*289); for(int r=0;r<11;r++)for(int c=0;c<11;c++){float dc,dr;offs(a,r,c,dc,dr); int ic=floor(dc),ir=floor(dr); float fc=dc-ic,fr=dr-ir; float w=f?f[r*11+c]:1.f; K[ir+8][ic+8]+=w*(1-fr)*(1-fc);K[ir+8][ic+9>16?16:ic+9]+=w*(1-fr)*fc;K[ir+9>16?16:ir+9][ic+8]+=w*fr*(1-fc);K[ir+9>16?16:ir+9][ic+9>16?16:ic+9]+=w*fr*fc;}}
extern "C" void view(int m,int row,int col,double a,float*o){const Map&mp=M[m]; float h0=mp.h[(size_t)row*mp.W+col]; for(int r=0;r<11;r++)for(int c=0;c<11;c++){float dc,dr;offs(a,r,c,dc,dr);int ic=floor(dc),ir=floor(dr);float fc=dc-ic,fr=dr-ir;const float*p=&mp.h[(size_t)(row+ir)*mp.W+col+ic]; o[r*11+c]=(p[0]*(1-fc)+p[1]*fc)*(1-fr)+(p[mp.W]*(1-fc)+p[mp.W+1]*fc)*fr-h0+1;}}
extern "C" void prepare(int st,int ring){ST=st;ND=0; for(int a=-ring;a<=ring;a++)for(int b=-ring;b<=ring;b++){if(!a&&!b)continue; if(__gcd(abs(a),abs(b))!=1)continue; DX[ND]=a;DY[ND]=b;LEN[ND]=ST*hypot(a,b);ANG[ND]=atan2(b,a);ND++;}
 for(int m=0;m<6;m++){GW[m]=(M[m].W-2*B)/ST+1;GH[m]=(M[m].H-2*B)/ST+1;NRM[m].assign((size_t)GW[m]*GH[m]*ND,0);
 #pragma omp parallel for schedule(dynamic,4)
 for(int i=0;i<GH[m];i++)for(int j=0;j<GW[m];j++){float v[121];int row=M[m].H-(B+i*ST),col=B+j*ST;for(int d=0;d<ND;d++){view(m,row,col,ANG[d],v);float s=0;for(int k=0;k<121;k++)s+=v[k]*v[k];NRM[m][((size_t)i*GW[m]+j)*ND+d]=s;}}}}
static inline float vel_from(float dot,float fn,float mn2){float mn=sqrtf(mn2);float lum=(2*fn*mn+0.0009f)/(fn*fn+mn2+0.0009f);float c=dot/(fn*mn);float dist=(2-sqrtf(max(0.f,2-2*c)))*0.5f;float x=(1-dist*sqrtf(lum))*2;return 1/(1+x*x*x);}
static void compute_vel(const float*masks){for(int m=0;m<6;m++){size_t N=(size_t)GW[m]*GH[m];VEL[m].assign(N*ND,0);BM[m].assign(N*ND,0);}
 float fn[4],fs[4];for(int k=0;k<4;k++){float s=0,t=0;for(int i=0;i<121;i++){s+=masks[k*121+i]*masks[k*121+i];t+=masks[k*121+i];}fn[k]=sqrtf(s);fs[k]=t;}
 vector<float> K(ND*4*289);for(int d=0;d<ND;d++)for(int k=0;k<4;k++)kernel(ANG[d],masks+k*121,(float(*)[17])&K[(d*4+k)*289]);
 for(int m=0;m<6;m++){
 #pragma omp parallel for schedule(dynamic,4)
 for(int i=0;i<GH[m];i++)for(int j=0;j<GW[m];j++){int row=M[m].H-(B+i*ST),col=B+j*ST;float pch[17*17];float h0=M[m].h[(size_t)row*M[m].W+col];for(int r=0;r<17;r++){const float*p=&M[m].h[(size_t)(row-8+r)*M[m].W+col-8];for(int c=0;c<17;c++)pch[r*17+c]=p[c]-h0;}
  size_t id=((size_t)i*GW[m]+j)*ND;for(int d=0;d<ND;d++){float bv=-1;int bk=0;for(int k=0;k<4;k++){const float*kk=&K[(d*4+k)*289];float s=0;
   #pragma omp simd reduction(+:s)
   for(int q=0;q<289;q++)s+=kk[q]*pch[q];
   float v=vel_from(s+fs[k],fn[k],NRM[m][id+d]);if(v>bv){bv=v;bk=k;}}VEL[m][id+d]=bv;BM[m][id+d]=bk;}}}}
// plan all scenarios; returns surrogate score; paths as node lists from start to target
extern "C" double plan(const float*masks,double*times,int*plen,int*path,int maxlen,float*ctg /*nullable*/){compute_vel(masks);
 #pragma omp parallel for schedule(dynamic,1)
 for(int s=0;s<30;s++){int m=s/5;const float*sc=SC[m][s%5];int W=GW[m],H=GH[m];auto nd=[&](float x,float y,int&i,int&j){j=min(W-1,max(0,(int)lround((x-B)/ST)));i=min(H-1,max(0,(int)lround((y-B)/ST)));};int si,sj,ti,tj;nd(sc[0],sc[1],si,sj);nd(sc[2],sc[3],ti,tj);
  vector<float> D((size_t)W*H,1e9f);vector<int> nx((size_t)W*H,-1);typedef pair<float,int> P;priority_queue<P,vector<P>,greater<P>> pq;int src=ti*W+tj,dst=si*W+sj;D[src]=0;auto heu=[&](int i,int j){return (float)(hypot(i-si,j-sj)*ST/11.0);};pq.push({heu(ti,tj),src});vector<char> done((size_t)W*H,0);
  while(!pq.empty()){auto [f,u]=pq.top();pq.pop();if(done[u])continue;done[u]=1;if(u==dst)break;int i=u/W,j=u%W;for(int d=0;d<ND;d++){int pi=i-DY[d],pj=j-DX[d];if(pi<0||pj<0||pi>=H||pj>=W)continue;int p=pi*W+pj;if(done[p])continue;float c=LEN[d]/11*0.5f*(1/VEL[m][(size_t)u*ND+d]+1/VEL[m][(size_t)p*ND+d]);float n=D[u]+c;if(n<D[p]){D[p]=n;nx[p]=u;pq.push({n+heu(pi,pj),p});}}}
  times[s]=D[dst];int n=0;int u=dst;while(u>=0&&n<maxlen){path[s*maxlen*2+2*n]=B+(u%W)*ST;path[s*maxlen*2+2*n+1]=B+(u/W)*ST;n++;u=nx[u];}plen[s]=n;}
 double tot=0;for(int s=0;s<30;s++){const float*sc=SC[s/5][s%5];tot+=times[s]/(hypot(sc[2]-sc[0],sc[3]-sc[1])/11);}return tot/30;}
// mask loss and gradient over n samples (views n x121, weights w). mode = hard min
extern "C" double mask_grad(const float*views,const float*w,int n,const float*masks,float*grad,int*cnt){double L=0;double G[484]={0};int C[4]={0};
 #pragma omp parallel reduction(+:L,G[:484],C[:4])
 {
 float fn[4];for(int k=0;k<4;k++){float s=0;for(int i=0;i<121;i++)s+=masks[k*121+i]*masks[k*121+i];fn[k]=sqrtf(s);}
 #pragma omp for
 for(int i=0;i<n;i++){const float*v=views+i*121;float mn2=0;
  #pragma omp simd reduction(+:mn2)
  for(int q=0;q<121;q++)mn2+=v[q]*v[q];
  float mn=sqrtf(mn2);float bx=1e9;int bk=0;float bdot=0;for(int k=0;k<4;k++){float d=0;const float*f=masks+k*121;
   #pragma omp simd reduction(+:d)
   for(int q=0;q<121;q++)d+=v[q]*f[q];
   float lum=(2*fn[k]*mn+0.0009f)/(fn[k]*fn[k]+mn2+0.0009f);float dist=1-0.5f*sqrtf(max(1e-9f,2-2*d/(fn[k]*mn)));float x=(1-dist*sqrtf(lum))*2;if(x<bx){bx=x;bk=k;bdot=d;}}
  C[bk]++;L+=w[i]*(1+bx*bx*bx);const float*f=masks+bk*121;float F=fn[bk];float den=F*F+mn2+0.0009f,num=2*F*mn+0.0009f;float lum=num/den,sl=sqrtf(lum);float c=bdot/(F*mn);float u=sqrtf(max(1e-9f,2-2*c));float dist=1-0.5f*u;
  float dLdx=w[i]*3*bx*bx;float dm=-2*dLdx; // dL/dmetric
  float dsl=dm*dist;float ddist=dm*sl;float dlumdF=(2*mn*den-num*2*F)/(den*den);float gF=dsl*0.5f/sl*dlumdF; // scalar wrt F
  float gc=ddist*(0.5f/u); // ddist/dc = 0.5/u
  // c = dot/(F mn): dc/df = v/(F mn) - c f/F^2 ; dF/df=f/F
  float a1=gc/(F*mn),a2=-gc*c/(F*F)+gF/F;for(int q=0;q<121;q++)G[bk*121+q]+=a1*v[q]+a2*f[q];}
 }
 for(int i=0;i<484;i++)grad[i]=G[i];for(int k=0;k<4;k++)cnt[k]=C[k];return L;}
// Cost-to-go and optimal-heading field for one scenario (full Dijkstra from the target, up to margin*V(start)+slack).
extern "C" double field(int s,float margin,float slack,int look,float*head,float*V){int m=s/5;const float*sc=SC[m][s%5];int W=GW[m],H=GH[m];auto nd=[&](float x,float y,int&i,int&j){j=min(W-1,max(0,(int)lround((x-B)/ST)));i=min(H-1,max(0,(int)lround((y-B)/ST)));};int si,sj,ti,tj;nd(sc[0],sc[1],si,sj);nd(sc[2],sc[3],ti,tj);
 for(int i=0;i<W*H;i++){V[i]=1e9;head[i]=100;}vector<int> nx((size_t)W*H,-1);typedef pair<float,int> P;priority_queue<P,vector<P>,greater<P>> pq;int src=ti*W+tj,dst=si*W+sj;V[src]=0;pq.push({0,src});vector<char> done((size_t)W*H,0);float lim=1e9;
 while(!pq.empty()){auto [f,u]=pq.top();pq.pop();if(done[u])continue;if(f>lim)break;done[u]=1;if(u==dst)lim=f*margin+slack;int i=u/W,j=u%W;for(int d=0;d<ND;d++){int pi=i-DY[d],pj=j-DX[d];if(pi<0||pj<0||pi>=H||pj>=W)continue;int p=pi*W+pj;if(done[p])continue;float c=LEN[d]/11*0.5f*(1/VEL[m][(size_t)u*ND+d]+1/VEL[m][(size_t)p*ND+d]);float n=V[u]+c;if(n<V[p]){V[p]=n;nx[p]=u;pq.push({n,p});}}}
 for(int u=0;u<W*H;u++){if(!done[u])continue;int q=u;float L=0;while(q!=src&&nx[q]>=0&&L<look){int r=nx[q];L+=hypot(r%W-q%W,r/W-q/W)*ST;q=r;}float ex=q==src?sc[2]:B+(q%W)*ST,ey=q==src?sc[3]:B+(q/W)*ST;float dx=ex-(B+(u%W)*ST),dy=ey-(B+(u/W)*ST);if(dx!=0||dy!=0)head[u]=atan2f(dy,dx);}
 return V[dst];}
extern "C" void vels(const float*masks){compute_vel(masks);}
extern "C" void gdims(int*o){for(int m=0;m<6;m++){o[2*m]=GH[m];o[2*m+1]=GW[m];}}
// mask loss/gradient with a FIXED mode per sample (from the cooldown-aware plan)
extern "C" double mask_grad_fixed(const float*views,const float*w,const int*md,int n,const float*masks,float*grad){double L=0;double G[484]={0};
 #pragma omp parallel reduction(+:L,G[:484])
 {float fn[4];for(int k=0;k<4;k++){float s=0;for(int i=0;i<121;i++)s+=masks[k*121+i]*masks[k*121+i];fn[k]=sqrtf(s);}
 #pragma omp for
 for(int i=0;i<n;i++){const float*v=views+i*121;int bk=md[i];const float*f=masks+bk*121;float mn2=0,bdot=0;
  #pragma omp simd reduction(+:mn2,bdot)
  for(int q=0;q<121;q++){mn2+=v[q]*v[q];bdot+=v[q]*f[q];}
  float mn=sqrtf(mn2),F=fn[bk];float den=F*F+mn2+0.0009f,num=2*F*mn+0.0009f;float lum=num/den,sl=sqrtf(lum);float c=bdot/(F*mn);float u=sqrtf(max(1e-9f,2-2*c));float dist=1-0.5f*u;float bx=(1-dist*sl)*2;L+=w[i]*(1+bx*bx*bx);
  float dm=-2*w[i]*3*bx*bx;float dsl=dm*dist,ddist=dm*sl;float dlumdF=(2*mn*den-num*2*F)/(den*den);float gF=dsl*0.5f/sl*dlumdF;float gc=ddist*(0.5f/u);float a1=gc/(F*mn),a2=-gc*c/(F*F)+gF/F;for(int q=0;q<121;q++)G[bk*121+q]+=a1*v[q]+a2*f[q];}}
 for(int i=0;i<484;i++)grad[i]=G[i];return L;}
