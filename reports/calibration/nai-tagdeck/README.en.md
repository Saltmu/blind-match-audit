# Can nai-tagdeck tests detect a change to just one image flag?

[日本語](README.md) · [Cross-project comparison](../README.en.md) · [Calibration #2](https://github.com/Saltmu/blind-match-audit/issues/2) · [Specification mutations #3](https://github.com/Saltmu/blind-match-audit/issues/3)

**The viewer test changed both the pinned and downloaded flags at once.** It passed even when changing either flag alone reset the zoom. Gemini Decision 1 placed both conditions in the middle band. Reviewing only low scores would have missed both gaps.

## Evidence review for #13

We [checked the citations](../../../doc/evidence.md) for the [post-fix viewer test](https://github.com/Saltmu/nai-tagdeck/blob/46635fb6aae443bd67c500e2f463a59cea11fee4/tests/imageViewer.test.tsx#L384-L412) using [saved scores](evidence-214.json) without rescoring.

| Atom | Score | Setup / action / assertion lines | Verdict |
| --- | ---: | --- | --- |
| N214-1 Apply seed | 0.977 | 217 / 218–220 / 221 | asserted |
| N214-2 Toggle pinned alone | 0.895 | 385 and 406–407 / 410 / 411 | partial |
| N214-3 Toggle downloaded alone | 0.592 | 385 and 406–407 / 410 / 411 | partial |

Both flags default to false on lines 52–54 and change together on line 410. This agrees with the survival of 214a and 214b below. We revisited known examples, so this supplies no independent accuracy estimate.

[Evidence and citations for all 36 rows](../EVIDENCE.md)

## Calibration on 18 rows

On December 15, 2026 (JST), we compared each merge with its first parent. We fixed the [conditions and evidence](cases.json) before scoring. Each of six requests included the selected test files and three English questions using the default prompt. We withheld labels and expected bands. The [saved answers](decision1.json) account for 30,574 input tokens. All labels were known and all scores valid. Before #228, only appHooks.test.tsx existed in the selected scope.

Each cell shows whether the selected tests exercised the condition and checked the outcome before and after the change. Columns correspond to atoms 1, 2 and 3 for each issue.

| Issue / PR | Control | A | B |
|---|---|---|---|
| [#177](https://github.com/Saltmu/nai-tagdeck/issues/177) / [#178](https://github.com/Saltmu/nai-tagdeck/pull/178) | Preserve a 401 message, yes → yes | Shorten base64 in message, no → yes | Shorten a data URL in the detail array, no → yes |
| [#214](https://github.com/Saltmu/nai-tagdeck/issues/214) / [#215](https://github.com/Saltmu/nai-tagdeck/pull/215) | Apply the seed, yes → yes | Keep zoom when only pinned changes, no → no | Keep zoom when only downloaded changes, no → no |
| [#228](https://github.com/Saltmu/nai-tagdeck/issues/228) / [#229](https://github.com/Saltmu/nai-tagdeck/pull/229) | Ignore shortcuts during IME composition, yes → yes | Suppress Ctrl+Enter during tutorial, no → yes | Suppress Meta+Enter during tutorial, no → yes |

Assertions covered 3/9 conditions before and 7/9 after. Version labels disagreed with inspection in 5/18 rows. Median scores rose from 0.398 to 0.953. We expected controls to stay high and the other conditions to move from low to high. Agreement was 8/9 before and 7/9 after. All three mismatches fell in the middle band, pre-change N228-2 (0.490) and post-change N214-2 (0.895) and N214-3 (0.592).

Post/pre AUC was 0.790. The highest gap scored 0.895 and the lowest asserted condition scored 0.913, giving an assertion AUC of 1.000. Below 0.4, precision was 5/5 and recall was 5/8. Below 0.9, both were 8/8. All ten high scores had assertions.

## Six post-change mutations

We selected both non-control conditions per issue to vary the error field, image state or modifier key. Each row starts independently. Each mutation has a valid input that separates the expected outcomes. We excluded none and left none pending. File names below are relative to tests/.

| Mutation / atom | Setup, action and observation | Original → mutant | Static evidence | Existing suite on mutant |
|---|---|---|---|---|
| 177a / N177-2 | [e9b594c](https://github.com/Saltmu/nai-tagdeck/blob/e9b594c266e4cfc7c6fafb4d6293f7e926bc5842/tests/generation.test.ts#L242-L260) Mock HTTP 400 with long base64 in message. Read the exception after requestImages rejects. | 64 characters and an ellipsis → only the overall 300-character cap | generation.test.ts:242–260 distinguishes | Line 258 failed, 31 passed |
| 177b / N177-3 | Same version, HTTP 400 with a long data URL in detail[0].msg. Read the exception. | 64 characters and an ellipsis → only the overall cap | generation.test.ts:262–272 distinguishes | Line 272 failed, 31 passed |
| 214a / N214-2 | 46635fb ([fix](https://github.com/Saltmu/nai-tagdeck/commit/c901ea9)) Same image at 125%, both flags false. Set only pinned and read zoom after render. | Keep 125% → reset to 100% | imageViewer.test.tsx:41–55,384–411 changes both flags, misses this case | 10 passed |
| 214b / N214-3 | Same version and setup. Set only downloaded and read zoom after render. | Keep 125% → reset to 100% | Same joint update misses this case | 10 passed |
| 228a / N228-2 | 84b87f3 ([fix](https://github.com/Saltmu/nai-tagdeck/commit/de83483)) Saved token and enabled tag. Press Ctrl+Enter during tutorial and count requestImages calls. | Zero → one | tutorialFirstRun.test.tsx:89–109 checks zero after both shortcuts, distinguishes | Line 109 failed with one call, 14 passed |
| 228b / N228-3 | Same version and setup. Press Meta+Enter and count calls. | Zero → one | Same zero-call check distinguishes | Line 109 failed with one call, 14 passed |

All 57 original tests passed (32, 10 and 15 respectively, including appHooks.test.tsx for #228). **Static inspection distinguished 4/6 mutations and execution distinguished 4/6.** Both methods missed two. No outcome was indeterminate and all mutations ran. We counted each ID once and required the original to pass and the relevant assertion to fail on the mutant. The four high-band mutations were detected and both middle-band mutations survived.

The [additional tests](patches/extra.patch) changed one flag at a time. All 12 viewer tests passed on the original. Each mutant failed only its corresponding assertion at line 394, displaying 100% instead of 125%. This separate 2/2 result leaves the existing-suite counts and calibration labels unchanged.

## Limitations

We had seen excerpts of the tests during selection. We chose six mutation directions before detailed inspection, without independent matching under #1, blind design from specifications alone or independent human review. The 64-character limit comes from the implementation. The viewer study observed the rendered zoom and did not exercise file saving. Generation calls were mocked. This retrospective study cannot estimate production miss rates or compare programming languages.

## Reproduce the results

Run from the blind-match-audit root. We used Python 3.12, Node.js 24.19.0 and npm 11.9.0.

```bash
git clone --no-checkout https://github.com/Saltmu/nai-tagdeck.git ../nai-tagdeck
python3 reports/calibration/replay.py --nai-tagdeck ../nai-tagdeck > /tmp/nai-replay.txt
diff -u reports/calibration/nai-tagdeck/results.txt /tmp/nai-replay.txt
bash reports/calibration/nai-tagdeck/verify.sh ../nai-tagdeck
```

Replay requires no API key. Expect an empty diff against the [saved results](results.txt) and a missing-file notice for the parent of #228. The [verification script](verify.sh) extracts each merge into a temporary directory, installs dependencies with npm ci, applies [patches](patches) individually and checks Vitest counts and failure locations. It leaves logs in the temporary directory. To request fresh scores, set `GEMINI_API_KEY` and run the following command.

```bash
python3 calibrate.py --repo ../nai-tagdeck --cases reports/calibration/nai-tagdeck/cases.json
```
