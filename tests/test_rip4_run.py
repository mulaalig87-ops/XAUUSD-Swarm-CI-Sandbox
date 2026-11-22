"""RIP-4 custody, ledger, order, export, A5 and authorisation (design v0.4.1; FL-058 addendum C1–C6, OD-S9-31).
SYNTHETIC ONLY. The full isolated rehearsal (root, Linux) is in test_rip4_rehearsal.py (marked heavy)."""
import json
import math
import random

import numpy as np
import pytest

from xauusd_swarm import rip1
from xauusd_swarm import rip1_attack as A1
from xauusd_swarm import rip3 as R
from xauusd_swarm import rip4_attack as AT
from xauusd_swarm import rip4_auth
from xauusd_swarm import rip4_data as D
from xauusd_swarm import rip4_run as RR
from xauusd_swarm import rip4_score as S
from xauusd_swarm.charter import Governance, GateError
from xauusd_swarm.custody import commitment
from xauusd_swarm.identity import public_hex, sign
from xauusd_swarm.ledger import AnchorStore, Ledger
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import uuid
import os


def _setup(tmp_path):
    cust = tmp_path / "cust"
    (cust / "led").mkdir(parents=True)
    (cust / "anc").mkdir()
    vault = RR.Rip4Vault(tmp_path / "vault.bin", os.urandom(32))
    FK, CK, OK = (Ed25519PrivateKey.generate() for _ in range(3))
    F = lambda a, **kw: sign("founder", FK, {"action": a, "nonce": uuid.uuid4().hex, **kw})   # noqa: E731
    cl = RR.Rip4CustodyLayer(vault, identity="cust", key=CK)
    g = Governance(FK.public_key(), Ledger(cust / "led" / "ledger.jsonl", anchors=AnchorStore(cust / "anc" / "a.jsonl")),
                   extensions=[cl])
    for ident, k in (("cust", CK), ("op", OK)):
        g.register_key(F("register_key", identity=ident, public_key_hex=public_hex(k.public_key())))
    cl.commit("role_assigned", F("assign_role", role="custody", holder="cust"))
    return vault, cl, CK, cust / "led" / "ledger.jsonl"


def _commit(vault, cl, CK, fam, kap, **extra):
    com = vault.set_kappa(fam, kap)
    st = {"action": "params_fixed", "nonce": uuid.uuid4().hex, "family": fam, "params_commitment": com, **extra}
    cl.commit("params_fixed", sign("cust", CK, st))
    return com


# ---------------- C2: statements, commitments, ledger ----------------
def test_statement_keys_exact_and_ten_fields(tmp_path):
    vault, cl, CK, led = _setup(tmp_path)
    for i in range(3):
        _commit(vault, cl, CK, str(uuid.uuid4()), math.exp(random.uniform(-2, 2)))
    lines = led.read_text().splitlines()
    sts = [json.loads(bytes.fromhex(json.loads(l)["payload"]["statement_hex"])) for l in lines
           if json.loads(l)["kind"] == "params_fixed"]
    assert len(sts) == 3 and all(set(s) == RR.STATEMENT_KEYS for s in sts)
    rows = A1.ledger_fields([json.loads(l) for l in lines])
    assert all(set(r) == set(S.LEDGER_FIELDS_RIP4) for r in rows.values()) and len(S.LEDGER_FIELDS_RIP4) == 10


@pytest.mark.parametrize("extra", [{"delta": 0.01}, {"kappa": 1.5}, {"asset": 0}, {"epoch": "e1"}])
def test_params_fixed_refuses_any_extra_key(tmp_path, extra):
    vault, cl, CK, _ = _setup(tmp_path)
    with pytest.raises(GateError):
        _commit(vault, cl, CK, str(uuid.uuid4()), 1.0, **extra)


def test_params_fixed_needs_vault_commitment_and_no_rotation(tmp_path):
    vault, cl, CK, _ = _setup(tmp_path)
    fam = str(uuid.uuid4())
    with pytest.raises(GateError):
        cl.commit("params_fixed", sign("cust", CK, {"action": "params_fixed", "nonce": uuid.uuid4().hex,
                                                     "family": fam, "params_commitment": "0" * 64}))
    com = _commit(vault, cl, CK, fam, 2.0)
    with pytest.raises(GateError, match="no parameter rotation"):
        cl.commit("params_rotated", sign("cust", CK, {"action": "params_rotated", "nonce": uuid.uuid4().hex,
                                                       "family": fam, "params_commitment": com}))
    with pytest.raises(GateError):
        vault.set_kappa(fam, 3.0)                            # one κ per family


@pytest.mark.parametrize("bad", [0.0, -1.0, float("inf"), float("nan"), 1, True])
def test_set_kappa_refuses_bad_values(tmp_path, bad):
    vault = RR.Rip4Vault(tmp_path / "v.bin", os.urandom(32))
    with pytest.raises(GateError):
        vault.set_kappa("f", bad)


def test_commitment_recomputes_from_export_and_mismatch_is_caught(tmp_path):
    vault, cl, CK, led = _setup(tmp_path)
    fams = [str(uuid.uuid4()) for _ in range(4)]
    for f in fams:
        _commit(vault, cl, CK, f, math.exp(random.uniform(-2, 2)))
    exp = {f: {"kappa_hex": float(vault.kappa_record(f)["kappa"]).hex(), "salt": vault.kappa_record(f)["salt"]}
           for f in fams}
    lines = led.read_text().splitlines()
    assert RR.check_export(exp, lines)["pass"] is True
    bad = json.loads(json.dumps(exp))
    bad[fams[0]]["kappa_hex"] = (float.fromhex(bad[fams[0]]["kappa_hex"]) * (1 + 1e-15)).hex()
    assert RR.check_export(bad, lines)["mismatch"] == [fams[0]]
    del bad[fams[1]]
    assert RR.check_export(bad, lines)["same_set"] is False


def test_ledger_scan_finds_no_secret_and_catches_a_planted_one(tmp_path):
    vault, cl, CK, led = _setup(tmp_path)
    kap, fams = [], [str(uuid.uuid4()) for _ in range(20)]
    for f in fams:
        k = math.exp(random.uniform(-2, 2))
        kap.append(k)
        _commit(vault, cl, CK, f, k)
    sec = {"kappa": kap, "salt": [vault.kappa_record(f)["salt"] for f in fams], "seed": [random.getrandbits(64)]}
    assert rip1.scan_ledger(led.read_bytes(), sec, [])["pass"] is True
    planted = led.read_bytes().rstrip(b"\n") + b"\n" + json.dumps({"payload": {"x": kap[3].hex()}}).encode()
    r = rip1.scan_ledger(planted, sec, [])
    assert r["pass"] is False and r["hits"] == {"kappa": 1}


def test_data_released_shape(tmp_path):
    vault, cl, CK, _ = _setup(tmp_path)
    with pytest.raises(GateError):
        cl.commit("data_released", sign("cust", CK, {"action": "data_released", "nonce": "n1",
                                                      "released_files": {"a.npz": "x"}}))
    cl.commit("data_released", sign("cust", CK, {"action": "data_released", "nonce": "n2",
                                                  "released_files": {"a.npz": "a" * 64}}))
    with pytest.raises(GateError):
        cl.commit("data_released", sign("cust", CK, {"action": "data_released", "nonce": "n3",
                                                      "released_files": {"a.npz": "b" * 64}}))


# ---------------- C4: order layer ----------------
def test_order_reproducible_and_complete():
    for w in S.WORLDS:
        for s in S.SCENARIOS:
            a, b = RR.slot_order(w, s), RR.slot_order(w, s)
            assert a == b
            assert sorted(a) == sorted((p, c) for p in ("test", "dev") for c in range(16) for _ in range(RR.FPC[s]))
    assert RR.slot_order("W1", "ind") != RR.slot_order("W2", "ind") != RR.slot_order("W1", "g4")
    assert RR.slot_order("W1", "ind", base=RR.BUILD_BASE) != RR.slot_order("W1", "ind")


def test_counts_c6():
    per_world = sum(16 * RR.FPC[s] for s in S.SCENARIOS)
    assert per_world == 640 and 2 * per_world == 1280                       # test; the dev ledger the same


def test_seed_registration_c1():
    assert R._registered_set_of(6461) is None
    assert not any(a <= 6461 <= b for a, b in R.SPENT_SEEDS.values())
    assert RR.BUILD_BASE == D.HOLDOUT_BASE == 6453 and RR.TEST_BASE == 6461


def test_seed_manifest_records_values():
    m = RR.seed_manifest()
    assert m["manifest"]["assets"] == R.reid.ASSETS and len(m["sha256"]) == 64
    assert m == RR.seed_manifest()


# ---------------- C4: released files, regeneration ----------------
def _test_set(rng):
    test = {}
    for w in S.WORLDS:
        for s in S.SCENARIOS:
            test[(w, s)] = [(str(uuid.uuid4()), R.CLASSES[rng.randrange(16)],
                             [rng.getrandbits(64) for _ in range(D.G[s])], math.exp(rng.uniform(-2, 2)))
                            for _ in range(1)]
    return test


def test_released_files_regenerate_byte_identical(tmp_path):
    rng = random.Random(5)
    test = _test_set(rng)
    sha = RR.write_released(tmp_path / "data", test)
    assert set(sha) == {f"data_{c}_{w}.npz" for c in S.CANDS for w in S.WORLDS}
    exp = {f: {"label": list(c), "seeds": [str(x) for x in sd], "kappa_hex": k.hex()}
           for blk in test.values() for f, c, sd, k in blk}
    r = RR.regenerate_check(tmp_path / "data", exp, sha)
    assert r["identical"] is True and r["files"] == 4
    f0 = next(iter(exp))
    exp[f0]["seeds"][0] = str(int(exp[f0]["seeds"][0]) ^ 1)                 # one bit of one seed
    assert RR.regenerate_check(tmp_path / "data", exp, sha)["identical"] is False


def test_m2w2_is_kappa_times_blr_on_the_same_paths(tmp_path):
    rng = random.Random(9)
    test = _test_set(rng)
    RR.write_released(tmp_path / "d", test)
    for w in S.WORLDS:
        zb, zm = np.load(tmp_path / "d" / f"data_B-LR_{w}.npz"), np.load(tmp_path / "d" / f"data_M2w2_{w}.npz")
        for s in S.SCENARIOS:
            assert list(zb[f"F_{s}"]) == list(zm[f"F_{s}"])
            k = test[(w, s)][0][3]
            assert np.array_equal(zm[f"X_{s}"], k * zb[f"X_{s}"])
            assert zb[f"X_{s}"].shape[-1] == 511


# ---------------- attacker output validation ----------------
def _obj(fams):
    pred = {s: {e: {f: [0, 0] for f in fams[s]} for e in S.entries(s)} for s in S.SCENARIOS}
    return {"cand": "B-LR", "world": "W1", "probes": {"all_pass": True}, "predictions": pred,
            "inputs_sha256": {"a": "x"}, "unsaturation": {}}


def test_validate_predictions_strict():
    fams = {s: [f"{s}{i}" for i in range(3)] for s in S.SCENARIOS}
    kw = dict(cand="B-LR", world="W1", fams=fams, inputs_sha256={"a": "x", "input.json": "y"})
    RR.validate_predictions(_obj(fams), **kw)
    for mut in (lambda o: o.update(extra=1), lambda o: o["predictions"]["g16"].pop("A9"),
                lambda o: o["predictions"]["ind"].update({"A4a": {}}), lambda o: o.update(world="W2"),
                lambda o: o["probes"].update(all_pass=False), lambda o: o["predictions"]["g4"]["A6"].pop("g40"),
                lambda o: o["predictions"]["g4"]["A6"].update({"g40": [4, 0]}),
                lambda o: o["predictions"]["g4"]["A6"].update({"g40": [0.0, 0]}),
                lambda o: o.update(inputs_sha256={"a": "z"})):
        o = _obj(fams)
        mut(o)
        with pytest.raises(RuntimeError):
            RR.validate_predictions(o, **kw)


# ---------------- C3: A5 ----------------
def test_a5_entries_and_comb_formula():
    rng = random.Random(3)

    def row(i):
        return {f: (i if f == "entry.seq" else rng.random()) for f in S.LEDGER_FIELDS_RIP4}
    dev_rows = [row(i) for i in range(64)]
    dev_lab = [R.CLASSES[i % 16] for i in range(64)]
    mk = lambda: [float(x) for x in np.random.default_rng(rng.getrandbits(32)).standard_normal(40)]  # noqa: E731
    dev_feats = [([A1.reid.features(mk())], c) for c in R.CLASSES for _ in range(2)]
    tf = [[mk()] for _ in range(5)]
    P = AT.a5(tf, [row(100 + i) for i in range(5)], dev_rows, dev_lab, dev_feats)
    assert set(P) == {"A5-all", "A5-comb"} | {f"A5-f:{f}" for f in S.LEDGER_FIELDS_RIP4}
    assert all(len(v) == 5 for v in P.values())
    with pytest.raises(ValueError):
        AT.a5(tf, [dict(row(1), extra=1)] * 5, dev_rows, dev_lab, dev_feats)


# ---------------- G4-5 isolation record ----------------
def _rec(seq, kind, st):
    return json.dumps({"seq": seq, "kind": kind, "payload": {"statement_hex": json.dumps(st).encode().hex()}})


def test_isolation_record_requires_reads_after_seal_by_operator():
    ok = [_rec(1, "submissions_sealed", {"family": "f"}), _rec(2, "access_logged", {"item": "truth:f", "requester": "op"})]
    assert RR._isolation_record(None, ok, 1)["pass"] is True
    early = [_rec(1, "access_logged", {"item": "truth:f", "requester": "op"}), _rec(2, "submissions_sealed", {"family": "f"})]
    assert RR._isolation_record(None, early, 2)["pass"] is False
    other = [_rec(1, "submissions_sealed", {"family": "f"}), _rec(2, "access_logged", {"item": "truth:f", "requester": "chk"})]
    assert RR._isolation_record(None, other, 1)["pass"] is False


# ---------------- authorisation ----------------
def test_registered_run_refused_without_recorded_authorisation(tmp_path):
    with pytest.raises(SystemExit):
        rip4_auth.check_authorisation(RR.ROOT, None)
    with pytest.raises(SystemExit):
        rip4_auth.check_authorisation(RR.ROOT, "DEC-999")             # no RIP-4 registry exists at the BUILD


def test_rip4_heading_parser():
    sid = "DEC-201"
    txt = f"# x\n## Founder authorisation {sid} — RIP-4 RUN\nscope sha256: abc\n## next\n"
    assert rip4_auth.decision_section(txt, sid).endswith("scope sha256: abc")
    assert rip4_auth.decision_section(txt + f"## Founder authorisation {sid} — RIP-4 RUN again\n", sid) is None
    assert rip4_auth.decision_section(txt.replace("RIP-4", "RIP-3"), sid) is None   # a RIP-3 heading never opens RIP-4


# ---------------- H4-3 ----------------
def test_h43_uses_a9_only():
    rng = np.random.default_rng(1)
    labels = [R.CLASSES[i % 16] for i in range(32)]

    def cell(acc9, others_right=False):
        pred = {e: [labels[i if others_right else (i + 1) % 32] for i in range(32)] for e in S.entries("g16")}
        pred["A9"] = [labels[i] if rng.random() < acc9 else labels[(i + 1) % 32] for i in range(32)]
        return {"pred": pred, "labels": labels}
    cw = {"B-LR": cell(1.0), "M2w2": cell(0.0, others_right=True)}
    r = S.h43(cw, "W1", b=200)
    assert r["diff"] == pytest.approx(1.0) and r["lower_above_zero"] is True
    assert S.h41(cw, "W1", b=200)["diff"] == pytest.approx(0.0)            # the maximum over all entries differs
