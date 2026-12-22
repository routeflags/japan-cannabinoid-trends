# Task Status Index (Local SQLite) — 運用仕様

**状態:** 実装済み（ローカル作業索引）。設計経緯は
`docs/plan/20261016-task-management-sqlite-design.md` に記録する。本ファイルが
現在の仕様・境界・未決事項の正本であり、設計案と異なる場合は本仕様を優先する。

## 1. 目的と非目的

### 目的

- 後続エージェントがタスクの状態、必須条件セット、claim、監査履歴を
  ローカルで安全に扱えるようにする。
- Task / issue / plan / evaluation / validation / summary の本文は
  Markdown を正本とし、SQLite は path・ref・status・timestamp・短い enum・
  hash だけを持つ索引にする。
- Required Condition Set の gate を「対象 kind の required refs 全件が
  `pass` または owner 承認つき `waived`」で評価し、「1 件でも pass」を
  十分条件にしない。
- fail / quarantine 後の後続作業を新規 task + `supersedes` / `superseded-by`
  として記録し、同じ task の履歴を巻き戻さない。

### 非目的

- publication / release の実行、GitHub release / Zenodo upload / DOI 発行。
- raw / interim / processed / publication データの編集・再生成・正規化。
- issue 本文、task 本文、長文説明、研究内容、payload、秘密情報の保存。
- 契約条件・検収条件・検証項目・保管条件の意味の決定・上書き。
- `docs/issues/`、milestones、公開判断記録、`.staging/`、`.quarantine/`、
  `data/raw/`、`docs/audits/` の自動書換えまたは代替。
- グローバルな研究進捗・source/compound coverage matrix・公開状態の主張。

## 2. ムーンショットと source matrix との関係

プロジェクトのムーンショットは、現行の研究辞書に登録されたカンナビノイド
話題と各 study が宣言する source を対象にした、再現可能で国内のトレンド
証拠を versioned release として公開することである（`AGENTS.md`、
`README.md`）。本タスク索引はその**ローカル作業管理**を助ける補助層であり、
研究データ・source matrix・study registry・release の source of truth では
ない。

- study / contract / issue への参照は `study_ref` / `contract_ref` /
  `task_doc_path` / `task_document_refs` の path・ID・checksum のみ。
- `status` レポートは「この worktree のローカル task index の状態」だけを
  返し、`scope_note` でグローバルな source/compound coverage や公開状態を
  主張しないことを明示する。グローバルな進捗が必要なら、権威ある
  per-source 記録・registry・study 文書を読む。
- issue / milestone / publication decision は自動同期しない。参照は明示的な
  path / ID で行い、変更は既存の人間向け運用が行う。

## 3. 置き場所と Git

推奨ローカル配置（既定）:

```text
.agents/task-manager/task-manager.db
.agents/task-manager/task-manager.db-wal
.agents/task-manager/task-manager.db-shm
.agents/task-manager/tasks/*.md
.agents/task-manager/issues/*.md
```

- `.gitignore` の `/.agents/*`（`.agents/skills/` を除く）と `*.db` /
  `*.db-wal` / `*.db-shm` により、これらは Git 管理外である。DB・WAL・
  ローカル本文を commit しない。
- DB ファイルは worktree / clone ごとにローカルである。claim / lock は同一
  DB ファイル内でのみ有効であり、別 worktree / 別 clone / 別マシン間の
  相互排除にはならない。
- 既存 `docs/issues/` の status を facade / CLI / audit は書き換えない。
  `audit-issues` の責務は従来どおり。
- 既存の G4 storage inventory（`docs/audits/g4-storage-inventory.json`）や
  G6 git tracking 監査を本 DB は代替しない。

## 4. スキーマと責務分離

### 4.1 Cerberus スキーマ（構造検証のみ）

`src/validation/schemas/task_management.py` で定義し、
`src/validation/schema_registry.py` に登録する（契約バージョン 1.0.0）。
すべて `src/validation/core.py` 経由で検証する。

| Schema ID | レコード |
|---|---|
| `task-record-v1` | `tasks` 行 |
| `task-document-ref-v1` | `task_document_refs` 行 |
| `task-required-ref-v1` | `task_required_refs` 行 |
| `task-event-v1` | `task_events` 行 |
| `task-link-v1` | `task_links` 行 |
| `task-claim-v1` | `agent_claims` 行 |
| `task-artifact-v1` | `task_artifacts` 行 |
| `task-evaluation-v1` | `task_evaluations` 行 |
| `task-storage-target-v1` | `task_storage_targets` 行 |
| `task-inventory-record-v1` | `task_inventory_records` 行 |
| `task-validation-v1` | `task_validations` 行 |
| `task-deliverable-v1` | `task_deliverables` 行 |

Cerberus は必須項目・型・列挙値・path/ref/hash の構文・余分なフィールドを
検証するだけである。

### 4.2 意味・状態遷移検証（Cerberus の外）

- `src/task_management/domain.py`: 終端状態、Required Condition Set gate
  （全件 pass/waived、kind ごとの非空）、waiver 完全性、claim 有効性、
  operation-owned 遷移の規則。
- `src/task_management/facade.py`: transaction、許可遷移表、event 記録、
  required refs cache 同期、claim、fail / quarantine / replan の実装。
- `src/task_management/audit.py`: read-only 監査。DB を自動修復しない。
- `src/task_management/records.py`: 構造検証呼び出しと入力安全ガード
  （secret らしき値・本文・制御文字・長すぎる値の拒否）。

契約台帳上は owner `task_management` / group `TM` を暫定登録している。
これは実装のためのメタデータであり、bounded context の最終判断は owner
確認待ちである（§10）。

## 5. 状態機械と操作

状態: `open`, `in_progress`, `accepted`, `shipping_ready`, `shipped`,
`inventoried`, `validating`, `validated`, `deliverable_ready`, `closed`,
`failed`, `quarantined`。`closed` / `failed` / `quarantined` は原則終端。

通常経路:

```text
create -> open
plan -> open（計画書・required refs を記録）
claim -> open（active claim を記録）
start -> in_progress
record_artifact / record_evaluation -> in_progress
record_evaluation (all acceptance refs pass/waived) -> accepted
resolve_storage_target -> (accepted/shipping_ready)
prepare_shipping (acceptance+storage refs all pass/waived) -> shipping_ready
record_inventory + mark_shipped -> shipped -> inventoried
record_validation (validation+storage refs all pass/waived) -> validating -> validated
mark_deliverable -> deliverable_ready
close --outcome deliverable -> closed
```

- `open` は task 作成後、作業開始前の状態を表す。提案・計画登録・担当者の割当てを
  別 status にしない。計画書と必須条件は document refs / required refs、担当は
  `agent_claims` の active claim として記録する。
- `record_artifact` と `record_evaluation` は `in_progress` のまま記録する。
  Acceptance gate を満たした時点で `accepted` へ進め、評価待ち専用 status は設けない。
- `record_evaluation` / `record_waiver` は `in_progress` で受付け、acceptance gate が
  満たされた時点で `accepted` へ進める。
- `mark_shipped` は inventory（location + sha256）が揃っていることを要求し、
  `shipped` の後に `inventoried` まで進める（両遷移を event に残す）。
- `record_validation` は `inventoried` から `validating` へ進め、gate が
  満たされた時点で `validated` へ進める。
- `close --outcome non_deliverable` は任意の非終端状態から `closed` へ
  進めるが、`non_deliverable_reason_ref` 必須で、deliverable 化済みの
  task は拒否する。
- `fail` / `quarantine` は任意の非終端状態から可能（`reason_ref` 必須）。
  `quarantined` は、task対象に privacy / redistribution / provenance / storage 上の
  疑義が生じたとき、通常の失敗とは分けて後続処理を止める状態である。出荷・検証完了・
  納品物化・リリース候補化を拒否する。これは収集 run の `.quarantine/` 保存先や
  run disposition を表す状態ではない。
- `replan` は `failed` / `quarantined` の task からのみ、新しい task
  （`open`）を作り、`task_links` に `supersedes`（新→旧）と
  `superseded-by`（旧→新）を owner 承認の `reason_ref` つきで記録する。
  旧 task の status は変えない。
- `update_status` は汎用遷移だが、`shipped` / `deliverable_ready` /
  `closed` への遷移は専用操作（`mark_shipped` / `mark_deliverable` /
  `close`）を要求し、直接指定を拒否する。
- `task_events` は append-only。status を変える event は
  `event_type='status_changed'` のみで、その他は注釈 event（`to_status` は
  NULL）。修正は新しい event（`correction` 等）の追加で行う。

## 6. Required Condition Set と waiver

- `task_required_refs.kind` は `acceptance` / `validation` / `storage`。
- 行は `ref` / `source_doc_path` / `source_doc_sha256` の参照だけを持ち、
  条件本文を持たない。
- 結果の語彙は `pending`, `pass`, `fail`, `unknown`, `partial`,
  `collection_failed`, `observed_zero`, `missing`, `waived`。
- gate は対象 kind に少なくとも 1 件の required ref が必要で、そのすべてが
  `pass` または完全な `waived`（owner・理由 ref・時刻）であること。
  `unknown` / `missing` / `partial` / `failed` / `collection_failed` /
  `observed_zero` は pass とみなさない。
- `record_waiver` が正規の waiver 経路で、owner・reason_ref が必須、
  `waived_at` は省略時 `now`。評価結果 `waived` だけでは gate を通過させない。
- `record_evaluation` / `resolve_storage_target` / `record_validation` は
  result 行の INSERT と `task_required_refs.status` の同期を同一 transaction
  で行う。`waived` の既存記録は上書きしない。

## 7. Claim

- `claim(task_id, agent_id, ttl_minutes)` は正の TTL を必須とする（標準値の
  既定は設けない）。期限内の active claim があれば拒否する。
- 期限切れの active claim は `claim()` が自動 release（`released_at=now` +
  `claim_released` event）してから新しい claim を作る。
- `release_claim` は status を変えない。実行できるのは claim 保持者または
  owner actor（既定 `owner`、`TaskManager(owner_actors=...)` で設定可能）。
- `start` は期限内 active claim の保持者だけが実行できる。
- 同一 DB 内の調停のみ。WAL、`busy_timeout=5000`、短い transaction、
  partial unique index を使う。

## 8. 使い方

### Python facade

```python
from task_management import TaskManager

tm = TaskManager()  # .agents/task-manager/task-manager.db（既定・ ignored）
task = tm.create(
    ".agents/task-manager/tasks/task_20261016_0001.md",
    "contract-ledger:demo",
    "AGENT",
    study_ref="datasets/demo",
)
tm.plan(task, "AGENT", "docs/plan.md", [
    {"kind": "acceptance", "ref": "C:1", "source_doc_path": "docs/contract.md"},
    {"kind": "storage", "ref": "S:1", "source_doc_path": "docs/contract.md"},
    {"kind": "validation", "ref": "V:1", "source_doc_path": "docs/contract.md"},
])
tm.claim(task, "AGENT", 60)
tm.start(task, "AGENT")
tm.record_artifact(task, "AGENT", "datasets/demo/data/processed/out.csv",
                   "artifact", "processed", "public_candidate")
tm.record_evaluation(task, "AGENT", "datasets/demo/data/processed/out.csv",
                     "C:1", "pass", "AGENT", "docs/evidence/e1.md")
report = tm.status()
audit = tm.audit()
```

`task_id` は task 文書 path の stem から決定的に導出する
（例: `.agents/task-manager/tasks/task_20261016_0001.md` →
`task_20261016_0001`）。

### CLI

```bash
python -m task_management.cli init --db .agents/task-manager/task-manager.db
python -m task_management.cli create --task-doc .agents/task-manager/tasks/task_001.md \
  --contract-ref contract-ledger:demo --study-ref datasets/demo --created-by AGENT
python -m task_management.cli plan TASK --plan-ref docs/plan.md \
  --required-ref acceptance:C:1 --required-ref storage:S:1 --required-ref validation:V:1
python -m task_management.cli status --format json
python -m task_management.cli audit
```

CLI は facade の薄い wrapper であり、遷移規則を二重実装しない。
主なコマンド: `create`, `plan`, `record-required-ref`, `record-waiver`,
`claim`, `release-claim`, `start`, `record-artifact`, `record-evaluation`,
`resolve-storage-target`, `prepare-shipping`, `record-inventory`,
`mark-shipped`, `record-validation`, `mark-deliverable`, `close`, `fail`,
`quarantine`, `replan`, `update-status`, `audit`, `status`, `show`。

- 既定 DB は `.agents/task-manager/task-manager.db`。
- `audit` は findings があれば exit 1、警告のみなら exit 0。入力・状態
  拒否は exit 2。`status` / `show` / `audit --format json` は機械可読 JSON を
  出力する。
- `init` は冪等な migration 適用と checksum 検証のみを行い、破損 DB を
  自動修復しない。
- `make task-init` / `make task-status` / `make task-audit` でも呼べる
  （Makefile 経由の運用）。

## 9. 監査（read-only）

`audit` は以下を検出し、DB を変更しない。

- `current_status` と最後の `status_changed` event の不一致
- active claim の重複（partial unique index が壊れた場合）
- accepted 以降で pass acceptance evaluation / 完全 waiver がない
- shipping_ready 以降で未解決の storage target
- validated 以降で inventory 不在
- deliverable が pass でない validation に紐づく
- kind ごとの required refs 未達・未登録、waiver 不備
- quarantine 後に出荷・検証・納品物化記録が進んだ疑い
- `supersedes` の対象が failed/quarantined でない
- required refs cache と結果テーブル（evaluation / validation / storage）
  の不整合
- 絶対 path / 改行を含む path・ref、512 文字超の疑わしい ref
- content 保存フラグの違反（DDL でも 0 固定）

期限切れの未 release claim は**警告**として報告し、finding にはしない。

## 10. 入力安全と禁止事項

- facade / CLI は本文文字列・payload・mapping を引数に取らない。
  すべての入力は path / ref / 短い ID / enum / hash / timestamp。
- 512 文字超、制御文字・改行を含む値、secret らしき値（private key /
  Bearer / GitHub / API key / credential 代入 / URL 認証情報など）は拒否し、
  エラーメッセージに値を echo しない。
- `content_stored_in_db` は DDL の CHECK で 0 固定。
- `data_layer='raw'` の artifact は参照として記録できるが、facade は raw を
  編集・置換・採用判定しない。
- ネットワーク呼び出し、collection、release、push、commit を行う経路を持たない。

## 11. テストと検証

- `tests/task_management/`: migration / schema / lifecycle / gates /
  claims / safety / audit / CLI tests。
- `tests/validation/test_task_management_schemas.py`: 登録スキーマの構造検証と
  構造/意味の分離。
- `docs/audits/contract-ledger.json` は再生成し、`test_contract_ledger.py` と
  `test_audit_report_freshness.py` で追跡する。

## 12. 未決事項・limitations

以下は実装で安全な既定を使っているが、owner の最終判断が残る。

1. **条件 ID の正規体系**: `condition_ref` / `validation_item_ref` /
   `storage_condition_ref` は opaque ref として扱う。正規 ID 体系は Contract
   側の判断待ち。
2. **Claim TTL 標準値**: 既定値は設けず呼び出しごとに正の TTL を必須にした。
   標準 TTL と、期限内 claim を強制解除できる owner の名簿/認証は未確定
   （既定は `owner` という actor 文字列）。
3. **issue / milestone の同期**: 自動書換えせず明示参照のみ。issue から task を
   自動生成するかは未決。
4. **deliverable_ready 後の release candidate 連携**: `release_candidate_ref`
   / `release_ref` は外部参照に留め、どの gate 契約で扱うかは未決。
5. **required refs cache と結果の正本関係**: plan の実装指示に従い結果テーブル
   （evaluations / validations / storage_targets）を正本、
   `task_required_refs.status` を同期 cache として扱う。最終的な正本関係の
   owner 確定は残る。
6. **SQLite 同時実行**: WAL / busy_timeout / short transaction のみ。
   同時実行上限と retry 方針は未決。claim は同一 DB ファイル内のみ有効。
7. **Storage target / inventory の粒度**: 1 task に複数 artifact / target /
   inventory を持てる。artifact 単位 task に分割する閾値は未決。
8. **bounded context / 台帳 owner**: `task_management` / group `TM` は暫定。
   既存コンテキストへ分類し直す場合は `contract_ledger.SCHEMA_SCOPE` と台帳を
   更新する。
9. **複数 replan**: 同じ failed / quarantined task から複数の後続 task を
   作ることを facade は禁止していない（各後続は一意 doc path）。必要なら
   owner が制限を追加する。
10. **`task_deliverables.status`**: `mark_deliverable` は `candidate` を記録
    する。`ready` / `rejected` は release / publication gate 側の判断用に
    残し、本層では変更しない。
