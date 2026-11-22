# Handoff — state as of 2026-11-30 (v0.6) (RIP-3 section; other sections as last updated)

## RIP-4 BUILD — state 2026-12-01 (branch `rip4/build`, local only)
- Scope: OD-S9-29 / OD-S9-30 / OD-S9-31; engineering choices FD-01-D53. No RUN; no registered seed used.
- Built: scorer, A9, development data, attackers (A1–A9, A5), custody / ledger / vault for κ, driver
  (`rip4_run.py`), authorisation check (`rip4_auth.py`), attacker script, re-score, WSL2 commands.
  Status and the named-test map: `docs/research/RIP4_BUILD_NOTES.md`.
- Next: full suite alone → release record → founder's line for push / Sandbox CI / merge → BUILD review package for
  the reviewer → WSL2 set-up (FL-057 closes only after the isolation proof in the VM) → a separate RUN authorisation.
- RIP-3 result documents (branch `docs/rip3-closeout-rip4-design`) wait for the founder's own line to merge.

## Where things are
- Repository: github.com/mulaalig87-ops/XAUUSD-Swarm (private; renamed from XAUUSD-Swarm-Build on 2026-11-16). All branches and history are
  pushed. `main` holds every merged component.
- Governing documents: `docs/reference/` (Unified Candidate 01, Stage-4 index, Stage-6/7 registers,
  WP7-01…WP7-07, test and validation plans, execution plan 07). Section markers ⟨س N⟩ refer to the
  candidate.
- Founder decisions in this repo: `docs/DECISIONS.md` (FD-01 delegation).
- Releases and file hashes: `docs/RELEASES.md`.

## Stage status
- B7 closed; B8 open (build). Unit tests on synthetic data are authorised (register §34).

## Components merged in `main` (dependency order, WP7-01 §5)
| WP | Layer | Module | Merge |
|---|---|---|---|
| WP8-01 | repo setup (Windows package) | `scripts/wp801_*` | package 02 (5b4622b4…), run on Windows 2026-11-16 |
| WP8-02 #1 | governance + ledger | `ledger.py`, `identity.py`, `charter.py` | d3d63110 |
| WP8-02 #2 | 2 claims charter | `claims.py` | 6971c830 |
| WP8-03 | 3 custody/blinding | `custody.py`, `representations.py` | 8e48ee49 |
| WP8-04 | 9 court + 10 knowledge/lineage | `court.py`, `court_service.py`, `knowledge.py` | 7a4feef8 |
| CI | GitHub Actions | `.github/workflows/tests.yml` | c92b7161 |
| CI fix | 2 POSIX-only tests made platform-aware (Windows failed 2/277) | tests only | 7518cd4 |
| WP8-05 | 4 inventory/C0/transforms + 5 slicing/purge/embargo/availability | `inventory.py`, `slicing.py` | see RELEASES |
| WP8-05b | review R1 fixes (FD-01-D11) | `inventory.py`, `slicing.py` | see RELEASES |
| WP8-05c | review R2 fix (audit completeness) | `slicing.py` | see RELEASES |
| WP8-06 | 6 evidence economy (gates, separation, adequacy, Final) + TP-88 (Holm FWER) | `evidence.py` | see RELEASES |
| WP8-06b | review R1 fixes (atomic Final opening) | `evidence.py` | see RELEASES |
| WP8-06c | review R2 fix (signed opening manifest) | `evidence.py` | see RELEASES |
| WP8-06d | review R3 tests | `tests/test_evidence.py` | see RELEASES |
| WP8-07 | 7 discovery system (paths, minds, channels, proposals, queue) | `discovery.py` | see RELEASES |
| WP8-07b | review R1 fixes | `discovery.py` | see RELEASES |
| WP8-08 | 8 falsification/confirmation (stages, nulls, rediscovery, drift) | `falsification.py` | see RELEASES |
| WP8-08b | review R1 fix + controls registry (axis start) | `controls.py`, `falsification.py` | see RELEASES |
| WP8-08c | review R2 fix (verifiable control execution) | `controls.py` | see RELEASES |
| WP8-08d | review R3 fix (independent re-execution) | `controls.py` | see RELEASES |
| WP8-09 | cross-cutting axis: control matrix + governance audit | `controls.py`, `governance_audit.py` | see RELEASES |
| WP8-09b | review R1 fixes (all tool kinds gated) | `controls.py`, `governance_audit.py` | see RELEASES |
| WP9-01a | ledger-level end-to-end integration | `tests/test_integration.py` | see RELEASES |
| WP9-01b | G1 paths Z / G-Z / R and flows | `paths.py`, `tests/test_paths.py` | see RELEASES |
| WP9-01c | review R1 fixes (R origin, closed fields, full-state replay) | `paths.py`, tests | see RELEASES |
| WP9-01d | review R2: recursive full-state comparison | `tests/test_integration.py` | see RELEASES |
| WP9-02a | G3 null generators; TP-21/tool null-card controls | `nulls.py`, `control_runs.py`, `scripts/wp9_02_null_controls.py` | see RELEASES |
| WP9-02b | TP-47 C0 gate and TP-46 court controls | `gate_court_controls.py`, `scripts/wp9_02_gate_court_controls.py` | see RELEASES |
| WP9-02c | WP9-02 review R1 fixes (numeric validation) | `nulls.py`, `representations.py` | see RELEASES |
| WP9-02d | WP9-02 review R2: one numeric check (`numeric.finite_real`) | `numeric.py` and 8 modules | see RELEASES |
| WP9-02e | WP9-02 review R3: transform parameters, vault params, NaN leak-check hole | `representations.py`, `custody.py`, `slicing.py`, `nulls.py` | see RELEASES |
| WP9-02f | TP-81 and TP-82 (measure and declare) | `assumption_tests.py`, `scripts/tp81_tp82.py` | see RELEASES |
| WP9-02g | TP-81/82 review R1: IAAFT use restriction; TP-82 v2 metric | `controls.py`, `assumption_tests.py` | see RELEASES |
| WP9-02h | TP-81/82 review R2: IAAFT restriction mandatory by card | `controls.py`, `nulls.py` | see RELEASES |
| WP9-02i | path 1 built; TP-21/tool v1, v2 FAILED (FL-011) | `path1.py`, `scripts/wp9_02_path1_controls.py` | see RELEASES |
| WP9-02j | path 1 v3 (OD-S9-02): FAILED 0.66 (FL-011 open) | `path1.py` | see RELEASES |
| WP9-03 | graded planted-leak test TP-50 / TP-50.0 | `leakcheck.py`, `scripts/wp9_03_tp50.py` | see RELEASES |
| WP9-03b | review R1 (path 1 + TP-50): card v2, wording, validity limit recorded | docs, `path1.py`, `leakcheck.py` | see RELEASES |
| WP9-04 | traceability TP-04/60/61; ت-09 / م-10 passage | `knowledge_passage.py`, `docs/WP9-04_TRACEABILITY.md` | see RELEASES |
| WP9-05a | cross-layer malformed inputs; statement guard; dry-run apply | `statement_guard.py`, `charter.py` | see RELEASES |
| WP9-05b | review R1 (WP9-04/05a): seen bypass, use-point skips | `knowledge_passage.py`, `controls.py` | see RELEASES |
| WP9-02k | path 1 v4 (OD-S9-05): PASSED all five controls; FL-011 closed | `path1.py`, `scripts/wp9_02_path1_v4.py` | see RELEASES |
| WP9-02l | path 1 v4.1 (review R1-01 of v4): exact constrained reference; PASSED; FL-011 closed | `path1.py` | see RELEASES |
| WP9-05 | engineering test report (draft); TP-11/TP-13 tests | `docs/WP9-05_ENGINEERING_TEST_REPORT.md` | see RELEASES |
| WP9-05c | `uses_events` gate for TP-09 (FD-01-D43 enforced) | `claims.py` | see RELEASES |
| WP9-05d | TP-30 re-ID measured and declared (FD-01-D44) | `reid.py` | see RELEASES |
Tests: 1083 passed in the full suite (incl. heavy, Linux; main 634800a, tree 57f961e). Merge gate: CI equivalent to the
tree in the public sandbox (run 45542579831 on snapshot bb04879: Ubuntu 1076 passed + 7 skipped, Windows 1066 passed +
17 skipped; OD-S9-13, FL-032); CI on the private repo is blocked by billing. A merge commit is not tested by itself: it is
accepted when its tree equals the tree that passed (tree equivalence), and that equality is checked after every merge.

## Next
1. Layers 4 and 5: done (WP8-05). Layer 6: done (WP8-06; FD-01-D12…D14). Layer 7: done (WP8-07;
   FD-01-D15…D17). Layer 8: done (WP8-08; FD-01-D18…D20).
2. Cross-cutting axis: done (WP8-09; FD-01-D24…D25).
3. Stage 9 opened by the founder (2026-11-17). Plan and gaps: `docs/STAGE9_PLAN.md`. Failure log:
   `docs/FL.md`. Done: WP9-01a (ledger-level end-to-end integration) and WP9-01b (G1: paths Z / G-Z / R,
   flows ت-03…ت-07, ت-18, R → Z refused; FD-01-D29). Founder chose discovery path 1 (OD-S9-01).
   WP9-02 part 1 done: null generators (G3) and TP-21/tool for 3 null cards (results in
   `docs/results/WP9-02_null_controls.json`; FL-007 failed then closed by v2, FD-01-D30/D31).
   WP9-02 part 2 done: TP-47 (C0 gate) and TP-46 (court) pass (`docs/results/WP9-02_gate_court_controls.json`).
   TP-81 / TP-82 measured and declared (`docs/results/TP81_TP82.json`, STAGE9_PLAN §6, §6.1); FL-009
   closed by the v2 metric (FD-01-D34); IAAFT use restricted at use points (review R1-01).
   Path 1 built (`path1.py`, card `docs/paths/PATH1_CARD.md`); v1–v3 failed (FL-011); v4 met the criteria but its reference
   left H0 (review); v4.1 PASSED all five controls (FD-01-D42; STAGE9_PLAN §7.2). FL-011 closed by v4.1. Heavy tests Linux-only (OD-S9-04).
   WP9-03 done: TP-50 (ت1–ت9) and TP-50.0 run (FD-01-D38); blind spots ت8 (≤ 0.03) and ت9 recorded in
   `docs/KNOWN_BLIND_SPOTS.md`.
   WP9-04 done: traceability of TP-04 / TP-60 / TP-61 (`docs/WP9-04_TRACEABILITY.md`); ت-09 / م-10
   built (`knowledge_passage.py`, FD-01-D39).
   WP9-05a done: malformed-input test; FL-013 (ledger written before a failing apply — critical, fixed)
   and FL-014 (validation gaps) fixed; FD-01-D40.
   WP9-05 report DRAFT: `docs/WP9-05_ENGINEERING_TEST_REPORT.md` — TP-30 re-ID measured and declared
   (FD-01-D44; above chance for every representation); TP-09 not built, reading FD-01-D43 accepted
   by the reviewer with the gate enforced in code (`uses_events` on every claim card). TP-11/TP-13 added.
   ChatGPT R2 on WP9-05: NO BLOCKER; R2-01 (TP-30 scope: not a Custody/Vault secrecy test) fixed in wording,
   Custody/Vault-drawn re-ID test deferred with trigger (D44 addendum). **B9 CLOSED by founder (OD-S9-06).** Open with the
   founder: CS-01-04 threshold; next stage not opened.
   Re-ID research programme (OD-S9-07): RIP-1 design v0.6 + code FROZEN (FD-01-D45, commit 206a0cd; ChatGPT
   R1–R6, final NO BLOCKERS; docs/audit/RIP_register.md). RIP-1 RUN DONE (one run, 2026-11-18): report docs/results/RIP-1_REPORT.md — current blindings
   do not hide identity in the synthetic world (A6 joint ≈ 1.0 for log_returns/tick_grid/volatility_time; level_residual
   strongest, asset 0.79–0.89); Δ in the ledger leaks the asset (0.75); isolation held. ChatGPT audit of the result: consistent,
   no re-run; wording fixed, reproduction attestation and independent re-score added. RIP-2 design v0.7 FROZEN (FD-01-D46, BUILD only); built on branch rip2/build, since merged into main (CI on the private repo
   blocked by GitHub billing, FL-022); build reviewed (B-R3: NO BLOCKERS); RIP-2 RUN DONE once (OD-S9-09, branch rip2/run): report
   docs/results/RIP-2_REPORT.md; result audit NO BLOCKERS (3 MINOR doc items fixed) — RIP-2 CLOSED; RIP-3 DESIGN ONLY
   authorised (OD-S9-10): design v0.4 docs/research/RIP3_DESIGN.md FROZEN (FD-01-D47, sha256 efb7e1631547…, final review NO BLOCKERS);
   BUILD authorised (OD-S9-11, floors confirmed): branch rip3/build (merged into main 1195603) — code src/xauusd_swarm/rip3.py, tests,
   build notes, IC report. BUILD checks (development seeds only): B1 attempt 4 PASS 10/10 (case 10 by the bounded block
   method IC3-22; 50-digit check B1-HP passes), B2 attempt 3 PASS 768/768, B3 FAILED (FL-030), B4 PASS. DCR-01 drafts
   v0.5 / v0.5r2 written, then NOT ADOPTED by the founder (OD-S9-12): the frozen v0.4 governs, no δ, acceptance rules
   unchanged; FC-4 expected for M3–M6 if the RUN confirms it. Reviews R-B1, R-B2: R-B2-02 CLOSED (founder accepted the
   B1-HP docstring fix in 61eff1b); R-B2-03 decided by OD-S9-12.
   **RIP-3 BUILD ACCEPTED** by the reviewer (2026-11-23, main 1195603, tree ddb3ce9); founder decision OD-S9-14:
   no RUN authorisation, 6201 / 6301 not to be used. Final status of every item: RIP_register.md «FINAL STATUS»
   and FL.md «FINAL STATUS» tables (FL-030 DECIDED, all others closed).
   R-B3-01, R-B2-04, R-B1-01, R3B-00 CLOSED. FL-032 / R-B2-01 CLOSED (reviewer ACCEPTED, 2026-11-23): founder decision OD-S9-13 —
   tree-equivalent CI in the public sandbox repo XAUUSD-Swarm-CI-Sandbox, green on Ubuntu and Windows for 155b00f,
   61eff1b, 5eeb005 (evidence: docs/results/rip3_build/test_runs/FL032_sandbox_ci/). CI on the private repo is still
   blocked by billing: every later commit gets CI the same way (parentless snapshot of its tree, unchanged workflow),
   and rip3/build was merged into main (1195603) after green sandbox CI on its head ad41547; later merges need the same. RUN needs its own
   authorisation; 6201 / 6301 unused; no «READY TO RUN».
   Delivery point verified read-only (OD-S9-15, 2026-11-23): main 775ce2b, tree eb1bbe0; sandbox run 45130818597
   (snapshot d4ea095) green on Ubuntu and Windows in two attempts, 884 each — CI equivalent to that tree. Record:
   docs/results/handoff_verification_2026-11-23/VERIFICATION.md. Its §3 differences 2–4 (stale lines here, commit-trailer
   wording, hook path) were fixed later under OD-S9-16; that record itself is unchanged.
   Then (2026-11-24 … 25): run readiness prepared only (OD-S9-17, merge fdf4508; reviewer «READY TO RUN» is a review, not
   an authorisation). FL-035 (the registry test forbade any authorisation): fixed by a consistency check (OD-S9-18,
   branch rip3/auth-registry-test, merge 9907d52; sandbox run green). A read-only audit of the run driver before DEC-145
   found FL-036 … FL-046 (OD-S9-19); reviews R1 and R2 (NOT APPROVED) and the Windows CI job led to FL-047 (public paths
   to the seeds 6201 / 6301 without authorisation), R1-1 … R1-4, R2-1 … R2-4 and FL-048 (git output decoded as cp1252
   on Windows), fixed in rounds 2–4 (OD-S9-20 … OD-S9-22) on branch rip3/run-hardening (head 4372808), reviewed NO
   BLOCKERS, sandbox run 45542579831 green on Ubuntu and Windows, merged into main 634800a (tree 57f961e) and pushed.
   The registered seeds are now usable only inside `rip3.authorised_scope`, opened from a recorded authorisation.
   Then: documentation batch OD-S9-23 merged (main 2c4a8de, tree a81a393; sandbox run 45676945706 green). Engineering
   audit of main 2c4a8de (read-only, 2026-11-25): item C-5 = FL-049 (the protocol's thread settings neither recorded nor
   enforced), MAJOR by the founder; fixed on branch rip3/thread-env (OD-S9-24: the driver takes OMP / OPENBLAS /
   MKL_NUM_THREADS before importing numpy, records them in every meta file and refuses the registered sets unless each is
   exactly 1; `rip3_auth.verify_registered` refuses likewise), full suite 1221 passed, sandbox run 45701574110 green on
   Ubuntu and Windows, merged into main 7d416f2 (tree eb33452) and pushed. FL-049 CLOSED.
   Batch after FL-049 (OD-S9-25, branch docs/fl049-closure, merged into main 44fde6a, tree 3452563): tests for audit items B-5, C-7, T7 and await; A-6
   documented as a known limit (no recovery procedure defined).
   Then (2026-11-26 … 29): founder authorisation DEC-145 (evaluation set 6201 only) recorded and merged (main 966e5e4,
   tree 047f8363). Pre-flight on the founder's computer: attempt 1 stopped by a script error and kept (FL-051),
   attempt 2 PASSED. The eval script's self-test passed 54/0. Evaluation run on the founder's computer, 2026-11-27,
   01:30 to 11:07:
   - 12 of 12 processes exit 0, assembled once;
   - re-score mismatches 0, partial reproduction 216 all identical;
   - total wall 9.618 h (stage B 9.603 h);
   - `eval_results.json` sha256 4ff4f1e74d5a3fbbdfaec4897834943ea46c16bf814b6bd14c0529190a02c20a.
   The evidence stays on the founder's computer (`records\2026-11-27_rip3_run_eval_DEC-145`, 76 files, not in this
   repository). It was reviewed in full: integrity and execution accepted. Known defect: SUMMARY.txt was hashed before
   its last line was written.
   The selection is **undetermined**. C-V4 failed in W2 (B-LR U-act null false alarm 0.0775 > 0.07), and select() does
   not apply C-V4 (FL-052). Founder decision OD-S9-26 (text of 2026-11-27, adopted 2026-11-29): neither M2w2 nor M1 is adopted, there
   is no class S selection, and FC-1 is not recorded as candidate failure. Confirm 6301 is not authorised.
   Fix proposal v2: `docs/research/RIP3_CV4_FIX_PROPOSAL.md`. Its engineering choices (Q1–Q3, P1, P2) are decided by Claude
   under FD-01 (FD-01-D48), at the founder's request; he may overturn them.
   FL-053 (CLOSED): a local commit (9c4ae70) was made on an approval that was not the founder's. It is kept unpushed and
   unmerged, and is not built on. The corrected records were merged into main 86847b4 (tree a3fc12dc).
   Then (2026-11-30):
   - The C-V4 fix (IC3-28), A-7 and C-6 (IC3-29) were merged into main 71188f0.
   - The W2 null diagnostic on development seeds (option A) found: U-act null in W2 0.058, U-event null in W2 0.68.
   - **Design v0.6 was adopted** (OD-S9-28; `docs/research/RIP3_DESIGN_v0.6.md`): U-act calibrated in W2, U-event
     as a rank-CUSUM calibrated per world, and DCR-03.
   - Calibration (`docs/results/rip3_build/w2_calibration.json`, bases 6111 and 6112): the holdout passed.
   - New registered sets: eval 6211 and confirm 6311. The v0.4 seeds are spent.
   - Run protocol v2.
   - FL-054 closed.
   - BUILD branch: `rip3/v0.6-build`.
   Latest `main`: 71188f0. The official delivery point stays 775ce2b (founder).
   INFO items need no action; skip reasons in CI output (`-rs`) and the Node.js 20 warning are a workflow matter for
   the founder.
   Next (OD-S9-28):
   1. Merge the BUILD if CI is green.
   2. The reviewer's review.
   3. The RUN authorisation's records on the merged commit.
   4. Evaluation 6211 on the founder's computer.
   5. Confirmation 6311 only if protocol v2 §5.0 holds and after the reviewer's review.
   Original evidence kept in the private repository, not published. FL-033: process error (push before the full suite finished).
   Order: RIP-1 Custody/Vault test → RIP-2 diagnosis → RIP-3 alternatives → RIP-4.
   ChatGPT review of WP9-01: R1 answered (WP9-01c), R2 answered (WP9-01d), `docs/audit/WP9-01_register.md`.
4. Do not build on the 12 assumptions without planned tests (WP7-04 §11).

## Founder's local copy (Windows)
- `E:\XAUUSD SWARM\repo` (moved from `C:\XAUUSD_SWARM_BUILD` on 2026-11-17; files verified by SHA-256,
  git fsck ok, HEAD 19bd1c35…; environments rebuilt from the lock files; 317 passed, 1 skipped there).
- `E:\XAUUSD SWARM\packages`: WP8-01 package 02 ZIP (5b4622b4…) and its extracted copy.
- This local repo has its own history from WP8-01 (no GitHub remote); GitHub `main` is the reference.

## Pending on the founder
- WP8-01 is done (package 02, founder's Windows run 2026-11-16; RELEASES.md).

## Open items (do not treat as decided)
- Axis (updated in Stage 9): controls RUN for null cards (TP-21/tool), C0 gate (TP-47), court (TP-46),
  path 1 (TP-21/tool: v1–v3 failed, v4 passed), plus TP-81/TP-82; time_reversal and zero_cond_mean have
  no matrix row (test procedure / model family undefined), so their use is refused (no row → no use); NOT built: TP-20 (distinguisher, not chosen),
  TP-50 leak types; audit schedule undefined.
- Layer 8: null generators and the sign-null family computations (N-a/N-a′/N-b) are not built
  (assumption tests TP-82, TP-83, TP-90); "justified" has no mechanical criterion; change-point via
  path ج (س 2211) not built; audit-sample size rule for blind rediscovery not in the sources; null
  validity now cites recorded control results (controls.py, FD-01-D21); the rest of the
  controls axis (per-tool matrix, governance audit, control code) is next.
- Layer 7: discovery engines themselves are not built (minds' own components); convergence and
  influence criteria and checkpoint dates (م-04 #3–#4, CS-04-13); null-card field list (§18.1 #6 not
  in the reference copies); blind cells not built before "proof of need" (ق-07); no path-retirement
  procedure (س 758 gives only a keep rule); ΔL|G analysis has no thresholds (D-01).
- Layer 6: the three budgets have no units in the sources (س 539) — gates and separation only;
  adequacy criteria / detectable-effect method are data; Reusable Holdout deferred (س 616); stop
  state undefined (س 617); R share and FWER/FDR [لاحق] (س 610, 618); Forward commitment (CS-03-05).
  TP-88 run for Holm/FWER only; its FDR part waits for an FDR procedure and the FWER/FDR decision.
- Layers 4–5: no project C0 rule exists (founder creates them, ق-11); slice count/size, embargo
  length and latency values are data (CS-03-07); C5 pending (س 426); Forward undefined (CS-03-05);
  block-level uncertainty for dependence is left to layer 8.
- A/B family structure and FWER/FDR: each family's freeze is blocked until a recorded decision
  exists (`court_policy_decided`). Only Holm/FWER is implemented.
- Importance rule: none («غير محدد: قاعدة الأهمية لم تُجمَّد»).
- CS-01-04 (announced re-ID threshold) and the allowed representation sets: open; G-Z release HARD-LOCKED.
- مع-54 (automatic lineage capture): "automatic" is a declared, signed attribution only.
- Classification into the 12 knowledge classes: no authority defined; records stay unclassified.
- OS-account separation for custody (key, vault, package store): a deployment requirement.
