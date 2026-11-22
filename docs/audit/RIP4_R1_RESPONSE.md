# RIP-4 design — response to review round RIP4-DESIGN-R1 (received 2026-12-01 07:43)

| ID | Severity | Point | Status | Where |
|---|---|---|---|---|
| R1-1 | BLOCKER | outcomes do not cover all cases; one-world failures | FIXED | RIP4_DESIGN §7.3: five outcomes in a fixed order, exhaustive and exclusive; "holds" = both worlds; per-world reporting |
| R1-2 | MAJOR | order of maximum and resampling in H4-1 | FIXED | §7.2: paired family resampling, per-attacker accuracy and maximum recomputed in every replicate, CI from D(b); seeds 6469 / 6470; H4-1′ without A9 |
| R1-3 | MAJOR | unambiguous dev-data map | FIXED | §6.1 index map (SeedSequence over base, world, scenario, purpose; A9 rows follow the A9 spec), §6.2 separation; map file hashed before test data |
| R1-4 | MAJOR | B-LR measurement | FIXED | §1: same test paths and families, no κ |
| R1-5 | MINOR | G4-2 executable definition | FIXED | §7.1: acc_A7 ≥ 2.5th percentile of A6 (B = 2000, seed 6476), 36 cells; equality passes |
| R1-6 | MINOR | partial reproduction must not expose secrets | FIXED | §6.2: vault copy written only after sealing; unreadable before |
| A9 | — | transcribe the specification verbatim | DONE, with questions | RIP4_A9_SPEC_REVIEWER.md: lines 87–402 byte for byte (sha256 72cb4e5f…a91a); 10 gaps in the received text → Q1–Q10, NEEDS-SPECIFIER |
| D-1…D-6 | — | decision document | FIXED where asked | dependency table (RIP-4 / OD-10 / OD-11) added; "templates are not access"; recommendations marked non-binding |
| T-1…T-9 | — | RIP-3 report draft | FIXED | summary §0 (asset 1.00, not anonymity, FC-4 meaning); 73/74 shown as an exception; FC-6 wording; limits wording (maximum is the lower bound); confirmation content list; A9 disclosure. v0.6, 6211, 6311 and frozen files untouched |

OPEN COUNT: 10 (Q1–Q10, specifier). Nothing frozen, built, run, pushed, published or merged.

# Round RIP4-DESIGN-R2 → R3 (reply received 2026-12-01 07:48)
| ID | Severity | Point | Status | Where |
|---|---|---|---|---|
| Q1–Q10 | — | specifier's answers | INSERTED verbatim | RIP4_A9_SPEC_REVIEWER.md §A (lines 23–198 of the reply) |
| R2-1 | MAJOR | standardisation divisor | FIXED as specifier amendment B-1 | A9 file §B. Note: the R1 text received reads max(σ, 1e-12) (line 274); no earlier A9 text exists in this session; transcription was byte for byte; recorded, not hidden |
| R2-2 | MAJOR | G4-2 bootstrap order and percentile | FIXED | RIP4_DESIGN §7.1 |
| R2-3 | MINOR | manifest with list values | FIXED | §6.1 |
| R2-4 | MINOR | seed check at freeze | OPEN by design (freeze-time condition), not claimed done | §6, §11 |
| S3-1 | self-found | H4-1 resampling order not fixed (same gap as R2-2) | FIXED | §7.2 |

OPEN COUNT: 0 blocking; R2-4 is a freeze-time condition.

# Round RIP4-DESIGN-R3 → R4 (reply received 2026-12-01 07:52)
| ID | Severity | Point | Status | Where |
|---|---|---|---|---|
| R3-1 | BLOCKER | explicit attacker list for the maximum | FIXED | RIP4_DESIGN §4.4 (each entry separate; A5 fields from rip1_attack.py sha 6d28758e; A5-delta / A6-V1 excluded with reason; schema check), §7.2, H4-1′ |
| R3-2 | MINOR | §11 stale | FIXED | §11: seed check only |
| R3-3 | MINOR | §10 stale | FIXED | §10 |
| R3-4 | MINOR | decision package stale | FIXED | RIP-4 row |
OPEN COUNT: 0 blocking; seed check stays a freeze-time condition.
