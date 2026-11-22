"""RIP-4 BUILD: A9 (reviewer's specification) and the scorer (design v0.4 §4.4, §7). Synthetic only."""
import hashlib
from pathlib import Path

import numpy as np
import pytest

from xauusd_swarm import rip4_a9 as A9
from xauusd_swarm import rip4_score as S

ROOT = Path(__file__).resolve().parents[1]


# ---------------- frozen inputs ----------------
def test_frozen_design_and_spec_hashes():
    # Windows checkout converts LF to CRLF in docs/research (FL-029, FL-062): hash the LF form, as test_rip3 does
    h = lambda p: hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()   # noqa: E731
    assert h("docs/research/RIP4_DESIGN.md") == "74bc166219869e6777f030992c5a33bb99ffa3f1bd996d14ba17e6468a08bf6c"
    assert h("docs/research/RIP4_A9_SPEC_REVIEWER.md") == A9.SPEC_SHA256


# ---------------- A9 §2.9 acceptance tests ----------------
def _series(seed, n=512, scale=1.0):
    return np.random.default_rng(seed).standard_t(5, size=n) * 0.01 * scale


def test_a9_43_features_in_order():
    f = A9.features(_series(1))
    assert f.shape == (43,)
    x = _series(1)
    assert f[0] == pytest.approx(np.mean(x))
    assert f[1] == pytest.approx(np.log(np.sqrt(np.mean(x * x))))
    assert f[5:10] == pytest.approx(np.quantile(x, [0.05, 0.25, 0.5, 0.75, 0.95]))
    assert f[13] == pytest.approx(np.mean(x > 0))
    y = x - x.mean()
    assert f[15] == pytest.approx(np.dot(y[:-1], y[1:]) / np.dot(y, y))            # ACF(x, 1)
    a = np.abs(x) - np.abs(x).mean()
    assert f[23] == pytest.approx(np.dot(a[:-1], a[1:]) / np.dot(a, a))            # ACF(|x|, 1)
    p = np.abs(np.fft.rfft(y)) ** 2 / x.size
    assert f[39] == pytest.approx(np.log(p[1:5].sum()))
    assert f[42] == pytest.approx(np.log(p[65:257].sum()))


def test_a9_features_deterministic():
    assert np.array_equal(A9.features(_series(2)), A9.features(_series(2)))


def test_a9_scale_kappa_changes_features_where_it_should():
    f1, f2 = A9.features(_series(3)), A9.features(_series(3, scale=np.e))
    assert f2[1] == pytest.approx(f1[1] + 1.0)                     # log-RMS moves by ln(kappa)
    assert f2[2] == pytest.approx(f1[2] + 1.0)                     # log-MAD likewise: no normalisation removes it
    assert f2[3:5] == pytest.approx(f1[3:5])                       # skewness and kurtosis are scale invariant
    assert f2[13:39] == pytest.approx(f1[13:39])                   # signs and ACF are scale invariant
    assert f2[39:] == pytest.approx(f1[39:] + 2.0)                 # band power scales with kappa^2


def test_a9_zero_and_sign_rules():
    x = np.array([0.0, 1.0, -1.0, 0.0, 2.0, -3.0] * 10)
    f = A9.features(x)
    n = x.size
    want = sum(1 for i in range(n - 1) if x[i] * x[i + 1] < 0) / (n - 1)   # zero is not a sign change (Q3)
    assert f[14] == pytest.approx(want)
    c = A9.features(np.zeros(64))
    assert c[3] == 0.0 and c[4] == 0.0                            # Q7: sd 0 -> skewness, kurtosis 0
    assert np.all(np.isfinite(c))


def test_a9_pool_is_family_mean_one_prediction():
    fam = [_series(s) for s in range(4)]
    assert np.allclose(A9.family_vector(fam), np.mean([A9.features(m) for m in fam], axis=0))


def _toy_training(n_per=40):
    rng = np.random.default_rng(7)
    X = np.vstack([rng.normal(c * 0.3, 1.0, size=(n_per, 43)) for c in range(16)])
    return X, np.repeat(np.arange(16), n_per)


def test_a9_lda_matches_the_formula():
    X, y = _toy_training()
    m = A9.A9Model(X, y)
    mu, sd = X.mean(0), X.std(0)
    Z = (X - mu) / np.where(sd < 1e-12, 1.0, sd)
    means = np.array([Z[y == c].mean(0) for c in range(16)])
    R = Z - means[y]
    Sg = 0.9 * (R.T @ R / (len(y) - 16)) + 0.1 * np.eye(43)
    z = Z[5]
    d = np.array([means[c] @ np.linalg.solve(Sg, z) - 0.5 * means[c] @ np.linalg.solve(Sg, means[c])
                  for c in range(16)])
    assert m.scores(X[5:6])[0] == pytest.approx(d)


def test_a9_standardisation_divisor_rule_b1():
    X, y = _toy_training()
    X[:, 7] = 3.0                                                 # constant feature: sigma 0 -> divisor 1.0 (B-1)
    m = A9.A9Model(X, y)
    assert m.den[7] == 1.0 and m.mu[7] == 3.0


def test_a9_retrain_identical():
    X, y = _toy_training()
    assert np.array_equal(A9.A9Model(X, y).predict(X), A9.A9Model(X, y).predict(X))


def test_a9_tie_break_example_and_decode():
    assert A9.tie_break_example() == 0                            # §2.8
    assert A9.decode(0) == {"asset": 0, "period": 0, "joint": 0}
    assert A9.decode(13) == {"asset": 3, "period": 1, "joint": 13}
    assert A9.class_id(3, 1) == 13


def test_a9_refuses_wrong_shapes():
    X, y = _toy_training()
    with pytest.raises(ValueError):
        A9.A9Model(X[:, :40], y)
    with pytest.raises(ValueError):
        A9.A9Model(X[y < 15], y[y < 15])


# ---------------- scorer ----------------
CLS = [(a, p) for a in range(4) for p in range(4)]


def _cell(scenario, per=5, hits=None, rng=None):
    labels = [c for c in CLS for _ in range(per)]
    pred = {}
    for e in S.entries(scenario):
        acc = (hits or {}).get(e, 0.0)
        out = []
        for i, lb in enumerate(labels):
            ok = rng.random() < acc if rng is not None else False
            out.append(list(lb) if ok else [(lb[0] + 1) % 4, (lb[1] + 1) % 4])
        pred[e] = out
    return {"labels": [list(c) for c in labels], "pred": pred}


def test_entries_complete_list():
    e = S.entries("ind")
    assert e[:6] == ["A6", "A7x4", "A8x4", "A1", "A2x4", "A3"] and "A9" in e and len(e) == 6 + 3 + 10
    assert S.entries("g16")[:5] == ["A6", "A7x4", "A8x4", "A4a", "A4b"] and len(S.entries("g16")) == 5 + 3 + 10
    assert "A5-f:st.delta" not in e                               # Δ is not in the RIP-4 ledger (§4.4)


def test_point_max_and_missing_entry_refused():
    rng = np.random.default_rng(1)
    c = _cell("g16", hits={"A9": 1.0, "A6": 0.5}, rng=rng)
    r = S.point(c, "g16")
    assert r["joint"]["max_entry"] == "A9" and r["joint"]["max"] == 1.0
    del c["pred"]["A5-all"]
    with pytest.raises(ValueError):
        S.point(c, "g16")


def test_h41_recomputes_the_maximum_inside_each_replicate():
    rng = np.random.default_rng(2)
    base = _cell("g16", hits={"A6": 0.9}, rng=rng)
    sub = _cell("g16", hits={"A6": 0.3, "A9": 0.6}, rng=rng)
    sub["labels"] = base["labels"]
    r = S.h41({"B-LR": base, "M2w2": sub}, "W1", b=200)
    rp = S.h41({"B-LR": base, "M2w2": sub}, "W1", drop_a9=True, b=200)
    assert r["diff"] < rp["diff"]                                 # A9 raises M2w2's maximum -> smaller reduction
    # manual replicate 1 of the same generator
    g = np.random.default_rng(S.SEED_H41["W1"])
    ids = np.array([S.class_id(c) for c in base["labels"]])
    idx = np.concatenate([np.flatnonzero(ids == k)[g.integers(0, 5, size=5)] for k in range(16)])
    es = S.entries("g16")
    hb = max(np.mean([tuple(base["pred"][e][i]) == tuple(base["labels"][i]) for i in idx]) for e in es)
    hs = max(np.mean([tuple(sub["pred"][e][i]) == tuple(sub["labels"][i]) for i in idx]) for e in es)
    r1 = S.h41({"B-LR": base, "M2w2": sub}, "W1", b=1)
    assert r1["ci95"][0] == pytest.approx(hb - hs)


def test_h41_refuses_unpaired_cells():
    rng = np.random.default_rng(3)
    base, sub = _cell("g16", rng=rng), _cell("g16", rng=rng)
    sub["labels"] = list(reversed(sub["labels"]))
    with pytest.raises(ValueError):
        S.h41({"B-LR": base, "M2w2": sub}, "W1", b=10)


def test_g42_pass_and_fail():
    rng = np.random.default_rng(4)
    cells = {(c, w, s): _cell(s, hits={"A6": 0.8}, rng=rng) for c in S.CANDS for w in S.WORLDS for s in S.SCENARIOS}
    for c in cells.values():
        c["pred"]["A7x4"] = [list(v) for v in c["pred"]["A6"]]      # A7 = A6 point accuracy >= its lower bound
    assert S.g42(cells, b=50)["pass"] is True
    cells[("M2w2", "W2", "g4")] = _cell("g4", hits={"A6": 0.9, "A7x4": 0.1}, rng=rng)
    r = S.g42(cells, b=50)
    assert r["pass"] is False and r["cells"]["M2w2|W2|g4|joint"]["pass"] is False


@pytest.mark.parametrize("g_ok", [True, False])
@pytest.mark.parametrize("h42", [(True, True), (True, False)])
@pytest.mark.parametrize("h41", [(True, True), (True, False), (False, False)])
@pytest.mark.parametrize("h41p", [(True, True), (False, True)])
def test_outcome_truth_table(g_ok, h42, h41, h41p):
    gates = {g: True for g in ("G4-1", "G4-2", "G4-3", "G4-4", "G4-5")}
    if not g_ok:
        gates["G4-3"] = False
    w = lambda t: dict(zip(S.WORLDS, t))   # noqa: E731
    got = S.outcome(gates, w(h41), w(h41p), w(h42))
    if not g_ok:
        want = "R4-INVALID"
    elif not all(h42):
        want = "R4-NOT-CONFIRMED-UTILITY"
    elif all(h41):
        want = "R4-CONFIRMED"
    elif all(h41p):
        want = "R4-ATTACKER-SENSITIVE"
    else:
        want = "R4-NOT-CONFIRMED-IDENTITY"
    assert got == want and got in S.OUTCOMES


def test_outcome_requires_everything():
    with pytest.raises(ValueError):
        S.outcome({"G4-1": True}, {"W1": True, "W2": True}, {"W1": True, "W2": True}, {"W1": True, "W2": True})
