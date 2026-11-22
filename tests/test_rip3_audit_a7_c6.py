"""IC3-29 (FD-01-D49): audit items A-7 (the hashed bytes are the evaluated bytes) and C-6 (machine identity).
SYNTHETIC ONLY; no registered seed is used."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from xauusd_swarm import rip3 as R

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


H = _load("test_rip3_hardening_helpers_for_a7_c6", ROOT / "tests" / "test_rip3_run_hardening.py")
no_compute, no_scoring, threads_one = H.no_compute, H.no_scoring, H.threads_one


# ---------------- A-7 ----------------
def test_a7_load_jobs_from_blobs_equals_load_from_the_folder(tmp_path, monkeypatch):
    run = H._run()
    monkeypatch.setitem(R.SPEC, "B", 200)
    out, _, _ = H._smoke_folder(run, tmp_path)
    blobs = run.read_set_files(out, "smoke")
    assert set(blobs) == {p.name for p in out.glob("smoke__*.json")}
    assert R.load_jobs(out, "smoke", blobs=blobs) == R.load_jobs(out, "smoke")


def test_a7_load_jobs_uses_the_given_bytes_not_the_folder(tmp_path, monkeypatch):
    run = H._run()
    monkeypatch.setitem(R.SPEC, "B", 200)
    out, _, _ = H._smoke_folder(run, tmp_path)
    blobs = run.read_set_files(out, "smoke")
    want = R.load_jobs(out, "smoke")
    for p in out.glob("smoke__*.json"):
        p.write_bytes(b"not json")                                # the folder no longer parses
    with pytest.raises(ValueError):
        R.load_jobs(out, "smoke")
    assert want and R.load_jobs(out, "smoke", blobs=blobs) == want


def test_a7_recorded_hashes_are_those_of_the_evaluated_bytes(tmp_path, monkeypatch):
    run = H._run()
    monkeypatch.setitem(R.SPEC, "B", 200)
    out, _, _ = H._smoke_folder(run, tmp_path)
    before = {p.name: H._sha(p.read_bytes()) for p in out.glob("smoke__*.json")}
    H._main(run, monkeypatch, out, "smoke", "--assemble", "--rip2", "")
    res = json.loads((out / "smoke_results.json").read_bytes())
    assert res["jobs_sha256"] == before


def test_a7_a_file_changed_during_the_evaluation_refuses_the_assembly(tmp_path, monkeypatch):
    run = H._run()
    monkeypatch.setitem(R.SPEC, "B", 200)
    out, _, _ = H._smoke_folder(run, tmp_path)
    real = R.evaluate
    target = sorted(out.glob("smoke__*.json"))[0]

    def evaluate_then_change(*a, **k):
        r = real(*a, **k)
        target.write_bytes(target.read_bytes() + b" ")            # another writer, during the evaluation
        return r
    monkeypatch.setattr(R, "evaluate", evaluate_then_change)
    with pytest.raises(SystemExit, match="A-7"):
        H._main(run, monkeypatch, out, "smoke", "--assemble", "--rip2", "")
    assert not (out / "smoke_results.json").exists() and not (out / "smoke_results.sha256").exists()


def test_a7_provenance_check_reads_the_given_bytes(tmp_path, monkeypatch):
    run = H._run()
    out, _, _ = H._smoke_folder(run, tmp_path)
    blobs = run.read_set_files(out, "smoke")
    name = sorted(blobs)[0]
    bad = dict(blobs)
    j = json.loads(bad[name])
    j["provenance"] = {"meta": "smoke_meta_gone.json", "meta_sha256": "0" * 64}
    bad[name] = H._dumps(j)
    m = run.meta("smoke", None)
    m["tree_clean"] = True
    with pytest.raises(SystemExit, match="FL-040"):
        run.check_provenance(out, "smoke", m, False, bad)          # the folder is fine; the given bytes are not
    run.check_provenance(out, "smoke", m, False, blobs)


# ---------------- C-6 ----------------
def test_c6_meta_records_a_stable_one_way_machine_id():
    run = H._run()
    a, b = run.meta("smoke", None)["machine"], run.meta("smoke", None)["machine"]
    assert a == b and set(a) == {"sha256", "source"} and len(a["sha256"]) == 64
    assert a["source"] in ("windows-machineguid", "machine-id", "hostname")
    assert "machine" in run.ENV_KEYS and "machine" in run.EVAL_ENV_KEYS


def test_c6_raw_identifier_is_not_recorded():
    run = H._run()
    raws = []
    for f in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            raws.append(Path(f).read_text(encoding="ascii").strip())
        except OSError:
            pass
    import platform
    raws.append(platform.node())
    blob = json.dumps(run.meta("smoke", None))
    assert not [r for r in raws if r and len(r) >= 6 and r in blob.replace(platform.platform(), "")]


def test_c6_fallback_to_the_host_name(monkeypatch):
    run = H._run()
    monkeypatch.setattr(run.sys, "platform", "linux")
    real = Path.read_text

    def no_id(self, *a, **k):
        if str(self) in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
            raise OSError("absent")
        return real(self, *a, **k)
    monkeypatch.setattr(Path, "read_text", no_id)
    assert run.machine_id()["source"] == "hostname"


def test_c6_metas_from_two_machines_are_not_mixed(tmp_path, monkeypatch):
    run = H._run()
    monkeypatch.setitem(R.SPEC, "B", 200)
    out, name, h = H._smoke_folder(run, tmp_path)
    p = out / "smoke__M1__W2.json"
    j = json.loads(p.read_bytes())
    n2, h2 = H._write_meta(out, H._meta(run, "smoke", machine={"sha256": "1" * 64, "source": "machine-id"}), "2")
    j["provenance"] = {"meta": n2, "meta_sha256": h2}
    p.write_bytes(H._dumps(j))
    with pytest.raises(SystemExit, match=r"FL-040.*machine"):
        H._main(run, monkeypatch, out, "smoke", "--assemble", "--rip2", "")


def test_c6_confirm_refuses_an_eval_result_from_another_machine(tmp_path, monkeypatch, no_scoring, threads_one):
    run = H._run()
    H._authorised(run, monkeypatch)
    out, _, _ = H._eval_folder(run, tmp_path)
    res = H._eval_result(run, out)
    H._eval_result(run, out, meta=dict(res["meta"], machine={"sha256": "2" * 64, "source": "machine-id"}))
    with pytest.raises(SystemExit, match=r"FL-041.*machine"):
        H._main(run, monkeypatch, out, "confirm", "--authorisation", "OD-TEST-H", "--worlds", "W1")


def test_ic3_29_is_recorded():
    assert "IC3-29" in R.IMPLEMENTATION_CHOICES


def test_a7_blob_names_follow_the_folder_glob(tmp_path, monkeypatch):
    run = H._run()
    monkeypatch.setitem(R.SPEC, "B", 200)
    out, _, _ = H._smoke_folder(run, tmp_path)
    blobs = run.read_set_files(out, "smoke")
    extra = dict(blobs, **{"smoke__M1__W12.json": b"x", "smoke__M1__W1.jsonx": b"x", "smoke_meta_9.json": b"x",
                           "smoke__M1__X1.json": b"x", "smokeX__M1__W1.json": b"x"})
    assert R.load_jobs(out, "smoke", blobs=extra) == R.load_jobs(out, "smoke")
