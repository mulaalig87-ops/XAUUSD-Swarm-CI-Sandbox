"""RIP-4 custody side: CSPRNG families in a vault, signed ledger, four isolated attacker runs, seal, reveal, export,
scoring. SYNTHETIC ONLY. Requires root on Linux (RIP-1 isolation; OD-S9-30: inside a Linux VM on the founder's
computer).

Design: docs/research/RIP4_DESIGN_v0.4.1.md (FROZEN, OD-S9-29/30) and docs/research/RIP4_FL058_ADDENDUM.md (C1–C6,
OD-S9-31). The isolation itself is RIP-1's, reused unchanged: `rip1.sandbox_run` (unshare + setpriv to a separate
uid, read-only inputs and code, no network), `rip1.read_output`, `rip1.scan_ledger`, `rip1_attack.probes`.

Order of a run (C4; reviewer controls on C4):
 1. families (order from 6461; content from the CSPRNG) -> vault (AES-GCM, key only in this process) + one signed
    `kappa_committed` ledger statement per family (no Δ, no κ, no label);
 2. released data files (np.save, byte-deterministic) -> one signed `data_released` statement with their sha256;
 3. `vault_verified` (vault ciphertext sha256 over every commitment) BEFORE any attacker runs or any seal;
 4. ledger snapshot + byte scan + field schema (G4-4);
 5. four sandbox runs (C5) -> predictions validated, attested;
 6. seal per test family (court operator), then the truth through the logged after-seal path;
 7. custody export (κ, salt, path seeds, labels) written only now, after isolation, seal and reveal;
 8. regeneration check (byte-identical data files), utility (C1), scoring (rip4_score), outcome.
Registered seeds (6461 and 6469 / 6470 / 6476) are used only under a recorded founder RUN authorisation
(`authorisation` argument, checked by `rip4_auth`); no such authorisation exists at the BUILD.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import secrets
import shutil
import sys
import uuid
from pathlib import Path

import numpy as np

from . import reid
from . import rip1
from . import rip1_attack as A1
from . import rip3 as R
from . import rip4_data as D
from . import rip4_score as S
from .custody import CustodyLayer, GateError, Vault, commitment, request
from .numeric import finite_real

ROOT = Path(__file__).resolve().parents[2]
TEST_BASE = 6461                          # §6.1, registered
FPC = {"ind": 25, "g4": 10, "g16": 5}     # §3, C6: per class, per world
WORLDS, SCENS, CANDS = S.WORLDS, S.SCENARIOS, S.CANDS
CLASSES = A1.CLASSES
PKG_FILES = ("reid.py", "representations.py", "numeric.py", "rip1_attack.py", "rip2.py", "rip3.py",
             "rip4_a9.py", "rip4_data.py", "rip4_attack.py", "rip4_score.py")
STATEMENT_KEYS = {"action", "family", "nonce", "params_commitment"}      # C2


# ---------------- vault and custody layer for κ (no Δ in the ledger: design §2, §4.4; C2) ----------------
class Rip4Vault(Vault):
    def set_kappa(self, family: str, kappa: float) -> str:
        """Stores κ and a fresh 16-byte salt; returns commitment({"kappa": κ}, salt) (C2)."""
        if not isinstance(kappa, float) or not finite_real(kappa) or not kappa > 0:
            raise GateError("kappa must be a positive finite float")
        if self._d["params"].get(family):
            raise GateError("kappa already stored for this family")
        salt = os.urandom(16)
        com = commitment({"kappa": kappa}, salt)
        self._d["params"][family] = {com: {"kappa": kappa, "salt": salt.hex()}}
        self._save()
        return com

    def kappa_record(self, family: str) -> dict:
        (com, p), = self._d["params"][family].items()
        return {"commitment": com, "kappa": p["kappa"], "salt": p["salt"]}


class Rip4CustodyLayer(CustodyLayer):
    """CustodyLayer with the RIP-4 rule for `params_fixed` (C2: statement keys exactly {action, family, nonce,
    params_commitment}; no Δ, no κ, no label) and one added kind, `data_released` (C4). RIP-1's CustodyLayer itself
    is unchanged; rotation is refused (no epochs in RIP-4)."""
    KINDS = CustodyLayer.KINDS + ("data_released",)

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.released = None

    def validate(self, kind, p):
        if kind == "params_fixed":
            st = self._signed_by_role(p, "custody", "params_fixed")
            if set(st) != STATEMENT_KEYS:
                raise GateError(f"RIP-4 params_fixed keys must be exactly {sorted(STATEMENT_KEYS)} (C2)")
            com = st["params_commitment"]
            if not (isinstance(com, str) and len(com) == 64 and all(c in "0123456789abcdef" for c in com)):
                raise GateError("commitment must be 64 lowercase hex")
            self._vault_needed(st["family"], com)
            if st["family"] in self.families:
                raise GateError("family already committed")
        elif kind == "params_rotated":
            raise GateError("RIP-4 has no parameter rotation")
        elif kind == "data_released":
            st = self._signed_by_role(p, "custody", "data_released")
            files = st.get("released_files")
            if set(st) != {"action", "nonce", "released_files"} or not isinstance(files, dict) or not files or any(
                    not (isinstance(v, str) and len(v) == 64) for v in files.values()):
                raise GateError("data_released carries only the sha256 of every released file")
            if self.released is not None:
                raise GateError("data already released")
        else:
            super().validate(kind, p)

    def apply(self, kind, p):
        st = json.loads(bytes.fromhex(p["statement_hex"]))
        if kind == "params_fixed":
            self.families[st["family"]] = {"commitment": st["params_commitment"], "delta": None, "epoch": None,
                                           "history": [st["params_commitment"]]}
        elif kind == "data_released":
            self.released = st
        else:
            super().apply(kind, p)


# ---------------- order (C4 layer 1) ----------------
def slot_order(world: str, scenario: str, base: int = TEST_BASE, fpc: dict | None = None) -> list:
    """C4: per (w, s), the slots [(part, class_id) …] — test then dev-ledger, class order, FPC per class — permuted
    by Generator(PCG64(SeedSequence(6461, spawn_key=(w, s, 0))))."""
    fpc = fpc or FPC
    slots = [(part, ci) for part in ("test", "dev") for ci in range(len(CLASSES)) for _ in range(fpc[scenario])]
    ss = np.random.SeedSequence(entropy=base, spawn_key=(D.WORLD_CODE[world], D.SCEN_CODE[scenario], 0))
    perm = np.random.Generator(np.random.PCG64(ss)).permutation(len(slots))
    return [slots[int(i)] for i in perm]


# ---------------- released data (byte-deterministic files) ----------------
def write_released(data_dir: Path, test: dict) -> dict:
    """data_dir/data_<cand>_<world>.npz (np.savez, uncompressed; zip entries dated 1980-01-01 by zipfile, so the bytes
    depend on the content only): X_<s> (units × g × 511 float64) and F_<s> (family ids, same order).
    test[(w, s)] = [(family, class, seeds, kappa)] in release order. Returns {file name: sha256}."""
    out = {}
    data_dir.mkdir(parents=True, exist_ok=True)
    for cand in CANDS:
        for w in WORLDS:
            arrs = {}
            for s in SCENS:
                rows = test[(w, s)]
                arrs[f"F_{s}"] = np.array([f for f, *_ in rows], dtype="<U36")
                arrs[f"X_{s}"] = np.array([[D.released(cand, w, tuple(cls), random.Random(int(sd)), kap)
                                            for sd in seeds] for _, cls, seeds, kap in rows], dtype=np.float64)
            name = f"data_{cand}_{w}.npz"
            np.savez(data_dir / name, **arrs)
            out[name] = rip1._sha_file(data_dir / name)
    return out


def regenerate_check(data_dir: Path, export: dict, released_sha: dict) -> dict:
    """C4 control: rebuild every data file from the custody export alone (seeds as decimal text -> int, κ as
    float.hex) in the released order, and compare the file sha256 with the data_released record."""
    tmp = data_dir.parent / "regen"
    if tmp.exists():
        shutil.rmtree(tmp)
    test = {}
    for w in WORLDS:
        z = np.load(data_dir / f"data_{CANDS[0]}_{w}.npz")
        for s in SCENS:
            test[(w, s)] = [(str(f), tuple(export[str(f)]["label"]), [int(x) for x in export[str(f)]["seeds"]],
                             float.fromhex(export[str(f)]["kappa_hex"])) for f in z[f"F_{s}"]]
    got = write_released(tmp, test)
    diff = sorted(k for k in released_sha if got.get(k) != released_sha[k])
    shutil.rmtree(tmp)
    return {"files": len(released_sha), "identical": not diff and set(got) == set(released_sha), "differ": diff}


def check_export(export: dict, ledger_lines: list) -> dict:
    """C4 control: each exported κ + salt recomputes the family's ledger commitment; every committed family is in
    the export and no other."""
    led = {}
    for ln in ledger_lines:
        r = json.loads(ln)
        if r.get("kind") == "params_fixed":
            st = json.loads(bytes.fromhex(r["payload"]["statement_hex"]))
            led[st["family"]] = st["params_commitment"]
    bad = sorted(f for f, e in export.items()
                 if led.get(f) != commitment({"kappa": float.fromhex(e["kappa_hex"])}, bytes.fromhex(e["salt"])))
    return {"families": len(export), "same_set": set(led) == set(export), "mismatch": bad,
            "pass": set(led) == set(export) and not bad}


# ---------------- attacker output ----------------
OUT_KEYS = {"cand", "world", "probes", "predictions", "inputs_sha256", "unsaturation"}


def validate_predictions(obj: dict, *, cand: str, world: str, fams: dict, inputs_sha256: dict) -> None:
    """Strict schema (as rip1.validate_predictions): exact keys, probes passed, the exact §4.4 entries per scenario,
    one prediction per test family, labels in range."""
    if set(obj) != OUT_KEYS:
        raise RuntimeError(f"unexpected output keys {sorted(obj)}")
    if obj["cand"] != cand or obj["world"] != world:
        raise RuntimeError("output names another run")
    if obj["probes"].get("all_pass") is not True:
        raise RuntimeError("isolation probes did not all pass")
    if obj["inputs_sha256"] != {k: v for k, v in inputs_sha256.items() if k != "input.json"}:
        raise RuntimeError("attacker hashed different inputs")
    if set(obj["predictions"]) != set(SCENS):
        raise RuntimeError("scenarios differ")
    for s, atts in obj["predictions"].items():
        if set(atts) != set(S.entries(s)):
            raise RuntimeError(f"{s}: entries differ from design §4.4: {sorted(set(atts) ^ set(S.entries(s)))}")
        for att, pred in atts.items():
            if set(pred) != set(fams[s]) or len(pred) != len(fams[s]):
                raise RuntimeError(f"{att}/{s}: families differ")
            for lab in pred.values():
                if not (isinstance(lab, list) and len(lab) == 2 and all(type(v) is int for v in lab)
                        and 0 <= lab[0] < reid.K and 0 <= lab[1] < reid.P):
                    raise RuntimeError(f"{att}/{s}: malformed label {lab!r}")


def _prepare_code(base: Path) -> Path:
    code = base / "code"
    (code / "xauusd_swarm").mkdir(parents=True)
    for f in PKG_FILES:
        shutil.copy(ROOT / "src" / "xauusd_swarm" / f, code / "xauusd_swarm" / f)
    (code / "xauusd_swarm" / "__init__.py").write_text("")
    shutil.copy(ROOT / "scripts" / "rip4_attacker.py", code / "rip4_attacker.py")
    rip1._readonly_tree(code)
    return code


def code_sha(code: Path) -> dict:
    return rip1._tree_sha(code / "xauusd_swarm") | {"rip4_attacker.py": rip1._sha_file(code / "rip4_attacker.py")}


def seed_manifest() -> dict:
    """§6 (R2-3): the values of reid.ASSETS / reid.PERIODS behind the class codes, and the seed map with counts per
    class; its sha256 is recorded before any test data are generated."""
    m = {"assets": reid.ASSETS, "periods": reid.PERIODS, "classes": [list(c) for c in CLASSES],
         "bases": {"dev": D.DEV_BASE, "holdout": D.HOLDOUT_BASE, "test_order": TEST_BASE,
                   "h41": S.SEED_H41, "g42": S.SEED_G42},
         "test_families_per_class": FPC, "e1_x1_per_class": D.E1_PER_CLASS_X1, "e1_mults": list(D.E1_MULTS),
         "a9_series_per_class": D.A9_SERIES_PER_CLASS, "n_prices": D.N_PRICES, "n_released": D.N_RELEASED}
    blob = json.dumps(m, sort_keys=True, default=str).encode()
    return {"manifest": m, "sha256": hashlib.sha256(blob).hexdigest()}


# ---------------- scoring (custody side, after the reveal) ----------------
def score(preds: dict, labels: dict, fams: dict, util: dict, scan_pass: bool, isolation: dict, cv1: dict,
          b: int = S.B) -> dict:
    """preds[(cand, w)][s] = {entry: {family: [a, p]}}; labels[family] = (a, p); fams[(w, s)] = family order."""
    cells = {}
    for c in CANDS:
        for w in WORLDS:
            for s in SCENS:
                fs = fams[(w, s)]
                cells[(c, w, s)] = {"pred": {e: [tuple(preds[(c, w)][s][e][f]) for f in fs] for e in S.entries(s)},
                                    "labels": [tuple(labels[f]) for f in fs]}
    points = {f"{c}|{w}|{s}": S.point(cells[(c, w, s)], s) for c in CANDS for w in WORLDS for s in SCENS}
    g42 = S.g42(cells, b)
    h41, h41p, h43 = {}, {}, {}
    for w in WORLDS:
        cw = {c: cells[(c, w, "g16")] for c in CANDS}
        h41[w] = S.h41(cw, w, b=b, return_rng=True)
        util["intervals"][w] = util["interval_fn"](w, h41[w].pop("_rng"))
        h41p[w] = S.h41(cw, w, drop_a9=True, b=b)
        h43[w] = S.h43(cw, w, b=b)
    gates = {"G4-1": all(v == "ok" for v in cv1.values()), "G4-2": g42["pass"],
             "G4-3": all(util["cv4"][w]["pass"] for w in WORLDS), "G4-4": bool(scan_pass),
             "G4-5": bool(isolation["pass"])}
    h42 = {w: all(util["floors"][w].values()) for w in WORLDS}
    out = S.outcome(gates, {w: h41[w]["holds"] for w in WORLDS}, {w: h41p[w]["holds"] for w in WORLDS}, h42)
    return {"points": points, "G4-2": g42, "H4-1": h41, "H4-1_without_A9": h41p, "H4-3": h43, "H4-2": h42,
            "gates": gates, "outcome": out}


def utility(base: int, b: int = S.B) -> dict:
    """C1: same pairs, same order, same truth for B-LR and M2w2; floors on the point means (v0.6 §7.2); C-V4 on B-LR
    per world; intervals from the H4-1 generator after its replicates (filled in by score())."""
    u, truth, cv1 = {}, {}, {}
    for w in WORLDS:
        try:
            truth[w] = R.truth_job(base, w, D.N_PRICES)
            for c in CANDS:
                u[(c, w)] = R.utility_job(c, w, D.N_PRICES, base, truth[w])
            cv1[f"utility|{w}"] = "ok"
        except R.WorldError as e:
            cv1[f"utility|{w}"] = f"FAIL: {e}"
    res = {"floors": {}, "cv4": {}, "summary": {}, "intervals": {}, "paired_sequences_equal": {}}
    for w in WORLDS:
        if (CANDS[0], w) not in u:
            res["floors"][w] = {"generator_failure": False}
            res["cv4"][w] = {"pass": False, "reason": cv1[f"utility|{w}"]}
            continue
        ub, um = u[("B-LR", w)], u[("M2w2", w)]
        res["paired_sequences_equal"][w] = [r["class"] for r in ub["families"]] == [r["class"] for r in um["families"]]
        nb = list(range(len(ub["families"])))
        sm = R.utility_summary(um, ub, [nb])               # point means; the one 'set' is the identity resample
        sb = R.utility_summary(ub, None, [nb])
        res["floors"][w] = sm["floors"]
        res["summary"][w] = {"M2w2": {k: v[0] if isinstance(v, tuple) else v for k, v in sm.items()
                                      if k not in ("floors", "B_LR")}, "B-LR_reference": sm["B_LR"]}
        res["cv4"][w] = {"uact_null": sb["uact_null"][0], "limit": R.SPEC["uact_null_limit"],
                         "pass": sb["uact_null"][0] <= R.SPEC["uact_null_limit"],
                         "uevent_null_flag": sb["uevent_flag_null"][0], "rip2_reference": 0.072}

    def interval_fn(w, rng):
        if (CANDS[0], w) not in u:
            return None
        labels = [tuple(r["class"]) for r in u[("B-LR", w)]["families"]]
        sets = R.bootstrap_sets(labels, b, rng)
        return {c: {k: R.ci_of_mean(np.array([float(r[k]) for r in u[(c, w)]["families"]]), sets)
                    for k in ("uact_planted", "uact_null", "uevent_success", "uevent_flag_null")
                    if k in u[(c, w)]["families"][0]} for c in CANDS}
    res["interval_fn"] = interval_fn
    res["cv1"] = cv1
    return res


# ---------------- the run ----------------
BUILD_BASE = D.HOLDOUT_BASE            # design §6: 6453, BUILD checks only (order and utility in a BUILD rehearsal)


def _isolation_record(cl, ledger_lines, sealed_seq):
    """G4-5: (a) no access_logged record before the first seal and none by the attacker's identity ('chk' never
    requests); (b) every truth read is by the court operator, after that family's seal."""
    recs = []
    for ln in ledger_lines:
        r = json.loads(ln)
        recs.append((r, json.loads(bytes.fromhex(r["payload"]["statement_hex"])) if "statement_hex" in r["payload"] else {}))
    seq_seal = {st["family"]: r["seq"] for r, st in recs if r["kind"] == "submissions_sealed"}
    bad = []
    for r, st in recs:
        if r["kind"] == "access_logged":
            fam = st["item"][6:] if str(st.get("item", "")).startswith("truth:") else None
            if st.get("requester") != "op" or fam is None or fam not in seq_seal or r["seq"] < seq_seal[fam]:
                bad.append(r["seq"])
    return {"truth_reads": sum(1 for ln in ledger_lines if json.loads(ln)["kind"] == "access_logged"),
            "reads_not_after_seal_or_not_operator": bad, "first_seal_seq": sealed_seq, "pass": not bad}


def run(out: Path, base: Path = Path("/srv/rip4"), *, authorisation: str | None = None, sizes: dict | None = None,
        b: int = S.B) -> dict:
    """The RIP-4 RUN (needs root; Linux). With `authorisation`: order base 6461, verified by rip4_auth (no entry
    exists at the BUILD). Without it: a BUILD rehearsal on base 6453 (design §6, BUILD checks only), where `sizes`
    may shrink the test families per class, the development sets and the utility pairs; the result is marked
    'rehearsal' and is never a RIP-4 result."""
    import time
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from .charter import Governance
    from .ledger import AnchorStore, Ledger
    from .identity import public_hex, sign
    if os.geteuid() != 0:
        raise SystemExit("RIP-4 needs root (isolation boundary, RIP-1 §3.7)")
    t0 = time.time()
    if authorisation is not None:
        if sizes:
            raise SystemExit("the registered run uses the design sizes only")
        from . import rip4_auth
        auth = rip4_auth.verify(ROOT, authorisation)
        order_base, mode = TEST_BASE, "registered"
    else:
        auth, order_base, mode = None, BUILD_BASE, "rehearsal"
    sizes = dict(sizes or {})
    fpc = {**FPC, **sizes.get("fpc", {})}
    manifest = seed_manifest()
    sysrnd = secrets.SystemRandom()
    pw = rip1.ensure_user()
    if base.exists():
        shutil.rmtree(base)
    cust = base / "custody"
    for d in (cust / "led", cust / "anc"):
        d.mkdir(parents=True)
    os.chmod(base, 0o711)
    os.chmod(cust, 0o700)

    # ---- identities, vault (key only in memory), ledger ----
    key = os.urandom(32)
    vault = Rip4Vault(cust / "vault.bin", key)
    FK, CK, OK, QK = (Ed25519PrivateKey.generate() for _ in range(4))
    F = lambda a, **kw: sign("founder", FK, {"action": a, "nonce": uuid.uuid4().hex, **kw})   # noqa: E731
    cl = Rip4CustodyLayer(vault, identity="cust", key=CK)
    g = Governance(FK.public_key(), Ledger(cust / "led" / "ledger.jsonl", anchors=AnchorStore(cust / "anc" / "a.jsonl")),
                   extensions=[cl])
    for ident, k in (("cust", CK), ("op", OK), ("chk", QK)):
        g.register_key(F("register_key", identity=ident, public_key_hex=public_hex(k.public_key())))
    for role, h in (("custody", "cust"), ("court_operator", "op"), ("reid_checker", "chk")):
        cl.commit("role_assigned", F("assign_role", role=role, holder=h))

    # ---- families: order from the seed (C4 layer 1), content from the CSPRNG (layer 2) ----
    test, dev_labels, order, secret_values = {}, {}, {}, {"kappa": [], "salt": [], "seed": [], "key": [key.hex()]}
    for w in WORLDS:
        for s in SCENS:
            sl = slot_order(w, s, order_base, fpc)
            order[f"{w}|{s}"] = [[p_, ci_] for p_, ci_ in sl]
            test[(w, s)], dev_labels.setdefault(w, {})[s] = [], {}
            for part, ci in sl:
                cls = CLASSES[ci]
                fam = str(uuid.uuid4())
                kap = math.exp(sysrnd.uniform(-D.KAPPA_W, D.KAPPA_W))
                com = vault.set_kappa(fam, kap)
                cl.commit("params_fixed", sign("cust", CK, {"action": "params_fixed", "nonce": uuid.uuid4().hex,
                                                             "family": fam, "params_commitment": com}))
                secret_values["kappa"].append(kap)
                secret_values["salt"].append(vault.kappa_record(fam)["salt"])
                if part == "dev":
                    dev_labels[w][s][fam] = list(cls)
                    continue
                seeds = [sysrnd.getrandbits(64) for _ in range(D.G[s])]
                vault.store_truth(fam, {"asset": cls[0], "period": cls[1], "seeds": [str(x) for x in seeds]})
                secret_values["seed"] += seeds
                test[(w, s)].append((fam, cls, seeds, kap))

    # ---- released data, data_released, vault check (before any attacker) ----
    data_dir = cust / "data"
    cv1 = {}
    try:
        released_sha = write_released(data_dir, test)
        cv1["test_data"] = "ok"
    except R.WorldError as e:                          # G4-1: a generator failure is reported, the run stops
        return {"experiment": "RIP-4", "mode": mode, "outcome": "R4-INVALID", "gates": {"G4-1": False},
                "failure": f"test data generator: {e}"}
    cl.commit("data_released", sign("cust", CK, {"action": "data_released", "nonce": uuid.uuid4().hex,
                                                  "released_files": released_sha}))
    vault_sha_pre = vault.ciphertext_sha256()
    cl.commit("vault_verified", sign("cust", CK, {
        "action": "vault_verified", "nonce": uuid.uuid4().hex, "check_id": "pre-attack", "result": "ok",
        "vault_ciphertext_sha256": vault_sha_pre,
        "commitments": [f"{f}:{c}" for f, d in cl.families.items() for c in d["history"]]}))
    snap = cust / "ledger_snapshot.jsonl"
    shutil.copy(cust / "led" / "ledger.jsonl", snap)
    snap_rows = A1.ledger_fields([json.loads(ln) for ln in snap.read_text().splitlines()])
    schema_ok = all(set(r) == set(S.LEDGER_FIELDS_RIP4) for r in snap_rows.values())
    st_keys_ok = all(set(json.loads(bytes.fromhex(json.loads(ln)["payload"]["statement_hex"]))) == STATEMENT_KEYS
                     for ln in snap.read_text().splitlines() if json.loads(ln)["kind"] == "params_fixed")
    if not (schema_ok and st_keys_ok):
        raise RuntimeError("ledger snapshot does not expose exactly the 10 fields of design §4.4 (G4-4)")

    # ---- four isolated runs (C5) ----
    code = _prepare_code(base)
    csha = code_sha(code)
    runs, records, logs, inputs_json = {}, {}, {}, {}
    fams = {(w, s): [f for f, *_ in test[(w, s)]] for w in WORLDS for s in SCENS}
    for c in CANDS:
        for w in WORLDS:
            rid = f"{c}_{w}"
            done = [str(base / "runs" / r) for r in runs]
            files = {f"data_{c}_{w}.npz": data_dir / f"data_{c}_{w}.npz", "ledger.jsonl": snap}
            secret_paths = [str(cust), str(cust / "vault.bin"), str(cust / "led"), "/home", "/root", "/tmp", "/mnt",
                            "/var/tmp"] + done
            inp = {"cand": c, "world": w, "dev_labels": dev_labels[w], "secret_paths": secret_paths,
                   "dev_base": D.DEV_BASE, "sizes": {k: v for k, v in sizes.items() if k != "fpc"}}
            fx = rip1.sandbox_run(base=base, rid=rid, view="V1", code=code, script=str(code / "rip4_attacker.py"),
                                  files=files, input_obj=inp, hide_extra=[str(cust)] + done, pw=pw)
            logs[rid] = fx
            if fx["returncode"] != 0 or fx["leftover_processes"] or not fx["inputs_unchanged"]:
                raise RuntimeError(f"attacker {rid} failed: { {k: fx[k] for k in ('returncode', 'stderr_tail')} }")
            obj, osha = rip1.read_output(fx["out_dir"])
            if "aborted" in obj:
                raise RuntimeError(f"isolation probes failed in {rid}: {obj.get('probes')}")
            validate_predictions(obj, cand=c, world=w, fams={s: fams[(w, s)] for s in SCENS},
                                 inputs_sha256=fx["inputs_sha256"])
            runs[rid], inputs_json[rid] = obj, inp
            rec = {"run": rid, "candidate": c, "world": w, "inputs_sha256": fx["inputs_sha256"],
                   "predictions_sha256": osha, "returncode": fx["returncode"], "leftover_processes": 0,
                   "inputs_unchanged": True, "probes_all_pass": True,
                   "probes_sha256": hashlib.sha256(json.dumps(obj["probes"], sort_keys=True).encode()).hexdigest(),
                   "code_sha256": csha, "python": sys.version.split()[0], "numpy": np.__version__}
            blob = json.dumps(rec, sort_keys=True, separators=(",", ":")).encode()
            records[rid] = {"record": rec, "signer": "chk", "signature_hex": QK.sign(blob).hex()}

    # ---- seal (court operator), then truth through the logged after-seal path ----
    sub_blob = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    sub_sha = hashlib.sha256(sub_blob).hexdigest()
    first_seal = len((cust / "led" / "ledger.jsonl").read_text().splitlines())
    labels = {}
    for w in WORLDS:
        for s in SCENS:
            for fam, *_ in test[(w, s)]:
                cl.commit("submissions_sealed", sign("op", OK, {"action": "seal_submissions",
                                                                "nonce": uuid.uuid4().hex, "family": fam,
                                                                "submissions_sha256": sub_sha}))
                t = cl.access(request("op", OK, f"truth:{fam}", "RIP-4 scoring after seal", fam))
                labels[fam] = (t["asset"], t["period"])

    # ---- custody export (after isolation, seal and reveal), checks ----
    export = {}
    for w in WORLDS:
        for s in SCENS:
            for fam, cls, seeds, kap in test[(w, s)]:
                kr = vault.kappa_record(fam)
                export[fam] = {"part": "test", "world": w, "scenario": s, "label": list(cls), "kappa_hex": kap.hex(),
                               "salt": kr["salt"], "seeds": [str(x) for x in seeds]}
            for fam, cls in dev_labels[w][s].items():
                kr = vault.kappa_record(fam)
                export[fam] = {"part": "dev", "world": w, "scenario": s, "label": list(cls),
                               "kappa_hex": float(kr["kappa"]).hex(), "salt": kr["salt"], "seeds": []}
    vault_sha = vault.ciphertext_sha256()
    del key, vault                                    # key discarded: the vault is permanently sealed (as RIP-1)
    led_lines = (cust / "led" / "ledger.jsonl").read_text().splitlines()
    led_bytes = (cust / "led" / "ledger.jsonl").read_bytes()
    exp_check = check_export(export, led_lines)
    regen = regenerate_check(data_dir, export, released_sha)
    scan = rip1.scan_ledger(snap.read_bytes(), secret_values, [])
    scan_final = rip1.scan_ledger(led_bytes, secret_values, [])
    iso = _isolation_record(cl, led_lines, first_seal)
    iso["probes_all_pass"] = all(r["probes"]["all_pass"] for r in runs.values())
    iso["pass"] = iso["pass"] and iso["probes_all_pass"]

    # ---- utility and scoring ----
    util_base = TEST_BASE if mode == "registered" else BUILD_BASE
    saved = R.SPEC["util_fpc"]
    try:
        if "util_fpc" in sizes:
            R.SPEC["util_fpc"] = int(sizes["util_fpc"])
        util = utility(util_base, b)
    finally:
        R.SPEC["util_fpc"] = saved
    cv1.update(util["cv1"])
    preds = {(r["cand"], r["world"]): r["predictions"] for r in runs.values()}
    sc = score(preds, labels, fams, util, scan["pass"] and scan_final["pass"] and exp_check["pass"]
               and regen["identical"] and schema_ok and st_keys_ok, iso, cv1, b)
    util.pop("interval_fn")

    # ---- evidence ----
    out.mkdir(parents=True, exist_ok=True)
    for name in released_sha:
        shutil.copy(data_dir / name, out / name)
    for nm, src in (("ledger.jsonl", snap), ("ledger_final.jsonl", cust / "led" / "ledger.jsonl")):
        import gzip
        with gzip.GzipFile(out / (nm + ".gz"), "wb", mtime=0) as fh:
            fh.write(Path(src).read_bytes())
    for rid, fx in logs.items():
        shutil.copy(Path(fx["out_dir"]) / "predictions.json", out / f"predictions_{rid}.json")
    (out / "submission_records.json").write_text(sub_blob.decode())
    (out / "run_inputs.json").write_text(json.dumps(inputs_json, sort_keys=True))
    (out / "custody_export.json").write_text(json.dumps(export, sort_keys=True))
    (out / "seed_manifest.json").write_text(json.dumps(manifest, sort_keys=True, default=str))
    res = {"experiment": "RIP-4", "design": "RIP4_DESIGN_v0.4.1 + RIP4_FL058_ADDENDUM (OD-S9-29/30/31)",
           "mode": mode, "synthetic_only": True, "authorisation": auth, "order_base": order_base, "bootstrap_b": b,
           "sizes": {"fpc": fpc, **{k: v for k, v in sizes.items() if k != "fpc"}},
           "statement": "family order reproducible from the order seed; family content reproducible from the "
                        "sealed custody export, verified against the ledger commitments and the released-data hashes",
           "order": order, "released_sha256": released_sha, "export_check": exp_check, "regeneration": regen,
           "ledger_scan_snapshot": scan, "ledger_scan_final": scan_final, "ledger_schema_ok": schema_ok,
           "statement_keys_ok": st_keys_ok, "isolation": iso, "c_v1": cv1,
           "utility": {k: v for k, v in util.items() if k != "cv1"}, **sc,
           "vault_ciphertext_sha256_pre_attack": vault_sha_pre, "vault_ciphertext_sha256_final": vault_sha,
           "submissions_sha256": sub_sha, "seed_manifest_sha256": manifest["sha256"],
           "custody_export_sha256": rip1._sha_file(out / "custody_export.json"),
           "attacker_runs": {k: {x: v[x] for x in ("argv", "returncode", "stderr_tail", "leftover_processes",
                                                   "inputs_unchanged")} for k, v in logs.items()},
           "files_sha256": {p.name: rip1._sha_file(p) for p in sorted(out.iterdir()) if p.name != "results.json"},
           "elapsed_s": round(time.time() - t0, 1),
           "environment": {"python": sys.version, "numpy": np.__version__,
                           "code_sha256": {f: rip1._sha_file(ROOT / "src" / "xauusd_swarm" / f)
                                           for f in PKG_FILES + ("rip4_run.py", "rip4_auth.py", "custody.py",
                                                                 "rip1.py")}}}
    (out / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False, default=str))
    return res
