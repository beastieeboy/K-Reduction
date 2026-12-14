# kolektyw-reduction

Niezależna implementacja procesora dynamiki (obwiednia attack/hold/release, gain computer,
filtr sidechain) odtwarzana **metodą black-box**: tylko pomiary sygnałami testowymi na
legalnie zainstalowanej wtyczce referencyjnej, bez dekompilacji. Specyfikacja: `docs/specyfikacja.md`.

## Moduły
| Moduł | Plik | Co robi |
|---|---|---|
| FixtureGenerator | `nulltest/fixtures.py` | 64 wektory z sekcji 4 (stały seed, float64 WAV, sha256 w manifeście) |
| NullComparator | `nulltest/compare.py` | metryki z sekcji 2, latencja z korelacji, S0/S1/S2, **null na krzywej gain reduction** |
| Model DSP | `nulltest/model.py` | parametryzowana przestrzeń hipotez (topologia, detektor, link, formuła współczynnika, hold, feedback, lookahead) |
| Dopasowanie | `nulltest/fit.py` | krzywa statyczna, least squares, siatka wariantów, ślepa walidacja |
| ReferenceHarness | `harness/reference_render.py` | render fixture'ów przez wtyczkę (pedalboard, Mac) |

## Szybki start
```bash
pip install -e ".[dev]"
pytest -q
python -m nulltest fixtures out/fixtures_48000 --fs 48000
python harness/reference_render.py --plugin <ścieżka.vst3> --fixtures out/fixtures_48000 --out out/ref_48000 --dump-only
python -m nulltest render params.json out/fixtures_48000 out/model_48000
python -m nulltest compare out/ref_48000 out/model_48000 out/fixtures_48000 --report out/null.md
```

## Poziomy zgodności
- **S0** bit-perfect (0 różnych próbek), **S1** max błąd ≤ 1e-6, **S2** reszta.
- Null GR: błąd krzywej redukcji w dB próbka po próbce (odsetek ≤0.01 dB i ≤0.1 dB).
Nie deklarujemy S0 bez potwierdzenia w teście. Wartości domyślne w `model.py` nie są odzyskane.

Stan prac: `STATUS.md`.
