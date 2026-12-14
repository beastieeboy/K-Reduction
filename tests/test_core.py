import numpy as np
import pytest

from nulltest import (FixtureGenerator, Params, compare, compare_gr, gain_reduction_db,
                      measure_latency, render)
from nulltest.fit import Pair, fit, validate


@pytest.fixture(scope="module")
def fixtures():
    return {f.name: f for f in FixtureGenerator(48000).generate()}


def test_fixtures_deterministic():
    a = [f.sha256() for f in FixtureGenerator(48000, seed=1).generate()]
    b = [f.sha256() for f in FixtureGenerator(48000, seed=1).generate()]
    c = [f.sha256() for f in FixtureGenerator(48000, seed=2).generate()]
    assert a == b and a != c


def test_fixture_set_covers_spec(fixtures):
    groups = {f.group for f in fixtures.values()}
    assert {"1", "2", "3", "3b", "4", "5", "6", "7", "8", "9"} <= groups
    assert len([n for n in fixtures if n.startswith("03b_")]) == 21


def test_identical_is_S0(fixtures):
    x = fixtures["05_white"].audio
    r = compare(x, x.copy(), latency=0)
    assert r.level == "S0" and all(c.different_samples == 0 for c in r.channels)
    assert r.channels[0].null_depth_dBFS is None


def test_one_ulp_is_S1_not_S0(fixtures):
    x = fixtures["05_white"].audio
    y = np.nextafter(x, np.inf)
    r = compare(x, y, latency=0)
    assert r.level == "S1"
    assert r.channels[0].first_divergence == 0


def test_latency_measured_and_aligned(fixtures):
    x = fixtures["05_pink"].audio
    y = np.concatenate([np.zeros((37, 2)), x])[: x.shape[0]]
    assert measure_latency(x, y) == 37
    assert compare(x, y).level == "S0"


def test_no_gain_hiding(fixtures):
    x = fixtures["05_white"].audio
    assert compare(x, x * 0.999, latency=0).level == "S2"


@pytest.mark.parametrize("topology", ["level", "gain"])
def test_block_size_invariance(fixtures, topology):
    p = Params(topology=topology, hold_ms=5.0, threshold_db=-30, sc_hpf_hz=80)
    x = fixtures["06_level_steps"].audio
    ref = render(p, x)
    for bs in (1, 2, 7, 64, 128, 512, 2048):
        assert compare(ref, render(p, x, block_size=bs), latency=0).level == "S0", bs


def test_gr_null_model_vs_itself(fixtures):
    p = Params(threshold_db=-30, ratio=4)
    x = fixtures["06b_level_steps_noise"].audio
    y = render(p, x)
    gr = gain_reduction_db(x, y)
    res = compare_gr(gr, gain_reduction_db(x, render(p, x)))
    assert all(r.max_abs_error_dB == 0.0 for r in res)


def test_gr_detects_mismatch(fixtures):
    x = fixtures["06b_level_steps_noise"].audio
    a = gain_reduction_db(x, render(Params(threshold_db=-30, release_ms=100), x))
    b = gain_reduction_db(x, render(Params(threshold_db=-30, release_ms=110), x))
    assert compare_gr(a, b)[0].max_abs_error_dB > 0.01


def test_lookahead_latency_recovered(fixtures):
    x = fixtures["01_impulse_1s"].audio
    y = render(Params(lookahead_samples=64, threshold_db=-200), x)
    assert measure_latency(x, y) == 64


def test_fit_recovers_synthetic_reference(fixtures):
    """Ślepa walidacja: 'referencja' to model o ukrytych parametrach."""
    truth = Params(threshold_db=-33.0, ratio=3.0, attack_ms=2.0, release_ms=150.0)
    names_train = ["06b_level_steps_noise"]
    names_hold = ["06_level_steps", "07_burst_20ms"]
    sl = slice(0, 48000 * 2)
    mk = lambda n: Pair(n, fixtures[n].audio[sl], render(truth, fixtures[n].audio[sl]))
    train = [mk(n) for n in names_train]
    hold = [mk(n) for n in names_hold]
    start = Params(threshold_db=-40.0, ratio=2.0, attack_ms=5.0, release_ms=80.0)
    res = fit(start, ["threshold_db", "ratio", "attack_ms", "release_ms"], train, stride=8)
    assert abs(res.params.threshold_db - truth.threshold_db) < 0.5
    assert abs(res.params.release_ms - truth.release_ms) / truth.release_ms < 0.05
    for r in validate(res.params, hold):
        assert r.level in ("S0", "S1", "S2")
        assert max(c.max_abs_error for c in r.channels) < 1e-3
