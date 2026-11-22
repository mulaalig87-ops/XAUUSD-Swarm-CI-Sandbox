"""RIP-4 scorer: maximum over attacker entries, H4-1 / H4-1' paired bootstrap, gate G4-2, outcome order.

Source: docs/research/RIP4_DESIGN.md v0.4 (FROZEN, OD-S9-29, sha256 74bc1662…bf6c): §4.4 (entries, maximum),
§7.1 (G4-2 and its order), §7.2 (H4-1 bootstrap and its order), §7.3 (outcomes and their order). No threshold or
rule here is Claude's; each function cites its paragraph.
"""
from __future__ import annotations

import numpy as np

WORLDS = ("W1", "W2")
SCENARIOS = ("ind", "g4", "g16")
TARGETS = ("asset", "period", "joint")
CANDS = ("B-LR", "M2w2")
B = 2000
SEED_H41 = {"W1": 6469, "W2": 6470}      # §7.2
SEED_G42 = 6476                          # §7.1
CHANCE = {"asset": 0.25, "period": 0.25, "joint": 0.0625}
LEDGER_FIELDS_RIP4 = ("entry.digest", "entry.prev", "entry.seq", "entry.seq_rank", "env.signature_hex",
                      "env.signer", "st.action", "st.family", "st.nonce", "st.params_commitment")   # §4.4


def entries(scenario: str) -> list:
    """§4.4: the complete list of entries of the maximum, in order (the order only names the attacker on ties)."""
    head = ["A6", "A7x4", "A8x4"] + (["A1", "A2x4", "A3"] if scenario == "ind" else ["A4a", "A4b"])
    return head + ["A9", "A5-all", "A5-comb"] + [f"A5-f:{f}" for f in LEDGER_FIELDS_RIP4]


def class_id(cls) -> int:
    a, p = cls
    return 4 * int(a) + int(p)


def _hit(pred, labels, target):
    """Per-unit correctness of one entry for one target."""
    out = []
    for pr, lb in zip(pred, labels):
        if target == "asset":
            out.append(pr[0] == lb[0])
        elif target == "period":
            out.append(pr[1] == lb[1])
        else:
            out.append(tuple(pr) == tuple(lb))
    return np.array(out, dtype=bool)


def _check(cell, scenario):
    want = entries(scenario)
    got = list(cell["pred"])
    if sorted(got) != sorted(want):
        raise ValueError(f"entries {sorted(set(got) ^ set(want))} missing or extra (design §4.4)")
    n = len(cell["labels"])
    if any(len(cell["pred"][e]) != n for e in want):
        raise ValueError("an entry has a different number of predictions than units")


def point(cell, scenario, drop=()):
    """Accuracy of every entry per target and the maximum (first entry in §4.4 order on exact ties)."""
    _check(cell, scenario)
    res = {}
    for t in TARGETS:
        acc = {e: float(np.mean(_hit(cell["pred"][e], cell["labels"], t))) for e in entries(scenario)}
        es = [e for e in entries(scenario) if e not in drop]
        best = max(es, key=lambda e: (acc[e], -es.index(e)))
        res[t] = {"per_entry": acc, "max": acc[best], "max_entry": best}
    return res


def _class_index(labels):
    ids = np.array([class_id(c) for c in labels])
    return [np.flatnonzero(ids == c) for c in range(16)]


def h41(cells_w, world, drop_a9=False, b=B, only=None, return_rng=False):
    """§7.2: paired bootstrap of D = max_B-LR - max_M2w2 on joint identity, g = 16, maximum recomputed inside every
    replicate. cells_w: {cand: cell} for scenario g16 of this world. Order: replicate 1..B -> class_id 0..15:
    rng.integers(0, n_c, size=n_c); one draw serves both candidates and every entry. H4-1' (drop_a9) uses the same
    draws (same seed) with A9 removed only."""
    base, sub = cells_w["B-LR"], cells_w["M2w2"]
    _check(base, "g16")
    _check(sub, "g16")
    if [tuple(c) for c in base["labels"]] != [tuple(c) for c in sub["labels"]]:
        raise ValueError("B-LR and M2w2 are not paired on the same families (design §1)")
    es = [e for e in entries("g16") if not (drop_a9 and e == "A9")] if only is None else list(only)
    hb = np.array([_hit(base["pred"][e], base["labels"], "joint") for e in es], dtype=float)
    hs = np.array([_hit(sub["pred"][e], sub["labels"], "joint") for e in es], dtype=float)
    groups = _class_index(base["labels"])
    n = len(base["labels"])
    rng = np.random.default_rng(SEED_H41[world])
    D = np.empty(b)
    for i in range(b):
        idx = np.concatenate([g[rng.integers(0, g.size, size=g.size)] for g in groups])
        D[i] = hb[:, idx].sum(axis=1).max() / n - hs[:, idx].sum(axis=1).max() / n
    lo, hi = np.percentile(D, [2.5, 97.5])
    drop = tuple(e for e in entries("g16") if e not in es)
    pb, ps = point(base, "g16", drop=drop), point(sub, "g16", drop=drop)
    d0 = pb["joint"]["max"] - ps["joint"]["max"]
    out = {"diff": d0, "ci95": [float(lo), float(hi)], "holds": bool(lo > 0)}
    if return_rng:
        out["_rng"] = rng                    # C1: the utility intervals continue this generator
    return out


def h43(cells_w, world, b=B):
    """§7.2 H4-3 (descriptive): the reduction under A9 alone, with its interval. FD-01-D53: the same draws as H4-1
    (a fresh default_rng(6469 / 6470), same order), as H4-1' does; reported, never used in §7.3."""
    r = h41(cells_w, world, b=b, only=["A9"])
    return {"diff": r["diff"], "ci95": r["ci95"], "lower_above_zero": r["holds"]}


def g42(cells, b=B):
    """§7.1: for c in (B-LR, M2w2), w in (W1, W2), s in (ind, g4, g16), t in (asset, period, joint): L = 2.5th
    percentile (linear) of A6 accuracy over B stratified family-bootstrap replicates; pass iff acc_A7 >= L. One
    generator default_rng(6476), consumed in exactly that nesting, then replicate 1..B, then class_id 0..15.
    cells[(cand, world, scenario)] = cell."""
    rng = np.random.default_rng(SEED_G42)
    out, ok = {}, True
    for c in CANDS:
        for w in WORLDS:
            for s in SCENARIOS:
                cell = cells[(c, w, s)]
                groups = _class_index(cell["labels"])
                n = len(cell["labels"])
                for t in TARGETS:
                    h6 = _hit(cell["pred"]["A6"], cell["labels"], t).astype(float)
                    a7 = float(np.mean(_hit(cell["pred"]["A7x4"], cell["labels"], t)))
                    v = np.empty(b)
                    for i in range(b):
                        idx = np.concatenate([g[rng.integers(0, g.size, size=g.size)] for g in groups])
                        v[i] = h6[idx].sum() / n
                    L = float(np.percentile(v, 2.5))
                    passed = a7 >= L
                    ok = ok and passed
                    out[f"{c}|{w}|{s}|{t}"] = {"acc_A7": a7, "L_A6": L, "pass": bool(passed)}
    return {"cells": out, "pass": bool(ok)}


OUTCOMES = ("R4-INVALID", "R4-NOT-CONFIRMED-UTILITY", "R4-CONFIRMED", "R4-ATTACKER-SENSITIVE",
            "R4-NOT-CONFIRMED-IDENTITY")


def outcome(gates: dict, h41_w: dict, h41p_w: dict, h42_w: dict) -> str:
    """§7.3, checked in this order; "holds" = holds in W1 and W2 (one-world rule)."""
    names = ("G4-1", "G4-2", "G4-3", "G4-4", "G4-5")
    if set(gates) != set(names) or set(h41_w) != set(WORLDS) or set(h41p_w) != set(WORLDS) \
            or set(h42_w) != set(WORLDS):
        raise ValueError("every gate and every hypothesis per world is required (§7.3)")
    if not all(gates[g] is True for g in names):
        return "R4-INVALID"
    if not all(h42_w[w] is True for w in WORLDS):
        return "R4-NOT-CONFIRMED-UTILITY"
    if all(h41_w[w] is True for w in WORLDS):
        return "R4-CONFIRMED"
    if all(h41p_w[w] is True for w in WORLDS):
        return "R4-ATTACKER-SENSITIVE"
    return "R4-NOT-CONFIRMED-IDENTITY"
