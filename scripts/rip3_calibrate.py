"""RIP-3 design v0.6 §4.3 (DCR-02 option b, OD-S9-28): the world critical values, computed once at BUILD.
SYNTHETIC ONLY, development bases 6111 (calibration) and 6112 (holdout); no registered seed.

Run from a clean working tree at the BUILD commit, with OMP/OPENBLAS/MKL_NUM_THREADS=1:
    python scripts/rip3_calibrate.py
It writes docs/results/rip3_build/w2_calibration.json once (never replaced, FL-043) and exits non-zero if the
holdout check fails (design §4.3: BUILD fails; no retuning on the same seeds)."""
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np  # noqa: E402
from xauusd_swarm import rip3 as R  # noqa: E402


def _git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main():
    bad = [v for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS") if os.environ.get(v) != "1"]
    if bad:
        raise SystemExit(f"thread variables must be exactly '1': {bad}")
    if _git("status", "--porcelain"):
        raise SystemExit("the working tree is not clean: the calibration is computed at a committed BUILD state")
    design = ROOT / "docs/research/RIP3_DESIGN_v0.6.md"
    res = R.calibrate()
    rec = {"version": R.CALIBRATION["version"], "design": "docs/research/RIP3_DESIGN_v0.6.md",
           "design_sha256": hashlib.sha256(design.read_bytes()).hexdigest(),
           "code_commit": _git("rev-parse", "HEAD"),
           "code_sha256": hashlib.sha256((ROOT / "src/xauusd_swarm/rip3.py").read_bytes()).hexdigest(),
           "python": platform.python_version(), "numpy": np.__version__,
           "bases": R.CALIBRATION["bases"], "roles": R.CALIBRATION["roles"], "worlds": list(R.WORLDS),
           "classes": [list(c) for c in R.CLASSES], "per_class": R.CALIBRATION["per_class"], "n": R.SPEC["n"],
           "quantiles": {"uact_W2": R.CALIBRATION["q_uact"], "uevent_rank": R.CALIBRATION["q_uevent"]},
           "c": res["c"], "holdout": res["holdout"], "paths_per_world": res["paths_per_world"],
           "created_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    out = ROOT / R.CALIBRATION["file"]
    out.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(rec, indent=1, sort_keys=True) + "\n").encode("utf-8")
    R._publish_new(out, data, same=lambda old, new: False)
    print(json.dumps({"c": rec["c"], "holdout": rec["holdout"]}, indent=1))
    print("sha256", hashlib.sha256(data).hexdigest())
    if not res["holdout"]["pass"]:
        raise SystemExit("HOLDOUT CHECK FAILED: BUILD fails (design v0.6 §4.3)")


if __name__ == "__main__":
    main()
