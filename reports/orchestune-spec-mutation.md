# Orchestuneで試す仕様変異テスト

[English](orchestune-spec-mutation.en.md)

[Blind-Match Audit #3](https://github.com/Saltmu/blind-match-audit/issues/3) の[監査手順](../README.md#optional-specification-mutations)を、Orchestuneの修正済みIssue 3件に適用した。**既存テスト112件は原版ですべて成功したが、6通りの仕様変更のうち2通りは既存テストを通過した。** どちらも観測点を一つ追加すると、原版と変異版を区別できた。

[nai-tagdeckでの追試](calibration/nai-tagdeck/README.md)では、既存テストで6変異中4件を識別した。残る2件は画像の状態を一つずつ変更する検査で識別できた。

## 実験の範囲

- 対象は [Orchestune cb050ef](https://github.com/Saltmu/orchestune/tree/cb050ef84c3852a3d9f210536ebeff39de004a62)。期限の境界、状態の読み取り、リストの範囲という異なる条件を持つ3件を選び、各1ファイルを調べた。
- Issue本文から各2通りの変更と期待差を先に決めた。テストを読んだ後、各変更をPythonプロセス内で一つずつ実装し、対応するテストファイルを毎回新しいプロセスで実行した。三者独立照合やモデル採点は実施していない。
- 原版が成功し、変異版で該当する結果の検査が失敗した場合に「識別」とした。同じ変異で複数の検査が失敗しても1件。結果の検査前に例外で止まったものは別集計とした。

## 実行結果

| Issue・原版 | ID | 入力と仕様上の期待 | 変異版の挙動 | 既存テストの結果 |
|---|---|---|---|---|
| [#2434](https://github.com/Saltmu/orchestune/issues/2434) 14件 | 2434a | CI未確定でフェーズ開始から600秒ちょうどにエスカレーション | 600秒を超えるまで待つ | [1件失敗](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/review/test_semantic_gate_skip_ci.py#L147-L156) |
| 同上 | 2434b | フェーズ開始から60秒でも試行開始から3600秒で全体期限を優先 | 3600秒を超えるまで待つ | [期限](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/review/test_semantic_gate_skip_ci.py#L172-L184)と[再試行](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/review/test_semantic_gate_skip_ci.py#L289-L293)の2件失敗 |
| [#1272](https://github.com/Saltmu/orchestune/issues/1272) 39件 | 1272a | Code Reviewの `rUnNiNg` は進行中 | `Running` の表記だけ認識し、混在表記を未知と判定 | **39件成功** |
| 同上 | 1272b | Code ReviewがCompletedなら別行がRunningでも完了 | 他の行の進行中を優先 | [1件失敗](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_review_progress_tracker.py#L59-L65) |
| [#1032](https://github.com/Saltmu/orchestune/issues/1032) 59件 | 1032a | `subtasks:` と同じ桁のリストにも番号を書き戻す | 同じ桁で探索を打ち切る | [1件がValueErrorで停止](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_plan_writer.py#L925-L947) |
| 同上 | 1032b | 後続のトップレベルキーで探索を終える | フロントマター末尾まで探索する | **59件成功** |

既存テストによる識別は **3/6**。例外による停止が1/6、変異が残ったものが2/6。未実行は0件。期限の検査ではCI観測値を順に試すループの最初の `None` で失敗したため、変異版で後続の `PENDING` まで実行したとは数えていない。

## 残った変異をどう識別したか

**1272a — 同じ意味の表記を変える。** [既存の正常例](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_review_progress_tracker.py#L29-L45) は標準表記を使う。大小文字を混在させたステータスで同じ判定を求めると、原版は `IN_PROGRESS`、変異版は `UNKNOWN` を返した。

**1032b — 範囲外にも検索対象になり得るデータを置く。** [既存の終端テスト](https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/tests/test_plan_writer.py#L874-L890) は `notes: done` が保存されることを確認している。探索を延長しても、この文字列にはIDがない。そこで `notes` にだけ存在するIDへの書き戻しを試し、拒否と原文保持を検査した。原版は期待した例外を送出して原文を保持し、変異版は例外を送出しなかった。

追加した検査はそれぞれ原版で成功し、対応する変異版で失敗した。追加検査は既存112件の集計から除外している。今回の結果が示すのは選んだ3ファイルの検査範囲であり、他のテストによる検出の有無、現行製品の不具合、全体の見逃し率は判断できない。

## 再現手順

Linux、Python 3.12.14、pytest 9.1.1で実行した。以下の2つのPythonブロックをそれぞれ `replay.py`、`probes.py` として同じ作業用ディレクトリに保存し、その場所で次を実行する。変異時のテスト失敗を確認するため、途中で終了しないシェルを使う。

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
