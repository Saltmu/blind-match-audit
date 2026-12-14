# Blind-Match Audit（盲検照合監査）

[English](README.md)

仕様に書かれた振る舞いをテストが実際に検証しているか、要件の側から確かめる手法です。

ミューテーションテストでは「テストが通るコードの振る舞いを変えたら、テストはその変化に気づくか」を調べます。盲検照合監査では「仕様にある振る舞いを一つずつ検証しているか」「テストが検証する振る舞いはすべて仕様に書かれているか」を調べます。どちらも仕様自体の誤りは検出できませんが、併用すれば異なる二つの観点からテストを評価できます。

## 監査の進め方

1. **仕様を分解する。** 観測できる振る舞いを、個別に反証できる単一条件の文（Atom）に分けます。テストの検査内容を見る前に Atom 一覧を確定します。
2. **採点する。** Gemini Decision 1 に各 Atom について「この振る舞いを検証するテストはあるか。入力の準備と結果の検査の両方を必須とする」と尋ねます。肯定の確率は次の 3 帯で読みます。
   - `0.4 未満`: 未検証の可能性が高い
   - `0.4 以上 0.9 未満`: 判断が分かれる
   - `0.9 以上`: 検証済みの可能性が高い
3. **要確認の条件を精査する。** 候補を人手で確認します。モックの多用、表形式のテスト、間接的な準備処理など、モデルが読み取りにくい書き方でもスコアは下がります。
4. **仕様だけからテストを再設計する。** コードを見ていない独立したセッションに、要確認の条件について要件だけからテストを提案させます。要件からテストがどこまで一意に決まるかを調べ、提案の食い違いから曖昧な箇所を探します。
5. **テストから仕様へ逆引きする。** テストが検証している振る舞いのうち、対応する Atom がなく仕様にも記載がないものを B リストにまとめます。

詳しい手順、判定基準、限界は、AI エージェントがスキルとして実行できる [SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md) にあります。

## スキルのインストール

エージェントごとに一つの方法を選んでください。どの方法でも同じ[スキル](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md)を使います。インストールに API キーは不要ですが、採点には判定モデルへのアクセスが必要です。送信するテストコードは、送信の許可があり機密情報を含まないものに限ってください。

### Claude Code

Claude Code で次のコマンドを一つずつ実行します。

```text
/plugin marketplace add Saltmu/blind-match-audit
/plugin install blind-match-audit@saltmu-audit
/reload-plugins
```

`/help` の Skills 一覧またはスラッシュメニューでインストールされたスキルを確認し、仕様とテストのパスを指定して Blind-Match Audit を使うよう Claude に依頼してください。

### Codex

Codex に次のプロンプトを入力し、再起動してスキルを読み込みます。

```text
$skill-installer install https://github.com/Saltmu/blind-match-audit/tree/main/plugins/blind-match-audit/skills/blind-match-audit
```

たとえば `$blind-match-audit docs/spec.md と tests/ を照合し、検証漏れを報告してください。` と依頼します（パスはプロジェクトに合わせて変更してください）。

### 手動インストール

取得したリポジトリから `plugins/blind-match-audit/skills/blind-match-audit` ディレクトリ全体を次のいずれかにコピーします。末尾のディレクトリ名を維持し、配置先の下に `blind-match-audit/SKILL.md` がある状態にしてください。

| エージェント | 個人用 | プロジェクト用 |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |

以前ルートの `SKILL.md` を手動コピーした場合は、導入方法を切り替える前にそのコピーを更新するか、スキルの検索対象外に移動します。任意で使う校正 CLI はこのリポジトリに残します。

## 判定モデルと校正

採点には `noul/choice/score` 形式の質問に対応するモデルを使用できます。既定の Gemini Decision 1、TypeSafe Jev、セルフホストできるオープンソースの Strands Decider に対応しています。スコア帯はモデルごとに校正するため、切り替えたら再校正してください。

### 校正の実測結果

過去の不具合修正・機能追加の Issue から集めた 38 件、141 Atom を評価しました。修正前のテストを陰性、修正後を陽性とし、期待するスコア帯は Atom ごとに設定しました。

| 指標 | Decision 1 | Jev |
| --- | --- | --- |
| 前後 AUC | 0.942 | 0.945 |
| 修正前の期待帯との一致率 | 82% (115/141) | 78% (110/141) |
| 修正後の期待帯との一致率 | 87% (122/141) | 89% (126/141) |
| スコア中央値（修正前 / 修正後） | 0.14 / 0.95 | 0.22 / 0.95 |

この結果を得るには、Atom を単一条件に分け、テストとの対応を確認することが重要でした。複数条件を含む Atom を使い、対応を確認しなかった場合は AUC が 0.81、修正後の期待帯との一致率が 38% でした。

### 校正スクリプトの実行

`calibrate.py` は Git リポジトリとケースファイル（書式は [cases.example.json](cases.example.json)）を読み、一致率・中央値・AUC・不一致の一覧を出力します。Python の標準ライブラリだけで動作します。

```bash
GEMINI_API_KEY=... python3 calibrate.py --repo /path/to/repo --cases cases.json
# or: --provider jev        (TYPESAFE_API_KEY)
# or: --provider strands --endpoint http://localhost:8000/decide
```

ケースを追加したときや判定モデルを変更したときに再実行してください（定期実行や CI への組み込みは不要です）。人手による確認の記録規則、抽出方法、指標の定義、オフライン回帰テストは [doc/calibration.ja.md](doc/calibration.ja.md) にまとめています。

## 任意の詳細手順

通常の簡易手順に加えて、必要に応じて次の拡張手順を使えます。

| 手順 | 使う場面 | 詳細 |
| --- | --- | --- |
| **独立レビュー** | 採点前に、仕様の分解自体を独立した 3 経路（A / B / C）で点検したいとき | [doc/independent-review.ja.md](doc/independent-review.ja.md) |
| **仕様変異テスト** | 仕様への小さな変更を既存テストが識別できるか確かめたいとき | [doc/specification-mutations.ja.md](doc/specification-mutations.ja.md) |
| **相互作用レビュー** | 複数条件の前提・排他・優先・順序・状態共有を点検したいとき | [doc/interaction-review.ja.md](doc/interaction-review.ja.md) |

## 事例レポート

- [校正結果の比較](reports/calibration/README.md)（[英語版](reports/calibration/README.en.md)） — Orchestune と nai-tagdeck から各 3 件を選び、Decision 1 で採点した結果
- [Orchestune の仕様変異テスト](reports/orchestune-spec-mutation.md)（[英語版](reports/orchestune-spec-mutation.en.md)） — 3 件の Issue に対する 6 変異と再現用テスト
- [nai-tagdeck の事例](reports/calibration/nai-tagdeck/README.md)（[英語版](reports/calibration/nai-tagdeck/README.en.md)） — 6 変異と校正スコア、Vitest 実行結果の対応付け
- [Quint による相互作用の検討](poc/quint/README.md) — 相互作用レビューのシナリオ `D1` の再現例

## 限界

- スコアは仕様とテストの近さの目安です。検証の十分性は保証できず、精度は仕様の分解と対応付けの質に左右されます。
- 過去の Issue に基づくケースには選択バイアスがあります。校正には使えますが、現行仕様での検出率を直接測ることはできません。
- 仕様だけからテストを再設計すると、要件の曖昧さを発見できます。既存テストが十分かどうかは別途確認が必要です。
