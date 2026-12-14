"""Parametryzowany model procesora dynamiki (przestrzeń hipotez do dopasowania).

UWAGA: żadna wartość domyślna w tym pliku NIE jest parametrem odzyskanym z referencji.
To neutralne punkty startowe dla dopasowania. Wartości potwierdzone pomiarem trafiają
do docs/parametry.md ze źródłem (nazwa pomiaru).

Tor (kolejność operacji jest jawna i ma być przeniesiona 1:1 do C++):
  1. odczyt L/R (float64)
  2. sidechain: opcjonalny HPF biquad (RBJ, DF1) na każdym kanale osobno
  3. detektor: |x| (peak) lub x^2 wygładzone jednobiegunowo (rms)
  4. link stereo: max / mean / sum_power / independent
  5. topologia "level": obwiednia (attack/hold/release) na poziomie -> gain computer
     topologia "gain":  gain computer na poziomie chwilowym -> obwiednia na redukcji [dB]
  6. gain computer: compressor (nad progiem) lub expander/gate (pod progiem), knee, range
  7. makeup, opcjonalny lookahead (opóźnienie toru audio), zapis L/R
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace

import numpy as np

try:
    from numba import njit
except ImportError:  # pragma: no cover
    def njit(*a, **k):
        if a and callable(a[0]):
            return a[0]
        return lambda f: f

DETECTORS = {"peak": 0, "rms": 1}
LINKS = {"independent": 0, "max": 1, "mean": 2, "sum_power": 3}
TOPOLOGIES = {"level": 0, "gain": 1}
MODES = {"compressor": 0, "expander": 1}
# alpha = exp(-k / (tau_s * fs)); k definiuje znaczenie "czasu" w UI
COEFF_K = {"tau63": 1.0, "t90": math.log(10.0), "t10_90": math.log(9.0), "t99": math.log(100.0)}


@dataclass
class Params:
    fs: float = 48000.0
    mode: str = "expander"
    topology: str = "level"
    detector: str = "peak"
    rms_ms: float = 10.0
    link: str = "max"
    sc_hpf_hz: float = 0.0          # 0 = wyłączony
    threshold_db: float = -40.0
    ratio: float = 2.0              # dla expandera: ratio > 1 = mocniejsze tłumienie pod progiem
    knee_db: float = 0.0
    range_db: float = 60.0          # maksymalna redukcja (dodatnia liczba dB)
    makeup_db: float = 0.0
    attack_ms: float = 1.0
    hold_ms: float = 0.0
    release_ms: float = 100.0
    coeff_formula: str = "tau63"
    attack_cmp_ge: bool = False     # attack przy cand >= state (True) czy cand > state
    lookahead_samples: int = 0
    feedback: bool = False          # detektor z wyjścia poprzedniej próbki

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Params":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    def with_(self, **kw) -> "Params":
        return replace(self, **kw)


def coeff(ms: float, fs: float, formula: str) -> float:
    if ms <= 0.0:
        return 0.0
    return math.exp(-COEFF_K[formula] / (ms * 1e-3 * fs))


def rbj_hpf(fc: float, fs: float, q: float = 1.0 / math.sqrt(2.0)) -> np.ndarray:
    """Współczynniki [b0,b1,b2,a1,a2] znormalizowane przez a0 (RBJ cookbook)."""
    if fc <= 0.0:
        return np.array([1.0, 0.0, 0.0, 0.0, 0.0])
    w0 = 2.0 * math.pi * fc / fs
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2.0 * q)
    a0 = 1.0 + alpha
    return np.array([(1.0 + cw) / 2.0 / a0, -(1.0 + cw) / a0, (1.0 + cw) / 2.0 / a0,
                     (-2.0 * cw) / a0, (1.0 - alpha) / a0])


@njit(cache=True)
def _gain_computer_db(lv_db, mode, thr, ratio, knee, rng):
    """Zwraca redukcję jako ujemną liczbę dB (0 = brak redukcji)."""
    if mode == 0:  # compressor
        over = lv_db - thr
        if knee > 0.0 and 2.0 * abs(over) <= knee:
            g = (1.0 / ratio - 1.0) * (over + knee / 2.0) ** 2 / (2.0 * knee)
        elif over > 0.0:
            g = (1.0 / ratio - 1.0) * over
        else:
            g = 0.0
    else:  # expander / gate (ratio duży => bramka)
        under = lv_db - thr
        if knee > 0.0 and 2.0 * abs(under) <= knee:
            g = (ratio - 1.0) * -((under - knee / 2.0) ** 2) / (2.0 * knee)
        elif under < 0.0:
            g = (ratio - 1.0) * under
        else:
            g = 0.0
    if g < -rng:
        g = -rng
    return g


@njit(cache=True)
def _process(x, out, trace, state, sc, mode, topo, det, link, thr, ratio, knee, rng,
             makeup_lin, a_att, a_rel, a_rms, hold_n, cmp_ge, feedback):
    """Pętla próbka po próbce. state = [env0, env1, hold0, hold1, rms0, rms1,
    sc z1/z2 x 2 kanały (x1,x2,y1,y2) * 2, last_out0, last_out1]."""
    n = x.shape[0]
    nch = x.shape[1]
    b0, b1, b2, a1, a2 = sc[0], sc[1], sc[2], sc[3], sc[4]
    lv = np.zeros(2)
    for i in range(n):
        # 2-3. sidechain + detektor
        for c in range(nch):
            s = state[12 + c] if feedback else x[i, c]
            base = 6 + 4 * c
            x1 = state[base]; x2 = state[base + 1]; y1 = state[base + 2]; y2 = state[base + 3]
            y = b0 * s + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            state[base + 1] = x1; state[base] = s; state[base + 3] = y1; state[base + 2] = y
            if det == 0:
                lv[c] = abs(y)
            else:
                state[4 + c] = a_rms * state[4 + c] + (1.0 - a_rms) * (y * y)
                lv[c] = state[4 + c]   # moc; pierwiastek po linku
        # 4. link
        if nch == 2 and link != 0:
            if link == 1:
                m = lv[0] if lv[0] > lv[1] else lv[1]
            elif link == 2:
                m = 0.5 * (lv[0] + lv[1])
            else:
                m = lv[0] * lv[0] + lv[1] * lv[1] if det == 0 else lv[0] + lv[1]
                if det == 0:
                    m = math.sqrt(m)
            lv[0] = m; lv[1] = m
        nd = 1 if (nch == 2 and link != 0) else nch
        g_lin = np.ones(2)
        for c in range(nd):
            v = lv[c]
            if det == 1:
                v = math.sqrt(v)
            if topo == 0:
                # 5a. obwiednia na poziomie liniowym
                e = state[c]
                att = v >= e if cmp_ge else v > e
                if att:
                    e = a_att * e + (1.0 - a_att) * v
                    state[2 + c] = hold_n
                elif state[2 + c] > 0:
                    state[2 + c] -= 1
                else:
                    e = a_rel * e + (1.0 - a_rel) * v
                state[c] = e
                ldb = 20.0 * math.log10(e) if e > 1e-30 else -600.0
                gdb = _gain_computer_db(ldb, mode, thr, ratio, knee, rng)
            else:
                # 5b. gain computer na chwilowym poziomie, obwiednia na redukcji [dB]
                ldb = 20.0 * math.log10(v) if v > 1e-30 else -600.0
                target = _gain_computer_db(ldb, mode, thr, ratio, knee, rng)
                e = state[c]
                # "attack" = redukcja rośnie (target bardziej ujemny)
                att = target <= e if cmp_ge else target < e
                if att:
                    e = a_att * e + (1.0 - a_att) * target
                    state[2 + c] = hold_n
                elif state[2 + c] > 0:
                    state[2 + c] -= 1
                else:
                    e = a_rel * e + (1.0 - a_rel) * target
                state[c] = e
                gdb = e
            g_lin[c] = 10.0 ** (gdb / 20.0)
            trace[i, c] = gdb
        if nd == 1 and nch == 2:
            g_lin[1] = g_lin[0]
            trace[i, 1] = trace[i, 0]
        for c in range(nch):
            y = x[i, c] * g_lin[c] * makeup_lin
            out[i, c] = y
            state[12 + c] = y


class DynamicsModel:
    """Model z jawnym stanem; process() jest niezależny od wielkości bloku."""

    def __init__(self, params: Params):
        self.params = params
        self.reset()

    def reset(self):
        p = self.params
        self.state = np.zeros(14)
        if p.topology == "level":
            self.state[0:2] = 0.0         # obwiednia startuje od ciszy (hipoteza, do weryfikacji)
        self._delay = np.zeros((max(p.lookahead_samples, 0), 2))

    def process(self, x: np.ndarray, block_size: int = 0, return_trace: bool = False):
        p = self.params
        x = np.ascontiguousarray(x, dtype=np.float64)
        if x.ndim == 1:
            x = x[:, None]
        if x.shape[1] == 1 and self._delay.shape[1] == 2:
            self._delay = self._delay[:, :1]
        out = np.empty_like(x)
        trace = np.zeros((x.shape[0], 2))
        sc = rbj_hpf(p.sc_hpf_hz, p.fs)
        args = (MODES[p.mode], TOPOLOGIES[p.topology], DETECTORS[p.detector], LINKS[p.link],
                float(p.threshold_db), float(p.ratio), float(p.knee_db), float(p.range_db),
                10.0 ** (p.makeup_db / 20.0), coeff(p.attack_ms, p.fs, p.coeff_formula),
                coeff(p.release_ms, p.fs, p.coeff_formula), coeff(p.rms_ms, p.fs, "tau63"),
                float(int(round(p.hold_ms * 1e-3 * p.fs))), bool(p.attack_cmp_ge), bool(p.feedback))
        bs = block_size if block_size > 0 else x.shape[0]
        for s in range(0, x.shape[0], bs):
            e = min(s + bs, x.shape[0])
            # bramka/kompresor liczy gain z niedelayowanego sygnału, audio idzie przez lookahead
            if p.lookahead_samples > 0:
                buf = np.concatenate([self._delay, x[s:e]])
                delayed = buf[: e - s]
                self._delay = buf[e - s:]
                tmp = np.empty_like(x[s:e])
                _process(x[s:e], tmp, trace[s:e], self.state, sc, *args)
                g = 10.0 ** (trace[s:e, : x.shape[1]] / 20.0)
                out[s:e] = delayed * g * (10.0 ** (p.makeup_db / 20.0))
            else:
                _process(x[s:e], out[s:e], trace[s:e], self.state, sc, *args)
        return (out, trace) if return_trace else out


def render(params: Params, x: np.ndarray, block_size: int = 0) -> np.ndarray:
    return DynamicsModel(params).process(x, block_size)
