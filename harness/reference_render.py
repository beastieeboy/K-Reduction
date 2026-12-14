"""ReferenceHarness: render fixture'ów przez referencyjną wtyczkę (uruchamiać na Macu).

Użycie (venv z pedalboard, numpy, soundfile):
  python harness/reference_render.py --plugin "/Library/Audio/Plug-Ins/VST3/X.vst3" \
      --fixtures out/fixtures_48000 --out out/ref_48000 --params params.json --block 512

- świeża instancja wtyczki na każdy fixture (jednakowy stan startowy),
- parametry ustawiane z pliku JSON (wartości z dumpu), zapisywane z powrotem po ustawieniu,
- render offline w blokach o stałej wielkości (reset=False między blokami),
- wyjście: WAV float64 + render_log.json (latencja zgłoszona przez wtyczkę, parametry, wersje).
UWAGA: pedalboard przetwarza wewnętrznie float32 -> wpływa na osiągalność S0; opisać w raporcie.
"""
from __future__ import annotations

import argparse
import json
import platform
from pathlib import Path

import numpy as np
import soundfile as sf


def dump_params(plugin) -> dict:
    out = {}
    for name, p in plugin.parameters.items():
        d = {"value": getattr(plugin, name)}
        for attr in ("min_value", "max_value", "units", "valid_values", "label"):
            if hasattr(p, attr):
                v = getattr(p, attr)
                d[attr] = v if isinstance(v, (int, float, str, list, type(None))) else str(v)
        out[name] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plugin", required=True)
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--params", help="JSON {nazwa_parametru: wartość}")
    ap.add_argument("--block", type=int, default=512)
    ap.add_argument("--only", nargs="*", help="nazwy fixture'ów (domyślnie wszystkie)")
    ap.add_argument("--dump-only", action="store_true", help="tylko zrzut parametrów")
    a = ap.parse_args()

    import pedalboard
    from pedalboard import load_plugin

    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    probe = load_plugin(a.plugin)
    (out / "params_default.json").write_text(json.dumps(dump_params(probe), indent=2, default=str))
    if a.dump_only:
        print(f"Zapisano {out/'params_default.json'}")
        return
    settings = json.loads(Path(a.params).read_text()) if a.params else {}
    manifest = json.loads((Path(a.fixtures) / "manifest.json").read_text())
    fs = manifest["fs"]
    log = {"plugin": a.plugin, "fs": fs, "block": a.block, "settings": settings,
           "pedalboard": pedalboard.__version__, "platform": platform.platform(), "renders": []}
    for fx in manifest["fixtures"]:
        if a.only and fx["name"] not in a.only:
            continue
        x, sr = sf.read(Path(a.fixtures) / fx["file"], dtype="float64", always_2d=True)
        assert sr == fs
        plug = load_plugin(a.plugin)
        for k, v in settings.items():
            setattr(plug, k, v)
        plug.reset()
        y = np.zeros_like(x)
        xt = x.T.copy()
        for s in range(0, x.shape[0], a.block):
            e = min(s + a.block, x.shape[0])
            y[s:e] = plug.process(xt[:, s:e], fs, buffer_size=a.block, reset=False).T
        sf.write(out / fx["file"], y, fs, subtype="DOUBLE")
        log["renders"].append({"name": fx["name"], "file": fx["file"],
                               "reported_latency": int(getattr(plug, "reported_latency_samples", 0) or 0),
                               "params_after": {k: getattr(plug, k) for k in settings}})
        print(fx["name"])
    (out / "render_log.json").write_text(json.dumps(log, indent=2, default=str))


if __name__ == "__main__":
    main()
