// Rotated terrain view; compiled WITHOUT fast-math so the float32 operation order matches torchvision/grid_sample.
#include <cmath>
#include <cstring>
typedef float f32;
void view_core(const f32*hm,int W,int row,int col,double alpha,f32*m,f32*gc,f32*gr,f32*ox,f32*oy){
 double ang=90-alpha/M_PI*180;double rot=(-ang)*(M_PI/180.0);f32 ct=(f32)cos(rot),st=(f32)sin(rot),ms=(f32)(-sin(rot));f32 t00=ct/44.5f,t01=st/44.5f,t10=ms/44.5f,t11=ct/44.5f;
 f32 pch[441];const f32*p=hm+(size_t)(row-10)*W+col-10;for(int i=0;i<21;i++)memcpy(pch+i*21,p+(size_t)i*W,84);
 #pragma omp simd
 for(int k=0;k<121;k++){f32 bx=(f32)(k%11-5),by=(f32)(k/11-5);f32 gx=bx*t00+by*t01,gy=bx*t10+by*t11;f32 ix=(gx+1.f)*44.5f-0.5f,iy=(gy+1.f)*44.5f-0.5f;f32 fx=floorf(ix),fy=floorf(iy);f32 w=ix-fx,e=1.f-w,n=iy-fy,s=1.f-n;int id=((int)fy-34)*21+((int)fx-34);f32 a=pch[id],b=pch[id+1],c=pch[id+21],d=pch[id+22];
  m[k]=(s*e)*a+(s*w)*b+(n*e)*c+(n*w)*d;gc[k]=(b-a)*s+(d-c)*n;gr[k]=(c-a)*e+(d-b)*w;ox[k]=ix-44;oy[k]=iy-44;}
 f32 c0=m[60];for(int k=0;k<121;k++)m[k]=m[k]-c0+1.f;}

// view only (no derivatives): used many times per step by the look-ahead expert
void view_lite(const f32*hm,int W,int row,int col,double alpha,f32*m){
 double ang=90-alpha/M_PI*180;double rot=(-ang)*(M_PI/180.0);f32 ct=(f32)cos(rot),st=(f32)sin(rot);
 f32 pch[441];const f32*p=hm+(size_t)(row-10)*W+col-10;for(int i=0;i<21;i++)memcpy(pch+i*21,p+(size_t)i*W,84);f32 c0=pch[220];
 #pragma omp simd
 for(int k=0;k<121;k++){f32 bx=(f32)(k%11-5),by=(f32)(k/11-5);f32 ix=bx*ct+by*st+10.f,iy=-bx*st+by*ct+10.f;f32 fx=floorf(ix),fy=floorf(iy);f32 w=ix-fx,n=iy-fy;int id=((int)fy)*21+((int)fx);f32 a=pch[id],b=pch[id+1],c=pch[id+21],d=pch[id+22];m[k]=(a+(b-a)*w)*(1-n)+(c+(d-c)*w)*n-c0+1.f;}}
