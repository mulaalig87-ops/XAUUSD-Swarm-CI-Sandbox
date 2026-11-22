# RIP-4 v0.4.1 — BUILD clarifications C1–C6 — PROPOSAL (not adopted)

Found by Claude while writing the driver, 2026-12-01 (FL-058). v0.4.1 leaves these points open; the BUILD needs
one reading for each. Each proposal follows the nearest frozen source (RIP-1 §3.5 form, RIP-3 v0.6 code at 8059bd2);
none changes a hypothesis, threshold, attacker or seed of v0.4.1. Adoption: reviewer's check + founder's line.

| # | Open point in v0.4.1 | Proposed reading | Source followed |
|---|---|---|---|
| C1 | §5 keeps the RIP-3 utility measures and floors but names no utility data | Utility pairs exactly as RIP-3: `rip3.utility_pairs(6461, world)` (roles util_planted / util_null, 25 pairs per class), exact truth `rip3.truth_job`, `rip3.utility_job` for B-LR and M2w2 (M2w2's κ from the family's own draw, as RIP-3), floors of v0.6 §7.2 against B-LR (`rip3.utility_summary`), C-V4 as `rip3.gates`; intervals with the world's H4-1 generator family (6469 / 6470) as RIP-3 used one bootstrap per world | RIP-3 §4.2, §7.1, §7.2 code |
| C2 | §6.1 row k = 3 "A5 dev ledger records" from 6451: an attacker cannot make signed custody entries | As RIP-1 §3.5: custody creates development families in the same ledger (same counts per class as the test families, κ drawn the same way, no series released), labels public; the A5 attackers train on their ledger rows. Row k = 3 of 6451 is then not used | RIP-1 `rip1.run` (dev part), `rip1_attack.predict` (V1) |
| C3 | §4.2 A5-comb's series part | As RIP-1: ledger naive Bayes + A2 centroid distance (S-ind) / A4a group mean (S-pool), on the 38 reid.features of the attacker's development series — here the E1 x1 set of the same (candidate, world, scenario) | RIP-1 `rip1_attack.predict` |
| C4 | §6.1 row "6461, order only" | Per (world w, scenario s), the list of test and development-ledger slots (class × count) is permuted by `Generator(PCG64(SeedSequence(6461, spawn_key=(w, s, 0))))`; the ledger records families in that order, blocks in the fixed order W1 ind, g4, g16, W2 ind, g4, g16; family ids uuid4 (CSPRNG); κ and path seeds CSPRNG | v0.4.1 §6.1–§6.2 |
| C5 | Number of isolated attacker runs | One sandbox run per (candidate, world): 4 runs, each with that pair's released series and the ledger snapshot, all scenarios inside | RIP-1 (one run per representation × view); RIP-4 has one view |
| C6 | Test families per class | §3: S-ind 25, g4 10, g16 5 per class, per world (W1 and W2 separate families) | v0.4.1 §3, §6.2 |
