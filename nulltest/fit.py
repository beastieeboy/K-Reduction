"""Dopasowanie modelu do pomiarów referencji (sekcja 5) ze ślepą walidacją.

1. measure_*: estymaty bezpośrednio z pomiaru (latencja, krzywa statyczna).
2. fit(): least squares na torze trenującym; dyskretne warianty (topologia, detektor,
   link, formuła współczynnika) przeszukiwane siatką.
3. validate(): metryki null na fixture'ach, których dopasowanie NIE widziało.
Żadnego końcowego matching EQ ani gainu (sekcja 5 pkt 6).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares

from .compare import NullResult, compare, measure_latency
from .model import Params, render


@dataclass
class Pair:
    name: str
    x: np.ndarray       # wejście (N,2)
    y: np.ndarray       # wyjście referencji (N,2), JUŻ wyrównane o latencję
    meta: dict | None = None


def measure_static_curve(pairs: list[Pair], tail_s: float = 0.5, fs: float = 48000.0) -> list[dict]:
    """Tabela in_dBFS, gain_dB, out_dBFS w stanie ustalonym (końcówka sygnału)."""
    rows = []
    t = int(tail_s * fs)
    for p in pairs:
        xi, yo = p.x[-t:, 0], p.y[-t:, 0]
        rin = np.sqrt(np.mean(xi ** 2)); rout = np.sqrt(np.mean(yo ** 2))
        lv = (p.meta or {}).get("level_db")
        g = 20 * np.log10(rout / rin) if rin > 0 and rout > 0 else float("-inf")
        rows.append({"name": p.name, "in_dBFS_peak": lv, "gain_dB": float(g),
                     "out_dBFS_rms": float(20 * np.log10(rout)) if rout > 0 else float("-inf")})
    return rows


def measure_impulse_latency(x: np.ndarray, y: np.ndarray, max_lag: int = 48000) -> int:
    return measure_latency(x, y, max_lag)


CONTINUOUS = ("threshold_db", "ratio", "knee_db", "range_db", "makeup_db",
              "attack_ms", "hold_ms", "release_ms", "rms_ms", "sc_hpf_hz")
DEFAULT_BOUNDS = {"threshold_db": (-100, 0), "ratio": (1.0, 100.0), "knee_db": (0, 24),
                  "range_db": (0, 120), "makeup_db": (-24, 24), "attack_ms": (0.01, 200),
                  "hold_ms": (0, 500), "release_ms": (1, 5000), "rms_ms": (0.1, 300),
                  "sc_hpf_hz": (0, 1000)}


def _residual(vec, names, base: Params, pairs: list[Pair], stride: int):
    p = base.with_(**dict(zip(names, map(float, vec))))
    res = []
    for pr in pairs:
        out = render(p, pr.x)
        res.append((out - pr.y)[::stride].ravel())
    return np.concatenate(res)


@dataclass
class FitResult:
    params: Params
    train_rms: float
    variant: dict


def fit(base: Params, free: list[str], train: list[Pair], bounds: dict | None = None,
        grid: dict | None = None, stride: int = 4, max_nfev: int = 200) -> FitResult:
    """grid: np. {"topology": ["level","gain"], "coeff_formula": ["tau63","t10_90"]}."""
    bounds = {**DEFAULT_BOUNDS, **(bounds or {})}
    grid = grid or {}
    keys = list(grid)
    best: FitResult | None = None
    for combo in itertools.product(*(grid[k] for k in keys)) if keys else [()]:
        variant = dict(zip(keys, combo))
        b = base.with_(**variant)
        x0 = np.array([getattr(b, n) for n in free], dtype=float)
        lo = np.array([bounds[n][0] for n in free]); hi = np.array([bounds[n][1] for n in free])
        x0 = np.clip(x0, lo + 1e-9, hi - 1e-9)
        r = least_squares(_residual, x0, bounds=(lo, hi), args=(free, b, train, stride),
                          max_nfev=max_nfev, x_scale="jac")
        rms = float(np.sqrt(np.mean(r.fun ** 2)))
        cand = FitResult(b.with_(**dict(zip(free, map(float, r.x)))), rms, variant)
        if best is None or rms < best.train_rms:
            best = cand
    return best


def validate(params: Params, holdout: list[Pair], block_size: int = 0) -> list[NullResult]:
    return [compare(pr.y, render(params, pr.x, block_size), name=pr.name, latency=0)
            for pr in holdout]


def split(pairs: list[Pair], holdout_names: set[str]) -> tuple[list[Pair], list[Pair]]:
    tr = [p for p in pairs if p.name not in holdout_names]
    ho = [p for p in pairs if p.name in holdout_names]
    return tr, ho
