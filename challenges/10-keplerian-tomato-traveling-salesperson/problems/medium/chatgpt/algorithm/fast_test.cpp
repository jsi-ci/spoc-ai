#include "fast.hpp"
extern "C" double cost(double *a, double *b, double t, double tof, int m, int lng) {
    if (m < 0)
        return bestdv(Orbit(a), Orbit(b), t, tof);
    return dv(Orbit(a), Orbit(b), t, tof, m, lng);
}
extern "C" void eph(double *a, double t, double *v) {
    kt_fast::State st = Orbit(a).eph(t);
    v[0] = st.r.x;
    v[1] = st.r.y;
    v[2] = st.r.z;
    v[3] = st.v.x;
    v[4] = st.v.y;
    v[5] = st.v.z;
}
