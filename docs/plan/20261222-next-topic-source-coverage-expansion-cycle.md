# 2026-12-22 plan — 次期 topic × source coverage expansion cycle

**状態:** 計画・計画基盤実装・未実施だった CBX Google Trends 5年 2 cell の
live 収集まで実施（2026-12-22）。本ファイルは GitHub issue
[routeflags/japan-cannabinoid-trends#53](https://github.com/routeflags/japan-cannabinoid-trends/issues/53)
の計画を、確認済みの実データと機械可読診断に基づいて記録する。**公開・リリースの許可ではない。**
**対象 study:** `datasets/cannabinoid-raw-collection/`
**関連成果物:**
- `datasets/cannabinoid-raw-collection/metadata/topic-platform-coverage-matrix.json`
- `datasets/cannabinoid-raw-collection/metadata/plans/coverage-expansion-cycle-20261222.json`
- `docs/specs/topic-platform-coverage.md`

## 1. 確認した基準値

コミット済み coverage matrix（`as_of_date=2026-12-22`）を実ファイルから集計した。

| 項目 | 値 |
|---|---:|
| query-level cells | 259 |
| `covered` | 127 |
| `partial` | 2 |
| `reconciliation_required` | 19 |
| `reinvestigation_needed` | 53 |
| `unperformed` | 58 |
| gap / reconciliation cells 合計 | 130 |

内訳（実データで確認）:

- `reconciliation_required` 19:
  - Google Trends 12ヶ月 10 cell = raw-only legacy 8 topic + CBX disambiguation
    query 2 cell
  - Google Trends 5年 HTTP 429 2 cell
  - X source-side record 7 cell
- `reinvestigation_needed` 53: Google Trends 12ヶ月 `NO_DATA` 32、Google Trends
  5年 `NO_DATA` 14、YouTube `NO_VIDEOS` 7
- `unperformed` 58: X query 58 cell（56 topic）
- CBX の `cbx-cannabinoid-ja` / `cbx-cannabis-ja` Google Trends 5年 2 cell は
  2026-12-22 の live 収集・採用で `covered` になった
- Google Trends 12ヶ月は 23/63 topic が catalog-adopted、別の 8 topic は
  raw-only legacy のみ（要照合）。31/63 は系列記録のある topic 数であり、31 件が
  adopted という意味ではない。

## 2. 今回の実装範囲

実装したもの:

1. **全 gap / reconciliation cell の disposition 記録**
   `coverage-expansion-cycle-v1` schema、決定的 builder
   (`validation.coverage_expansion`)、CLI
   (`build-coverage-expansion-cycle`)、コミット済み JSON（130 行）。
2. **source design 駆動の coverage 軸**
   `metadata/query-design.json` の `coverage_source_designs` から cell grid と
   `source_design_refs` を導出するように builder を変更。topic は active query
   registry から、platform 軸は宣言から導出され、63 topic・4 属性は上限ではない。
3. **テスト**
   全 130 cell の網羅、未解決の保持、`observed_zero` への変換禁止、
   query-level・source-native units・evidence refs の維持、payload 非参照、
   決定的再生成、新 topic・新 source design の追加（63/4 を超える拡張）を検証。
4. **仕様・計画文書**
   `docs/specs/topic-platform-coverage.md` と本ファイル。
5. **未実施だった Google Trends 5年 2 cell の live 収集**
   `gt-5y-cbx-cannabinoid-ja-20261222` / `gt-5y-cbx-cannabis-ja-20261222` の
   2 plan と窓 `2021-12-19_2026-12-20` を登録し、gate-plan 通過後に
   `collection.core.cli collect --live` で収集・採用した。両 run は
   `cannabinoid-raw-collection/data/raw/google_trends/` に `git_tracked` で保持し、
   catalog、matrix、coverage-expansion cycle plan を再生成済み。

実装しなかったもの（Out of scope / 未実施）:

- CBX Google Trends 5年 2 cell 以外の live 収集（X 58 cell、未解決 cell の再試行）
- 有料コレクションの実行、課金を伴う操作
- 収集結果の公開・release slice の拡張・既存 DOI 付き release の変更
- immutable raw の変更・削除
- `NO_DATA` / `NO_VIDEOS` / HTTP 429 を契機とする自動リトライ
- 別 issue の task-management remediation backlog の取り込み
- X 58 cell の source-specific run plan 作成・実行（下記 §4）

## 3. Disposition 一覧（130 cell）

各行は元の `matrix_progress_state` を保持し、`resolution=unresolved` のまま記録する。
どの disposition も adopted coverage へ昇格させない。raw payload・result・
timeseries は開かず、matrix の evidence ref のみを保持する。

| matrix_progress_state | disposition | 件数 | planning_state | 主な次アクション |
|---|---|---:|---|---|
| `reconciliation_required` | `candidate_evidence_unresolved` | 10 | `review_required` | 通常の adoption workflow で lineage / design を照合 |
| `reconciliation_required` | `source_record_unverified` | 7 | `review_required` | machine-readable run / provenance を確立して review |
| `reconciliation_required` | `request_failure_unresolved` | 2 | `review_required` | query / window を review し successor attempt を判断 |
| `reinvestigation_needed` | `no_result_review_required` | 53 | `review_required` | query / window / attempt history を review |
| `unperformed` | `unperformed_in_scope` | 58 | `unplanned` | 方針確認後に source-specific plan を作成 |

保持した source outcome（変換なし）: `NO_DATA` 46、`NO_VIDEOS` 7、`HTTP_429` 2、
`unknown` 17（raw-only legacy 10 と source-side record 7）。`observed_zero` は
0 件で、`NO_DATA` / `NO_VIDEOS` / `HTTP_429` / 未実施から生成しない。

- raw-only legacy 10 cell は `adoption_state=raw_only_legacy`、
  `study_relation=cross_study_candidate` のまま未解決。README / methodology の
  チェックマークだけでは採用しない。
- X source-side record 7 cell は `adoption_state=source_recorded_unverified`、
  `run_id=null` のまま未解決。
- HTTP 429 2 cell は `request_failure_unresolved`。0 観測でも欠測でもなく、
  自動リトライを許可しない。
- `NO_DATA` 46・`NO_VIDEOS` 7 は元の outcome を保持したまま
  `no_result_review_required`。
- `unperformed` 58 cell（X のみ）は attempt なしのまま `unplanned`。

## 4. Triage と実行 cohort の扱い

- `review_required` 72 cell（reconciliation 19 + reinvestigation 53）は、
  収集計画より先に既存証拠の review が必要。429 や `NO_DATA` は retry を自動許可
  しない。
- `unplanned` 58 cell（X 58）は、source-specific plan と
  access / retention / source-policy の確認が済むまで計画未作成として明示した。
  X は 56 topic 分を共通 design で扱うが、別 study の X run を自動割当てしない。
- 今回の live 収集は、未実施だった CBX Google Trends 5年 2 query のみ。
  窓 `2021-12-19_2026-12-20` の plan を作成し、gate-plan 通過後に実行した。
  X 58 cell の run plan は作成していない。各 cell の `reason_code` と
  `next_action` で未計画の理由と次の確認事項を残す。

## 5. 63 topic・4 属性を上限にしない拡張

- topic 集合は active な query registry から導出される。新しい evidence-supported
  topic を taxonomy / query registry / study 文書へ登録すれば、既存の全 active
  source design の cell が追加される。
- platform 軸は `query-design.json` の `coverage_source_designs` 宣言から導出する。
  新しい shared source design を active で宣言すると、その attribute の cell が
  builder 変更なしに追加される。
- 新しい source の証拠取り込み自体は source-specific adapter が必要であり、
  grid への追加は採用済み coverage を意味しない（attempt がなければ
  `unperformed`）。
- 拡張テスト
  (`tests/validation/test_topic_coverage_builder.py::test_new_topic_and_shared_source_design_extend_the_matrix`)
  で、64 topic 目と追加 source design が 259 → 329 cell に拡張されることを固定した。
- evidence-first の topic / form inventory は
  `.agents/skills/study-compound-extension/SKILL.md` に従う。既存の
  `docs/provenance/compound-taxonomy.md` 記録では、直近レビュー範囲に未登録の
  候補行は残っていない。新しい候補は証拠に基づき、検索語の範囲と化学的同一性の
  確度を分けて登録する。

## 6. Matrix の不変条件（維持）

- 259 cell の query-level snapshot は builder と byte 単位で一致し、テストで固定する。
  multi-query topic（CBX general 3 query、THCNM liquid 2 query）を 1 cell に
  潰さない。
- source-native units（`weekly-relative-index`、`videos`）、evidence refs、
  `observation_unit`、`retention_state` を保持する。
- raw payload / result / timeseries は参照・取り込みしない。
- matrix も cycle plan も決定的に再生成でき、比較テストで固定する。

## 7. 収集前の制約

- 各 source の保持方針は既存規約に従う（Google Trends は `git_tracked`、
  YouTube は `git_untracked`、X は `not_repository_retained` 等）。
- privacy / rights / access / retention / source-policy の確認、および必要な
  gate を満たす前に収集しない。X の追加 56 topic は本 study の X run として計画し、
  別 study の run を流用しない。
- 課金・アクセス制限・法的制約を伴う source は、その条件を確認してから実施する。
- 公開・release は別 gate であり、本計画は公開を意味しない。
- 費用・金額は tracked artifact に記録しない。

## 8. 残課題（後続 cycle 作業）

- 19 reconciliation cell の実際の照合・adoption 判断
- X 58 cell の source-specific run plan 作成（収集は別途許可・gate 後）
- `NO_DATA` / `NO_VIDEOS` の query / window review
- 新しい evidence-supported topic / source design の追加（証拠が揃った時点）
- 公開 gate（本 issue の範囲外）
