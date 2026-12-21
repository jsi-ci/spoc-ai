#pragma once
#include "retarget.hpp"
static MS mk(const Sol&S,double eps=1e-5){MS m;m.nimp=S.nimp;m.eps=eps;m.load(S);return m;}
// multipliers -> primer magnitude/direction at interior nodes of a converged solution
static double primerMax(const Sol&S,int&node,V3&dir){MS m=mk(S);VectorXd c;MatrixXd A;m.scales();if(!m.cons(m.z,c,&A))return 0;MatrixXd As=A*m.sc.asDiagonal();VectorXd g=m.gobj(m.z).cwiseProduct(m.sc);VectorXd lam=As.transpose().colPivHouseholderQr().solve(-g);double mp=0;for(int k=0;k<m.nseg-1;k++){V3 p=lam.segment<3>(6*k+3);if(p.norm()>mp){mp=p.norm();node=k+1;dir=-p.normalized();}}return mp;}
static Sol split(const Sol&S,int node,const V3&dir,double mag){ // S 2-impulse
  Sol q=S;q.nimp=3;double fr=S.a[node-1],T=S.T1;q.T1=fr*T;q.T2=(1-fr)*T;q.a.clear();q.xa.clear();q.b.clear();q.xb.clear();for(int k=0;k<(int)S.a.size();k++){if(k<node-1){q.a.push_back(S.a[k]/fr);q.xa.push_back(S.xa[k]);}else{double b=(S.a[k]-fr)/(1-fr);if(k==node-1)b=0;q.b.push_back(b);q.xb.push_back(S.xa[k]);}}q.dv1=dir*mag;q.xb[0].tail<3>()+=q.dv1;return q;}
// maximise min(m,(200-dt)c) starting from S; Dm = upper bound on duration
static bool finish(Sol&q,double c,double Dm,int it0=40){
  {MS m=mk(q,q.nimp==3?1e-3:1e-5);m.solve(it0,0.1,1e-9,1e-6);if(m.cn>1e-7)return false;q=m.dump();if(q.nimp==3){MS m2=mk(q,3e-5);m2.solve(it0/2,0.03,1e-9,1e-6);if(m2.cn<1e-7)q=m2.dump();}}
  if(q.dt()>Dm){MS m2=mk(q);double Dt=q.dt();int st=max(1,(int)ceil((Dt-Dm)/3));bool ok=true;for(int j=1;j<=st&&ok;j++){m2.fixD=(Dt+(Dm-Dt)*j/st)*DAY;ok=newtonFeas(m2,10,1e-8);if(ok)m2.solve(j==st?25:4,0.1,1e-9,1e-6);ok=ok&&m2.cn<1e-6;}if(!ok)return false;q=m2.dump();}
  if(massOf(q)>(200-q.dt())*c+0.02){Sol sl=q,bq=q;double bv=valueOf(q,c),lo=q.dt(),step=1;bool br=false;
    for(int j=0;j<30&&lo>1.5;j++){double D=max(1.2,lo-step);MS m=mk(sl);m.fixD=D*DAY;if(!newtonFeas(m,10,1e-8)){step*=.5;if(step<.03)break;continue;}m.solve(12,.1,1e-9,1e-6);if(m.cn>1e-6){step*=.5;if(step<.03)break;continue;}Sol t=m.dump();double vt=valueOf(t,c);if(vt>bv){bv=vt;bq=t;}sl=t;if(massOf(t)<(200-t.dt())*c){br=true;break;}lo=D;step*=1.5;}
    if(br){MS m=mk(sl);m.capc=c;if(newtonFeas(m,12,1e-9)){m.solve(40,.05,1e-10,1e-7);if(m.cn<1e-7){Sol t=m.dump();if(valueOf(t,c)>bv)bq=t;}}}q=bq;}
  return true;}
static Sol to2(const Sol&S){Sol q=S;double T=S.T1+S.T2,f=S.T1/T;q.nimp=2;q.T1=T;q.T2=0;q.dv1.setZero();q.a.clear();q.xa.clear();q.b.clear();q.xb.clear();for(size_t k=0;k<S.a.size();k++){q.a.push_back(S.a[k]*f);q.xa.push_back(S.xa[k]);}for(size_t k=0;k<S.b.size();k++){q.a.push_back(f+S.b[k]*(1-f));q.xa.push_back(S.xb[k]);}return q;}
// drop a mid-course impulse that brings no gain
static bool reduce3(Sol&S,double c,double Dm){if(S.nimp!=3)return false;Sol q=to2(S);if(!finish(q,c,Dm,30))return false;if(valueOf(q,c)>valueOf(S,c)-0.03){S=q;return true;}return false;}
