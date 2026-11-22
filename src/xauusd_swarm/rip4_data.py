"""RIP-4 development data (design v0.4.1, FROZEN by OD-S9-29 / OD-S9-30).

- PCG64 compatibility interface for the unchanged world simulators (A9 Q11, OD-S9-30): `rip3.innovations` calls
  `gauss` (W1, W2) and `gammavariate` (W2) on its generator (inventory 2026-12-01; `rip2.path_from_normals` takes
  normals only). Any other method is refused, so a later simulator change cannot silently use something else.
- E1 development sets for A1–A4, A7, A8 (v0.4.1 §6.1): RIP-3 IC3-04 sizes and nesting, seeds
  SeedSequence(6451, spawn_key=(w, s, 0, class_id, family, member)).
- A9 development sets (A9 §2.3, Q6, Q8, Q9): SeedSequence(6451, spawn_key=(w, class_id, s, family, member)),
  member 0 = the family's kappa, members 1..g = paths; 2000 series per class per (world, scenario).
- Released series: the RIP-3 transforms, unchanged: B-LR = log returns of the observed prices (511 values from 512
  prices; Q13), M2w2 = kappa * B-LR.
Development data are the attacker's own simulations: development seeds only; no registered seed is read here.
"""
from __future__ import annotations

import math

import numpy as np

from . import rip3 as R
from . import rip1_attack as A

DEV_BASE = 6451            # v0.4.1 §6.1 (not registered)
HOLDOUT_BASE = 6453        # build hold-out (BUILD checks only)
WORLD_CODE = {"W1": 0, "W2": 1}                     # Q9
SCEN_CODE = {"ind": 0, "g4": 1, "g16": 2}           # Q9
G = {"ind": 1, "g4": 4, "g16": 16}
N_PRICES = 512
N_RELEASED = N_PRICES - 1                            # Q13: 511
KAPPA_W = 2                                          # M2w2: kappa = exp(U(-2, 2))
E1_PER_CLASS_X1 = 2000                               # RIP-3 IC3-04 (SPEC dev_per_class)
E1_MULTS = (1, 2, 4)
A9_SERIES_PER_CLASS = 2000                           # A9 §2.3
CANDS = ("B-LR", "M2w2")
_ALLOWED_BASES = (DEV_BASE, HOLDOUT_BASE)


class PCGRandom:
    """The two generator methods the world simulators call, served by one PCG64 (A9 Q11)."""

    __slots__ = ("_g",)

    def __init__(self, seedseq: np.random.SeedSequence):
        self._g = np.random.Generator(np.random.PCG64(seedseq))

    def gauss(self, mu, sigma):
        return mu + sigma * float(self._g.standard_normal())

    def gammavariate(self, alpha, beta):
        return float(self._g.gamma(alpha, beta))        # Python's gammavariate(alpha, beta): shape, scale

    def uniform(self, a, b):                            # used only for kappa draws below
        return float(self._g.uniform(a, b))

    def __getattr__(self, name):
        raise AttributeError(f"PCGRandom offers gauss, gammavariate and uniform only, not {name!r} (A9 Q11)")


def _seq(base, key):
    if base not in _ALLOWED_BASES:
        raise ValueError(f"development data use bases {_ALLOWED_BASES} only, not {base}")
    return np.random.SeedSequence(entropy=base, spawn_key=tuple(int(k) for k in key))


def kappa(base, key) -> float:
    """A family's kappa from member code 0 (Q9): exp(rng.uniform(-2, 2))."""
    return math.exp(PCGRandom(_seq(base, key)).uniform(-KAPPA_W, KAPPA_W))


def released(cand, world, cls, rnd, kap):
    """One released series: the RIP-3 world and transform, unchanged (B-LR = log returns; M2w2 = kappa * B-LR)."""
    _, obs = R.path(world, cls, R.innovations(world, cls, rnd, N_PRICES))
    r = np.array(A.blind("log_returns", obs, cls[0], {}))
    if r.size != N_RELEASED:
        raise ValueError(f"released series has {r.size} values, expected {N_RELEASED} (Q13)")
    if cand == "B-LR":
        return r
    if cand == "M2w2":
        return kap * r
    raise ValueError(cand)


def e1_families_per_class(scenario, mult):
    """RIP-3 IC3-04: S-ind 2000*mult series per class; S-pool 2000*mult/g families per class (nested)."""
    return E1_PER_CLASS_X1 * mult // G[scenario]


def e1_family(base, world, scenario, cls, f, cand):
    """Family f (0-based, nested: x1 = the first families) of the E1 development set: g released series."""
    key = (WORLD_CODE[world], SCEN_CODE[scenario], 0, A.CLASSES.index(cls), f)
    kap = kappa(base, key + (0,)) if cand == "M2w2" else None
    return [released(cand, world, cls, PCGRandom(_seq(base, key + (m,))), kap) for m in range(1, G[scenario] + 1)]


def a9_family(base, world, scenario, cls, f, cand):
    """Family f of A9's development set (Q9 key order: base, world, class_id, scenario, family, member); B-LR has
    no kappa draw (Q12)."""
    key = (WORLD_CODE[world], A.CLASSES.index(cls), SCEN_CODE[scenario], f)
    kap = kappa(base, key + (0,)) if cand == "M2w2" else None
    return [released(cand, world, cls, PCGRandom(_seq(base, key + (m,))), kap) for m in range(1, G[scenario] + 1)]


def a9_families_per_class(scenario):
    """A9 §2.3 / Q6 / Q8: 2000 series per class -> 2000 / 500 / 125 families."""
    return A9_SERIES_PER_CLASS // G[scenario]
