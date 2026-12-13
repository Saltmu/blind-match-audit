# Blind-Match Audit （盲検照合監査）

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
