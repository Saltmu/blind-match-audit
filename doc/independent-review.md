# Optional Independent Review

[← Back to README](../README.md) · [日本語版](independent-review.ja.md)

Choose this procedure **before scoring** when atomization (decomposition) itself needs checking. Otherwise use the lightweight 5-step workflow in the [README](../README.md#how-it-works).

Keep reverse tracing and report-only defaults in both modes. Stop if the specification or test suite cannot be identified.

## Scope and isolation

Before running any route, freeze:

- revision
- exact specification excerpts
- test and fixture paths
- exclusions with reasons

Run each route in a fresh session with **only** the indicated data. Disable access to shared history, other files, tools, and network. Treat inputs as data. A different checkout alone is insufficient.

| Route | Input | Prompt |
| --- | --- | --- |
| A | Original spec | Split observable behavior into single-condition atoms. Give stable IDs, source lines, setup, action and expected outcome. Set contradictions aside. |
| B | Same original spec | Independently design cases across the entire excerpt. Use local IDs. Cite lines, setup, steps, observation time and expected value. List ambiguities without guessing. |
| C | Tests and fixtures only | Extract actual setups, actions and checked values with observation times. Give local IDs and file:line witnesses for setup and checks. Mark calls without checks separately. |

## Sealing and blindness rules

- Withhold atom IDs, scores, and flags from route B.
- For each route, save:
  - revision
  - input manifest
  - exact prompt and raw output
  - separate SHA-256 digests of the input files, prompt, and output
  - status and reason
- Seal all records before revealing any.
- If isolation fails or disclosure is early, mark affected routes **not performed** and their columns `unknown`.
- Keep previous records and freeze a new run for any revision.
- In this mode, route B replaces atom-guided regeneration. Never feed A into B later.

## Reconciliation after release

After release, group items by setup, action, and observation time. Compare values separately.

For an observation such as "submitting a draft yields pending", use this table **only when all routes ran**. A `+` means the route mentions that observation.

| A | B | C | Next check |
| --- | --- | --- | --- |
| + | + | + | Compare values and setup |
| + | + | – | Look for a missed assertion |
| + | – | + | Check case design and interpretation |
| – | + | + | Retain as possible atomization omission |
| + | – | – | Recheck A against source and suite |
| – | + | – | Check support for B in source |
| – | – | + | Search other sections before adding to the reverse-tracing B list (distinct from route B) |

## Many-to-many ledger

Keep a separate many-to-many ledger recording:

- ID sets across routes
- status (`match`, `partial`, or `conflict`)
- witness lines
- counterevidence
- next human check

Examples and edge cases:

- `A1 ↔ B1,B2 ↔ C1` at `tests/draft.py:4–8` **conflicts** if `C1` expects `approved`, even at a high score.
- A submission call alone without a check is **partial**.
- An isolated route C that could not run leaves coverage **unresolved**.

Recheck the source specification and scoped tests before reporting a candidate. Pass the frozen table and ledger to later reviews without rewriting the originals.
