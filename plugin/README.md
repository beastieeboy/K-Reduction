# K-Reduction — wtyczka (VST3 / AU / Standalone, JUCE 8.0.4)

DSP: `Source/KReductionDSP.h`, port 1:1 modelu `nulltest/jst_model.py` (`harness/params_default_v9.json`), arytmetyka double, bez fast-math i FMA.

Budowa (Mac, arm64): `cmake -S plugin -B plugin/build -DCMAKE_BUILD_TYPE=Release && cmake --build plugin/build -j`
Tester offline: `plugin/build/KRedTester_artefacts/Release/KRedTester in.wav out.wav [gain body slay mix]`, `--snapshot ui.png`.

Null C++ vs JST (64 fixture'y): preset domyślny 25 bit-exact, mediana -146 dB; gain 0/12/36, body 0/-10, mix 50 tak samo.
Slay < 100: statyka zmierzona (G = 1/(a+env), a = e^(-0,08·slay)), dynamika jeszcze przybliżona (muzyka ok. -17…-25 dB).
