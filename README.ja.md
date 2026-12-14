# Blind-Match Audit（盲検照合監査）

[English](README.md)

仕様に書かれた振る舞いをテストが実際に検証しているかを要件の側から確かめ、あわせて仕様に書かれていない振る舞いも洗い出す手法です。

## なぜ必要か・何がわかるか

AI 駆動開発（AI による TDD を含む）が進むと、人間が実装コードやテストコードを隅々まで読む機会は減り、テストが正しさを担保する最後の砦になります。しかし、同じ AI が同じ要件解釈で実装とテストの両方を書くと、**解釈がずれたまま実装とテストが一致して通ってしまう**（**誤解の相関**）リスクがあります。

従来のテスト評価手法とは測っている軸が異なります。

| 手法 | 測っているもの | 捉えにくいもの |
| --- | --- | --- |
| **コードカバレッジ** | コードが実行されたか | 振る舞いが本当に検査（assert）されたか |
| **ミューテーションテスト** | 実装済みコードとテストの結合の強さ（深さ） | 仕様に対する検証漏れ、仕様書に書かれていない機能 |
| **Blind-Match Audit** | 仕様とテスト検査の一致（広さ） | 仕様に表れない行レベルの条件反転など |

ミューテーションテストも本手法も仕様自体の誤りは検出できませんが、併用すれば「深さ」と「広さ」という独立した二つの観点からテストを評価できます。

### 導入すると得られる効果

- **要件単位でテスト漏れを名指しできる**: 仕様のどの条件に「準備と結果検査の組」が欠けているかを特定できます（複数条件の片方抜け、別経路の抜けなど）。
- **仕様書の死角（書かれていない機能）が見つかる**: テストから仕様へ逆引きする（B リスト）ことで、実装とテストには存在するのに仕様書に書かれていない振る舞いを検出でき、要件文書の監査としても機能します。
- **曖昧な仕様を早期に発見できる**: コードを見ずに仕様だけからテストを再設計する（盲検再生成）ことで、解釈が分かれる曖昧な要件が表面化します。
- **低コストな段階監査ができる**: まず安価な判定モデル（入力 100 万トークンあたり約 $0.10、60 条件の監査で数セント規模）で全件を振り分け、要確認の条件だけに人手確認や再設計を集中できます。

背景と設計の詳しい解説は Zenn 記事「[コードを読まなくなる時代の、テスト評価の設計](https://zenn.dev/saltmu/articles/76bebb4885e0b9)」にまとめています。

## 監査の進め方

```mermaid
flowchart LR
  Spec["仕様書"] --> Atomize["1. 仕様を分解（単一条件の Atom）"]
  Atomize --> Score["2. 判定モデルで採点"]
  Tests["テスト群"] --> Score
  Score --> High["0.9 以上: 後で根拠を確認"]
  Score --> Mid["0.4 以上 0.9 未満: 3. 人手で確認"]
  Score --> Low["0.4 未満: 3. 精査・4. 盲検再生成"]
  Tests --> Rev["5. テストから逆引き（B リスト）"]
  High --> Rev
  Mid --> Report["監査レポート（漏れ候補・曖昧さ・B リスト）"]
  Low --> Report
  Rev --> Report
```

1. **仕様を分解する。** 観測できる振る舞いを、1 つずつ成否を確かめられる単一条件の文（**Atom**）に分けます。テストの検査内容を見る前に Atom 一覧を確定します。
2. **判定モデルで採点する。** Gemini Decision 1 に各 Atom について「この振る舞いを検証するテストはあるか。入力の準備と結果の検査の両方を必須とする」と尋ね、肯定の確率を次の 3 帯で読みます。
   - `0.4 未満`: 未検証の可能性が高い（要確認・盲検再生成の候補）
   - `0.4 以上 0.9 未満`: 判断が分かれる（準備と検査を人手で確認）
   - `0.9 以上`: 検証済みの可能性が高い（後で根拠を確認し逆引きも実施）
3. **各 Atom の[根拠行を照合する](doc/evidence.ja.md)。** 点数は確認順にのみ使い、同じ実行経路の前提・操作・結果検査を引用します。モックの多用、表形式のテスト、間接的な準備処理など、モデルが読み取りにくい書き方でもスコアは下がるため、低スコアだけで即座に漏れとは決めません。
4. **仕様だけからテストを再設計する（盲検再生成）。** コードも既存テストも見ていない独立したセッションに、要確認の条件について仕様だけからテストを提案させます。既存の解釈に引きずられないことで「誤解の相関」を断ち切り、提案の食い違いから仕様の曖昧さも見つけます。
5. **テストから仕様へ逆引きする。** テストが検証している振る舞いのうち、対応する Atom がなく仕様にも記載がないものを **B リスト** にまとめます。

詳しい手順、プロンプト、判定基準は、AI エージェントがスキルとして実行できる [SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md) にあります。既定は報告のみ（report-only）で、明示的な承認なしにテストの改変、CI の変更、Issue 起票は行いません。

## 前提条件とインストール

### 前提条件

- **AI エージェント**: Claude Code または Codex（スキル実行用）
- **判定モデルへのアクセス**（採点時に必要。インストール自体は不要）:
  - 既定: Gemini Decision 1（環境変数 `GEMINI_API_KEY`、または `custom.gemini-decisions-api` コネクタ）
  - 代替: TypeSafe Jev（`TYPESAFE_API_KEY`）、セルフホストの Strands Decider（`--endpoint`）
- **校正 CLI（任意）**: Python 3（標準ライブラリのみ、Python 3.12 で動作確認済み）と `git`
- **データ取り扱い**: 判定モデルに送信するテストコードは、送信の許可があり機密情報を含まないものに限ってください。

エージェントごとに一つの導入方法を選んでください。どの方法でも同じ[スキル](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md)を使います。

### Claude Code

Claude Code で次のコマンドを一つずつ実行します。

```text
/plugin marketplace add Saltmu/blind-match-audit
/plugin install blind-match-audit@saltmu-audit
/reload-plugins
```

`/help` の Skills 一覧またはスラッシュメニューにスキルが表示されることを確認します。

### Codex

Codex に次のプロンプトを入力し、再起動してスキルを読み込みます。

```text
$skill-installer install https://github.com/Saltmu/blind-match-audit/tree/main/plugins/blind-match-audit/skills/blind-match-audit
```

### 手動インストール

取得したリポジトリから `plugins/blind-match-audit/skills/blind-match-audit` ディレクトリ全体を次のいずれかにコピーします。末尾のディレクトリ名を維持し、配置先の下に `blind-match-audit/SKILL.md` がある状態にしてください。

| エージェント | 個人用 | プロジェクト用 |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Codex | `~/.agents/skills/` | `.agents/skills/` |

以前ルートの `SKILL.md` を手動コピーした場合は、導入方法を切り替える前にそのコピーを更新するか、スキルの検索対象外に移動します。任意で使う校正 CLI はこのリポジトリに残します。

## 使い方と出力イメージ

仕様とテストのパスを指定してエージェントに監査を依頼します。

- **Claude Code**: 仕様（例: `docs/spec.md`）とテスト（例: `tests/`）のパスを伝え、Blind-Match Audit の実行を依頼します。
- **Codex**:
  ```text
  $blind-match-audit docs/spec.md と tests/ を照合し、検証漏れを報告してください。
  ```

### 出力レポートのイメージ

既定ではコードやテストを変更せず、Atom ごとのスコア、精査結果、仕様の曖昧さ、B リストをレポートとして出力します。

```markdown
## 監査サマリー（報告のみ）
- 対象仕様: docs/spec.md @ a1b2c3d（3 Atom）
- 対象テスト: tests/jobs.test.py

### Atom 採点と精査結果（前提 / 操作 / 結果検査の行番号。引用は省略）
| ID | Atom（観測できる振る舞い） | スコア | スコア帯 | 精査後の読み取り |
| --- | --- | ---: | --- | --- |
| A1 | 3 回連続で失敗するとジョブをロックする | 0.96 | 高 | 検証済み（tests/jobs.test.py:12 / 15 / 20） |
| A2 | 2 回連続の失敗ではロックしない | 0.14 | 低 | **検証漏れ候補** — 境界値（2 回）の検査なし |
| A3 | ロック前に成功すると失敗回数をリセットする | 0.58 | 中 | テーブル駆動テストで間接的に検証済み（tests/jobs.test.py:45 / 52 / 60） |

### 盲検再生成で見つかった点（要確認の Atom）
- A2: 独立セッションは `FF -> 未ロック` のテストを提案。対象範囲に対応する検査なし。
- 仕様の曖昧さ: ロック後に成功した場合に解除されるかどうかが仕様に書かれていない。

### 逆引き — B リスト（テストにはあるが仕様にない振る舞い）
- B1: `tests/jobs.test.py:72-80` がロック時の監査ログ出力を検証しているが、`docs/spec.md` に記載がない。
```

## 判定モデルと校正

採点には、Yes/No の確率を返す `noul` / `choice` / `score` 形式の判定モデルを使用できます。既定の Gemini Decision 1、TypeSafe Jev、セルフホストできるオープンソースの Strands Decider に対応しています。スコア帯はモデルごとに校正するため、モデルを切り替えたら再校正してください。

### 校正の実測結果

過去の不具合修正・機能追加の Issue から集めた 38 件、141 Atom を評価しました。修正前のテストを陰性側（未検証の目安）、修正後を陽性側（検証済みの目安）とし、期待するスコア帯は Atom ごとに設定しました。

| 指標 | Decision 1 | Jev |
| --- | --- | --- |
| 前後 AUC | 0.942 | 0.945 |
| 修正前の期待帯との一致率 | 82% (115/141) | 78% (110/141) |
| 修正後の期待帯との一致率 | 87% (122/141) | 89% (126/141) |
| スコア中央値（修正前 / 修正後） | 0.14 / 0.95 | 0.22 / 0.95 |

この結果を得るには、Atom を単一条件に分け、テストとの対応を確認することが重要でした。複数条件をまとめた Atom を使い、対応を確認しなかった場合は AUC が `0.81`、修正後の期待帯との一致率が `38%` でした。

### 校正スクリプトの実行

`calibrate.py` は Git リポジトリとケースファイル（書式は [cases.example.json](cases.example.json)）を読み、一致率・中央値・AUC・不一致の一覧を出力します。Python の標準ライブラリだけで動作します。

```bash
GEMINI_API_KEY=... python3 calibrate.py --repo /path/to/repo --cases cases.json
# or: --provider jev        (TYPESAFE_API_KEY)
# or: --provider strands --endpoint http://localhost:8000/decide
```

ケースを追加したときや判定モデルを変更したときに再実行してください（定期実行や CI への組み込みは不要です）。人手による確認の記録規則、抽出方法、指標の定義、オフライン回帰テストは [doc/calibration.ja.md](doc/calibration.ja.md) にまとめています。

## 任意の詳細手順

通常の 5 ステップに加えて、必要に応じて次の拡張手順を使えます。

| 手順 | 使う場面 | 詳細 |
| --- | --- | --- |
| **独立レビュー** | 採点前に、仕様の分解自体を独立した 3 経路（A / B / C）で点検したいとき | [doc/independent-review.ja.md](doc/independent-review.ja.md) |
| **仕様変異テスト** | 仕様への小さな変更を既存テストが識別できるか確かめたいとき | [doc/specification-mutations.ja.md](doc/specification-mutations.ja.md) |
| **相互作用レビュー** | 複数条件の前提・排他・優先・順序・状態共有を点検したいとき | [doc/interaction-review.ja.md](doc/interaction-review.ja.md) |

## 事例レポート

- [校正結果の比較](reports/calibration/README.md)（[英語版](reports/calibration/README.en.md)） — Orchestune と nai-tagdeck から各 3 件を選び、Decision 1 のスコアと人手ラベルを比較した結果
- [Orchestune の仕様変異テスト](reports/orchestune-spec-mutation.md)（[英語版](reports/orchestune-spec-mutation.en.md)） — 3 件の Issue に対する 6 変異と再現用テスト
- [nai-tagdeck の事例](reports/calibration/nai-tagdeck/README.md)（[英語版](reports/calibration/nai-tagdeck/README.en.md)） — 6 変異と校正スコア、Vitest 実行結果の対応付け
- [Quint による相互作用の検討](poc/quint/README.md) — 相互作用レビューのシナリオ `D1` の再現例

## 限界

- **十分性の証明ではない**: スコアは仕様とテストの近さを示す優先付けの目安です。検証の十分性は保証できず、精度は仕様の分解と対応付けの質に左右されます。
- **校正データの選択バイアス**: 過去の Issue に基づくケースには選択バイアスがあります。スコア帯の校正には使えますが、現行仕様での見逃し率を直接測ることはできません。
- **曖昧さ検出と網羅性の違い**: 仕様だけからの再設計は要件の曖昧さや漏れ候補を見つける手法であり、既存テストが十分であることを単独で保証するものではありません。

## ディレクトリ構成

| パス | 内容 |
| --- | --- |
| `plugins/blind-match-audit/` | Claude Code プラグイン設定と [SKILL.md](plugins/blind-match-audit/skills/blind-match-audit/SKILL.md) |
| `doc/` | 校正規則・任意の拡張手順の詳細ガイド（英語・日本語） |
| `calibrate.py`, `test_calibrate.py`, `cases.example.json` | 校正 CLI、オフライン単体テスト、ケース定義の書式例 |
| `reports/` | 校正結果の比較および仕様変異テストの事例レポート |
| `poc/quint/` | 相互作用レビューの Quint による再現例 |

## ライセンス

[MIT](LICENSE)
