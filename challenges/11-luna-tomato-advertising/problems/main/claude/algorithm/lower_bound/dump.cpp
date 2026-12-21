#include <bits/stdc++.h>
using namespace std; const int PAD=16,L=10;
int main(int ac,char**av){ FILE*f=fopen("inst.txt","r"); int minG=atoi(av[1]); int n,nd,nl,na; double w; fscanf(f,"%d %lf %d %d %d",&n,&w,&nd,&nl,&na); vector<double>T(n); for(auto&x:T)fscanf(f,"%lf",&x); int S=n+2*PAD; vector<int>sg(S,0); for(int i=0;i<n;i++){int s;fscanf(f,"%d",&s);sg[i+PAD]=s?1:-1;}
 int N=nd+nl+na; vector<double>f1(N),f2(N); for(int i=0;i<N;i++)fscanf(f,"%lf %lf",&f1[i],&f2[i]); double dt=T[1]; const double PI=M_PI; vector<int>W0(S,0); for(int i=0;i+L<=S;i++)for(int k=0;k<L;k++)W0[i]+=sg[i+k];
 FILE*fo=fopen("cols_orb.i32","wb"),*fp=fopen("cols_ph.f64","wb"),*fof=fopen("cols_off.i32","wb"),*fpos=fopen("cols_pos.i16","wb"); int off=0; fwrite(&off,4,1,fof);
 for(int o=0;o<N;o++){ int fam=o<nd?0:1; double p1=1/f1[o],p2=1/f2[o]; vector<double>b={0,2*PI};
    for(int i=0;i<n;i++){ double c=fmod(T[i]+w/2,p1); b.push_back(2*PI*(1-c/p1)); c=fmod(T[i]-w/2+10*p1,p1); b.push_back(2*PI*(1-c/p1)); }
    if(fam) for(int e=0;e<2;e++)for(int i=0;i<n;i++){ double c=(T[i]+(e?w/2:-w/2))/p2-PI; double m=ceil(-c); for(double ph=c+m;ph<2*PI;ph+=1) if(ph>=0) b.push_back(ph);}
    sort(b.begin(),b.end()); int st[128],ns;
    for(size_t q=0;q+1<b.size();q++){ if(b[q+1]-b[q]<1e-7) continue; double ph=(b[q]+b[q+1])/2; if(ph<=0||ph>=2*PI)continue; ns=0;
      auto tr=[&](double c,double p){ int k0=floor((-w/2-c)/p)-1; for(int k=k0;;k++){ double x=c+k*p; if(x-w/2>T[n-1])break; int a=ceil((x-w/2)/dt); if(a<=-L||a>=n)continue; st[ns++]=a+PAD; } };
      tr((2*PI-ph)/(2*PI)*p1,p1); if(fam) tr((ph+PI)*p2,p2); sort(st,st+ns); bool ov=false; for(int k=1;k<ns;k++) if(st[k]-st[k-1]<L)ov=true; if(ov)continue;
      int g=0; for(int k=0;k<ns;k++)g+=W0[st[k]]; if(g<minG)continue; fwrite(&o,4,1,fo); fwrite(&ph,8,1,fp); for(int k=0;k<ns;k++){short p=st[k];fwrite(&p,2,1,fpos);} off+=ns; fwrite(&off,4,1,fof);} } }
