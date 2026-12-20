#pragma once
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <cstring>
#include <algorithm>
#include <random>
#include <omp.h>
using namespace std;
typedef float f32;
struct Map{int H,W;vector<f32>h;};
extern Map M[6];extern f32 SC[6][5][4];
// Official velocity function; optionally the coefficients dv/dm = a*f+b*m, dv/df = a*m+c*f.
static inline f32 vel(const f32*f,f32 fn,const f32*m,f32 mn2,f32*da,f32*db,f32*dc){f32 d=0;
 #pragma omp simd reduction(+:d)
 for(int q=0;q<121;q++)d+=f[q]*m[q];
 f32 mn=sqrtf(mn2);f32 den=fn*fn+mn2+0.0009f,num=2*fn*mn+0.0009f;f32 lum=num/den,sl=sqrtf(lum);f32 c=d/(fn*mn);f32 u=sqrtf(max(1e-10f,2-2*c));f32 dist=(2-u)*0.5f;f32 x=(1-dist*sl)*2;f32 v=1/(1+x*x*x);
 if(da){f32 dvdm=-v*v*3*x*x*(-2);f32 gs=dvdm*dist*0.5f/sl;f32 gcx=dvdm*sl*(0.5f/u);f32 dlF=(2*mn*den-num*2*fn)/(den*den),dlM=(2*fn*den-num*2*mn)/(den*den);*da=gcx/(fn*mn);*db=-gcx*c/mn2+gs*dlM/mn;*dc=-gcx*c/(fn*fn)+gs*dlF/fn;}return v;}

f32 p2_value(int s,f32 x,f32 y,int k,int L);
f32 tube_value(int s,f32 x,f32 y,int k,int L);
