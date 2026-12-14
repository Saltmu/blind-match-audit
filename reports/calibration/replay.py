"""Replay saved Decision 1 responses without network access."""

import hashlib
import io
import json
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import calibrate as c

REV = "cb050ef84c3852a3d9f210536ebeff39de004a62"


def read(repo, rev, path):
    return subprocess.check_output(["git", "-C", repo, "show", f"{rev}:{path}"])


def metric_table(title, rows):
    print(title, len(rows))
    # No pre/post commits in archived snapshots. Keep only label-based metrics.
    with redirect_stdout(io.StringIO()) as stream:
        c.report(rows, 0)
    for line in stream.getvalue().splitlines():
        if line.startswith(
            ("unknown ", "asserted AUC ", "low ", "low+middle ", "high ")
        ):
            print(line)


def row(issue, name, score, checked):
    value, status = c.answer({"x": {"noul": score}}, "x")
    return dict(
        issue=issue,
        id=name,
        side="snapshot",
        expected=None,
        label="asserted" if checked else "unasserted",
        score=value,
        status=status,
    )


def main(repo):
    def results(i):
        return json.loads(
            read(repo, REV, f"docs/plans/requirement-test-audit-{i}/results.json")
        )

    data = results(2403)
    all_rows, unique, edited, base = [], {}, [], []
    for item in data["rows"]:
        scores = data["calls"][item["A"]]["scores"]
        for j, score in enumerate(scores):
            key = item["A"], j
            checked = not (item["gold"] == "A" and j == item["target"])
            r = row(2403, key, score, checked)
            if unique.setdefault(key, r) != r:
                raise ValueError("conflicting duplicate")
            all_rows.append(r)
            if item["edit"] in ("drop", "assert"):
                edited.append(r)
            if item["edit"] == "base":
                base.append(r)
    metric_table("2403 A", all_rows)
    metric_table("2403 unique", list(unique.values()))
    sample = edited + base
    print(
        "2403 base vs edited",
        c.fmt(c.auc([r["score"] for r in base], [r["score"] for r in edited])),
    )
    metric_table("2403 same subset", sample)

    real = []
    # Human evidence table in report.md, Q numbers start at one.
    for module, flags in {"L": "1110", "R": "11110000"}.items():
        d = results(2405)[module]
        if (
            hashlib.sha256(read(repo, d["sha"], d["suite"])).hexdigest()
            != d["suite_hash"]
        ):
            raise ValueError("suite changed")
        for j, (score, flag) in enumerate(zip(d["scores"], flags, strict=True), 1):
            real.append(row(2405, f"{module}{j}", score, flag == "1"))
    metric_table("2405 dedicated suites", real)

    replay_cases(repo, HERE)


def replay_cases(repo, directory):
    cases = json.loads((directory / "cases.json").read_text())
    for case in cases["cases"]:
        parent = subprocess.check_output(
            ["git", "-C", repo, "rev-parse", case["positive_commit"] + "^1"], text=True
        ).strip()
        if parent != case["negative_commit"]:
            raise ValueError("pre-fix commit mismatch")
    saved = json.loads((directory / "decision1.json").read_text())
    if hashlib.sha256((directory / "cases.json").read_bytes()).hexdigest() != saved["cases_sha256"]:
        raise ValueError("cases changed")
    calls = saved["calls"]
    expected = [(case["issue"], side) for case in cases["cases"] for side in c.SIDES]
    if [(call["issue"], call["side"]) for call in calls] != expected:
        raise ValueError("unexpected issue or side")
    responses = iter(calls)

    def replay(content, atoms):
        call = next(responses)
        if hashlib.sha256(content.encode()).hexdigest() != call["input_sha256"]:
            raise ValueError("test input changed")
        if set(call["answers"]) != {atom["id"] for atom in atoms}:
            raise ValueError("unexpected atom IDs")
        return call

    rows, tokens = c.collect(cases, repo, replay)
    if len(rows) != 18 or any(r["status"] != "ok" for r in rows):
        raise ValueError("unexpected case count, invalid response or Git failure")
    print(saved["model"], saved["date_utc"], "UTC")
    print(
        "side/label disagreements",
        sum((r["side"] == "positive") != (r["label"] == "asserted") for r in rows),
        "/",
        len(rows),
    )
    for side in c.SIDES:
        group = [r for r in rows if r["side"] == side]
        print(
            side,
            "asserted",
            sum(r["label"] == "asserted" for r in group),
            "/",
            len(group),
        )
    c.report(rows, tokens)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--nai-tagdeck"]:
        replay_cases(sys.argv[2], HERE / "nai-tagdeck")
    else:
        main(sys.argv[1])
