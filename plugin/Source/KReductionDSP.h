#pragma once
// K-Reduction DSP — port 1:1 modelu nulltest/jst_model.py (params_default_v8.json), arytmetyka double.
// Struktura zmierzona metodą black-box (etap 3, etap3_null_default.md):
//   sidechain: 2 x półka f2 (120 Hz, -3 dB) -> |sc| -> obwiednia (atak gdy |sc| > env, hold 630 próbek @48k,
//              release w stronę bieżącego |sc|) -> g = gain - rmax + min(rmax, min(R, tu - L))
//   audio:     x * 10^(g/20) -> body: 2 x półka f2 (320 Hz, body/2) jako biquad DF1 -> y = u / (1 + (u/2)^2) -> mix
// Kolejność działań jest celowo taka sama jak w Pythonie (null C++ vs Python ~1e-15).
#include <cmath>
#include <array>
#include <algorithm>

namespace kred
{
struct Settings
{
    double gainDb    = 27.0;   // 0 .. 36
    double bodyDb    = -3.5;   // -10 .. 0
    double slay      = 100.0;  // 0 .. 100 %
    double mix       = 100.0;  // 0 .. 100 %
    double inputDb   = 0.0;    // -96 .. +24 (liniowe wzmocnienie wejścia)
    bool   moduleOn  = true;
};

struct Shelf1 { double b0 = 1, b1 = 0, a1 = 0; };

// H(s) = (s + w0*sqrt(g)) / (s + w0/sqrt(g)), bilinear z prewarpingiem w środku w0 (DC = g, HF = 1)
inline Shelf1 shelfF2 (double fc, double g, double fs)
{
    const double K = std::tan (M_PI * fc / fs);
    const double r = std::sqrt (g);
    const double d = 1.0 + K / r;
    return { (1.0 + r * K) / d, (r * K - 1.0) / d, (K / r - 1.0) / d };
}

class Processor
{
public:
    static constexpr int maxCh = 2;
    // stałe wewnętrzne (zmierzone)
    static constexpr double rmaxDb    = 30.0;
    static constexpr double tuDb      = 0.0;
    static constexpr double slayK     = 0.08;
    static constexpr double attackMs  = 0.16905000420255203;
    static constexpr double releaseMs = 28.003487187606037;
    static constexpr double holdSec   = 630.0 / 48000.0;
    static constexpr double holdTolDb = 1e-6;
    static constexpr double scFc = 120.0, scDb = -6.0;
    static constexpr double bodyFc = 320.0;
    static constexpr double satC = 2.0;

    void prepare (double sampleRate)
    {
        fs = sampleRate;
        aAtt = std::exp (-1.0 / (attackMs * 1e-3 * fs));
        aRel = std::exp (-1.0 / (releaseMs * 1e-3 * fs));
        holdN = (int) std::lround (holdSec * fs);
        holdTol = std::pow (10.0, -holdTolDb / 20.0);
        sc = shelfF2 (scFc, std::pow (10.0, scDb / 40.0), fs);
        reset();
        setBody (cur.bodyDb, true);
    }

    void reset()
    {
        for (auto& c : ch) c = {};
    }

    void setSettings (const Settings& s)
    {
        if (s.bodyDb != cur.bodyDb) setBody (s.bodyDb, false);
        cur = s;
    }

    // przetwarza jedną próbkę stereo (double); grDb[c] = wzmocnienie g w dB (do miernika)
    inline void processFrame (double* x, int numCh, double* grDb)
    {
        const double inGain = std::pow (10.0, cur.inputDb / 20.0);
        for (int c = 0; c < numCh; ++c) x[c] *= inGain;
        if (! cur.moduleOn || cur.mix <= 0.0) { for (int c = 0; c < numCh; ++c) grDb[c] = 0.0; return; }

        const double s = std::clamp (cur.slay, 0.0, 100.0);
        // Slay (zmierzone, slay 10…100): G_lin = 1/(a + env), a = (e^(-k s) - e^(-100 k)) / (1 - e^(-100 k)), k = 0,08
        double a = std::exp (-slayK * s) - std::exp (-slayK * 100.0);
        a /= 1.0 - std::exp (-slayK * 100.0);
        const double m = cur.mix / 100.0;

        for (int c = 0; c < numCh; ++c)
        {
            auto& st = ch[c];
            // sidechain: dwie sekcje półki (DF1)
            double v = sc.b0 * x[c] + sc.b1 * st.s1x - sc.a1 * st.s1y;
            st.s1x = x[c]; st.s1y = v;
            double v2 = sc.b0 * v + sc.b1 * st.s2x - sc.a1 * st.s2y;
            st.s2x = v; st.s2y = v2;
            const double pk = std::abs (v2);

            // obwiednia (link niezależny)
            double env = st.env;
            if (pk >= env * holdTol)
            {
                if (pk > env) env = pk + aAtt * (env - pk);
                st.hold = holdN;
            }
            else if (st.hold > 0) --st.hold;
            else env = pk + aRel * (env - pk);
            st.env = env;

            // komputer wzmocnienia
            double U = (a + env) > 0.0 ? -20.0 * std::log10 (a + env) : rmaxDb;
            U = std::min (rmaxDb, std::max (0.0, U));
            const double g = cur.gainDb - rmaxDb + U;
            grDb[c] = g;

            const double xs = x[c];
            const double gl = std::pow (10.0, g / 20.0);
            const double xin = xs * gl;
            double ys;
            if (bodyOn)
            {
                ys = bq[0] * xin + bq[1] * st.bx1 + bq[2] * st.bx2 - bq[3] * st.by1 - bq[4] * st.by2;
                st.bx2 = st.bx1; st.bx1 = xin; st.by2 = st.by1; st.by1 = ys;
            }
            else ys = xin;
            const double y = ys / (1.0 + (ys / satC) * (ys / satC));
            x[c] = m * y + (1.0 - m) * xs;
        }
    }

private:
    struct ChState { double s1x = 0, s1y = 0, s2x = 0, s2y = 0, env = 0, bx1 = 0, bx2 = 0, by1 = 0, by2 = 0; int hold = 0; };

    void setBody (double bodyDb, bool)
    {
        if (std::abs (bodyDb) < 1e-12) { bodyOn = false; bq = { 1, 0, 0, 0, 0 }; return; }
        const auto c = shelfF2 (bodyFc, std::pow (10.0, bodyDb / 40.0), fs);
        bq = { c.b0 * c.b0, 2.0 * c.b0 * c.b1, c.b1 * c.b1, 2.0 * c.a1, c.a1 * c.a1 };
        bodyOn = true;
    }

    double fs = 48000.0, aAtt = 0, aRel = 0, holdTol = 1;
    int holdN = 630;
    Shelf1 sc;
    std::array<double, 5> bq { 1, 0, 0, 0, 0 };
    bool bodyOn = true;
    Settings cur;
    std::array<ChState, maxCh> ch {};
};
} // namespace kred
