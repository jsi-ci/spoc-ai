#include "timing.hpp"
extern "C" void configure(int N, double *data, double mint) { setdata(N, data, mint); }
extern "C" void transfer(int i, int j, double t, int level, double *r) {
    auto f = leg(i, j, t, level);
    r[0] = f.dep;
    r[1] = f.tof;
}
#include "beam.hpp"
