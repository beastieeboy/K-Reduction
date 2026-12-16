"""Raport etapu 3: ślepa walidacja -> ~/K_REDUCTION_BADANIE/etap3_null.md"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nulltest.jst_model import JSTParams
from harness.jst_validate import evaluate, table, summary
from harness.jst_fit import B

fit = json.load(open(B / "out/etap3/fit_params.json"))
p = JSTParams.from_dict(fit["params"])
VAL_CFG = ["gain_12", "body_0", "slay_50", "mix_50"]
VAL_FX = ["06_level_steps", "06b_level_steps_noise", "07_burst_5ms", "04_multitone", "05_pink", "04_sweep_log",
          "08_stereo_L=R", "08_stereo_L=-R", "08_stereo_L_only", "08_stereo_uncorrelated",
          "03_sine_100Hz_-12dB", "03_sine_100Hz_-24dB", "03_sine_10000Hz_-12dB", "03_sine_10000Hz_-24dB", "09_automation_carrier"]
TRAIN_CFG = ["default", "gain_0", "gain_36", "body_-10", "slay_0", "slay_10", "slay_25"]
UNSEEN_FX = ["07_burst_5ms", "04_multitone", "05_pink", "08_stereo_L=R", "08_stereo_L=-R", "08_stereo_uncorrelated",
             "03_sine_100Hz_-12dB", "03_sine_10000Hz_-12dB", "09_automation_carrier"]
r_val = evaluate(p, VAL_CFG, VAL_FX)
r_tr = evaluate(p, TRAIN_CFG, UNSEEN_FX)
r_blk = evaluate(p, ["default"], ["05_pink", "06_level_steps"], block=1) + evaluate(p, ["default"], ["05_pink", "06_level_steps"], block=2048)
sv, st = summary(r_val), summary(r_tr)
per_cfg = {c: summary([r for r in r_val if r["konfig"] == c]) for c in VAL_CFG}
json.dump({"walidacja": r_val, "trening_niewidziane": r_tr, "bloki": r_blk, "sv": sv, "st": st, "per_cfg": per_cfg},
          open(B / "out/etap3/walidacja.json", "w"), indent=1, default=float)
P = p.to_dict()
md = f"""# Etap 3: model JST GainReduction 2.0.14 i null (ślepa walidacja)

Model: `nulltest/jst_model.py` (gałąź `etap3-model`), float64, próbka po próbce, numba. Dopasowanie: `harness/jst_fit.py`, raport: `harness/jst_report.py`.
Referencja: renderowana przez pedalboard 0.9.26 pod Rosettą (wtyczka tylko x86_64), **pedalboard liczy wewnątrz w float32**, więc S0/S1 względem referencji są nieosiągalne z definicji; realny sufit to ok. -140 dB.
Referencje renderowane z **1 s ciszy przed sygnałem** (odcinane): wtyczka po załadowaniu wygładza parametry (τ ≈ 50 ms, od wartości startowych do ustawionych), co bez pre-rollu psuło pierwsze ~200 ms każdego pliku. Renders bez pre-rollu: `out/ref3_bez_prerollu`. Uwaga: etap 2/2b liczony był bez pre-rollu (dotyczy tylko pierwszych ~200 ms).
Bez końcowego EQ ani gainu dopasowanego do wyniku.

## Główne liczby

**Ślepa walidacja** (konfiguracje gain 12, body 0, slay 50, mix 50, nigdy nieużyte w dopasowaniu; {sv['n']} kanało-plików z sygnałem):
- relative_error_dB: średnio **{sv['rel_mean']:.1f} dB**, mediana {sv['rel_median']:.1f} dB, najgorszy **{sv['rel_worst']:.1f} dB**
- GR (obwiednia 1 ms, błąd RMS): średnio **{sv['env_rms_mean']:.3f} dB**, najgorszy {sv['env_rms_worst']:.3f} dB
- GR próbka po próbce: średnio {100*sv['gr01_mean']:.1f}% próbek z błędem ≤ 0,1 dB

Konfiguracje treningowe, ale fixture'y spoza dopasowania ({st['n']} kanało-plików): rel średnio {st['rel_mean']:.1f} dB, najgorszy {st['rel_worst']:.1f} dB, GR obwiednia RMS średnio {st['env_rms_mean']:.3f} dB.

| walidacja | rel średni [dB] | rel najgorszy [dB] | GR obw. RMS średni [dB] | GR ≤0,1 dB |
|---|---:|---:|---:|---:|
""" + "\n".join(f"| {c} | {v['rel_mean']:.1f} | {v['rel_worst']:.1f} | {v['env_rms_mean']:.3f} | {100*v['gr01_mean']:.1f}% |" for c, v in per_cfg.items()) + f"""

## Dopasowane parametry

| parametr | wartość | skąd |
|---|---:|---|
| detektor | peak, link `{P['link']}` | siatka max/mean/independent na 08_stereo_* (g0_b0) |
| sidechain: półka 1. rzędu | {P['sc_db']:.2f} dB przy DC, fc {P['sc_fc']:.1f} Hz | GR na sinusach 30 Hz–10 kHz przy body 0 (niezależna od body) |
| atak (τ, jednobiegunowy, tylko gdy \\|sc\\| ≥ env) | {P['attack_ms']:.4f} ms | 07_burst, 01_impulse (null -72 dB), 06 |
| hold (restart przy każdym szczycie ≥ env) | {P['hold_ms']:.2f} ms | siatka + trajektoria release 06_level_steps |
| release (env *= a, stała prędkość w dB) | τ {P['release_ms']:.2f} ms (≈ {8.686/P['release_ms']:.3f} dB/ms) | 06/06b |
| R_max (zakres podbicia „upward”) | {P['rmax_db']:.3f} dB | slay 0: stałe gain_db − R_max |
| próg slay 100 ≈ tu − R_max | {P['tu_db']-P['rmax_db']:.2f} dBFS szczyt | krzywa statyczna gain 0 |
| U = softcap_w2(softmin_w(R, k·(tu − L)), R_max) | w = {P['knee_db']:.3f} dB, w2 = {P['cap_w']:.3f} dB, k = {P['k_const']:.4f}, tu = {P['tu_db']:.3f} dB | krzywe statyczne slay 10/25/100, gain 0 (slay 50/75 ślepo) |
| R(slay) = a·slay (slay 0 → brak kompresji) | a = {P['r_per_pct']:.4f} dB/% | plateau małych sygnałów: slay 10 → +6,96, slay 25 → +17,40 dB |
| półka body (1. rzędu, {P['shelf']}) | DC = body_db, środek {P['shelf_fc']:.1f} Hz (biegun fc/√g, zero fc·√g) | slay 0 body -3,5 i body -10 (stały fc nie pasował: 390 vs 550 Hz) |
| saturator 1 | alg: c·u/(1+\\|u\\|^n)^(1/n), c = {P['sat_c']:.4f}, n = {P['sat_n']:.3f} | slay 0, body 0, gain 27 i 36 (tanh -39, cubic -33, sam alg -41 dB, alg→alg -59 dB) |
| saturator 2 (miękki clip ~0 dBFS) | alg: c = {P['sat2_c']:.4f}, n = {P['sat2_n']:.2f} | gain 36, slay 0 (wyjście dochodzi do 1,000) |
| mix | liniowy z suchym wejściem | mix 50 (walidacja), mix 0 = bypass bit w bit |

Kolejność: x → sidechain (półka) → |·| → obwiednia → gain [dB] = gain_db − R_max + U; audio: półka body(x) · 10^(gain/20) → saturator → mix z x.
Log dopasowania (RMS względny per etap): `out/etap3/fit.log`, `out/etap3/fit_params.json`.

Odstępstwo od briefu: do treningu dodałem slay 10 i 25, bo przy samych slay 0 i 100 mapowanie slay → (R, k) nie jest identyfikowalne. slay 50 został ślepy. 05_pink i 08_stereo_* były użyte w kroku C, ale tylko w konfiguracji g0_b0 (spoza walidacji).

## Niezależność od bloku (model)
""" + "\n".join(f"- {r['fixture']} {r['kanal']}: rel {r['rel_dB']:.1f} dB" for r in r_blk[::2]) + """
(Model jest bit w bit niezależny od wielkości bloku 1…2048; referencja renderowana blokiem 512.)

## Walidacja: pełna tabela (L/R osobno)
GR próbka po próbce liczone tam, gdzie |x| > -60 dBFS (blisko przejść przez zero błąd rośnie z definicji); „obw. 1 ms” = GR z RMS w oknie 1 ms.

""" + table(r_val) + """

## Konfiguracje treningowe, fixture'y spoza dopasowania

""" + table(r_tr) + "\n"
(B / "etap3_null.md").write_text(md)
print(json.dumps({"walidacja": sv, "trening_niewidziane": st, "per_cfg": per_cfg}, indent=1))
