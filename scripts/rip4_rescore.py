"""RIP-4 independent re-score (C5), as scripts/rip1_rescore.py: from the evidence folder only — the four
predictions files, the custody export (labels) and the released data files (family order) — recompute every point
accuracy, G4-2, H4-1, H4-1' and H4-3 with rip4_score, and compare with results.json. Also re-checks the file
hashes listed in results.json and the export against the final ledger commitments.
Usage: python scripts/rip4_rescore.py EVIDENCE_DIR   -> prints JSON; exit code 1 on any mismatch."""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from xauusd_swarm import rip4_run as RR          # noqa: E402
from xauusd_swarm import rip4_score as S         # noqa: E402


def rescore(ev: Path) -> dict:
    res = json.loads((ev / "results.json").read_text())
    b = int(res.get("bootstrap_b", S.B))
    bad = [n for n, h in res["files_sha256"].items() if hashlib.sha256((ev / n).read_bytes()).hexdigest() != h]
    export = json.loads((ev / "custody_export.json").read_text())
    labels = {f: tuple(e["label"]) for f, e in export.items() if e["part"] == "test"}
    fams = {}
    for w in S.WORLDS:
        z = np.load(ev / f"data_{S.CANDS[0]}_{w}.npz")
        for s in S.SCENARIOS:
            fams[(w, s)] = [str(f) for f in z[f"F_{s}"]]
    preds = {}
    for c in S.CANDS:
        for w in S.WORLDS:
            preds[(c, w)] = json.loads((ev / f"predictions_{c}_{w}.json").read_text())["predictions"]
    cells = {(c, w, s): {"pred": {e: [tuple(preds[(c, w)][s][e][f]) for f in fams[(w, s)]] for e in S.entries(s)},
                         "labels": [labels[f] for f in fams[(w, s)]]}
             for c in S.CANDS for w in S.WORLDS for s in S.SCENARIOS}
    mine = {"points": {f"{c}|{w}|{s}": S.point(cells[(c, w, s)], s) for (c, w, s) in cells},
            "G4-2": S.g42(cells, b)}
    mine["H4-1"], mine["H4-1_without_A9"], mine["H4-3"] = {}, {}, {}
    for w in S.WORLDS:
        cw = {c: cells[(c, w, "g16")] for c in S.CANDS}
        mine["H4-1"][w] = S.h41(cw, w, b=b)
        mine["H4-1_without_A9"][w] = S.h41(cw, w, drop_a9=True, b=b)
        mine["H4-3"][w] = S.h43(cw, w, b=b)
    norm = lambda x: json.loads(json.dumps(x, sort_keys=True, default=str))    # noqa: E731
    diff = [k for k in mine if norm(mine[k]) != norm(res[k])]
    with gzip.open(ev / "ledger_final.jsonl.gz") as fh:
        exp_chk = RR.check_export(export, fh.read().decode().splitlines())
    return {"file_hash_mismatch": bad, "differences": diff, "export_check": exp_chk,
            "identical": not bad and not diff and exp_chk["pass"]}


if __name__ == "__main__":
    r = rescore(Path(sys.argv[1]))
    print(json.dumps(r, indent=1))
    sys.exit(0 if r["identical"] else 1)
