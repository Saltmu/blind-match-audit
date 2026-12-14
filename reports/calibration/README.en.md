# Calibration on Orchestune and nai-tagdeck

[日本語](README.md) · [Calibration issue #2](https://github.com/Saltmu/blind-match-audit/issues/2)

**Reviewing only low scores caught all eight gaps in Orchestune and five of eight in nai-tagdeck.** Both samples had an assertion AUC of 1.000. AUC measures how well scores rank conditions. The review threshold determines how many gaps a reviewer sees.

We scored three conditions on each side of three changes per repository with Gemini Decision 1. An *asserted* condition requires both a setup that exercises it and a check of the relevant outcome in the selected files. A gap is an *unasserted* condition. Post/pre AUC treats the post-change version as positive. Assertion AUC treats asserted conditions as positive across both versions. Precision and recall instead count gaps as positive.

| Sample | Post/pre AUC | Assertion AUC | Low precision / recall | Low + middle precision / recall | Gaps among high scores |
|---|---:|---:|---|---|---:|
| Orchestune, 18 rows | 0.654 | 1.000 | 8/8 · 8/8 | 8/10 · 8/8 | 0/8 |
| nai-tagdeck, 18 rows | 0.790 | 1.000 | 5/5 · 5/8 | 8/8 · 8/8 | 0/10 |

Low scores fall below 0.4, middle scores range from 0.4 to below 0.9, and high scores start at 0.9. Adding the middle band brought in two already asserted conditions in Orchestune and three gaps in nai-tagdeck. Two of those gaps involved changing a single image flag. The existing test changed both flags together.

In the [specification mutation study #3](https://github.com/Saltmu/blind-match-audit/issues/3), existing tests distinguished [3/6 mutations in Orchestune](../orchestune-spec-mutation.en.md) and [4/6 in nai-tagdeck](nai-tagdeck/README.en.md). One Orchestune run stopped before the assertion. Two mutations in each repository passed all selected tests. The studies used different mutations and revisions. We selected examples retrospectively, including known gaps and controls, and kept the original thresholds. These results cannot establish a production miss rate or rank the two projects.

## Orchestune case selection

We compared each merge with its first parent. Each cell shows the assertion status before and after the change. The [case definitions](cases.json) include full commit IDs, file scopes, English conditions and line references. The labels come from inspecting the tests and have not received independent human review.

| Issue and PR | Existing control | Condition A | Condition B |
|---|---|---|---|
| [#1032](https://github.com/Saltmu/orchestune/issues/1032) / [#1036](https://github.com/Saltmu/orchestune/pull/1036) | Preserve trailing text, yes → yes | Write to a zero-indent list, no → yes | Reject an ID found only in another list, no → no |
| [#1272](https://github.com/Saltmu/orchestune/issues/1272) / [#1289](https://github.com/Saltmu/orchestune/pull/1289) | Recognize work-in-progress text, yes → yes | Wait while Running despite partial reviews, no → yes | Recognize mixed-case status, no → no |
| [#2434](https://github.com/Saltmu/orchestune/issues/2434) / [#2439](https://github.com/Saltmu/orchestune/pull/2439) | Stop on CI failure, yes → yes | Stop at exactly 600 seconds, no → yes | Prioritize the 3,600-second overall limit, no → yes |

For #2434 we used the merge into the parent branch. Using the version as the label misclassified 5/18 rows. Three controls already had assertions before the change, and two gaps remained afterward.

## Orchestune measurements

On December 15, 2026 (JST), we sent six requests with the default [calibration prompt](../../calibrate.py), each containing the selected tests and three questions. We withheld labels and expected bands. The [saved responses](decision1.json) include unrounded scores, input hashes and token counts totaling 46,524 input tokens. All 18 rows had known labels and valid scores.

| Version | Median | Expected band matches | Low | Middle | High |
|---|---:|---:|---:|---:|---:|
| Before | 0.121 | 9/9 | 6 | 0 | 3 |
| After | 0.942 | 5/9 | 2 | 2 | 5 |

Post-change scores exceeded pre-change scores in 53/81 pairs. All ten asserted rows scored above all eight gaps (80/80 pairs). The lowest asserted score was 0.690 and the highest gap scored 0.216.

We expected controls to score high on both sides and other conditions to move from low to high. Four post-change scores fell short. O1032-3 (0.092) and O1272-3 (0.101) were still gaps. O1272-1 (0.779) and O2434-2 (0.690) had checks for progress text and the 600-second boundary. We examined every high score in this selected sample. There was no random draw from held-out issues.

## Separate archived Orchestune samples

For [#2403][inject] we used the known deletion targets in the specification-to-test direction. For [#2405][real] we used the manual review table, counting limit questions Q1–3 and retry questions Q1–4 as asserted. Replay verifies the dedicated suite hashes. The experiments share two modules, so we report them separately. Both had complete labels and scores.

| Sample | Asserted / gaps | Assertion AUC | Low precision / recall | Low + middle precision / recall | Gaps among high scores |
|---|---:|---:|---|---|---:|
| #2403, 72 rows | 60 / 12 | 1.000 | 12/12 · 12/12 | 12/14 · 12/12 | 0/58 |
| #2403, 66 unique request and question positions | 54 / 12 | 1.000 | 12/12 · 12/12 | 12/14 · 12/12 | 0/52 |
| #2405, 12 dedicated suite rows | 7 / 5 | 1.000 | 5/5 · 5/5 | 5/7 · 5/5 | 0/5 |

In #2405 the middle band added two asserted conditions, requeue count (0.869) and scheduled resume (0.881). In #2403, comparing six original rows with 36 edited rows gave an AUC of 0.806 for identifying originals and 1.000 for identifying asserted conditions. Checks survived in 24 of the 36 edited rows. The same scores answered two different questions.

## Reproduce the results

Run from the blind-match-audit root with Python 3.12. [Replay](replay.py) uses saved scores and requires no API key.

```bash
git clone https://github.com/Saltmu/orchestune.git ../orchestune
python3 reports/calibration/replay.py ../orchestune > replay.txt
diff -u reports/calibration/results.txt replay.txt
```

Expect an empty diff against the [saved output](results.txt). Replay checks first parents, case and input hashes, answer IDs and scores. The missing file notice for pre-change #1272 is expected. The other file was available. For a fresh API run, review the files being sent and set `GEMINI_API_KEY`. Scores may vary.

```bash
python3 calibrate.py --repo ../orchestune --cases reports/calibration/cases.json
```

[inject]: https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/docs/plans/requirement-test-audit-2403/report.md
[real]: https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/docs/plans/requirement-test-audit-2405/report.md
