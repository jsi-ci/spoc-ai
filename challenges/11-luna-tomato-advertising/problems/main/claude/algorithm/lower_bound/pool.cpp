// Build candidate pool from LP duals: pool dual.f64 mu rcmax pairmax rcpairmax out.bin
// keeps columns with reduced cost<=rcmax, or that take part in an OFF-sharing pair with net cost<=pairmax. Self-overlapping columns are handled exactly (union).
#include <bits/stdc++.h>
using namespace std; const int PAD=16,L=10;
int main(int ac,char**av){ FILE*f=fopen("inst.txt","r"); int n,nd,nl,na; double w; if(fscanf(f,"%d %lf %d %d %d",&n,&w,&nd,&nl,&na)!=5)return 1; vector<double>T(n); for(auto&x:T)if(!fscanf(f,"%lf",&x))return 1; int S=n+2*PAD; vector<int>sg(S,0); for(int i=0;i<n;i++){int s;if(!fscanf(f,"%d",&s))return 1;sg[i+PAD]=s?1:-1;}
 int N=nd+nl+na; vector<double>f1(N),f2(N); for(int i=0;i<N;i++)if(!fscanf(f,"%lf %lf",&f1[i],&f2[i]))return 1; double dt=T[1]; const double PI=M_PI; vector<double>v(S); FILE*d=fopen(av[1],"rb"); if(fread(v.data(),8,S,d)!=(size_t)S)return 1; double mu=atof(av[2]),rcm=atof(av[3]),pm=atof(av[4]),rpm=atof(av[5]);
 vector<double>W(S,0),Wo(S,0); for(int i=0;i+L<=S;i++)for(int k=0;k<L;k++){W[i]+=v[i+k];Wo[i]+=sg[i+k]<0;}
 struct C{int o;double ph;float rc,net;int off;vector<short>p,ov;}; vector<C>cs; long tot=0,nov=0;
 for(int o=0;o<N;o++){ int fam=o<nd?0:1; double p1=1/f1[o],p2=1/f2[o]; vector<double>b={0,2*PI};
    for(int i=0;i<n;i++){ double c=fmod(T[i]+w/2,p1); b.push_back(2*PI*(1-c/p1)); c=fmod(T[i]-w/2+10*p1,p1); b.push_back(2*PI*(1-c/p1)); }
    if(fam) for(int e=0;e<2;e++)for(int i=0;i<n;i++){ double c=(T[i]+(e?w/2:-w/2))/p2-PI; double m=ceil(-c); for(double ph=c+m;ph<2*PI;ph+=1) if(ph>=0) b.push_back(ph);}
    sort(b.begin(),b.end()); int st[128],ns;
    for(size_t q=0;q+1<b.size();q++){ if(b[q+1]-b[q]<1e-7) continue; double ph=(b[q]+b[q+1])/2; if(ph<=0||ph>=2*PI)continue; ns=0; tot++;
      auto tr=[&](double c,double p){ int k0=floor((-w/2-c)/p)-1; for(int k=k0;;k++){ double x=c+k*p; if(x-w/2>T[n-1])break; int a=ceil((x-w/2)/dt); if(a<=-L||a>=n)continue; st[ns++]=a+PAD; } };
      tr((2*PI-ph)/(2*PI)*p1,p1); if(fam) tr((ph+PI)*p2,p2); sort(st,st+ns); double r=mu; int of=0; vector<short>ov; for(int k=0;k<ns;k++){r+=W[st[k]];of+=Wo[st[k]]; if(k&&st[k]-st[k-1]<L) for(int s=st[k];s<st[k-1]+L;s++){ov.push_back(s);r-=v[s];of-=sg[s]<0;} }
      float rc=-r; if(rc<=rcm||(rc<=rpm&&rc<of+pm)){ cs.push_back({o,ph,rc,rc,of,vector<short>(st,st+ns),ov}); nov+=ov.size()>0; } } }
 fprintf(stderr,"tot %ld stage1 %zu overlapping %ld\n",tot,cs.size(),nov); int M=cs.size(); vector<int>ix; for(int i=0;i<M;i++)if(cs[i].off>0&&cs[i].rc<cs[i].off+pm)ix.push_back(i); sort(ix.begin(),ix.end(),[&](int a,int b){return cs[a].rc<cs[b].rc;});
 vector<double>Wc(S),in(S); long np=0; for(size_t a=0;a<ix.size();a++){ C&x=cs[ix[a]]; if(2*x.rc>x.off+pm)continue; fill(in.begin(),in.end(),0); for(short p:x.p)for(int q=0;q<L;q++)in[p+q]=v[p+q]; fill(Wc.begin(),Wc.end(),0); for(int s=0;s+L<=S;s++)for(int q=0;q<L;q++)Wc[s]+=in[s+q];
   for(size_t b=a+1;b<ix.size();b++){ C&y=cs[ix[b]]; if(x.rc+y.rc>=x.off+pm)break; double z=x.rc+y.rc; for(short p:y.p)z+=Wc[p]; for(short s:y.ov)z-=in[s]; np++; if(z<x.net)x.net=z; if(z<y.net)y.net=z; } }
 vector<int>k; long byp=0; for(int i=0;i<M;i++){ if(cs[i].rc<=rcm)k.push_back(i); else if(cs[i].net<=pm){k.push_back(i);byp++;} } M=k.size(); fprintf(stderr,"pairs %ld pool %d (by sharing %ld)\n",np,M,byp);
 FILE*q=fopen(av[6],"wb"); int nb=0,no=0; vector<int>of(1,0),oo(1,0),orb; vector<double>ph; vector<short>pos,ovs; for(int i:k){ C&c=cs[i]; orb.push_back(c.o); ph.push_back(c.ph); for(short p:c.p)pos.push_back(p); for(short s:c.ov)ovs.push_back(s); of.push_back(pos.size()); oo.push_back(ovs.size()); } nb=pos.size(); no=ovs.size(); int hd[3]={M,nb,no}; fwrite(hd,4,3,q); fwrite(orb.data(),4,M,q); fwrite(of.data(),4,M+1,q); fwrite(oo.data(),4,M+1,q); fwrite(pos.data(),2,nb,q); fwrite(ovs.data(),2,no,q); fwrite(ph.data(),8,M,q); fclose(q); }
