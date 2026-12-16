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
        const double a0 = slayA (std::clamp (cur.slay, 0.0, 100.0));
        for (auto& c : ch) { c = {}; c.env = a0; c.hold = a0 > 0.0 ? holdN : 0; }   // stan po ciszy: env = |0 + a|, hold trwa
    }

    // a(slay): zmierzone DC-sondą JST co 1% (harness/slay_a_table.json), y = ln(a + B) liniowo w slay (jak np.interp)
    static double slayA (double s)
    {
        static constexpr double S[] = { 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0, 16.0, 17.0, 18.0, 19.0, 20.0, 21.0, 22.0, 23.0, 24.0, 25.0, 26.0, 27.0, 28.0, 29.0, 30.0, 31.0, 32.0, 33.0, 34.0, 35.0, 36.0, 37.0, 38.0, 39.0, 40.0, 41.0, 42.0, 43.0, 44.0, 45.0, 46.0, 47.0, 48.0, 49.0, 50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0, 59.0, 60.0, 61.0, 62.0, 63.0, 64.0, 65.0, 66.0, 67.0, 68.0, 69.0, 70.0, 71.0, 72.0, 73.0, 74.0, 75.0, 76.0, 77.0, 78.0, 79.0, 80.0, 81.0, 82.0, 83.0, 84.0, 85.0, 86.0, 87.0, 88.0, 89.0, 90.0, 91.0, 92.0, 93.0, 94.0, 95.0, 96.0, 97.0, 98.0, 99.0, 100.0 };
        static constexpr double Y[] = { 0.0003346384023236968, -0.07973029424640325, -0.159793944201362, -0.2398576592490464, -0.3199213163187244, -0.3999849887709775, -0.4800486591939971, -0.5601123856333119, -0.6401760694905854, -0.7202397217068814, -0.8003034359952064, -0.8803670350036732, -0.9604307071665552, -1.0404943551481647, -1.1205581426157776, -1.2006217715045076, -1.2806854615383754, -1.3607491355397137, -1.4408128259190336, -1.5208764752604682, -1.6009402194510876, -1.6810037690131976, -1.761067484170402, -1.841131186692492, -1.9211948256684221, -2.001258605211871, -2.0813221232957915, -2.161385946673686, -2.2414496230503747, -2.321513246148572, -2.40157702220262, -2.481640655369577, -2.56170416632556, -2.641768069148306, -2.721831615636862, -2.8018953100601, -2.8819591107045457, -2.9620227270945123, -3.0420862958848716, -3.1221498515934996, -3.2022137992294306, -3.282277482094563, -3.362340845717195, -3.44240498569074, -3.5224684684479235, -3.6025319037013435, -3.6825959808016187, -3.7626594888564857, -3.8427229197763495, -3.922786871647764, -4.002850513110571, -4.082914288447289, -4.162977729467158, -4.243041451662534, -4.323105312814205, -4.403169348522251, -4.483232888077559, -4.563296395464456, -4.643359950623132, -4.723423674070522, -4.803487775692931, -4.883551109689089, -4.963615248677619, -5.043678370611504, -5.123742360888276, -5.203805941893356, -5.283869313616441, -5.363933671137639, -5.44399686995329, -5.5240610399314445, -5.604124493324087, -5.684187813763895, -5.764252717484954, -5.844315498971386, -5.924380569394051, -6.0044425988845695, -6.084505864699039, -6.164572157967075, -6.244634633240884, -6.324700120598609, -6.404763073721805, -6.484826286183652, -6.564889148965503, -6.644953070997931, -6.725019728685606, -6.805082792394777, -6.88514573816726, -6.965210360189925, -7.045272799171686, -7.125333219645167, -7.2054027940411665, -7.285469258937938, -7.3655314739861435, -7.445591056845686, -7.52566147840006, -7.605720302086258, -7.685782816407319, -7.765843793798546, -7.845910988923116, -7.925973544701198, -8.005974545423602 };
        static constexpr double B = 0.00033346436649;
        constexpr int n = (int) (sizeof (S) / sizeof (S[0]));
        double y;
        if (s <= S[0]) y = Y[0];
        else if (s >= S[n - 1]) y = Y[n - 1];
        else
        {
            int j = (int) s;                       // węzły co 1
            if (j > n - 2) j = n - 2;
            while (j > 0 && S[j] > s) --j;
            while (S[j + 1] <= s) ++j;
            const double slope = (Y[j + 1] - Y[j]) / (S[j + 1] - S[j]);
            y = slope * (s - S[j]) + Y[j];
        }
        return std::max (0.0, std::exp (y) - B);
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
        // Slay (zmierzone): offset DC a(slay) dodany do sidechainu przed prostownikiem
        const double a = slayA (s);
        const double m = cur.mix / 100.0;

        for (int c = 0; c < numCh; ++c)
        {
            auto& st = ch[c];
            // sidechain: dwie sekcje półki (DF1)
            double v = sc.b0 * x[c] + sc.b1 * st.s1x - sc.a1 * st.s1y;
            st.s1x = x[c]; st.s1y = v;
            double v2 = sc.b0 * v + sc.b1 * st.s2x - sc.a1 * st.s2y;
            st.s2x = v; st.s2y = v2;
            const double pk = std::abs (v2 + a);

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
            double U = env > 0.0 ? -20.0 * std::log10 (env) : rmaxDb;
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
