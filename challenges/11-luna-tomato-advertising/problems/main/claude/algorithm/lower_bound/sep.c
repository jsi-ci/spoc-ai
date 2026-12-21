#include <stdlib.h>
#include <string.h>
#include <math.h>
/* nc columns, n1 reps; D[c*n1+j] in {0,1}; xx weights; cu[j]=coverage weight c_j+u_j ; returns count; out: v,i,j,k ; per i keep all > minv up to cap */
int sep(int nc,int n1,const float*D,const float*xx,const float*cu,double minv,int cap,double*ov,int*oi){
  float*P=calloc((size_t)n1*n1,4),*T=malloc((size_t)n1*n1*4); int*l=malloc(n1*4); int cnt=0;
  for(int c=0;c<nc;c++){int k=0;for(int j=0;j<n1;j++)if(D[(size_t)c*n1+j]>0)l[k++]=j; for(int a=0;a<k;a++)for(int b=0;b<k;b++)P[(size_t)l[a]*n1+l[b]]+=xx[c];}
  for(int i=0;i<n1;i++){ memset(T,0,(size_t)n1*n1*4); for(int c=0;c<nc;c++)if(D[(size_t)c*n1+i]>0){int k=0;for(int j=i+1;j<n1;j++)if(D[(size_t)c*n1+j]>0)l[k++]=j; for(int a=0;a<k;a++)for(int b=a+1;b<k;b++)T[(size_t)l[a]*n1+l[b]]+=xx[c];}
    const float*Pi=P+(size_t)i*n1; for(int j=i+1;j<n1;j++){ float b=2-cu[i]-cu[j]+Pi[j]; if(b+Pi[j]+1<0)continue; const float*Pj=P+(size_t)j*n1,*Tj=T+(size_t)j*n1; for(int k=j+1;k<n1;k++){ float v=b-cu[k]+Pi[k]+Pj[k]-2*Tj[k]; if(v>minv){ if(cnt<cap){ov[cnt]=v;oi[3*cnt]=i;oi[3*cnt+1]=j;oi[3*cnt+2]=k;cnt++;} else return cnt; } } } }
  free(P);free(T);free(l); return cnt; }
