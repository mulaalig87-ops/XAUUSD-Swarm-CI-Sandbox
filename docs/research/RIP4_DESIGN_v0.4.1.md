# RIP-4 — independent re-measurement of the RIP-3 selection (M2w2) — design v0.4.1 — FROZEN (OD-S9-29, OD-S9-30)

Status: **v0.4.1 = frozen v0.4 (sha256 74bc1662…bf6c, OD-S9-29) + erratum E1, A9 answers Q11–Q13 and the FL-057 platform choice (OD-S9-30). The v0.4 text below is unchanged except the lines marked [v0.4.1].** v0.1 written 2026-12-01 while RIP-3 confirmation 6311 was running;
v0.2 answers review round RIP4-DESIGN-R1, v0.3 round R2 and v0.4 round R3 (§12). The A9 specification, the specifier's answers
Q1–Q10 and amendment B-1 are in `docs/research/RIP4_A9_SPEC_REVIEWER.md`, verbatim.
SYNTHETIC ONLY. Nothing here opens OD-10, OD-11, G-Z (§26 غ-03) or any gate; passing RIP-4 gives no permission by
itself. CS-01-04 (the announced re-ID threshold) stays with the founder: RIP-4 measures and declares, it sets no
threshold. RIP-3 (design v0.6, its seeds, rules and results) is not changed by anything here, and no RIP-4 result is
used to change a RIP-3 rule.

**Precondition (P0).** RIP-4 has a subject only if RIP-3 confirmation 6311 confirms the class-P choice (FC-3 not
triggered for class P). If FC-3 is triggered, RIP-3 gives no recommendation (design v0.6 §7.5), M2w4 does **not**
replace M2w2, and RIP-4 as written here is **not run**; that is recorded and any new RIP-4 subject needs a new
founder decision. This document does not anticipate the 6311 result.

Source of the phase: REID_PROGRAMME §0 and §4 (RIP-4): "for each selected alternative, a protocol in RIP-1's form:
separate dev and test data, frozen attackers including at least one not specified by Claude, no change after the
test result, all results reported. The privacy × utility table is the evidence for CS-01-04."

## 1. Subject and question
- **Subject:** M2 with w = 2 (RIP-3 design v0.6 §3.0): x_t = κ·r̃_t on log returns, κ = exp(U(−2, 2)), one κ per
  family; Δ hidden from the ledger. Selected on 6211 (class P, rank value 0.575 joint reduction in g = 16).
- **Reference:** B-LR (RIP-3 baseline), in the same worlds, **on the same test paths as M2w2 (same families, same path
  seeds), transformed without κ** (B-LR has no secret). Every comparison is paired on these families. No other candidate is
  re-measured (scope as instructed in a message in the founder's chat, 2026-12-01: M2w2 only; to be confirmed with the design freeze).
- **Question Q4:** when κ is drawn and held by custody (OS CSPRNG, vault) and the attacker is isolated and frozen
  before the test data exist, does M2w2 still (a) reduce joint identity against B-LR, under the maximum over all
  attackers including one not specified by Claude, and (b) keep the RIP-3 research-utility floors, in W1 and W2?

## 2. What is different from RIP-3 (why RIP-4 is not a repeat)
| Point | RIP-3 (6211 / 6311) | RIP-4 |
|---|---|---|
| κ draws | from the run's seeded generator | **custody draws by `secrets.SystemRandom()`, kept in the vault; only a salted commitment in the ledger** (RIP-1 §3.3 form) |
| Attackers | A1–A4, A6, A7, A8, all specified by Claude | the same, frozen, **plus A9 specified by the reviewer (§4.3)** |
| Attacker isolation | same process as the scorer | **attacker runs without vault access; predictions are sealed (hash in the ledger) before the labels are revealed** (RIP-1 roles) |
| Ledger channel | not tested | **A5 ledger attackers and a ledger byte scan for every vault value** (RIP-1 §3.2, §3.5) |
| Data | eval 6211 / confirm 6311 | **new dev and test sets (§6)**; 6211 and 6311 are never read |

## 3. Worlds, scenarios, units
As RIP-3 v0.6, unchanged: W1 (frozen reid.simulate) and W2 (volatility misspecification, §4.3 of v0.6); 4 assets ×
4 periods (16 classes); S-ind 25 families per class, S-pool g = 4 with 10 and g = 16 with 5 families per class;
n = 512; unit = family; stratified paired family bootstrap B = 2000, paired between B-LR and M2w2 on the same
resampled families.

## 4. Attackers (all frozen before any test data are generated)
### 4.1 Carried over unchanged (same code hash as RIP-3 commit 8059bd2)
A1, A2, A3 (S-ind), A4a, A4b (S-pool), A6 for B-LR (RIP-2 addendum A1) and for M2 (κ integrated over its prior by
quadrature on ln κ, as in RIP-3), A7 (synthetic likelihood, 108-component summary), A8 (k-NN, k = 15).

### 4.2 Ledger attackers (RIP-1 form)
A5-f for each public ledger field alone, A5-all, A5-comb (ledger fields + A2 features); the visible field list is the
ledger snapshot when the attacker starts, recorded by the attacker. Plus the ledger byte scan: every vault value
(κ as decimal repr and float hex, salts, seeds, labels) searched in the ledger bytes; **any hit is a critical
failure** and stops the run.

### 4.3 A9 — the attacker not specified by Claude (source of independence)
- **Who specifies:** the independent reviewer (ChatGPT), in writing, in its own words: features or model, training on
  development data only, decision rule, tie-break, every hyperparameter, for S-ind and S-pool. Claude does not
  propose, edit or tune the specification; Claude only implements it and may ask clarifying questions, whose answers
  are recorded verbatim.
- **Constraints given to the specifier (nothing more):** it sees only the public world description, the transform
  definition (§1) and the κ prior; it is trained only on the attacker's own development simulations (§6, dev seed);
  it must be deterministic given its seed; it must not read the vault or the test labels.
- **Freeze:** the specification text is stored in this design's frozen version with its sha256, before any RIP-4 test
  data exist. The implementation is reviewed by the specifier against the specification before the BUILD review
  closes; a specifier-supplied conformance check (inputs and expected outputs on a small development example), if
  given, is turned into a test.
- **Limit stated with every result:** A9 is specified by a reviewer that is not Claude; it is not an external party,
  and RIP-4 claims no independence beyond that.
- **Status now:** SPECIFIED by the reviewer (`docs/research/RIP4_A9_SPEC_REVIEWER.md`, verbatim): regularised LDA on 43
  features, shrinkage 0.10, one model per (world, scenario), family mean in S-pool, smallest class id on ties.
  Q1–Q10 answered by the specifier (verbatim, §A of that file); amendment B-1 (standardisation divisor).

### 4.4 Maximum over attackers — the complete list (R3-1)
Every name below is **one separate entry** in the maximum; no family of attackers is merged into one result before
the maximum is taken.

| Scenario | Entries (in this order; the order only names the attacker on exact ties of accuracy) |
|---|---|
| S-ind | A6, A7x4, A8x4, A1, A2x4, A3 (RIP-3 `ATT_ORDER`, 8059bd2), then A9, A5-all, A5-comb, then A5-f:⟨field⟩ for each field of the list below, in that order |
| g4, g16 | A6, A7x4, A8x4, A4a, A4b (RIP-3 `ATT_ORDER`), then A9, A5-all, A5-comb, then A5-f:⟨field⟩ for each field of the list below |

- **A5 fields:** RIP-1 `LEDGER_FIELDS` (`src/xauusd_swarm/rip1_attack.py`, commit 206a0cd, sha256 6d28758e…555e,
  unchanged at 8059bd2) **without `st.delta`**, because Δ is not in the RIP-4 ledger (RIP-3 v0.6 §3: Δ hidden):
  entry.digest, entry.prev, entry.seq, entry.seq_rank, env.signature_hex, env.signer, st.action, st.family,
  st.nonce, st.params_commitment (10 fields → 10 A5-f entries). A5-all, A5-comb and A5-f are defined as in
  RIP-1 §3.5 and implemented by the code above (A5-comb: ledger naive Bayes + A2 centroid distance in S-ind, A4a group
  mean in S-pool). RIP-1's A5-delta and A6-V1 are **not** entries: without Δ in the ledger, A5-delta has no input and
  A6-V1 equals A6.
- **Ledger schema check (part of G4-4):** the field set of the attacker's ledger snapshot must equal these 10 fields;
  any other set fails G4-4.
- Identity per (candidate, world, scenario, target) = the maximum of the accuracies of all entries of that scenario.
  Every entry's accuracy is reported. Chance: asset 0.25, period 0.25, joint 0.0625.
- **H4-1′** uses the same list **without A9 only**; no A4 or A5 entry is removed.

## 5. Research utility
The RIP-3 utility measures and floors, unchanged (v0.6 §4.2, §7.2; founder confirmation OD-S9-11): U-vol\*, U-act
(RIP-2 rule in W1, calibrated rule in W2), U-event (rank-CUSUM, calibrated per world), U-ratio; critical values from
the frozen calibration file `docs/results/rip3_build/w2_calibration.json` (sha256 cc236f94…d9ac). **No new
calibration.** C-V4 (utility nulls) is a gate as in v0.6 §7.1, with the same DCR-03 consequence.

## 6. Data and seeds (proposed; registered only by the founder's RUN authorisation)
A search of `main` (8059bd2) finds none of 6451, 6453, 6461, 6469, 6470, 6476 (`git grep -w`, 2026-12-01); 6452 is
in use (`docs/results/rip1/results.json`) and is skipped. Re-checked against the whole tree at the freeze.

### 6.1 Index map (fixed)
World index w: W1 = 0, W2 = 1. Scenario index s: S-ind = 0, g4 = 1, g16 = 2. Class id c = 4·asset_index +
period_index, with the indices the positions in `reid.ASSETS` and `reid.PERIODS` at 8059bd2; the BUILD writes a
manifest holding the **values** of both lists (not their names) and its sha256 (R2-3). Every stream below is
`numpy.random.SeedSequence(entropy=<base>, spawn_key=(w, s, k))`, one generator per stream; k is the purpose.

| Base | Role | k (purpose) | Content | Registered |
|---|---|---|---|---|
| 6451 | development (attacker side) | 0 | **[v0.4.1, E1]** A1–A4, A7, A8: one set per (w, s) with the RIP-3 IC3-04 sizes — S-ind 2000·4 series per class; S-pool 2000·4/g families per class — nested (the x1 subset is the first 2000·1/g family indices of each class), from `SeedSequence(entropy=6451, spawn_key=(w, s, 0, class_id, family, member))`; A1, A3, A4a, A4b use x1; A2, A7, A8 are built at x1, x2, x4 and the entries A2x4, A7x4, A8x4 use x4 (RIP-3 IC3-04) | no |
| 6451 | development | — | **A9 dev data: the A9 specification's own map** (§2.3, §2.7 of that file: 2000 series per class per world per scenario; S-ind 2000 × 1, g4 500 × 4, g16 125 × 16; one κ per family shared by its members; SeedSequence over base, world, class, scenario, family, member; codes per Q9) | no |
| 6451 | development | 3 | A5 dev ledger records | no |
| 6453 | build hold-out (BUILD checks only) | 0–3 | same structure as 6451 | no |
| 6461 | test, order only | 0 | assignment of the CSPRNG-drawn families to classes and their order | yes |
| 6469 / 6470 / 6476 | test bootstrap | — | W1 / W2 / gate G4-2, NumPy `default_rng(seed)`, as RIP-3 §9 | yes |

Development κ values are the attacker's own draws from the public prior inside each dev stream: one κ per family,
shared by its members; families and members are indexed inside each stream, so no family or path is shared between
scenarios, worlds, purposes, the build hold-out (6453) and the test set. The BUILD writes this map, with the counts
per class, into a file whose sha256 is recorded before any test data are generated.

### 6.2 Test data (custody side)
- For each world and scenario, **separate** families: no family is shared between S-ind, g4 and g16, nor between
  W1 and W2. S-ind 25 families per class (1 sample each), g4 10 per class (4 samples), g16 5 per class (16 samples).
- Each test family's path seed is `secrets.randbits(64)` and its κ is drawn by `secrets.SystemRandom()` from
  exp(U(−2, 2)); both are stored in the vault with the labels; the ledger holds only the salted commitment
  (RIP-1 §3.2–§3.3). B-LR uses the same path seeds, without κ.
- **No reuse:** test data are generated once, after the code and the A9 specification are frozen; no development or
  hold-out stream can produce a test path (different source: CSPRNG vs SeedSequence), and no attacker reads the vault.
- The partial reproduction runs from the vault copy kept in the evidence (as RIP-1's attestation). That copy is
  written only after the predictions are sealed and the labels revealed; no attacker process and no step before the
  sealing can read it (R1-6).
- 6101–6103, 6111, 6112, 6201, 6211, 6301, 6311 and their bootstrap texts are never read.

## 7. Gates, hypotheses and outcomes (fixed before any build)
### 7.1 Validity gates (each failure is reported; affected cells are invalid)
- **G4-1** C-V1 as v0.6 (generators).
- **G4-2** (A7 against A6, on the subject itself). For c ∈ {B-LR, M2w2}, w ∈ {W1, W2}, s ∈ {S-ind, g4, g16},
  t ∈ {asset, period, joint}: let acc_A7 and acc_A6 be the test-set accuracies, and L the 2.5th percentile of acc_A6
  over B = 2000 stratified family-bootstrap replicates drawn with `default_rng(6476)`. The cell passes iff
  **acc_A7 ≥ L**. G4-2 passes iff all 36 cells pass. A failed G4-2 makes the run R4-INVALID (§7.3); it is not
  repaired.
  **Order (fixed; R2-2), one generator `default_rng(6476)` consumed in exactly this nesting:** candidate B-LR, then
  M2w2 → world W1, then W2 → scenario S-ind, g4, g16 → target asset, period, joint → replicate 1 … 2000 → class_id
  0 … 15: draw that class's families with replacement (`rng.integers(0, n_c, size=n_c)`). Within a replicate the same
  draw gives both A6 and A7 accuracy for the cell. L = `numpy.percentile(values, 2.5)` (method "linear", the NumPy
  default, as RIP-3 code line 1429 uses).
- **G4-3** C-V4 utility nulls per world (v0.6 §7.1, DCR-03).
- **G4-4** ledger byte scan: zero hits.
- **G4-5** isolation: the attacker's access log shows no vault read; predictions sealed before labels revealed.

### 7.2 Hypotheses (stated before the run; any outcome is reported)
- **H4-1 (identity):** in W1 and W2, the paired reduction in joint identity, g = 16, M2w2 vs B-LR, under the maximum
  over attackers of §4.4, has a 95 % bootstrap interval with lower end > 0.
  **Bootstrap (fixed):** for world w, B = 2000 replicates with `default_rng(6469 + w)` (W1 6469, W2 6470). Each
  replicate resamples the g = 16 test families with replacement, stratified by class, and the **same** resampled
  families are used for B-LR and M2w2 (paired). Within each replicate b: compute every attacker's joint accuracy on
  the resample for B-LR and for M2w2; M_c(b) = maximum over **all entries of the g16 list of §4.4** for c; D(b) = M_B-LR(b) − M_M2w2(b).
  The interval is the 2.5th–97.5th percentile of D(b) (`numpy.percentile`, method "linear"). The maximum is
  recomputed inside every replicate, never taken from the point estimates.
  **Order (fixed; self-found S3-1, by analogy with R2-2):** per world, one generator; replicate 1 … 2000 → class_id
  0 … 15: `rng.integers(0, n_c, size=n_c)` over that class's g = 16 families; that one draw serves B-LR, M2w2 and
  every attacker in the replicate. H4-1′ re-uses the same draws (it drops A9 from the maximum only). The same procedure over the §4.4 list without A9 (and nothing else removed) gives H4-1′ (used only in §7.3).
- **H4-2 (utility):** M2w2 passes every v0.6 §7.2 floor in W1 and W2.
- **H4-3 (attacker sensitivity, descriptive):** the reduction under A9 alone is reported with its interval.

### 7.3 Outcomes (exactly one; checked in this order, the first that applies is reported; no re-run, no change)
1. **R4-INVALID:** any gate G4-1 … G4-5 fails (the failed gates and cells are named; raw values kept).
2. **R4-NOT-CONFIRMED-UTILITY:** all gates pass; H4-2 fails in W1 or W2 (whatever H4-1 is; identity reported).
3. **R4-CONFIRMED:** all gates pass; H4-2 holds; H4-1 holds in W1 and W2.
4. **R4-ATTACKER-SENSITIVE:** all gates pass; H4-2 holds; H4-1 fails in a world; H4-1′ (without A9) holds in both.
5. **R4-NOT-CONFIRMED-IDENTITY:** all gates pass; H4-2 holds; H4-1 fails in a world; H4-1′ fails in a world.
Lines 1–5 cover every combination of gates, H4-1, H4-1′ and H4-2 and are mutually exclusive by their order.
**One world:** "holds" always means holds in W1 **and** W2; a failure in one world is a failure of that hypothesis.
The report gives every hypothesis per world (holds / fails, with its interval), so a one-world failure is visible and
named (e.g. "R4-NOT-CONFIRMED-IDENTITY: H4-1 fails in W2 only").
Also reported for every outcome: the full privacy × utility table (asset, period, joint × S-ind, g4, g16 × W1, W2,
per attacker and maximum, with chance), and the RIP-3 limits that still apply: asset identity is **not** reduced by
M2w2 on 6211, and the M2 identity numbers are lower bounds for attackers outside §4.

## 8. Controls
- Everything in §4–§7 is frozen with the design's sha256 before BUILD. Code is committed before the test data exist.
- Development data only for any fitting; the test set is generated once, scored once, assembled once.
- Independent re-score (re-derives every number from the job files) and partial reproduction, as RIP-3 §7.
- Failures go to FL and are reported, not repaired; a re-run needs a recorded founder decision and a review.

## 9. Stages, with the fewest review rounds that keep every check
1. **Design round (one):** reviewer reviews this draft **and** delivers the A9 specification in the same reply. Claude
   answers every point in one response (FIXED / REJECTED with evidence / NEEDS-ALI). Founder freezes the design.
2. **BUILD (one branch):** custody κ in the vault (the RIP-1 Vault today stores c, a, b, m only: extension needed),
   A9, ledger scan, RIP-4 driver and scorer, tests and mutation checks, full suite run alone, CI equivalent to the
   tree, one build review (code + A9 conformance), merge.
3. **RUN (one authorisation):** pre-flight, test set on the founder's computer, re-score and partial reproduction,
   one evidence package, one result review.
Founder lines needed: (a) freeze + BUILD with push / publication / merge if CI is green on both systems; (b) RUN of the
registered test set after the build review; (c) merge of the results. (a) and (b) can be given together in the
conditional form of OD-S9-28, if the founder wishes.

## 10. Cost (not measured)
RIP-3 eval measured 41.6 CPU-h for 13 cells × 2 worlds. RIP-4 has 2 cells × 2 worlds plus A5 and A9 (specified). Its
run time is measured in the BUILD (one development family per cell and attacker, timed); **no estimate is given
before that measurement.**

## 11. Open points
1. Seeds of §6 re-checked against the whole tree at freeze time (freeze-time condition; not done yet).

## 12. Changes v0.1 → v0.2 (round RIP4-DESIGN-R1)
| R1 point | Change |
|---|---|
| 3 outcome coverage | §7.3 rewritten: five outcomes, ordered, exhaustive and exclusive |
| 4 bootstrap of H4-1 | §7.2: maximum over attackers recomputed in every paired replicate; seeds fixed |
| 5 data map | §6.1 index map and §6.2 separation; no test reuse |
| 6 B-LR | §1: same test paths, no κ |
| 7 G4-2 | §7.1: acc_A7 ≥ 2.5th percentile of A6, 36 cells, seed 6476 |
| R1-1 (BLOCKER) outcomes | §7.3 ordered, exhaustive; one-world rule added |
| R1-2 (MAJOR) bootstrap | §7.2 as point 4 |
| R1-3 (MAJOR) dev map | §6.1, §6.2 as point 5; A9 rows follow the A9 spec |
| R1-4 (MAJOR) B-LR | §1 as point 6 |
| R1-5 (MINOR) G4-2 | §7.1 as point 7 (equality passes: acc_A7 ≥ L) |
| R1-6 (MINOR) repro secrets | §6.2: vault copy written after sealing, unreadable before |
| A9 | transcribed verbatim; Q1–Q10 open (gaps in the received text) |
| **R2** | |
| Q1–Q10 | answers inserted verbatim (A9 file §A) |
| R2-1 (MAJOR) standardisation | A9 file §B-1: divisor 1.0 if σ < 1e-12; discrepancy with the R1 text recorded |
| R2-2 (MAJOR) G4-2 order | §7.1: nesting and percentile method fixed |
| R2-3 (MINOR) class manifest | §6.1: manifest of the list values, hashed |
| R2-4 (MINOR) seed check | stays a freeze-time condition (§6, §11); not claimed done |
| S3-1 (self-found) H4-1 order | §7.2: resampling order fixed like G4-2 |
| **R3** | |
| R3-1 (BLOCKER) attacker list | §4.4: complete list per scenario, each entry separate; A5 fields fixed from RIP-1 code (hash); A5-delta and A6-V1 excluded with reason; schema check in G4-4; §7.2 and H4-1′ refer to the list |
| R3-2 (MINOR) §11 | only the seed check remains |
| R3-3 (MINOR) §10 | cost now waits for BUILD timing, not for A9 |
| R3-4 (MINOR) decision package | RIP-4 row updated to v0.4 |

## 13. v0.4.1 (founder decision OD-S9-30, 2026-12-01 12:34)
- **E1** (FL-056): §6.1 development row above; condition: sizes and nesting identical to RIP-3 IC3-04.
- **A9 answers** (`docs/research/RIP4_A9_SPEC_ADDENDUM_Q11-Q13.md`, verbatim): Q11 — the world simulators keep their
  algorithm and take their random numbers from a PCG64 compatibility interface (the functions they call: `gauss`
  in W1, `gauss` and `gammavariate` in W2, inventoried 2026-12-01); Q12 — A9 for B-LR is trained the same way on
  B-LR development data (r̃, no κ draw), one model per (world, scenario); Q13 — the series as released, actual
  length 511 (x_1 … x_N, N = 511), checked structurally.
- **FL-057 platform: option (a)**, a Linux virtual machine on the founder's computer with RIP-1's isolation
  (separate uid, `unshare`, `setpriv`), on condition that the isolation is proved in practice (G4-5: different
  system identity; no read of the vault or its key; the boundary works; denied attempts fail and are logged;
  negative tests catch a breach) and that the environment requirements and their cost are presented before any
  set-up that needs the founder. §9's "on the founder's computer" means inside that virtual machine.
