"""RIP-4 BUILD rehearsal on the run host (root, unshare, setpriv): the whole custody chain with the RIP-1 isolation,
on the build hold-out base 6453 at reduced sizes (never a RIP-4 result), plus the negative isolation test (a
deliberate breach must be caught by the probes) and the independent re-score. SYNTHETIC ONLY.
Heavy (Linux only, OD-S9-04); skipped where the host is not root with unshare and setpriv (e.g. GitHub runners)."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ROOT_HOST = bool(sys.platform.startswith("linux") and hasattr(os, "geteuid") and os.geteuid() == 0
                 and shutil.which("unshare") and shutil.which("setpriv"))
SIZES = {"fpc": {"ind": 2, "g4": 1, "g16": 1}, "e1_x1": 64, "a9": 64, "util_fpc": 1}
pytestmark = [pytest.mark.heavy,
              pytest.mark.skipif(not ROOT_HOST, reason="needs root, unshare and setpriv (the run host)")]


@pytest.fixture(scope="module")
def rehearsal(tmp_path_factory):
    from xauusd_swarm import rip4_run as RR
    out = tmp_path_factory.mktemp("rip4_reh")
    res = RR.run(out, Path("/srv/rip4_test"), sizes=SIZES, b=50)
    shutil.rmtree("/srv/rip4_test", ignore_errors=True)
    return out, res


def test_rehearsal_custody_chain(rehearsal):
    out, res = rehearsal
    assert res["mode"] == "rehearsal" and res["order_base"] == 6453 and res["authorisation"] is None
    assert res["regeneration"]["identical"] is True and res["regeneration"]["files"] == 4
    assert res["export_check"]["pass"] is True and res["export_check"]["families"] == 2 * 2 * 16 * (2 + 1 + 1)
    assert res["ledger_scan_snapshot"]["pass"] and res["ledger_scan_final"]["pass"]
    assert res["ledger_scan_snapshot"]["checked"]["kappa"] == 256 and res["ledger_scan_snapshot"]["hits"] == {}
    assert res["statement_keys_ok"] and res["ledger_schema_ok"]
    assert res["isolation"]["pass"] and res["isolation"]["truth_reads"] == 128
    assert set(res["attacker_runs"]) == {"B-LR_W1", "B-LR_W2", "M2w2_W1", "M2w2_W2"}
    assert all(r["returncode"] == 0 and r["inputs_unchanged"] for r in res["attacker_runs"].values())
    assert res["outcome"] in ("R4-INVALID", "R4-NOT-CONFIRMED-UTILITY", "R4-CONFIRMED", "R4-ATTACKER-SENSITIVE",
                              "R4-NOT-CONFIRMED-IDENTITY")
    assert all(res["utility"]["paired_sequences_equal"].values())           # C1: same pairs, same order
    for rid in res["attacker_runs"]:                                       # one snapshot file for all four (C5)
        assert len({json.loads((out / "run_inputs.json").read_text())[r]["dev_base"] for r in res["attacker_runs"]}) == 1
    import numpy as np                                                       # C6: six disjoint blocks, paired
    blocks = {}
    for w in ("W1", "W2"):
        zb, zm = np.load(out / f"data_B-LR_{w}.npz"), np.load(out / f"data_M2w2_{w}.npz")
        for s in ("ind", "g4", "g16"):
            assert list(zb[f"F_{s}"]) == list(zm[f"F_{s}"])
            blocks[(w, s)] = set(map(str, zb[f"F_{s}"]))
    allf = [f for b in blocks.values() for f in b]
    assert len(allf) == len(set(allf)) == 2 * 16 * (2 + 1 + 1)
    dev = {f for w in ("W1", "W2") for s in ("ind", "g4", "g16")
           for f in json.loads((out / "run_inputs.json").read_text())[f"B-LR_{w}"]["dev_labels"][s]}
    assert len(dev) == len(allf) and not dev & set(allf)
    recs = json.loads((out / "submission_records.json").read_text())
    assert len({json.dumps(r["record"]["inputs_sha256"]["ledger.jsonl"]) for r in recs.values()}) == 1


def test_rehearsal_rescore_identical_and_catches_a_change(rehearsal, tmp_path):
    out, _ = rehearsal
    sys.path.insert(0, str(ROOT / "scripts"))
    import rip4_rescore
    assert rip4_rescore.rescore(out)["identical"] is True
    alt = tmp_path / "alt"
    shutil.copytree(out, alt)
    p = alt / "predictions_M2w2_W1.json"
    o = json.loads(p.read_text())
    fam = next(iter(o["predictions"]["g16"]["A9"]))
    a, b = o["predictions"]["g16"]["A9"][fam]
    o["predictions"]["g16"]["A9"][fam] = [(a + 1) % 4, b]
    p.write_text(json.dumps(o, sort_keys=True))
    r = rip4_rescore.rescore(alt)
    assert r["identical"] is False and "predictions_M2w2_W1.json" in r["file_hash_mismatch"]


def test_negative_isolation_breach_is_caught():
    """FL-057 / OD-S9-30 condition: a deliberately breached sandbox (custody folder not hidden and world-readable,
    a readable secret) must make the probes fail; the same set-up with the folder hidden passes."""
    from xauusd_swarm import rip1
    pw = rip1.ensure_user()
    res = {}
    for case in ("breached", "isolated"):
        base = Path(f"/srv/rip4_neg_{case}")
        if base.exists():
            shutil.rmtree(base)
        cust, ind, outd = base / "custody", base / "run" / "in", base / "run" / "out"
        for d in (cust, ind, outd):
            d.mkdir(parents=True)
        (cust / "vault.bin").write_bytes(b"secret")
        (ind / "data.npz").write_bytes(b"x")
        code = base / "code"
        (code / "xauusd_swarm").mkdir(parents=True)
        for f in rip1.PKG_FILES:
            shutil.copy(ROOT / "src" / "xauusd_swarm" / f, code / "xauusd_swarm" / f)
        (code / "xauusd_swarm" / "__init__.py").write_text("")
        (code / "p.py").write_text("import sys, json; sys.path.insert(0, sys.argv[1])\n"
                                   "from xauusd_swarm import rip1_attack as A\n"
                                   f"print(json.dumps(A.probes({[str(cust), str(cust / 'vault.bin')]!r}, "
                                   "in_dir=sys.argv[2], out_dir=sys.argv[3])))\n")
        rip1._readonly_tree(code)
        rip1._readonly_tree(ind)
        os.chmod(base, 0o755)
        os.chmod(base / "run", 0o755)
        if case == "breached":
            os.chmod(cust, 0o755)
            os.chmod(cust / "vault.bin", 0o644)
            hide = [h for h in rip1.HIDE]
        else:
            os.chmod(cust, 0o700)
            hide = rip1.HIDE + [str(cust)]
        os.chown(outd, pw.pw_uid, pw.pw_gid)
        os.chmod(outd, 0o700)
        argv = rip1.sandbox_argv(uid=pw.pw_uid, gid=pw.pw_gid, hide=hide, script=str(code / "p.py"),
                                 args=[str(code), str(ind), str(outd), "V1"], ro=[str(code), str(ind)])
        r = subprocess.run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        shutil.rmtree(base)
        res[case] = json.loads(r.stdout)
    b = res["breached"]
    assert b["all_pass"] is False
    assert b["no_secret_path_readable"] is False and b[f"denied_read:/srv/rip4_neg_breached/custody/vault.bin"] is False
    assert res["isolated"]["all_pass"] is True, {k: res["isolated"][k] for k in res["isolated"]["checks"]
                                                 if res["isolated"][k] is not True}
