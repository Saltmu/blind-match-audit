# Calibration and Human Review

[← Back to README](../README.md) · [日本語版](calibration.ja.md)

This guide covers running `calibrate.py`, reviewing cases by hand, and computing calibration metrics.

See the [calibration comparison](../reports/calibration/README.en.md) ([日本語](../reports/calibration/README.md)) for Decision 1 scores on three changes each in Orchestune and nai-tagdeck.

## Running the calibration script

`calibrate.py` scores a cases file (format in [cases.example.json](../cases.example.json)) against a git repository and reports band agreement, medians, AUC, and mismatches. It uses only the Python standard library.

```bash
GEMINI_API_KEY=... python3 calibrate.py --repo /path/to/repo --cases cases.json
# or: --provider jev        (TYPESAFE_API_KEY)
# or: --provider strands --endpoint http://localhost:8000/decide
```

Inputs are fixed, so results do not move between runs. Re-run when cases are added or the decision model changes; there is no reason to run this on a schedule or in CI.

Bands are calibrated per model (`gemini-decision-1`, TypeSafe Jev, or self-hosted Strands Decider). Re-run calibration after switching models.

## Human review schema and labeling

The published AUC (Decision 1 `0.942`, Jev `0.945`) measures post/pre separation. When tracking human-reviewed assertion labels, follow these rules:

- **Schema v1 vs v2**: Keep schema version 1 rows as `unknown` for human metrics. For schema version 2, record `review.negative` and `review.positive` on each atom, each with a `label` and nonempty `evidence`.
- **Evidence by label** (at each revision):
  - `asserted`: cite setup and check lines (including already-tested pre-fix controls).
  - `unasserted`: record the search scope and the missing check.
  - `unknown`: record the reason for withholding judgment.
- **Unmapped cases and `expected`**: Preserve unmapped cases with their review status. Use `expected` only for band agreement and mismatches.

## Splitting and sampling

- Split tuning and evaluation by issue before tuning.
- On held-out issues, sample high-band rows uniformly without replacement.
- Save the eligible row IDs, sample size, and seed.
- Hide scores during review.
- Selected cases cannot establish a live miss rate.

## Counting rules and metrics

Count each `issue / atom / side` once.

- **Missing and unmeasured rows**: `unknown` counts overlap `unmeasured` counts. Missing or invalid answers and failed Git reads are `unmeasured`. Record absent paths on valid commits and score the empty placeholder if all paths are absent.
- **Post/pre AUC and side summaries**: Use all valid scores.
- **Asserted AUC**: Pool measured rows with known labels from both sides. Compute the fraction of `asserted` vs `unasserted` pairs ranked correctly (ties count as half).
- **Gap detection**:
  - At `< 0.4` and `< 0.9`, compute precision (`unasserted` hits / flagged) and recall (`unasserted` hits / all `unasserted`).
  - At `≥ 0.9`, report `unasserted / known`.
- **Empty denominators**: Yield `N/A`.

## Offline regression tests

Run the offline regression test suite with:

```bash
python3 -m unittest -v
```
