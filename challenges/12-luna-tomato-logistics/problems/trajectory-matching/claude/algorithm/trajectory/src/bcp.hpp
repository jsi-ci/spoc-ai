// Bicircular Earth-Moon-Sun dynamics (same constants as the official evaluator) + DOP853 integrators.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include "dop853_coef.h"
static const double Lm=3.84405000e8,Ts=3.7567696752e5,Vm=Lm/Ts;
static const double MUSUN=1.32712440041279419e20,MUE=398600435507000.0,MUM=4902800118000.0;
static const double mu=MUM/(MUM+MUE),mus=MUSUN/(MUM+MUE),rhos=3.88811143E2,oms=-9.25195985E-01;
static const double DAY=86400.0/Ts;           // one day, nondimensional
static const double gE=1-mu,gM=mu;            // nondimensional GMs
// orbit <-> state conversion in the official evaluator uses SI GMs with L,V scaling (slightly inconsistent with the nondimensional dynamics)
static const double gEo=MUE/(Lm*Vm*Vm), gMo=MUM/(Lm*Vm*Vm);
static const double RE_IMP=(6378137.0+99000)/Lm, RM_IMP=(1737400.0+30000)/Lm;
typedef double v8 __attribute__((vector_size(64)));
typedef int64_t m8 __attribute__((vector_size(64)));
#include <immintrin.h>
extern "C" __m512d _ZGVeN8v_sin(__m512d); extern "C" __m512d _ZGVeN8v_cos(__m512d);
static inline v8 vsqrt(v8 a){return (v8)_mm512_sqrt_pd((__m512d)a);}
static inline v8 vabs(v8 a){return (v8)_mm512_abs_pd((__m512d)a);}
static inline v8 vmax(v8 a,v8 b){return (v8)_mm512_max_pd((__m512d)a,(__m512d)b);}
static inline v8 set1(double x){return (v8)_mm512_set1_pd(x);}
static inline void rhs8(const v8*y,v8 t,v8*f){
  v8 a=oms*t; v8 cs=(v8)_ZGVeN8v_cos((__m512d)a),sn=(v8)_ZGVeN8v_sin((__m512d)a);
  v8 x=y[0],yy=y[1],z=y[2]; v8 z2=z*z,y2=yy*yy;
  v8 xe=x+mu,xm=x-(1-mu),xs=x-rhos*cs,ys=yy-rhos*sn;
  v8 r1=xe*xe+y2+z2,r2=xm*xm+y2+z2,rs=xs*xs+ys*ys+z2;
  v8 k1=gE/(r1*vsqrt(r1)),k2=gM/(r2*vsqrt(r2)),ks=mus/(rs*vsqrt(rs)); const double q=mus/(rhos*rhos);
  f[0]=y[3];f[1]=y[4];f[2]=y[5];
  f[3]=2*y[4]+x-k1*xe-k2*xm-ks*xs-q*cs;
  f[4]=-2*y[3]+yy-k1*yy-k2*yy-ks*ys-q*sn;
  f[5]=-(k1+k2+ks)*z;
}
// one DOP853 trial step for 8 independent lanes. k[0] must hold f(y,t). returns scaled error in err, new state yn, k[12]=f(yn)
static inline v8 step8(const v8*y,v8 t,v8 h,v8 (*k)[6],v8*yn,double rtol,double atol){
  v8 w[6];
  for(int s=1;s<12;s++){
    for(int j=0;j<6;j++){v8 a=DA[s][0]*k[0][j];for(int l=1;l<s;l++)if(DA[s][l]!=0)a+=DA[s][l]*k[l][j];w[j]=y[j]+h*a;}
    rhs8(w,t+DC[s]*h,k[s]);
  }
  for(int j=0;j<6;j++){v8 a=DB[0]*k[0][j];for(int l=5;l<12;l++)a+=DB[l]*k[l][j];yn[j]=y[j]+h*a;}
  rhs8(yn,t+h,k[12]);
  v8 e5=set1(0),e3=set1(0);
  for(int j=0;j<6;j++){
    v8 a=DE5[0]*k[0][j],b=DE3[0]*k[0][j];for(int l=5;l<12;l++){a+=DE5[l]*k[l][j];b+=DE3[l]*k[l][j];}
    v8 sc=atol+rtol*vmax(vabs(y[j]),vabs(yn[j]));a/=sc;b/=sc;e5+=a*a;e3+=b*b;}
  v8 den=e5+0.01*e3; den=vmax(den,set1(1e-300));
  return vabs(h)*e5/vsqrt(den*6.0);
}
// orbital state (a,e,i,Om,om,nu) about a primary -> rotating-frame nondimensional state
static inline void el2rot(double a,double e,double inc,double Om,double om,double nu,double g,double xc,double*s){
  double p=a*(1-e*e),r=p/(1+e*cos(nu)),u=om+nu;double cu=cos(u),su=sin(u),cO=cos(Om),sO=sin(Om),ci=cos(inc),si=sin(inc);
  double k=sqrt(g/p);double x=r*(cO*cu-sO*su*ci),y=r*(sO*cu+cO*su*ci),z=r*su*si;
  double A=-(su+e*sin(om)),B=(cu+e*cos(om));
  double vx=k*(A*cO-B*sO*ci),vy=k*(A*sO+B*cO*ci),vz=k*B*si;
  s[0]=x+xc;s[1]=y;s[2]=z;s[3]=vx+y;s[4]=vy-x;s[5]=vz; // v_rot = v_inertial(rel) - w x r_rel ; primary velocity cancels
}
// relative inertial state about primary at xc
static inline void rot2rel(const double*s,double xc,double*q){q[0]=s[0]-xc;q[1]=s[1];q[2]=s[2];q[3]=s[3]-s[1];q[4]=s[4]+(s[0]-xc);q[5]=s[5];}
