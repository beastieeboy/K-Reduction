# Tabela parametrów referencji (sekcja 7 i 8 specyfikacji)

Zasada: wpisujemy tylko wartości **zmierzone** na referencji, z nazwą pomiaru jako dowodem.
Dane z wstępnej analizy (black box z ChatGPT) to hipotezy, nie dowody.

| Parametr | Wartość | Status | Dowód (pomiar) |
|---|---:|---|---|
| Latencja [próbki] | — | NIEUSTALONA | `01_impulse_1s` |
| Tryb (kompresor / expander / bramka) | — | NIEUSTALONY | `03b_static_*` |
| Threshold [dBFS] | — | NIEUSTALONY | `03b_static_*` |
| Ratio / knee | — | NIEUSTALONE | `03b_static_*` + gęste próbkowanie wokół progu |
| Range / głębokość [dB] | — | NIEUSTALONA | `03b_static_*` |
| Attack [ms] | — | NIEUSTALONY | `06_level_steps`, `06b_level_steps_noise` |
| Hold [ms] | — | NIEUSTALONY | `06b_*`, `07_burst_*` |
| Release [ms] | — | NIEUSTALONY | `06b_*` |
| Formuła współczynnika (tau63 / t10_90 / ...) | — | NIEUSTALONA | dopasowanie na 44.1/48/96 kHz |
| Detektor (peak / RMS) | — | NIEUSTALONY | `03_sine_*` 100 Hz vs 10 kHz (tętnienia GR) |
| Filtr sidechain | — | NIEUSTALONY | `03_sine_*` 100 Hz / 1 kHz / 10 kHz przy tym samym poziomie |
| Filtr w torze audio | — | NIEUSTALONY | `01_impulse_1s`, `04_sweep_log` przy braku redukcji |
| Link stereo | — | NIEUSTALONY | `08_stereo_*` |
| Feedback vs feed-forward | — | NIEUSTALONE | dopasowanie obu topologii |
| Zależność od bloku | — | NIEUSTALONA | render z blokami 1, 2, 7, 64, 128, 512, 2048 |
| Null audio / null GR | — | NIEZWERYFIKOWANE | raport `nulltest compare` |
