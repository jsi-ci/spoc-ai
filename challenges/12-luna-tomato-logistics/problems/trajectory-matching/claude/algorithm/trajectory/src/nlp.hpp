// Two-sided shooting NLP for impulsive transfers in the BCP, trust-region SQP with exact (finite-difference-of-gradient) Hessian.
#pragma once
#include "bcp.hpp"
#include <Eigen/Dense>
#include <vector>
#include <cstdio>
using namespace Eigen; using namespace std;
struct Elem{double a,e,i;}; // SI, -, rad
typedef Matrix<double,6,6> M6; typedef Matrix<double,6,1> V6; typedef Matrix<double,3,1> V3;
// d(rhs) : lanes 0-5 state columns, lane 6 = time derivative column, lane 7 = the state itself
static inline void rhsv(const v8*y,double t,v8*f){
  double x=y[0][7],yy=y[1][7],z=y[2][7],vx=y[3][7],vy=y[4][7],vz=y[5][7];
  double cs=cos(oms*t),sn=sin(oms*t);
  double xe=x+mu,xm=x-(1-mu),xs=x-rhos*cs,ys=yy-rhos*sn,yz=yy*yy+z*z;
  double r1=xe*xe+yz,r2=xm*xm+yz,rs=xs*xs+ys*ys+z*z;
  double k1=gE/(r1*sqrt(r1)),k2=gM/(r2*sqrt(r2)),ks=mus/(rs*sqrt(rs)),q=mus/(rhos*rhos);
  double q1=3*k1/r1,q2=3*k2/r2,qs=3*ks/rs,k=k1+k2+ks;
  double Gxx=1-k+q1*xe*xe+q2*xm*xm+qs*xs*xs,Gyy=1-k+(q1+q2)*yy*yy+qs*ys*ys,Gzz=-k+(q1+q2+qs)*z*z;
  double Gxy=q1*xe*yy+q2*xm*yy+qs*xs*ys,Gxz=(q1*xe+q2*xm+qs*xs)*z,Gyz=((q1+q2)*yy+qs*ys)*z;
  // explicit time derivative of acceleration through the Sun position
  double dxs=-rhos*oms*sn,dys=rhos*oms*cs; // d(sun)/dt
  double rd=xs*dxs+ys*dys;
  double tx=ks*dxs-qs*rd*xs+q*oms*sn, ty=ks*dys-qs*rd*ys-q*oms*cs, tz=-qs*rd*z;
  f[0]=y[3];f[1]=y[4];f[2]=y[5];
  f[3]=Gxx*y[0]+Gxy*y[1]+Gxz*y[2]+2*y[4];
  f[4]=Gxy*y[0]+Gyy*y[1]+Gyz*y[2]-2*y[3];
  f[5]=Gxz*y[0]+Gyz*y[1]+Gzz*y[2];
  f[3][6]+=tx;f[4][6]+=ty;f[5][6]+=tz;
  f[3][7]=2*vy+x-k1*xe-k2*xm-ks*xs-q*cs;f[4][7]=-2*vx+yy-k1*yy-k2*yy-ks*ys-q*sn;f[5][7]=-k*z;
}
struct PropOut{V6 s;M6 Phi;V6 tau;V6 f;double rminE,rminM;int steps;bool ok;};
static inline double osc_rp(const double*p,double g){double r2=p[0]*p[0]+p[1]*p[1]+p[2]*p[2],v2=p[3]*p[3]+p[4]*p[4]+p[5]*p[5],rv=p[0]*p[3]+p[1]*p[4]+p[2]*p[5];
  double h2=r2*v2-rv*rv,E=v2/2-g/sqrt(r2);return h2/g/(1+sqrt(max(0.,1+2*E*h2/(g*g))));}
static PropOut prop(const V6&s0,double t0,double T,double rtol=1e-12,vector<pair<double,V6>>*traj=nullptr){
  PropOut o;o.rminE=o.rminM=9;o.ok=true;v8 y[6],k[13][6],w[6],yn[6];
  for(int j=0;j<6;j++){y[j]=set1(0);y[j][j]=1;y[j][7]=s0[j];}
  double t=t0,te=t0+T,sg=T>=0?1:-1,h=sg*1e-4;rhsv(y,t,k[0]);int st=0;double atol=rtol*0.1;
  double lastE=1,lastM=1;
  if(traj)traj->push_back({t,s0});
  if(T!=0)while(true){
    if((te-t-h)*sg<0)h=te-t;
    for(int s=1;s<12;s++){for(int j=0;j<6;j++){v8 a=DA[s][0]*k[0][j];for(int l=1;l<s;l++)if(DA[s][l]!=0)a+=DA[s][l]*k[l][j];w[j]=y[j]+h*a;}rhsv(w,t+DC[s]*h,k[s]);}
    for(int j=0;j<6;j++){v8 a=DB[0]*k[0][j];for(int l=5;l<12;l++)a+=DB[l]*k[l][j];yn[j]=y[j]+h*a;}
    rhsv(yn,t+h,k[12]);double e5=0,e3=0;
    for(int j=0;j<6;j++){double a=DE5[0]*k[0][j][7],b=DE3[0]*k[0][j][7];for(int l=5;l<12;l++){a+=DE5[l]*k[l][j][7];b+=DE3[l]*k[l][j][7];}
      double sc=atol+rtol*max(fabs(y[j][7]),fabs(yn[j][7]));a/=sc;b/=sc;e5+=a*a;e3+=b*b;}
    double den=e5+0.01*e3;double er=den>0?fabs(h)*e5/sqrt(den*6):0;double fac=er>0?0.9*pow(er,-0.125):5;fac=min(5.,max(0.2,fac));
    if(++st>4000||!(er==er)){o.ok=false;break;}
    if(er<1){
      t+=h;for(int j=0;j<6;j++){y[j]=yn[j];k[0][j]=k[12][j];}
      double s[6];for(int j=0;j<6;j++)s[j]=y[j][7];double p[6];
      if(traj){V6 q;for(int j=0;j<6;j++)q[j]=s[j];traj->push_back({t,q});}
      rot2rel(s,-mu,p);double r=sqrt(p[0]*p[0]+p[1]*p[1]+p[2]*p[2]),rv=p[0]*p[3]+p[1]*p[4]+p[2]*p[5];
      if(r<0.1&&rv*sg<0)lastE=osc_rp(p,gE);else{if(lastE<1){o.rminE=min(o.rminE,lastE);lastE=1;}}
      if(r<0.02)o.rminE=min(o.rminE,r);
      rot2rel(s,1-mu,p);r=sqrt(p[0]*p[0]+p[1]*p[1]+p[2]*p[2]),rv=p[0]*p[3]+p[1]*p[4]+p[2]*p[5];
      if(r<0.05&&rv*sg<0)lastM=osc_rp(p,gM);else{if(lastM<1){o.rminM=min(o.rminM,lastM);lastM=1;}}
      o.rminM=min(o.rminM,r);
      if(fabs(te-t)<1e-14)break;
    }
    h*=er<1?fac:min(1.,fac);
  }
  for(int j=0;j<6;j++){o.s[j]=y[j][7];for(int q=0;q<6;q++)o.Phi(j,q)=y[j][q];o.tau[j]=y[j][6];o.f[j]=k[0][j][7];}
  o.steps=st;return o;
}
// state on an orbit and derivatives w.r.t. (Om,om,nu)
static void orbst(const Elem&E,bool moon,const double*q,V6&s,Matrix<double,6,3>&J){
  double g=moon?gMo:gEo,xc=moon?1-mu:-mu;double a=E.a/Lm;el2rot(a,E.e,E.i,q[0],q[1],q[2],g,xc,s.data());
  double r[6];rot2rel(s.data(),xc,r); // inertial-frame relative state
  // d/dOm : rotation about z of (r,v)
  double dr[3]={-r[1],r[0],0},dv[3]={-r[4],r[3],0};
  auto put=[&](int c,const double*dr,const double*dv){J(0,c)=dr[0];J(1,c)=dr[1];J(2,c)=dr[2];J(3,c)=dv[0]+dr[1];J(4,c)=dv[1]-dr[0];J(5,c)=dv[2];};
  put(0,dr,dv);
  // d/dom : rotation about orbit normal
  double sO=sin(q[0]),cO=cos(q[0]),si=sin(E.i),ci=cos(E.i);double n[3]={sO*si,-cO*si,ci};
  auto cr=[&](const double*u,double*o){o[0]=n[1]*u[2]-n[2]*u[1];o[1]=n[2]*u[0]-n[0]*u[2];o[2]=n[0]*u[1]-n[1]*u[0];};
  cr(r,dr);cr(r+3,dv);put(1,dr,dv);
  // d/dnu : along the orbit: dt/dnu = r^2/h
  double R2=r[0]*r[0]+r[1]*r[1]+r[2]*r[2],R=sqrt(R2),h=sqrt(g*a*(1-E.e*E.e)),dt=R2/h;
  for(int j=0;j<3;j++){dr[j]=r[3+j]*dt;dv[j]=-g*r[j]/(R2*R)*dt;}put(2,dr,dv);
}
static const int NV=15;
typedef Matrix<double,NV,1> VN; typedef Matrix<double,NV,NV> MN;
struct Eval{double f;VectorXd c;VN g;MatrixXd A;bool ok;V3 dv1;double dv[3];double rmE,rmM;V6 X1,X2;};
struct Prob{
  Elem E,M; int nimp=2; double eps=1e-3; double fixD=-1; // fixD: total duration constraint (nondim) if >0
  double capc=-1;                                          // if >0: constraint m(DV)=(200-dt)*capc, objective = dt
  double wT=0;                                             // objective weight on time (nondim DV per nondim time)
  bool walls=true; double rtol=1e-12;
  int nc()const{return (nimp==2?6:3)+(fixD>0||capc>0?1:0);}
  Eval ev(const VN&z)const{
    Eval r;V6 se,sm;Matrix<double,6,3>Je,Jm;orbst(E,false,&z[0],se,Je);orbst(M,true,&z[9],sm,Jm);
    V3 d0=z.segment<3>(3),d2=z.segment<3>(12);V6 a=se,b=sm;a.tail<3>()+=d0;b.tail<3>()-=d2;
    double T1=z[6],T2=z[7],tf=z[8];r.ok=T1>=0&&T2>=0;if(!r.ok)return r;
    PropOut p=prop(a,tf-T1-T2,T1,rtol),q=prop(b,tf,-T2,rtol);r.ok=p.ok&&q.ok;r.rmE=min(p.rminE,q.rminE);r.rmM=min(p.rminM,q.rminM);
    if(walls&&(r.rmE<RE_IMP*1.0005||r.rmM<RM_IMP*1.0005))r.ok=false;
    if(!r.ok)return r;r.X1=p.s;r.X2=q.s;
    Matrix<double,6,NV> J=Matrix<double,6,NV>::Zero(); // d(X2-X1)/dz
    J.block<6,3>(0,0)=-p.Phi*Je;J.block<6,3>(0,3)=-p.Phi.rightCols<3>();
    J.block<6,3>(0,9)=q.Phi*Jm;J.block<6,3>(0,12)=-q.Phi.rightCols<3>();
    J.col(6)=p.tau-p.f;J.col(7)=p.tau-q.f;J.col(8)=q.tau-p.tau;
    V6 m=q.s-p.s;r.dv1=m.tail<3>();int n=nc();r.c.resize(n);r.A.resize(n,NV);
    double n0=d0.norm(),n2=d2.norm();r.dv[0]=n0;r.dv[2]=n2;r.dv[1]=nimp==2?0:r.dv1.norm();
    double F=n0+n2;VN g=VN::Zero();g.segment<3>(3)=d0/n0;g.segment<3>(12)=d2/n2;
    if(nimp==2){r.c.head(6)=m;r.A.topRows(6)=J;}
    else{r.c.head(3)=m.head<3>();r.A.topRows(3)=J.topRows<3>();double s=sqrt(r.dv1.squaredNorm()+eps*eps);F+=s-eps;g+=J.bottomRows<3>().transpose()*(r.dv1/s);}
    if(fixD>0){r.c[n-1]=T1+T2-fixD;r.A.row(n-1).setZero();r.A(n-1,6)=r.A(n-1,7)=1;}
    if(capc>0){ // F - Fcap(dt) = 0 with 5000 exp(-F*V/ve)-500 = (200-dt)*capc
      double ve=311*9.80665/Vm,dt=(T1+T2)/DAY,cap=(200-dt)*capc;double Fc=-ve*log((cap+500)/5000),dF=ve/(cap+500)*capc/DAY;
      r.c[n-1]=(F-Fc);r.A.row(n-1)=g.transpose();r.A(n-1,6)-=dF;r.A(n-1,7)-=dF;
      F=0.1*(T1+T2);g.setZero();g[6]=g[7]=0.1;
    }else if(wT!=0){F+=wT*(T1+T2);g[6]+=wT;g[7]+=wT;}
    r.f=F;r.g=g;return r;
  }
};
struct SolveInfo{int it;double kkt,cn,f;bool conv;};
static SolveInfo solve(const Prob&P,VN&z,int maxit,double D0=0.1,double tolc=1e-10,double tolg=1e-7,bool verbose=false,bool feasOnly=false){
  Eval e=P.ev(z);SolveInfo I;I.conv=false;I.it=0;I.f=9;I.cn=9;I.kkt=9;if(!e.ok)return I;double Del=D0,rho=1;int n=P.nc();bool newH=true;MN H=MN::Zero();VectorXd lam(n);VN sc;
  for(int it=0;it<maxit;it++){I.it=it;
    if(newH){
      for(int j=0;j<NV;j++){sc[j]=1/(1+min(1e8,e.A.col(j).norm()));} // z = z + sc*d
      for(int j=0;j<NV;j++)sc[j]=max(sc[j],1e-7);
      MatrixXd As=e.A*sc.asDiagonal();VN gs=e.g.cwiseProduct(sc);
      lam=(As*As.transpose()+1e-24*MatrixXd::Identity(n,n)).ldlt().solve(-As*gs);
      I.kkt=(gs+As.transpose()*lam).norm();I.cn=e.c.norm();I.f=e.f;
      if(I.cn<tolc&&(feasOnly||I.kkt<tolg)){I.conv=true;return I;}
      if(!feasOnly){
        for(int j=0;j<NV;j++){double hh=1e-4*sc[j];hh=max(hh,1e-9);VN zp=z;zp[j]+=hh;Prob P2=P;P2.walls=false;Eval a=P2.ev(zp);VN zm=z;zm[j]-=hh;Eval b=P2.ev(zm);
          if(!a.ok||!b.ok){H.col(j).setZero();continue;}
          H.col(j)=((a.g+a.A.transpose()*lam)-(b.g+b.A.transpose()*lam))/(2*hh);}
        H=0.5*(H+H.transpose()).eval();
      }
    }
    MatrixXd As=e.A*sc.asDiagonal();VN gs=e.g.cwiseProduct(sc);MN Hs=sc.asDiagonal()*H*sc.asDiagonal();
    JacobiSVD<MatrixXd> svd(As,ComputeFullU|ComputeFullV);VectorXd S=svd.singularValues();
    VectorXd py=svd.matrixU().transpose()*(-e.c);for(int j=0;j<n;j++)py[j]=S[j]>1e-12*S[0]?py[j]/S[j]:0;
    VN dy=svd.matrixV().leftCols(n)*py;double ny=dy.norm();if(ny>0.8*Del){dy*=0.8*Del/ny;ny=0.8*Del;}
    VN d=dy;MatrixXd Z=svd.matrixV().rightCols(NV-n);
    if(!feasOnly){
      MatrixXd R=Z.transpose()*Hs*Z;VectorXd q=Z.transpose()*(gs+Hs*dy);SelfAdjointEigenSolver<MatrixXd> es(R);VectorXd w=es.eigenvalues(),b=es.eigenvectors().transpose()*q;
      double rad=sqrt(max(1e-30,Del*Del-ny*ny));double lmin=w.minCoeff();double sh=max(0.,-lmin)+1e-9;
      auto nr=[&](double s){double a=0;for(int j=0;j<w.size();j++){double x=b[j]/(w[j]+s);a+=x*x;}return sqrt(a);};
      if(nr(sh)>rad){double lo=sh,hi=max(1e-6,sh*2);while(nr(hi)>rad)hi*=4;for(int k=0;k<60;k++){double m=sqrt(lo*hi);if(nr(m)>rad)lo=m;else hi=m;}sh=hi;}
      VectorXd pz(w.size());for(int j=0;j<w.size();j++)pz[j]=-b[j]/(w[j]+sh);d+=Z*(es.eigenvectors()*pz);
    }
    VN step=d.cwiseProduct(sc);
    double pred_c=e.c.norm()-(e.c+e.A*step).norm();double pred_f=feasOnly?0:-(gs.dot(d)+0.5*d.dot(Hs*d));
    if(feasOnly)rho=1;else{double need=pred_c>1e-16?(-pred_f)/(0.7*pred_c):0;rho=max(rho,max(need,2*lam.norm()));if(rho>1e6)rho=1e6;}
    double pred=pred_f+rho*pred_c;VN zn=z+step;Eval en=P.ev(zn);
    double f0=feasOnly?0:e.f,f1=en.ok?(feasOnly?0:en.f):0;double ared=en.ok?f0-f1+rho*(e.c.norm()-en.c.norm()):-1;
    bool acc=en.ok&&ared>0.05*pred&&pred>0;
    if(en.ok&&!acc&&!feasOnly){ // second-order correction
      VectorXd p2=svd.matrixU().transpose()*(-en.c);for(int j=0;j<n;j++)p2[j]=S[j]>1e-12*S[0]?p2[j]/S[j]:0;VN s2=(svd.matrixV().leftCols(n)*p2).cwiseProduct(sc);
      Eval e2=P.ev(zn+s2);if(e2.ok){double a2=e.f-e2.f+rho*(e.c.norm()-e2.c.norm());if(a2>0.05*pred&&pred>0){acc=true;en=e2;zn=zn+s2;ared=a2;}}
    }
    if(verbose)printf("  it %d f %.6f c %.2e kkt %.2e Del %.2e pred %.2e ared %.2e %s\n",it,e.f*Vm/1e3,e.c.norm(),I.kkt,Del,pred,ared,acc?"":"rej");
    if(acc){double rat=ared/pred;z=zn;e=en;newH=true;if(rat>0.75&&d.norm()>0.7*Del)Del=min(Del*2.5,10.);else if(rat<0.25)Del*=0.4;}
    else{newH=false;Del=min(Del,d.norm())*0.3;if(Del<1e-9){I.cn=e.c.norm();I.f=e.f;I.conv=I.cn<tolc&&I.kkt<1e-3;return I;}}
    if(acc&&fabs(ared)<1e-13&&e.c.norm()<tolc){I.cn=e.c.norm();I.f=e.f;I.conv=true;return I;}
  }
  I.cn=e.c.norm();I.f=e.f;return I;
}
// build initial guess from a search record : backward trajectory from the Moon until perigee
struct Seed{Elem M;double tf,Om,om,C3m,dt;};
static bool seed2z(const Seed&S,VN&z,Elem&Eo){
  double s[6];el2rot(S.M.a/Lm,S.M.e,S.M.i,S.Om,S.om,0,gMo,1-mu,s);double r[6];rot2rel(s,1-mu,r);double vo=sqrt(r[3]*r[3]+r[4]*r[4]+r[5]*r[5]),R=S.M.a*(1-S.M.e);
  double vh=sqrt(S.C3m*1e6+2*MUM/R)/Vm,fac=vh/vo-1;V6 b;for(int j=0;j<6;j++)b[j]=s[j];V3 dv;for(int j=0;j<3;j++){b[3+j]+=r[3+j]*fac;dv[j]=-r[3+j]*fac;} // DV2 = v_orb - v_before
  // propagate back near perigee, then refine perigee time by Newton on r.v=0
  double T=S.dt*DAY;V6 p;double rv=1;for(int k=0;k<12;k++){PropOut o=prop(b,S.tf,-T,1e-12);if(!o.ok)return false;double q[6];rot2rel(o.s.data(),-mu,q);rv=q[0]*q[3]+q[1]*q[4]+q[2]*q[5];double r2=q[0]*q[0]+q[1]*q[1]+q[2]*q[2],v2=q[3]*q[3]+q[4]*q[4]+q[5]*q[5];
    double d=v2-gE/sqrt(r2);p=o.s;double dT=rv/d;if(fabs(dT)>0.05)dT=dT>0?.05:-.05;if(fabs(dT)<1e-13)break;T+=dT;if(T<0)return false;}
  double q[6];rot2rel(p.data(),-mu,q);V3 rr(q[0],q[1],q[2]),vv(q[3],q[4],q[5]);V3 h=rr.cross(vv);double inc=acos(max(-1.,min(1.,h[2]/h.norm())));double rn=rr.norm();
  Eo.a=rn*Lm;Eo.e=0;Eo.i=inc;double Om=atan2(h[0],-h[1]);if(sin(inc)<1e-9)Om=0;V3 nn(cos(Om),sin(Om),0);V3 mm=h.cross(nn)/h.norm();double u=atan2(rr.dot(mm),rr.dot(nn));
  z.setZero();z[0]=Om;z[1]=0;z[2]=u;double vc=sqrt(gEo/rn);V3 dd=vv*(1-vc/vv.norm());z.segment<3>(3)=dd;z[6]=T/2;z[7]=T/2;z[8]=S.tf;z[9]=S.Om;z[10]=S.om;z[11]=0;z.segment<3>(12)=dv;return true;
}
