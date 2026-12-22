---
name: research-google-trends
description: |
  研究用の Google Trends 検索スキル。
  キーワード・地域・期間を指定して、Google Trends の検索興味度データを収集する。
---

# Research Google Trends 検索スキル

研究用の Google Trends データ収集スキル。**任意のキーワード・地域・期間** で再利用できるよう抽象化されている。

各研究は `datasets/<study-id>/` 配下にデータを保存し、このスキルは収集と品質チェックのみを担当する。
研究計画書（`docs/plans/` 配下）に定められたパラメータをそのまま入力として使う。

---

## トリガー

- 「Google Trends の研究用データ取って」
- 「<キーワード> の Google Trends 収集」
- 「<study-id> の Google Trends 収集」
- 「Google 検索トレンドデータ取得」
- 「<キーワード> を期間指定で Google Trends 検索」

---

## 前提

- **netloom v0.5.4+**（`netloom google-trends …`。ピン留めした `google-trends-mcp@0.1.1` の5ツールを呼べる）
- Node / `npx`。netloom と repository pipeline は `google-trends-mcp@0.1.1` を npx で起動する。Google Trends API key は不要
- OpenCode の MCP 登録（`opencode.json` の `mcp.google-trends`）は**任意**。netloom と repository pipeline は各自 stdio MCP child を起動する
- MCP サーバーはローカルで起動し、trends.google.com の内部エンドポイントを使用する

---

## ツール一覧（netloom コマンド）

| netloom コマンド | 元 MCP ツール | 説明 | 使用例 |
|---|---|---|---|
| `google-trends interest-over-time` | `interest_over_time` | 検索興味度の推移（0-100） | 過去1年の「CBX リキッド」の推移 |
| `google-trends compare-terms` | `compare_terms` | 2-5キーワードの比較 | 「CBX リキッド」vs「CBD リキッド」 |
| `google-trends related-queries` | `related_queries` | 関連クエリ（top / rising） | 「CBX」の関連検索 |
| `google-trends trending-now` | `trending_now` | 本日のトレンド検索（geo のみ） | 日本のトレンド |
| `google-trends interest-by-region` | `interest_by_region` | 地域別の興味度（provider 上位 30 件） | 日本の都道府県別 |

- 各 **1 コマンド = 1 MCP 往復**。`--format` は `json`（既定）/ `text` / `verbatim`。**`csv` は無い**（exit 2）
- **バケット粒度は timeframe で違う**: `today 1-m` / `today 3-m` は日次、`today 12-m` / `today 5-y` は週次・日曜起点（実測は netloom skill の GT 節）
- 空の答え（関連クエリ 0 件など）は空配列で **exit 0**（失敗ではない）

---

## 入力パラメータ

| パラメータ | 型 | 必須 | デフォルト | 説明 |
|-----------|-----|------|-----------|------|
| `keyword` | string | ✅ | — | 検索キーワード（研究対象に応じて指定） |
| `study_id` | string | ✅ | — | 研究ID。保存先 `datasets/<study-id>/data/raw/google_trends/` に決定 |
| `geo` | string | — | `JP` | 地域コード（JP=日本, US=米国, ""=全世界） |
| `timeframe` | string | — | `today 12-m` | 期間（`today 1-m`, `today 3-m`, `today 12-m`, `today 5-y`） |
| `comparison_keywords` | array | — | なし | 比較用キーワード（最大4つ、合計5つ） |
| `output_dir` | string | — | `datasets/<study-id>/data/raw/google_trends/` | 保存先 |

> キーワード・期間は研究ごとに異なるため固定しない。研究計画書で定めた値をそのまま使う。

---

## 実行方法

### 方法A — netloom（推奨）

```bash
# 興味度の推移（1語）
netloom google-trends interest-over-time --keyword "CBX リキッド" --geo JP --timeframe "today 12-m" \
  --format json --out /tmp/records.json

# 比較（2-5語）
netloom google-trends compare-terms --terms "CBX リキッド,CBD リキッド" --geo JP --timeframe "today 12-m"

# 関連クエリ（top / rising）
netloom google-trends related-queries --term "CBX" --geo JP --timeframe "today 12-m"

# 本日のトレンド（geo だけ。term / timeframe は取らない）
netloom google-trends trending-now --geo JP

# 地域別（provider 上位 30 件）
netloom google-trends interest-by-region --term "CBX" --geo JP --timeframe "today 12-m"
```

- 往復は cassette に残る（`.cassettes/` のみ・コミットしない）。`--replay` でオフライン再現できる
- `--out FILE` で応答を保存できる（省略時は stdout）

### 方法B — repository pipeline で adopted raw run を作る

研究 raw は登録済み `collection-plan-v1` から生成する。手動で `data/raw/` に書き込まない。

```bash
make gate-plan PLAN=metadata/plans/<plan>.json
make collect ARGS="--live --plan metadata/plans/<plan>.json"
```

`make collect --live` の repository CLI は `start_live_session` を呼び、`npx -y google-trends-mcp@0.1.1` を stdio child として起動して adapter に接続する。OpenCode / Delta の MCP server 登録や、事前起動した server は不要。Node / `npx` と repository の `.venv` が必要で、collector に Google Trends API key は要求されない。

`make gate-plan` は plan / registry gate であり、実行時 G3 window compile の代わりではない。`collect --live` は実行時刻で G3 を再検証し、窓が一致しなければ request 前に停止する。`--now` は deterministic replay 用であり、live collection の backdate に使わない。成功 run は pipeline が metadata / manifest とともに raw に書き、failure / `NO_DATA` は quarantine に分ける。

### 方法C — netloom の探索的応答

方法Aの netloom 応答は **repository adapter が採用する MCP verbatim 形状とは異なる独自 envelope**（`{source, tool, geo, timeframe, terms:[…]}`）。`--out` は一時的な探索出力に使い、`datasets/**/data/raw/` に直接保存したり、手書きで run metadata を付けたりしない。repository raw として必要なときは、登録済み plan を用いて方法Bで収集する。

---

## データ品質チェック

- Repository collection は `make collect --live --plan <plan.json>` が G3 compile、adapter validation、L1 adoption/quarantine を実行する。出力状態は `adopted` / `NO_DATA` / failure として区別し、failure を0観測に変換しない。
- netloom の探索的応答を読む場合は、`--out` で保存した envelope の `source` / `tool` / `geo` / `timeframe` / `terms` を確認する。これは repository raw run や adopted observation ではない。

---

## 保存先

- Repository collection: pipeline が `datasets/<study-id>/data/raw/google_trends/<run-id>/` を作成し、採用可能な raw payload、`run_metadata.json`、`artifact-manifest.json` を記録する。手動作成・上書きしない。
- netloom exploratory output: `--out` の指定先（例 `/tmp/records.json`）と cassette `.cassettes/` に保存する。これは raw run ではない。

**run-id 形式:** `YYYYMMDDTHHMMSSZ-google-trends-{keyword-slug}`（collector が UTC 実行時刻と登録 query から生成）
**例:** `20261001T120000Z-google-trends-cbx-rikiddo`（キーワード `CBX リキッド` の場合）

---

## 制約・注意

| 制約 | 対策 |
|------|------|
| **低ボリュームクエリ** | 「CBX リキッド」等のニッチキーワードは 0 件や不安定な値になる可能性。比較用に「CBX」等の広いキーワードも収集 |
| **相対指数 (0-100)** | Google Trends の値は相対的。絶対検索数ではない |
| **レート制限 (429)** | 連続要求をしない。1 バースト 25 request 以下、間隔 2 秒以上を目安にする（推定根拠は「429 の発生しきい値」）。retry は owner-approved plan と確認済みの実行間隔に従う |
| **非公式エンドポイント** | trends.google.com の内部API使用。仕様変更の可能性あり |
| **データ非決定性** | 同一クエリでも結果が変動する場合あり。複数回収集は owner-approved の反復計画がある場合だけ実施し、各runを別々に記録 |
| **期間の制約** | 短い期間（1ヶ月未満）はデータが表示されない場合あり。`today 3-m` 以上推奨 |

---

## 低ボリュームクエリへの対処

「CBX リキッド」のようなニッチキーワードで Google Trends がデータを返さない場合、次表は**候補となる別の問い**であり、自動実行する手順ではない。

登録済み study の query・geo・timeframe を変える、比較語を足す、別sourceを収集する、または retry するには、それぞれ owner が認めた plan が必要。既存 plan が複数あっても一括実行せず、owner が「1語ずつ確認」と指示した場合は1 plan / 1 attempt の実行結果を報告して停止する。「時間をあけて retry」は間隔または後続の明示指示が確認できるまで待つ。収集後は `run_id` と `NO_DATA` / failure / adopted の状態を区別し、失敗を0観測やplot入力にしない。Repository run は netloom の探索出力でなく `make collect --live --plan <file>` を通す。study拡張時の再確認規則は [study-compound-extension skill](../../../.agents/skills/study-compound-extension/SKILL.md) を参照。

| 対策 | 説明 |
|------|------|
| **キーワードを広げる** | 「CBX リキッド」→「CBX」→「CBX 大麻」と段階的に広げる |
| **期間を延長** | `today 12-m` や `today 5-y` で期間を延ばす |
| **スペースを変える** | 「CBX リキッド」（スペースあり）vs「CBXリキッド」（スペースなし） |
| **比較で相対化** | 他キーワードと比較して相対的な興味度を把握 |
| **GSC と補完** | 自社サイトの GSC データ（`cbx-search-trends/`）と組み合わせる |

---

## 他のデータソースとの関係

| データソース | 研究 ID | 関係 |
|-------------|---------|------|
| X (Twitter) | `cbx-liquid-online-trend` | ソーシャルでの言及（絶対件数） |
| Google Trends | `cbx-search-trends`（推奨） | 市場全体の検索需要（相対指数） |
| GSC | `cbx-search-trends` | 自社サイトの検索実測 |
| YouTube | `cbx-social-trends` | 動画コンテンツ |

**注意:** Google Trends の相対指数と X の絶対件数は直接比較不可。別々の指標として扱う。

---

## 認証とtransport

| 項目 | 状態 |
|------|--------|
| Google Trends API key | 不要。pinned `google-trends-mcp@0.1.1` を使用する |
| Repository live transport | `make collect --live --plan <file>` がローカル stdio MCP child を起動する |
| Separate IDE/Delta MCP registration | Repository pipeline には不要 |

---

## 429 の発生しきい値（保存済み run からの推定）

repository の `interest_over_time` run **153 件**（`data/raw/google_trends/` と `.quarantine/`、2026-10-14〜2026-12-05）のうち **16 件が HTTP 429**。同一バースト内で 429 の直前に通常応答していた request 数は次のとおり。

| バースト（UTC） | 429 までに通常応答した request | 429 件数 |
|---|---:|---:|
| 2026-12-05 08:07:19–08:08:38（5年 31 query、間隔 1.8–2.5 秒） | 27（直前 2 分で 27） | 1 |
| 2026-11-15 11:53:18–12:18:26（5年候補） | 26（直前 15 分で 26） | 3 |
| 2026-11-10 19:08:05–19:50:08（13 語バッチ） | 6・12・6 | 5 |
| 2026-12-02 20:44:58 / 2026-12-03 15:26:52 | 0（当日 1 件目） | 1 ずつ |

推定:

- **1 バースト 25–30 request を超えると 429 が出始める。** 観測された最長の無制限連続応答は 33 request（2026-12-05、2 つのバースト合計）、429 の直前は 26–27 request。
- **件数だけでは決まらない。** 2026-12-02・12-03 は 24 時間ぶりの 1 件目で 429、2026-12-05 は 429 の直前 27 request が通り、429 の 6 秒後（08:08:38）に別 query が採用された。件数の閾値は**確率を上げる目安**であり、保証ではない。
- **request 間隔は 1.8–2.5 秒**（2026-12-05 の実測）。待機を入れずに連続実行した場合の値で、より長い間隔での閾値は未計測。

運用:

- 1 バーストは **25 request まで**とし、それ以上は plan を分けて owner の指示を待つ。
- 429 が出たら、その run は quarantine（`PARSE_FAILED`、payload に HTTP 429）として保持する。自動 retry はしない。
- 429 直後の別 query は通る場合がある（2026-12-05）。ただし「429 の次は必ず通る」を再試行の根拠にしない。連続して 2 回 429 が出たら停止して報告する（2026-11-15 は同一 query で 3 回連続）。

---

## トラブルシューティング

| 症状 | 原因 | 対処 |
|------|------|------|
| 0 件 / データなし | 低ボリュームクエリ | キーワードを広げる、期間を延長 |
| 429 Too Many Requests | MCP error payload が HTTP 429 を報告する。repository run では保存された `execution.errors[].code` が `PARSE_FAILED` でも、message がHTTP429を示す場合がある | 元のpayloadとquarantineを保持し、自動retryしない。retryにはowner-approved planとowner-confirmed execution intervalが必要。再試行前にG3を実行時刻で再検証する。件数の目安は「429 の発生しきい値」を参照 |
| データが不安定 | 相対指数の特性 | 複数回収集、比較で補完 |
| MCP ツールが見つからない（netloom 経由） | npx / Node が無い、またはサーバー起動失敗 | `npx --version` を確認し、`netloom google-trends …` の stderr と cassette を読む |
| `--format csv` で exit 2 | GT の related-queries / trending-now / interest-by-region は csv 非対応 | `json` / `text` / `verbatim` を使う |
| スコアが全て 0 | クエリが閾値未満 | 広いキーワードで再収集 |

---

## 使用例

### 例1: CBX リキッドの検索興味度推移

```
研究ID: cbx-search-trends
キーワード: "CBX リキッド"
地域: JP
期間: today 12-m

→ `netloom google-trends interest-over-time` を実行
→ 結果を datasets/cannabinoid-raw-collection/data/raw/google_trends/<run-id>/records.json に保存
```

### 例2: CBX リキッド vs CBD リキッド 比較

```
研究ID: cbx-search-trends
キーワード: ["CBX リキッド", "CBD リキッド"]
地域: JP
期間: today 12-m

→ `netloom google-trends compare-terms` を実行
→ 結果を comparison.json に保存
```

### 例3: CBX の関連クエリ調査

```
研究ID: cbx-search-trends
キーワード: "CBX"
地域: JP

→ `netloom google-trends related-queries` を実行
→ 結果を related_queries.json に保存
```

---

## 関連

- **研究計画書:** `docs/plans/` 配下（研究ごとに作成）
- **methodology:** `datasets/<study-id>/methodology.md`（研究ごとに作成）
- **実行ツール:** `.github/skills/netloom/SKILL.md`（`netloom google-trends` の正本）
- **上位スキル:** 研究用データ収集スキル
- **MCP パッケージ:** [google-trends-mcp](https://github.com/purahmanian/google-trends-mcp)（MIT License。netloom が npx で起動）
