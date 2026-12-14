# Verify the evidence behind each score

[日本語](evidence.ja.md) · [Complete example](../reports/calibration/nai-tagdeck/evidence-214.json)

Read the frozen tests with scores hidden, then join scores by atom ID.
Inspect unmeasured rows first and remaining rows in ascending score order.
Keep calibration labels separate.

1. Record the full Git commit SHA in `commit`. In `atoms`, include every frozen
   `id`, `text`, `score` (null if missing), `only_changes` (exact field list or
   null for unrestricted actions) and `cases`.
2. Use one case per execution path. Give its `case` identifier (including
   parameter row, branch and invocation), repository-relative `file` and
   inclusive `range` [start, end]. Never combine different paths.
3. For `setup`, `action` and `assertion`, repeat case and file. Include a
   1-based `line`, exact full-line `quote` (retain indentation, LF between
   lines, no final newline), `reason` and `match` (yes, no or unknown as
   strings, or opposite for a contrary assertion). Use null for missing
   roles. Cite fixture calls inside the case and add definition references
   with file, line, quote and reason in the `support` array.
4. For “only A changes”, compare the same object before and after, checking
   that B stays fixed. List actual changes in `action.changed`, null if
   unresolved. If cases is empty, include the atom's `searched` boolean
   and `reason` describing scope and search status.

## Run offline

From this repo with a sibling clone of nai-tagdeck including Git history:

```sh
python3 plugins/blind-match-audit/skills/blind-match-audit/scripts/evidence.py \
  --repo ../nai-tagdeck --evidence reports/calibration/nai-tagdeck/evidence-214.json
```

The JSON preserves scores and citations with a verdict per path and atom.
A contrary check under matching conditions takes priority (contradiction).
Otherwise one complete matching path suffices (asserted). Unresolved
links or missing change information yield unknown. Incomplete evidence
or a different operation yields partial and requires review. An empty
search yields unasserted_candidate only after scoped review, otherwise
unknown. Recheck candidates against the original source.

For [N214-2](../reports/calibration/nai-tagdeck/README.en.md), line 410
changes two flags. Checking zoom on line 411 leaves the single-flag
requirement partial. The validator rejects stale quotes or inconsistent
declared test IDs and ranges. Reviewers still verify actual control flow,
boundaries, changes and meaning, and reconcile IDs with the frozen table.
Check for sensitive source before sharing quotes.
