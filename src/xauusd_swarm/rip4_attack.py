"""RIP-4 attackers on the series (design v0.4.1 §4.1, §4.3, §4.4).

A1–A4, A6, A7, A8: the RIP-3 attacker functions at commit 8059bd2, called unchanged (`rip3.a1` … `rip3.a8`,
`rip3.A7Model`, `rip3.a6_scores`, `rip3.summary`), in the same arrangement as `rip3.identity_scenario` (RIP-3
IC3-04: A1, A3, A4a/b on the x1 development set; A2, A7, A8 at x1, x2, x4, entries x4), trained on the E1
development data (`rip4_data`). A9: `rip4_a9`, trained on its own development data. The ledger attackers (A5) are in
the driver, which holds the ledger snapshot.

Input of `predict`: the released test series of one (candidate, world, scenario), family by family, in the order the
custody gave them; no label, no kappa, no seed. Output: predictions per entry, as (asset, period) pairs.
"""
from __future__ import annotations

import numpy as np

from . import reid
from . import rip1_attack as A1
from . import rip3 as R
from . import rip4_a9 as A9
from . import rip4_data as D

CLASSES = R.CLASSES
MULTS = D.E1_MULTS


def _dev_e1(cand, world, scenario, base=D.DEV_BASE):
    """E1 development set at x4 (nested x1, x2 = first families of each class): summaries (fam, g, 108) and, for
    S-ind, the x1 outputs (A3)."""
    g = D.G[scenario]
    per4 = D.e1_families_per_class(scenario, max(MULTS))
    per1 = D.e1_families_per_class(scenario, 1)
    S, X1, y, idx, F1 = [], [], [], [], []
    for cls in CLASSES:
        for f in range(per4):
            fam = D.e1_family(base, world, scenario, cls, f, cand)
            S.append([R.summary(x) for x in fam])
            if f < per1:
                if g == 1:
                    X1.append(fam[0])
                F1.append(([reid.features(list(map(float, x))) for x in fam], cls))   # C3: x1 set, all g
            y.append(cls)
            idx.append(f)
    return np.array(S), X1, y, np.array(idx), F1


def a5(test_families, test_rows, dev_rows, dev_lab, dev_feats):
    """§4.4 / C3: the ledger attackers, RIP-1 code unchanged (`rip1_attack.nb_model`, `argmax`, `_dist2`,
    `reid._standardiser`, `reid.features`): A5-f per field of the 10, A5-all, A5-comb. dev_feats: [(member features,
    class)] of the E1 x1 development families of this (candidate, world, scenario)."""
    from .rip4_score import LEDGER_FIELDS_RIP4
    fields = list(LEDGER_FIELDS_RIP4)
    if any(set(r) != set(fields) for r in dev_rows + test_rows):
        raise ValueError("ledger rows do not expose exactly the 10 fields of design §4.4 (G4-4)")
    P = {f"A5-f:{f}": [A1.argmax(A1.nb_model(dev_rows, dev_lab, [f])(r)) for r in test_rows] for f in fields}
    nb_all = A1.nb_model(dev_rows, dev_lab, fields)
    P["A5-all"] = [A1.argmax(nb_all(r)) for r in test_rows]
    zf = reid._standardiser([f for fs, _ in dev_feats for f in fs])
    gm = lambda fs: [sum(c) / len(fs) for c in zip(*fs)]          # noqa: E731
    dm = [(gm([zf(f) for f in fs]), y) for fs, y in dev_feats]
    cent = {c: gm([m for m, y in dm if y == c]) for c in CLASSES}
    comb = []
    for fam, r in zip(test_families, test_rows):
        m = gm([zf(reid.features(list(map(float, x)))) for x in fam])
        sc = nb_all(r)
        comb.append(A1.argmax({c: sc[c] - 0.5 * A1._dist2(cent[c], m) for c in CLASSES}))
    P["A5-comb"] = comb
    return P


def _dev_a9(cand, world, scenario, base=D.DEV_BASE):
    X, y = [], []
    for cls in CLASSES:
        for f in range(D.a9_families_per_class(scenario)):
            X.append(A9.family_vector(D.a9_family(base, world, scenario, cls, f, cand)))
            y.append(A9.class_id(*cls))
    return np.array(X), np.array(y)


def predict(cand, world, scenario, test_families, base=D.DEV_BASE, ledger=None):
    """Predictions of every series attacker for one (candidate, world, scenario). test_families: list of lists of
    released series (g per family). ledger: None, or (test_rows, dev_rows, dev_labels) for the A5 entries (C2, C3)."""
    g = D.G[scenario]
    if any(len(f) != g for f in test_families):
        raise ValueError("every test family must have g members")
    if any(np.asarray(x).size != D.N_RELEASED for f in test_families for x in f):
        raise ValueError("released series must have 511 values (Q13)")
    S4, X1, y4, idx4, F1dev = _dev_e1(cand, world, scenario, base)
    per4 = D.e1_families_per_class(scenario, max(MULTS))
    Se = np.array([[R.summary(x) for x in f] for f in test_families])
    Fe = Se[:, :, :R.N_FEAT]
    P, extra = {}, {}

    def subset(mult):
        return idx4 < per4 * mult // max(MULTS)

    sel1 = subset(1)
    F1 = S4[sel1][:, :, :R.N_FEAT]
    y1 = [c for c, s in zip(y4, sel1) if s]
    if g == 1:
        P["A1"] = R.a1(F1[:, 0], y1, Fe[:, 0])
        P["A3"] = R.a3(X1, y1, [f[0] for f in test_families])
    else:
        P["A4a"], P["A4b"] = R.a4(F1, y1, Fe)
    for mult in MULTS:
        sel = subset(mult)
        ym = [c for c, s in zip(y4, sel) if s]
        Sm = S4[sel]
        if g == 1:
            a2 = R.a2(Sm[:, 0, :R.N_FEAT], ym, Se[:, 0, :R.N_FEAT])
        a7 = R.A7Model(Sm.reshape(-1, R.N_SUMMARY), [c for c in ym for _ in range(g)])
        ld = a7.logdens(Se.reshape(-1, R.N_SUMMARY)).reshape(len(test_families), g, len(CLASSES)).sum(axis=1)
        a7p = [R.argmax_classes(ld[i]) for i in range(len(test_families))]
        a8p = R.a8(Sm.mean(axis=1), ym, Se.mean(axis=1))
        tgt = P if mult == max(MULTS) else extra             # entries use x4; x1, x2 kept (IC3-04, C-O3)
        if g == 1:
            tgt[f"A2x{mult}"] = a2
        tgt[f"A7x{mult}"], tgt[f"A8x{mult}"] = a7p, a8p
    P["A6"] = [R.A.argmax(R.a6_scores(cand, [np.asarray(x) for x in f])) for f in test_families]
    Xa9, ya9 = _dev_a9(cand, world, scenario, base)
    model = A9.A9Model(Xa9, ya9)
    pc = model.predict(np.array([A9.family_vector(f) for f in test_families]))
    P["A9"] = [CLASSES[int(c)] for c in pc]
    if ledger is not None:
        trows, drows, dlab = ledger
        P.update(a5(test_families, trows, drows, [tuple(c) for c in dlab], F1dev))
    conv = lambda d: {k: [list(c) for c in v] for k, v in d.items()}   # noqa: E731
    return {"pred": conv(P), "unsaturation": conv(extra), "a7_shrinkage_x4": [float(s) for s in a7.shrink]}
