"""NullComparator: metryki z sekcji 2 specyfikacji.

Zasady: opóźnienie wyznaczane pomiarem i wyrównywane w całkowitych próbkach;
żadnego dopasowania gainu ani EQ. Klasyfikacja S0/S1/S2 jest jawna.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

S1_MAX_ABS = 1e-6     # próg S1 ("numerycznie bliski"): ~ -120 dBFS peak różnicy
EPS_REL = 1e-20


@dataclass
class ChannelResult:
    channel: str
    max_abs_error: float
    rms_error: float
    null_depth_dBFS: float | None       # None => dokładne zero
    relative_error_dB: float | None
    identical_samples: int
    different_samples: int
    first_divergence: int | None        # indeks pierwszej różnej próbki (po wyrównaniu)


@dataclass
class NullResult:
    name: str
    latency_samples: int
    compared_samples: int
    level: str                          # S0 / S1 / S2
    channels: list[ChannelResult]

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def measure_latency(reference: np.ndarray, candidate: np.ndarray, max_lag: int = 48000) -> int:
    """Opóźnienie candidate względem reference [próbki, całkowite], z korelacji wzajemnej.

    Dodatnie => candidate jest późniejszy. Liczone na sumie kanałów.
    """
    r = np.asarray(reference, dtype=np.float64)
    c = np.asarray(candidate, dtype=np.float64)
    if r.ndim == 2:
        r = r.sum(axis=1)
    if c.ndim == 2:
        c = c.sum(axis=1)
    n = int(2 ** np.ceil(np.log2(r.size + c.size)))
    xc = np.fft.irfft(np.fft.rfft(c, n) * np.conj(np.fft.rfft(r, n)), n)
    lags = np.concatenate([xc[: max_lag + 1], xc[-max_lag:]])
    idx = np.concatenate([np.arange(max_lag + 1), np.arange(-max_lag, 0)])
    if not np.any(lags):
        return 0
    return int(idx[np.argmax(np.abs(lags))])


def align(reference: np.ndarray, candidate: np.ndarray, latency: int) -> tuple[np.ndarray, np.ndarray]:
    if latency > 0:
        candidate = candidate[latency:]
    elif latency < 0:
        reference = reference[-latency:]
    n = min(reference.shape[0], candidate.shape[0])
    return reference[:n], candidate[:n]


def _channel(name: str, r: np.ndarray, c: np.ndarray) -> ChannelResult:
    null = r - c
    diff = r.view(np.uint64) != c.view(np.uint64)      # bitowo (rozróżnia -0.0/+0.0 i NaN)
    nd = int(diff.sum())
    max_abs = float(np.max(np.abs(null))) if null.size else 0.0
    rms = float(np.sqrt(np.mean(null ** 2))) if null.size else 0.0
    rms_ref = float(np.sqrt(np.mean(r ** 2))) if r.size else 0.0
    depth = None if rms == 0.0 else 20 * np.log10(rms)
    rel = None if rms == 0.0 else 20 * np.log10(rms / max(rms_ref, EPS_REL))
    first = int(np.argmax(diff)) if nd else None
    return ChannelResult(name, max_abs, rms, depth, rel, int(null.size - nd), nd, first)


def compare(reference: np.ndarray, candidate: np.ndarray, name: str = "",
            latency: int | None = None, max_lag: int = 48000) -> NullResult:
    r = np.ascontiguousarray(reference, dtype=np.float64)
    c = np.ascontiguousarray(candidate, dtype=np.float64)
    if r.ndim == 1:
        r = r[:, None]
    if c.ndim == 1:
        c = c[:, None]
    if r.shape[1] != c.shape[1]:
        raise ValueError(f"Różna liczba kanałów: {r.shape[1]} vs {c.shape[1]}")
    if latency is None:
        latency = measure_latency(r, c, max_lag)
    r, c = align(r, c, latency)
    names = ["L", "R"] if r.shape[1] == 2 else [f"ch{i}" for i in range(r.shape[1])]
    chans = [_channel(names[i], np.ascontiguousarray(r[:, i]), np.ascontiguousarray(c[:, i]))
             for i in range(r.shape[1])]
    if all(ch.different_samples == 0 for ch in chans):
        level = "S0"
    elif all(ch.max_abs_error <= S1_MAX_ABS for ch in chans):
        level = "S1"
    else:
        level = "S2"
    return NullResult(name, int(latency), int(r.shape[0]), level, chans)


def format_table(results: list[NullResult]) -> str:
    """Tabela null w Markdown (sekcja 8 pkt 7)."""
    rows = ["| Test | Lat. [smp] | Kanał | max_abs | RMS | null [dBFS] | rel [dB] | identyczne | różne | 1. różnica | Poziom |",
            "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    f = lambda v: "dokładnie 0" if v is None else f"{v:.2f}"
    for res in results:
        for ch in res.channels:
            rows.append(f"| {res.name} | {res.latency_samples} | {ch.channel} | {ch.max_abs_error:.3e} | "
                        f"{ch.rms_error:.3e} | {f(ch.null_depth_dBFS)} | {f(ch.relative_error_dB)} | "
                        f"{ch.identical_samples} | {ch.different_samples} | "
                        f"{'-' if ch.first_divergence is None else ch.first_divergence} | {res.level} |")
    return "\n".join(rows)


# --- Null na krzywej gain reduction (prośba Grzegorza 14.12.2026) -------------------
# Dla procesora czysto mnożącego (y[n] = x[n-L] * g[n]) GR da się odczytać z każdej
# próbki, gdzie wejście nie jest zerem. Porównujemy GR referencji z GR modelu w dB.

@dataclass
class GRResult:
    name: str
    channel: str
    measured_samples: int           # próbki z |x| powyżej progu (gdzie GR jest mierzalny)
    max_abs_error_dB: float
    rms_error_dB: float
    within_0_01dB: float            # odsetek próbek z błędem <= 0.01 dB
    within_0_1dB: float
    first_divergence: int | None    # pierwsza próbka z błędem > tol_dB
    identical_samples: int          # GR bitowo równy (sensowne tylko dla modelu vs modelu)


def gain_reduction_db(x: np.ndarray, y: np.ndarray, latency: int = 0,
                      floor_dBFS: float = -100.0) -> np.ndarray:
    """GR[n] = 20*log10(|y[n]| / |x[n-latency]|); NaN tam, gdzie |x| < floor (niemierzalne)."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if x.ndim == 1:
        x = x[:, None]
    if y.ndim == 1:
        y = y[:, None]
    if latency > 0:
        x = np.concatenate([np.zeros((latency, x.shape[1])), x])[: y.shape[0]]
    n = min(x.shape[0], y.shape[0])
    x, y = np.abs(x[:n]), np.abs(y[:n])
    floor = 10.0 ** (floor_dBFS / 20.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        gr = 20.0 * np.log10(y / x)
    gr[x < floor] = np.nan
    gr[(x >= floor) & (y == 0)] = -np.inf
    return gr


def compare_gr(gr_ref: np.ndarray, gr_model: np.ndarray, name: str = "",
               tol_dB: float = 0.01) -> list[GRResult]:
    gr_ref = np.atleast_2d(np.asarray(gr_ref, dtype=np.float64).T).T
    gr_model = np.atleast_2d(np.asarray(gr_model, dtype=np.float64).T).T
    n = min(gr_ref.shape[0], gr_model.shape[0])
    names = ["L", "R"] if gr_ref.shape[1] == 2 else [f"ch{i}" for i in range(gr_ref.shape[1])]
    out = []
    for c in range(gr_ref.shape[1]):
        r, m = gr_ref[:n, c], gr_model[:n, c]
        valid = ~np.isnan(r) & ~np.isnan(m)
        both_inf = np.isneginf(r) & np.isneginf(m)
        err = np.where(both_inf, 0.0, np.abs(r - m))
        err = np.where(valid, err, np.nan)
        e = err[valid]
        e = np.where(np.isfinite(e), e, 1e9)
        bad = valid & (np.nan_to_num(err, nan=0.0, posinf=1e9) > tol_dB)
        out.append(GRResult(
            name, names[c], int(valid.sum()),
            float(e.max()) if e.size else 0.0,
            float(np.sqrt(np.mean(e ** 2))) if e.size else 0.0,
            float(np.mean(e <= 0.01)) if e.size else 1.0,
            float(np.mean(e <= 0.1)) if e.size else 1.0,
            int(np.argmax(bad)) if bad.any() else None,
            int(np.sum(valid & (r.view(np.uint64) == m.view(np.uint64)))),
        ))
    return out


def format_gr_table(results: list[GRResult]) -> str:
    rows = ["| Test | Kanał | mierzalne próbki | max błąd [dB] | RMS błąd [dB] | ≤0.01 dB | ≤0.1 dB | 1. rozjazd |",
            "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in results:
        rows.append(f"| {r.name} | {r.channel} | {r.measured_samples} | {r.max_abs_error_dB:.4f} | "
                    f"{r.rms_error_dB:.4f} | {100*r.within_0_01dB:.1f}% | {100*r.within_0_1dB:.1f}% | "
                    f"{'-' if r.first_divergence is None else r.first_divergence} |")
    return "\n".join(rows)
