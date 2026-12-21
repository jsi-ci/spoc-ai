#pragma once
#include "ms.hpp"
#include "solio.hpp"
#include <random>
static const double VEk=311*9.80665;
static double massOf(const Sol&S){return 5000*exp(-S.DV()/VEk)-500;}
static double valueOf(const Sol&S,double c){return min(massOf(S),(200-S.dt())*c);}
static void canon(Sol&S){if(S.E.e<1e-3){S.qE[1]+=S.qE[2];S.qE[2]=0;}if(S.M.e<1e-3){S.qM[1]+=S.qM[2];S.qM[2]=0;}}
static Elem lerpE(const Elem&A,const Elem&B,double s){if(s>=1)return B;double ra=A.a*(1-A.e),rb=B.a*(1-B.e),r=ra+(rb-ra)*s;Elem C;C.e=A.e+(B.e-A.e)*s;C.a=r/(1-C.e);C.i=A.i+(B.i-A.i)*s;return C;}
// change orbit elements keeping the post-departure and pre-arrival velocities
static void swapOrb(Sol&S,const Elem&E,const Elem&M){V6 a,b;Matrix<double,6,3>J;orbst(S.E,false,S.qE,a,J);orbst(E,false,S.qE,b,J);S.dv0+=a.tail<3>()-b.tail<3>();orbst(S.M,true,S.qM,a,J);orbst(M,true,S.qM,b,J);S.dv2+=b.tail<3>()-a.tail<3>();S.E=E;S.M=M;}
static void remeshSol(Sol&S){vector<pair<double,V6>>a,b;trajOf(S,a,b);Sol q=S;remesh(q,a,b);S=q;}
static bool newtonFeas(MS&m,int maxit,double tol){VectorXd c;MatrixXd A;m.scales();if(!m.cons(m.z,c,&A))return false;double cl=c.norm();
  for(int k=0;k<maxit;k++){if(cl<tol)return true;int n=m.ncon();MatrixXd As=A*m.sc.asDiagonal();HouseholderQR<MatrixXd> q(As.transpose());VectorXd u=q.matrixQR().topRows(n).triangularView<Upper>().transpose().solve(-c);VectorXd w=VectorXd::Zero(m.nv);w.head(n)=u;VectorXd s=q.householderQ()*w;double sn=s.norm();if(!(sn<1e3))return false;double al=min(1.,0.7/sn);VectorXd z=m.z+al*s.cwiseProduct(m.sc);VectorXd c2;MatrixXd A2;if(!m.cons(z,c2,&A2))return false;double c2n=c2.norm();if(k>1&&c2n>0.95*cl&&c2n>tol)return false;m.z=z;c=c2;A=A2;cl=c2n;m.scales();}
  return cl<tol;}
// continuation from S to orbits (E,M) with a secant predictor on the full unknown vector. returns success
static bool retarget(Sol&S,const Elem&E,const Elem&M,int maxsteps=40,int sqpit=3,double=0){canon(S);Elem E0=S.E,M0=S.M;double s=0;
  double sz=max(fabs(E.i-E0.i)/0.08,max(fabs(M.i-M0.i)/0.08,max(fabs(E.a*(1-E.e)-E0.a*(1-E0.e))/0.4e6,fabs(M.a*(1-M.e)-M0.a*(1-M0.e))/0.05e6)));sz=max(sz,fabs(M.e-M0.e)/0.1);double ds=min(1.,1/max(sz,1e-9));int k=0;
  VectorXd zp;double sp=-1;int fails=0;
  while(s<1){if(++k>maxsteps)return false;double s1=min(1.,s+ds);MS m0;m0.nimp=S.nimp;m0.eps=S.nimp==3?1e-4:1e-5;m0.load(S);VectorXd zc=m0.z;Sol q=S;Elem E1=lerpE(E0,E,s1),M1=lerpE(M0,M,s1);MS m=m0;
    if(sp>=0&&zp.size()==zc.size()){m.E=E1;m.M=M1;m.z=zc+(zc-zp)*((s1-s)/(s-sp));}else{swapOrb(q,E1,M1);m.load(q);}
    bool ok=newtonFeas(m,9,1e-8);if(ok&&sqpit>0){m.solve(sqpit,0.1,1e-9,1e-6);ok=m.cn<1e-6;}
    if(ok){S=m.dump();zp=zc;sp=s;s=s1;ds*=2.0;fails=0;}else{ds*=0.35;fails++;if(fails==3){remeshSol(S);sp=-1;}if(ds<0.003)return false;}}
  return true;}
