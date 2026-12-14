# Blind-Match Audit （盲検照合監査）

[日本語版](README.ja.md)

Check, from the requirement side, whether your test suite actually asserts what the specification says—and whether your tests pin down behavior the specification never mentions.

## Why Blind-Match Audit?

In AI-assisted development (including AI-driven TDD), humans read less implementation and test code over time. When the same model writes both code and tests from one interpretation of a spec, **correlated misunderstanding** can happen: tests and implementation agree on the wrong reading and pass green.

Traditional test metrics measure different axes:

| Approach | What it measures | What it misses |
| --- | --- | --- |
| **Code coverage** | Whether lines were executed | Whether observable behavior was actually asserted |
| **Mutation testing** | Coupling strength inside implemented code (*depth*) | Missing requirements, undocumented behavior, spec gaps |
| **Blind-Match Audit** | Alignment between specification and test assertions (*breadth*) | Line-level logic bugs not visible at the requirement level |

Neither mutation testing nor Blind-Match Audit catches a wrong specification; used together, they raise confidence from two independent angles.

### What you get

- **Pinpoint missing tests by requirement**: Identify which individual acceptance conditions lack an actual setup-and-assertion pair (for example, half of a compound condition or an untested execution path).
- **Expose undocumented behavior (the B list)**: Find behaviors that existing tests enforce even though the specification never mentions them—turning test review into a specification audit too.
- **Surface ambiguous requirements early**: Re-designing tests from the specification alone (without reading code) reveals where requirements allow conflicting readings.
- **Low-cost funnel screening**: Screen every requirement cheaply with a judgment model (~$0.10 per 1M input tokens; a 60-atom audit costs a few cents), then focus human review and blind regeneration only on flagged items.

For the background and design rationale, see the companion write-up on Zenn ([コードを読まなくなる時代の、テスト評価の設計](https://zenn.dev/saltmu/articles/76bebb4885e0b9), Japanese).

## How it works

```mermaid
flowchart LR
  Spec["Specification"] --> Atomize["1. Atomize (single conditions)"]
  Atomize --> Score["2. Score (judgment model)"]
  Tests["Test suite"] --> Score
  Score --> High["≥ 0.9: Verify evidence last"]
  Score --> Mid["0.4 to < 0.9: 3. Hand-check"]
  Score --> Low["< 0.4: 3. Triage & 4. Blind regenerate"]
  Tests --> Rev["5. Reverse trace (B list)"]
  High --> Rev
  Mid --> Report["Audit report (gaps, ambiguities, B list)"]
  Low --> Report
  Rev --> Report
```

1. **Atomize** — Break the specification into single, independently checkable statements of observable behavior (**atoms**). Freeze the atom table before looking at test assertions.
2. **Score** — Ask Gemini Decision 1, per atom, whether a test asserts it: *"Does a test assert this behavior? Require setup and checked outcome."* Read the yes-probability in three bands:
   - `< 0.4`: likely unasserted (flag for review and blind regeneration)
   - `0.4` to `< 0.9`: ambiguous (locate setup and assertion by hand)
   - `≥ 0.9`: likely asserted (inspect last and reverse-trace)
3. **Triage** — [Verify evidence](doc/evidence.md) for every atom. Use scores only to order review. Cite setup, action and assertion on one execution path. A low score does not automatically mean a missing test; mock-heavy suites, table-driven tests, or indirect setups can also score low.
4. **Blind regeneration** — For flagged atoms, ask a fresh, isolated session that has never seen the code or existing tests to propose tests from the requirement alone. This breaks correlated misunderstanding and exposes ambiguous requirements when proposals diverge.
5. **Reverse tracing** — List behaviors asserted by tests that have no matching atom (**the B list**): behavior tests enforce that the specification never states.

The full procedure, prompts, and judgment criteria are in [SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md), written so an AI agent can execute it directly as a skill. Reports are read-only by default—the audit never edits tests, changes CI, or files issues without explicit approval.

## Prerequisites and installation

### Prerequisites

- **AI coding agent**: Claude Code or Codex (to run the skill).
- **Judgment model access** *(required for scoring; not needed to install)*:
  - Default: Gemini Decision 1 via `GEMINI_API_KEY` (or the `custom.gemini-decisions-api` connector).
  - Alternatives: TypeSafe Jev (`TYPESAFE_API_KEY`) or a self-hosted Strands Decider (`--endpoint`).
- **Calibration CLI *(optional)***: Python 3 (standard library only; verified on Python 3.12) and `git`.
- **Data handling**: Only submit approved, secret-free test sources to a judgment model.

Choose one installation method per agent. All methods install the same [skill](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md).

### Claude Code

Run these commands in Claude Code, one at a time:

```text
/plugin marketplace add Saltmu/blind-match-audit
/plugin install blind-match-audit@saltmu-audit
/reload-plugins
```

Verify the skill appears in `/help` (Skills list) or the slash menu.

### Codex

Run this prompt in Codex, then restart Codex to load the skill:

```text
$skill-installer install https://github.com/Saltmu/blind-match-audit/tree/main/plugins/blind-match-audit/skills/blind-match-audit
```

### Manual installation

From a checkout, copy the entire directory `plugins/blind-match-audit/skills/blind-match-audit` into one of the locations below. Keep the final directory name so the installed file lives at `blind-match-audit/SKILL.md`:

| Agent | Personal | Project |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |

If you previously copied a root `SKILL.md` manually, update or remove it from the discovery directory before switching methods. The optional calibration CLI stays in this repository.

## Usage and example output

Invoke the skill by pointing your agent at a specification and a test suite:

- **Claude Code**: Ask Claude to run Blind-Match Audit on `docs/spec.md` and `tests/`.
- **Codex**:
  ```text
  $blind-match-audit Compare docs/spec.md with tests/ and report gaps.
  ```

### Illustrative report output

The audit outputs a report (no code or test edits by default) covering atom scores, hand-checked gap candidates, ambiguities, and undocumented behaviors:

```markdown
## Summary (report-only)
- Spec: docs/spec.md @ a1b2c3d (3 atoms)
- Suite: tests/jobs.test.py

### Atom scores & triage (setup / action / assertion, quotes omitted here)
| ID | Atom (observable behavior) | Score | Band | Reading after triage |
| --- | --- | ---: | --- | --- |
| A1 | Job locks on the 3rd consecutive failure | 0.96 | high | Asserted (tests/jobs.test.py:12 / 15 / 20) |
| A2 | Job stays unlocked after 2 consecutive failures | 0.14 | low | **Gap candidate** — no boundary check for 2 failures |
| A3 | A success before lock resets the failure count | 0.58 | middle | Asserted indirectly via table fixture (tests/jobs.test.py:45 / 52 / 60) |

### Blind regeneration findings (flagged atoms)
- A2: Isolated proposal tests `FF -> unlocked`; no matching assertion found in scope.
- Ambiguity: Spec does not state whether a success *after* lock unlocks the job.

### Reverse tracing — B list (asserted in tests, absent from spec)
- B1: `tests/jobs.test.py:72-80` asserts an audit log entry on lock (not mentioned in `docs/spec.md`).
```

## Judgment models and calibration

Scoring works with any judgment model that returns a yes/no probability in the `noul` / `choice` / `score` question format: Gemini Decision 1 (default), TypeSafe Jev, or the open-source Strands Decider self-hosted. Because score bands are model-specific, re-run calibration after switching models.

### Measured calibration

Evaluated on 38 labeled cases (141 atoms) from past bug and feature issues, using pre-fix tests as the negative side and post-fix tests as the positive side with per-atom expected bands:

| Metric | Decision 1 | Jev |
| --- | --- | --- |
| Post/pre AUC | 0.942 | 0.945 |
| Pre-fix expected-band agreement | 82% (115/141) | 78% (110/141) |
| Post-fix expected-band agreement | 87% (122/141) | 89% (126/141) |
| Median score (pre-fix / post-fix) | 0.14 / 0.95 | 0.22 / 0.95 |

Single-condition atoms and verified atom-to-test mapping are what make these numbers hold. With compound atoms and unverified mapping, AUC dropped to `0.81` and post-fix agreement to `38%`.

### Running calibration

`calibrate.py` scores a cases file (format in [cases.example.json](cases.example.json)) against a git repository using only the Python standard library:

```bash
GEMINI_API_KEY=... python3 calibrate.py --repo /path/to/repo --cases cases.json
# or: --provider jev        (TYPESAFE_API_KEY)
# or: --provider strands --endpoint http://localhost:8000/decide
```

Re-run only when cases are added or the decision model changes (no schedule or CI job is needed). For human review schemas, sampling rules, metric definitions, and offline regression tests, see [doc/calibration.md](doc/calibration.md).

## Optional procedures

When the lightweight 5-step audit is not enough, use these optional extensions:

| Procedure | When to use | Guide |
| --- | --- | --- |
| **Independent review** | Check atomization itself before scoring using three isolated routes (A/B/C) | [doc/independent-review.md](doc/independent-review.md) |
| **Specification mutations** | Check whether existing tests distinguish targeted edits to the specification | [doc/specification-mutations.md](doc/specification-mutations.md) |
| **Interaction review** | Check prerequisites, exclusions, precedence, ordering, and shared state across requirements | [doc/interaction-review.md](doc/interaction-review.md) |

## Case studies and reports

- [Calibration comparison](reports/calibration/README.en.md) ([日本語](reports/calibration/README.md)) — Decision 1 scores and human-labeled metrics on three changes each in Orchestune and nai-tagdeck.
- [Orchestune specification mutations](reports/orchestune-spec-mutation.en.md) ([日本語](reports/orchestune-spec-mutation.md)) — Six mutations across three issues with reproducible tests.
- [nai-tagdeck study](reports/calibration/nai-tagdeck/README.en.md) ([日本語](reports/calibration/nai-tagdeck/README.md)) — Six mutations paired with calibration scores and Vitest checks.
- [Quint interaction study](poc/quint/README.md) — Optional replay of scenario `D1` from the interaction review ledger.

## Limits

- **Not a proof of coverage**: The score is a proximity signal for triage, not formal proof. Atomization and mapping quality set the ceiling.
- **Selection bias in calibration**: Cases built from past issues calibrate the scoring bands; they do not establish a live miss rate on new specifications.
- **Ambiguity vs. sufficiency**: Blind regeneration detects ambiguous requirements and candidate gaps, but does not certify that existing tests are sufficient on its own.

## Repository layout

| Path | Contents |
| --- | --- |
| `plugins/blind-match-audit/` | Claude Code plugin manifest and the [SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md) skill |
| `doc/` | Detailed guides for calibration and optional audit procedures (EN/JA) |
| `calibrate.py`, `test_calibrate.py`, `cases.example.json` | Calibration CLI, offline unit tests, and case schema example |
| `reports/` | Calibration comparisons and specification mutation case studies |
| `poc/quint/` | Optional Quint model replay for interaction review |

## License

[MIT](LICENSE)
