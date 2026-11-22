# RIP-4 — request to the reviewer for the A9 attacker specification

Context: `docs/research/RIP4_DESIGN.md` v0.1 §4.3. A9 must be specified by the reviewer, not by Claude.
Claude implements the text as written and records any clarification verbatim.

## What the specifier may use (public world description only)
- 16 classes = 4 assets × 4 periods; per sample a series of n = 512 transformed values x_t = κ·r̃_t, where r̃_t are the
  log returns of the observed prices and κ = exp(U(−2, 2)) is drawn once per family by custody and never disclosed.
- Worlds W1 (frozen reid.simulate) and W2 (volatility misspecification), as RIP-3 design v0.6 §4.3.
- Scenarios: S-ind (one sample per family, one prediction per sample); S-pool g = 4 and g = 16 (members of a family
  share κ and class; one prediction per family).
- Development data: the attacker's own simulations from the public description, any size up to 2000 series per class
  per world, drawn from the development seed base 6451 (own κ draws from the same prior).
- No vault access, no ledger secrets, no test labels, no RIP-3 result files.

## What the specification must fix (every item, no free choice left to the implementer)
1. Features or model (exact definitions and any transform of x).
2. Training procedure on development data only, including sizes and any standardisation.
3. Decision rule per scenario (S-ind, g = 4, g = 16) and the targets (asset, period, joint).
4. Every hyperparameter value; tie-break rule; determinism (seed use).
5. Optional: a small conformance example (inputs and expected outputs) that the implementation must reproduce.

## What it must not do
Read test data before it is generated, be tuned on test data, or depend on anything Claude chooses later.
