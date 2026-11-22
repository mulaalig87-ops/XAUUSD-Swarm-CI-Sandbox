"""Design v0.6 (OD-S9-28; IC3-30): the frozen design, the calibration file, the U-act / U-event rules, the
descriptive RIP-2 fields and the spent v0.4 seeds. SYNTHETIC ONLY: development bases 6103, 6111, 6112."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from xauusd_swarm import rip2, rip3 as R

ROOT = Path(__file__).resolve().parents[1]
DESIGN_V06_SHA = "6e0008752f2a58d5c03f4fc8485a00bea00e8518b62c49b516e0acd0bd2b9671"
CALIBRATION_SHA = "cc236f940220cc1267445438e81ab55cef0b23f38c11c8c05481ace5538fd9ac"
SPENT = (6201, 6299, 6300, 6306, 6301, 6399, 6400, 6406)


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


H = _load("test_rip3_hardening_helpers_for_v06", ROOT / "tests" / "test_rip3_run_hardening.py")


def _cal():
    return json.loads((ROOT / R.CALIBRATION["file"]).read_bytes())


def test_frozen_v06_design_file():
    data = (ROOT / "docs/research/RIP3_DESIGN_v0.6.md").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == DESIGN_V06_SHA


def test_calibration_file_is_the_recorded_one_and_passed():
    data = (ROOT / R.CALIBRATION["file"]).read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == CALIBRATION_SHA
    c = _cal()
    assert c["version"] == "rip3-w2cal-v1" and c["design_sha256"] == DESIGN_V06_SHA
    assert c["bases"] == {"calibration": 6111, "holdout": 6112} and c["per_class"] == 250 and c["n"] == 512
    assert c["quantiles"] == {"uact_W2": 0.95, "uevent_rank": 0.928}
    assert c["paths_per_world"] == {"W1": 4000, "W2": 4000}
    h = c["holdout"]
    assert h["base"] == 6112 and h["pass"] is True
    for k, (lo, hi) in h["intervals"].items():
        assert lo <= h["rates"][k] <= hi


def test_spec_critical_values_equal_the_calibration_file():
    c = _cal()["c"]
    assert R.SPEC["uact_c"] == {"W1": 1.0, "W2": c["uact_W2"]}
    assert R.SPEC["uevent_rank_c"] == {"W1": c["uevent_rank_W1"], "W2": c["uevent_rank_W2"]}


def test_calibration_reproduces_exactly():
    """The file was produced by this code: calibrate() gives the same constants and holdout rates."""
    res = R.calibrate()
    c = _cal()
    assert res["c"] == c["c"] and res["holdout"] == c["holdout"]


def _series(seed, k=40):
    rnd = np.random.default_rng(seed)                 # development only: not a registered seed
    return [rnd.standard_t(5, 511) ** 2 * (1 + 0.6 * np.sin(2 * np.pi * np.arange(511) / 64) * (i % 2))
            for i in range(k)]


def test_uact_w1_is_exactly_rip2_and_w2_uses_the_ratio():
    for s in _series(11):
        assert R.uact_flag(s, "W1") == rip2.uact_detect(s)
        assert (R.uact_ratio(s) > 1.0) == rip2.uact_detect(s)
        assert R.uact_flag(s, "W2") == (R.uact_ratio(s) > R.SPEC["uact_c"]["W2"])


def test_avg_ranks_ties():
    assert list(R.avg_ranks([3.0, 1.0, 3.0, 2.0])) == [2.5, 0.0, 2.5, 1.0]
    assert list(R.avg_ranks([5.0, 5.0, 5.0])) == [1.0, 1.0, 1.0]


def test_cusum_stat_is_the_rip2_statistic():
    for s in _series(12):
        st, th = R.cusum_stat(s)
        ref = rip2.uevent(s, 200)
        assert (st > rip2.SPEC["uevent_crit"]) == ref["flag"] and th == ref["tau_hat"]
    assert R.cusum_stat(np.ones(50)) == (0.0, 2)


def test_uevent_rank_rule():
    for w in R.WORLDS:
        c = R.SPEC["uevent_rank_c"][w]
        for s in _series(13):
            st, th = R.cusum_stat(R.avg_ranks(s))
            r = R.uevent_rank(s, w, th + 16)
            assert r["flag"] == (st > c) and r["tau_hat"] == th and r["success"] == r["flag"]
            assert R.uevent_rank(s, w, th + 17)["success"] is False
            assert R.uevent_rank(s, w, None)["success"] is False


@pytest.mark.parametrize("key,world", [("uact_c", "W2"), ("uevent_rank_c", "W1"), ("uevent_rank_c", "W2")])
def test_unset_critical_value_fails_closed(monkeypatch, key, world):
    monkeypatch.setitem(R.SPEC, key, dict(R.SPEC[key], **{world: None}))
    s = _series(14, 1)[0]
    with pytest.raises(RuntimeError, match="not set"):
        (R.uact_flag if key == "uact_c" else R.uevent_rank)(s, world)


@pytest.mark.parametrize("world", R.WORLDS)
def test_utility_family_fields(world):
    f = R.make_family(6103, "util_planted", world, 1, R.CLASSES[3], 0)
    fn = R.make_family(6103, "util_null", world, 1, R.CLASSES[3], 0)
    w = R.utility_worlds(world, f, fn, R.SPEC["n"])
    q_s, _ = R.truth_series(world, f["cls"], w["lat_s"], w["inno"], f["tau"])
    q_n, _ = R.truth_series(world, fn["cls"], w["lat_n"], w["inno_n"], None)
    row = R.utility_family(world, f, fn, ["B-LR"], R.SPEC["n"], q_s, q_n)["B-LR"]
    o = lambda key, fam: R.observed_s("B-LR", R.transform("B-LR", w[key], fam["cls"][0], fam))
    s_s, s_a, s_n, s_n0 = o("obs_s", f), o("obs_a", f), o("obs_n", fn), o("obs_n0", fn)
    assert row["uact_planted"] == R.uact_flag(s_a, world) and row["uact_null"] == R.uact_flag(s_n0, world)
    ev, evn = R.uevent_rank(s_s, world, f["tau"]), R.uevent_rank(s_n, world, None)
    assert (row["uevent_flag_planted"], row["uevent_success"], row["uevent_flag_null"]) == (ev["flag"], ev["success"], evn["flag"])
    e2, en2 = rip2.uevent(s_s, f["tau"]), rip2.uevent(s_n, None)
    assert (row["uevent_rip2_flag_planted"], row["uevent_rip2_success"], row["uevent_rip2_flag_null"]) == (
        e2["flag"], e2["success"], en2["flag"])


def test_rip2_fields_are_descriptive_only():
    """No floor, gate or selection reads the uevent_rip2_* fields."""
    import inspect
    for fn in (R.utility_summary, R.gates, R.select, R.class_floors_hold, R.floors_complete):
        assert "uevent_rip2" not in inspect.getsource(fn)


@pytest.mark.parametrize("seed", SPENT)
@pytest.mark.parametrize("name", sorted(H.CALLS))
def test_spent_v04_seeds_are_refused_everywhere(name, seed):
    with pytest.raises(R.NotAuthorised):
        H.CALLS[name](seed)


@pytest.mark.parametrize("seed", SPENT)
def test_spent_seeds_stay_refused_inside_an_open_scope(monkeypatch, seed):
    from xauusd_swarm import rip3_auth
    monkeypatch.setattr(rip3_auth, "verify_registered", lambda root, a, s: H._fake_auth(s))
    for s in R.REGISTERED_SETS:
        with R.authorised_scope(s, "OD-TEST-H"):
            with pytest.raises(R.NotAuthorised, match="spent-v0.4"):
                R.stream(seed, s, "W1")


def test_new_registered_seeds():
    texts = R._registered_texts()
    assert {k for k, v in texts.items() if v == "eval"} == {"6211", "6289", "6290", "6296"}
    assert {k for k, v in texts.items() if v == "confirm"} == {"6311", "6389", "6390", "6396"}
    assert {k for k, v in texts.items() if v.startswith("spent-v0.4")} == {str(x) for x in SPENT}
    assert R._registered_set_of(6111) is None and R._registered_set_of(6112) is None


def test_ic3_30_is_recorded():
    assert "IC3-30" in R.IMPLEMENTATION_CHOICES


# ---------------- FL-054: the rescore re-derives the selection ----------------
T3 = _load("test_rip3_helpers_for_v06", ROOT / "tests" / "test_rip3.py")
RS = _load("rip3_rescore_for_v06", ROOT / "scripts" / "rip3_rescore.py")


def _res():
    vals = {(c, w): a for w in R.WORLDS for c, a in (("B-LR", 1.0), ("M1", 0.3), ("M2w4", 0.4), ("M5", 0.2))}
    ev = R.evaluate(T3._fake_jobs(vals), "smoke", None, B=50)
    return json.loads(json.dumps(ev, default=lambda v: v.item() if hasattr(v, "item") else str(v)))


def test_fl054_selection_recheck_passes_on_a_consistent_result():
    assert RS.selection_mismatches(_res(), "smoke") == []


@pytest.mark.parametrize("tamper,key", [
    (lambda r: r["selection"]["P"].update({"chosen": "M5"}), "selection"),
    (lambda r: r["classes"].update({"M1": "S"}), "classes"),
    (lambda r: r["fc"].update({"FC-1_P": True}), "fc"),
    (lambda r: r["pareto"].update({"P": ["M5"]}), "pareto"),
])
def test_fl054_selection_recheck_detects_a_changed_field(tamper, key):
    r = _res()
    tamper(r)
    assert ("selection", key) in RS.selection_mismatches(r, "smoke")


@pytest.mark.parametrize("c", [0.5, 1.5, 3.0])
def test_uact_w2_uses_its_own_critical_value(monkeypatch, c):
    monkeypatch.setitem(R.SPEC, "uact_c", {"W1": 1.0, "W2": c})
    ss = _series(15, 200)
    flags = [R.uact_flag(s, "W2") for s in ss]
    assert flags == [R.uact_ratio(s) > c for s in ss]
    assert any(f != rip2.uact_detect(s) for f, s in zip(flags, ss))     # the W2 rule is not the RIP-2 rule
