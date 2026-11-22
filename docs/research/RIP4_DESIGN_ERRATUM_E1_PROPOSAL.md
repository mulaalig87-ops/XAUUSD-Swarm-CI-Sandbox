# RIP-4 design v0.4 — proposed erratum E1 (development sizes) — PROPOSAL, not adopted

Found by Claude during the BUILD, 2026-12-01 (FL-056). The frozen design v0.4 (sha256 74bc1662…bf6c) is
internally inconsistent on the attackers' development sizes:

| Place in v0.4 | Says |
|---|---|
| §4.1 | A1–A4, A6, A7, A8 "carried over unchanged" from RIP-3 (code at 8059bd2) |
| §4.4 | the maximum's entries are A6, **A7x4, A8x4**, A1, **A2x4**, A3 / A4a, A4b — "RIP-3 `ATT_ORDER`" |
| RIP-3 IC3-04 (what those names mean) | S-ind: 2000·mult series per class, mult ∈ {1, 2, 4}, nested; S-pool: 2000·mult/g families per class; **A1, A3, A4a/A4b use the x1 set; A2, A7, A8 the x4 set** |
| §6.1 row k = 0 | A1–A4 dev families **25 / 10 / 10 per class** (S-ind / g4 / g16), "as RIP-1 §3.5" |
| §6.1 row k = 1 | A7 / A8 dev series **2000 per class** |

Implemented literally, §6.1 would train the entries named "x4" on x1-sized (A7, A8) or far smaller (A1–A4: 25 / 10 /
10) data — weaker attackers than RIP-3, i.e. lower identity numbers for both B-LR and M2w2, and entry names that no
longer mean what §4.4 says. Claude does not choose between the two readings; the design is frozen (OD-S9-29).

**Proposed E1 (replaces §6.1 rows k = 0 and k = 1 only; nothing else changes):**
> Development data for A1–A4, A7 and A8: one set per (world w, scenario s) with the RIP-3 IC3-04 sizes — S-ind
> 2000·4 series per class; S-pool 2000·4/g families per class — nested (the x1 subset is the first 2000·1/g family
> indices of each class), drawn from `SeedSequence(entropy=6451, spawn_key=(w, s, 0, class_id, family, member))`.
> A1, A3, A4a, A4b use the x1 subset; A2, A7, A8 are built at x1, x2 and x4 and the entries A2x4, A7x4, A8x4 use x4,
> exactly as RIP-3 IC3-04. (Rows k = 2, A9, and k = 3, A5, unchanged.)

Effect: the RIP-4 attackers are as strong as RIP-3's, as §4.1 and §4.4 already state. Adoption needs the reviewer's
check and the founder's decision (a change of a frozen design is a new version).
