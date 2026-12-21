#pragma once
#include "ms.hpp"
// reference dV (km/s): tangential perigee burn to C3=-2 plus tangential periselene capture from C3=0
static double dvref(const Elem&E,const Elem&M){double r=E.a*(1-E.e),q=M.a*(1-M.e);return (sqrt(2*MUE/r-2e6)-sqrt(MUE*(2/r-1/E.a))+sqrt(2*MUM/q)-sqrt(MUM*(2/q-1/M.a)))/1e3;}
static void writeSol(FILE*f,int e,int l,const Sol&S,double X){
  fprintf(f,"%d %d %.6f %.17g %.17g %.17g %.17g %.17g %.17g %d %.17g %.17g %.17g",e,l,X,S.E.a,S.E.e,S.E.i,S.M.a,S.M.e,S.M.i,S.nimp,S.t0,S.T1,S.T2);
  for(int j=0;j<3;j++)fprintf(f," %.17g",S.qE[j]);for(int j=0;j<3;j++)fprintf(f," %.17g",S.qM[j]);for(auto*d:{&S.dv0,&S.dv1,&S.dv2})for(int j=0;j<3;j++)fprintf(f," %.17g",(*d)[j]);
  fprintf(f," %d %d",(int)S.a.size(),(int)S.b.size());for(size_t k=0;k<S.a.size();k++){fprintf(f," %.17g",S.a[k]);for(int j=0;j<6;j++)fprintf(f," %.17g",S.xa[k][j]);}for(size_t k=0;k<S.b.size();k++){fprintf(f," %.17g",S.b[k]);for(int j=0;j<6;j++)fprintf(f," %.17g",S.xb[k][j]);}
  fprintf(f,"\n");}
static bool readSol(FILE*f,int&e,int&l,Sol&S,double&X){
  if(fscanf(f,"%d %d %lf %lf %lf %lf %lf %lf %lf %d %lf %lf %lf",&e,&l,&X,&S.E.a,&S.E.e,&S.E.i,&S.M.a,&S.M.e,&S.M.i,&S.nimp,&S.t0,&S.T1,&S.T2)!=13)return false;
  bool ok=true;for(int j=0;j<3;j++)ok&=fscanf(f,"%lf",&S.qE[j])==1;for(int j=0;j<3;j++)ok&=fscanf(f,"%lf",&S.qM[j])==1;for(auto*d:{&S.dv0,&S.dv1,&S.dv2})for(int j=0;j<3;j++)ok&=fscanf(f,"%lf",&(*d)[j])==1;
  int na,nb;ok&=fscanf(f,"%d %d",&na,&nb)==2;if(!ok)return false;S.a.resize(na);S.xa.resize(na);S.b.resize(nb);S.xb.resize(nb);
  for(int k=0;k<na;k++){ok&=fscanf(f,"%lf",&S.a[k])==1;for(int j=0;j<6;j++)ok&=fscanf(f,"%lf",&S.xa[k][j])==1;}for(int k=0;k<nb;k++){ok&=fscanf(f,"%lf",&S.b[k])==1;for(int j=0;j<6;j++)ok&=fscanf(f,"%lf",&S.xb[k][j])==1;}return ok;}
