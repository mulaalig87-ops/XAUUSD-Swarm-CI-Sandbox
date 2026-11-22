"""IC3-28 (FL-052, FD-01-D48): C-V4 in select(). SYNTHETIC ONLY; no registered seed is used.

T1–T3 a C-V4 failure leaves both classes undetermined; T4 / T8 equivalence with select() of 966e5e4 when C-V4 passes
or on any set other than eval; T5 fail-closed reading; T6 confirm_cells / fc3; T7 raw data unchanged; T9 pareto;
T10 the confirm path of the driver; T11 no boolean use of FC-1; plus the wiring of _evaluate."""
import ast
import copy
import hashlib
import importlib.util
import inspect
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from xauusd_swarm import rip3 as R

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


T3 = _load("test_rip3_helpers_for_cv4", ROOT / "tests" / "test_rip3.py")          # _fake_jobs
H = _load("test_rip3_hardening_helpers_for_cv4", ROOT / "tests" / "test_rip3_run_hardening.py")
no_compute, no_scoring, threads_one = H.no_compute, H.no_scoring, H.threads_one    # fixtures used by T10

# select() exactly as at main 966e5e4 (src/xauusd_swarm/rip3.py lines 1433-1472), kept only as the reference that
# IC3-28 changes nothing when C-V4 passes. Its sha256 is pinned to those bytes.
REFERENCE_SELECT_966E5E4 = 'def select(out, cands):\n    """§7.3–§7.5: reductions, classes P / S, selection per class, failure conditions."""\n    M = {(r["candidate"], r["world"], r["scenario"]): r for r in out["matrix"]}\n    red, cls, passes = {}, {}, {}\n    for c in cands:\n        if c in ("B-LR", CONTROL):\n            continue\n        ok = {}\n        for t in TARGETS:\n            ok[t] = all((c, w, sc) in M and M[(c, w, sc)][f"reduction_{t}"]["ci95"][0] > 0\n                        for w in WORLDS for sc in ("ind", "g16"))\n        g16 = [M[(c, w, "g16")]["reduction_joint"]["diff"] for w in WORLDS if (c, w, "g16") in M]\n        red[c] = {"reduces": ok, "rank_value_g16_joint": min(g16) if g16 else None}\n        fl = out["floors"].get(c, {})\n        if c in LEVEL_CANDS or not fl or any("floors" not in fl[w] for w in fl):\n            cls[c] = "baseline (not in the selection)"\n            continue\n        scored = tuple(w for w in WORLDS if any((c, w, sc) in M for sc in SCEN))\n        if not floors_complete(fl, scored):  # IC3-25: never classify or select on missing, extra or unreadable floors\n            cls[c] = "floors incomplete (not in the selection)"\n            continue\n        p_ok = all(fl[w]["floors"]["uact_power"] for w in scored)\n        cls[c] = "P" if p_ok else "S"\n        passes[c] = class_floors_hold(fl, cls[c], scored)\n    sel, fc = {}, {}\n    cv2 = out["gates"].get("C-V2", {}).get("pass")\n    for K in ("P", "S"):\n        pool = [c for c in cls if cls[c] == K and passes.get(c) and red[c]["reduces"]["joint"]]\n        if cv2 is False:\n            pool = [c for c in pool if c in A6_TRACTABLE]\n        pool.sort(key=lambda c: (-red[c]["rank_value_g16_joint"], _simplicity(c)))\n        sel[K] = {"chosen": pool[0] if pool else None, "nearest_competitor": pool[1] if len(pool) > 1 else None,\n                  "ranked": pool}\n        fc[f"FC-1_{K}"] = not pool\n    fc["FC-2"] = [c for c in red if c not in LEVEL_CANDS and not red[c]["reduces"]["joint"] and\n                  all((c, "W1", sc) in M and M[(c, "W1", sc)]["reduction_joint"]["ci95"][0] > 0 for sc in ("ind", "g16"))]\n    fc["FC-4"] = cv2 is False\n    fc["FC-5"] = [r["candidate"] + "|" + r["world"] + "|" + r["scenario"] for r in out["matrix"] if any(r["unsaturated"].values())]\n    fc["FC-6"] = [r["candidate"] + "|" + r["world"] + "|" + r["scenario"] for r in out["matrix"] if r["attacker_sensitive"]]\n    return {"reductions": red, "classes": cls, "selection": sel, "fc": fc, "pareto": pareto(out, cls)}\n'
REFERENCE_SHA256 = "fc3663b3d4f7ae4756011638cde7af5e664630f80bf4e5d1759aef0ab8260a87"


def _reference():
    assert hashlib.sha256(REFERENCE_SELECT_966E5E4.encode("utf-8")).hexdigest() == REFERENCE_SHA256
    ns = dict(vars(R))
    exec(REFERENCE_SELECT_966E5E4, ns)
    return ns["select"]


REF = _reference()


def _plain(x):
    return json.loads(json.dumps(x, default=lambda v: v.item() if hasattr(v, "item") else str(v)))


def _out(vals=None):
    vals = vals or {(c, w): a for w in R.WORLDS for c, a in (("B-LR", 1.0), ("M1", 0.3), ("M2w4", 0.4), ("M5", 0.2))}
    out = _plain(R.evaluate(T3._fake_jobs(vals), "smoke", None, B=200))
    cands = [c for c in R.ALL_CELLS if c in {r["candidate"] for r in out["matrix"]}]
    return out, cands


def _with_cv4(out, **passes):
    o = copy.deepcopy(out)
    o["gates"]["C-V4"] = {w: dict(o["gates"]["C-V4"].get(w, {"uact_null": 0.0, "uevent_flag_null": 0.0,
                                                               "rip2_reference": 0.072}), **{"pass": p})
                          for w, p in passes.items()}
    return o


def _undetermined(res, failed):
    for K in ("P", "S"):
        assert res["selection"][K] == {"status": "undetermined_cv4", "cv4_failed_worlds": failed,
                                       "chosen": None, "nearest_competitor": None}
        assert "ranked" not in res["selection"][K]                     # FD-01-D48 P2
        assert res["fc"][f"FC-1_{K}"] is None                          # FD-01-D48 P1
    assert res["fc"]["SEL_UNDETERMINED_CV4"] == failed
    assert not any(v in ("P", "S") for v in res["classes"].values())


def test_reference_copy_is_the_966e5e4_select():
    assert hashlib.sha256(REFERENCE_SELECT_966E5E4.encode("utf-8")).hexdigest() == REFERENCE_SHA256


# T1-T3
@pytest.mark.parametrize("passes,failed", [({"W1": True, "W2": False}, ["W2"]),
                                           ({"W1": False, "W2": True}, ["W1"]),
                                           ({"W1": False, "W2": False}, ["W1", "W2"])])
def test_t1_t3_a_cv4_failure_leaves_both_classes_undetermined(passes, failed):
    out, cands = _out()
    res = R.select(_with_cv4(out, **passes), cands, "eval")
    _undetermined(res, failed)
    for c, k in res["classes"].items():
        if c not in R.LEVEL_CANDS:
            assert k == f"class not established: C-V4 failed in {', '.join(failed)} (not in the selection)"


# T4 / T8: equivalence with the 966e5e4 reference
def _cases():
    base, cands = _out()
    yield "base", base, cands
    o, c2 = _out({(c, w): a for w in R.WORLDS for c, a in (("B-LR", 1.0), ("M1", 0.4), ("M2w1", 0.4), ("M2w4", 0.4),
                                                           ("M5", 0.2), ("M6", 0.2))})
    yield "ties at the rank value", o, c2
    o, c3 = _out({(c, w): a for w in R.WORLDS for c, a in (("B-LR", 1.0), ("M1", 0.3), ("M4", 1.0), ("M3W32", 0.3))})
    yield "a candidate without reduction", o, c3
    o1 = copy.deepcopy(base)
    o1["gates"]["C-V2"]["pass"] = False
    yield "C-V2 failed (FC-4)", o1, cands
    o2 = copy.deepcopy(base)
    for w in list(o2["floors"]["M1"]):
        if w == "W2":
            o2["floors"]["M1"].pop(w)
    yield "one world scored only for M1 (floors incomplete)", o2, cands
    for c, w, k in itertools.product(("M1", "M5"), R.WORLDS, R.FLOOR_KEYS):   # every floor flipped, per world
        o3 = copy.deepcopy(base)
        o3["floors"][c][w]["floors"][k] = not o3["floors"][c][w]["floors"][k]
        yield f"floor {k} of {c} flipped in {w}", o3, cands


@pytest.mark.parametrize("name,out,cands", list(_cases()), ids=lambda v: v if isinstance(v, str) else "")
def test_t4_t8_unchanged_when_cv4_passes_or_on_another_set(name, out, cands):
    passing = _with_cv4(out, W1=True, W2=True)
    ref = _plain(REF(copy.deepcopy(passing), cands))
    assert _plain(R.select(copy.deepcopy(passing), cands, "eval")) == ref          # T4: eval, C-V4 passes
    assert _plain(R.select(copy.deepcopy(passing), cands)) == ref                  # no set given
    failing = _with_cv4(out, W1=False, W2=False)
    for s in ("smoke", "confirm", None):                                           # T8: the gate is eval-only
        assert _plain(R.select(copy.deepcopy(failing), cands, s)) == _plain(REF(copy.deepcopy(failing), cands))


# T5: fail-closed reading
@pytest.mark.parametrize("mutate,failed", [
    (lambda g: g.pop("C-V4"), ["W1", "W2"]),
    (lambda g: g.update({"C-V4": None}), ["W1", "W2"]),
    (lambda g: g.update({"C-V4": []}), ["W1", "W2"]),
    (lambda g: g["C-V4"].pop("W2"), ["W2"]),
    (lambda g: g["C-V4"].update({"W2": None}), ["W2"]),
    (lambda g: g["C-V4"]["W2"].pop("pass"), ["W2"]),
    (lambda g: g["C-V4"]["W2"].update({"pass": None}), ["W2"]),
    (lambda g: g["C-V4"]["W2"].update({"pass": "true"}), ["W2"]),
    (lambda g: g["C-V4"]["W2"].update({"pass": 1}), ["W2"]),
    (lambda g: g["C-V4"]["W1"].update({"pass": 1.0}), ["W1"]),
])
def test_t5_missing_or_unreadable_cv4_counts_as_failed(mutate, failed):
    out, cands = _out()
    o = _with_cv4(out, W1=True, W2=True)
    mutate(o["gates"])
    _undetermined(R.select(o, cands, "eval"), failed)


def test_t5_numpy_bool_is_a_bool():
    out, cands = _out()
    o = _with_cv4(out, W1=True, W2=True)
    o["gates"]["C-V4"]["W1"]["pass"] = np.bool_(True)
    o["gates"]["C-V4"]["W2"]["pass"] = np.bool_(True)
    assert R.cv4_failed_worlds(o) == []
    o["gates"]["C-V4"]["W2"]["pass"] = np.bool_(False)
    assert R.cv4_failed_worlds(o) == ["W2"]


def test_t5_gates_writes_a_bool_or_numpy_bool():
    raw = R.evaluate(T3._fake_jobs({(c, w): a for w in R.WORLDS for c, a in (("B-LR", 1.0), ("M1", 0.3))}),
                     "smoke", None, B=50)
    for w in R.WORLDS:
        assert isinstance(raw["gates"]["C-V4"][w]["pass"], (bool, np.bool_))


# T6
def test_t6_confirm_cells_is_empty_and_fc3_names_cv4():
    out, cands = _out()
    o = _with_cv4(out, W1=True, W2=False)
    o.update(R.select(o, cands, "eval"))
    assert R.confirm_cells(o) == []
    res = R.fc3(o, {}, {})
    for K in ("P", "S"):
        assert res[K]["fc3"] is None and "C-V4 failed in W2" in res[K]["note"] and "FC-1" not in res[K]["note"]


# T7
@pytest.mark.parametrize("passes", [{"W1": True, "W2": False}, {"W1": False, "W2": True}])
def test_t7_raw_data_and_the_input_are_unchanged(passes):
    out, cands = _out()
    o = _with_cv4(out, **passes)
    before = copy.deepcopy(o)
    new = _plain(R.select(o, cands, "eval"))
    assert o == before                                                       # input not changed in place
    ref = _plain(REF(copy.deepcopy(o), cands))
    assert new["reductions"] == ref["reductions"]                            # computed inside select()
    for k in ("FC-2", "FC-4", "FC-5", "FC-6"):
        assert new["fc"][k] == ref["fc"][k]
    for c, k in ref["classes"].items():                                      # labels not about C-V4 stay
        if k not in ("P", "S"):
            assert new["classes"][c] == k


# T9
def test_t9_pareto_is_empty_when_undetermined():
    out, cands = _out()
    assert R.select(_with_cv4(out, W1=True, W2=False), cands, "eval")["pareto"] == {}


# T10
def test_t10_confirm_refuses_an_undetermined_eval_result(tmp_path, monkeypatch, no_scoring, threads_one):
    run = H._run()
    H._authorised(run, monkeypatch)
    out, _, _ = H._eval_folder(run, tmp_path)
    und = {"status": "undetermined_cv4", "cv4_failed_worlds": ["W2"], "chosen": None, "nearest_competitor": None}
    H._eval_result(run, out, selection={"P": dict(und), "S": dict(und)})
    with pytest.raises(SystemExit, match=r"selection undetermined on the evaluation set \(C-V4 failed in W2; IC3-28\)"):
        H._main(run, monkeypatch, out, "confirm", "--authorisation", "OD-TEST-H", "--worlds", "W1")


# T11
def test_t11_no_boolean_use_of_fc1():
    bad = []
    for p in list((ROOT / "src").rglob("*.py")) + list((ROOT / "scripts").glob("*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            tests = []
            if isinstance(node, (ast.If, ast.While, ast.IfExp, ast.Assert)):
                tests = [node.test]
            elif isinstance(node, ast.BoolOp):
                tests = node.values
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
                tests = [node.operand]
            for t in tests:
                for sub in ast.walk(t):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str) and sub.value.startswith("FC-1"):
                        bad.append(f"{p.name}:{sub.lineno}")
                    if isinstance(sub, ast.JoinedStr) and any(isinstance(v, ast.Constant) and "FC-1" in str(v.value)
                                                              for v in sub.values):
                        bad.append(f"{p.name}:{sub.lineno}")
    assert not bad, bad


# wiring
def test_evaluate_passes_its_set_name_to_select(monkeypatch):
    seen = []
    real = R.select

    def spy(out, cands, set_name=None):
        seen.append(set_name)
        return real(out, cands, set_name)
    monkeypatch.setattr(R, "select", spy)
    R.evaluate(T3._fake_jobs({(c, w): a for w in R.WORLDS for c, a in (("B-LR", 1.0), ("M1", 0.3))}), "smoke", None, B=20)
    assert seen == ["smoke"]
    assert "select(out, cands, set_name)" in inspect.getsource(R._evaluate)


def test_ic3_28_is_recorded():
    assert "IC3-28" in R.IMPLEMENTATION_CHOICES and "6201" in R.IMPLEMENTATION_CHOICES["IC3-28"]
