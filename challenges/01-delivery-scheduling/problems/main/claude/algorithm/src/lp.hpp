// Fast evaluator for a fixed station order + activity windows.
// Solves the LP relaxation of the max-min assignment with a primal-dual
// interior point method that exploits the one-asteroid-one-delivery structure:
// each Newton step only factorises a 36x36 matrix.
#pragma once
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include <cstring>
#include <cstdlib>
static const int NS=12, NA=340, R=36, GAP=1001, TMAX=80000;
struct Opp{int a,s,o,t; double m[3];};
struct Data{
  std::vector<Opp> all; std::vector<std::vector<int>> bySt; // sorted by time
  std::vector<std::vector<int>> tms;
  void load(const char*fn){
    FILE*f=fopen(fn,"r"); int na,n; if(!f||fscanf(f,"%d %d",&na,&n)!=2||na!=NA){fprintf(stderr,"bad data\n");exit(1);}
    bySt.resize(NS); tms.resize(NS);
    for(int i=0;i<n;i++){Opp p;double x[3]; if(fscanf(f,"%d %d %d %d %lf %lf %lf",&p.a,&p.s,&p.o,&p.t,x,x+1,x+2)!=7)exit(1);
      p.a--;p.s--; for(int j=0;j<3;j++)p.m[j]=x[j]*1e-6; all.push_back(p);}
    fclose(f);
    for(int i=0;i<n;i++)bySt[all[i].s].push_back(i);
    for(int s=0;s<NS;s++){std::sort(bySt[s].begin(),bySt[s].end(),[&](int x,int y){return all[x].t<all[y].t;});
      for(int i:bySt[s])tms[s].push_back(all[i].t);}
  }
};
// Schedule: order of stations and 11 cuts. Station pos i is active in [cut[i-1]+GAP, cut[i]]
struct Sched{int ord[NS]; int cut[NS+1]; // cut[0]=-GAP, cut[NS]=TMAX
  int lo(int i)const{return cut[i]+GAP;} int hi(int i)const{return cut[i+1];}
  bool ok()const{ if(cut[0]!=-GAP||cut[NS]!=TMAX)return false; for(int i=0;i<NS;i++) if(hi(i)<lo(i))return false; return true;}
};
struct LP{
  const Data&D; LP(const Data&d):D(d){for(int r=0;r<R;r++)lam0[r]=1.0/R;}
  int K; int oi[4096]; int sb[4096]; double M[4096][3]; int st[NA+1];
  double x[4096],t[4096],u[NA],p[NA],w[R],lam[R],z,lam0[R];
  double Dk[4096],ck[4096]; double H[NA],kap[NA]; double S[R][R];
  double dl[R],dp[NA];
  int iters; double ub,lb;
  void gather(const Sched&c){
    static thread_local std::vector<int> cnt; cnt.assign(NA+1,0);
    static thread_local std::vector<int> tmp; tmp.clear();
    for(int i=0;i<NS;i++){int s=c.ord[i]; const auto&T=D.tms[s];
      int b=std::lower_bound(T.begin(),T.end(),c.lo(i))-T.begin(), e=std::upper_bound(T.begin(),T.end(),c.hi(i))-T.begin();
      for(int q=b;q<e;q++){tmp.push_back(D.bySt[s][q]);cnt[D.all[D.bySt[s][q]].a+1]++;}}
    for(int a=0;a<NA;a++)cnt[a+1]+=cnt[a];
    for(int a=0;a<=NA;a++)st[a]=cnt[a];
    K=tmp.size();
    static thread_local std::vector<int> pos; pos.assign(cnt.begin(),cnt.end());
    for(int id:tmp){const Opp&q=D.all[id]; int k=pos[q.a]++; oi[k]=id; sb[k]=3*q.s; M[k][0]=q.m[0];M[k][1]=q.m[1];M[k][2]=q.m[2];}
  }
  // Upper bound of the LP for the gathered schedule from a fixed dual vector l (weak duality).
  double dualBound(const double*l)const{double tot=0;for(int a=0;a<NA;a++){double m=0;for(int k=st[a];k<st[a+1];k++){const double*q=l+sb[k];double v=q[0]*M[k][0]+q[1]*M[k][1]+q[2]*M[k][2];if(v>m)m=v;}tot+=m;}return tot;}
  // returns LP value. Stops early once ub<rejectBelow. Final gap <= tol. 
  double solve(const Sched&c,double rejectBelow=-1,double tol=2e-5,int maxit=60){
    gather(c); return solveGathered(rejectBelow,tol,maxit);
  }
  double solveGathered(double rejectBelow,double tol,int maxit){
    double rs[R]; memset(rs,0,sizeof rs);
    for(int a=0;a<NA;a++){int n=st[a+1]-st[a]; double v=1.0/(n+0.3); u[a]=0.3*v;
      for(int k=st[a];k<st[a+1];k++){x[k]=v; for(int j=0;j<3;j++)rs[sb[k]+j]+=v*M[k][j];}}
    double mn=1e9; for(int r=0;r<R;r++)mn=std::min(mn,rs[r]);
    z=mn-0.5; for(int r=0;r<R;r++)w[r]=rs[r]-z;
    double sl=0; for(int r=0;r<R;r++){lam[r]=0.9*lam0[r]+0.1/R; sl+=lam[r];} for(int r=0;r<R;r++)lam[r]/=sl;
    const double del=0.006; ub=0;
    for(int a=0;a<NA;a++){double m=0; for(int k=st[a];k<st[a+1];k++){double v=0;for(int j=0;j<3;j++)v+=lam[sb[k]+j]*M[k][j]; t[k]=-v; m=std::max(m,v);}
      p[a]=m+del; for(int k=st[a];k<st[a+1];k++)t[k]+=p[a]; ub+=p[a];}
    int N=K+NA+R;
    for(iters=0;iters<maxit;iters++){
      ub=0;for(int a=0;a<NA;a++)ub+=p[a]; lb=z;
      if(ub<rejectBelow) return ub;
      if(ub-lb<tol)break;
      // matrix
      memset(S,0,sizeof S);
      for(int a=0;a<NA;a++){
        double h=u[a]/p[a]; int b=st[a],e=st[a+1]; int n=e-b; if(!n){H[a]=h;continue;}
        double g[64*3]; int rr[64];
        for(int k=b;k<e;k++){double d=x[k]/t[k];Dk[k]=d;h+=d;}
        H[a]=h; double ih=1.0/h;
        for(int i=0;i<n;i++){int k=b+i; rr[i]=sb[k]; for(int j=0;j<3;j++)g[3*i+j]=Dk[k]*M[k][j];}
        for(int i=0;i<n;i++){int k=b+i;
          for(int j=0;j<3;j++)for(int l=0;l<3;l++)S[rr[i]+j][rr[i]+l]+=g[3*i+j]*M[k][l];
          for(int q=0;q<n;q++) if(rr[q]<=rr[i]) for(int j=0;j<3;j++){double f=g[3*i+j]*ih; double*Sr=S[rr[i]+j]+rr[q]; Sr[0]-=f*g[3*q];Sr[1]-=f*g[3*q+1];Sr[2]-=f*g[3*q+2];}
        }}
      for(int r=0;r<R;r++)S[r][r]+=w[r]/lam[r];
      // cholesky (lower)
      static thread_local double L[R][R], iv[R];
      for(int i=0;i<R;i++){for(int j=0;j<=i;j++){double v=S[i][j]; const double*Li=L[i],*Lj=L[j]; double acc=0; for(int q=0;q<j;q++)acc+=Li[q]*Lj[q]; v-=acc;
          if(i==j){if(v<1e-14)v=1e-14; L[i][i]=sqrt(v);iv[i]=1/L[i][i];} else L[i][j]=v*iv[j];}}
      auto csolve=[&](double*b){for(int i=0;i<R;i++){double v=b[i];for(int q=0;q<i;q++)v-=L[i][q]*b[q];b[i]=v*iv[i];}
        for(int i=R-1;i>=0;i--){double v=b[i]*iv[i];b[i]=v;for(int q=0;q<i;q++)b[q]-=L[i][q]*v;}};
      double e1[R];for(int r=0;r<R;r++)e1[r]=1;csolve(e1);double s1=0;for(int r=0;r<R;r++)s1+=e1[r];
      double mu=0;for(int k=0;k<K;k++)mu+=x[k]*t[k];for(int a=0;a<NA;a++)mu+=u[a]*p[a];for(int r=0;r<R;r++)mu+=w[r]*lam[r];mu/=N;
      static thread_local double dx[4096],dt[4096],du[NA],dw[R],ex[4096],eu[NA],ew[R]; double dz;
      auto dirn=[&](double sig,bool corr){
        double tm=sig*mu; double rhs[R];
        for(int r=0;r<R;r++){ew[r]=(tm-(corr?dw[r]*dl[r]:0))/lam[r]-w[r]; rhs[r]=-ew[r]*-1.0;}
        // coupling: sum M dx - dz - dw = 0 ; dw = ew - (w/lam) dl
        // => S dl - dz = ew - sum M(ck - Dk*kap/H)
        for(int a=0;a<NA;a++){double kp=0; for(int k=st[a];k<st[a+1];k++){ex[k]=(tm-(corr?dx[k]*dt[k]:0))/t[k]-x[k];kp+=ex[k];}
          eu[a]=(tm-(corr?du[a]*dp[a]:0))/p[a]-u[a];kp+=eu[a];kap[a]=kp;
          double q=kp/H[a]; for(int k=st[a];k<st[a+1];k++){double v=ex[k]-Dk[k]*q; for(int j=0;j<3;j++)rhs[sb[k]+j]-=v*M[k][j];}}
        csolve(rhs); double sr=0;for(int r=0;r<R;r++)sr+=rhs[r];
        dz=-sr/s1; for(int r=0;r<R;r++){dl[r]=rhs[r]+dz*e1[r]; dw[r]=ew[r]-w[r]/lam[r]*dl[r];}
        for(int a=0;a<NA;a++){double g=kap[a];
          for(int k=st[a];k<st[a+1];k++){double v=M[k][0]*dl[sb[k]]+M[k][1]*dl[sb[k]+1]+M[k][2]*dl[sb[k]+2]; dt[k]=-v; g+=Dk[k]*v;}
          dp[a]=g/H[a]; du[a]=eu[a]-u[a]/p[a]*dp[a];
          for(int k=st[a];k<st[a+1];k++){dt[k]+=dp[a];dx[k]=ex[k]-Dk[k]*dt[k];}}
      };
      auto steps=[&](double&ap,double&ad){double mp=1e-12,md=1e-12;
        for(int k=0;k<K;k++){mp=std::max(mp,-dx[k]/x[k]);md=std::max(md,-dt[k]/t[k]);}
        for(int a=0;a<NA;a++){mp=std::max(mp,-du[a]/u[a]);md=std::max(md,-dp[a]/p[a]);}
        for(int r=0;r<R;r++){mp=std::max(mp,-dw[r]/w[r]);md=std::max(md,-dl[r]/lam[r]);}
        ap=std::min(1.0,1/mp);ad=std::min(1.0,1/md);};
      double ap,ad; dirn(0,false); steps(ap,ad);
      double m2=0;for(int k=0;k<K;k++)m2+=(x[k]+ap*dx[k])*(t[k]+ad*dt[k]);for(int a=0;a<NA;a++)m2+=(u[a]+ap*du[a])*(p[a]+ad*dp[a]);for(int r=0;r<R;r++)m2+=(w[r]+ap*dw[r])*(lam[r]+ad*dl[r]);m2/=N;
      double sig=m2/mu;sig=sig*sig*sig; dirn(sig,true); steps(ap,ad);
      double f=0.98; if(ap<1)ap*=f; if(ad<1)ad*=f;
      for(int k=0;k<K;k++){x[k]+=ap*dx[k];t[k]+=ad*dt[k];}
      for(int a=0;a<NA;a++){u[a]+=ap*du[a];p[a]+=ad*dp[a];}
      for(int r=0;r<R;r++){w[r]+=ap*dw[r];lam[r]+=ad*dl[r];} z+=ap*dz;
    }
    return ub;
  }
  void keepDual(){memcpy(lam0,lam,sizeof lam);}
};
