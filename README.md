# Blind-Match Audit （盲検照合監査）

[日本語版](README.ja.md)

Check, from the requirement side, whether tests assert what the specification says.

Mutation testing asks: *would tests notice a behavior change in covered code?* The Blind-Match Audit asks the orthogonal question: *is each specified behavior asserted at all, and is each asserted behavior specified?* Neither sees a wrong specification; together they raise confidence from two independent angles.

## How it works

1. **Atomize** — Split the specification into independently falsifiable, single-condition statements of observable behavior. Freeze the atom table before inspecting assertions.
2. **Score** — Ask Gemini Decision 1, per atom, whether a test asserts it: *"Does a test assert this behavior? Require setup and checked outcome."* Read the yes-probability in three bands:
   - `< 0.4`: likely unasserted
   - `0.4` to `< 0.9`: ambiguous
   - `≥ 0.9`: likely asserted
3. **Triage** — Hand-check flagged atoms. A low score often means the test is written in a way the model reads poorly (mock-heavy, table-driven, indirect setup), not that the assertion is weak.
4. **Blind regeneration** — For flagged atoms, have an isolated session that has never seen the code propose tests from the requirement alone. This measures whether the requirement determines a test; divergent proposals expose ambiguous requirements.
5. **Reverse tracing** — Enumerate asserted behaviors with no matching atom (the B list): behavior tests pin down but the specification never states.

The full procedure, judgment criteria, and limits are in [SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md), written so an AI agent can execute it as a skill.

## Install the skill

Choose one method per agent. All methods install the same [skill](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md). Installation requires no API key; scoring requires access to a judgment model. Only submit approved, secret-free test sources.

### Claude Code

Run these commands in Claude Code, one at a time:

```text
/plugin marketplace add Saltmu/blind-match-audit
/plugin install blind-match-audit@saltmu-audit
/reload-plugins
```

Check the Skills list in `/help` or the slash menu for the installed skill, then ask Claude to use Blind-Match Audit with your spec and test paths.

### Codex

Run this prompt in Codex, then restart Codex to load the skill:

```text
$skill-installer install https://github.com/Saltmu/blind-match-audit/tree/main/plugins/blind-match-audit/skills/blind-match-audit
```

Try `$blind-match-audit Compare docs/spec.md with tests/ and report gaps.` (replace the example paths with your own).

### Manual installation

From a checkout, copy the entire directory `plugins/blind-match-audit/skills/blind-match-audit` into one of the locations below. Preserve the final directory name so the installed file is `blind-match-audit/SKILL.md` under the chosen location.

| Agent | Personal | Project |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |

If you previously copied a root `SKILL.md` manually, update that copy or move it outside the discovery directory before switching methods. The optional calibration CLI stays in this repository.

## Judgment models and calibration

The scoring step works with any judgment model speaking the `noul/choice/score` question shape: Gemini Decision 1 (default), TypeSafe Jev, or the open-source Strands Decider self-hosted. Bands are calibrated per model; re-run calibration after switching.

### Measured calibration

Labeled cases accumulated from past bug and feature issues (38 cases, 141 atoms; pre-fix tests as the negative side, post-fix tests as the positive side, per-atom expected bands):

| Metric | Decision 1 | Jev |
| --- | --- | --- |
| AUC | 0.942 | 0.945 |
| Negative-band agreement | 82% (115/141) | 78% (110/141) |
| Positive-band agreement | 87% (122/141) | 89% (126/141) |
| Median score, negative / positive | 0.14 / 0.95 | 0.22 / 0.95 |

Single-condition atoms and verified atom-to-test mapping are what make the numbers hold; with compound atoms and unverified mapping, AUC was 0.81 and positive agreement 38%.

### Running calibration

`calibrate.py` scores a cases file (format in [cases.example.json](cases.example.json)) against a git repository using only the Python standard library.

```bash
GEMINI_API_KEY=... python3 calibrate.py --repo /path/to/repo --cases cases.json
# or: --provider jev        (TYPESAFE_API_KEY)
# or: --provider strands --endpoint http://localhost:8000/decide
```

Re-run only when cases are added or the decision model changes (no schedule or CI needed). For human review schemas, sampling rules, metric definitions, and offline regression tests, see [doc/calibration.md](doc/calibration.md).

## Optional procedures

When a lightweight audit is not enough, use these optional extensions:

| Procedure | When to use | Guide |
| --- | --- | --- |
| **Independent review** | Check atomization itself before scoring using three isolated routes (A/B/C) | [doc/independent-review.md](doc/independent-review.md) |
| **Specification mutations** | Check whether existing tests distinguish targeted edits to the specification | [doc/specification-mutations.md](doc/specification-mutations.md) |
| **Interaction review** | Check prerequisites, exclusions, precedence, ordering, and shared state across requirements | [doc/interaction-review.md](doc/interaction-review.md) |

## Case studies and reports

- [Calibration comparison](reports/calibration/README.en.md) ([日本語](reports/calibration/README.md)) — Decision 1 scores on three changes each in Orchestune and nai-tagdeck.
- [Orchestune specification mutations](reports/orchestune-spec-mutation.en.md) ([日本語](reports/orchestune-spec-mutation.md)) — Six mutations across three issues with reproducible tests.
- [nai-tagdeck study](reports/calibration/nai-tagdeck/README.en.md) ([日本語](reports/calibration/nai-tagdeck/README.md)) — Six mutations paired with calibration scores and Vitest checks.
- [Quint interaction study](poc/quint/README.md) — Optional replay of scenario `D1` from the interaction review ledger.

## Limits

- The score is a proximity signal, not proof. Atomization and mapping quality are the ceiling.
- Cases built from past issues carry selection bias: they measure the ruler, not the detection rate on live specifications.
- Blind regeneration detects ambiguous requirements; it does not certify that existing tests are sufficient.
