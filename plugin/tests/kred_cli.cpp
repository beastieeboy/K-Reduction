// Tester offline: surowe float64 interleaved stereo (stdin) -> przetworzone (stdout).
// Użycie: kred_cli FS GAIN BODY SLAY MIX BLOCK [f32]
#include "../Source/KReductionDSP.h"
#include <cstdio>
#include <cstdlib>
#include <vector>
int main(int argc, char** argv) {
    if (argc < 7) { std::fprintf(stderr, "usage\n"); return 1; }
    kred::Processor p; p.prepare(atof(argv[1]));
    kred::Settings s; s.gainDb = atof(argv[2]); s.bodyDb = atof(argv[3]); s.slay = atof(argv[4]); s.mix = atof(argv[5]);
    p.set(s);
    int bs = atoi(argv[6]); bool f32 = argc > 7;
    std::vector<double> in; double buf[4096]; size_t k;
    while ((k = fread(buf, sizeof(double), 4096, stdin)) > 0) in.insert(in.end(), buf, buf + k);
    size_t n = in.size() / 2;
    std::vector<double> L(n), R(n); for (size_t i = 0; i < n; ++i) { L[i] = in[2*i]; R[i] = in[2*i+1]; }
    std::vector<float> Lf(L.begin(), L.end()), Rf(R.begin(), R.end());
    for (size_t a = 0; a < n; a += bs) {
        int len = (int) std::min<size_t>(bs, n - a);
        if (f32) { float* ch[2] = {Lf.data() + a, Rf.data() + a}; p.process(ch, 2, len); }
        else { double* ch[2] = {L.data() + a, R.data() + a}; p.process(ch, 2, len); }
    }
    for (size_t i = 0; i < n; ++i) { double o[2] = { f32 ? Lf[i] : L[i], f32 ? Rf[i] : R[i] }; fwrite(o, sizeof(double), 2, stdout); }
}
