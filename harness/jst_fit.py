"""Dopasowanie nulltest.jst_model do renderów JST GainReduction (etap 3). Uruchamiać w venv arm64.
Dane: ~/K_REDUCTION_BADANIE/out/ref3/<konfig>/*.wav, wejścia out/fixtures_48000."""
from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nulltest.jst_model import JSTParams, render

B = Path.home() / "K_REDUCTION_BADANIE"
FX = B / "out/fixtures_48000"; REF = B / "out/ref3"
CFG = {"default": {}, "gain_0": {"gain_db": 0.0}, "gain_36": {"gain_db": 36.0}, "body_-10": {"body_db": -10.0},
       "slay_0": {"slay": 0.0}, "slay_10": {"slay": 10.0}, "slay_25": {"slay": 25.0}, "gain_12": {"gain_db": 12.0},
       "body_0": {"body_db": 0.0}, "slay_50": {"slay": 50.0}, "mix_50": {"mix": 50.0},
       "g0_b0": {"gain_db": 0.0, "body_db": 0.0}, "s0_b0": {"slay": 0.0, "body_db": 0.0}, "s0_b0_g36": {"slay": 0.0, "body_db": 0.0, "gain_db": 36.0}}
_cache = {}
def load(path):
    if path not in _cache:
        _cache[path] = sf.read(path, dtype="float64", always_2d=True)[0]
    return _cache[path]
def pair(cfg, name):
    return load(FX / f"{name}.wav"), load(REF / cfg / f"{name}.wav")

def residual(vec, names, base, items, stride, wt_db=False):
    p = base.with_(**dict(zip(names, map(float, vec))))
    res = []
    for cfg, name in items:
        x, y = pair(cfg, name)
        m = render(p.with_(**CFG[cfg]), x)
        r = (m - y)[::stride]
        # waga: normalizacja do RMS referencji, żeby ciche fixture'y się liczyły
        sc = np.sqrt(np.mean(y ** 2)) + 1e-9
        res.append((r / sc).ravel())
    return np.concatenate(res)

def run(base, names, items, bounds, stride=8, nfev=150):
    x0 = np.array([getattr(base, n) for n in names], float)
    lo = np.array([bounds[n][0] for n in names]); hi = np.array([bounds[n][1] for n in names])
    t = time.time()
    r = least_squares(residual, np.clip(x0, lo, hi), bounds=(lo, hi), args=(names, base, items, stride),
                      max_nfev=nfev, x_scale="jac", diff_step=1e-4)
    p = base.with_(**dict(zip(names, map(float, r.x))))
    rms = float(np.sqrt(np.mean(r.fun ** 2)))
    print(f"  fit {names} -> rms_rel={rms:.3e} ({20*np.log10(rms+1e-30):.1f} dB) {time.time()-t:.0f}s")
    return p, rms

BOUNDS = {"rmax_db": (20, 40), "tu_db": (-6, 6), "r_per_pct": (0.1, 3), "k_const": (0.5, 2), "knee_db": (0.1, 30), "cap_w": (0.1, 15),
          "attack_ms": (0.01, 5), "hold_ms": (0, 40), "release_ms": (1, 300), "shelf_fc": (50, 2000),
          "sat_c": (0.3, 3), "sat_n": (0.5, 12), "sc_db": (-30, 0), "sc_fc": (10, 2000), "sat2_c": (0.8, 1.5), "sat2_n": (2, 60), "sc_pole": (0.95, 0.9999), "sc_zero": (0.95, 0.9999)}
STATIC = [f.stem for f in FX.glob("03b_static_*.wav")] + [f.stem for f in FX.glob("03_sine_*.wav")]

if __name__ == "__main__":
    log = {}
    out = B / "out/etap3"; out.mkdir(parents=True, exist_ok=True)
    # A. saturator (slay 0, body 0: brak dynamiki i półki) -- kandydaci
    print("A. saturator (alg -> alg2)")
    itemsA = [("s0_b0", n) for n in STATIC] + [("s0_b0_g36", n) for n in STATIC if "static" in n or "1000Hz" in n]
    p, rms = run(JSTParams(sat="alg", sat_c=1.25, sat_n=2.16, sat2_c=1.02, sat2_n=17.0, slay=0.0, body_db=0.0),
                 ["rmax_db", "sat_c", "sat_n", "sat2_c", "sat2_n"], itemsA, BOUNDS, stride=4)
    log["A"] = rms
    p = p.with_(slay=100.0, body_db=-3.5)
    # B. półka body (slay 0 -> brak dynamiki)
    print("B. półka body")
    itemsB = [("slay_0", n) for n in ["04_sweep_log", "05_pink", "01_impulse_1s"] + STATIC[:6]] + \
             [("body_-10", n) for n in STATIC if "static" in n and int(n.split("_")[-1][:-2]) <= -50]
    bestB = None
    for sh in ["blt", "sym"]:
        q, rms = run(p.with_(shelf=sh), ["shelf_fc"], itemsB, BOUNDS, stride=8)
        log[f"B_{sh}"] = rms
        if bestB is None or rms < bestB[1]:
            bestB = (q, rms)
    p = bestB[0]
    print(" półka:", p.shelf, p.shelf_fc)
    # C. dynamika (gain 0, body 0), link i hold z siatki
    print("C. dynamika")
    itemsC = [("g0_b0", n) for n in ["06_level_steps", "06b_level_steps_noise", "07_burst_1ms", "07_burst_20ms",
                                     "01_impulse_1s", "05_white", "05_pink", "04_sweep_log", "08_stereo_L_only", "08_stereo_uncorrelated"]]
    bestC = None
    for link in ["max", "independent"]:
        for h in [11.5, 11.75, 12.0]:
            q, rms = run(p.with_(link=link, hold_ms=h, attack_ms=0.17, release_ms=31.0, sc_db=-5.9, sc_fc=172.0, tu_db=1.6, knee_db=9.8, k_const=1.13, cap_w=3.0, r_per_pct=0.696),
                         ["tu_db", "cap_w", "attack_ms", "release_ms", "sc_db", "sc_fc"], itemsC, BOUNDS, stride=6, nfev=60)
            log[f"C_{link}_{h}"] = rms
            if bestC is None or rms < bestC[1]:
                bestC = (q, rms)
        if link == "max" and bestC[1] > 0.5:
            pass
    p = bestC[0]
    json.dump(p.to_dict(), open(out / "params_po_C.json", "w"), indent=1)
    print(" link:", p.link, "hold:", p.hold_ms)
    # D. slay (mapowanie R(slay), k(slay), knee)
    print("D. slay")
    itemsD = [(c, n) for c in ["slay_10", "slay_25", "default", "gain_0"] for n in ["06_level_steps", "06b_level_steps_noise"] + [s for s in STATIC if "static" in s]]
    p, rms = run(p, ["r_per_pct", "k_const", "knee_db", "cap_w", "tu_db"], itemsD, BOUNDS, stride=8)
    log["D"] = rms
    # E. łącznie na zbiorze trenującym (ciągłe parametry, struktura zamrożona)
    print("E. łącznie")
    TRAIN = ["default", "gain_0", "gain_36", "body_-10", "slay_0", "slay_10", "slay_25"]
    TRF = ["06_level_steps", "06b_level_steps_noise", "07_burst_1ms", "07_burst_20ms", "01_impulse_1s",
           "04_sweep_log", "05_white", "02_dc_step"] + [s for s in STATIC if "1000Hz" in s or "static" in s][::2]
    names = ["rmax_db", "tu_db", "r_per_pct", "k_const", "knee_db", "cap_w", "attack_ms", "release_ms", "shelf_fc", "sc_db", "sc_fc",
             "sat_c", "sat_n", "sat2_c", "sat2_n"]
    p, rms = run(p, names, [(c, n) for c in TRAIN for n in TRF], BOUNDS, stride=16, nfev=120)
    log["E"] = rms
    json.dump({"params": p.to_dict(), "log": log}, open(out / "fit_params.json", "w"), indent=1)
    print(json.dumps(p.to_dict(), indent=1))
