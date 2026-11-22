"""RIP-4 attacker entry point (role reid_checker). Runs ONLY inside the RIP-1 isolation sandbox built by
xauusd_swarm.rip4_run (C5): unprivileged user, own net/mount/pid namespaces, empty environment, `python -I`.
One run = one candidate × one world, all three scenarios.
Usage: python -I rip4_attacker.py CODE_DIR IN_DIR OUT_DIR VIEW
  IN_DIR (read-only): input.json, data_<cand>_<world>.npz, ledger.jsonl (the one snapshot). OUT_DIR: the only
  writable directory; output OUT_DIR/predictions.json (unsigned; the orchestrator verifies and attests)."""
import hashlib
import json
import os
import sys

CODE, IN, OUT, VIEW = sys.argv[1:5]
sys.path.insert(0, CODE)

import numpy as np                                           # noqa: E402

from xauusd_swarm import rip1_attack as A1                   # noqa: E402
from xauusd_swarm import rip4_attack as AT                   # noqa: E402
from xauusd_swarm import rip4_data as D                      # noqa: E402

SCENS = ("ind", "g4", "g16")


def _sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    inp = json.load(open(os.path.join(IN, "input.json")))
    probes = A1.probes(inp["secret_paths"], in_dir=IN, out_dir=OUT)        # before any attack
    cand, world = inp["cand"], inp["world"]
    out = {"cand": cand, "world": world, "probes": probes}
    if not probes["all_pass"]:
        out["aborted"] = "isolation probes failed"
    else:
        sz = inp.get("sizes") or {}                                         # BUILD rehearsal only (rip4_run.run)
        if "e1_x1" in sz:
            D.E1_PER_CLASS_X1 = int(sz["e1_x1"])
        if "a9" in sz:
            D.A9_SERIES_PER_CLASS = int(sz["a9"])
        dname = f"data_{cand}_{world}.npz"
        out["inputs_sha256"] = {dname: _sha(os.path.join(IN, dname)),
                                "ledger.jsonl": _sha(os.path.join(IN, "ledger.jsonl"))}
        rows = A1.ledger_fields([json.loads(ln) for ln in open(os.path.join(IN, "ledger.jsonl"), encoding="utf-8")])
        z = np.load(os.path.join(IN, dname))
        out["predictions"], out["unsaturation"] = {}, {}
        for s in SCENS:
            fams = [str(f) for f in z[f"F_{s}"]]
            X = z[f"X_{s}"]
            groups = [[X[u, i] for i in range(X.shape[1])] for u in range(len(fams))]
            dl = inp["dev_labels"][s]
            led = ([rows[f] for f in fams], [rows[f] for f in dl], [tuple(dl[f]) for f in dl])
            r = AT.predict(cand, world, s, groups, base=inp["dev_base"], ledger=led)
            out["predictions"][s] = {e: {f: [int(v) for v in p] for f, p in zip(fams, ps)}
                                     for e, ps in r["pred"].items()}
            out["unsaturation"][s] = {"entries": {e: {f: [int(v) for v in p] for f, p in zip(fams, ps)}
                                                  for e, ps in r["unsaturation"].items()},
                                      "a7_shrinkage_x4": r["a7_shrinkage_x4"]}
    with open(os.path.join(OUT, "predictions.json"), "w") as fh:
        json.dump(out, fh, sort_keys=True)


if __name__ == "__main__":
    main()
