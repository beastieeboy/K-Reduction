"""FixtureGenerator: deterministyczne wektory testowe z sekcji 4 specyfikacji.

Każdy wektor to float64, kształt (N, 2). Ten sam seed i Fs => identyczne bajty
(sprawdzane przez sha256 w manifeście). Bez normalizacji, resamplingu, ditheru.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

DEFAULT_SEED = 20261214


def db2lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


@dataclass
class Fixture:
    name: str
    audio: np.ndarray          # (N, 2) float64
    group: str                 # nr wektora z sekcji 4
    meta: dict = field(default_factory=dict)

    def sha256(self) -> str:
        return hashlib.sha256(np.ascontiguousarray(self.audio, dtype="<f8").tobytes()).hexdigest()


def _st(x: np.ndarray) -> np.ndarray:
    return np.stack([x, x], axis=1)


def _pink(rng: np.random.Generator, n: int) -> np.ndarray:
    # Różowy szum przez kształtowanie widma 1/f (FFT), deterministyczny.
    w = rng.standard_normal(n)
    spec = np.fft.rfft(w)
    f = np.arange(spec.size, dtype=np.float64)
    f[0] = 1.0
    spec /= np.sqrt(f)
    spec[0] = 0.0
    p = np.fft.irfft(spec, n)
    return p / np.max(np.abs(p))


class FixtureGenerator:
    def __init__(self, fs: int = 48000, seed: int = DEFAULT_SEED):
        self.fs = int(fs)
        self.seed = int(seed)

    def _t(self, seconds: float) -> np.ndarray:
        return np.arange(int(round(seconds * self.fs)), dtype=np.float64) / self.fs

    def _n(self, seconds: float) -> int:
        return int(round(seconds * self.fs))

    def generate(self) -> list[Fixture]:
        fs = self.fs
        rng = np.random.default_rng(self.seed)
        out: list[Fixture] = []
        add = lambda name, x, g, **m: out.append(Fixture(name, np.asarray(x, dtype=np.float64), g, m))

        # 1. Cisza 10 s; impuls amplitudy 1 w 1. sekundzie
        add("01_silence_10s", np.zeros((self._n(10), 2)), "1")
        imp = np.zeros(self._n(3)); imp[fs] = 1.0
        add("01_impulse_1s", _st(imp), "1", impulse_index=fs)

        # 2. DC +0.1, -0.1, skok DC
        n2 = self._n(2)
        add("02_dc_pos", np.full((n2, 2), 0.1), "2")
        add("02_dc_neg", np.full((n2, 2), -0.1), "2")
        step = np.zeros(self._n(3)); step[fs:] = 0.1
        add("02_dc_step", _st(step), "2", step_index=fs)

        # 3. Sinusy 100 Hz / 1 kHz / 10 kHz, -60..-1 dBFS (2 s każdy)
        t = self._t(2)
        for f in (100, 1000, 10000):
            for lv in (-60, -48, -36, -24, -18, -12, -6, -1):
                add(f"03_sine_{f}Hz_{lv}dB", _st(db2lin(lv) * np.sin(2 * np.pi * f * t)), "3",
                    freq=f, level_db=lv)

        # 3b. Statyczna krzywa: 1 kHz, -100..0 dBFS co 5 dB (21 poziomów, sekcja P2)
        for lv in range(-100, 1, 5):
            add(f"03b_static_{lv:+d}dB", _st(db2lin(lv) * np.sin(2 * np.pi * 1000 * t)), "3b",
                freq=1000, level_db=lv)

        # 4. Wolny sweep log 20 Hz–20 kHz (20 s, -12 dBFS) oraz wieloton
        T = 20.0
        ts = self._t(T)
        k = np.log(20000 / 20)
        sweep = db2lin(-12) * np.sin(2 * np.pi * 20 * T / k * (np.exp(ts / T * k) - 1))
        add("04_sweep_log", _st(sweep), "4", f0=20, f1=20000, seconds=T, level_db=-12)
        tm = self._t(5)
        freqs = (63, 250, 1000, 4000, 12000)
        mt = sum(np.sin(2 * np.pi * f * tm + i) for i, f in enumerate(freqs)) / len(freqs)
        add("04_multitone", _st(db2lin(-6) * mt), "4", freqs=list(freqs))

        # 5. Biały i różowy szum (stały seed), -12 dBFS peak
        nn = self._n(10)
        add("05_white", _st(db2lin(-12) * rng.uniform(-1, 1, nn)), "5", seed=self.seed)
        add("05_pink", _st(db2lin(-12) * _pink(rng, nn)), "5", seed=self.seed)

        # 6. Skoki poziomu co 0.5 s: -48 -> -12 -> -36 -> -6 (x2), sinus 1 kHz
        steps = [-48, -12, -36, -6, -48, -12, -36, -6]
        seg = self._n(0.5)
        env = np.concatenate([np.full(seg, db2lin(s)) for s in steps])
        ts6 = np.arange(env.size) / fs
        add("06_level_steps", _st(env * np.sin(2 * np.pi * 1000 * ts6)), "6", steps_db=steps, seg=seg)
        # 6b. Skok szumu (lepszy do pomiaru obwiedni bez tętnień)
        noise = rng.standard_normal(env.size)
        add("06b_level_steps_noise", _st(env * noise * 0.25), "6", steps_db=steps, seg=seg)

        # 7. Transjenty 1/5/20 ms (burst 1 kHz, 0 dBFS... -6 dBFS) na ciszy
        for ms in (1, 5, 20):
            x = np.zeros(self._n(2))
            L = self._n(ms / 1000)
            x[fs // 2: fs // 2 + L] = db2lin(-6) * np.sin(2 * np.pi * 1000 * np.arange(L) / fs)
            add(f"07_burst_{ms}ms", _st(x), "7", width_ms=ms, start=fs // 2)

        # 8. Stereo
        s8 = db2lin(-12) * np.sin(2 * np.pi * 1000 * self._t(3))
        add("08_stereo_L=R", np.stack([s8, s8], 1), "8")
        add("08_stereo_L=-R", np.stack([s8, -s8], 1), "8")
        add("08_stereo_L_only", np.stack([s8, np.zeros_like(s8)], 1), "8")
        a = db2lin(-12) * rng.uniform(-1, 1, s8.size)
        b = db2lin(-12) * rng.uniform(-1, 1, s8.size)
        add("08_stereo_uncorrelated", np.stack([a, b], 1), "8")

        # 9/10 (automatyka, reset, zmiana Fs/bufora) wymagają harmonogramu w harnessie;
        # sygnał nośny: szum -24 dBFS 6 s.
        add("09_automation_carrier", _st(db2lin(-24) * rng.standard_normal(self._n(6)) * 0.5), "9")
        return out

    def write(self, outdir: str | Path) -> dict:
        import soundfile as sf
        outdir = Path(outdir)
        outdir.mkdir(parents=True, exist_ok=True)
        manifest = {"fs": self.fs, "seed": self.seed, "format": "WAV float64", "fixtures": []}
        for fx in self.generate():
            p = outdir / f"{fx.name}.wav"
            sf.write(p, fx.audio, self.fs, subtype="DOUBLE")
            manifest["fixtures"].append({"name": fx.name, "file": p.name, "group": fx.group,
                                         "samples": int(fx.audio.shape[0]), "sha256": fx.sha256(),
                                         "meta": fx.meta})
        (outdir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        return manifest
