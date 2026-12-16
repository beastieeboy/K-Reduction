# Null na presecie domyślnym (gain 27, body -3,5, slay 100, mix 100)

mediana -55.1 dB, najgorszy -41.9 dB, max_abs 0.0578. Holdout: -53.4, -53.3, -47.3, -51.1, -48.9

We/wy float32 (pedalboard liczy w float32).

| fixture | rel dB | max_abs | S |
|---|---|---|---|
| 01_impulse_1s | -41.9 | 0.0044 | S2 |
| 06b_level_steps_noise | -46.9 | 0.0317 | S2 |
| 05_pink (holdout) | -47.3 | 0.0578 | S2 |
| 08_stereo_uncorrelated (holdout) | -48.9 | 0.0213 | S2 |
| 07_burst_1ms | -49.1 | 0.0036 | S2 |
| 04_sweep_log | -50.0 | 0.0032 | S2 |
| 09_automation_carrier | -50.8 | 0.0115 | S2 |
| 06_level_steps (holdout) | -51.1 | 0.0121 | S2 |
| 07_burst_5ms | -51.3 | 0.0036 | S2 |
| 02_dc_neg | -52.5 | 0.0036 | S2 |
| 02_dc_pos | -52.5 | 0.0036 | S2 |
| 02_dc_step | -52.5 | 0.0036 | S2 |
| 04_multitone (holdout) | -53.3 | 0.0039 | S2 |
| 03_sine_100Hz_-6dB | -53.3 | 0.0070 | S2 |
| 03_sine_100Hz_-24dB | -53.3 | 0.0070 | S2 |
| 07_burst_20ms | -53.3 | 0.0036 | S2 |
| 03_sine_100Hz_-1dB | -53.3 | 0.0070 | S2 |
| 03_sine_100Hz_-12dB (holdout) | -53.4 | 0.0070 | S2 |
| 03_sine_100Hz_-18dB | -53.4 | 0.0070 | S2 |
| 05_white | -54.0 | 0.0337 | S2 |
| 03_sine_100Hz_-60dB | -54.3 | 0.0000 | S2 |
| 03_sine_100Hz_-48dB | -54.3 | 0.0001 | S2 |
| 03_sine_100Hz_-36dB | -54.3 | 0.0005 | S2 |
| 03b_static_-10dB | -55.1 | 0.0034 | S2 |
| 03b_static_+0dB | -55.1 | 0.0045 | S2 |
| 03_sine_1000Hz_-6dB | -55.1 | 0.0036 | S2 |
| 03_sine_1000Hz_-12dB | -55.1 | 0.0034 | S2 |
| 03b_static_-15dB | -55.1 | 0.0034 | S2 |
| 03_sine_1000Hz_-18dB | -55.1 | 0.0035 | S2 |
| 08_stereo_L=-R | -55.1 | 0.0034 | S2 |
| 08_stereo_L=R | -55.1 | 0.0034 | S2 |
| 08_stereo_L_only | -55.1 | 0.0034 | S2 |
| 03_sine_1000Hz_-24dB | -55.1 | 0.0035 | S2 |
| 03b_static_-5dB | -55.1 | 0.0036 | S2 |
| 03_sine_1000Hz_-1dB | -55.1 | 0.0045 | S2 |
| 03b_static_-20dB | -55.1 | 0.0035 | S2 |
| 03b_static_-25dB | -55.1 | 0.0035 | S2 |
| 03_sine_10000Hz_-12dB | -57.3 | 0.0040 | S2 |
| 03_sine_10000Hz_-18dB | -57.3 | 0.0039 | S2 |
| 03_sine_10000Hz_-1dB | -57.3 | 0.0044 | S2 |
| 03_sine_10000Hz_-6dB | -57.3 | 0.0044 | S2 |
| 03_sine_10000Hz_-24dB | -57.3 | 0.0027 | S2 |
| 03b_static_-75dB | -75.4 | 0.0000 | S2 |
| 03b_static_-65dB | -75.4 | 0.0000 | S2 |
| 03b_static_-100dB | -75.4 | 0.0000 | S1 |
| 03_sine_1000Hz_-60dB | -75.4 | 0.0000 | S2 |
| 03b_static_-60dB | -75.4 | 0.0000 | S2 |
| 03b_static_-95dB | -75.4 | 0.0000 | S1 |
| 03b_static_-80dB | -75.4 | 0.0000 | S1 |
| 03b_static_-90dB | -75.4 | 0.0000 | S1 |
| 03b_static_-70dB | -75.4 | 0.0000 | S2 |
| 03b_static_-85dB | -75.4 | 0.0000 | S1 |
| 03b_static_-55dB | -75.4 | 0.0000 | S2 |
| 03b_static_-50dB | -75.4 | 0.0000 | S2 |
| 03_sine_1000Hz_-48dB | -75.4 | 0.0000 | S2 |
| 03b_static_-45dB | -75.4 | 0.0000 | S2 |
| 03b_static_-40dB | -75.5 | 0.0001 | S2 |
| 03_sine_1000Hz_-36dB | -75.5 | 0.0001 | S2 |
| 03b_static_-35dB | -75.5 | 0.0001 | S2 |
| 03b_static_-30dB | -75.6 | 0.0002 | S2 |
| 03_sine_10000Hz_-48dB | -113.3 | 0.0000 | S2 |
| 03_sine_10000Hz_-60dB | -113.4 | 0.0000 | S1 |
| 03_sine_10000Hz_-36dB | -113.4 | 0.0000 | S2 |
| 01_silence_10s | – | 0.0000 | S0 |
