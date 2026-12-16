# Null na presecie domyślnym (gain 27, body -3,5, slay 100, mix 100)

Model: `repo/harness/params_default_v6.json`. Mediana -69.5 dB, najgorszy -41.9 dB, max_abs 0.0870.
Ślepy holdout: 03_sine_100Hz_-12dB -69.4, 04_multitone -62.7, 05_pink -41.9, 06_level_steps -54.8, 08_stereo_uncorrelated -49.2.
We/wy float32 (pedalboard liczy wewnętrznie w float32). Referencja deterministyczna (bit-identyczna między renderami).

## Struktura (zmierzona)
- sidechain: (1 − 0,98897·q⁻¹)/(1 − 0,97803·q⁻¹) (półka −6 dB, biegun ~170 Hz, zero = połowa), detektor szczytowy, link niezależny
- obwiednia: atak tylko gdy |sc| > env, a = 0,883 (τ ≈ 0,169 ms); restart hold przy |sc| ≥ env; hold 630 próbek; release do bieżącego |sc|, τ ≈ 27,9 ms
- komputer: g = gain + min(0, T − L), T ≈ −29,95 dB (∞:1, twarde kolano)
- body: biquad PO wzmocnieniu GR (podwójne zero 0,9628 / podwójny biegun 0,9547 = dwie półki −1,75 dB), reszta identyfikacji −144 dB
- saturator: y = u/(1+(u/c)²), c ≈ 2

## Co zostało
- szum/pink: pojedyncze decyzje restartu hold zależą od różnic env ~0,01 dB (błąd sidechainu ~0,05–0,1 %), więc fragmenty rozjeżdżają się skokowo
- stały sinus: JST co ~8 tys. próbek robi „dołek” 0,05 dB (prawdopodobnie zbieżność ataku w float32)

| fixture | rel dB | max_abs | S |
|---|---|---|---|
| 05_pink (holdout) | -41.9 | 8.70e-02 | S2 |
| 06b_level_steps_noise | -47.3 | 3.23e-02 | S2 |
| 08_stereo_uncorrelated (holdout) | -49.2 | 2.24e-02 | S2 |
| 02_dc_neg | -52.8 | 2.06e-03 | S2 |
| 02_dc_pos | -52.8 | 2.06e-03 | S2 |
| 02_dc_step | -52.8 | 2.06e-03 | S2 |
| 06_level_steps (holdout) | -54.8 | 8.44e-03 | S2 |
| 04_sweep_log | -57.5 | 2.49e-03 | S2 |
| 05_white | -58.6 | 3.48e-02 | S2 |
| 04_multitone (holdout) | -62.7 | 5.34e-04 | S2 |
| 03_sine_100Hz_-24dB | -66.5 | 6.77e-03 | S2 |
| 03_sine_100Hz_-6dB | -66.5 | 6.77e-03 | S2 |
| 03_sine_1000Hz_-1dB | -66.5 | 2.60e-03 | S2 |
| 03b_static_-25dB | -66.5 | 2.60e-03 | S2 |
| 03b_static_-5dB | -66.5 | 2.60e-03 | S2 |
| 03b_static_-20dB | -66.6 | 2.60e-03 | S2 |
| 03_sine_100Hz_-1dB | -66.8 | 6.77e-03 | S2 |
| 03_sine_1000Hz_-12dB | -66.8 | 2.60e-03 | S2 |
| 03b_static_-15dB | -66.8 | 2.60e-03 | S2 |
| 03_sine_1000Hz_-24dB | -66.8 | 2.60e-03 | S2 |
| 03b_static_+0dB | -66.9 | 2.60e-03 | S2 |
| 03_sine_1000Hz_-18dB | -66.9 | 2.60e-03 | S2 |
| 03_sine_1000Hz_-6dB | -66.9 | 2.60e-03 | S2 |
| 08_stereo_L=-R | -66.9 | 2.60e-03 | S2 |
| 08_stereo_L=R | -66.9 | 2.60e-03 | S2 |
| 08_stereo_L_only | -66.9 | 2.60e-03 | S2 |
| 07_burst_1ms | -67.1 | 6.85e-04 | S2 |
| 03b_static_-10dB | -67.1 | 2.60e-03 | S2 |
| 01_impulse_1s | -69.1 | 7.31e-05 | S2 |
| 03_sine_100Hz_-12dB (holdout) | -69.4 | 6.77e-03 | S2 |
| 03_sine_100Hz_-18dB | -69.4 | 6.77e-03 | S2 |
| 07_burst_5ms | -69.5 | 6.85e-04 | S2 |
| 09_automation_carrier | -70.2 | 6.68e-04 | S2 |
| 03_sine_10000Hz_-6dB | -71.1 | 7.05e-04 | S2 |
| 07_burst_20ms | -71.1 | 6.85e-04 | S2 |
| 03_sine_10000Hz_-1dB | -71.1 | 7.05e-04 | S2 |
| 03_sine_10000Hz_-24dB | -71.2 | 7.05e-04 | S2 |
| 03_sine_10000Hz_-18dB | -71.2 | 7.05e-04 | S2 |
| 03_sine_10000Hz_-12dB | -71.2 | 7.05e-04 | S2 |
| 03b_static_-30dB | -84.9 | 4.60e-05 | S2 |
| 03b_static_-35dB | -94.3 | 9.51e-06 | S2 |
| 03_sine_10000Hz_-36dB | -95.6 | 7.30e-06 | S2 |
| 03_sine_1000Hz_-36dB | -96.2 | 6.85e-06 | S2 |
| 03_sine_100Hz_-36dB | -101.9 | 2.47e-06 | S2 |
| 03b_static_-40dB | -104.1 | 1.79e-06 | S2 |
| 03b_static_-45dB | -114.0 | 3.20e-07 | S1 |
| 03_sine_10000Hz_-48dB | -119.3 | 1.27e-07 | S1 |
| 03_sine_1000Hz_-48dB | -119.9 | 1.19e-07 | S1 |
| 03b_static_-50dB | -123.8 | 5.96e-08 | S1 |
| 03_sine_100Hz_-48dB | -126.0 | 4.10e-08 | S1 |
| 03b_static_-55dB | -133.1 | 1.12e-08 | S1 |
| 03_sine_1000Hz_-60dB | -143.8 | 1.86e-09 | S1 |
| 03b_static_-60dB | -143.8 | 1.86e-09 | S1 |
| 03b_static_-65dB | -144.6 | 9.31e-10 | S1 |
| 03_sine_10000Hz_-60dB | -144.6 | 3.73e-09 | S1 |
| 03_sine_100Hz_-60dB | -145.7 | 9.31e-10 | S1 |
| 03b_static_-70dB | -151.1 | 4.66e-10 | S1 |
| 03b_static_-85dB | -156.9 | 1.16e-10 | S1 |
| 03b_static_-80dB | -161.0 | 2.33e-10 | S1 |
| 03b_static_-100dB | -165.9 | 1.46e-11 | S1 |
| 03b_static_-75dB | -166.7 | 2.33e-10 | S1 |
| 03b_static_-90dB | -169.1 | 5.82e-11 | S1 |
| 03b_static_-95dB | -169.8 | 2.91e-11 | S1 |
| 01_silence_10s | – | 0.00e+00 | S0 |
