# Optional Interaction Review

[← Back to README](../README.md) · [日本語版](interaction-review.ja.md)

Interaction review checks combinations of requirements—such as prerequisites, exclusions, precedence, ordering, shared state, and invalidation—separately from individual atom scores.

See the [optional Quint study](../poc/quint/README.md) for a replay of scenario `D1` below.

## Relation ledger

Freeze the specification, atom version, and test/fixture scope. If using [independent review](independent-review.md), reconcile first.

Keep a separate relation ledger. For each relation ID, record:

- atom IDs and source lines
- relation type (`prerequisite`, `exclusion`, `precedence`, `order`, `shared state`, or `invalidation`)
- direction or winner
- enabling conditions
- observation time and expected result

Keep conjectures, missing support, and conflicting rules pending for clarification.

## Scenario selection

Select supported scenarios where changing one condition changes the observation. Record:

- initial state
- input sequence
- expected result
- selection reason
- unchecked alternatives

Avoid the full cross product. For exclusion, check specified conflict handling without assuming coexistence.

## Synthetic relation ledger v1

| ID | Basis | Rule |
| --- | --- | --- |
| `A1` | `S1` | An explicit repository and number select the query target. |
| `A2` | `S2` | Return the selected issue's current claim flag. |
| `R1` | `S1 + S2`, `A1 → A2` | Shared state and precedence. For equal numbers the explicit repository wins at query time. |

| Scenario | Initial claims on issue 123 (A, B) | Steps | Result | Selection |
| --- | --- | --- | --- | --- |
| `D1` | `yes, no` | select B, query | `no` | Detect reuse of A |
| `D2` | `no, yes` | select B, query | `yes` | Reverse the flags to rule out constant `no` |

Equal flags hide mix-ups. Selection changes and queries of A remain outside this manual sample.

## Tracing evidence and reporting

For each scenario, cite setup, operation, and assertion lines from **one execution path**. For example, a synthetic `claims.test:1` setting both `D1` flags, `:2` querying B, and `:3` checking `no` confirms `D1` alone.

Status classification:

- **Partial**: setup and operation exist without the assertion (e.g., without `:3`).
- **Conflict**: an opposite assertion.
- **Pending**: untraceable helpers, or missing/contradicted basis rules (if `S1` is missing or contradicted, clarify `R1` before judging gaps).
- **Gap candidate**: separate `A1` and `A2` tests alone after a scoped search.

Preserve individual atom scores and export the versioned ledger, scenarios, evidence, and unchecked scope for any model study.
