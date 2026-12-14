"""Check reviewer-supplied evidence against a frozen Git commit. No API calls."""

import argparse
import json
import re
import subprocess
from functools import lru_cache
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def named(value):
    return isinstance(value, str) and bool(value.strip())


def fields(names):
    require(isinstance(names, list) and all(map(named, names)), "invalid field list")
    require(len(names) == len(set(names)), "duplicate field")
    return set(names)


def frozen_files(repo, commit):
    require(
        isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit),
        "supply a full commit SHA",
    )

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-replace-objects", "-C", str(repo), *args],
            stderr=subprocess.DEVNULL,
        )

    require(git("cat-file", "-t", commit).strip() == b"commit", "expected commit")

    @lru_cache(maxsize=32)
    def lines(path):
        require(
            named(path) and not {"", ".", ".."}.intersection(path.split("/")),
            "expected repository-relative path",
        )
        return git("cat-file", "blob", f"{commit}:{path}").decode().split("\n")

    return lines


def check_quote(lines, ref, bounds=None):
    start = ref["line"]
    quote = ref["quote"]
    require(
        isinstance(start, int)
        and not isinstance(start, bool)
        and start > 0
        and named(quote),
        "invalid line or quote",
    )
    quoted = quote.split("\n")
    end = start + len(quoted) - 1
    if bounds:
        require(bounds[0] <= start <= end <= bounds[1], "outside test range")
    source = lines(ref["file"])
    require(
        [s.removesuffix("\r") for s in source[start - 1 : end]] == quoted,
        f"quote mismatch at {ref['file']}:{start}",
    )


def check_case(lines, case, expected):
    key, path = case["case"], case["file"]
    require(named(key) and named(path), "missing test identity")
    start, end = case["range"]
    source = lines(path)
    require(
        isinstance(start, int)
        and not isinstance(start, bool)
        and isinstance(end, int)
        and not isinstance(end, bool)
        and 1 <= start <= end <= len(source) - (source[-1] == ""),
        "invalid test range",
    )
    for ref in case.get("support", []):
        require(named(ref["reason"]), "explain helper linkage")
        check_quote(lines, ref)

    states = []
    for role in ("setup", "action", "assertion"):
        ref = case.get(role)
        if ref is None:
            states.append("missing")
            continue
        require(ref["case"] == key and ref["file"] == path, "mixed test cases")
        check_quote(lines, ref, (start, end))
        require(named(ref["reason"]), f"missing {role} rationale")
        state = ref["match"]
        require(
            state in ("yes", "no", "unknown")
            or (role == "assertion" and state == "opposite"),
            "invalid match",
        )
        if role == "action" and expected is not None:
            actual = ref.get("changed")
            if actual is None:
                state = "unknown"
            elif fields(actual) != expected and state == "yes":
                state = "no"
        states.append(state)

    if "unknown" in states:
        return "unknown"
    if states[:2] == ["yes", "yes"] and states[2] == "opposite":
        return "contradiction"
    return "asserted" if states == ["yes"] * 3 else "partial"


def audit(repo, data):
    lines = frozen_files(repo, data["commit"])
    require(isinstance(data["atoms"], list) and data["atoms"], "expected atoms")
    seen, rows = set(), []
    for atom in data["atoms"]:
        key, score = atom["id"], atom["score"]
        require(
            named(key) and key not in seen and named(atom["text"]),
            "invalid or duplicate atom",
        )
        seen.add(key)
        require(
            score is None or (type(score) in (int, float) and 0 <= score <= 1),
            "invalid score",
        )
        expected = atom["only_changes"]
        if expected is not None:
            expected = fields(expected)
        require(isinstance(atom["cases"], list), "expected cases")
        cases = [
            dict(case, verdict=check_case(lines, case, expected))
            for case in atom["cases"]
        ]
        outcomes = {case["verdict"] for case in cases}
        require(
            all(
                any(c.get(k) is not None for k in ("setup", "action", "assertion"))
                for c in cases
            ),
            "use an empty list when no witness exists",
        )
        if not cases:
            require(
                named(atom["reason"]) and isinstance(atom["searched"], bool),
                "record scope and search status",
            )
            verdict = "unasserted_candidate" if atom["searched"] else "unknown"
        else:
            verdict = next(
                v
                for v in ("contradiction", "asserted", "unknown", "partial")
                if v in outcomes
            )
        rows.append(dict(atom, cases=cases, verdict=verdict))
    rows.sort(key=lambda row: -1 if row["score"] is None else row["score"])
    return {"commit": data["commit"], "atoms": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = audit(args.repo, json.loads(args.evidence.read_text(encoding="utf-8")))
    except (
        KeyError,
        TypeError,
        ValueError,
        OSError,
        subprocess.CalledProcessError,
    ) as exc:
        parser.error(f"invalid or unavailable evidence: {exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
