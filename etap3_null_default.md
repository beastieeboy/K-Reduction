# Null na presecie domyślnym (gain 27, body -3,5, slay 100, mix 100)

Model: `repo/harness/params_default_v8.json`. We/wy float32 (pedalboard liczy w float32), referencja deterministyczna.

- **25/64 bit-exact (S0)**, 14 na poziomie float32 (S1), 25 S2
- mediana (bit-exact liczone jako −∞): **−146,3 dB**; najgorszy −53,3 dB (06_level_steps); max_abs 0,011
- ślepy holdout: stereo uncorrelated −146,8 · multitone −144,0 · pink −141,0 · sinus 100 Hz −69,6 · level_steps −53,3 dB
- generalizacja body: body −10 i body 0 na statyku −60 dB — bit-exact

## Struktura (zmierzona wprost z danych)
- półki (sidechain i body) projektowane jednym wzorem: H(s)=(s+w0·√g)/(s+w0/√g), bilinear z prewarpingiem w środku w0, dwie identyczne sekcje
  - sidechain: 2 × (120 Hz, −3 dB) → DC dokładnie −6 dB
  - body: 2 × (320 Hz, body_db/2), PO wzmocnieniu GR
- komputer: g = gain + min(0, −30 − L): T = −30 dB, ∞:1, twarde kolano
- obwiednia (link niezależny): atak gdy |sc| > env, a = 0,8840535; restart hold przy |sc| ≥ env; hold 630 próbek; release w stronę bieżącego |sc|, a = 0,99925632 (τ 28,0 ms)
- saturator: y = u/(1+(u/2)²)

## Co zostało: „dołki” na stałych sinusach (S2, −53…−81 dB)
Na stałym sinusie powyżej progu JST co ~7–10 tys. próbek robi identyczny dołek 0,05 dB: hold wygasa, krótki release, potem ponowny atak.
Sprawdzone tropy:
- rozmiar bloku 3…2048: identyczne (blok 1 to osobna ścieżka wtyczki); dołki nie zależą od bloku
- pre-roll 1/2/4 s: identyczne; wygładzanie parametrów jest wtedy już ustalone (0,5 s daje inne pozycje)
- ostatni restart przed każdym dołkiem wypada dokładnie na szczycie sidechainu; wartości szczytów różnią się o 1e−13…1e−15, więc sidechain liczony jest w double
- pozycje dołków nie zależą od a_att / a_rel (±1e−7), ale zmiana jednego ulp któregokolwiek współczynnika filtra sidechainu przesuwa wszystkie
- ~1000 wariantów arytmetyki (wzór współczynników, kolejność operacji, DF1/DF2/TDF2, kaskada vs jeden biquad, forma aktualizacji obwiedni, > vs ≥, sidechain f32/f64): żaden nie trafia w pozycje dołków
Wniosek: pozycje wyznacza dokładna kolejność operacji double w sidechainie wtyczki; bez wglądu w kod nieosiągalne. W muzyce (bez idealnie stałych sinusów) efekt nie występuje — szum, pink, sweep, bursty, impuls, DC, multitone i stereo są na poziomie float32.

| fixture | rel dB | max_abs | S |
|---|---|---|---|
| 06_level_steps (holdout) | -53.3 | 1.14e-02 | S2 |
| 03b_static_-25dB | -66.6 | 2.71e-03 | S2 |
| 03_sine_1000Hz_-1dB | -66.6 | 2.71e-03 | S2 |
| 03b_static_-20dB | -66.6 | 2.71e-03 | S2 |
| 03b_static_-5dB | -66.6 | 2.71e-03 | S2 |
| 03_sine_100Hz_-24dB | -66.6 | 6.77e-03 | S2 |
| 03_sine_100Hz_-6dB | -66.7 | 6.77e-03 | S2 |
| 03_sine_1000Hz_-24dB | -67.0 | 2.71e-03 | S2 |
| 03b_static_-15dB | -67.0 | 2.71e-03 | S2 |
| 03_sine_1000Hz_-12dB | -67.0 | 2.71e-03 | S2 |
| 03_sine_100Hz_-1dB | -67.0 | 6.77e-03 | S2 |
| 03_sine_1000Hz_-18dB | -67.0 | 2.71e-03 | S2 |
| 03b_static_+0dB | -67.0 | 2.71e-03 | S2 |
| 03_sine_1000Hz_-6dB | -67.0 | 2.71e-03 | S2 |
| 08_stereo_L=-R | -67.1 | 2.71e-03 | S2 |
| 08_stereo_L=R | -67.1 | 2.71e-03 | S2 |
| 08_stereo_L_only | -67.1 | 2.71e-03 | S2 |
| 03b_static_-10dB | -67.4 | 2.71e-03 | S2 |
| 03_sine_100Hz_-18dB | -69.6 | 6.77e-03 | S2 |
| 03_sine_100Hz_-12dB (holdout) | -69.6 | 6.77e-03 | S2 |
| 03_sine_10000Hz_-6dB | -80.9 | 5.45e-04 | S2 |
| 03_sine_10000Hz_-1dB | -81.2 | 5.45e-04 | S2 |
| 03_sine_10000Hz_-24dB | -81.3 | 5.45e-04 | S2 |
| 03_sine_10000Hz_-18dB | -81.5 | 5.45e-04 | S2 |
| 03_sine_10000Hz_-12dB | -81.5 | 5.45e-04 | S2 |
| 02_dc_neg | -128.8 | 2.98e-07 | S1 |
| 02_dc_pos | -128.8 | 2.98e-07 | S1 |
| 02_dc_step | -128.8 | 2.98e-07 | S1 |
| 04_sweep_log | -135.0 | 2.38e-07 | S1 |
| 05_pink (holdout) | -141.0 | 1.19e-07 | S1 |
| 04_multitone (holdout) | -144.0 | 5.96e-08 | S1 |
| 09_automation_carrier | -146.0 | 5.96e-08 | S1 |
| 06b_level_steps_noise | -146.6 | 1.79e-07 | S1 |
| 08_stereo_uncorrelated (holdout) | -146.8 | 5.96e-08 | S1 |
| 05_white | -146.9 | 5.96e-08 | S1 |
| 07_burst_5ms | -152.2 | 5.96e-08 | S1 |
| 07_burst_20ms | -152.4 | 5.96e-08 | S1 |
| 07_burst_1ms | -154.3 | 5.96e-08 | S1 |
| 01_impulse_1s | -156.6 | 7.45e-09 | S1 |
| 01_silence_10s | bit-exact | 0.00e+00 | S0 |
| 03_sine_10000Hz_-36dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_10000Hz_-48dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_10000Hz_-60dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_1000Hz_-36dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_1000Hz_-48dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_1000Hz_-60dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_100Hz_-36dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_100Hz_-48dB | bit-exact | 0.00e+00 | S0 |
| 03_sine_100Hz_-60dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-100dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-30dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-35dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-40dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-45dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-50dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-55dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-60dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-65dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-70dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-75dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-80dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-85dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-90dB | bit-exact | 0.00e+00 | S0 |
| 03b_static_-95dB | bit-exact | 0.00e+00 | S0 |
