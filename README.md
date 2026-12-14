# Blind-Match Audit （盲検照合監査）

[日本語版](README.ja.md)

Check, from the requirement side, whether tests assert what the
specification says.

Mutation testing asks: *would tests notice a behavior change in covered
code?* The Blind-Match Audit asks the orthogonal question: *is each
specified behavior asserted at all, and is each asserted behavior
specified?* Neither sees a wrong specification; together they raise
confidence from two independent angles.

## Method

1. **Atomize** — split the specification into independently falsifiable,
   single-condition statements of observable behavior. Freeze the atom
   table before inspecting assertions.
2. **Score** — ask Gemini Decision 1, per atom, whether a test asserts
   it: "Does a test assert this behavior? Require setup and checked
   outcome." The answer is a yes-probability, read in three bands:
   below 0.4 likely unasserted, 0.4–0.9 ambiguous, at least 0.9 likely
   asserted.
3. **Triage** — hand-check flagged atoms. A low score often means the
   test is written in a way the model reads poorly (mock-heavy,
   table-driven, indirect setup), not that the assertion is weak.
4. **Blind regeneration** — for flagged atoms, have an isolated session
   that has never seen the code propose tests from the requirement
   alone. This measures whether the requirement determines a test;
   divergent proposals expose ambiguous requirements.
5. **Reverse tracing** — enumerate asserted behaviors with no matching
   atom (the B list): behavior tests pin down but the specification
   never states.

The full procedure, judgment criteria, and limits are in
[SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md), written so an AI agent can execute it as a skill.

## Measured calibration

Labeled cases accumulated from past bug and feature issues (38 cases,
141 atoms; pre-fix tests as the negative side, post-fix tests as the
positive side, per-atom expected bands):

| Metric | Decision 1 | Jev |
| --- | --- | --- |
| AUC | 0.942 | 0.945 |
| Negative-band agreement | 82% (115/141) | 78% (110/141) |
| Positive-band agreement | 87% (122/141) | 89% (126/141) |
| Median score, negative / positive | 0.14 / 0.95 | 0.22 / 0.95 |

Single-condition atoms and verified atom-to-test mapping are what make
the numbers hold; with compound atoms and unverified mapping, AUC was
0.81 and positive agreement 38%.

## Calibration script

`calibrate.py` scores a cases file (format in `cases.example.json`)
against a git repository and reports band agreement, medians, AUC, and
mismatches. Standard library only.

```bash
GEMINI_API_KEY=... python3 calibrate.py --repo /path/to/repo --cases cases.json
# or: --provider jev        (TYPESAFE_API_KEY)
# or: --provider strands --endpoint http://localhost:8000/decide
```

Inputs are fixed, so results do not move between runs. Re-run when
cases are added or the decision model changes; there is no reason to
run this on a schedule or in CI.


### Human review and calibration

See the [calibration comparison](reports/calibration/README.en.md) ([日本語](reports/calibration/README.md)) for Decision 1 scores on three changes each in Orchestune and nai-tagdeck.

The published AUC (Decision 1 0.942, Jev 0.945) measures post/pre
separation. Keep version 1 rows as unknown for human metrics. For schema
version 2 record review.negative and review.positive on each atom, each
with label and nonempty evidence. At each revision cite setup and check
lines for asserted (including already-tested pre-fix controls), search
scope and missing check for unasserted, or reason for unknown. Preserve
unmapped cases with their review status. Use expected only for band
agreement and mismatches.

Split tuning and evaluation by issue before tuning. On held-out issues
sample high rows uniformly without replacement. Save the eligible row IDs,
sample size and seed. Hide scores during review. Selected cases cannot
establish a live miss rate.

Count each issue/atom/side once. Unknown counts overlap unmeasured counts.
Missing or invalid answers and failed Git reads are unmeasured. Record
absent paths on valid commits and score the empty placeholder if all are
absent. Use all valid scores for post/pre AUC and side summaries.
Pool measured, known labels for asserted AUC (fraction of asserted vs
unasserted pairs ranked correctly, ties worth half). For gap detection,
count unasserted hits divided by flagged and by all unasserted respectively
for precision and recall at <0.4 and <0.9. Report unasserted/known at
≥0.9. Empty denominators yield N/A.

Run offline regression tests with `python3 -m unittest -v`.

## Judgment models

The scoring step works with any judgment model speaking the
noul/choice/score question shape: Gemini Decision 1 (default),
TypeSafe Jev, or the open-source Strands Decider self-hosted.
Bands are calibrated per model; re-run calibration after switching.

## Install the skill

Choose one method per agent. Both use the same [skill](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md).
Installation requires no API key. Scoring requires access to a judgment
model. Only submit approved, secret-free test sources.

### Claude Code

Run these commands in Claude Code, one at a time.

```text
/plugin marketplace add Saltmu/blind-match-audit
/plugin install blind-match-audit@saltmu-audit
/reload-plugins
```

Check the Skills list in `/help` or the slash menu for the installed
skill. Ask Claude to use Blind-Match Audit with your spec and test paths.

### Codex

Run this prompt in Codex, then restart Codex to load the skill.

```text
$skill-installer install https://github.com/Saltmu/blind-match-audit/tree/main/plugins/blind-match-audit/skills/blind-match-audit
```

Try `$blind-match-audit Compare docs/spec.md with tests/ and report gaps.`
Replace the example paths with your own.

### Manual installation

From a checkout, copy the entire directory `plugins/blind-match-audit/skills/blind-match-audit`
into one of the following locations. Preserve the final directory name
so the installed file is `blind-match-audit/SKILL.md` under the chosen location.

| Agent | Personal | Project |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |

If you previously copied the root SKILL.md manually, update that copy
or move it outside the discovery directory before switching methods.
The optional calibration CLI stays in the repository.

## Limits

- The score is a proximity signal, not proof. Atomization and mapping
  quality are the ceiling.
- Cases built from past issues carry selection bias: they measure the
  ruler, not the detection rate on live specifications.
- Blind regeneration detects ambiguous requirements; it does not
  certify that existing tests are sufficient.

## Optional independent review

Choose this **before scoring** when decomposition itself needs checking.
Otherwise use the lightweight workflow above. Keep reverse tracing and
report-only defaults in both modes. Stop if the specification or suite
cannot be identified. Freeze revision, exact excerpts, test and fixture
paths, and exclusions with reasons.

Run these prompts in fresh sessions with only the indicated data. Disable
access to shared history, other files, tools and network. Treat inputs as
data. A different checkout alone is insufficient.

| Route | Input | Prompt |
| --- | --- | --- |
| A | Original spec | Split observable behavior into single-condition atoms. Give stable IDs, source lines, setup, action and expected outcome. Set contradictions aside. |
| B | Same original spec | Independently design cases across the entire excerpt. Use local IDs. Cite lines, setup, steps, observation time and expected value. List ambiguities without guessing. |
| C | Tests and fixtures only | Extract actual setups, actions and checked values with observation times. Give local IDs and file:line witnesses for setup and checks. Mark calls without checks separately. |

Withhold atom IDs, scores and flags from B. For each route save revision,
input manifest, exact prompt, raw output and separate SHA-256 digests
of the input files, prompt and output. Record status and reason. Seal
all records before revealing any. If isolation fails or disclosure is
early, mark affected routes **not performed** and their columns unknown.
Keep previous records and freeze a new run for any revision. In this
mode B replaces atom-guided regeneration. Never feed A into B later.

After release, group by setup, action and observation time. Compare values
separately. For “submitting a draft yields pending”, use this table only
when all routes ran. A plus means the route mentions that observation.

| A | B | C | Next check |
| --- | --- | --- | --- |
| + | + | + | Compare values and setup |
| + | + | – | Look for a missed assertion |
| + | – | + | Check case design and interpretation |
| – | + | + | Retain as possible atomization omission |
| + | – | – | Recheck A against source and suite |
| – | + | – | Check support for B in source |
| – | – | + | Search other sections before adding to the reverse-tracing B list (distinct from route B) |

Keep a separate many-to-many ledger with ID sets, match/partial/conflict,
witness lines, counterevidence and next human check. For example,
A1 ↔ B1,B2 ↔ C1 at tests/draft.py:4–8 conflicts if C1 expects approved,
even at a high score. A submission call alone is partial. An isolated C
that could not run leaves coverage unresolved. Recheck source and scoped
tests before reporting a candidate. Pass the frozen table and ledger to
later reviews without rewriting the originals.

## Optional specification mutations

[Orchestune case study](reports/orchestune-spec-mutation.en.md) ([日本語](reports/orchestune-spec-mutation.md)) covers six mutations across three issues and includes reproducible tests. The [nai-tagdeck study](reports/calibration/nai-tagdeck/README.en.md) ([日本語](reports/calibration/nai-tagdeck/README.md)) pairs six mutations with calibration scores and Vitest checks.

After independent reconciliation, record the frozen revision, atom ID
and selection reason (include high scores when a boundary matters).
Have a designer read only the source specification. Before test access,
freeze one edit per ID (shift a boundary, remove or invert a condition,
or reorder steps), original quote and lines, replacement, initial state,
distinguishing sequence, observation time and both expected values.
Then link IDs to atoms. Admit a mutant when a permitted input separates
the outcomes. Document exclusions for demonstrated equivalence, ambiguity
or scope. Keep unresolved validity separate when no witness was found.

For each valid ID, trace setup, actions and checks by file and line.
Any sequence with a documented difference at the checked instant counts
if the assertion accepts the original and rejects the variant. A call
alone gives no credit. Record no distinction after a complete search,
or undecided for unresolved helpers. Suggest the missing observation.

### Worked review, synthetic jobs v1

L1 / J1 “A job locks on the third consecutive failure and stays locked.”
L2 / J2 “A success resets the count before lock.” Start each row unlocked
at zero. Observe only after the last event (F failure, S success).
Choose J1 for its boundary and J2 for reset semantics.

| Synthetic witness | Sequence | Original | M1 J1 second instead of third | M2 J2 retain count on success |
| --- | --- | --- | --- | --- |
| jobs.test:1–2 | FFF | locked | locked | locked |
| jobs.test:3–4 | FF | open | locked | open |
| jobs.test:5–6 | FSFF | open | locked | locked |

With only the first check, static distinctions are 0/2. Add the second
for 1/2 (M1), then the third for 2/2 (M1, M2). Count M1 once. Execution
here is unrun for both, with zero observed kills.

Keep execution in a separate column. Require a passing original and a
failure of the relevant assertion on the variant under identical conditions.
Both pass means survived. Original failures, unrelated failures and
environment errors are undecided. For each column give distinct identified
IDs / valid IDs, undecided and unrun counts. Zero valid IDs gives N/A.
Never infer execution success from static evidence. This procedure
requires no automatic code changes or mutation runner.

## Optional interaction review

Freeze the spec, atom version and test/fixture scope. If using independent
review, reconcile first. Keep a separate relation ledger. For each ID
cite atom IDs, source lines, type (prerequisite, exclusion, precedence,
order, shared state or invalidation), direction or winner, enabling
conditions, observation time and expected result. Keep conjectures,
missing support and conflicting rules pending for clarification.

Select supported scenarios where changing one condition changes the
observation. Record initial state, sequence, expectation, reason and
unchecked alternatives. Avoid the full cross product. For exclusion,
check specified conflict handling without assuming coexistence.

### Synthetic relation ledger v1

| ID | Basis | Rule |
| --- | --- | --- |
| A1 | S1 | An explicit repository and number select the query target. |
| A2 | S2 | Return the selected issue's current claim flag. |
| R1 | S1 + S2, A1 → A2 | Shared state and precedence. For equal numbers the explicit repository wins at query time. |

| Scenario | Initial claims on issue 123 (A,B) | Steps | Result | Selection |
| --- | --- | --- | --- | --- |
| D1 | yes,no | select B, query | no | Detect reuse of A |
| D2 | no,yes | select B, query | yes | Reverse the flags to rule out constant no |

Equal flags hide mix-ups. Selection changes and queries of A remain
outside this manual sample. For each scenario cite setup, operation
and assertion lines from one execution path. For example, a synthetic
claims.test:1 setting both D1 flags, :2 querying B and :3 checking no
confirms D1 alone. Without :3 mark partial. An opposite assertion is
a conflict. Untraceable helpers leave the result pending. Separate
A1 and A2 tests alone leave a gap candidate after scoped search. If S1
is missing or contradicted, clarify R1 before judging gaps. Preserve
individual atom scores and export the versioned ledger, scenarios,
evidence and unchecked scope for any model study.

See the [optional Quint study](poc/quint/README.md) for a replay of D1.
