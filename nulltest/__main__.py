"""CLI:  python -m nulltest fixtures OUT [--fs 48000 --seed N]
        python -m nulltest render PARAMS.json FIXTURES_DIR OUT [--block 512]
        python -m nulltest compare REF_DIR CAND_DIR FIXTURES_DIR [--latency N] [--report out.md]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from .compare import compare, compare_gr, format_gr_table, format_table, gain_reduction_db
from .fixtures import DEFAULT_SEED, FixtureGenerator
from .model import Params, render


def main():
    ap = argparse.ArgumentParser(prog="nulltest")
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fixtures"); f.add_argument("out"); f.add_argument("--fs", type=int, default=48000)
    f.add_argument("--seed", type=int, default=DEFAULT_SEED)
    r = sp.add_parser("render"); r.add_argument("params"); r.add_argument("fixtures"); r.add_argument("out")
    r.add_argument("--block", type=int, default=512)
    c = sp.add_parser("compare"); c.add_argument("ref"); c.add_argument("cand"); c.add_argument("fixtures")
    c.add_argument("--latency", type=int); c.add_argument("--report")
    a = ap.parse_args()

    if a.cmd == "fixtures":
        m = FixtureGenerator(a.fs, a.seed).write(a.out)
        print(f"{len(m['fixtures'])} fixture'ów -> {a.out}")
    elif a.cmd == "render":
        p = Params.from_dict(json.loads(Path(a.params).read_text()))
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        for fx in json.loads((Path(a.fixtures) / "manifest.json").read_text())["fixtures"]:
            x, fs = sf.read(Path(a.fixtures) / fx["file"], dtype="float64", always_2d=True)
            sf.write(out / fx["file"], render(p.with_(fs=float(fs)), x, a.block), fs, subtype="DOUBLE")
    elif a.cmd == "compare":
        man = json.loads((Path(a.fixtures) / "manifest.json").read_text())
        res, grs = [], []
        for fx in man["fixtures"]:
            rp, cp = Path(a.ref) / fx["file"], Path(a.cand) / fx["file"]
            if not (rp.exists() and cp.exists()):
                continue
            x, _ = sf.read(Path(a.fixtures) / fx["file"], dtype="float64", always_2d=True)
            yr, _ = sf.read(rp, dtype="float64", always_2d=True)
            yc, _ = sf.read(cp, dtype="float64", always_2d=True)
            nr = compare(yr, yc, fx["name"], latency=a.latency)
            res.append(nr)
            lat_ref = a.latency if a.latency is not None else 0
            grs += compare_gr(gain_reduction_db(x, yr, lat_ref), gain_reduction_db(x, yc, lat_ref), fx["name"])
        txt = "## Null audio\n\n" + format_table(res) + "\n\n## Null gain reduction\n\n" + format_gr_table(grs) + "\n"
        print(txt)
        if a.report:
            Path(a.report).write_text(txt)


if __name__ == "__main__":
    main()
