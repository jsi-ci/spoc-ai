// Multiple-shooting NLP for 2/3-impulse BCP transfers, trust-region SQP with exact block Hessian.
#pragma once
#include "nlp.hpp"
struct Sol{ // physical description of a transfer
  Elem E,M;double qE[3],qM[3];V3 dv0,dv1,dv2;double t0,T1,T2;int nimp;vector<double> a,b;vector<V6> xa,xb; // interior nodes: fractions in leg1/leg2 and states; junction node = xb[0] at b=0
  double DV()const{return (dv0.norm()+dv2.norm()+(nimp==3?dv1.norm():0))*Vm;}
  double dt()const{return (T1+T2)/DAY;}
};
static double nodescale(const V6&x,double&sv){double xe=x[0]+mu,xm=x[0]-1+mu,yz=x[1]*x[1]+x[2]*x[2];double r1=sqrt(xe*xe+yz),r2=sqrt(xm*xm+yz);sv=min(12.,sqrt(2*(gE/r1+gM/r2)));sv=max(sv,0.3);return max(1e-3,min(r1,min(r2,0.5)));}
struct MS{
  Elem E,M;int nimp=2;double eps=1e-3;double fixD=-1,maxD=-1,capc=-1,wT=0,rtol=1e-11;bool walls=true;
  // variables: 0-2 qE,3-5 dv0,6-8 qM,9-11 dv2,12 t0,13 T1,[14 T2,15-17 dv1], nodes...
  int nseg,junc;vector<double> leg;vector<double> fr;   // segment k starts at fraction fr[k] of leg lg[k]
  vector<int> lg;int nv,nb,nc,off;VectorXd z,sc;double rmE,rmM;double kkt=9,cn=9,F=9;
  double hfr(int k)const{double e=(k+1<nseg&&lg[k+1]==lg[k])?fr[k+1]:1.0;return e-fr[k];}
  void load(const Sol&S){E=S.E;M=S.M;nimp=S.nimp;off=nimp==3?18:14;fr.clear();lg.clear();fr.push_back(0);lg.push_back(0);
    for(double x:S.a){fr.push_back(x);lg.push_back(0);}junc=-1;
    if(nimp==3){junc=fr.size();for(double x:S.b){fr.push_back(x);lg.push_back(1);}} // b[0]=0
    nseg=fr.size();nv=off+6*(nseg-1);z.resize(nv);for(int j=0;j<3;j++){z[j]=S.qE[j];z[3+j]=S.dv0[j];z[6+j]=S.qM[j];z[9+j]=S.dv2[j];}
    z[12]=S.t0;z[13]=S.T1;if(nimp==3){z[14]=S.T2;for(int j=0;j<3;j++)z[15+j]=S.dv1[j];}
    int k=0;for(auto&x:S.xa)z.segment<6>(off+6*k++)=x;if(nimp==3)for(auto&x:S.xb)z.segment<6>(off+6*k++)=x;}
  Sol dump()const{Sol S;S.E=E;S.M=M;S.nimp=nimp;for(int j=0;j<3;j++){S.qE[j]=z[j];S.qM[j]=z[6+j];S.dv0[j]=z[3+j];S.dv2[j]=z[9+j];S.dv1[j]=nimp==3?z[15+j]:0;}
    S.t0=z[12];S.T1=z[13];S.T2=nimp==3?z[14]:0;for(int k=1;k<nseg;k++){V6 x=z.segment<6>(off+6*(k-1));if(lg[k]==0){S.a.push_back(fr[k]);S.xa.push_back(x);}else{S.b.push_back(fr[k]);S.xb.push_back(x);}}return S;}
  double T(const VectorXd&z)const{return z[13]+(nimp==3?z[14]:0);}
  double Fdv(const VectorXd&z)const{double f=z.segment<3>(3).norm()+z.segment<3>(9).norm();if(nimp==3)f+=sqrt(z.segment<3>(15).squaredNorm()+eps*eps)-eps;return f;}
  int ncon()const{return 6*nseg+((fixD>0||capc>0)?1:0);}
  static double Fcap(double T,double c,double&dF,double&d2F){double ve=311*9.80665/Vm,cap=(200-T/DAY)*c+500;dF=ve*c/DAY/cap;d2F=ve*(c/DAY)*(c/DAY)/(cap*cap);return -ve*log(cap/5000);}
  // segment data: start state, time, duration
  void segstart(const VectorXd&z,int k,V6&x,double&t,double&h)const{double Tl=lg[k]==0?z[13]:z[14];t=z[12]+(lg[k]==1?z[13]:0)+fr[k]*Tl;h=hfr(k)*Tl;if(k==0){Matrix<double,6,3>J;orbst(E,false,&z[0],x,J);x.tail<3>()+=z.segment<3>(3);}else x=z.segment<6>(off+6*(k-1));}
  bool cons(const VectorXd&z,VectorXd&c,MatrixXd*A,vector<PropOut>*po=nullptr){
    c.setZero(ncon());if(A)A->setZero(ncon(),nv);rmE=rmM=9;if(po)po->resize(nseg);if(z[13]<=0||(nimp==3&&z[14]<=0))return false;
    for(int k=0;k<nseg;k++){V6 x;double t,h;segstart(z,k,x,t,h);PropOut o=prop(x,t,h,rtol);if(!o.ok)return false;rmE=min(rmE,o.rminE);rmM=min(rmM,o.rminM);if(po)(*po)[k]=o;
      V6 d=o.s;int r=6*k;
      if(k+1<nseg)d-=z.segment<6>(off+6*k);
      Matrix<double,6,3>Jm;V6 sm;if(k==nseg-1){orbst(M,true,&z[6],sm,Jm);sm.tail<3>()-=z.segment<3>(9);d-=sm;}
      if(k+1==junc)d.tail<3>()+=z.segment<3>(15);
      c.segment<6>(r)=d;
      if(A){auto B=A->middleRows(r,6);
        if(k==0){Matrix<double,6,3>J;V6 s;orbst(E,false,&z[0],s,J);B.middleCols(0,3)+=o.Phi*J;B.middleCols(3,3)+=o.Phi.rightCols<3>();}else B.middleCols(off+6*(k-1),6)+=o.Phi;
        B.col(12)+=o.tau;if(lg[k]==0)B.col(13)+=fr[k]*o.tau+hfr(k)*o.f;else{B.col(13)+=o.tau;B.col(14)+=fr[k]*o.tau+hfr(k)*o.f;}
        if(k+1<nseg)B.middleCols(off+6*k,6)-=M6::Identity();
        if(k==nseg-1){B.middleCols(6,3)-=Jm;B.block(3,9,3,3)+=Matrix3d::Identity();}
        if(k+1==junc)B.block(3,15,3,3)+=Matrix3d::Identity();}
    }
    int r=6*nseg;
    if(fixD>0){c[r]=T(z)-fixD;if(A){(*A)(r,13)=1;if(nimp==3)(*A)(r,14)=1;}}
    else if(capc>0){double d1,d2;double Fc=Fcap(T(z),capc,d1,d2);c[r]=Fdv(z)-Fc;if(A){VectorXd g=gradF(z);A->row(r)=g.transpose();(*A)(r,13)-=d1;if(nimp==3)(*A)(r,14)-=d1;}}
    if(walls&&(rmE<RE_IMP*1.0003||rmM<RM_IMP*1.0003))return false;
    return true;
  }
  VectorXd gradF(const VectorXd&z)const{VectorXd g=VectorXd::Zero(nv);g.segment<3>(3)=z.segment<3>(3).normalized();g.segment<3>(9)=z.segment<3>(9).normalized();if(nimp==3){V3 d=z.segment<3>(15);g.segment<3>(15)=d/sqrt(d.squaredNorm()+eps*eps);}return g;}
  void hessF(const VectorXd&z,double w,MatrixXd&H)const{for(int b:{3,9}){V3 d=z.segment<3>(b);double n=d.norm();H.block<3,3>(b,b)+=w*(Matrix3d::Identity()-d*d.transpose()/(n*n))/n;}
    if(nimp==3){V3 d=z.segment<3>(15);double s=sqrt(d.squaredNorm()+eps*eps);H.block<3,3>(15,15)+=w*(Matrix3d::Identity()-d*d.transpose()/(s*s))/s;}}
  double obj(const VectorXd&z)const{return capc>0?0.05*T(z):Fdv(z)+wT*T(z);}
  VectorXd gobj(const VectorXd&z)const{VectorXd g;if(capc>0){g=VectorXd::Zero(nv);g[13]=.05;if(nimp==3)g[14]=.05;}else{g=gradF(z);g[13]+=wT;if(nimp==3)g[14]+=wT;}return g;}
  void scales(){sc=VectorXd::Ones(nv);for(int j=0;j<3;j++){sc[3+j]=sc[9+j]=0.3;if(nimp==3)sc[15+j]=0.1;}sc[12]=0.5;sc[13]=1;if(nimp==3)sc[14]=1;
    for(int k=1;k<nseg;k++){double sv,sr=nodescale(z.segment<6>(off+6*(k-1)),sv);for(int j=0;j<3;j++){sc[off+6*(k-1)+j]=sr;sc[off+6*(k-1)+3+j]=sv;}}}
  // Hessian of lam^T c
  MatrixXd hess(const VectorXd&lam,const vector<PropOut>&po)const{
    MatrixXd H=MatrixXd::Zero(nv,nv);
    for(int k=0;k<nseg;k++){V6 l=lam.segment<6>(6*k);V6 x;double t,h;segstart(z,k,x,t,h);
      // local variables u: (x(6)) ,t,h ; for k=0 chain to (q,dv0)
      double sv,sr=nodescale(x,sv);Matrix<double,8,8>B;Matrix<double,8,1>g0;
      auto G=[&](const PropOut&o,const Matrix<double,6,6>&C){Matrix<double,8,1>g;g.head<6>()=C.transpose()*(o.Phi.transpose()*l);g[6]=l.dot(o.tau);g[7]=l.dot(o.f);return g;};
      auto start=[&](const double*u,V6&s,M6&C){if(k==0){Matrix<double,6,3>J;orbst(E,false,u,s,J);C.setZero();C.leftCols<3>()=J;C.block<3,3>(3,3).setIdentity();for(int j=0;j<3;j++)s[3+j]+=u[3+j];}else{for(int j=0;j<6;j++)s[j]=u[j];C.setIdentity();}};
      double u[8];if(k==0)for(int j=0;j<6;j++)u[j]=z[j];else for(int j=0;j<6;j++)u[j]=x[j];u[6]=t;u[7]=h;
      double gr=max(1.,po[k].Phi.cwiseAbs().maxCoeff());
      V6 s;M6 C;start(u,s,C);g0=G(po[k],C);
      for(int j=0;j<8;j++){double st=(j<6?(k==0?(j<3?1e-6:1e-6):(j<3?sr:sv)*2e-6):2e-6);double uu=u[j];u[j]=uu+st;start(u,s,C);PropOut o=prop(s,u[6],u[7],rtol*0.1);u[j]=uu;if(o.ok)B.col(j)=(G(o,C)-g0)/st;else B.col(j).setZero();}
      (void)gr;B=0.5*(B+B.transpose()).eval();
      // map local -> global: rows
      MatrixXd Mx=MatrixXd::Zero(8,nv);int c0=k==0?0:off+6*(k-1);Mx.block(0,c0,6,6).setIdentity();Mx(6,12)=1;if(lg[k]==0){Mx(6,13)=fr[k];Mx(7,13)=hfr(k);}else{Mx(6,13)=1;Mx(6,14)=fr[k];Mx(7,14)=hfr(k);}
      // sparse accumulate
      vector<int> ix;for(int j=0;j<6;j++)ix.push_back(c0+j);ix.push_back(12);ix.push_back(13);if(nimp==3)ix.push_back(14);int m=ix.size();MatrixXd S(8,m);for(int j=0;j<m;j++)S.col(j)=Mx.col(ix[j]);MatrixXd W=S.transpose()*B*S;for(int a=0;a<m;a++)for(int b=0;b<m;b++)H(ix[a],ix[b])+=W(a,b);
      if(k==nseg-1){double q[3]={z[6],z[7],z[8]};Matrix<double,6,3>J0,J1;V6 s;orbst(M,true,q,s,J0);Matrix3d Q;for(int j=0;j<3;j++){double o=q[j];q[j]+=1e-6;orbst(M,true,q,s,J1);q[j]=o;Q.col(j)=-(J1-J0).transpose()*l/1e-6;}H.block<3,3>(6,6)+=0.5*(Q+Q.transpose());}
    }
    if(capc>0){double w=lam[6*nseg];hessF(z,w,H);double d1,d2;Fcap(T(z),capc,d1,d2);int m=nimp==3?2:1;for(int a=0;a<m;a++)for(int b=0;b<m;b++)H(13+a,13+b)-=w*d2;}
    return H;
  }
  int solve(int maxit,double D0,double tolc,double tolg,bool vb=false){
    VectorXd c;MatrixXd A;vector<PropOut> po;scales();if(!cons(z,c,&A,&po)){cn=9;return -1;}
    double Del=D0,rho=1;MatrixXd H;VectorXd lam;bool nw=true;int n=ncon();MatrixXd As,Hs;VectorXd gs;MatrixXd Q,Rm;int stall=0;
    for(int it=0;it<maxit;it++){
      if(nw){scales();n=ncon();As=A*sc.asDiagonal();gs=gobj(z).cwiseProduct(sc);HouseholderQR<MatrixXd> qr(As.transpose());Q=qr.householderQ();Rm=qr.matrixQR().topRows(n).template triangularView<Upper>();
        for(int j=0;j<n;j++)if(fabs(Rm(j,j))<1e-13)return -2;
        lam=Rm.topLeftCorner(n,n).triangularView<Upper>().solve(-(Q.leftCols(n).transpose()*gs));
        kkt=(Q.rightCols(nv-n).transpose()*gs).norm();cn=c.norm();F=Fdv(z);
        if(cn<tolc&&kkt<tolg)return it;
        H=hess(lam,po);if(capc<=0)hessF(z,1,H);Hs=sc.asDiagonal()*H*sc.asDiagonal();}
      VectorXd py=Rm.topLeftCorner(n,n).transpose().triangularView<Lower>().solve(-c);double ny=py.norm();if(ny>0.8*Del){py*=0.8*Del/ny;ny=0.8*Del;}
      VectorXd dy=Q.leftCols(n)*py;MatrixXd Z=Q.rightCols(nv-n);MatrixXd R=Z.transpose()*Hs*Z;VectorXd q=Z.transpose()*(gs+Hs*dy);SelfAdjointEigenSolver<MatrixXd> es(R);VectorXd w=es.eigenvalues(),b=es.eigenvectors().transpose()*q;
      double rad=sqrt(max(1e-30,Del*Del-ny*ny)),lmin=w.minCoeff();double sh=max(0.,-lmin)+1e-7*max(1.,w.cwiseAbs().maxCoeff()*1e-3);
      auto nr=[&](double s){double a=0;for(int j=0;j<w.size();j++){double x=b[j]/(w[j]+s);a+=x*x;}return sqrt(a);};
      if(nr(sh)>rad){double lo=sh,hi=max(1e-6,sh*2);while(nr(hi)>rad)hi*=4;for(int k=0;k<50;k++){double m=sqrt(lo*hi);if(nr(m)>rad)lo=m;else hi=m;}sh=hi;}
      VectorXd pz(w.size());for(int j=0;j<w.size();j++)pz[j]=-b[j]/(w[j]+sh);VectorXd d=dy+Z*(es.eigenvectors()*pz);
      VectorXd step=d.cwiseProduct(sc);double pc=c.norm()-(c+As*d).norm(),pf=-(gs.dot(d)+0.5*d.dot(Hs*d));
      double need=pc>1e-15?-pf/(0.5*pc):0;rho=max(max(rho*0.5,1.0),max(need,1.2*lam.norm()));
      // feasible-path trial: take the SQP step, then restore the defects by a few minimum-norm Newton corrections
      bool feas=cn<1e-6;VectorXd zn=z+step,cc;MatrixXd An;vector<PropOut> pn;bool ok=cons(zn,cc,&An,&pn);double f0=obj(z);bool acc=false;double pred,ared;int why=ok?0:4;
      if(feas){pred=pf;ared=-1;
        if(ok){double cl=cc.norm();for(int j=0;j<7&&ok&&cl>1e-9;j++){MatrixXd At=An*sc.asDiagonal();HouseholderQR<MatrixXd> q2(At.transpose());VectorXd u=q2.matrixQR().topRows(n).triangularView<Upper>().transpose().solve(-cc);VectorXd w2=VectorXd::Zero(nv);w2.head(n)=u;VectorXd s2=(q2.householderQ()*w2);if(s2.norm()>3*Del+1e-3){ok=false;why=1;break;}
            zn+=s2.cwiseProduct(sc);ok=cons(zn,cc,&An,&pn);if(!ok)why=2;double c2=cc.norm();if(ok&&c2>0.9*cl&&c2>1e-9&&j>0){ok=false;why=3;}cl=c2;}
          if(ok){ared=f0-obj(zn);acc=pred>0&&ared>0.05*pred;}}
      }else{pred=pf+rho*pc;ared=ok?f0-obj(zn)+rho*(c.norm()-cc.norm()):-1;acc=ok&&pred>0&&ared>0.05*pred;
        if(!acc&&ok&&cc.norm()<0.5*c.norm()){acc=true;ared=0.5*pred;}}
      if(vb)printf("  it %d F %.6f dt %.2f c %.2e kkt %.2e Del %.2e |d| %.2e pred %.2e ared %.2e lmin %.1e %s%d\n",it,F*Vm/1e3,T(z)/DAY,cn,kkt,Del,d.norm(),pred,ared,lmin,acc?"":"rej",why);
      if(acc){double rat=ared/pred;z=zn;c=cc;A=An;po=pn;nw=true;if(rat>0.7&&d.norm()>0.7*Del)Del=min(Del*2.5,5.);else if(rat<0.25)Del*=0.4;
        if(fabs(ared)<1e-11&&c.norm()<tolc){if(++stall>=2){cn=c.norm();F=Fdv(z);return it;}}else stall=0;}
      else{nw=false;Del=min(Del,d.norm())*0.45;if(Del<1e-8){cn=c.norm();F=Fdv(z);return cn<tolc?it:-3;}}
    }
    cn=c.norm();F=Fdv(z);return maxit;
  }
};
// choose nodes so that each segment's scaled STM norm stays below gmax ; integrates the single trajectory of S leg by leg
static void remesh(Sol&S,const vector<pair<double,V6>>&tr1,const vector<pair<double,V6>>&tr2,double gmax=40,double hmax=5.0){
  auto cut=[&](const vector<pair<double,V6>>&tr,double T,vector<double>&fr,vector<V6>&xs){fr.clear();xs.clear();int n=tr.size();int i0=0;double t0=tr[0].first;
    while(true){ // grow from i0
      int lo=i0+1,best=i0+1;double sv0,sr0=nodescale(tr[i0].second,sv0);
      // propagate incrementally accumulating STM
      M6 P=M6::Identity();int i=i0;for(i=i0+1;i<n;i++){PropOut o=prop(tr[i-1].second,tr[i-1].first,tr[i].first-tr[i-1].first,1e-9);P=o.Phi*P;double sv,sr=nodescale(tr[i].second,sv);M6 Ps=P;for(int c=0;c<3;c++){Ps.col(c)*=sr0;Ps.col(3+c)*=sv0;}for(int r=0;r<3;r++){Ps.row(r)/=sr;Ps.row(3+r)/=sv;}
        if((Ps.norm()>gmax&&i>i0+3)||fabs(tr[i].first-tr[i0].first)>hmax)break;best=i;}
      (void)lo;if(i>=n||best>=n-2)break;i0=best;fr.push_back((tr[i0].first-t0)/T);xs.push_back(tr[i0].second);}
  };
  cut(tr1,S.T1,S.a,S.xa);if(S.nimp==3){V6 j=tr2[0].second;cut(tr2,S.T2,S.b,S.xb);S.b.insert(S.b.begin(),0.0);S.xb.insert(S.xb.begin(),j);}
}
// concatenate a piecewise trajectory (nodes) for remeshing
static void trajOf(const Sol&S,vector<pair<double,V6>>&t1,vector<pair<double,V6>>&t2){
  V6 x;Matrix<double,6,3>J;orbst(S.E,false,S.qE,x,J);x.tail<3>()+=S.dv0;t1.clear();t2.clear();
  auto leg=[&](V6 x,double t0,double T,const vector<double>&fr,const vector<V6>&xs,int st,vector<pair<double,V6>>&tr){double f0=0;for(int k=st;k<=(int)fr.size();k++){double f1=k<(int)fr.size()?fr[k]:1.0;vector<pair<double,V6>> q;prop(x,t0+f0*T,(f1-f0)*T,1e-11,&q);if(!tr.empty())q.erase(q.begin());tr.insert(tr.end(),q.begin(),q.end());if(k<(int)fr.size()){x=xs[k];tr.back().second=x;}f0=f1;}};
  leg(x,S.t0,S.T1,S.a,S.xa,0,t1);if(S.nimp==3)leg(S.xb[0],S.t0+S.T1,S.T2,S.b,S.xb,1,t2);
}
static bool seed2sol(const Seed&S,Sol&o){VN z;Elem Eo;if(!seed2z(S,z,Eo))return false;o.E=Eo;o.M=S.M;for(int j=0;j<3;j++){o.qE[j]=z[j];o.qM[j]=z[9+j];o.dv0[j]=z[3+j];o.dv2[j]=z[12+j];o.dv1[j]=0;}
  o.T1=z[6]+z[7];o.T2=0;o.t0=z[8]-o.T1;o.nimp=2;V6 sm;Matrix<double,6,3>J;orbst(o.M,true,o.qM,sm,J);sm.tail<3>()-=o.dv2;vector<pair<double,V6>> tr;PropOut p=prop(sm,z[8],-o.T1,1e-12,&tr);if(!p.ok)return false;reverse(tr.begin(),tr.end());remesh(o,tr,tr);return true;}
