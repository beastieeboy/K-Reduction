import os
"""Dopasowanie wyłącznie pod preset domyślny (gain 27, body -3.5, slay 100, mix 100).
Holdout (ślepa walidacja): 05_pink, 04_multitone, 08_stereo_uncorrelated, 03_sine_100Hz_-12dB, 06_level_steps."""
import json, sys, time
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nulltest.jst_model import JSTParams, render
from harness.jst_fit import pair, FX, B, BOUNDS

HOLD = {"05_pink", "04_multitone", "08_stereo_uncorrelated", "03_sine_100Hz_-12dB", "06_level_steps"}
ALL = sorted(f.stem for f in FX.glob("*.wav"))
TRAIN = [n for n in ALL if n not in HOLD and n != "01_silence_10s"]
f32 = lambda a: a.astype(np.float32).astype(np.float64)

def resid(vec, names, base, items, stride):
    p = base.with_(**dict(zip(names, map(float, vec))))
    out = []
    for n in items:
        x, y = pair("default", n)
        m = render(p, f32(x))
        sc = np.sqrt(np.mean(y ** 2)) + 1e-9
        out.append(((m - y) / sc)[::stride].ravel())
    return np.concatenate(out)

def fit(base, names, items, stride=8, nfev=150):
    x0 = np.array([getattr(base, n) for n in names], float)
    lo = np.array([BOUNDS[n][0] for n in names]); hi = np.array([BOUNDS[n][1] for n in names])
    t = time.time()
    r = least_squares(resid, np.clip(x0, lo, hi), bounds=(lo, hi), args=(names, base, items, stride),
                      max_nfev=nfev, x_scale="jac", diff_step=1e-5)
    p = base.with_(**dict(zip(names, map(float, r.x))))
    print(f"  fit -> {20*np.log10(np.sqrt(np.mean(r.fun**2))):.2f} dB ({time.time()-t:.0f}s)", flush=True)
    return p

if __name__ == "__main__":
    start = json.load(open(sys.argv[1]))
    start = start.get("params", start)
    p = JSTParams.from_dict(start).with_(gain_db=27.0, body_db=-3.5, slay=100.0, mix=100.0)
    for k, v in json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}").items():
        p = p.with_(**{k: v})
    names = (os.environ.get("FREE") or "rmax_db,tu_db,attack_ms,release_ms,sc_db,sc_fc,sat_c").split(",")
    best = None
    tag = sys.argv[4] if len(sys.argv) > 4 else "x"
    for h in [float(v) for v in (sys.argv[5].split(",") if len(sys.argv) > 5 else ["12.0"])]:
        for link in (os.environ.get("LINK") or "independent").split(","):
            q = fit(p.with_(hold_ms=h, link=link), names, TRAIN, stride=8, nfev=int(sys.argv[3]) if len(sys.argv) > 3 else 80)
            r = resid([], [], q, TRAIN, 8); e = 20*np.log10(np.sqrt(np.mean(r**2)))
            print(f" hold {h} link {link}: {e:.2f} dB", flush=True)
            if best is None or e < best[1]:
                best = (q, e)
            json.dump(best[0].to_dict(), open(B / f"out/etap3/params_default_{tag}.json", "w"), indent=1)
    print(json.dumps(best[0].to_dict(), indent=1))
