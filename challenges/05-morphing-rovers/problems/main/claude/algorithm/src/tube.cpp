// Exact discrete-time dynamic programming in a tube around the route:
//   V(p,k,L) = min_theta 1 + min( V(p',k,max(0,L-1)), [L==0, best!=k] V(p',best,8) ),  p' = p + 11 v_k(p,theta) e(theta)
#include "shared.h"
void view_lite(const f32*hm,int W,int row,int col,double alpha,f32*m);
struct Tube{f32 x0,y0,h;int gw,gh;vector<int> id;vector<f32> V;int n=0;};static Tube TB[30];
static inline f32 look(const Tube&T,f32 x,f32 y,int k,int L){f32 gx=(x-T.x0)/T.h,gy=(y-T.y0)/T.h;int j=(int)floorf(gx),i=(int)floorf(gy);if(i<0||j<0||i+1>=T.gh||j+1>=T.gw)return 1e6f;f32 a=gx-j,b=gy-i;const int*q=&T.id[(size_t)i*T.gw+j];int n0=q[0],n1=q[1],n2=q[T.gw],n3=q[T.gw+1];f32 w0=(1-a)*(1-b),w1=a*(1-b),w2=(1-a)*b,w3=a*b;f32 s=0,v=0;int o=k*9+L;if(n0>=0){s+=w0;v+=w0*T.V[(size_t)n0*36+o];}if(n1>=0){s+=w1;v+=w1*T.V[(size_t)n1*36+o];}if(n2>=0){s+=w2;v+=w2*T.V[(size_t)n2*36+o];}if(n3>=0){s+=w3;v+=w3*T.V[(size_t)n3*36+o];}if(s<0.35f)return 1e6f;return v/s+(1-s)*2;}
f32 tube_value(int s,f32 x,f32 y,int k,int L){const f32*sc=SC[s/5][s%5];f32 d=hypotf(sc[2]-x,sc[3]-y);if(d<=6)return 0;if(TB[s].n){f32 v=look(TB[s],x,y,k,L);if(v<1e5f)return v;}f32 v=p2_value(s,x,y,k,L);return v<1e5f?v+2:v;}
extern "C" int tube_nodes(int s){return TB[s].n;}
extern "C" void tube_clear(){for(int s=0;s<30;s++){TB[s].n=0;TB[s].V.clear();TB[s].id.clear();}}
// pts: npts x 2 route points; R radius, h grid, nd directions; returns value at the start (mode 0, free)
extern "C" double tube_build(const f32*x,int s,const f32*pts,int np,f32 R,f32 h,int nd,int sweeps,double*res){int m=s/5;const Map&mp=M[m];const f32*sc=SC[m][s%5];Tube&T=TB[s];f32 a0=1e9,a1=-1e9,b0=1e9,b1=-1e9;for(int i=0;i<np;i++){a0=min(a0,pts[2*i]);a1=max(a1,pts[2*i]);b0=min(b0,pts[2*i+1]);b1=max(b1,pts[2*i+1]);}
 T.h=h;T.x0=max(52.f,a0-R);T.y0=max(52.f,b0-R);f32 xe=min((f32)mp.W-52,a1+R),ye=min((f32)mp.H-52,b1+R);T.gw=(int)((xe-T.x0)/h)+1;T.gh=(int)((ye-T.y0)/h)+1;T.id.assign((size_t)T.gw*T.gh,-1);vector<pair<int,int>> nd_;
 for(int i=0;i<np;i++){int j0=max(0,(int)ceilf((pts[2*i]-R-T.x0)/h)),j1=min(T.gw-1,(int)floorf((pts[2*i]+R-T.x0)/h)),i0=max(0,(int)ceilf((pts[2*i+1]-R-T.y0)/h)),i1=min(T.gh-1,(int)floorf((pts[2*i+1]+R-T.y0)/h));for(int q=i0;q<=i1;q++)for(int j=j0;j<=j1;j++){f32 dx=T.x0+j*h-pts[2*i],dy=T.y0+q*h-pts[2*i+1];if(dx*dx+dy*dy<=R*R&&T.id[(size_t)q*T.gw+j]<0){T.id[(size_t)q*T.gw+j]=0;nd_.push_back({q,j});}}}
 int N=nd_.size();vector<pair<f32,int>> od(N);for(int u=0;u<N;u++){f32 v=p2_value(s,T.x0+nd_[u].second*h,T.y0+nd_[u].first*h,0,0);if(v>1e5f)v=hypotf(sc[2]-T.x0-nd_[u].second*h,sc[3]-T.y0-nd_[u].first*h)/5;od[u]={v,u};}sort(od.begin(),od.end());vector<pair<int,int>> nn(N);for(int u=0;u<N;u++)nn[u]=nd_[od[u].second];for(int u=0;u<N;u++)T.id[(size_t)nn[u].first*T.gw+nn[u].second]=u;T.n=N;T.V.resize((size_t)N*36);
 f32 fn[4];for(int k=0;k<4;k++){f32 z=0;for(int q=0;q<121;q++)z+=x[k*121+q]*x[k*121+q];fn[k]=sqrtf(z);}
 vector<f32> ca(nd),sa(nd);for(int d=0;d<nd;d++){ca[d]=cos(2*M_PI*d/nd);sa[d]=sin(2*M_PI*d/nd);}vector<f32> vv((size_t)N*nd*4);vector<signed char> bb((size_t)N*nd);
 for(int u=0;u<N;u++){f32 X=T.x0+nn[u].second*h,Y=T.y0+nn[u].first*h;f32 d0=hypotf(sc[2]-X,sc[3]-Y);for(int k=0;k<4;k++)for(int L=0;L<9;L++){f32 v=p2_value(s,X,Y,k,L);if(v>1e5f)v=d0/5+20;T.V[(size_t)u*36+k*9+L]=v;}
  for(int d=0;d<nd;d++){f32 w[121],mn2=0;view_lite(mp.h.data(),mp.W,mp.H-(int)nearbyintf(Y),(int)nearbyintf(X),2*M_PI*d/nd,w);
   #pragma omp simd reduction(+:mn2)
   for(int q=0;q<121;q++)mn2+=w[q]*w[q];
   int b=0;f32*o=&vv[((size_t)u*nd+d)*4];for(int k=0;k<4;k++){o[k]=vel(x+k*121,fn[k],w,mn2,nullptr,nullptr,nullptr);if(o[k]>o[b])b=k;}bb[(size_t)u*nd+d]=b;}}
 double ch=0;for(int it=0;it<sweeps;it++){ch=0;for(int u=0;u<N;u++){f32 X=T.x0+nn[u].second*h,Y=T.y0+nn[u].first*h;f32*Vu=&T.V[(size_t)u*36];f32 dt=hypotf(sc[2]-X,sc[3]-Y);if(dt<=6){for(int q=0;q<36;q++)Vu[q]=0;continue;}f32 nv[36];for(int q=0;q<36;q++)nv[q]=1e6f;
   for(int d=0;d<nd;d++){const f32*o=&vv[((size_t)u*nd+d)*4];int b=bb[(size_t)u*nd+d];/*skip directions leading clearly backwards*/for(int k=0;k<4;k++){f32 X2=X+11*o[k]*ca[d],Y2=Y+11*o[k]*sa[d];f32 r=hypotf(sc[2]-X2,sc[3]-Y2);if(r<=6){for(int L=0;L<9;L++)nv[k*9+L]=min(nv[k*9+L],1.f);continue;}
     f32 gx=(X2-T.x0)/h,gy=(Y2-T.y0)/h;int j=(int)floorf(gx),i=(int)floorf(gy);if(i<0||j<0||i+1>=T.gh||j+1>=T.gw)continue;const int*q=&T.id[(size_t)i*T.gw+j];int n0=q[0],n1=q[1],n2=q[T.gw],n3=q[T.gw+1];if(n0<0||n1<0||n2<0||n3<0)continue;f32 fa=gx-j,fb=gy-i,w0=(1-fa)*(1-fb),w1=fa*(1-fb),w2=(1-fa)*fb,w3=fa*fb;const f32*A=&T.V[(size_t)n0*36],*B=&T.V[(size_t)n1*36],*C=&T.V[(size_t)n2*36],*D=&T.V[(size_t)n3*36];f32 t[9];for(int L=0;L<9;L++)t[L]=1+w0*A[k*9+L]+w1*B[k*9+L]+w2*C[k*9+L]+w3*D[k*9+L];
     f32*z=nv+k*9;z[0]=min(z[0],t[0]);for(int L=1;L<9;L++)z[L]=min(z[L],t[L-1]);if(b!=k){int o8=b*9+8;z[0]=min(z[0],1+w0*A[o8]+w1*B[o8]+w2*C[o8]+w3*D[o8]);}}}
   for(int q=0;q<36;q++)if(nv[q]<1e5f){ch=max(ch,(double)fabsf(nv[q]-Vu[q]));Vu[q]=nv[q];}}
  if(ch<0.02)break;}
 if(res)*res=ch;return tube_value(s,sc[0],sc[1],0,0);}
