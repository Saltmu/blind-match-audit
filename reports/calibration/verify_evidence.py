"""Validate the 36 frozen evidence records and print the Markdown index."""

import contextlib
import io
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from replay import c, replay_cases

HERE = Path(__file__).resolve().parent
SCRIPT = (
    HERE.parents[1]
    / "plugins/blind-match-audit/skills/blind-match-audit/scripts/evidence.py"
)


def location(ref):
    start = ref["line"]
    end = start + ref["quote"].count("\n")
    return str(start) if start == end else f"{start}–{end}"


def records(repo, directory):
    # Check the historical bundles, score responses, cases and parent commits.
    with contextlib.redirect_stdout(io.StringIO()):
        replay_cases(repo, directory)
    cases = json.loads((directory / "cases.json").read_text())["cases"]
    calls = json.loads((directory / "decision1.json").read_text())["calls"]
    for case in cases:
        issue = case["issue"]
        atoms = {a["id"]: a for a in case["atoms"]}
        for side in c.SIDES:
            call = next(x for x in calls if x["issue"] == issue and x["side"] == side)
            path = HERE / "evidence" / f"{issue}-{side}.json"
            if issue == 214 and side == "positive":
                path = directory / "evidence-214.json"
            output = subprocess.check_output(
                [sys.executable, SCRIPT, "--repo", repo, "--evidence", path]
            )
            data = json.loads(output)
            rows = data["atoms"]
            if data["commit"] != case[side + "_commit"] or sorted(
                r["id"] for r in rows
            ) != sorted(atoms):
                raise ValueError(f"revision or atom mismatch: {path}")
            for row in sorted(rows, key=lambda r: r["id"]):
                key = row["id"]
                if (
                    row["text"] != atoms[key]["text"]
                    or row["score"] != call["answers"][key]["noul"]
                ):
                    raise ValueError(f"atom text or score mismatch: {key}")
                refs = []
                for witness in row["cases"]:
                    if witness["file"] not in case[side + "_files"]:
                        raise ValueError(f"out of scope: {key}")
                    lines = " / ".join(
                        location(witness[k]) for k in ("setup", "action", "assertion")
                    )
                    refs.append(f'{Path(witness["file"]).name} {lines}')
                yield (
                    key,
                    side,
                    row["score"],
                    row["verdict"],
                    atoms[key]["review"][side]["label"],
                    "; ".join(refs) or "—",
                    path.relative_to(HERE).as_posix(),
                )


def main(orchestune, nai):
    rows = list(records(orchestune, HERE)) + list(records(nai, HERE / "nai-tagdeck"))
    if len({r[:2] for r in rows}) != 36:
        raise ValueError("expected 36 distinct atom/side pairs")
    print("# Evidence index · 根拠一覧\n")
    print("[日本語](README.md) · [English](README.en.md)\n")
    print(
        "| Atom | Side | Score | Band | Evidence verdict | Original label | File · Setup / Action / Assertion |"
    )
    print("|---|---|---:|---|---|---|---|")
    counts = Counter()
    for key, side, score, verdict, label, refs, path in rows:
        band = c.band(score)
        counts[band, verdict] += 1
        print(
            f"| [{key}]({path}) | {side} | {score:.3f} | {band} | {verdict} | {label} | {refs} |"
        )
    print("\n| Band | Verdict | Rows |\n|---|---|---:|")
    for (band, verdict), n in sorted(counts.items()):
        print(f"| {band} | {verdict} | {n} |")


if __name__ == "__main__":
    main(*sys.argv[1:])
