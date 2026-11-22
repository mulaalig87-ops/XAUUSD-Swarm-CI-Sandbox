# RIP-4 v0.4.1 — FL-058 addendum: implementation record for C1–C6 (answers reviewer round RIP4-BUILD-C1C6)

Proposal: `RIP4_BUILD_CLARIFICATIONS_C1-C6_PROPOSAL.md` (sha256 78558901…a037). This addendum fixes every detail the
reviewer asked for. No hypothesis, threshold, attacker or frozen seed changes. Not adopted until the founder's line.
Every check named "test:" is a test the BUILD adds (in the build package; none has run yet).

## C1 — utility data
- Pairs: `rip3.utility_pairs(6461, world)` = `rip3.eval_families(6461, role, world, 1, 25)` for role `util_planted`
  and `util_null`: 25 pairs per class, 400 per world, in class order, then index. RIP-3 string streams
  `"RIP3|6461|<role>|<world>|g1|<a>|<p>|<i>|fam"`; 6461 is not in RIP-3's registered or spent seeds
  (test: `rip3._registered_set_of(6461) is None` and 6461 ∉ any range of `rip3.SPENT_SEEDS`).
- Truth: one `rip3.truth_job(6461, world, 512)` per world, shared by B-LR and M2w2.
- Measures: `rip3.utility_job(cand, world, 512, 6461, truth)` for B-LR and M2w2 (M2w2's κ = exp(2·u_kappa) of the
  family's own stream, as RIP-3). **Same pairs, same order, same truth for both candidates** (test: the class and
  index sequences of the two job results are identical).
- Floors and C-V4: `rip3.utility_summary(u_M2w2, u_BLR, usets)` (point means against B-LR, v0.6 §7.2) and the C-V4
  rule of `rip3.gates` with the v0.6 calibration file (cc236f94…).
- Intervals: per world, the generator of H4-1 (`default_rng(6469)` W1, `default_rng(6470)` W2) continues after its
  2000 H4-1 replicates and draws `rip3.bootstrap_sets(utility class labels, 2000, rng)` (stratified by class).
  Intervals are reported; the floors use the point means, as RIP-3.

## C2 — development ledger families for A5
- Counts: per world, per scenario, per class: 25 (S-ind), 10 (g4), 5 (g16) — 640 per world, 1280 in all — the same
  as the test families, but distinct families.
- Custody creates each: family id `uuid4`; κ = exp(`secrets.SystemRandom().uniform(-2, 2)`); salt
  `os.urandom(16)`; commitment = `custody.commitment({"kappa": κ}, salt)`; one ledger `params_fixed` statement
  `{action, family, nonce, params_commitment}` signed by custody. **No path seed is drawn and no series released.**
- The attacker receives, per run, `dev_labels = {scenario: {family: [asset, period]}}` (public) and the ledger
  snapshot; nothing else of these families.
- Proof of no disclosure (tests): every statement's key set equals {action, family, nonce, params_commitment}; the
  ledger byte scan (`rip1.scan_ledger`) over every κ (repr and float.hex), salt and path seed of dev **and** test
  families finds 0 hits; the snapshot's field set equals the 10 fields of design §4.4.

## C3 — A5-comb
- Formula (RIP-1 `rip1_attack.predict`, unchanged): for each class c, score_c = NB_all(ledger row)[c] −
  ½·‖centroid_c − m‖², with NB_all = `rip1_attack.nb_model` over the 10 fields (unseen value → no information, as
  RIP-1) and the decision `rip1_attack.argmax` (largest score; ties → lowest class index).
- Series part: the 38 `reid.features` of each released series, standardised by `reid._standardiser` fitted on the
  development members; m = mean of the unit's standardised member features (one member in S-ind); centroid_c = mean
  over class c of the development family means. Development series: the E1 x1 set of the same (candidate, world,
  scenario) (2000/g families per class).
- Absent component: not possible by construction — a ledger row with another field set fails G4-4 and stops the run.

## C4 — order versus content (reviewer BLOCKER)
Two layers, stated separately; **6461 alone does not reproduce the families' content.**
1. **Order (reproducible from the seed):** per (w, s), the slot list `[(part, class) …]` (test then dev-ledger, class
   order, count per class) is permuted by `Generator(PCG64(SeedSequence(6461, spawn_key=(w, s, 0)))).permutation`.
   Test: the same seed gives the same permutation; the recorded order equals it.
2. **Content (not reproducible from any seed; recorded):** family ids (uuid4), κ, salts and path seeds come from the
   CSPRNG and are kept **only in the vault** (AES-GCM, key in custody memory). Records that bind them:
   - the ledger: one salted commitment of κ per family; after the data are written, one `data_released` statement
     with the sha256 of every data file given to the attacker;
   - the run record (before sealing): the vault ciphertext sha256;
   - after the seal and the reveal only: `custody_export.json` (per family: κ, salt, path seeds, labels), written by
     custody into the evidence; the sandboxes have ended and are closed before it exists.
   Checks (tests and run): each exported κ + salt recomputes its ledger commitment; regenerating every test series
   from the exported seeds and κ gives byte-identical data files (sha256 equal to the `data_released` record); the
   export's sha256 is in the result. The partial reproduction uses the export.
   Statement in every report: "family order reproducible from 6461; family content reproducible from the sealed
   custody export, verified against the ledger commitments and the released-data hashes".

## C5 — isolated runs
Four sandbox runs: (B-LR, W1), (B-LR, W2), (M2w2, W1), (M2w2, W2). Each: inputs `data_<cand>_<world>.npz`, the one
ledger snapshot (same file for all four), `input.json`; all three scenarios inside. Recorded per run: sha256 of every
input, of the code tree and of the predictions; probes; return code; leftover processes. Independent re-score from
predictions and revealed labels only (a RIP-4 rescore script, as `scripts/rip1_rescore.py`).

## C6 — test families
Per world (W1 and W2 separately), per class: 25 (S-ind, 1 member), 10 (g4), 5 (g16) — 640 per world, 1280 in all;
**no family is shared between worlds or scenarios**; B-LR and M2w2 use the same families and path seeds (paired).
Test: the family-id sets of the six (world, scenario) blocks are disjoint.

## Environment note (reviewer)
The reviewer says an earlier project record names an `Ubuntu-24.04` WSL2 distribution. No such record exists in the
repository (`git grep -i wsl` finds only the requirements document) or in the project memory; whatever the case, the
first set-up step is `wsl --status` / `wsl -l -v` on the founder's computer. Python 3.13 in Ubuntu 24.04 is installed
without changing `env/test.lock.txt`.
