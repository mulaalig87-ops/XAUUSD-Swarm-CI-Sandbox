# RIP-4 BUILD notes (design v0.4.1, A9 spec + Q11–Q13, FL-058 addendum C1–C6; OD-S9-29/30/31). SYNTHETIC ONLY.

No RUN. Seed 6461 is reachable only through `rip4_auth.verify` (no RIP-4 authorisation exists). Every result below is
from Claude's Linux workspace (root, 2 cores, Python 3.13, numpy 2.5.3), not from the founder's VM.

## 1. Components
| Part | File | Design source |
|---|---|---|
| Scorer: §4.4 entries, point, H4-1, H4-1′, H4-3, G4-2, outcomes | `src/xauusd_swarm/rip4_score.py` | §4.4, §7 |
| A9 (43 features, shrinkage LDA) | `src/xauusd_swarm/rip4_a9.py` | A9 spec, Q11–Q13 |
| Development data (PCG64 interface, E1, A9 map, released series) | `src/xauusd_swarm/rip4_data.py` | §6.1 E1, Q9, Q11, Q13 |
| Series attackers A1–A4, A6–A9 and ledger attackers A5 | `src/xauusd_swarm/rip4_attack.py` | §4.1–§4.4, C3 |
| Custody (κ vault, `params_fixed` RIP-4 rule, `data_released`), order, released files, export, regeneration, utility, driver | `src/xauusd_swarm/rip4_run.py` | §2, §6, §9, C1, C2, C4, C5, C6; FD-01-D53 |
| RUN authorisation check (separate registry, 'RIP-4 RUN' heading) | `src/xauusd_swarm/rip4_auth.py` | OD-S9-29 |
| Attacker entry point inside the sandbox | `scripts/rip4_attacker.py` | C5 |
| Independent re-score | `scripts/rip4_rescore.py` | C5 |
| WSL2 commands | `docs/research/RIP4_VM_SETUP_WSL2.md` | OD-S9-30 |
Isolation is RIP-1's, unchanged (`rip1.sandbox_run`, `read_output`, `scan_ledger`; `rip1_attack.probes`).

## 2. Named tests of the addendum (OD-S9-31) → where they are
| Addendum check | Test |
|---|---|
| C1: 6461 not registered or spent in RIP-3 | `test_rip4_run.py::test_seed_registration_c1` |
| C1: same pairs, same order, same truth for both candidates | `test_rip4_rehearsal.py::test_rehearsal_custody_chain` (`paired_sequences_equal`) |
| C2: statement keys exactly {action, family, nonce, params_commitment} | `test_statement_keys_exact_and_ten_fields`, `test_params_fixed_refuses_any_extra_key` |
| C2: ledger byte scan over κ (repr and hex), salt, path seeds of dev and test: 0 hits | `test_ledger_scan_finds_no_secret_and_catches_a_planted_one`; rehearsal (256 κ, 256 salts, 704 seeds, key: 0 hits) |
| C2 / G4-4: snapshot field set = the 10 fields | `test_statement_keys_exact_and_ten_fields`; rehearsal `ledger_schema_ok` |
| C3: A5 entries, formula reused, absent component stops the run | `test_a5_entries_and_comb_formula` |
| C4 layer 1: same seed → same permutation; recorded order = it | `test_order_reproducible_and_complete`; rehearsal records `order` |
| C4 layer 2: exported κ + salt recompute the commitment | `test_commitment_recomputes_from_export_and_mismatch_is_caught`; rehearsal `export_check` |
| C4: byte-identical regeneration of every data file | `test_released_files_regenerate_byte_identical`; rehearsal `regeneration.identical` (4 files) |
| C4: vault ciphertext sha256 before sealing; export sha256 in the result; export only after seal and reveal | `rip4_run.run` (fields `vault_ciphertext_sha256_pre_attack`, `custody_export_sha256`); order in code; rehearsal |
| C5: four runs, input / code / prediction hashes, probes, return code, leftover processes | rehearsal; `test_validate_predictions_strict` |
| C5: independent re-score | `test_rehearsal_rescore_identical_and_catches_a_change` |
| C6: 640 per world, 1280 in all; paired | `test_counts_c6`, `test_m2w2_is_kappa_times_blr_on_the_same_paths` |
| G4-5 / FL-057: negative isolation test | `test_negative_isolation_breach_is_caught` |
| G4-5: truth read only by the operator after the seal | `test_isolation_record_requires_reads_after_seal_by_operator` |
| C6: family-id sets of the six (world, scenario) blocks disjoint; dev-ledger families distinct from test | `test_rehearsal_custody_chain` (C6 block) |

## 3. Results in Claude's workspace (2026-12-01)
- `tests/test_rip4_run.py`: 27 passed. `tests/test_rip4_a9_score.py`: 41 passed.
- `tests/test_rip4_rehearsal.py` (root): 3 passed in 452.6 s: the whole chain on base 6453 with reduced sizes
  (fpc 2/1/1, E1 x1 64, A9 64, utility 1 pair per class, B = 50). Rehearsal outcome R4-INVALID (G4-2 failed at
  these sizes: A7 trained on 64 series per class is below A6). This is a rehearsal and not a RIP-4 result.
- Mutation check of the new behaviours (scratch copy; each change must make `tests/test_rip4_run.py` fail): 10 of 10
  caught (`docs/results/rip4_build/mutation_run_score.txt`). A9 and scorer: 8 of 8 (`mutation_a9_score.txt`).

## 4. Cost (B13), measured unit costs in this workspace, one process
Measured: one full-size series-attacker call (M2w2, W2, g16) 673.8 s; utility truth 8.46 s/pair (W1), 2.75 s/pair (W2). Estimate for the whole RUN: about 4 h in one process on this machine class; the founder's VM is not measured. Details: `docs/results/rip4_build/cost_b13.txt`.

## 5. Open items
- The RUN needs a separate founder authorisation (OD-S9-29).

## 6. Founder's VM (WSL2), 2026-12-01
- `wsl --status`: an `Ubuntu-24.04` distribution (WSL2) already existed. The reviewer had said so earlier; Claude had
  recorded that no record of it existed in the repository or memory — true of the records, but the distribution
  itself did exist. Corrected here.
- FD-01: RIP-4 uses a separate distribution `xauusd-rip4` (`wsl --install Ubuntu-24.04 --name xauusd-rip4`), not the
  existing one; `.wslconfig` not changed.
- Reviewer RIP4-BUILD-1: item 1 (MAJOR, step 0 of the set-up file contradicted step 1) fixed; item 2 (MINOR, skip
  reasons) shown by `pytest -rs`.
- FL-060 (venv under /home) and FL-061 (world-writable `/run/shm`, `/var/crash`) found there and fixed; see FL.md.
- In `xauusd-rip4` (code 7906954): isolation 5 passed; full suite as root 1494 passed, 3 skipped (reasons shown by `pytest -rs`:
  `tests/test_rip3.py:218` sklearn, `:309` and `:330` scipy, not in the lock; `vm_xauusd-rip4_skip_reasons.txt`); FL-057 closed (2026-12-02).
