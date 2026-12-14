# Optional Specification Mutations

[← Back to README](../README.md) · [日本語版](specification-mutations.ja.md)

Specification mutation review checks whether existing tests distinguish targeted edits to the specification itself.

Case studies:

- [Orchestune case study](../reports/orchestune-spec-mutation.en.md) ([日本語](../reports/orchestune-spec-mutation.md)): six mutations across three issues with reproducible tests.
- [nai-tagdeck study](../reports/calibration/nai-tagdeck/README.en.md) ([日本語](../reports/calibration/nai-tagdeck/README.md)): six mutations paired with calibration scores and Vitest checks.

## Designing and admitting mutations

1. **Select atoms**: After independent reconciliation, record the frozen revision, atom ID, and selection reason (include high scores when a boundary matters).
2. **Design blind**: Have a designer read **only** the source specification. Before test access, freeze one edit per mutation ID (shift a boundary, remove or invert a condition, or reorder steps) along with:
   - original quote and lines
   - replacement text
   - initial state
   - distinguishing input sequence
   - observation time and both expected values
3. **Link and admit**: Link mutation IDs to atoms.
   - Admit a mutant as **valid** when a permitted input separates the outcomes.
   - Document **exclusions** for demonstrated equivalence, ambiguity, or scope.
   - Keep **unresolved validity** separate when no distinguishing witness was found.

## Static tracing

For each valid mutation ID, trace setup, actions, and checks by file and line:

- Any sequence with a documented difference at the checked instant counts as a distinction if the assertion accepts the original and rejects the variant.
- A call alone without an assertion gives no credit.
- Record **no distinction** after a complete search, or **undecided** for unresolved helpers. Suggest the missing observation.

## Worked review, synthetic jobs v1

Specification excerpt:

- `L1 / J1`: "A job locks on the third consecutive failure and stays locked."
- `L2 / J2`: "A success resets the count before lock."

Start each row unlocked at zero. Observe only after the last event (`F` failure, `S` success). Choose `J1` for its boundary and `J2` for reset semantics.

| Synthetic witness | Sequence | Original | M1 (`J1`: second instead of third) | M2 (`J2`: retain count on success) |
| --- | --- | --- | --- | --- |
| `jobs.test:1–2` | `FFF` | locked | locked | locked |
| `jobs.test:3–4` | `FF` | open | locked | open |
| `jobs.test:5–6` | `FSFF` | open | locked | locked |

Reading the static distinctions:

- First check only: `0/2`
- Add the second check: `1/2` (`M1`)
- Add the third check: `2/2` (`M1`, `M2`) — count `M1` once

Execution here is unrun for both, with zero observed kills.

## Execution results and reporting

Keep execution in a separate column from static tracing:

- **Distinguished (killed)**: passing original and failure of the relevant assertion on the variant under identical conditions.
- **Survived**: both original and variant pass.
- **Undecided**: original failures, unrelated failures, or environment errors.

For each column (static and execution), report:

- `distinct identified IDs / valid IDs` (`N/A` if zero valid IDs)
- `undecided` count
- `unrun` count

Never infer execution success from static evidence. This procedure requires no automatic code changes or mutation runner.
