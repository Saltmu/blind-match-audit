# 点数と根拠を照合する

[English](evidence.md) · [記入済みの例](../reports/calibration/nai-tagdeck/evidence-214.json)

採点後、監査役は点数を伏せてテストを読み、凍結した Atom ごとに以下を記録します。全経路を確認した後に元の点数を結合します。低得点から読む順序を決め、未測定は先に確認します。既存の校正ラベルは変更しません。

1. 対象の完全な Git SHA を `commit` に、全 Atom を `atoms` に入れます。各行には `id`、`text`、`score`（未測定なら null）、`only_changes`（変更対象を限定する場合はその一覧、それ以外は null）、`cases` を記録します。
2. 1 経路につき `case`（テスト名・表の行・分岐を含む識別子）、`file`（リポジトリ相対）、`range`（開始行と終了行、両端を含む）を付けます。別のテスト、別のパラメータや別の呼び出しの根拠は合成しません。
3. `setup`、`action`、`assertion` には同じ case と file、1 始まりの `line`、空白を含む行全体の `quote`、一致理由 `reason` と `match`（文字列 yes / no / unknown）を記録します。逆の期待値は assertion に opposite を使います。複数行の区切りは LF、末尾の改行は省きます。該当行なしは null。外部 fixture は呼び出し行をケース内に残し、定義の file・line・quote・reason を `support` 配列に補足します。
4. 「A だけ変更」では同じ対象の前後を比較し、変わらないはずの B も追います。操作で実際に変えた項目を `action.changed` に記録します。不明なら null。経路がない場合は空配列とし、Atom に `searched`（対象範囲を調べ終えたか）と `reason`（範囲と理由）を付けます。

## 実行と判定

履歴付きの nai-tagdeck が隣にある状態で、監査リポジトリのルートから実行します。API は使いません。

```sh
python3 plugins/blind-match-audit/skills/blind-match-audit/scripts/evidence.py \
  --repo ../nai-tagdeck --evidence reports/calibration/nai-tagdeck/evidence-214.json
```

JSON 出力には点数、各引用、経路別と Atom 別の `verdict` が入ります。次の順で優先します。

| 判定 | 条件 |
| --- | --- |
| contradiction | 同じ前提・操作で逆の結果を検査。別の経路が一致しても矛盾を残す |
| asserted | 一つの経路で 3 点が一致し、指定した変更項目も過不足なく一致 |
| unknown | 追跡不能、変更項目が不明、または未調査 |
| partial | 根拠が一部不足、操作や観測が異なる。要確認 |
| unasserted_candidate | 調査済みの範囲に候補経路なし。原文とテストを再確認する |

[実例](../reports/calibration/nai-tagdeck/README.md) の N214-2 では 410 行目が両フラグを変更します。411 行目で倍率を検査していても片方だけの証拠は不足します。

ツールは凍結版との引用の一致、申告された範囲・経路 ID・変更項目を検証します。不正な引用はエラー終了します。実際の分岐、範囲の正しさ、操作の意味は監査役が確認し、出力 ID を凍結表と突き合わせてください。引用にはテストのソースが含まれるため、共有前に機密情報を確認してください。
