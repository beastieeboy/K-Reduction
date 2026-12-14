# Stan prac

## Etap 1 — szkielet (14.12.2026) ✅
- FixtureGenerator, NullComparator (audio + gain reduction), model DSP (numba), dopasowanie, harness pedalboard, CLI, CI.
- Testy: deterministyczność fixture'ów, S0/S1/S2, latencja, niezależność od bloku (1…2048), null GR, odzyskanie ukrytych parametrów z syntetycznej referencji ze ślepą walidacją.

## Etap 2 — pomiary referencji (Mac Grzegorza) ⏳
Potrzebne: ścieżka pliku wtyczki. Kroki: venv z pedalboard → `--dump-only` → render fixture'ów przy 44.1/48/96 kHz i blokach 1/7/512/2048 → wyniki do `out/` (poza repo) + podsumowanie do `docs/`.

## Etap 3 — dopasowanie i raport (sekcja 8) ⏳
## Etap 4 — port 1:1 do C++/JUCE i null C++ vs model Python ⏳

## Uwagi
- pedalboard przetwarza wewnętrznie w float32: S0 względem referencji może być nieosiągalne przez sam host.
- Tabela „stan dowodów” w specyfikacji pochodzi z wstępnej analizy (ChatGPT) i jest traktowana jako hipoteza.
