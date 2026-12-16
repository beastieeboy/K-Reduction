# Null na presecie domyślnym (gain 27, body -3,5, slay 100, mix 100)

Model: `repo/harness/params_default_v7.json`. Mediana -146.1 dB, najgorszy -53.3 dB, max_abs 1.14e-02. Poziomy: S0 1, S1 38, S2 25.
Ślepy holdout: 03_sine_100Hz_-12dB -69.6, 04_multitone -146.9, 05_pink -144.3, 06_level_steps -53.3, 08_stereo_uncorrelated -151.0.
We/wy float32 (pedalboard liczy wewnętrznie w float32). Referencja deterministyczna.

## Struktura (zmierzona wprost z danych)
- sidechain: 2 identyczne półki bilinearne −3 dB (fc bieguna 142,6192 Hz, środek 120 Hz); DC dokładnie −6 dB
- komputer: g = gain + min(0, −30 − L) (T = −30 dB, ∞:1, twarde kolano) — DC daje g = −4,00000 dB
- obwiednia: atak gdy |sc| > env, a = 0,8840535 (z 1. próbki impulsu); restart hold przy |sc| ≥ env; hold 630 próbek; release do bieżącego |sc|, a = 0,99925632 (τ 28,0 ms). Predykcja jednokrokowa: reszta ataku ~2,5e-7 dB, release ~7e-7 dB (szum float32)
- body: 2 półki sym −1,75 dB, środek 319,99 Hz, PO wzmocnieniu GR (reszta −152 dB)
- saturator: y = u/(1+(u/2)²)

## Co zostało
- stałe sinusy/statyki (≈ −66 dB) i level_steps (−53 dB): JST co ~7–8,5 tys. próbek robi „dołek” 0,05 dB.
  Mechanizm potwierdzony (obwiednia w podwójnej precyzji dochodzi do szczytu i hold wygasa), ale pozycje dołków zależą od zaokrągleń 1e-16;
  144 warianty arytmetyki (forma filtra DF1/DF2/TDF2, wzór współczynników, forma aktualizacji, porównanie) nie trafiły ani jednego. Bez wglądu w kod nie do odtworzenia.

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
| 02_dc_step | -128.8 | 2.98e-07 | S1 |
| 02_dc_neg | -128.8 | 2.98e-07 | S1 |
| 02_dc_pos | -128.8 | 2.98e-07 | S1 |
| 04_sweep_log | -138.1 | 2.38e-07 | S1 |
| 05_pink (holdout) | -144.3 | 1.19e-07 | S1 |
| 09_automation_carrier | -145.5 | 5.96e-08 | S1 |
| 06b_level_steps_noise | -146.1 | 1.79e-07 | S1 |
| 04_multitone (holdout) | -146.9 | 5.96e-08 | S1 |
| 07_burst_1ms | -148.0 | 5.96e-08 | S1 |
| 07_burst_5ms | -149.8 | 5.96e-08 | S1 |
| 07_burst_20ms | -150.0 | 5.96e-08 | S1 |
| 05_white | -150.9 | 5.96e-08 | S1 |
| 08_stereo_uncorrelated (holdout) | -151.0 | 5.96e-08 | S1 |
| 03b_static_-35dB | -152.8 | 2.98e-08 | S1 |
| 01_impulse_1s | -153.0 | 7.45e-09 | S1 |
| 03_sine_100Hz_-60dB | -162.0 | 9.31e-10 | S1 |
| 03_sine_100Hz_-36dB | -164.0 | 1.49e-08 | S1 |
| 03_sine_100Hz_-48dB | -177.9 | 3.73e-09 | S1 |
| 03_sine_1000Hz_-36dB | -181.4 | 2.98e-08 | S1 |
| 03b_static_-30dB | -182.4 | 5.96e-08 | S1 |
| 03b_static_-70dB | -182.9 | 4.66e-10 | S1 |
| 03b_static_-50dB | -183.7 | 7.45e-09 | S1 |
| 03_sine_1000Hz_-60dB | -184.1 | 1.86e-09 | S1 |
| 03b_static_-60dB | -184.1 | 1.86e-09 | S1 |
| 03_sine_1000Hz_-48dB | -184.1 | 7.45e-09 | S1 |
| 03b_static_-40dB | -184.3 | 1.49e-08 | S1 |
| 03b_static_-55dB | -184.9 | 1.86e-09 | S1 |
| 03b_static_-45dB | -185.5 | 7.45e-09 | S1 |
| 03b_static_-85dB | -187.2 | 1.46e-11 | S1 |
| 03b_static_-80dB | -187.3 | 1.16e-10 | S1 |
| 03b_static_-90dB | -187.5 | 5.82e-11 | S1 |
| 03b_static_-65dB | -188.5 | 4.66e-10 | S1 |
| 03b_static_-95dB | -188.9 | 7.28e-12 | S1 |
| 03b_static_-75dB | -189.4 | 2.33e-10 | S1 |
| 03b_static_-100dB | -190.3 | 4.55e-13 | S1 |
| 03_sine_10000Hz_-36dB | -194.1 | 1.49e-08 | S1 |
| 03_sine_10000Hz_-48dB | -221.5 | 1.16e-10 | S1 |
| 03_sine_10000Hz_-60dB | -223.6 | 2.91e-11 | S1 |
| 01_silence_10s | – | 0.00e+00 | S0 |
