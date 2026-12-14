# Orchestuneでの校正指標の評価

[Blind-Match Audit #2](https://github.com/Saltmu/blind-match-audit/issues/2) の問いは、修正前後を正解の代わりにしたとき、テストが実際に検証する条件をどれだけ取り違えるか、そして高得点の中に未検証の条件があるか、の二つである。

**前回と同じ3件では、修正前後だけで付けたラベルが18行中5行で検査内容と食い違った。** 別途、Orchestuneが公開したDecision 1の実測値を再集計すると、専用テストの高帯5行はすべて検証済みだった。両者は別の標本で、前者のスコアは未取得。

## 1. 修正前後と検査内容のずれ

[仕様変異の調査](../orchestune-spec-mutation.md)から3件を再利用した。各PRのマージコミットとその第1親を比較し、1件につき既存の対照1条件と対象2条件を選んだ。各セルの左は修正前、右は修正後。○は対象ファイルに準備と結果検査があり、×はその組合せが見つからないことを表す。

| Issueと修正PR | 既存の対照 | 対象条件1 | 対象条件2 |
|---|---|---|---|
| [#1032](https://github.com/Saltmu/orchestune/issues/1032) / [#1036](https://github.com/Saltmu/orchestune/pull/1036) | 後続の文字列を保持 ○→○ | 同じ桁のリストに書き戻す ×→○ | 別のリストだけにあるIDを拒否 ×→× |
| [#1272](https://github.com/Saltmu/orchestune/issues/1272) / [#1289](https://github.com/Saltmu/orchestune/pull/1289) | 進行中の文章を認識 ○→○ | 部分レビューが届いてもRunning中は待機 ×→○ | 大小文字混在の状態を認識 ×→× |
| [#2434](https://github.com/Saltmu/orchestune/issues/2434) / [#2439](https://github.com/Saltmu/orchestune/pull/2439) | CI失敗で停止 ○→○ | 600秒ちょうどで停止 ×→○ | 全体期限3600秒を優先 ×→○ |

修正前は3/9、修正後は7/9が検証済み。修正前を一律に未検証とすると3行、修正後を一律に検証済みとすると2行を誤る。後者は前回の追加検査で識別できた2条件に対応する。#2434は親ブランチへのマージを比較した。

[評価用データ](cases.json)にSHA、ファイル範囲、各側のラベルと行根拠を記録した。今回のラベルは既存テストを読んだ上での判定で、独立した人手の再確認は未実施。既知の不足と対照を意図的に含めた事後選定なので、5/18を一般の誤分類率に外挿できない。expected は対照を両側高帯、他を低→高と仮定した比較用で、ラベルには使用しない。

## 2. 保存済みDecision 1スコアによる評価

[欠落注入実験 #2403][inject] の仕様→テスト方向には注入位置の正解を、[専用テスト調査 #2405][real] には同報告の手動確認表を使用した。後者は上限判定のQ1–3、再試行ポリシーのQ1–4が検証済み。対象ファイルのSHA-256を保存値と照合した。両実験は同じ2モジュールを使っているため合算しない。

| 標本 | 検証済み / 未検証 | 検証済みAUC | 低帯の適合率・再現率 | 中帯以下の適合率・再現率 | 高帯の未検証数 / 確認数 |
|---|---:|---:|---|---|---:|
| #2403 全72行 | 60 / 12 | 1.000 | 12/12・12/12 | 12/14・12/12 | 0/58 |
| 同じリクエストと質問位置を1件に集約した66行 | 54 / 12 | 1.000 | 12/12・12/12 | 12/14・12/12 | 0/52 |
| #2405 専用テスト12行 | 7 / 5 | 1.000 | 5/5・5/5 | 5/7・5/5 | 0/5 |

AUCは検証済みを陽性としてスコアの順位を比較した。適合率・再現率は未検証を陽性とし、低帯は0.4未満、中帯以下は0.9未満。各行の未測定・未知ラベルは0件。高帯は各標本内の全件を対象にした。

#2405で中帯まで広げると、既に検証されていた再投入回数と予約再開の2件（0.869、0.881）が加わり、新たな不足は見つからなかった。高帯の実例は5件と少なく、実運用での見逃し率は推定できない。

**同じスコアでも、分類対象でAUCは変わる。** #2403の原版6行とテストまたはassertionを削った版36行に絞ると、原版を陽性にしたAUCは0.806、実際に検証済みの行を陽性にすると1.000だった。削除版でも36行中24行の検査は残る。これは版をラベルにする影響の例であり、実際の修正PRの前後AUCやモデル性能の改善幅ではない。

## 再現方法

Python 3.12で確認。履歴を含むOrchestuneを用意し、blind-match-auditのルートで実行する。[再集計コード](replay.py)は [calibrate.py](../../calibrate.py) の回答検証・AUC・指標出力を利用する。外部APIは呼ばない。

```bash
git clone https://github.com/Saltmu/orchestune.git ../orchestune
python3 reports/calibration/replay.py ../orchestune > replay.txt
diff -u reports/calibration/results.txt replay.txt
```

[保存した出力](results.txt) と差分がなければ再現成功。#1272の修正前に新設ファイルが存在しない旨が標準エラーに出る。修正前後18行はGit取得とラベルを検査し、回答なしで未測定扱いになることを確認した。APIキーがないため、この18行の前後AUC・検証済みAUC・高帯未検証率は算出不能。別途、送信対象を確認し、GEMINI_API_KEYを設定した環境なら次のコマンドで新規採点できる。

```bash
python3 calibrate.py --repo ../orchestune --cases reports/calibration/cases.json
```

[inject]: https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/docs/plans/requirement-test-audit-2403/report.md
[real]: https://github.com/Saltmu/orchestune/blob/cb050ef84c3852a3d9f210536ebeff39de004a62/docs/plans/requirement-test-audit-2405/report.md
