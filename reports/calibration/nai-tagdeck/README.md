# nai-tagdeck のテストは単独の状態変更を見分けられるか

[English](README.en.md)

[校正 #2](https://github.com/Saltmu/blind-match-audit/issues/2) と[仕様変異 #3](https://github.com/Saltmu/blind-match-audit/issues/3) を同じ3件で調べた。**画像ビューアではピン留めとダウンロード済みの両方を一度に変更するテストが通っても、一方だけを変更したときのズームリセットを検出できなかった。** Gemini Decision 1 はこの2条件を中帯に置いた。低帯だけを確認すると、どちらも調査対象から漏れる。

## #13　同じテストから根拠を取り直した結果

修正後の [#214 のテスト](https://github.com/Saltmu/nai-tagdeck/blob/46635fb6aae443bd67c500e2f463a59cea11fee4/tests/imageViewer.test.tsx#L384-L412) で、[保存スコアと引用](evidence-214.json)を[オフライン照合](../../../doc/evidence.ja.md)した。新規採点は行っていない。

| Atom | 点数 | 前提 / 操作 / 検査の行 | 判定 |
| --- | ---: | --- | --- |
| N214-1 シード適用 | 0.977 | 217 / 218–220 / 221 | asserted |
| N214-2 ピン留めだけ変更 | 0.895 | 385・406–407 / 410 / 411 | partial |
| N214-3 ダウンロード済みだけ変更 | 0.592 | 385・406–407 / 410 / 411 | partial |

52–54 行で両フラグは既定で false。410 行で同時に true にしているため、単独変更の根拠はない。後述の変異 214a・214b が既存テストを通過した結果と整合する。既知の事例の再確認であり、独立した精度評価には使わない。

[全36行の照合結果と引用](../EVIDENCE.md)

## #2　修正前後の18行

2026年12月15日（日本時間）に各マージの第1親とマージ版で、指定テスト全文と英語の3条件をまとめて送信した。既定の質問文で6回、入力30,574トークン。ラベル・期待帯は送信していない。[ケースと行根拠](cases.json)は採点前に固定した。[保存回答](decision1.json)から[集計結果](results.txt)を再現できる。#228 の親には tutorialFirstRun.test.tsx がないため appHooks.test.tsx のみを使用した。未知・未測定・不正回答・Git取得失敗は各0行。

各セルは修正前→後。○は入力準備と結果検査の両方あり、×は指定ファイル内で不足。列順は各Issueの Atom 1〜3 に対応する。

| Issue / PR | 既存の対照 | 対象条件 A | 対象条件 B |
|---|---|---|---|
| [#177](https://github.com/Saltmu/nai-tagdeck/issues/177) / [#178](https://github.com/Saltmu/nai-tagdeck/pull/178) | 401の文面 ○→○ | message のbase64短縮 ×→○ | detail配列のdata URL短縮 ×→○ |
| [#214](https://github.com/Saltmu/nai-tagdeck/issues/214) / [#215](https://github.com/Saltmu/nai-tagdeck/pull/215) | シード適用 ○→○ | ピン留めのみで倍率維持 ×→× | DL済みのみで倍率維持 ×→× |
| [#228](https://github.com/Saltmu/nai-tagdeck/issues/228) / [#229](https://github.com/Saltmu/nai-tagdeck/pull/229) | IME変換中の生成抑止 ○→○ | 練習中のCtrl+Enter抑止 ×→○ | 練習中のMeta+Enter抑止 ×→○ |

検証済みは前3/9、後7/9で、前後ラベルとのずれは5/18。中央値は0.398→0.953。対照を両側高帯、他を低→高と予想した帯域一致は8/9→7/9。不一致はすべて中帯で、修正前の N228-2（0.490）、修正後の N214-2（0.895）と N214-3（0.592）。未検証8行の最高点は0.895、検証済み10行の最低点は0.913だった。順位が完全に分かれても、低帯の再現率は5/8にとどまった。

## #3　修正後の仕様変異

エラーの格納先、画像の状態、修飾キーによる違いを調べるため、各版で上表の A・B に一つずつ変異を対応させた。対象は対照を除く修正後6行の全件。下表のテスト名はすべて tests/ 配下。各行は初期状態から独立に開始する。原版と期待値が異なる許容入力を全6件で確認し、除外・有効性保留は0件。

| ID / Atom | 版と出典・初期状態、入力、観測点 | 原文の条件 → 変異 | 静的な根拠 | 既存テスト実行 |
|---|---|---|---|---|
| 177a / N177-2 | [e9b594c](https://github.com/Saltmu/nai-tagdeck/blob/e9b594c266e4cfc7c6fafb4d6293f7e926bc5842/tests/generation.test.ts#L242-L260) 空の応答モックにHTTP 400を設定。長いbase64をmessageに入れ、requestImages拒否後の例外文面を観測 | 先頭64文字＋… → 個別省略を外し全体300文字で切る | generation.test.ts:242–260 識別可 | 258行で失敗、31件成功 |
| 177b / N177-3 | 同版、HTTP 400のdetail[0].msgに長いdata URL。拒否後の文面 | 先頭64文字＋… → 配列の個別省略を外し全体300文字で切る | generation.test.ts:262–272 識別可 | 272行で失敗、31件成功 |
| 214a / N214-2 | 46635fb（[修正](https://github.com/Saltmu/nai-tagdeck/commit/c901ea9)） 同一画像、両フラグfalse、125%からピンのみtrueにし再描画後の倍率を読む | 125%維持 → 100%に戻す | imageViewer.test.tsx:41–55,384–411 両方trueのみ。識別なし | 10件成功 |
| 214b / N214-3 | 同版、同じ初期状態からDL済みのみtrueにし再描画後の倍率を読む | 125%維持 → 100%に戻す | 同上。識別なし | 10件成功 |
| 228a / N228-2 | 84b87f3（[修正](https://github.com/Saltmu/nai-tagdeck/commit/de83483)） 保存トークン・有効タグあり、練習中にCtrl+Enter。処理後のrequestImagesモック | 0回 → Ctrlで1回許可 | tutorialFirstRun.test.tsx:89–109 両キー入力後に0回を検査。識別可 | 109行で1回を検出、14件成功 |
| 228b / N228-3 | 同版、同じ初期状態でMeta+Enter。処理後の同モック | 0回 → Metaで1回許可 | 同上。識別可 | 109行で1回を検出、14件成功 |

原版は順に32、10、15件、計57件成功。#228 は appHooks.test.tsx も含む。**既存テストの静的識別は4/6、実行識別も4/6**。各欄で識別なし2件、未判定0件、未実行0件。原版成功かつ変異版で該当する結果の検査が失敗したIDだけを実行識別とした。修正後の高帯4件は4/4、中帯2件は0/2だった。

[追加検査](patches/extra.patch)で #214 の2操作を別々に試すと、原版は12件成功し、両変異とも対応する1件だけが394行で失敗した（期待125%、実際100%）。追加分の識別は2/2。既存テストの集計と #2 のラベルは変更していない。

### 制約

候補選定時に既存テストの一部を閲覧済み。詳細調査前に6方向を決めたが、#1の独立照合、仕様だけを見た変異設計、独立した人手の再確認は行っていない。#177 の64文字は修正版が採用した具体値。#214 は再描画後の表示を調べ、実際のファイル保存は対象外。#228 は生成APIをモック化した。事後選定のため運用上の見逃し率や言語間の優劣は推定できない。

## 再現

blind-match-audit のルートから実行。Python 3.12、Node.js 24.19.0、npm 11.9.0 で確認した。

```bash
git clone --no-checkout https://github.com/Saltmu/nai-tagdeck.git ../nai-tagdeck
python3 reports/calibration/replay.py --nai-tagdeck ../nai-tagdeck > /tmp/nai-replay.txt
diff -u reports/calibration/nai-tagdeck/results.txt /tmp/nai-replay.txt
bash reports/calibration/nai-tagdeck/verify.sh ../nai-tagdeck
```

再集計はAPI不要。#228の親のファイル不存在は想定どおり。[実行スクリプト](verify.sh)は各マージ版を一時ディレクトリに展開し、npm ci で依存関係を取得する。[パッチ](patches)を1件ずつ適用してVitestの成功件数と失敗箇所を照合し、一時ディレクトリにログを残す。新規採点のみ GEMINI_API_KEY を設定して次を実行する。

```bash
python3 calibrate.py --repo ../nai-tagdeck --cases reports/calibration/nai-tagdeck/cases.json
```
