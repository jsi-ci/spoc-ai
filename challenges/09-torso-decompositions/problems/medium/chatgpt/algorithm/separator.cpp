// Weighted minimum vertex boundary for a fixed number of twin classes.
// This kernel works only with induced subproblems, never complete solutions.
#include <vector>
#include <random>
#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
extern "C" void search(int n,int frozen,int *offset,int *adj,int *weight,int size,
                       int *order,int seed,int steps,double t0) {
    mt19937 gen(seed);
    auto pick=[&](int limit){return int((uint64_t(gen())*limit)>>32);};
    vector<int> p(order,order+n), cover(n+frozen,0), best(p);
    int val=0;
    auto put=[&](int v){
        for(int e=offset[v];e<offset[v+1];++e){
            int w=adj[e];
            val+=!cover[w]++*weight[w];
        }
        // Penalize missing vertices relative to size*2 by the unit cost of
        // approximately one extra vertex in the boundary.
        val-=weight[v]+(weight[v]-2);
    };
    auto drop=[&](int v){
        for(int e=offset[v];e<offset[v+1];++e){
            int w=adj[e];
            val-=!--cover[w]*weight[w];
        }
        val+=weight[v]+(weight[v]-2);
    };
    for(int i=0;i<size;++i)put(p[i]);
    int bestcost=val;
    double temp=t0;
    double cool=pow(0.065/t0,1000./steps);
    double odds[202]={};
    for(int it=0;it<steps;++it){
        if(it%1000==0){
            for(int j=0;j<=200;++j)odds[j]=exp(-j/temp)*4294967296.;
            temp*=cool;
        }
        int i=pick(size), j=size+pick(n-size);
        if(it%3==0)for(int tr=0;tr<10&&!cover[p[j]];++tr) j=size+pick(n-size);
        int prev=val;
        drop(p[i]);put(p[j]);
        if(val<=prev || (val-prev<=200 && gen()<odds[val-prev])){
            swap(p[i],p[j]);
            if(val<bestcost){bestcost=val;best=p;}
        } else {
            drop(p[j]);put(p[i]);
        }
    }
    copy(best.begin(),best.end(),order);
}
