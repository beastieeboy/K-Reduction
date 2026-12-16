"""Model black-box JST GainReduction 2.0.14 (etap 3). Struktura z pomiarów etapu 2b + diagnostyk etapu 3.

Tor (float64, próbka po próbce, kolejność do przeniesienia 1:1 do C++):
  1. detektor szczytowy: sidechain sc = x + (g-1)*LP1(x), g = 10^(sc_db/20) ≈ 0,5, LP1 jednobiegunowy sc_fc ≈ 170 Hz
     (zidentyfikowane z próbek ataku: zero 84,8 Hz / biegun 170,0 Hz; niezależne od body),
     a = |sc(x)| (link stereo: max / mean / independent)
  2. obwiednia: gdy |sc| > env -> atak jednobiegunowy w stronę |sc| i restart licznika hold (hold_n próbek);
     w przeciwnym razie hold, a po nim release env *= a_rel (stała prędkość w dB)
  3. gain computer [dB]: g = gain_db - rmax_db + U,
       U = softcap_{cap_w}( softmin_{knee_db}( R, k_const * (tu_db - L) ), rmax_db ),  R = r_per_pct * slay (slay=0 -> U=0)
       softmin_w(a, b) = a - w * ln(1 + e^((a-b)/w))   (upward: ciche sygnały podbijane o R, głośne prawie 1:1 -> limiter)
  4. tor audio: półka basowa 1. rzędu (DC = body_db, HF = 0 dB, symetryczna wokół shelf_fc) -> * 10^(g/20)
  5. saturator wymierny (zmierzony do u = 8): y = u / (1 + (u/c)^2), c ≈ 2: szczyt 1,0 przy u = 2, powyżej zawija w dół
     (impuls 0 dBFS -> u ≈ 6 -> 0,593). Warianty tanh/alg zostawione do porównań.
  6. mix liniowy z suchym wejściem: out = m * y + (1 - m) * x ;  module_on=False lub mix=0 -> dokładny bypass
Wartości domyślne poniżej to wynik dopasowania (etap3_null.md), nie dane producenta.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace

import numpy as np
from numba import njit

LINKS = {"independent": 0, "max": 1, "mean": 2}
SATS = {"none": 0, "tanh": 1, "alg": 2, "atan": 3, "cubic": 4, "rat": 5}
SHELVES = {"lp": 0, "blt": 1, "sym": 2}


@dataclass
class JSTParams:
    # kontrolki wtyczki
    gain_db: float = 27.0
    body_db: float = -3.5
    slay: float = 100.0
    mix: float = 100.0
    module_on: bool = True
    fs: float = 48000.0
    # stałe wewnętrzne (dopasowywane)
    rmax_db: float = 30.0
    tu_db: float = 0.0
    r_per_pct: float = 0.7
    k_const: float = 1.13
    knee_db: float = 9.8           # szerokość softplus (dB)
    cap_w: float = 3.0             # szerokość miękkiego sufitu R_max (dB)
    attack_ms: float = 0.18
    hold_ms: float = 10.0
    release_ms: float = 30.0
    link: str = "max"
    shelf: str = "blt"
    shelf_fc: float = 300.0
    sc_db: float = -6.0
    sc_pole: float = 0.97812597
    sc_zero: float = 0.98901886
    sc_kind: str = "lp"           # zidentyfikowane: sc = x - 0.5*LP1(x), LP1 jednobiegunowy ~170 Hz (zero/biegun = 1/2)
    # body: współczynniki zidentyfikowane wprost (preset domyślny body -3,5; regresja na szumie białym, reszta -99 dB).
    # Używane, gdy body_db == body_coef_at; poza tym forma "shelf"/"shelf_fc".
    body_coef_at: float = -3.5
    body_b0: float = 0.99175358
    body_b1: float = -0.95873091
    body_a1: float = -0.95048297
    use_body_coef: bool = False
    body_kind: str = ""            # "f2x2": 2 sekcje f2 po body_db/2 przy body_fc
    body_fc: float = 320.0
    body_bq: tuple = ()             # biquad body (b0,b1,b2,a1,a2) zidentyfikowany przy body -3,5 (reszta -144 dB)
    rel_mode: int = 1
    slay_law: int = 0              # 1: G = 1/(a + env), a = e^(-slay_k*slay) - e^(-100*slay_k)
    slay_k: float = 0.08
    slay_norm: bool = False
    f32_det: bool = False          # arytmetyka detektora w float32
    det_mode: int = 1              # 1: env z hold; 2: peak-hold P + wygładzenie
    body_post: bool = False        # True: body po wzmocnieniu GR (x*g -> body -> sat)
    hold_samples: int = -1         # >= 0: hold w próbkach (nadpisuje hold_ms)
    hold_tol_db: float = 1e-6      # restart hold, gdy |sc| >= env - hold_tol_db
    sc_fc: float = 150.0
    sat: str = "alg"
    sat_c: float = 1.0
    sat_n: float = 2.5
    sat2_c: float = 1.0            # drugi stopień (miękki clip ok. 0 dBFS); sat2_n <= 0 wyłącza
    sat2_n: float = 0.0

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})

    def with_(self, **kw):
        return replace(self, **kw)


def _shelf_coefs(kind: str, fc: float, g: float, fs: float):
    """[b0, b1, a1] dla y = b0 x + b1 x1 - a1 y1."""
    if kind == "f2":  # półka symetryczna, prewarp w środku: H(s)=(s+w0*sqrt(g))/(s+w0/sqrt(g)); zmierzone: sc 2x(120 Hz,-3 dB), body 2x(320 Hz, body/2)
        K = math.tan(math.pi * fc / fs)
        r = math.sqrt(g)
        d = 1.0 + K / r
        return np.array([(1.0 + r * K) / d, (r * K - 1.0) / d, (K / r - 1.0) / d])
    if kind == "sym":  # symetryczna wokół fc: biegun fc/sqrt(g), zero fc*sqrt(g) (zmierzone: fc ruchome z body)
        return _shelf_coefs("blt", min(fc / math.sqrt(g), 0.49 * fs), g, fs)
    if kind == "lp":  # y = x + (g-1) * LP1(x), LP1: lp = (1-p) x + p lp
        p = math.exp(-2.0 * math.pi * fc / fs)
        # y[n] = x[n] + (g-1) lp[n];  lp[n] = (1-p)x[n] + p lp[n-1]
        # => y[n] - p y[n-1] = x[n] - p x[n-1] + (g-1)(1-p) x[n]
        return np.array([1.0 + (g - 1.0) * (1.0 - p), -p, -p])
    # bilinear z H(s) = (s + g*w) / (s + w), prewarp fc
    w = math.tan(math.pi * fc / fs)
    a0 = 1.0 + w
    return np.array([(1.0 + g * w) / a0, (g * w - 1.0) / a0, (w - 1.0) / a0])


@njit
def _r32(v, f32):
    return float(np.float32(v)) if f32 else v


@njit(cache=True)
def _sat(y, kind, c, n):
    u = y / c
    if kind == 1:
        return c * math.tanh(u)
    if kind == 2:
        return c * u / (1.0 + abs(u) ** n) ** (1.0 / n)
    if kind == 3:
        return c * (2.0 / math.pi) * math.atan(0.5 * math.pi * u)
    if kind == 5:  # zmierzone: y = u / (1 + (u/c)^2), c = 2 -> max 1,0 przy u = 2, potem zawija w dół
        return y / (1.0 + (y / c) * (y / c))
    if kind == 4:
        if u > 1.0:
            return c * 2.0 / 3.0
        if u < -1.0:
            return -c * 2.0 / 3.0
        return c * (u - u * u * u / 3.0)
    return y


@njit(cache=True)
def _run(x, out, gr, st, dqv, dqi, ptr, sca, link, a_att, a_rel, hold_n, gain_db, rmax, tu, R, k, knee,
         b0, b1, a1, satk, sat_c, sat_n, m, s0, s1, sa1, hold_tol, sat2_c, sat2_n, cap_w, rel_mode, body_post, det_mode, f32, bq, sc2):
    """ptr[c] = [head, tail, licznik_probek]; dqv/dqi: monotoniczna kolejka (sliding max z hold_n+1 próbek)."""
    n, ch = x.shape
    N = dqv.shape[1]
    W = int(hold_n) + 1
    scv = np.zeros(ch)
    for i in range(n):
        for c in range(ch):
            v = _r32(s0 * x[i, c] + s1 * st[8 + 2 * c] - sa1 * st[9 + 2 * c], f32)
            st[8 + 2 * c] = x[i, c]
            st[9 + 2 * c] = v
            if sc2:   # druga identyczna sekcja półki (kaskada)
                o2 = 24 + 2 * c
                v2 = _r32(s0 * v + s1 * st[o2] - sa1 * st[o2 + 1], f32)
                st[o2] = v
                st[o2 + 1] = v2
                v = v2
            scv[c] = abs(v + sca)
        nd = 1 if link != 0 else ch
        for d in range(nd):
            if link == 1:
                pk = 0.0
                for c in range(ch):
                    if scv[c] > pk:
                        pk = scv[c]
            elif link == 2:
                pk = 0.0
                for c in range(ch):
                    pk += scv[c]
                pk /= ch
            else:
                pk = scv[d]
            # obwiednia: atak tylko gdy |sc| > env (i restart hold), potem hold, potem release env *= a_rel
            env = st[d]
            if det_mode == 2:
                # dwustopniowo: P = peak-hold (natychmiast w górę, hold, potem P = |sc|), env = jednobiegunowe wygładzenie P
                P = st[12 + d]
                if pk >= P * hold_tol:
                    P = pk
                    ptr[d, 0] = hold_n
                elif ptr[d, 0] > 0:
                    ptr[d, 0] -= 1
                else:
                    P = pk
                st[12 + d] = P
                if P > env:
                    env = P + a_att * (env - P)
                else:
                    env = P + a_rel * (env - P)
                st[d] = env
                continue
            if pk >= env * hold_tol:
                if pk > env:
                    env = _r32(pk + a_att * (env - pk), f32)
                ptr[d, 0] = hold_n
            elif ptr[d, 0] > 0:
                ptr[d, 0] -= 1
            elif rel_mode == 1:
                env = _r32(pk + a_rel * (env - pk), f32)   # release w stronę bieżącego |sc| (zmierzone: krok zależy od |x|)
            else:
                env = env * a_rel
            st[d] = env
        for c in range(ch):
            env = st[0 if link != 0 else c]
            L = 20.0 * math.log10(env) if env > 1e-30 else -600.0
            if R < -0.5:
                # zmierzone (slay 10…100): G_lin = 1/(a + env), a = e^(-0,08 slay) - e^(-8); U w [0, rmax]
                U = -20.0 * math.log10(-R - 1.0 + env) if (-R - 1.0 + env) > 0.0 else rmax
                U = min(rmax, max(0.0, U))
            elif R <= 0.0:
                U = 0.0                    # slay = 0: brak kompresji (zmierzone: płaskie gain_db - R_max)
            else:
                b = k * (tu - L)
                # miękkie minimum (softplus) z szerokością knee, potem miękki sufit R_max (szerokość cap_w)
                U = R - knee * math.log1p(math.exp(min((R - b) / knee, 700.0))) if knee > 0.0 else min(R, b)
                U = rmax - cap_w * math.log1p(math.exp(min((rmax - U) / cap_w, 700.0))) if cap_w > 0.0 else min(rmax, U)
            g = gain_db - rmax + U
            gr[i, c] = g
            xs = x[i, c]
            gl = 10.0 ** (g / 20.0)
            xin = xs * gl if body_post else xs
            if bq[0] != 0.0:
                o = 16 + 4 * c   # x1, x2, y1, y2
                ys = bq[0] * xin + bq[1] * st[o] + bq[2] * st[o + 1] - bq[3] * st[o + 2] - bq[4] * st[o + 3]
                st[o + 1] = st[o]
                st[o] = xin
                st[o + 3] = st[o + 2]
                st[o + 2] = ys
            else:
                ys = b0 * xin + b1 * st[4 + 2 * c] - a1 * st[5 + 2 * c]
                st[4 + 2 * c] = xin
                st[5 + 2 * c] = ys
            y = _sat(ys if body_post else ys * gl, satk, sat_c, sat_n)
            if sat2_n > 0.0:
                y = _sat(y, 2, sat2_c, sat2_n)
            out[i, c] = m * y + (1.0 - m) * xs


_SLAY_TAB = None


def slay_a(s):
    """Offset sidechainu a(slay): tabela zmierzona DC-sondą (harness/slay_a_table.json), y = ln(a + B) liniowo w s."""
    global _SLAY_TAB
    if _SLAY_TAB is None:
        import json
        from pathlib import Path
        t = json.load(open(Path(__file__).resolve().parent.parent / "harness" / "slay_a_table.json"))
        _SLAY_TAB = (np.array(t["s"], dtype=float), np.array(t["y"]), float(t.get("B", math.exp(-8.0))))
    S, Y, B = _SLAY_TAB
    return max(0.0, float(math.exp(np.interp(min(max(s, 0.0), 100.0), S, Y)) - B))


def _coef(ms, fs):
    return 0.0 if ms <= 0 else math.exp(-1.0 / (ms * 1e-3 * fs))


def _body_f2x2(p):
    if abs(p.body_db) < 1e-12:
        return np.array([1.0, 0.0, 0.0, 0.0, 0.0])
    c = _shelf_coefs("f2", p.body_fc, 10.0 ** (p.body_db / 40.0), p.fs)
    return np.array([c[0] * c[0], 2.0 * c[0] * c[1], c[1] * c[1], 2.0 * c[2], c[2] * c[2]])


class JSTModel:
    def __init__(self, p: JSTParams):
        self.p = p
        self.reset()

    def reset(self):
        self.st = np.zeros(32)
        self._init = False
        N = int(round(self.p.hold_ms * 1e-3 * self.p.fs)) + 2
        self.dqv = np.zeros((2, N))
        self.dqi = np.zeros((2, N), dtype=np.int64)
        self.ptr = np.zeros((2, 3), dtype=np.int64)

    def process(self, x, block_size: int = 0, return_gr: bool = False):
        p = self.p
        x = np.ascontiguousarray(x, dtype=np.float64)
        if x.ndim == 1:
            x = x[:, None]
        if not p.module_on or p.mix <= 0.0:
            return (x.copy(), np.zeros_like(x)) if return_gr else x.copy()
        s = min(max(p.slay, 0.0), 100.0)
        R = p.r_per_pct * s
        sca = 0.0
        if p.slay_law == 2:
            # zmierzone: Slay dodaje offset DC a do sidechainu przed prostownikiem, G = 1/env(|sc + a|)
            sca = slay_a(s)
            R = -1.0
        elif p.slay_law == 1:
            a = math.exp(-p.slay_k * s) - math.exp(-p.slay_k * 100.0)
            if p.slay_norm:
                a /= 1.0 - math.exp(-p.slay_k * 100.0)
            R = -(a + 1.0)
        k = p.k_const
        if p.use_body_coef and abs(p.body_db - p.body_coef_at) < 1e-9:
            shelf = np.array([p.body_b0, p.body_b1, p.body_a1])
        else:
            shelf = _shelf_coefs(p.shelf, p.shelf_fc, 10.0 ** (p.body_db / 20.0), p.fs)
        if p.sc_kind == "f2x2":
            scs = _shelf_coefs("f2", p.sc_fc, 10.0 ** (p.sc_db / 40.0), p.fs)
        elif p.sc_kind == "blt2":
            scs = _shelf_coefs("blt", p.sc_fc, 10.0 ** (p.sc_db / 40.0), p.fs)   # dwie sekcje po sc_db/2
        elif p.sc_kind == "zp":
            scs = np.array([1.0, -p.sc_zero, -p.sc_pole])   # sc = (1 - z q^-1)/(1 - p q^-1), wzmocnienie HF ~1
        else:
            scs = _shelf_coefs(p.sc_kind, p.sc_fc, 10.0 ** (p.sc_db / 20.0), p.fs)
        args = (LINKS[p.link], _coef(p.attack_ms, p.fs), _coef(p.release_ms, p.fs),
                float(p.hold_samples if p.hold_samples >= 0 else round(p.hold_ms * 1e-3 * p.fs)), p.gain_db, p.rmax_db, p.tu_db, R, k,
                p.knee_db, shelf[0], shelf[1], shelf[2], SATS[p.sat], p.sat_c, p.sat_n,
                p.mix / 100.0, scs[0], scs[1], scs[2], 10.0 ** (-p.hold_tol_db / 20.0), p.sat2_c, p.sat2_n, p.cap_w, p.rel_mode, p.body_post, p.det_mode, p.f32_det, (_body_f2x2(p) if p.body_kind == "f2x2" else np.array(p.body_bq if (p.use_body_coef and len(p.body_bq) == 5 and abs(p.body_db - p.body_coef_at) < 1e-9) else [0.0] * 5, dtype=np.float64)), p.sc_kind in ("blt2", "f2x2"))
        out = np.empty_like(x)
        gr = np.empty_like(x)
        bs = block_size if block_size > 0 else x.shape[0]
        for a in range(0, x.shape[0], bs):
            e = min(a + bs, x.shape[0])
            if not self._init:
                self.st[0] = self.st[1] = sca   # stan po ciszy (pre-roll): env = |0 + a|
                if sca > 0.0:
                    self.ptr[:, 0] = int(args[3])   # po ciszy hold restartuje się na |0 + a| = env
                self._init = True
            _run(x[a:e], out[a:e], gr[a:e], self.st, self.dqv, self.dqi, self.ptr, sca, *args)
        return (out, gr) if return_gr else out


def render(p: JSTParams, x, block_size: int = 0):
    return JSTModel(p).process(x, block_size)
