// post-process: replace 3-impulse solutions by equivalent 2-impulse ones where the third impulse is redundant. usage: reduce in.sols pairs.txt out.sols
#include "finish.hpp"
#include <map>
int main(int c,char**v){map<int,double> C;FILE*f=fopen(v[2],"r");int e,l,md;double cc,Dm;while(fscanf(f,"%d %d %lf %lf %d",&e,&l,&cc,&Dm,&md)==5)C[l]=cc;fclose(f);f=fopen(v[1],"r");FILE*o=fopen(v[3],"w");Sol S;double X;int n3=0,nr=0,n=0;while(readSol(f,e,l,S,X)){n++;if(e>=0&&S.nimp==3){n3++;if(S.dv1.norm()*Vm<12)nr+=reduce3(S,C[l],S.dt()+1);}writeSol(o,e,l,S,S.DV()/1e3-dvref(S.E,S.M));}printf("%d solutions, %d three-impulse, %d reduced\n",n,n3,nr);}
