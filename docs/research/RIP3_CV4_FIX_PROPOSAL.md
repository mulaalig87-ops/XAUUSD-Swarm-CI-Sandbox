# C-V4 in select(): fix proposal for FL-052 (proposal only, no code)

**Date:** 2026-11-29. **Base:** main 966e5e4, design v0.4 (frozen), founder decision OD-S9-26, FL-052.

**Status:** a written proposal. No code, test or documentation file has been changed, and nothing has been run,
committed or pushed.

**v2 (2026-11-29).** This version adds the three conditions from the review: equivalence scope (C1), raw-data
integrity (C2) and the audit of downstream consumers (C3, done statically at 966e5e4, in §2a). It also corrects one
claim in §3 about the rescore script. Q1–Q3 in the review were answered in the reviewer's text. They take effect only
when the founder confirms them in his own words.

## خلاصة بالعربية

**ما يقترحه الإصلاح:**
- تقرأ `select()` بوابة C-V4 في مجموعة eval.
- إذا فشلت البوابة في عالم ما، لا تُعدّ الحدود الدنيا لأي مرشح في ذلك العالم ثابتة. عندها يُسجَّل الاختيار في الفئتين P وS «غير محسوم» (`undetermined_cv4`)، ولا يُسجَّل FC-1 فشلاً.
- هذا تطبيق قرارك OD-S9-26 نفسه، ولا يُطبَّق بأثر رجعي.

**ما لا يتغير:**
- إذا نجحت C-V4 في كل العوالم، يبقى الناتج مطابقاً بايتاً ببايت للكود الحالي.
- مجموعة confirm لا تتغير.
- نتيجة Eval 6201 المجمّدة لا تُلمس.

**الحجم المتوقع:** نحو 40 سطراً في `rip3.py`، وتعديل رسالة واحدة في `scripts/rip3_run.py`، وأحد عشر اختباراً.

**حدود الإصلاح:** لا يحسم الإصلاح اختيار 6201. هو يغلق FL-052 ويمنع تكرار الفجوة في أي مجموعة مستقبلية. حسم الاختيار علمياً يحتاج قراراً منفصلاً، انظر القسم 7.

## 1. The gap (FL-052, unchanged)

- `gates()` computes C-V4 per world, from B-LR (lines 1409–1414).
- `select()` reads only C-V2 (line 1458).
- Design §7.1 and §7.4 step 1, together with IC3-17, IC3-23 and IC3-25, require the selection to rest on cells that
  pass every validity gate, with the floors holding in both worlds.

## 2. Proposed rule (R1–R8)

**R1. When it applies.** Only for the evaluation set (`set_name == "eval"`). For each scored world `w`:
`cv4_ok[w] = gates["C-V4"][w]["pass"] is True`. A missing C-V4, a missing world, or a value that is not a bool
counts as **failed**. This is fail-closed, the same convention as IC3-25 ("missing, extra or unreadable counts as
failed"). See **Q1**.

**R2. What a failure affects.** If `cv4_ok[w]` is False:
- The §7.2 floor checks of every candidate in `w` are **not established**. This is OD-S9-26 items 1–2.
- The raw values stay in `floors` unchanged.
- Identity cells in `w` are not touched (item 3).
- The other world is not touched (item 4).

**R3. Effect on the classes.** Class membership needs `uact_power` in every scored world (line 1454), and the class
floors need both worlds (IC3-17, `class_floors_hold`). So one failed world makes both P and S not determinable.
For each class K:

```
selection[K] = {"status": "undetermined_cv4", "cv4_failed_worlds": [...],
                "chosen": None, "nearest_competitor": None}
```

- There is no `ranked` list, so no candidate can be read as adopted. This follows OD-S9-26: neither M2w2 nor M1.
- `classes[c]` is written as a descriptive string, following the existing convention (`"floors incomplete (not in
  the selection)"`, line 1452): `"class not established: C-V4 failed in W2 (not in the selection)"`.

**R4. FC-1.** `fc["FC-1_K"] = None` for an undetermined class: not decided, neither true nor false. A new key is added:
`fc["SEL_UNDETERMINED_CV4"] = [failed worlds]`. OD-S9-26 says FC-1 is not recorded as candidate failure, and
`False` would wrongly claim that a valid pool exists. See point **P1** in §8.

**R5. The confirmatory step.**
- `confirm_cells()` already returns `[]` when no class has a chosen candidate, so the confirm set is not scored. No
  change is needed there; a test is added.
- `fc3()` gets a precise note for this case: `"selection undetermined on the evaluation set (C-V4 failed in ...)"`.
  The current note says FC-1, which would be wrong here.

**R6. No change when C-V4 passes.** When C-V4 passes in every world, the output of `select()` is byte-identical to
966e5e4. This is proven the same way as IC3-25: the current `select()` is kept in the tests as a reference copy and
compared on fixtures.

**R7. Confirm set.** No change. IC3-23 says C-V4 there is reported, not gating.

**R8. Order of rules.** C-V2 (FC-4, the A6_TRACTABLE restriction) is applied as now. R2–R4 then apply on top. Neither
rule lifts the other.

## 2a. Downstream consumers (condition C3): static audit at 966e5e4

The audit was done by reading only:
`git grep -n -E "FC-1|selection|ranked|confirm_cells|nearest_competitor|\"chosen\"|classes"` over `src` and `scripts`,
then reading each hit.

| # | Consumer | What it reads | Effect of `undetermined_cv4` | Planned handling |
|---|---|---|---|---|
| U1 | `select()` (rip3.py 1433–1472) | gates, floors, matrix | The change site | R1–R4, R8 |
| U2 | `confirm_cells()` (1475–1486) | `selection[K].chosen`, `.nearest_competitor` | Both None, so it returns `[]` | No code change; test T6 |
| U3 | `fc3()` (1515–1534) | `selection[K].chosen` | It would return the FC-1 note, which is wrong here | New note naming C-V4 (R5); test T6 |
| U4 | `pareto(out, cls)` (1543–) | `cls[c] == K` | The "class not established" string matches neither P nor S, so the result is `{}` | No code change; test T9 |
| U5 | `scripts/rip3_run.py` 323–325 (confirm set) | `confirm_cells()` | Refuses with "no chosen candidate … (FC-1 in both classes)", which is wrong here | Message distinguishes `undetermined_cv4` and keeps the refusal; test T10 |
| U6 | `scripts/rip3_rescore.py` | matrix and utility means only | None | No change (see §3) |
| U7 | Other readers of `FC-1` as a bool in `src`/`scripts` | — | None found | — |

- **Tests.** Existing tests that assert boolean FC-1 values all have C-V4 passing in their fixtures. They stay valid
  by R6. This is to be confirmed by running them; it is not claimed here.
- **`None` is never read as a bool.** No code path may test `if fc["FC-1_K"]` or `not fc[...]`. Test T11 scans the
  module for such uses.

## 3. What does not change

- **Eval 6201:** `eval_results.json` (sha256 `4ff4f1e7…020a`) and the 76 evidence files are not touched.
- **Design and records:** design v0.4, the protocol, seeds, scores, the authorisation registry and `docs/reference/*`
  are not touched.
- **Re-verification of 6201:** DEC-145 binds commit 966e5e4. Any re-verification of 6201 therefore stays at 966e5e4.
  Evaluating 6201's jobs with the new code would give a different `selection` (undetermined). That is intended, is
  not a defect, and is not done. The reading of 6201 stays OD-S9-26.
- **Correction to v1.** `scripts/rip3_rescore.py` re-derives only the matrix attacker values and the utility means; it
  does not compare `selection`, `classes` or `fc` (lines 30–50). So the fix does not change its result on 6201. This
  also means the rescore does not re-check the selection at all. I record this as an observation, not a new failure.
  Whether it should be one is for the founder.

## 4. Documentation

- **Where:** a new item, **IC3-28**, in `rip3.py` (the IC3 list) and in `RIP3_BUILD_NOTES.md`.
- **Scope:** forward-only. It governs results produced by the new code, and states that it does not apply to 6201.
  See **Q2**.
- **FL-052:** closed by the merge of the fix, with the commit and the tests that prove it.

## 5. Tests

All tests are synthetic, built from fixtures without running worlds.

| # | Test | Expected |
|---|---|---|
| T1 | C-V4 fails in W2 only | P and S `undetermined_cv4`, `cv4_failed_worlds == ["W2"]`, `chosen` and `nearest` None, `FC-1_P` and `FC-1_S` None, `SEL_UNDETERMINED_CV4 == ["W2"]` |
| T2 | C-V4 fails in W1 only | Same as T1, with `["W1"]` |
| T3 | C-V4 fails in both worlds | Same, with `["W1","W2"]` |
| T4 | C-V4 passes in both worlds (condition C1) | Output identical to the reference copy of the 966e5e4 `select()` (R6), compared by deep equality. The cases cover: every IC3-25 fixture; a generated grid of each of the six floors True/False in W1 and in W2; reductions with and without the joint rule; C-V2 pass and fail; classes P, S and floors incomplete; one world scored only; ties at the rank value. **The claim is equivalence on the cases tested, listed in the test, not in general.** |
| T5 | C-V4 missing, a world missing, or `pass` not a bool (`None`, `"true"`, `1`) | Treated as failed (R1) |
| T6 | `confirm_cells()` on an undetermined result | `[]`; `fc3()` note names C-V4, not FC-1 |
| T7 | Raw data under a C-V4 failure (condition C2) | In T1–T3, `matrix`, `floors` (every value), `gates` and `reductions` are deep-equal to the reference. `reductions` is computed inside `select()`, so it is checked explicitly. The input `out` is not changed in place (deep copy before and after). W1 values are identical when only W2 fails, and the reverse. |
| T8 | `set_name == "confirm"` with C-V4 failed | Selection logic not applied; behaviour as now (R7) |
| T9 | `pareto()` on an undetermined result | `{}` (U4) |
| T10 | `rip3_run.py` confirm path on an undetermined eval result | Refuses; the message names `undetermined_cv4`, not FC-1 (U5) |
| T11 | No boolean use of FC-1 | Static check that no code in `src`/`scripts` reads `FC-1_*` as a truth value |

**Plus:**
- The full suite runs alone with the recording script (FL-033/FL-034).
- The CI-equivalent run follows FL-032.

## 6. Acceptance criteria

1. T1–T11 pass, and the full suite passes with no test changed except the new ones.
2. The diff touches only `select()`, the `fc3()` note, the confirm-path message in `scripts/rip3_run.py`, the IC3-28
   text, the tests and the documentation.
3. There is no change to `gates()`, the floor computations, the identity computations or the assembly.
4. Every frozen file has the same hash before and after.
5. A release record in `RELEASES.md`, then the CI-equivalent run, then a merge only with the founder's approval.

## 7. What the fix does not do (for the founder)

- **It does not decide 6201.** After the fix the selection stays undetermined. A decided RIP-3 selection would need a
  **new evaluation set** (new seed, new authorisation). That is a protocol decision and is not proposed here.
- **It does not explain the W2 null anomaly.** In W2, the B-LR U-event null flag is 0.6775 against 0.072, and the
  U-act null false alarm is 0.0775. These numbers may point to a property of W2 or of the null machinery. A read-only
  diagnosis from the existing evidence is possible, but needs separate approval.
- **Its value is preventive.** It closes FL-052, so that any later set cannot pick a candidate on cells that a failed
  gate makes unusable.

## 8. Founder questions and my points

**Questions for the founder:**
- **Q1.** If C-V4 is missing or unreadable: fail closed, treated as failed (**recommended**, the IC3-25 convention),
  or stop with an error?
- **Q2.** May IC3-28 be recorded as a forward-only implementation rule? **Recommended**: the code needs a recorded
  rule, and it does not touch 6201.
- **Q3.** Which base for the fix branch? Main **after** merging `docs/cv4-gap-record` (9c4ae70), so that FL-052 and
  OD-S9-26 are in main before the fix that closes them (**recommended**). Or main 966e5e4 now.

**My technical points, open to review:**
- **P1.** `FC-1 = None` for an undetermined class. The alternative, a separate flag with FC-1 kept boolean, keeps
  the schema but leaves FC-1 = False, which reads as "a pool exists".
- **P2.** No `ranked` list for an undetermined class. This prevents a later reader from treating the first entry
  as the choice.

## 9. Steps, each with its own founder approval

1. Approve this proposal and answer Q1–Q3.
2. Code and tests on a local branch, then the full suite. Report: diff, hashes, suite record.
3. Push to the private repository, then the Sandbox snapshot and CI (FL-032).
4. Merge into main, which closes FL-052.
