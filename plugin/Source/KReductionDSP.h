// K-Reduction DSP: port 1:1 modelu nulltest/jst_model.py (params_default_v8.json, etap 3).
// Czysty C++17 bez JUCE, żeby tester offline i wtyczka liczyły identycznie.
// Kolejność operacji jest celowo taka sama jak w Pythonie (null C++ vs Python = 0).
#pragma once
#include <algorithm>
#include <cmath>

namespace kred {

struct Settings {
    double gainDb = 27.0;   // makeup po kompresji, 0..36
    double bodyDb = -3.5;   // półka basowa po GR, -10..0
    double slay   = 100.0;  // głębokość kompresji, 0..100 %
    double mix    = 100.0;  // 0..100 %
    bool   on     = true;
};

// Półka symetryczna z prewarpingiem w środku: H(s) = (s + w0*sqrt(g)) / (s + w0/sqrt(g)).
// Zwraca b0, b1, a1 dla y = b0*x + b1*x1 - a1*y1.
inline void shelfF2(double fc, double g, double fs, double& b0, double& b1, double& a1) {
    const double K = std::tan(M_PI * fc / fs);
    const double r = std::sqrt(g);
    const double d = 1.0 + K / r;
    b0 = (1.0 + r * K) / d;
    b1 = (r * K - 1.0) / d;
    a1 = (K / r - 1.0) / d;
}

class Processor {
public:
    static constexpr int kMaxCh = 2;
    // Stałe zmierzone przy 48 kHz (etap 3).
    static constexpr double kAtt48 = 0.8840535;
    static constexpr double kRel48 = 0.9992563217007818;
    static constexpr int    kHold48 = 630;
    static constexpr double kScFc = 120.0, kScDb = -6.0;   // 2 sekcje po -3 dB
    static constexpr double kBodyFc = 320.0;               // 2 sekcje po body/2
    static constexpr double kRmax = 30.0, kRperPct = 0.6939539190270415;
    static constexpr double kHoldTol = 0.999999884870752;  // 10^(-1e-6/20)

    void prepare(double sampleRate) {
        fs = sampleRate;
        if (fs == 48000.0) { aAtt = kAtt48; aRel = kRel48; holdN = kHold48; }
        else {
            aAtt = std::pow(kAtt48, 48000.0 / fs);
            aRel = std::pow(kRel48, 48000.0 / fs);
            holdN = (int) std::lround(kHold48 * fs / 48000.0);
        }
        shelfF2(kScFc, std::pow(10.0, kScDb / 40.0), fs, s0, s1, sa1);
        bodyFor = 1e9;
        reset();
    }

    void reset() {
        for (int c = 0; c < kMaxCh; ++c) {
            env[c] = 0.0; hold[c] = 0;
            sc[c][0] = sc[c][1] = sc[c][2] = sc[c][3] = 0.0;
            bq[c][0] = bq[c][1] = bq[c][2] = bq[c][3] = 0.0;
        }
    }

    void set(const Settings& s) {
        st = s;
        if (s.bodyDb != bodyFor) {
            bodyFor = s.bodyDb;
            if (std::abs(s.bodyDb) < 1e-12) { b[0] = 1.0; b[1] = b[2] = b[3] = b[4] = 0.0; }
            else {
                double c0, c1, ca;
                shelfF2(kBodyFc, std::pow(10.0, s.bodyDb / 40.0), fs, c0, c1, ca);
                b[0] = c0 * c0; b[1] = 2.0 * c0 * c1; b[2] = c1 * c1; b[3] = 2.0 * ca; b[4] = ca * ca;
            }
        }
    }

    // Przetwarzanie w miejscu, kanały niezależne (link "independent").
    // grDb (opcjonalnie) dostaje zysk sterujący [dB] ostatniej próbki kanału 0 (do miernika).
    template <typename T>
    void process(T* const* ch, int numCh, int n, double* grOut = nullptr) {
        numCh = std::min(numCh, kMaxCh);
        if (!st.on || st.mix <= 0.0) return;
        const double s = std::min(std::max(st.slay, 0.0), 100.0);
        const double R = kRperPct * s;
        const double m = st.mix / 100.0;
        for (int i = 0; i < n; ++i) {
            for (int c = 0; c < numCh; ++c) {
                const double xs = (double) ch[c][i];
                // 1. sidechain: dwie identyczne półki 1. rzędu
                double* q = sc[c];
                const double v = s0 * xs + s1 * q[0] - sa1 * q[1];
                q[0] = xs; q[1] = v;
                const double v2 = s0 * v + s1 * q[2] - sa1 * q[3];
                q[2] = v; q[3] = v2;
                const double pk = std::abs(v2);
                // 2. obwiednia: atak + restart hold, hold, release w stronę |sc|
                double e = env[c];
                if (pk >= e * kHoldTol) {
                    if (pk > e) e = pk + aAtt * (e - pk);
                    hold[c] = holdN;
                } else if (hold[c] > 0) {
                    hold[c] -= 1;
                } else {
                    e = pk + aRel * (e - pk);
                }
                env[c] = e;
                // 3. gain computer: próg -30 dB, ratio ∞, głębokość = slay
                const double L = e > 1e-30 ? 20.0 * std::log10(e) : -600.0;
                double U = 0.0;
                if (R > 0.0) {
                    U = std::min(R, 1.0 * (0.0 - L));
                    U = std::min(kRmax, U);
                }
                const double g = st.gainDb - kRmax + U;
                if (grOut && c == 0) *grOut = g;
                const double gl = std::pow(10.0, g / 20.0);
                // 4. body po GR: biquad = 2 sekcje półki
                const double xin = xs * gl;
                double* o = bq[c];
                const double ys = b[0] * xin + b[1] * o[0] + b[2] * o[1] - b[3] * o[2] - b[4] * o[3];
                o[1] = o[0]; o[0] = xin; o[3] = o[2]; o[2] = ys;
                // 5. saturator y = u/(1+(u/2)^2)
                const double y = ys / (1.0 + (ys / 2.0) * (ys / 2.0));
                // 6. mix
                ch[c][i] = (T) (m * y + (1.0 - m) * xs);
            }
        }
    }

private:
    double fs = 48000.0, aAtt = kAtt48, aRel = kRel48;
    int holdN = kHold48;
    double s0 = 1, s1 = 0, sa1 = 0;
    double b[5] = {1, 0, 0, 0, 0};
    double bodyFor = 1e9;
    Settings st;
    double env[kMaxCh] {};
    int hold[kMaxCh] {};
    double sc[kMaxCh][4] {};
    double bq[kMaxCh][4] {};
};

} // namespace kred
