# Specification mutations in Orchestune

[日本語](orchestune-spec-mutation.md) · [Mutation issue #3](https://github.com/Saltmu/blind-match-audit/issues/3) · [Audit procedure](../README.md#optional-specification-mutations) · [Calibration results](calibration/README.en.md)

**All 112 original tests passed. Three of six mutations failed a relevant assertion, two passed every selected test, and one stopped with an exception before the assertion.** One additional check for each surviving mutation distinguished it from the original.

The [nai-tagdeck follow-up](calibration/nai-tagdeck/README.en.md) detected four of six mutations in existing tests. Updating image flags independently exposed the two survivors.

## Scope and method

We selected three resolved issues at [Orchestune cb050ef](https://github.com/Saltmu/orchestune/tree/cb050ef84c3852a3d9f210536ebeff39de004a62) covering time boundaries, status parsing and list scope. We chose two changes per issue and their expected differences from the issue text before reading the tests. We then implemented one change at a time in memory and ran the relevant test file in a fresh Python process. This experiment did not use independent three-way matching or model scoring.

We counted each mutation ID once if the original passed and an assertion checking the relevant outcome failed on the mutant. We recorded exceptions before that check separately.

## Results

| Issue and original test count | ID | Input and expected behavior | Mutation | Existing suite |
|---|---|---|---|---|
| [#2434](https://github.com/Saltmu/orchestune/issues/2434), 14 | 2434a | Escalate at exactly 600 seconds in the phase with CI unresolved | Wait until after 600 seconds | [One failure](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/review/test_semantic_gate_skip_ci.py#L147-L156) |
| #2434 | 2434b | Apply the overall deadline at 3,600 seconds even when the phase is only 60 seconds old | Wait until after 3,600 seconds | Two failures, [deadline](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/review/test_semantic_gate_skip_ci.py#L172-L184) and [retry](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/review/test_semantic_gate_skip_ci.py#L289-L293) |
| [#1272](https://github.com/Saltmu/orchestune/issues/1272), 39 | 1272a | Treat mixed-case `rUnNiNg` in Code Review as in progress | Recognize only canonical `Running` and return unknown for mixed case | All 39 passed |
| #1272 | 1272b | Treat a completed Code Review as complete when another row is running | Give the running row priority | [One failure](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_review_progress_tracker.py#L59-L65) |
| [#1032](https://github.com/Saltmu/orchestune/issues/1032), 59 | 1032a | Write issue numbers to a list at the same indentation as `subtasks:` | Stop scanning at that indentation | [One ValueError before the assertion](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_plan_writer.py#L925-L947) |
| #1032 | 1032b | Stop scanning at the next top-level key | Scan to the end of the front matter | All 59 passed |

Existing tests distinguished 3/6 mutations. One result was indeterminate and none went unexecuted. The deadline loops failed on their first CI value, `None`. We cannot credit those mutant runs with reaching the subsequent `PENDING` case.

## How the extra checks exposed the survivors

**1272a — Vary capitalization.** The [existing positive example](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_review_progress_tracker.py#L29-L45) used canonical spelling. With mixed case the original returned `IN_PROGRESS` and the mutant returned `UNKNOWN`.

**1032b — Place a matching ID outside the list.** The [existing boundary test](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_plan_writer.py#L874-L890) preserved `notes: done`. Extending the scan had no effect because that string contained no ID. The extra check requested an ID present only under `notes` and checked rejection and file preservation. The original raised the expected exception and left the file intact. The mutant did not raise.

Both probes passed on the original and failed on the corresponding mutant. We excluded them from the 112 existing tests. The results describe three selected files. They cannot establish whether other tests would detect these changes, whether the product has a defect or how often gaps occur overall.

## Reproduce the experiment

We used Linux, Python 3.12.14 and pytest 9.1.1. Save the two Python blocks below as `replay.py` and `probes.py` in the same scratch directory. Run the following commands there with shell exit-on-error disabled so expected mutant failures do not interrupt the remaining runs.

```bash
D="$PWD"
git clone https://github.com/Saltmu/orchestune.git orchestune-study
cd orchestune-study
git switch --detach cb050ef84c3852a3d9f210536ebeff39de004a62
uv sync --frozen --no-install-project --python 3.12.14
for issue in 2434 1272 1032; do
  for variant in base a b; do
    echo "$issue $variant"
    .venv/bin/python "$D/replay.py" "$issue" "$variant"
  done
done
for variant in base a; do
  .venv/bin/python "$D/replay.py" 1272 "$variant" "$D/probes.py::test_mixed"
done
for variant in base b; do
  .venv/bin/python "$D/replay.py" 1032 "$variant" "$D/probes.py::test_outside"
done
```

### replay.py

```python
import sys, pathlib, pytest, importlib

sys.path.insert(0, str(pathlib.Path.cwd()))
plans = {
    "2434": (
        "orchestune.review.semantic_gate",
        "tests/review/test_semantic_gate_skip_ci.py",
        {
            "a": (">= phase_limit:", "> phase_limit:"),
            "b": (
                ">= obs.limits.attempt_timeout_seconds",
                "> obs.limits.attempt_timeout_seconds",
            ),
        },
    ),
    "1272": (
        "orchestune.review.progress_tracker",
        "tests/test_review_progress_tracker.py",
        {
            "a": (
                "if _STATUS_RE.match(text):",
                "if _STATUS_RE.match(text) and (not text.startswith('running') or 'Running' in value):",
            ),
            "b": (
                "return _status_from_cell(rows[0][1])",
                """if any(c and len(c)>1 and _status_from_cell(c[1]) == CodexTrackerStatus.IN_PROGRESS for c in map(_table_cells,body.splitlines())):
        return CodexTrackerStatus.IN_PROGRESS
    return _status_from_cell(rows[0][1])""",
            ),
        },
    ),
    "1032": (
        "orchestune.plan_writer",
        "tests/test_plan_writer.py",
        {
            "a": ("and not same_indent_item", "and True"),
            "b": ("and line_indent <= key_indent", "and False"),
        },
    ),
}
i, m = sys.argv[1:3]
name, test, changes = plans[i]
module = importlib.import_module(name)
src = pathlib.Path(module.__file__).read_text()
if m != "base":
    old, new = changes[m]
    if src.count(old) != 1:
        raise ValueError("unexpected source revision")
    exec(compile(src.replace(old, new), module.__file__, "exec"), module.__dict__)
sys.exit(
    pytest.main(
        [
            "-o",
            "addopts=",
            "-q",
            "--tb=short",
            sys.argv[3] if len(sys.argv) > 3 else test,
        ]
    )
)
```

### probes.py

```python
import pytest


def test_mixed():
    from orchestune.review.progress_tracker import (
        parse_codex_tracker_status,
        CodexTrackerStatus,
    )

    body = "<!-- codex-pull-request-review-summary -->\n| Code Review | **rUnNiNg** |"
    assert parse_codex_tracker_status(body) is CodexTrackerStatus.IN_PROGRESS


def test_outside(tmp_path):
    from orchestune.plan_writer import write_issue_numbers

    p = tmp_path / "plan.md"
    src = "---\nsubtasks:\n- id: one\nnotes:\n- id: other\n---\n"
    p.write_text(src)
    with pytest.raises(ValueError, match="other"):
        write_issue_numbers(p, {"other": 101})
    assert p.read_text() == src
```
