"""Ślepa walidacja nulltest.jst_model vs renderów JST (etap 3) -> etap3_null.md"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nulltest.jst_model import JSTParams, render
from nulltest.compare import compare, gain_reduction_db, compare_gr
from harness.jst_fit import CFG, pair, B

def env_gr(x, y, w=48):
    def srms(v):
        c = np.cumsum(np.r_[np.zeros((1, v.shape[1])), v ** 2], 0); return np.sqrt(np.maximum((c[w:] - c[:-w]) / w, 1e-30))
    return 20 * np.log10(srms(y) / srms(x))

def evaluate(p, cfgs, fixtures, block=0):
    rows = []
    for c in cfgs:
        for n in fixtures:
            x, y = pair(c, n)
            m = render(p.with_(**CFG[c]), x, block)
            nr = compare(y, m, name=n, latency=0)
            gref = gain_reduction_db(x, y, floor_dBFS=-60); gmod = gain_reduction_db(x, m, floor_dBFS=-60)
            grs = compare_gr(gref, gmod, name=n, tol_dB=0.1)
            act = np.sqrt(np.mean(x ** 2, 0)) > 1e-6
            e_env = np.abs(env_gr(x, y) - env_gr(x, m))
            for i, ch in enumerate(nr.channels):
                rows.append(dict(konfig=c, fixture=n, kanal=ch.channel, max_abs=ch.max_abs_error, rms=ch.rms_error,
                                 null_dBFS=ch.null_depth_dBFS, rel_dB=ch.relative_error_dB, poziom=nr.level,
                                 gr_max=grs[i].max_abs_error_dB, gr_rms=grs[i].rms_error_dB, gr_01=grs[i].within_0_1dB,
                                 env_max=float(np.nanmax(e_env[:, i])) if act[i] else 0.0,
                                 env_rms=float(np.sqrt(np.nanmean(e_env[:, i] ** 2))) if act[i] else 0.0, aktywny=bool(act[i])))
    return rows

def table(rows):
    f = lambda v, d=2: "0 (dokł.)" if v is None else f"{v:.{d}f}"
    out = ["| konfig | fixture | kanał | max_abs | RMS | null [dBFS] | rel [dB] | poziom | GR max [dB] | GR RMS [dB] | GR ≤0,1 dB | obw. 1 ms max/RMS [dB] |",
           "|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|"]
    for r in rows:
        out.append(f"| {r['konfig']} | {r['fixture']} | {r['kanal']} | {r['max_abs']:.2e} | {r['rms']:.2e} | {f(r['null_dBFS'])} | {f(r['rel_dB'])} | {r['poziom']} | "
                   f"{r['gr_max']:.2f} | {r['gr_rms']:.3f} | {100*r['gr_01']:.1f}% | {r['env_max']:.2f} / {r['env_rms']:.3f} |")
    return "\n".join(out)

def summary(rows):
    rel = np.array([r["rel_dB"] for r in rows if r["aktywny"] and r["rel_dB"] is not None])
    env = np.array([r["env_rms"] for r in rows if r["aktywny"]])
    g01 = np.array([r["gr_01"] for r in rows if r["aktywny"]])
    return dict(n=len(rel), rel_mean=float(rel.mean()), rel_median=float(np.median(rel)), rel_worst=float(rel.max()),
                env_rms_mean=float(env.mean()), env_rms_worst=float(env.max()), gr01_mean=float(g01.mean()))
