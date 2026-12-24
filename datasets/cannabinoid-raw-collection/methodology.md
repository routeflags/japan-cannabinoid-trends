# Methodology

## 1. 研究設計

### 1.1 研究 ID

```
cannabinoid-raw-collection
```

### 1.2 観測期間

| データソース | 観測期間 | 根拠 |
|-------------|---------|------|
| Google Trends（12ヶ月） | 既存 15 語: 2025-09-28 〜 2026-09-27（8 化合物）/ 2025-10-19 〜 2026-10-18（THCV・H4CBH・HHBD・CRDH）/ 2025-10-12 〜 2026-10-11（CBX）/ 2025-11-02 〜 2026-11-01（THCNM）。追加 15 語: 宣言窓 `2025-11-09_2026-11-15`（53 週、観測 2025-11-09 〜 2026-11-08）。候補形式27 queryも同じ宣言窓で計画したが、採用9 runは54週（観測 2025-11-09 〜 2026-11-15）で、既存の53週とは最終バケットが異なる。CBX bridge（3 語の共通スケール）は 2025-11-02 〜 2026-11-01。2026-11-11 登録6 topicはwindow `2025-11-30_2026-11-29`で6 planあり。`delta8-thcb-general-ja`はrun `20261205T075500Z-google-trends-cannabinoid-raw-collection`で採用（53週、観測 2025-11-30 〜 2026-11-29）。他5 queryは系列なし: `delta8-thca-general-ja`はruns `20261202T204458Z-google-trends-cannabinoid-raw-collection` / `20261203T152652Z-google-trends-cannabinoid-raw-collection`がHTTP 429の後、run `20261205T075451Z-google-trends-cannabinoid-raw-collection`が`NO_DATA`、`delta9-thca-a-general-ja`はHTTP 429の後run `20261205T075506Z-google-trends-cannabinoid-raw-collection`が`NO_DATA`、`delta9-thcb-general-ja` / `thca-b-general-ja` / `thcb-o-acetate-general-ja`はruns `20261205T075526Z` / `20261205T075535Z` / `20261205T075542Z`が`NO_DATA`（429 runのstored codeは`PARSE_FAILED`）。adopted seriesは1/6 | §2.1.3、§2.1.6 |
| Google Trends（5年） | 既存 15 語: 2021-10-10 〜 2026-10-11（10 化合物。CBX を含む）/ 2021-10-17 〜 2026-10-18（THC・CBG・HHC・THCV、および共通スケール setA〜D）/ 2021-10-31 〜 2026-11-01（THCNM、および CBX bridge）。追加 15 語: 宣言窓 `2021-11-07_2026-11-15`（観測 2021-11-07 〜 2026-11-08、262 週）。候補形式27 query は `2021-11-14_2026-11-15` で計画し、窓guard停止1回の後に1 queryを3回試行したが全てHTTP 429、別の1 queryは`NO_DATA`。残る25 queryは2026-12-05にwindow `2021-12-05_2026-11-29`で試行し、14 adopted・`NO_DATA` 10・HTTP 429 1。リキッドは main5 の 5 語が 2021-10-10 〜 2026-10-11、新規 7 語が 2021-10-17 〜 2026-10-18（THC-O は系列なし）。2026-11-11 登録6 topicは2026-12-05にwindow `2021-12-05_2026-11-29`で6 queryを試行し、4 adopted・`NO_DATA` 2 | §2.1.2、§2.1.4、§2.1.6 |
| X (Twitter) | 2026-09-01 〜 2026-10-01（主系列、7 語）。CBD は追加で 1 年 / 1ヶ月 / latest10 の 3 run（2026-10-08）もある（§2.2） | §2.2 |
| YouTube | 既存 15 化合物: 2026-10-10 / 10-11 / 11-01 / 11-04、追加14 query: 2026-11-10、候補形式27 query: 2026-11-15、15 query batch: 2026-12-06。primaryのリキッド58 run（56化合物、観測窓はrunごとに異なる。primary全体の包絡は2006-02-14〜2026-12-03）+ primary外の裸語`HHC`1 run（2006-09-05〜2026-11-02）。候補27 queryは全件試行済みで20 adopted / 7 `NO_VIDEOS`（未採用）。2026-11-11登録の6検索トピックの liquid 6 queryは全て試行済みで全てadopted | §2.3 |

Google Trends の追加 15 語の窓は `today 12-m` / `today 5-y` を reference time で nominal に解決した**宣言値**であり、収集時刻で解決される実際の境界は未検証なので**近似**として扱う。各系列は自分のピーク=100 に正規化され、化合物間・run 間で比較できない。

### 1.3 対象化合物

Google Trends は登録63語のうち5年47語がcatalog-adopted。12ヶ月は23/63 topicがcatalog-adopted、別の8 topicはraw-only legacyのみ（要照合）で、合わせて31/63 topicに系列記録がある（既存15化合物は6 adopted・8 raw-only legacy・1 `NO_DATA`、追加15語は7/15 adopted、候補形式は9/27、2026-11-11登録6 topicは1/6）。2026-11-11登録6 topicは5年4/6 adopted（`delta8-thca-general-ja`・`delta9-thcb-general-ja`は`NO_DATA`）、12ヶ月1/6 adopted（`delta8-thcb-general-ja`が53週で採用。他5 queryは系列なし: `delta8-thca-general-ja`・`delta9-thca-a-general-ja`はHTTP 429の後に`NO_DATA`、`delta9-thcb-general-ja`・`thca-b-general-ja`・`thcb-o-acetate-general-ja`は`NO_DATA`）。5年候補形式は14 adopted / 13 系列なし（HTTP 429 2 query、`NO_DATA` 11 query）。既存15化合物はすべてこのstudy自身のrawで、CBXは2026-11-04のowner決定で`cbx-search-trends`から所有を移管した（単独系列5年・12ヶ月とboundary probe 4、2026-10-01のlegacy 4。§2.1.6）。YouTubeの現行監査はliquid-only primary **58 run / 56化合物**、required primary query 64本中**57本にadopted run**を報告する。2026-12-06 の15 query batchで6検索トピック・`thca-liquid-ja`・`delta6a-7-thc-liquid-ja`の8 queryを追加採用した。候補形式27 queryは20 adopted、7 `NO_VIDEOS`（未採用）。残る未被覆7 queryはすべて2026-11-15候補形式（HHC 6形式と`Δ7-THC`）であり、候補形式27本は全て試行済み（batch開始時点は50 run / 48化合物 / 49/64、未被覆15）。`NO_VIDEOS` は絶対窓を作れないため未採用であり、0観測ではない。27語の登録は検索文字列の固定であり、収集の許可ではない（ISS-20261115-TAX-045）。THCNM（別名THA）は2本のrequired primary query（`THCNM リキッド` / `THA リキッド`）を各1 runで持つ。

2026-11-11 時点の登録集合は **36 語**。既存 15 化合物（CBX, CBD, THC, CBG, HHC, THCV, THC-O, THCH, CBN, CRDH, CRDP, H4CBH, HHBD, HHCH, THCNM）に、追加 15 語（CBC, CBDV, THCB, THCP, THCJD, THCPO, CBE, HHCPO, CBND, CBL, CBGa, CBP, 10-OH-HHC, THXE, THCA）と、2026-11-11 に owner が総称 `THCA` / `THCB` の化学的解釈を置き換える検索トピックとして確認した 6 語（`Δ9-THCA-A`, `THCA-B`, `Δ8-THCA`, `Δ8-THCB`, `Δ9-THCB`, `THCB-O-acetate`）を加えた。CBC・CBDV は taxonomy に既存の canonical concept（`compound_cbc` / `compound_cbdv`）があるためその ID を再利用し、残り 13 語のうち 10 語は**管理上の登録状態カテゴリ `compound_identity_unverified`** に登録した。うち `THCP`・`THCJD` は 2026-11-11 に owner が意図された範囲を C7 同族体（tetrahydrocannabiphorol）・C8 同族体（THC-JD / 3-octyl-THC）の異性体未指定ファミリーと確認した。`THCPO` は owner が確認質問「`THCPO` は THCP-O-acetate を指しますか？」に `y` と回答し、異性体を名指ししなかったため、登録を**異性体未指定の THCP-O-acetate ファミリー**として扱う（ファミリー扱いは回答の登録上の整理であり、owner がファミリーを明示的に確認したものではない）。いずれも単一物質の同定ではなく、管理カテゴリに留まる。`THCPO` の両異性体が 2024 年の厚生労働省令の構造グループに該当することは、省令の**「麻薬を除く」除外規定**の下での法令上の構造の事実として台帳に記録する（個々の製品・検索結果の分類ではなく、owner の同一性確認の一部でもない）。カテゴリ所属は同義関係を確立せず、`compound_thcpo` の英語 `skos:altLabel` `THCP-O-acetate` は scopeNote に根拠を記録した検索スコープの別名である。`CBE` は 2026-11-11 に owner が cannabielsoin と確認し、taxonomy の `compound_cbe` を `compound_minor`（非主要フィトカンナビノイド）へ移した。`CBL` は cannabicyclol、`CBGa` は cannabigerolic acid（標準表記 CBGA）と同日に確認し、`compound_cbl` / `compound_cbga` も `compound_minor` へ移した。owner の依頼文は「17 物質」だが列挙は 15 語で、不足する 2 語は推測で補っていない。さらに 2026-11-15 に候補表の 27 形式を登録し、現在の登録集合は **63 トピック**である。候補形式の current coverage は GT12m 9/27 adopted・18 `NO_DATA`、GT5y 14/27 adopted、YouTube 20/27 adopted・7 `NO_VIDEOS`。

| 範囲 | 5年 | 12ヶ月 |
|---|---:|---:|
| 既存 15 化合物 | 15/15 | 6/15 adopted、8 raw-only legacy（要照合）、1 `NO_DATA` |
| 追加 15 語 | 14/15（NO_DATA 1） | 7/15（NO_DATA 8） |
| 追加 6 検索トピック（2026-11-11 登録） | 4/6 adopted（`NO_DATA` 2） | 1/6 adopted（5 queryは系列なし、うち2 queryはHTTP 429の後） |
| 追加 27 検索トピック（2026-11-15 登録） | 14/27 adopted（系列なし13: HTTP 429 2 query、`NO_DATA` 11 query） | 9/27 adopted（18 NO_DATA） |
| **登録 63 語** | **47/63 adopted** | **23/63 adopted + 8 raw-only legacy（要照合）** |

12ヶ月の inherited baseline 21 は既存の被覆記録を引き継いだ**履歴値**であり、この checkout の `metadata/data-catalog.json` だけでは独立再構成できない。metadata-only matrix は query/run metadata から23 topicをcatalog-adopted、別の8 topicをraw-only legacyのみ（要照合）と判定する。CBXのcanonical queryはadoptedだが、disambiguation query 2件には別個のraw-only legacy attemptがあり、topic数は増やさない。したがって31/63は系列記録のあるtopic数であり、31件がadoptedという意味ではない。run-level の事実は catalog・採用宣言・§2.1.3 と coverage matrix を正本とする。

初回の追加収集では13語バッチが **14/26 adopted**（5年 9/13・12ヶ月 5/13）、CBC・CBDV が4 run中3採用だった。失敗窓13件を各1回再取得し、4系列を追加採用、残る9試行は NO_DATA として quarantine に保持した。先行失敗runも上書きせず保持する。NO_DATA は0観測ではない（§2.1.2・§2.1.3）。

CBX を化合物集合に含めるかと、CBX の Google Trends raw をどちらが所有するかは [`ISS-20261024-COL-016`](../../docs/issues/active/30-production-collection-expansion/20261024_p2_cbx-in-scope.md) の決定事項である。2026-11-04 の owner 決定で **CBX の Google Trends raw もこの study が所有する**（§2.1.6）。YouTube の所有は [`ISS-20261101-YT-019`](../../docs/issues/active/30-production-collection-expansion/20261101_p2_youtube-liquid-batch-usage-cap.md) が記録する。

| No. | キーワード | SKOS notation | 分類（`skos:broader`） | canonical general（`compound_general`） | canonical liquid（`product_liquid`） | 12ヶ月単独 | 5年系列 | X |
|---:|-----------|----------------|---------|---------|---------|:------:|:------:|:------:|
| 1 | CBX | `compound_cbx` | minor | `CBX; CBX カンナビノイド; CBX 大麻` | `CBX リキッド` | ✅ | ✅ | 設計外 |
| 2 | CBD | `compound_cbd` | major | `CBD` | `CBD リキッド` | raw-only legacy（要照合） | ✅ | ✅ |
| 3 | THC | `compound_thc` | major | `THC` | `THC リキッド` | raw-only legacy（要照合） | ✅ | ✅ |
| 4 | CBG | `compound_cbg` | minor | `CBG` | `CBG リキッド` | raw-only legacy（要照合） | ✅ | ✅ |
| 5 | HHC | `compound_hhc` | semisynthetic | `HHC` | `HHC リキッド` | raw-only legacy（要照合） | ✅ | ✅ |
| 6 | THCV | `compound_thcv` | minor | `THCV` | `THCV リキッド` | ✅ | ✅ | ✅ |
| 7 | THC-O | `compound_thc_o` | semisynthetic | `THC-O` | `THC-O リキッド` | データなし | ✅ | ✅ |
| 8 | THCH | `compound_thch` | minor | `THCH` | `THCH リキッド` | raw-only legacy（要照合） | ✅ | ✅ |
| 9 | CBN | `compound_cbn` | minor | `CBN` | `CBN リキッド` | raw-only legacy（要照合） | ✅ | 設計外 |
| 10 | CRDH | `compound_crdh` | synthetic | `CRDH` | `CRDH リキッド` | ✅ | ✅ | 設計外 |
| 11 | CRDP | `compound_crdp` | synthetic | `CRDP` | `CRDP リキッド` | raw-only legacy（要照合） | ✅ | 設計外 |
| 12 | H4CBH | `compound_h4cbh` | semisynthetic | `H4CBH` | `H4CBH リキッド` | ✅ | ✅ | 設計外 |
| 13 | HHBD | `compound_hhbd` | semisynthetic | `HHBD` | `HHBD リキッド` | ✅ | ✅ | 設計外 |
| 14 | HHCH | `compound_hhch` | synthetic | `HHCH` | `HHCH リキッド` | raw-only legacy（要照合） | ✅ | 設計外 |
| 15 | THCNM（別名 THA） | `compound_thcnm` | semisynthetic（暫定） | `THCNM` | `THCNM リキッド; THA リキッド` | ✅ | ✅ | 設計外 |
| 16 | CBC | `compound_cbc` | minor | `CBC` | `CBC リキッド` | ✅ | ✅ | 設計外 |
| 17 | CBDV | `compound_cbdv` | minor | `CBDV` | `CBDV リキッド` | データなし | ✅ | 設計外 |
| 18 | THCB | `compound_thcb` | 未確認（登録状態） | `THCB` | `THCB リキッド` | データなし | ✅ | 設計外 |
| 19 | THCP | `compound_thcp` | 単一物質として未確認（C7同族体ファミリー範囲確認済み、Δ8/Δ9未指定） | `THCP` | `THCP リキッド` | ✅ | ✅ | 設計外 |
| 20 | THCJD | `compound_thcjd` | 単一物質として未確認（C8同族体ファミリー範囲確認済み、Δ8/Δ9未指定） | `THCJD` | `THCJD リキッド` | データなし | ✅ | 設計外 |
| 21 | THCPO | `compound_thcpo` | 単一物質として未確認（owner 確認は THCP-O-acetate の意味のみ、異性体未指定のファミリーとして登録） | `THCPO` | `THCPO リキッド` | データなし | ✅ | 設計外 |
| 22 | CBE（cannabielsoin） | `compound_cbe` | minor | `CBE` | `CBE リキッド` | ✅ | ✅ | 設計外 |
| 23 | HHCPO | `compound_hhcpo` | 未確認（登録状態） | `HHCPO` | `HHCPO リキッド` | データなし | ✅ | 設計外 |
| 24 | CBND | `compound_cbnd` | 未確認（登録状態） | `CBND` | `CBND リキッド` | ✅ | ✅ | 設計外 |
| 25 | CBL（cannabicyclol） | `compound_cbl` | minor | `CBL` | `CBL リキッド` | ✅ | ✅ | 設計外 |
| 26 | CBGa（cannabigerolic acid） | `compound_cbga` | minor | `CBGa` | `CBGa リキッド` | データなし | データなし | 設計外 |
| 27 | CBP | `compound_cbp` | 未確認（登録状態） | `CBP` | `CBP リキッド` | ✅ | ✅ | 設計外 |
| 28 | 10-OH-HHC | `compound_10_oh_hhc` | 未確認（登録状態） | `10-OH-HHC` | `10-OH-HHC リキッド` | データなし | ✅ | 設計外 |
| 29 | THXE | `compound_thxe` | 未確認（登録状態） | `THXE` | `THXE リキッド` | データなし | ✅ | 設計外 |
| 30 | THCA | `compound_thca` | 未確認（登録状態） | `THCA` | `THCA リキッド` | ✅ | ✅ | 設計外 |
| 31 | Δ9-THCA-A | `compound_delta9_thca_a` | 未確認（登録状態） | `Δ9-THCA-A` | `Δ9-THCA-A リキッド` | データなし | ✅ | 設計外 |
| 32 | THCA-B | `compound_thca_b` | 未確認（登録状態） | `THCA-B` | `THCA-B リキッド` | データなし | ✅ | 設計外 |
| 33 | Δ8-THCA | `compound_delta8_thca` | 未確認（登録状態） | `Δ8-THCA` | `Δ8-THCA リキッド` | データなし | データなし | 設計外 |
| 34 | Δ8-THCB | `compound_delta8_thcb` | 未確認（登録状態） | `Δ8-THCB` | `Δ8-THCB リキッド` | ✅ | ✅ | 設計外 |
| 35 | Δ9-THCB | `compound_delta9_thcb` | 未確認（登録状態） | `Δ9-THCB` | `Δ9-THCB リキッド` | データなし | データなし | 設計外 |
| 36 | THCB-O-acetate | `compound_thcb_o_acetate` | 未確認（登録状態） | `THCB-O-acetate` | `THCB-O-acetate リキッド` | データなし | ✅ | 設計外 |
| 37 | Δ8-THCP | `compound_delta8_thcp` | 未確認（登録状態） | `Δ8-THCP` | `Δ8-THCP リキッド` | データなし | データなし | 設計外 |
| 38 | Δ9-THCP | `compound_delta9_thcp` | 未確認（登録状態） | `Δ9-THCP` | `Δ9-THCP リキッド` | データなし | 失敗（429）×1 | 設計外 |
| 39 | Δ8-THCJD | `compound_delta8_thcjd` | 未確認（登録状態） | `Δ8-THCJD` | `Δ8-THCJD リキッド` | データなし | データなし | 設計外 |
| 40 | Δ9-THCJD | `compound_delta9_thcjd` | 未確認（登録状態） | `Δ9-THCJD` | `Δ9-THCJD リキッド` | データなし | ✅ | 設計外 |
| 41 | Δ8-THCP-O-acetate | `compound_delta8_thcp_o_acetate` | 未確認（登録状態） | `Δ8-THCP-O-acetate` | `Δ8-THCP-O-acetate リキッド` | データなし | ✅ | 設計外 |
| 42 | Δ9-THCP-O-acetate | `compound_delta9_thcp_o_acetate` | 未確認（登録状態） | `Δ9-THCP-O-acetate` | `Δ9-THCP-O-acetate リキッド` | データなし | データなし | 設計外 |
| 43 | Δ8-THCB-O-acetate | `compound_delta8_thcb_o_acetate` | 未確認（登録状態） | `Δ8-THCB-O-acetate` | `Δ8-THCB-O-acetate リキッド` | データなし | ✅ | 設計外 |
| 44 | Δ9-THCB-O-acetate | `compound_delta9_thcb_o_acetate` | 未確認（登録状態） | `Δ9-THCB-O-acetate` | `Δ9-THCB-O-acetate リキッド` | ✅ | データなし | 設計外 |
| 45 | Δ8-THC | `compound_delta8_thc` | 未確認（登録状態） | `Δ8-THC` | `Δ8-THC リキッド` | ✅ | ✅ | 設計外 |
| 46 | Δ6a(10a)-THC | `compound_delta6a_10a_thc` | 未確認（登録状態） | `Δ6a(10a)-THC` | `Δ6a(10a)-THC リキッド` | データなし | ✅ | 設計外 |
| 47 | Δ6a(7)-THC | `compound_delta6a_7_thc` | 未確認（登録状態） | `Δ6a(7)-THC` | `Δ6a(7)-THC リキッド` | ✅ | データなし | 設計外 |
| 48 | Δ7-THC | `compound_delta7_thc` | 未確認（登録状態） | `Δ7-THC` | `Δ7-THC リキッド` | データなし | ✅ | 設計外 |
| 49 | Δ10-THC | `compound_delta10_thc` | 未確認（登録状態） | `Δ10-THC` | `Δ10-THC リキッド` | データなし | ✅ | 設計外 |
| 50 | Δ9(11)-THC | `compound_delta9_11_thc` | 未確認（登録状態） | `Δ9(11)-THC` | `Δ9(11)-THC リキッド` | データなし | ✅ | 設計外 |
| 51 | Δ9-THCV | `compound_delta9_thcv` | 未確認（登録状態） | `Δ9-THCV` | `Δ9-THCV リキッド` | データなし | データなし | 設計外 |
| 52 | Δ8-THCV | `compound_delta8_thcv` | 未確認（登録状態） | `Δ8-THCV` | `Δ8-THCV リキッド` | データなし | ✅ | 設計外 |
| 53 | THCJD-O-acetate | `compound_thcjd_o_acetate` | 未確認（登録状態） | `THCJD-O-acetate` | `THCJD-O-acetate リキッド` | データなし | ✅ | 設計外 |
| 54 | Δ8-THCH | `compound_delta8_thch` | 未確認（登録状態） | `Δ8-THCH` | `Δ8-THCH リキッド` | データなし | データなし | 設計外 |
| 55 | Δ9-THCH | `compound_delta9_thch` | 未確認（登録状態） | `Δ9-THCH` | `Δ9-THCH リキッド` | データなし | データなし | 設計外 |
| 56 | 9(R)-HHC | `compound_9_r_hhc` | 未確認（登録状態） | `9(R)-HHC` | `9(R)-HHC リキッド` | ✅ | ✅ | 設計外 |
| 57 | 9(S)-HHC | `compound_9_s_hhc` | 未確認（登録状態） | `9(S)-HHC` | `9(S)-HHC リキッド` | ✅ | ✅ | 設計外 |
| 58 | (6aS,9S,10aS)-HHC | `compound_6as_9s_10as_hhc` | 未確認（登録状態） | `(6aS,9S,10aS)-HHC` | `(6aS,9S,10aS)-HHC リキッド` | データなし | ✅ | 設計外 |
| 59 | (6aS,9R,10aS)-HHC | `compound_6as_9r_10as_hhc` | 未確認（登録状態） | `(6aS,9R,10aS)-HHC` | `(6aS,9R,10aS)-HHC リキッド` | ✅ | データなし | 設計外 |
| 60 | (6aS,9S,10aR)-HHC | `compound_6as_9s_10ar_hhc` | 未確認（登録状態） | `(6aS,9S,10aR)-HHC` | `(6aS,9S,10aR)-HHC リキッド` | ✅ | ✅ | 設計外 |
| 61 | (6aS,9R,10aR)-HHC | `compound_6as_9r_10ar_hhc` | 未確認（登録状態） | `(6aS,9R,10aR)-HHC` | `(6aS,9R,10aR)-HHC リキッド` | ✅ | データなし | 設計外 |
| 62 | (6aR,9S,10aS)-HHC | `compound_6ar_9s_10as_hhc` | 未確認（登録状態） | `(6aR,9S,10aS)-HHC` | `(6aR,9S,10aS)-HHC リキッド` | データなし | データなし | 設計外 |
| 63 | (6aR,9R,10aS)-HHC | `compound_6ar_9r_10as_hhc` | 未確認（登録状態） | `(6aR,9R,10aS)-HHC` | `(6aR,9R,10aS)-HHC リキッド` | ✅ | 失敗（429）×3 | 設計外 |

- **「データなし」**: 取得はしたが Google Trends が閾値未満として系列を返さなかった（`NO_DATA`）。欠測であって 0 観測ではない。
- **「失敗（429）」**: HTTP 429 で取得に失敗し、adopted run が無い。試行は quarantine に残る。0 観測でも欠測でもない。
- **「raw-only legacy（要照合）」**: raw-side `run_metadata.json` はあるが、現在の study catalog の adopted run ではない。adopted coverage に数えず、query / window / provenance の照合が済むまで `reconciliation_required` とする。CBX の追加 disambiguation query 2件も個別の query-level record として扱う。
- **「未採用（NO_VIDEOS）」**: YouTube actor は SUCCEEDED だが `NO_VIDEOS` で動画行が 0。絶対窓を導けないため採用しない。現在の未採用は2026-11-15登録候補形式の7 query（HHC 6形式と`Δ7-THC`）で、`thca-liquid-ja`は2026-12-06 batchで採用済み。いずれも世界全体の0ではない。
- **43 語の分類欄「未確認（登録状態）」** は taxonomy の管理カテゴリ `compound_identity_unverified` を指し、経路・化学クラス・天然存在・別名・規制状態を主張しない。管理カテゴリのうち 2026-11-11 登録の 10 語の adopted 系列が測るのは登録文字列に一致する検索需要であり、物質の同定ではない。`THCP`・`THCJD` は owner が検索語の範囲（C7 / C8 同族体ファミリー、いずれも Δ8/Δ9 未指定）を確認した。`THCPO` は owner が THCP-O-acetate を指すことのみ確認して異性体を名指ししなかったため、登録を異性体未指定のファミリーとして扱う。いずれも単一物質の同定ではない。`THCPO` の両異性体の 2024 年厚生労働省令の構造グループ該当は、省令の「麻薬を除く」除外規定の下での法令上の構造の事実として台帳に記録する（個々の製品・検索結果の分類ではなく、owner の同一性確認の一部でもない）。カテゴリ所属は同義関係を確立しない。`CBE`・`CBL`・`CBGa` はそれぞれ cannabielsoin・cannabicyclol・cannabigerolic acid と同定済みで `minor` に置いたが、それらの系列も `CBE` / `CBE リキッド`、`CBL` / `CBL リキッド`、`CBGa` / `CBGa リキッド` の文字列一致を測るもので、各結果がその物質を扱うことの確認ではない。2026-11-11 に登録した 6 検索トピック（`Δ9-THCA-A`, `THCA-B`, `Δ8-THCA`, `Δ8-THCB`, `Δ9-THCB`, `THCB-O-acetate`）も同じ管理カテゴリにあり、`compound_thca` / `compound_thcb` の総称概念とは別の登録である。2026-11-15に登録した27形式も同じ管理カテゴリにある。YouTubeは27 queryすべて試行済みで、20 adopted・7 `NO_VIDEOS`（未採用。2026-12-06 batchでΔ6a(7)-THCを追加採用）。Google Trendsは12ヶ月9 adopted・18 `NO_DATA`、5年は14 adopted（HTTP 429 2 query・`NO_DATA` 11 query、27 queryすべて試行済）。
- **THCNM の系列が測っているもの**: 登録 `canonical_text`（Google Trends は `THCNM`）に一致する検索需要であり、同定された物質の存在ではない。同一性が未確認の間、本系列の解釈はこの限界に拘束される（下の同じ identity 注記）。
- **THCNM の同一性と分類**: `skos:broader` は `compound_semisynthetic`（暫定）。供給元・市場の記載は 2 通りあり（`Tetrahydrocannabinol-N-methyl` / `1′-Dimethyl-Δ9-THCH`）、いずれも「フィトカンナビノイドを化学修飾した置換誘導体」を記述しているため、`compound_synthetic`（天然対応物を持たない）ではなく半合成に置いた。**構造の検証結果ではなく、未確認の同一性に基づく暫定配置**である（[`ISS-20261104-TAX-028`](../../docs/issues/active/50-taxonomy-standards/20261104_p2_thcnm-identity-unconfirmed.md)）。`THA` は同じ化合物の別名・商業名として登録し、別物質とも同一物質とも断定しない。外部識別子（CAS / ChEBI / Wikidata）は記録していない。
- **CBC・CBDV の追加（2026-11-10）**: taxonomy に既存の canonical concept（`compound_cbc` = Cannabichromene / `compound_cbdv` = Cannabidivarin、いずれも `compound_minor` 配下で Wikidata `exactMatch` 付き）を再利用し、query registry に `cbc-general-ja` / `cbc-liquid-ja` / `cbdv-general-ja` / `cbdv-liquid-ja` を登録した。**CBC は 12ヶ月 53 週・5年 262 週、CBDV は 5年 262 週を adopted**。CBDV の 12ヶ月は記録された HTTP 429 の後に NO_DATA となり、adopted 系列は無い。分類は taxonomy の既存 `skos:broader` をそのまま写し、新しい分類判断をしていない。`CBC` はカナダ放送協会など化合物以外の略号と衝突するため、登録文字列は物質の同定ではない（[`ISS-20261110-TAX-039`](../../docs/issues/active/50-taxonomy-standards/20261110_p2_compound-expansion-batch.md)）。
- **13 語の追加（2026-11-11）**: owner の明示的な指示（「ほかのHHBDなどと同じく対応、いちいち保留しなくていい」）で、THCB / THCP / THCJD / THCPO / CBE / HHCPO / CBND / CBL / CBGa / CBP / 10-OH-HHC / THXE / THCA を登録した。既存 6 カテゴリはいずれも経路／由来の分類であり、根拠の無い配置になるため、**残る 10 語**は**管理上の登録状態カテゴリ `compound_identity_unverified`** に置いた。このカテゴリへの配置は経路・天然存在・化学クラス・別名・規制状態を主張しない（ファミリー範囲は検索語の範囲として各概念の scopeNote に記録し、異性体ごとの法令上の構造グループ該当は台帳に記録する）。管理カテゴリの 10 語には単一物質の `skos:exactMatch`・CAS・PubChem / IUPAC 名を付けない（`THCP`・`THCJD`・`THCPO` の各異性体の識別子は `docs/provenance/compound-taxonomy.md` にのみ記録する）。CBE・CBL・CBGa は識別子を記録したが、`skos:related` は張らない（`CBGa` と `compound_cbg`、`CBL` と `compound_cbc`、`THCA` と `compound_thc`、`10-OH-HHC` と `compound_hhc` の関係を含む）。canonical text は **owner の表記をそのまま**使う（`CBGa` の小文字 `a`、`10-OH-HHC` のハイフン）。初回の Google Trends は 14/26 adopted（5年 9/13・12ヶ月 5/13）、YouTube は 12/13 クエリ adopted。その後の13窓再取得で4系列を採用し、残る9試行は NO_DATA として quarantine に残した。`THCP` については 2026-10-15 の `ISS-20261015-TAX-027` の非登録判断を本指示が置換した（`ISS-20261111-TAX-040`）。依頼文は「17 物質」だが列挙は 15 語であり、不足語は推測で補わない。
- **CBE の同一性（2026-11-11 追加確認）**: `CBE` は owner が cannabielsoin を指す語として確認した。FDA GSRS の承認済み CANNABIELSOIN 記録（UNII 2ERD6V6652、CAS 52025-76-0、PubChem CID 162113、C21H30O3）と Wikidata Q22668702 で識別子を検証し、taxonomy の `compound_cbe` を `compound_minor` に置いた。cannabielsoin は Cannabis sativa への天然存在が確認されている非酵素的フィトカンナビノイドと記述され（Haghdoost et al. 2024, DOI 10.3390/biomedicines12071551）、CBD の酸化生成物・哺乳類代謝物でもある（Yamamoto et al. 1988 PMID 3254981 / 1989 PMID 2614640 / 1991 PMID 1806944、Hartsel et al. 1983 DOI 10.1055/s-2007-969870）。**クエリ文字列と run は変更していない。** Google Trends / YouTube の系列は `CBE` / `CBE リキッド` の文字列一致を測るもので、各結果が cannabielsoin を扱うことの確認ではない。
- **CBL と CBGA の同一性（2026-11-11 追加確認）**: `CBL` は owner が cannabicyclol、`CBGa` は owner が cannabigerolic acid（標準表記 CBGA）を指す語として確認した。CBL は Wikidata Q907909、FDA GSRS の UNII MP5WZK8M5U 記録（CAS 21366-63-2、PubChem CID 59444380、C21H30O2）と PubChem CID 30607（立体未指定、CAS 67920-00-7）で識別子を検証した。CAS は立体化学の扱いが異なる 2 番号が併存するため、単一 CAS を断定しない。2025 年の研究は CBL を minor フィトカンナビノイドと記述し CBC からの酸触媒変換を報告するが、生体内の酵素合成や intact な植物での存在を確立しない。CBGA は ChEBI 67081、Wikidata Q27135612、FDA GSRS の UNII 80I4ZM847Y 記録（CAS 25555-57-1、PubChem CID 6449999、C22H32O4）で検証した。CBG は CBGA の脱炭酸体であり別名ではない。両語とも taxonomy の `compound_cbl` / `compound_cbga` を `compound_minor` に置き、`compound_cbg` への `skos:related` は張らない。**クエリ文字列と run は変更していない。** 系列は `CBL` / `CBL リキッド`、`CBGa` / `CBGa リキッド` の文字列一致を測るもので、各結果がその物質を扱うことの確認ではない。
- **THCP と THCJD の検索トピック範囲（2026-11-11 追加確認）**: owner は、`THCP` は tetrahydrocannabiphorol（C7）同族体ファミリー、`THCJD` は THC-JD / 3-octyl-THC（C8）同族体ファミリーを指し、いずれも **Δ8/Δ9 未指定**であることを確認した。これは**検索語の範囲**の確認であり、異性体の同定ではない。Δ8 体と Δ9 体は別物質であり、Google Trends / YouTube の個々の結果を異性体へ割り当てない。taxonomy は単一レコードを指さないため `exactMatch` を張らず、CAS / PubChem / Wikidata の識別子は各異性体のものとして `docs/provenance/compound-taxonomy.md` にのみ記録する。天然存在・合成経路・安全性・臨床効果・規制状態はこの確認から推定しない。しばしば引用される「33 倍」は CB1 結合親和性の比（Citti et al. 2019, DOI `10.1038/s41598-019-56785-1`）、「19 倍」は業界の主張（Munger et al. 2026, DOI `10.26828/cannabis/2026/000348`）であり、ヒトでの効力の測定値ではない。**クエリ文字列と run は変更していない。**
- **THCPO の検索トピック範囲（2026-11-11 追加確認）**: owner は確認質問「`THCPO` は THCP-O-acetate を指しますか？」に `y` と回答し、異性体を指定しなかった。したがって本登録は**異性体未指定の THCP-O-acetate ファミリー**として扱う（ファミリー扱いは回答の登録上の整理であり、owner がファミリーを明示的に確認したものではない）。これは**検索語の範囲**であり、異性体の同定ではない。Δ8 体と Δ9 体は別物質であり、Google Trends / YouTube の個々の結果を異性体へ割り当てない。taxonomy は単一レコードを指さないため `exactMatch` を張らず、CAS / PubChem / Wikidata の識別子は各異性体のものとして `docs/provenance/compound-taxonomy.md` にのみ記録する。英語 `skos:altLabel` の `THCP-O-acetate` は scopeNote に根拠を記録した検索スコープの別名で、カテゴリ所属が同義を確立するものではなく、ファミリーが単一構造であるという主張でもない。2024 年の厚生労働省令（令和6年厚生労働省令第81号、2024-05-11 施行）の構造グループは、**「麻薬を除く」除外規定**の下で Δ9/Δ8 双方の C1-アセトキシ・C3 直鎖 C7 体を含む。両異性体の該当は法令上の構造の事実であり、個々の製品・結果の分類ではなく、規制判断でも、owner の同一性確認の一部でもなく、天然存在、合成経路、薬理、安全性を主張しない。Tanaka et al. 2025（DOI `10.1002/dta.3883`）はオンライン流通のオイル製品・ハーブ製品から Δ9-THCP-O（アセテート）と Δ9-THCP-O-butanoate を同定し、あわせて **Δ8-THC-O（アセテート、C5 同族体）** も同定した。これは **Δ8-THCP-O-acetate ではなく**、後者は同定されていない。**クエリ文字列と run は変更していない。**
- **THCA / THCB の検索トピック分割（2026-11-11 追加確認）**: owner は、`THCA` の総称的な化学解釈を `Δ9-THCA-A` / `THCA-B` / `Δ8-THCA` に、`THCB` を `Δ8-THCB` / `Δ9-THCB` / `THCB-O-acetate` に置き換えることを確認した（`ISS-20261111-TAX-041`）。6 語はすべて管理カテゴリ `compound_identity_unverified` に置き、登録文字列の単一外部レコードを選択していないため `exactMatch`・CAS・PubChem / IUPAC 名を付けず、`skos:related` も張らない。`Δ8-THCA` は構造・命名の出所も本変更で未検証である。`Δ9-THCA-A` / `THCA-B` は Moreno-Sanz 2016（DOI `10.1089/can.2016.0008`）と Filer 2021（DOI `10.1089/can.2021.0003`、PMCID `PMC8612408`）が、`Δ8-THCB` / `Δ9-THCB` は Linciano et al. 2020（DOI `10.1021/acs.jnatprod.9b00876`）と Tanaka & Kikura-Hanajiri 2024（DOI `10.1248/yakushi.24-00029`）が記録する。`THCB-O-acetate` の Δ8/Δ9 両異性体は 2024 年の厚生労働省令（令和6年厚生労働省令第81号）の別紙に列挙されている。これらは化学・命名・分析物質についての記載であり、検索結果や製品の内容を保証しない。総称の `THCA` / `THCB` の既存 run は 6 語へ付け替えない。**クエリ文字列と run は変更していない。**
- **5年系列は登録 63 語のうち 47 語が週次 raw を持つ**（既存 15/15、追加 14/15、2026-11-11 登録の 6 検索トピック 4/6、2026-11-15 登録の 27 語 14/27。§2.1.2）。追加語で未採用なのは CBGa（NO_DATA）のみ。10-OH-HHC・THXE・THCA の先行 HTTP 429 run は quarantine に残り、別の後続 run が採用されている。summary-only だった旧 baseline run（§2.1.1）は raw に残るが、どの化合物の引用元でもない。
- **12ヶ月系列の記録は登録63語のうち31 topicにある**（23 topicはcatalog-adopted、別の8 topicはraw-only legacyのみで要照合。CBXのcanonical queryはadoptedだが、disambiguation query 2件は同一topic内の別個のraw-only legacy attemptである。§1.3・§2.1.3）。候補形式の残る18 queryはNO_DATAで、9新系列は54週・最終観測日2026-11-15、inherited baselineは53週・最終観測日2026-11-08、6検索トピックの採用1系列（`Δ8-THCB`）は2025-11-30〜2026-11-29の53週であるため、全31系列を同一週次窓として比較しない。追加語で未採用の8系列は最新の再取得がNO_DATA。CBDV・THCJD・THXEの先行HTTP 429 runも別の失敗証跡として残る。CRDHの旧summary（`records_crdh_12m.json`）は証跡として残るが、正本は週次系列のrun。
- 分類は [`metadata/taxonomy/compound-taxonomy.skos.jsonld`](../../metadata/taxonomy/compound-taxonomy.skos.jsonld) の `skos:broader`（major / minor / semisynthetic / synthetic）に従う。
- **CBX の Google Trends は 2026-11-04 から own raw**: 12ヶ月・5年の正本は `data/raw/google_trends/20261015T042853Z-google-trends-boundary-12m` / `20261015T042857Z-google-trends-boundary-5y`。これらは `cbx-search-trends` から run id と payload バイトを変えずに移管したもので、観測のやり直しではない（§2.1.6）。YouTube の CBX リキッド run はこの study の own raw である。
- 12ヶ月・5年以外に、比較セット（12ヶ月 `common-scale-*` / 5年 `5y-common-scale-set*` / CBX bridge の `comparison_cbx-cbd-thc.json`）と「リキッド」系クエリの run もある（`data/raw/google_trends/`）。
- THC-O の**表記ゆれ** `THCO` / `THCO リキッド` は canonical の被覆数に含めない別観測である（§2.1.5）。canonical `THC-O` の 12ヶ月 no data・5年系列はそのまま正本。

### 1.4 地理スコープ（ソース別）

| ソース | API の geo filter | 観測の限定方法 | 限界 |
|---|---|---|---|
| Google Trends | あり（`geo=JP`） | 検索需要を日本に明示的に限定 | 相対指数であり検索数の絶対値ではない |
| X (Twitter) | なし | なし（採用済み run の記録は `{keyword} since:... until:...` のみ。geo / language filter は記録されていない） | 国も言語も保証しない。日本語の海外投稿・非日本語の国内投稿を分離できない |
| YouTube | なし（Actor input に geo パラメータがない） | 日本語の製品語「リキッド」による**検索語ベースの近似的な日本市場限定** | geo 保証ではない。日本語の海外向けコンテンツ・非日本語の国内向けコンテンツを分離できない |

- Google Trends だけが明示的な国指定を持つ。X / YouTube の観測を「日本国内の件数」と書かない。
- YouTube の primary 語を `<compound> リキッド` に限定する理由の一つがこの近似である（§2.3）。裸の化合物語はこの近似を持たない。
- `config/collectors.json` の `geo_filter: unknown` は「能力が未測定」という意味であり、「geo 制限がある」という主張ではない。実際の入力に geo パラメータはない。

---

## 2. データ収集

### 2.1 Google Trends

**ツール:** google-trends-mcp (npm v0.1.1)、
`python -m collection.core.cli collect --live`（`make collect`）経由

**パラメータ:**
- geo: `JP`
- timeframe: 計画書ごとに `today 12-m` または `today 5-y`（**相対表記**。相対窓は収集時刻で解決されるため、
  絶対窓を [`metadata/windows/`](../../metadata/windows/) に登録して計画書から参照する。§2.1.2 の「窓」を参照）
- 収集語: `metadata/queries/query-registry.json` の `query_id`（例 `cbd-general-ja` = `CBD`）。
  通常は**登録された `canonical_text` のまま送る**（例: THC-O は `THC-O`）。
  表記ゆれは `metadata/queries/query-variants.json` に登録した variant だけを、
  canonical の `query_id` を変えずに `query.text` として送る別 run にする（§2.1.5）。
  プラットフォーム別の収集語一覧（化合物語 13・リキッド 13・オイル 2・アンカー 1）は
  [README の「収集したキーワード」](README.md#収集したキーワード)を正本とする。

**収集内容:**
1. 各クエリの interest_over_time（1 クエリ 1 run。単独系列）
2. 比較セットの compare_terms（§2.1.4 と下記「比較セット」）
3. 関連クエリの related_queries（旧 SKILL 時代の手順。現在のパイプライン経路では未使用）

**比較セット（`compare_terms`）:**

- 12ヶ月の比較セットは 3 日付に分かれる。
  - 2026-10-02 `comparison_setA` = CBD, THC, CBG, HHC, THCH（1 run）
  - 2026-10-05 `common-scale-expansion` = setB（CBN, CRDP, HHCH, THC-O, THCV）/ setC（CBN, CBG, CBD）/
    setD（H4CBH, HHBD, CRDP）（1 run に 3 比較）
  - 2026-10-08 `common-scale-crdh`（CRDH, CBD, THC）/ `common-scale-thch`（THCH, CBD, THC）/
    `common-scale-missing`（H4CBH, HHBD, CRDH）
- 12ヶ月のリキッド: 2026-10-12 の 3 run（phase-a と phase-a-repeat の `ja1`、phase-b の `ja2`〜`ja4`。
  `CBX リキッド` をアンカーに含む）と、同表記の事前調査 1 run。
- 5年: 2026-10-23 の setA〜D（§2.1.4）。
- 比較セットの値は**同一 run 内での相対値**（その run の最大語が 100）。run をまたいで数値を比べない。

**注意事項:**
- Google Trends は相対指数（0-100）
- 低ボリュームクエリはデータが返らない場合あり（閾値未満。**欠測であって 0 観測ではない**。§2.1.3）
- 429 エラー時は 2-5 分待機
- 2026-10-12 以前の run は legacy 形状（`records_*.json` のみで `execution` ブロックが無い）。
  2026-10-14 以降の run（5年再取得・12ヶ月再取得・5年共通スケール）は `payload.json`（verbatim 応答）+
  `records_<term>.json` + `run_metadata.json` + `artifact-manifest.json` を持つ

### 2.1.1 5年ベースライン（summary-only / raw timeline missing）

- run: `data/raw/google_trends/20261008T093228Z-google-trends-5y-baseline/`（2026-10-06 収集、geo JP / `today 5-y`、CBD・THC・CBG・HHC・THCV）
- 本 run は summary JSON（`cbd_5y_summary.json` 等）のみで、週次 raw タイムラインを収蔵していない（summary-only / raw timeline missing）。
  raw は immutable のため本 run には手を加えない。
- 週数 261・5年平均・ピーク値・ピーク日・初出値・最新値は**記録値（observed summary）**であり、
  raw 時系列観測からの独立検証はできない。欠測をゼロ観測に読み替えないこと。
- `20261012T064246Z-google-trends-ja-rikiddo-5y-main5` の 5年系列は「CBD リキッド」等の別クエリ・別正規化であり、
  bare `CBD` の検証には使えない（`src/processing/gt_statistics.py` の `find_run` も除外する）。
- **本 run を引用する化合物は無い**。各化合物は週次系列の run で置き換え済み（§2.1.2）。旧 run は証跡として残す。
- 原稿利用者向けの注意（外部 THCV 原稿での誤用を受けた恒久ガード）:
  - 本 run の記録値（261 週・平均・ピーク・初出値・最新値）を、週次系列（262 週）の値と混ぜないこと。
    両者は別の run・別の窓の観測であり、週数 261 と 262 の差は run 形状の差に由来する（期間の日数から数え直さないこと）。
  - 「原稿の週次系列は本 run に含まれる」と書かないこと（summary-only であり、系列を収蔵していない）。
  - 機械可読の正本は `docs/audits/gt-summary.json`。各化合物の `shape` / `stats` / `unavailable` を併読し、
    `shape=baseline` の項目が現れたら `unavailable`（`data_period` / `raw_timeline`）を必ず添えること。
    検査は `tests/processing/test_gt_statistics.py` の baseline ガード群が行う。

### 2.1.2 5年系列（週次 raw）

5年系列は登録63語のうち**47語が週次rawを持つ**（既存15/15、追加14/15、2026-11-11登録の6検索トピック4/6、候補形式14/27）。候補形式27 queryは 計画窓 `2021-11-14_2026-11-15`（`today 5-y` の宣言近似）で、1 queryに対し先行窓guard停止1回と補正後のHTTP 429が3回、別の1 queryは`NO_DATA`。残る25 queryは window `2021-12-05_2026-11-29` で2026-12-05に試行し、14 adopted・`NO_DATA` 10・HTTP 429 1。6検索トピックは同じwindowで同日に6 query試行し、4 adopted・`NO_DATA` 2。HTTP 429も`NO_DATA`も0観測ではない。既存15化合物はすべて週次rawを持ち（`ISS-20261012-CBD-004`）。追加15語の初回は11語がadoptedだったが、10-OH-HHC・THXE・THCAの再取得で3系列が加わり、現在の未採用はCBGa（NO_DATA）のみである。先行HTTP 429 runはquarantineに保持する。CBX の正本 run は `20261015T042857Z-google-trends-boundary-5y`（2026-11-04 に `cbx-search-trends` から所有を移管。§2.1.6）で、観測範囲 2021-10-10 〜 2026-10-11・262 週・平均 48.3244・非ゼロ 262 週。2026-10-14 以降に追加した既存 5 化合物の run:

| 化合物 | run（`data/raw/google_trends/`） | `window_id` | 週数 | 平均 | ゼロ週 |
|---|---|---|---:|---:|---:|
| CBD | `20261015T205048Z-google-trends-cannabinoid-multi-trends` | `2021-10-10_2026-10-12` | 262 | 34.0229 | 0 |
| THC | `20261023T162500Z-google-trends-thc-5y` | `2021-10-17_2026-10-18` | 262 | 12.4084 | 0 |
| CBG | `20261023T160420Z-google-trends-cbg-5y` | `2021-10-17_2026-10-18` | 262 | 48.1756 | 11 |
| HHC | `20261023T160428Z-google-trends-hhc-5y` | `2021-10-17_2026-10-18` | 262 | 2.4924 | 72 |
| THCV | `20261023T160436Z-google-trends-thcv-5y` | `2021-10-17_2026-10-18` | 262 | 7.4313 | 217 |

- 経路: `collect --live`（`make collect` / `scripts/collection/google-trends-live-guard.py fetch` の時間制限つきラッパ）→
  L1 ゲート通過後に catalog 採用。計画書は `metadata/plans/gt-5y-recollect-*.json`、
  窓は [`metadata/windows/`](../../metadata/windows/)。成果物は verbatim `payload.json` + 解析済み `records_<term>.json`。
- 既存 raw は上書きしない（旧 baseline の summary JSON もそのまま）。
- 作業の詳細・制約・検証結果は [`docs/reports/20261023-gt-5y-recollection.md`](../../docs/reports/20261023-gt-5y-recollection.md)。
- 化合物間で**窓が 1 週ずれる**: `2021-10-10 〜 2026-10-11` の run と `2021-10-17 〜 2026-10-18` の run が混在する。
  `today 5-y` は収集時刻で解決されるため、窓をまたいだ比較はしない（別観測として扱う。相対 timeframe を
  絶対窓に固定できないことは §4.2 と [`docs/specs/gt-boundary-verification.md`](../../docs/specs/gt-boundary-verification.md)）。
- Google Trends は**クエリ単位の相対指数（0-100）**であり、単独系列の平均値を化合物間で比較しないこと。
  化合物間比較は共通スケール（§2.1.4）でのみ行う。12ヶ月の共通スケールは `common-scale-*`、5年の共通スケールは
  `5y-common-scale-set*`。
- **反復測定（5年系列）**: `ISS-20261023-GT-005` の対象 cohort（5年単独系列と5年共通スケール setA〜D）は、追加repeatを行わず、run-to-run安定性は**未測定**として扱う。既存runはそれぞれ別観測として保持し、単発runを安定性の証拠としない。別のrepeat研究は、対象 query / timeframe / attempts を owner が別途決めた場合のみ行う。
- 数値の正本は `docs/audits/gt-summary.json`（`processing.cli gt-summary` の生成物）。
  publication ページの 5年ブロックも同じコマンド（`--write`）が書く。
- 5年リキッド系列は `data/raw/google_trends/` の main5 run（`20261012T064246Z-google-trends-ja-rikiddo-5y-main5`、5 語）と新規 8 run（7 語が系列、THC-O リキッドは系列なしで quarantine）に収蔵する。`docs/audits/gt-summary.json` は bare 化合物 13 + CBX のみを扱いリキッドを含まないため、リキッド run の特定は `docs/audits/g2-query-inventory.json`（クエリ照合）と `g4-storage-inventory.json`（成果物）、数値は各 run の `records_*.json` を正本とする。
- 残り 8 化合物（CBN・CRDH・CRDP・H4CBH・HHBD・HHCH・THCH・THC-O）の5年 run は本表には載せず、
  `docs/audits/gt-summary.json` の各エントリの `run_id` / `path` を正本とする。
- **THCNM（初回収集、2026-11-04）**: `20261104T115431Z-google-trends-thcnm-5y`（窓 `2021-10-31_2026-11-08`、262 週、
  観測範囲 2021-10-31 〜 2026-11-01、平均 0.9122、非ゼロ 3 週）。計画書は `metadata/plans/gt-5y-thcnm.json`。
  窓は reference time（2026-11-04T11:54:32Z）で nominal に解決される 5 年を週バケットグリッド（sunday start）に
  量子化した**宣言値**であり、collector が実施する窓ではない。非ゼロの 3 週はいずれも最終 3 週に集中する。
  **この系列は `docs/audits/gt-summary.json` に含まれない**（同レポートの化合物集合は公開ページを持つ 14 化合物で、
  THCNM は配布 slice 外）。数値の正本は run の `records_thcnm.json`。

**追加 15 語（2026-11-10 UTC 初回収集と再取得）**: 初回計画は各語1本（`metadata/plans/gt-5y-<term>-20261110.json`）、宣言窓は `2021-11-07_2026-11-15`（観測2021-11-07〜2026-11-08、262週）。初回は11/15を採用し、再取得13窓のうち5年の10-OH-HHC・THXE・THCAが別 run として採用され、現在14/15を採用している。未採用は CBGa（NO_DATA）のみ。これらの窓は `today 5-y` を reference time で nominal に解決した**近似**であり、収集時刻で解決される実際の境界は未検証。各系列は自分のピーク=100で、化合物間・run間で比較できない。

| 化合物 | run（`data/raw/google_trends/`） | 週数 |
|---|---|---:|
| CBC | `20261110T190804Z-google-trends-cannabinoid-raw-collection` | 262 |
| CBDV | `20261110T172137Z-google-trends-cannabinoid-raw-collection` | 262 |
| THCB | `20261110T191328Z-google-trends-thcb-5y` | 262 |
| THCP | `20261110T191412Z-google-trends-thcp-5y` | 262 |
| THCJD | `20261110T191816Z-google-trends-thcjd-5y` | 262 |
| THCPO | `20261110T191958Z-google-trends-thcpo-5y` | 262 |
| CBE | `20261110T192132Z-google-trends-cbe-5y` | 262 |
| HHCPO | `20261110T192310Z-google-trends-hhcpo-5y` | 262 |
| CBND | `20261110T192450Z-google-trends-cbnd-5y` | 262 |
| CBL | `20261110T192624Z-google-trends-cbl-5y` | 262 |
| CBP | `20261110T192943Z-google-trends-cbp-5y` | 262 |
| 10-OH-HHC | `20261110T235526Z-google-trends-10-oh-hhc-5y-retry` | 262 |
| THXE | `20261110T235617Z-google-trends-thxe-5y-retry` | 262 |
| THCA | `20261110T235706Z-google-trends-thca-5y-retry` | 262 |

- 数値の正本は各 run の `records_<term>.json` と [`metadata/data-catalog.json`](metadata/data-catalog.json)。**追加 15 語は `docs/audits/gt-summary.json` の化合物集合外**（同レポートは公開ページを持つ既存 14 化合物を扱う）。
- 先行失敗 run と、再取得で NO_DATA となった試行は catalog に入らず `.quarantine/` に残る。NO_DATA は0観測ではなく、既存 run を置き換えない。
- 13語バッチの初回は5年**9/13 adopted**、追加15語全体は**11/15**。再取得で3系列が加わり、現在は**14/15**。
- **候補形式27 query（2026-11-15）**: 各語1 plan。5年 window は `2021-11-14_2026-11-15`。当初 `(6aR,9R,10aS)-HHC` の一試行はwindow guardが `WINDOW_NOT_REPRESENTABLE` で停止した。`5b7d1d0` の窓整列後、同queryの3回はHTTP 429。試行記録の `execution.errors[].code` は collector がエラー文を payload として解釈した `PARSE_FAILED` で、HTTP 429 は payload 本文の記述に基づく。`(6aR,9S,10aS)-HHC` の5年1試行は`NO_DATA`。残る25 queryは2026-12-05に window `2021-12-05_2026-11-29`（同じ日曜グリッド近似）の plan `gt-5y-<slug>-20261205` で試行し、14 adopted・`NO_DATA` 10・HTTP 429 1（`Δ9-THCP`）。6検索トピックも同日に window `2021-12-05_2026-11-29` で6 query試行し、4 adopted・`NO_DATA` 2。失敗試行はquarantineに保持し、無応答を0系列にしない。

### 2.1.3 12ヶ月系列（週次 raw）

12ヶ月系列は登録63語のうち**31語が週次rawを持つ**（既存inherited baseline 21/63、2026-11-11登録6 topicは1/6 adopted、候補形式9/27）。候補形式の残る18 queryは`NO_DATA`。既存のTHC-OはGoogle Trendsが系列を返さない（NO_DATA）。追加15語の未採用8系列は最新再取得がすべてNO_DATA。
収集は `today 12-m` / geo JP、1 化合物 1 run、窓 [`metadata/windows/`](../../metadata/windows/)、
計画書 `metadata/plans/gt-12m-recollect-*.json`（追加 15 語は `gt-12m-<term>-20261110.json`）。値は各 run の `records_<term>.json` から算出:

| 化合物 | run（`data/raw/google_trends/`） | 観測範囲 | 週数 | 平均 | 非ゼロ週 |
|---|---|---|---:|---:|---:|
| CBD | `20261002T063821Z-google-trends-cbd` | 2025-09-28 〜 2026-09-27 | 53 | 46.8113 | 53 |
| THC | `20261002T063852Z-google-trends-thc` | 同 | 53 | 64.3774 | 53 |
| CBG | `20261002T063924Z-google-trends-cbg` | 同 | 53 | 62.8868 | 53 |
| HHC | `20261002T064008Z-google-trends-hhc` | 同 | 53 | 37.5660 | 32 |
| THCH | `20261002T064118Z-google-trends-thch` | 同 | 53 | 3.0000 | 3 |
| CBN | `20261002T081839Z-google-trends-cbn-12m` | 同 | 53 | 55.6226 | 53 |
| CRDP | `20261002T085022Z-google-trends-crdp-12m` | 同 | 53 | 22.2830 | 18 |
| HHCH | `20261002T094657Z-google-trends-hhch-12m` | 同 | 53 | 3.1321 | 2 |
| THCV | `20261023T161929Z-google-trends-thcv-12m` | 2025-10-19 〜 2026-10-18 | 53 | 1.8868 | 1 |
| H4CBH | `20261023T162128Z-google-trends-h4cbh-12m-r2` | 同 | 53 | 57.8868 | 51 |
| HHBD | `20261023T161921Z-google-trends-hhbd-12m` | 同 | 53 | 52.8491 | 37 |
| CRDH | `20261024T000000Z-google-trends-crdh-12m` | 2025-10-19 〜 2026-10-18 | 53 | 1.8868 | 1 |
| THCNM | `20261104T115425Z-google-trends-thcnm-12m` | 2025-11-02 〜 2026-11-01 | 53 | 4.4906 | 3 |
| CBX | `20261015T042853Z-google-trends-boundary-12m` | 2025-10-12 〜 2026-10-11 | 53 | 69.7736 | 53 |
| THC-O | （catalog せず）`20261023T162326Z-google-trends-thc-o-12m-r3` | — | — | — | — |

- 上の 14 行が**週次系列**（`data` 配列あり）。
- **CRDH の 12ヶ月系列**: `20261024T000000Z-google-trends-crdh-12m` の `records_crdh.json` に 53 週の週次系列がある
  （窓 2025-10-19 〜 2026-10-18。THCV・H4CBH・HHBD の 2026-10-23 再取得と同一窓）。旧 `20261008T102022Z-google-trends-crdh` の
  `records_crdh_12m.json`（`data_points` 53・`avg_12m` 1.9・`nonzero_weeks` 2 の記録値、週次系列なし）は証跡として残すが、
  正本は新 run の系列とし、旧記録値は引用しない。
- **THC-O は no data 応答**。本文は
  “Google Trends returned no data for the given terms and timeframe. Try a broader timeframe or different terms.”
  で、`errors[].code = NO_DATA`（parser の `no_data` 規則、`docs/specs/gt-boundary-verification.md` §4.4）として記録する。
  `status=failed` のため L1 は **quarantine** に置き catalog しない。すなわちこの欠測は「収集失敗」ではなく
  「**ソースが系列を返さない**」だが、パイプラインに「no data を採用記録として残す」状態が無いのが現状
  （`ISS-20261023-GT-006`）。0 観測ではない。
- 採用されなかった run（`PARSE_FAILED` / `NO_DATA`）は `.quarantine/` に残る（Git 管理外）。catalog には入らない。
- **公開ページの 12ヶ月平均は収蔵系列と一致しない**:

  | ページ | 記載の 12ヶ月平均 | 収蔵系列 |
  |---|---:|---|
  | `research_h4cbh.html` | 56 | 57.8868 |
  | `research_hhbd.html` | 33 | 52.8491 |
  | `research_thcv.html` | 3.1 | 1.8868 |
  | `research_thc-o.html` | 8.2 | 系列なし（NO_DATA） |

  12ヶ月ブロックは手書きで、`gt-summary --write` は 5年ブロックしか置換しない。数値の訂正と生成器追加は
  `ISS-20261023-GT-006`（本 doc はページを書き換えない。公開内容の変更は審査対象）。
- 既存の 3 バッチに追加 15 語の近似窓を加えて **4 つの窓**がある（2025-09-28〜 / 2025-10-19〜 / 2025-11-02〜 / 2025-11-09〜）。窓をまたいだ 12ヶ月同士の比較はしないこと。
- **THCNM（初回収集、2026-11-04）**: `20261104T115425Z-google-trends-thcnm-12m`（窓 `2025-11-02_2026-11-08`、
  観測範囲 2025-11-02 〜 2026-11-01、53 週、平均 4.4906、非ゼロ 3 週）。計画書は `metadata/plans/gt-12m-thcnm.json`。
  窓は reference time（2026-11-04T11:54:26Z）で nominal に解決される 12 ヶ月を週バケットグリッドに量子化した宣言値。
  非ゼロの 3 週はいずれも最終 3 週に集中する（この化合物の検索需要は観測期間の末尾で立ち上がっている）。
- 12ヶ月側には 5年側の [`docs/audits/gt-summary.json`](../../docs/audits/gt-summary.json) に相当する機械可読レポートが無い
  （`gt-summary --timeframe 12m` はレポートを出せるが `--write` は 5年のみ。`ISS-20261023-GT-006` §2）。

**追加 15 語（2026-11-10 UTC 初回収集と再取得）**: 初回計画は各語1本（`metadata/plans/gt-12m-<term>-20261110.json`）、宣言窓は `2025-11-09_2026-11-15`（観測2025-11-09〜2026-11-08、53週）。初回は6/15を採用し、13窓の再取得ではTHCA 12ヶ月が別 run として採用されたため、現在7/15を採用している。未採用8語（CBDV・THCB・THCJD・THCPO・HHCPO・CBGa・10-OH-HHC・THXE）の最新再取得は NO_DATA。CBDV・THCJD・THXE の先行 HTTP 429 run も保持する。窓は `today 12-m` を reference time で nominal に解決した**近似**であり、収集時刻で解決される実際の境界は未検証。各系列は自分のピーク=100で、化合物間・run間で比較できない。

| 化合物 | run（`data/raw/google_trends/`） | 週数 |
|---|---|---:|
| CBC | `20261110T172016Z-google-trends-cannabinoid-raw-collection` | 53 |
| THCP | `20261110T191350Z-google-trends-thcp-12m` | 53 |
| CBE | `20261110T192045Z-google-trends-cbe-12m` | 53 |
| CBND | `20261110T192357Z-google-trends-cbnd-12m` | 53 |
| CBL | `20261110T192538Z-google-trends-cbl-12m` | 53 |
| CBP | `20261110T192848Z-google-trends-cbp-12m` | 53 |
| THCA | `20261110T235641Z-google-trends-thca-12m-retry` | 53 |

- 数値の正本は各 run の `records_<term>.json` と [`metadata/data-catalog.json`](metadata/data-catalog.json)。**追加 15 語は `docs/audits/gt-summary.json` の化合物集合外**。
- 12ヶ月の再取得は9窓のうちTHCAを採用し、残る8件の NO_DATA は catalog に入らず `.quarantine/` に残る。先行 HTTP 429 run も保持し、失敗・NO_DATAを0観測へ変換しない。
- 13語バッチの初回は12ヶ月**5/13 adopted**、追加15語全体は**6/15**。再取得で1系列が加わり、現在は**7/15**。
- **候補形式27 query（2026-11-15）**: 27 query IDを28回試行（`(6aR,9R,10aS)-HHC` の句読点parser修正後retryを含む）。9 runがadopted、18が`NO_DATA`でquarantine。修正前parse failureも保持し、採用retryのpayloadとbyte-identicalである。宣言窓は `2025-11-09_2026-11-15` だが、新規採用系列は54週で最終観測日が2026-11-15、inherited baseline 21系列は53週で最終観測日2026-11-08。境界差を明記し、これらを同一バケット範囲の比較可能系列とは扱わない。

### 2.1.4 5年の共通スケール（週次、`compare_terms`）

5年の単独系列は各語のピーク=100 に正規化されるため、化合物間比較ができない（`ISS-20261023-GT-009`）。
そこで `compare_terms` で**アンカー（CBD, THC）を含む 4 セット**を取得し、共通スケールの週次系列を持たせた。

| セット | run（`data/raw/google_trends/`） | 語 | 平均（共通スケール） |
|---|---|---|---|
| A | `20261023T171700Z-google-trends-5y-common-scale-setA` | CBD, THC, CBG, HHC, THCV | CBD 33 / THC 5 / CBG 1 / HHC 2 / THCV 0 |
| B | `20261023T171709Z-google-trends-5y-common-scale-setB` | CBD, THC, THCH, CBN, CRDH | CBD 33 / THC 5 / THCH 2 / CBN 5 / CRDH 0 |
| C | `20261023T171717Z-google-trends-5y-common-scale-setC` | CBD, THC, CRDP, H4CBH, HHBD | CBD 33 / THC 5 / CRDP 0 / H4CBH 0 / HHBD 0 |
| D | `20261023T171726Z-google-trends-5y-common-scale-setD` | CBD, THC, HHCH, THC-O | CBD 33 / THC 5 / HHCH 1 / THC-O 0 |

- 窓は `2021-10-17_2026-10-18`（262 週）、geo JP、`today 5-y`。計画書は `metadata/plans/gt-5y-common-scale-set{A..D}.json`。
- **この 4 セットは現行被覆ではなく歴史観測**（§2.1.6）。ポリシー `gt-5y-common-scale-cbd-thc` の
  現行窓は `2021-10-31_2026-11-08` で、その窓の再収集計画は
  `metadata/plans/gt-5y-common-scale-current-set{A..D}.json`。旧窓の 4 run は
  `legacy_out_of_scope` として残し、現行窓の被覆には数えない。
- **アンカー（CBD 33・THC 5）が 4 セットで一致**しているので、セット間を橋渡しできる（各語はアンカー経由で同じスケールに載る）。
- 成果物は verbatim `payload.json` + 共通スケール文書 `comparison_<terms>.json`（schema `google-trends-comparison-v1`）。
- **単独系列の平均とは比較しない**（別の正規化）。化合物間比較はこの共通スケール内でのみ行う。
- 平均が 0 の語（THCV・CRDH・CRDP・H4CBH・HHBD・THC-O）は、262 週のうち非ゼロがごく少ない語である。0 観測ではない。
- **追加 15 語には共通スケール（`compare_terms`）run が無い**。追加語の単独系列の値を、既存の共通スケール値や他化合物の単独系列と比較しない。比較が必要な場合は、アンカー CBD/THC を含む別 plan を §2.1.6 のポリシーで収集する。

#### 製品語リキッドの共通スケール（2026-12-24、`ISS-20261024-GT-012`）

リキッド製品語のうち旧 13 化合物の 13 語（`CBD リキッド` 〜 `CRDH リキッド`）を対象に、5年・12ヶ月の共通スケールを収集した。オイルは対象外、2026-11-11/15 に登録した liquid 48 本もこの cycle の対象外である。対象は `query-design.json` の `compound_set.included_query_ids` に明示した active `product_liquid` 13 query で、`query_intent_id = product_liquid` により required 集合を導出する。

- **5年（`gt-5y-common-scale-product-liquid-cbd-thc`、窓 `2021-12-19_2026-12-20`、262 週）**: ポリシーのアンカー `CBD リキッド` / `THC リキッド` に加え、全セット共通の co-anchor `HHC リキッド` を各 plan で宣言した 5 セット。初回の 4 セット（`20261224T081152Z-...-5y-setA` 等）では `HHC リキッド` が 2022-03-06 に 100 となり、HHC を含む setB の CBD/THC アンカー（26 / 4）が HHC を含まない他セット（34 / 6）と一致しなかった。この 4 run は raw に保持し、現行の被覆・処理層には使わない。5 セットの平均（共通スケール）は CBD 26 / THC 4 / HHC 3、CBG 0・CBN 1・THCV 0・THC-O 0・THCH 3・H4CBH 0・HHBD 0・HHCH 1・CRDP 0・CRDH 0。

| セット | run（`data/raw/google_trends/`） | 語 |
|---|---|---|
| A | `20261224T081556Z-google-trends-product-liquid-5y-hhc-setA` | CBD リキッド, THC リキッド, HHC リキッド, CBG リキッド, CBN リキッド |
| B | `20261224T081605Z-google-trends-product-liquid-5y-hhc-setB` | CBD リキッド, THC リキッド, HHC リキッド, THCV リキッド, THC-O リキッド |
| C | `20261224T081613Z-google-trends-product-liquid-5y-hhc-setC` | CBD リキッド, THC リキッド, HHC リキッド, THCH リキッド, H4CBH リキッド |
| D | `20261224T081621Z-google-trends-product-liquid-5y-hhc-setD` | CBD リキッド, THC リキッド, HHC リキッド, HHBD リキッド, HHCH リキッド |
| E | `20261224T081629Z-google-trends-product-liquid-5y-hhc-setE` | CBD リキッド, THC リキッド, HHC リキッド, CRDP リキッド, CRDH リキッド |

- **12ヶ月（`gt-12m-common-scale-product-liquid-cbd-thc`、窓 `2025-12-21_2026-12-20`、53 週）**: アンカー `CBD リキッド` / `THC リキッド` の 4 セット。平均（共通スケール）は CBD 53 / THC 1 / CBN 1、他の語は 0。

| セット | run（`data/raw/google_trends/`） | 語 |
|---|---|---|
| A | `20261224T081227Z-google-trends-product-liquid-12m-setA` | CBD リキッド, THC リキッド, CBG リキッド, CBN リキッド |
| B | `20261224T081235Z-google-trends-product-liquid-12m-setB` | CBD リキッド, THC リキッド, HHC リキッド, THCV リキッド, THC-O リキッド |
| C | `20261224T081243Z-google-trends-product-liquid-12m-setC` | CBD リキッド, THC リキッド, THCH リキッド, H4CBH リキッド, HHBD リキッド |
| D | `20261224T081251Z-google-trends-product-liquid-12m-setD` | CBD リキッド, THC リキッド, HHCH リキッド, CRDP リキッド, CRDH リキッド |

- **アンカー検証**: 12ヶ月は CBD リキッド・THC リキッドの週次系列が 4 セットで完全一致した。5年は CBD リキッド・HHC リキッドが 5 セットで完全一致し、THC リキッドは 261/262 週で一致した（D/E の最終週のみ 2 対 1。Google Trends の整数丸めによる非決定性で、平均は全セット 4 で一致）。この差は選別・補正せず、非決定性として記録する。
- **旧 12ヶ月製品語セット（JA1〜JA4、アンカー `CBX リキッド` / `CBD リキッド`、2026-10-12）は legacy** として保持し、現行 12ヶ月セットと直接比較しない。5年と 12ヶ月も別の共通スケールであり、相互に比較しない。
- **処理層**: `cannabinoid-platform-trends` の `trend_observations.csv` には、上記の現行 run の `average_interest` だけを `common_scale_relative_interest_mean_5y` / `common_scale_relative_interest_mean_12m` として載せる。単独系列、他 timeframe、YouTube の値と混ぜない。

### 2.1.5 表記ゆれ（THCO / THCO リキッド）の別観測

THC-O の canonical text は変えず、表記ゆれを `metadata/queries/query-variants.json`
に登録する。2026-11-04（owner 決定）に次の 4 run を、canonical の `query_id` の
まま variant text を送って収集した。

| variant text | query_id（canonical） | variant_id | run（`data/raw/google_trends/`） | モード | 窓 | 観測範囲 | 週数 | 非ゼロ週 |
|---|---|---|---|---|---|---|---:|---:|
| `THCO` | `thc-o-general-ja` | `thc-o-general-no-hyphen` | `20261104T135330Z-google-trends-thc-o-general-thco-12m` | 12ヶ月 | `2025-11-02_2026-11-08` | 2025-11-02 〜 2026-11-01 | 53 | 3 |
| `THCO` | `thc-o-general-ja` | `thc-o-general-no-hyphen` | `20261104T135339Z-google-trends-thc-o-general-thco-5y` | 5年 | `2021-10-31_2026-11-08` | 2021-10-31 〜 2026-11-01 | 262 | 90 |
| `THCO リキッド` | `thc-o-liquid-ja` | `thc-o-liquid-no-hyphen` | `20261104T135345Z-google-trends-thc-o-liquid-thco-12m` | 12ヶ月 | `2025-11-02_2026-11-08` | 2025-11-02 〜 2026-11-01 | 53 | 1 |
| `THCO リキッド` | `thc-o-liquid-ja` | `thc-o-liquid-no-hyphen` | `20261104T135350Z-google-trends-thc-o-liquid-thco-5y` | 5年 | `2021-10-31_2026-11-08` | 2021-10-31 〜 2026-11-01 | 262 | 23 |

- 経路は §2.1 と同じ `make collect`（`collect --live`、google-trends-mcp 0.1.1、
  geo `JP`）。計画書は `metadata/plans/gt-{12m,5y}-thc-o-{general,liquid}-thco-spelling.json`。
- **1 variant × 1 timeframe = 1 run**。run の `query_provenance` は canonical の
  `query_id` と variant の `submitted_query` を別フィールドで保持する
  （例 `{"query_id": "thc-o-general-ja", "submitted_query": "THCO"}`）。
  異なる表記の系列を合算・平均・置換しない。値は各 run の単独正規化（その run の
  ピーク = 100）である。
- **canonical は不変**: `THC-O` の 12ヶ月は Google Trends が no data を返した状態
  （`ISS-20261023-GT-006`）、5年は `20261014T204904Z-google-trends-cannabinoid-multi-trends`
  （262 週・非ゼロ 19 週）が正本。variant の run はどちらの代用でもない。
- **処理層での分離**: `processing.gt_statistics.find_run` は record の `keyword` が
  化合物名と**完全一致**するものだけを選び、`リキッド` を含む製品語は除外する。
  `THCO` / `THCO リキッド` の record は `THC-O` の候補にならない。本変更では
  `docs/audits/gt-summary.json` も公開ページも再生成していない。したがって
  canonical の 5年サマリ・12ヶ月の no data 記載・被覆数（§1.3）は従来のまま。
- 登録は「同じ意味を意図する表記候補」であり、検索結果の同等性を主張しない。
  例えば 5年の非ゼロ週が canonical 19・variant 90 と異なるのは、2 つの異なる
  検索文字列の観測値であり、canonical 系列の修正ではない。`THCO` は後述のとおり
  別物質（tetrahydrocannabiorcol）の話題も拾い得るので、差を「表記だけの違い」と
  解釈しない。
- 窓は canonical の 5年 run（`2021-10-10 〜 2026-10-11` 等）と異なる。窓をまたいだ
  数値比較はしない（§4.2）。
- 12ヶ月・5年の variant run はいずれも raw のみで、`docs/audits/gt-summary.json`
  の化合物集合（公開ページの 14 化合物）には入らない。

**証拠（2026-11-04）**: `THCO` を `THC-O` の表記ゆれとして登録する根拠は、PubMed 37466480 が
tetrahydrocannabinol-O-acetate の口語名として `THCO` を記録していること、PubChem CID 198013 が
Tetrahydrocannabinol acetate（別名 `THC-O-ACETATE`、CAS 23132-17-4、`C23H32O3`）のレコードで
あること、PubMed 37381980 / 36508081 が `THC-O-Acetate` 表記を用いることである。証拠 ID は
`metadata/provenance/evidence-registry.json`。

**同一性の留保（重要）**: `THCO` は Δ8-THCO / Δ9-THCO（tetrahydrocannabiorcol、CAS 22972-64-1 /
22972-65-2、`C17H22O2`、Cayman Chemical 33762 / 33763）にも使われる**別物質の表記**である。
アセテート体（`C23H32O3`）と tetrahydrocannabiorcol（`C17H22O2`）は別物質で、Δ8 / Δ9 の 2 異性体も
ある。したがって `THCO` という検索文字列は単一の CAS にも単一の構造にも対応せず、variant run の
観測値は「送信した文字列の検索需要」であって含有物質の同定ではない。taxonomy の `compound_thc_o`
に CAS / ChEBI / Wikidata / PubChem の exactMatch を追加しない（ISS-20261104-TAX-029、
`docs/provenance/compound-taxonomy.md`）。

### 2.1.6 共通スケール比較の必須アンカー（CBD / THC）

Google Trendsの単独系列は各語のピーク=100に正規化されるため、化合物間で値を比べられない。
化合物間比較は、同じ`compare_terms`要求にアンカーCBD・THCを含む共通スケールでのみ行う。
この規則は`metadata/query-design.json`の`comparison_scales`に宣言し、計画・収集・採用で検証する。

- 正本ポリシー `gt-5y-common-scale-cbd-thc`: anchor query `cbd-general-ja` /
  `thc-general-ja`、anchor term `CBD` / `THC`、request `compare_terms` /
  `geo=JP` / `locale=ja` / `today 5-y`、window `2021-10-31_2026-11-08`（owner 決定 B）。
  旧窓 `2021-10-17_2026-10-18` の setA〜D は legacy として残し、現行窓の被覆に数えない。
- 製品語用ポリシー `gt-5y-common-scale-product-liquid-cbd-thc` と
  `gt-12m-common-scale-product-liquid-cbd-thc`（2026-12-24、owner 決定）は、
  anchor を `CBD リキッド` / `THC リキッド`、`compound_set.query_intent_id =
  product_liquid`、`included_query_ids` で旧 13 語に限定する。5年は観測最大語
  `HHC リキッド` を全 plan の共通 co-anchor に含める。監査は両ポリシーとも
  required 13 / missing 0 を報告する。
- 必須化合物集合は `metadata/queries/query-registry.json` の active
  `compound_general` クエリを権威とする。化合物を追加すれば自動的に必須になる。
  除外は `excluded_compound_ids` に理由付きで宣言する。`query_intent_id` と
  `included_query_ids` を宣言するポリシーは、その intent と選択 query を required
  集合とする。
- **収集前**: `make gate-plan PLAN=<plan>` は、`common_scale` で両アンカーが
  同一要求に無い場合、geo / timeframe / window / locale がポリシーと一致しない
  場合、宣言のない複数語 plan の場合に停止する。単独系列 plan は許可するが
  `single_series`（非比較）として記録する。
- **収集後 / 採用**: L1 は、宣言済み run の request と comparison artifact の
  両方にアンカーがあり、window / request metadata が一致することを検証する。
  宣言のない comparison-shaped run は legacy warning として残し、raw は変更しない。
- **監査**: `make audit-comparison-scale` がポリシーごとの missing anchor sets /
  compound coverage を報告する。比較に使えない run は `not_comparable_runs`、
  要求条件（geo / timeframe / window）がポリシーの外にある run は
  `out_of_scope_runs`、アンカーはあるが宣言前の run は `legacy_undeclared_runs`
  として別々に出す。`ARGS=--require-complete` で missing compound を失敗にする。

**THCNM の現状**: 5年の単独系列（`20261104T115431Z-google-trends-thcnm-5y`）に加え、アンカー付き common-scale run が catalog にある。5年は `20261104T174040Z-google-trends-cannabinoid-raw-collection`（CBD + THC + THCNM、窓 `2021-10-31_2026-11-08`、262 週）、12ヶ月は `20261104T175032Z-google-trends-cannabinoid-raw-collection`（53 週）、3ヶ月は `20261104T175220Z-google-trends-cannabinoid-raw-collection`（93 日）。現行窓の setD（`20261104T195136Z-google-trends-cannabinoid-raw-collection`）も THCNM を含む。個別の適合判定は `make audit-comparison-scale` を正本とする。

**CBXの所有移管とbridge（2026-11-04）**: CBXのGoogle Trends raw 8 runを`cbx-search-trends`から本studyへ移管した。移管は新規観測ではなく、run ID・payload bytes・hashを保持した再採用である。移管 declarationは`20261104-cbx-google-trends-ownership-cannabinoid-raw-collection.json`に記録し、旧study側のGoogle Trends rawは削除した。

さらに、CBX+CBD+THCを同一`compare_terms` requestで12ヶ月・5年各1 run取得した。bridgeは単独系列を合成したものではなく、同一run内の共通スケール値である。既存のsingle-term seriesや5年set A-Dは変更しない。5年bridgeは既存set A-Dと窓が異なるため、同一スケールとは主張しない。

| モード | run | 観測範囲 | 平均（共通スケール） |
|---|---|---|---|
| 12ヶ月 | `20261104T165149Z-google-trends-cannabinoid-raw-collection` | 2025-11-02〜2026-11-01 | CBX 8 / CBD 46 / THC 12 |
| 5年 | `20261104T165155Z-google-trends-cannabinoid-raw-collection` | 2021-10-31〜2026-11-01 | CBX 4 / CBD 33 / THC 5 |

**legacy**: 既存set A-Dや12ヶ月比較setは、新ポリシー導入前のlegacyとして報告しrawは変更しない。

### 2.2 X (Twitter)
CBX は化合物集合には含まれていたが、Google Trends raw は [`datasets/cbx-search-trends/`](../cbx-search-trends/) にあった。2026-11-04 の owner 決定で **CBX の Google Trends raw の所有をこの study へ移す**（[`ISS-20261024-COL-016`](../../docs/issues/active/30-production-collection-expansion/20261024_p2_cbx-in-scope.md)）。移管は「観測のやり直し」ではなく「同じ run の再採用」である。

#### 移管した run

`cbx-search-trends/data/raw/google_trends/` にあった 8 run が対象。移管後は同ディレクトリに Google Trends raw は無く、この study の `data/raw/google_trends/` が唯一の所在になる。

| run id | 移管の方法 | 移管前の状態 |
|---|---|---|
| `20261015T042845Z-google-trends-boundary-1m` | `staging-declaration-v1` で run_metadata を再発行（run id・payload バイト不変） | 現行契約（manifest あり） |
| `20261015T042849Z-google-trends-boundary-3m` | 同上 | 同上 |
| `20261015T042853Z-google-trends-boundary-12m` | 同上 | 同上（12ヶ月の正本） |
| `20261015T042857Z-google-trends-boundary-5y` | 同上 | 同上（5年の正本） |
| `20261001T115959Z-google-trends-cbx-rikiddo` | ディレクトリを `git mv`（ファイルバイト不変） | 凍結 legacy（manifest なし、catalog 外） |
| `20261001T121949Z-google-trends-h4cbh-hhbd` | 同上 | 同上 |
| `20261001T132500Z-google-trends-disambiguated` | 同上 | 同上（`run_metadata.run_id` は `disambiguated_queries`） |
| `20261001T135424Z-google-trends-variance-check` | 同上 | 同上（`run_metadata.run_id` は `variance_check`） |

- **宣言**: [`20261104-cbx-google-trends-ownership-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261104-cbx-google-trends-ownership-cannabinoid-raw-collection.json)。再発行した 4 run は `environment.ownership_migration` に `previous_study_id` / `previous_study_run_id` / 移管前 path / 移管前 `run_metadata.json` と `artifact-manifest.json` の SHA-256 / 移管前 `code_commit` を記録し、`is_new_observation: false` を明示する。payload（`mcp-tool-result.json`）と `records_cbx.json` は移管前と同一バイトで、SHA-256 も一致する。
  - 宣言の `artifacts[].source` は**移管前の path** である。移管後はそこにファイルが無いので、この宣言は handover の記録であって再実行可能な staging 入力ではない。バイトの同一性は採用済み run の manifest と宣言の `source_artifacts[].sha256` で照合する（両者は一致する）。
  - 宣言の SHA-256 は各 run の `environment.handover.declaration_sha256` に固定されている。移管の記録を後から書き換えるとこの照合が切れるので、宣言は事実の記録として扱い、編集しない。
- **移管で変わらないもの**: run id、payload / 系列のバイト、窓、観測範囲、要求パラメータ、値。
- **移管で変わるもの**: `study_id`（`cbx-search-trends` → `cannabinoid-raw-collection`）、再発行した `artifact-manifest.json`（`derived_from` は宣言経路が表現できないため入らない。移管前の manifest は Git 履歴に残る）、`environment.code_commit`（移管を実行した commit。収集時の commit は `ownership_migration.previous_code_commit`）。
- **legacy 4 run の `run_metadata.json` は収集時の `study_id` のまま**（raw は不変）。manifest が無いため catalog にも入らない。同じ扱いは旧 `cannabinoid-multi-trends` の run でも使っている。

#### bridge（CBX + CBD + THC の共通スケール）

単独系列は各語のピーク=100 に正規化されるので、CBX を化合物間比較に載せるには同じ run でアンカーと一緒に測る必要がある。そこで **CBX + CBD + THC を 1 リクエストの `compare_terms`** で、12ヶ月・5年を各 1 run 収集した。**単独系列の平均を合成・平均して作った値ではない**。

| モード | run（`data/raw/google_trends/`） | `query_id` | 窓 | 観測範囲 | 週数 | 平均（共通スケール） |
|---|---|---|---|---|---:|---|
| 12ヶ月 | `20261104T165149Z-google-trends-cannabinoid-raw-collection` | `comparison-cbx-bridge` | `2025-11-02_2026-11-08` | 2025-11-02 〜 2026-11-01 | 53 | CBX 8 / CBD 46 / THC 12 |
| 5年 | `20261104T165155Z-google-trends-cannabinoid-raw-collection` | `comparison-cbx-bridge` | `2021-10-31_2026-11-08` | 2021-10-31 〜 2026-11-01 | 262 | CBX 4 / CBD 33 / THC 5 |

- 経路は §2.1 と同じ `make collect`（`collect --live`、google-trends-mcp 0.1.1、geo `JP`）。計画書は `metadata/plans/gt-{12m,5y}-cbx-bridge.json`、語は両方とも `CBX` / `CBD` / `THC`。`query_id` は両方とも `comparison-cbx-bridge`（query registry は語の集合と意図を登録し、timeframe は登録しない。単独系列の `cbd-general-ja` と同じ規則）。
- 成果物は verbatim `payload.json` + 共通スケール文書 `comparison_cbx-cbd-thc.json`（schema `google-trends-comparison-v1`）。
- **単独系列の CBX 平均（12ヶ月 69.7736・5年 48.3244）と bridge の値（12ヶ月 8・5年 4）は別の正規化**。両者を比べない・合成しない。単独系列の平均は化合物間でも比べない（§2.1.2・§2.1.3）。
- **5年 bridge の窓は既存 setA〜D（`2021-10-17_2026-10-18`）と 2 週ずれる**（`2021-10-31` 〜 `2026-11-01`。`today 5-y` を 2026-11-04 に解決した結果）。アンカーは setA〜D と同じ整数値（CBD 33 / THC 5）だが、窓が違うので「同じスケールに載った」とまでは主張しない。bridge 内の CBX / CBD / THC の比較は同一 run 内なので有効。
- **12ヶ月 bridge に対応する既存の CBX 入り比較セットは無い**（12ヶ月の比較セットは CBX を含まない）。したがって 12ヶ月の CBX はこの bridge だけが共通スケール値を持つ。
- **canonical の単独系列は変えない**：CBX の 5年・12ヶ月単独系列、`docs/audits/gt-summary.json` の CBX エントリ、他の 14 化合物の系列はいずれも従来のまま。bridge は別 run・別文書である。
**legacy の扱い**: 5年 setA〜D（旧窓 `2021-10-17_2026-10-18`）は CBD/THC を含むが、
ポリシーの現行窓の外にあるため `legacy_out_of_scope`。新規準拠とも現行窓の被覆とも
扱わない（raw は書き換えない）。共通スケールとしては有効なので
`not_comparable_runs` には入れず、`out_of_scope_runs` として別に報告する。
宣言を持たないが、要求条件とアンカーが一致する run は
`legacy_undeclared_anchored`（比較可能・未宣言）として `legacy_undeclared_runs`
に報告する。
12ヶ月の legacy comparison sets も同じく範囲外（`legacy_out_of_scope`）だが、
アンカー欠落は監査の `legacy_missing_anchor_sets` に残る。raw は書き換えない。

**現行窓の被覆**: 現行窓 `2021-10-31_2026-11-08` の setA〜D と THCNM anchored run は catalog にあるが、必須化合物集合は `metadata/queries/query-registry.json` の active `compound_general` クエリ（追加 15 語を含む）で決まる。追加 15 語には共通スケール run が無いため、全語を覆ってはいない。個別の被覆数・missing の判定は `make audit-comparison-scale` の出力を正本とし、本 doc は固定値を置かない。

### 2.2 X (Twitter)

**対象範囲:** 本 study の登録 63 トピックすべてを X の coverage target に含める。各 topic に登録された `compound_general` query text(s) を検索語として用いる共通の source-level 設計で、topic ごとに固有の方法論を作らない。既存の 7 語は過去の実行記録で、残る 56 語は設計に含まれるが **未実施**である。この状態は本 study の X coverage に限り、`cannabinoid-social-trends` 等の別 study の X run を自動的に割り当てない。

この設計範囲の追加だけでは収集計画は作成されず、live collection も許可されない。各実行前に観測期間、`maxPages`、Actor 条件、保存・保持方針を plan に記録する。`product_liquid` は YouTube の primary intent であり、X では追加せず、canonical compound term のみを用いる。

**ツール:** Apify Actor `cPYLH3QT9GyzKhB4S` (patient_discovery/twitter-search)

**パラメータ:**
- section: `latest`
- maxPages: 2-3（キーワードに依存）
- query: `{keyword} since:2026-09-01 until:2026-10-01`

**既存の収集実績（7語）:**

| キーワード | maxPages |
|-----------|----------|
| CBD | 3 |
| THC | 3 |
| CBG | 2 |
| HHC | 2 |
| THCV | 2 |
| THC-O | 2 |
| THCH | 2 |

**注意事項:**
- シャドウバンの可能性（THC 等の敏感キーワード）
- 0 件でも observed_zero として記録
- 集計件数ではなく `records.json` の実レコード数で確認する

**CBD の追加 3 run（2026-10-08、`data/raw/x/`）:**

| run | `records.json` 行 | 備考 |
|---|---:|---|
| `20261008T165031Z-x-cbd-1year` | 0 | `status: SUCCEEDED` の 0 件（observed_zero） |
| `20261008T165122Z-x-cbd-1m` | 60 | |
| `20261008T165330Z-x-cbd-latest10` | 200 | |

- 3 run とも `run_metadata.json` に収集条件（クエリ・`maxPages`・窓）の記録が無く、実行状態の 3 項目だけを持つ。
  run-id から読める以上の条件を推定しない。

### 2.3 YouTube

**ツール:** Apify Actor `h7sDV53CddomktSi5` (`streamers/youtube-scraper`)

**クエリ設計（study が宣言）**: [`metadata/query-design.json`](metadata/query-design.json) の `youtube-liquid-only-primary`。

- **primary**: `<compound> リキッド`（`product_liquid`）のみ。**1 run 1 クエリ**。
- **primary 外**: 裸の化合物語（`compound_general`）など。raw / catalog に保持してよいが、primary coverage に数えない。
- 理由: (a) Actor input に geo filter はない、(b) 日本語の製品語「リキッド」が検索語ベースで日本市場向け製品コンテンツを近似的に絞り込む、(c) これは geo 保証ではない。裸の化合物語は (b) を持たず、日本語製品コンテンツに限定されないため primary 外。
- **「化合物語と製品語を必ず対で取る」規則はこの study にはない。** 裸の `HHC` run は保持された out-of-scope 証跡であり、`HHC リキッド` の必須 companion ではない。

現行の読み取り専用YouTube被覆監査はadopted raw **59 run**（primary 58 + retained 1）を報告する。primaryはliquid-only `<compound> リキッド` の**58 run / 56化合物**、required primary queryは**64本中57本にadopted run**がある。`compound_thcnm` は2 query（`thcnm-liquid-ja` = `THCNM リキッド`、`tha-liquid-ja` = `THA リキッド`）を持ち、両方に各1 runがある。未被覆7 queryの内訳は2026-11-15候補形式の`NO_VIDEOS`7本（HHC 6形式と`Δ7-THC`）である。候補形式27 queryは20 adopted / 7 `NO_VIDEOS`で、未試行は0。2026-12-06 の15 query batchで8 query（6検索トピック、`thca-liquid-ja`、`delta6a-7-thc-liquid-ja`）を追加採用し、7 queryは`NO_VIDEOS` markerのまま未採用（0観測ではない）。監査は化合物被覆56/63、query被覆57/64、`partial_compounds=0`、`missing_compounds=7`、`retained_out_of_scope=1`、`violations=0`を報告する。batch開始時点はadopted raw **51 run**（primary 50 + retained 1）、化合物48/63、query 49/64、`missing_compounds=15`だった。CBE 331（3/354 actor requests失敗）とCBL 269（5/296失敗）は**partial**であり、完全なcensusではない。13語のリキッドが測るのはownerの表記に一致する検索文字列であり、物質の同定ではない。`CBE`はcannabielsoinと同定済みだが、系列自体は文字列一致サンプルであり、各動画の内容を保証しない。

**checkout と catalog の差**: YouTube raw は machine-local・Git非追跡。11-10追加14 run、2026-11-15候補形式のadopted 19 run、2026-12-06追加8 runのrawはこのcheckoutにあるが、歴史的18 runのpayloadはcloneに含まれない。候補形式19 runと2026-12-06追加8 runのdeclaration / catalog / manifestは突合済みだが、現在のcatalog更新は未commitである。現在も未採用の7 query（HHC 6形式と`Δ7-THC`）は2026-12-06 batchでも各1件の`NO_VIDEOS` markerで、adopted raw directory・catalog entryを持たない。rawの有無は被覆判定（`make audit-youtube-coverage`）に影響しない。

`metadata/query-design.json` は required primary query と安定した被覆ルールを定める。run 状態は保持せず、現在の adopted 被覆は `make audit-youtube-coverage`（query registry + catalog / declarations）を正本とする。

- **2 本の required primary query を持つ化合物がある**（現状は THCNM だけ）。被覆は**クエリ単位と化合物単位**の両方で報告する: クエリは自身の `query_id` の adopted run が 1 本以上あれば被覆、化合物は自身の required primary query が**全部**揃って初めて完了、一部だけなら `partial`、零本なら `missing`。run は自分の `query_id` しか被覆せず、兄弟クエリの代替にならない（件数も合算しない）。`make audit-youtube-coverage` はこの規約で `compound_coverage` を出し、THCNM は `primary coverage 2/2` と表示する。
  THA は `compound_thcnm` の**別名・商業名**（別物質ではない）であり、2 本のクエリは 2 つの検索文字列を測るもので、2 物質を測るものではない（`ISS-20261104-TAX-028`）。

- **THCNM の 2 クエリは 2026-11-04 に各 1 run で実行した**（同一 Actor・同一入力条件）。`THCNM リキッド` は 30 件（`20261104T120627Z-youtube-cannabinoid-raw-collection`）、`THA リキッド` は 311 件（`20261104T120805Z-youtube-cannabinoid-raw-collection`）で、両方 SUCCEEDED。件数差はクエリ文字列の違いに由来し、統合・合算しない。宣言は [`20261104-youtube-thcnm-tha-liquid-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261104-youtube-thcnm-tha-liquid-cannabinoid-raw-collection.json)。

| 区分 | 検索語 | `query_id` | `intent_id` | `date_filter` | 件数 | 観測窓（UTC、`end_exclusive`） | run |
|---|---|---|---|---|---:|---|---|
| primary | `HHBD リキッド` | `hhbd-liquid-ja` | `product_liquid` | `all` | 224 | 2020-09-30 〜 2026-10-06 | `20261010T141947Z-youtube-cannabinoid-raw-collection` |
| primary | `H4CBH リキッド` | `h4cbh-liquid-ja` | `product_liquid` | `all` | 395 | 2020-10-01 〜 2026-10-02 | `20261010T143430Z-youtube-cannabinoid-raw-collection` |
| primary | `CBD リキッド` | `cbd-liquid-ja` | `product_liquid` | `all` | 456 | 2014-11-17 〜 2026-10-10 | `20261010T144422Z-youtube-cannabinoid-raw-collection` |
| primary | `CBN リキッド` | `cbn-liquid-ja` | `product_liquid` | `all` | 468 | 2008-08-01 〜 2026-09-24 | `20261010T145729Z-youtube-cannabinoid-raw-collection` |
| primary | `CRDH リキッド` | `crdh-liquid-ja` | `product_liquid` | `all` | 352 | 2022-09-29 〜 2026-09-12 | `20261010T164917Z-youtube-cannabinoid-raw-collection` |
| primary | `CBD リキッド` | `cbd-liquid-ja` | `product_liquid` | `year` | 393 | 2025-10-11 〜 2026-10-10 | `20261011T191902Z-youtube-cannabinoid-raw-collection` |
| primary | `HHC リキッド` | `hhc-liquid-ja` | `product_liquid` | `all` | 412 | 2013-06-25 〜 2026-09-20 | `20261101T091646Z-youtube-cannabinoid-raw-collection` |
| primary | `HHCH リキッド` | `hhch-liquid-ja` | `product_liquid` | `all` | 138 | 2012-04-09 〜 2026-10-18 | `20261101T105037Z-youtube-cannabinoid-raw-collection` |
| primary | `THCH リキッド` | `thch-liquid-ja` | `product_liquid` | `all` | 240 | 2011-06-07 〜 2026-09-15 | `20261101T105058Z-youtube-cannabinoid-raw-collection` |
| primary | `CBG リキッド` | `cbg-liquid-ja` | `product_liquid` | `all` | 219 | 2017-05-17 〜 2026-10-18 | `20261101T111408Z-youtube-cannabinoid-raw-collection` |
| primary | `CRDP リキッド` | `crdp-liquid-ja` | `product_liquid` | `all` | 433 | 2016-06-18 〜 2026-10-18 | `20261101T111429Z-youtube-cannabinoid-raw-collection` |
| primary | `THC リキッド` | `thc-liquid-ja` | `product_liquid` | `all` | 435 | 2009-05-01 〜 2026-10-30 | `20261101T111450Z-youtube-cannabinoid-raw-collection` |
| primary | `THC-O リキッド` | `thc-o-liquid-ja` | `product_liquid` | `all` | 388 | 2015-10-30 〜 2026-11-01 | `20261101T112513Z-youtube-cannabinoid-raw-collection` |
| primary | `THCV リキッド` | `thcv-liquid-ja` | `product_liquid` | `all` | 435 | 2011-08-15 〜 2026-10-15 | `20261101T112534Z-youtube-cannabinoid-raw-collection` |
| primary | `CBX リキッド` | `cbx-liquid-ja` | `product_liquid` | `all` | 329 | 2010-03-19 〜 2026-10-28 | `20261101T112555Z-youtube-cannabinoid-raw-collection` |
| primary | `THCNM リキッド` | `thcnm-liquid-ja` | `product_liquid` | `all` | 30 | 2017-11-30 〜 2026-11-03 | `20261104T120627Z-youtube-cannabinoid-raw-collection` |
| primary | `THA リキッド` | `tha-liquid-ja` | `product_liquid` | `all` | 311 | 2012-01-17 〜 2026-11-05 | `20261104T120805Z-youtube-cannabinoid-raw-collection` |
| primary | `CBC リキッド` | `cbc-liquid-ja` | `product_liquid` | `all` | 358 | 2007-07-19 〜 2026-11-11 | `20261110T170316Z-youtube-cannabinoid-raw-collection` |
| primary | `CBDV リキッド` | `cbdv-liquid-ja` | `product_liquid` | `all` | 112 | 2016-02-14 〜 2026-11-05 | `20261110T171742Z-youtube-cannabinoid-raw-collection` |
| primary | `THCB リキッド` | `thcb-liquid-ja` | `product_liquid` | `all` | 209 | 2006-10-12 〜 2026-10-13 | `20261110T191309Z-youtube-cannabinoid-raw-collection` |
| primary | `THCP リキッド` | `thcp-liquid-ja` | `product_liquid` | `all` | 419 | 2021-02-13 〜 2026-10-29 | `20261110T191712Z-youtube-cannabinoid-raw-collection` |
| primary | `THCJD リキッド` | `thcjd-liquid-ja` | `product_liquid` | `all` | 55 | 2018-04-24 〜 2026-03-12 | `20261110T192423Z-youtube-cannabinoid-raw-collection` |
| primary | `THCPO リキッド` | `thcpo-liquid-ja` | `product_liquid` | `all` | 33 | 2017-05-09 〜 2026-09-15 | `20261110T192549Z-youtube-cannabinoid-raw-collection` |
| primary | `CBE リキッド` | `cbe-liquid-ja` | `product_liquid` | `all` | 331（partial: 3/354 失敗） | 2009-01-05 〜 2026-11-11 | `20261110T192628Z-youtube-cannabinoid-raw-collection` |
| primary | `HHCPO リキッド` | `hhcpo-liquid-ja` | `product_liquid` | `all` | 38 | 2017-04-28 〜 2026-09-20 | `20261110T193648Z-youtube-cannabinoid-raw-collection` |
| primary | `CBND リキッド` | `cbnd-liquid-ja` | `product_liquid` | `all` | 9 | 2008-03-03 〜 2025-11-19 | `20261110T193743Z-youtube-cannabinoid-raw-collection` |
| primary | `CBL リキッド` | `cbl-liquid-ja` | `product_liquid` | `all` | 269（partial: 5/296 失敗） | 2009-06-16 〜 2026-11-09 | `20261110T193806Z-youtube-cannabinoid-raw-collection` |
| primary | `CBGa リキッド` | `cbga-liquid-ja` | `product_liquid` | `all` | 89 | 2013-03-04 〜 2026-10-26 | `20261110T194826Z-youtube-cannabinoid-raw-collection` |
| primary | `CBP リキッド` | `cbp-liquid-ja` | `product_liquid` | `all` | 384 | 2010-06-03 〜 2026-10-18 | `20261110T195055Z-youtube-cannabinoid-raw-collection` |
| primary | `10-OH-HHC リキッド` | `10-oh-hhc-liquid-ja` | `product_liquid` | `all` | 172 | 2006-02-14 〜 2026-10-06 | `20261110T200043Z-youtube-cannabinoid-raw-collection` |
| primary | `THXE リキッド` | `thxe-liquid-ja` | `product_liquid` | `all` | 326 | 2021-09-04 〜 2026-10-18 | `20261110T200518Z-youtube-cannabinoid-raw-collection` |
| primary | `Δ8-THCP リキッド` | `delta8-thcp-liquid-ja` | `product_liquid` | `all` | 453 | 2020-07-24 〜 2026-11-13 | `20261115T120210Z-youtube-cannabinoid-raw-collection-delta8-thcp-liquid-ja` |
| primary | `Δ9-THCP リキッド` | `delta9-thcp-liquid-ja` | `product_liquid` | `all` | 40 | 2016-03-09 〜 2026-06-29 | `20261115T120659Z-youtube-cannabinoid-raw-collection-delta9-thcp-liquid-ja` |
| primary | `Δ8-THCJD リキッド` | `delta8-thcjd-liquid-ja` | `product_liquid` | `all` | 47 | 2021-12-06 〜 2026-06-29 | `20261115T120659Z-youtube-cannabinoid-raw-collection-delta8-thcjd-liquid-ja` |
| primary | `Δ9-THCJD リキッド` | `delta9-thcjd-liquid-ja` | `product_liquid` | `all` | 3 | 2022-06-23 〜 2023-10-18 | `20261115T120952Z-youtube-cannabinoid-raw-collection-delta9-thcjd-liquid-ja` |
| primary | `Δ8-THCP-O-acetate リキッド` | `delta8-thcp-o-acetate-liquid-ja` | `product_liquid` | `all` | 114 | 2021-01-28 〜 2025-08-21 | `20261115T120952Z-youtube-cannabinoid-raw-collection-delta8-thcp-o-acetate-liquid-ja` |
| primary | `Δ9-THCP-O-acetate リキッド` | `delta9-thcp-o-acetate-liquid-ja` | `product_liquid` | `all` | 12 | 2021-12-13 〜 2025-08-21 | `20261115T120952Z-youtube-cannabinoid-raw-collection-delta9-thcp-o-acetate-liquid-ja` |
| primary | `Δ8-THCB-O-acetate リキッド` | `delta8-thcb-o-acetate-liquid-ja` | `product_liquid` | `all` | 26 | 2021-12-14 〜 2025-08-21 | `20261115T121113Z-youtube-cannabinoid-raw-collection-delta8-thcb-o-acetate-liquid-ja` |
| primary | `Δ9-THCB-O-acetate リキッド` | `delta9-thcb-o-acetate-liquid-ja` | `product_liquid` | `all` | 5 | 2022-06-23 〜 2025-08-21 | `20261115T121113Z-youtube-cannabinoid-raw-collection-delta9-thcb-o-acetate-liquid-ja` |
| primary | `Δ8-THC リキッド` | `delta8-thc-liquid-ja` | `product_liquid` | `all` | 362 | 2016-07-12 〜 2026-10-10 | `20261115T121228Z-youtube-cannabinoid-raw-collection-delta8-thc-liquid-ja` |
| primary | `Δ6a(10a)-THC リキッド` | `delta6a-10a-thc-liquid-ja` | `product_liquid` | `all` | 15 | 2021-10-13 〜 2025-08-21 | `20261115T121228Z-youtube-cannabinoid-raw-collection-delta6a-10a-thc-liquid-ja` |
| primary | `Δ10-THC リキッド` | `delta10-thc-liquid-ja` | `product_liquid` | `all` | 61 | 2012-05-10 〜 2026-10-10 | `20261115T121432Z-youtube-cannabinoid-raw-collection-delta10-thc-liquid-ja` |
| primary | `Δ9(11)-THC リキッド` | `delta9-11-thc-liquid-ja` | `product_liquid` | `all` | 25 | 2015-09-25 〜 2026-11-09 | `20261115T121714Z-youtube-cannabinoid-raw-collection-delta9-11-thc-liquid-ja` |
| primary | `Δ9-THCV リキッド` | `delta9-thcv-liquid-ja` | `product_liquid` | `all` | 27 | 2011-10-28 〜 2026-09-26 | `20261115T121714Z-youtube-cannabinoid-raw-collection-delta9-thcv-liquid-ja` |
| primary | `Δ8-THCV リキッド` | `delta8-thcv-liquid-ja` | `product_liquid` | `all` | 193 | 2012-05-10 〜 2026-05-08 | `20261115T121950Z-youtube-cannabinoid-raw-collection-delta8-thcv-liquid-ja` |
| primary | `THCJD-O-acetate リキッド` | `thcjd-o-acetate-liquid-ja` | `product_liquid` | `all` | 20 | 2021-12-06 〜 2024-11-29 | `20261115T122200Z-youtube-cannabinoid-raw-collection-thcjd-o-acetate-liquid-ja` |
| primary | `Δ8-THCH リキッド` | `delta8-thch-liquid-ja` | `product_liquid` | `all` | 237 | 2015-07-06 〜 2026-11-13 | `20261115T122319Z-youtube-cannabinoid-raw-collection-delta8-thch-liquid-ja` |
| primary | `Δ9-THCH リキッド` | `delta9-thch-liquid-ja` | `product_liquid` | `all` | 20 | 2021-11-18 〜 2026-07-15 | `20261115T122319Z-youtube-cannabinoid-raw-collection-delta9-thch-liquid-ja` |
| primary | `9(R)-HHC リキッド` | `9r-hhc-liquid-ja` | `product_liquid` | `all` | 122 | 2008-10-13 〜 2026-10-18 | `20261115T122435Z-youtube-cannabinoid-raw-collection-9r-hhc-liquid-ja` |
| primary | `9(S)-HHC リキッド` | `9s-hhc-liquid-ja` | `product_liquid` | `all` | 258 | 2006-09-03 〜 2026-10-18 | `20261115T122610Z-youtube-cannabinoid-raw-collection-9s-hhc-liquid-ja` |
| primary | `Δ6a(7)-THC リキッド` | `delta6a-7-thc-liquid-ja` | `product_liquid` | `all` | 1 | 2025-08-21 〜 2025-08-21 | `20261206T033508Z-youtube-cannabinoid-raw-collection-delta6a-7-thc-liquid-ja` |
| primary | `Δ8-THCA リキッド` | `delta8-thca-liquid-ja` | `product_liquid` | `all` | 437 | 2012-05-10 〜 2026-12-02 | `20261206T033528Z-youtube-cannabinoid-raw-collection-delta8-thca-liquid-ja` |
| primary | `Δ8-THCB リキッド` | `delta8-thcb-liquid-ja` | `product_liquid` | `all` | 77 | 2021-11-26 〜 2025-08-21 | `20261206T033631Z-youtube-cannabinoid-raw-collection-delta8-thcb-liquid-ja` |
| primary | `Δ9-THCA-A リキッド` | `delta9-thca-a-liquid-ja` | `product_liquid` | `all` | 59 | 2015-04-02 〜 2026-11-16 | `20261206T033734Z-youtube-cannabinoid-raw-collection-delta9-thca-a-liquid-ja` |
| primary | `Δ9-THCB リキッド` | `delta9-thcb-liquid-ja` | `product_liquid` | `all` | 20 | 2022-06-23 〜 2025-12-26 | `20261206T033836Z-youtube-cannabinoid-raw-collection-delta9-thcb-liquid-ja` |
| primary | `THCA-B リキッド` | `thca-b-liquid-ja` | `product_liquid` | `all` | 276 | 2010-05-25 〜 2026-11-13 | `20261206T033902Z-youtube-cannabinoid-raw-collection-thca-b-liquid-ja` |
| primary | `THCA リキッド` | `thca-liquid-ja` | `product_liquid` | `all` | 414 | 2016-03-09 〜 2026-12-03 | `20261206T034005Z-youtube-cannabinoid-raw-collection-thca-liquid-ja` |
| primary | `THCB-O-acetate リキッド` | `thcb-o-acetate-liquid-ja` | `product_liquid` | `all` | 47 | 2021-11-26 〜 2025-08-21 | `20261206T034107Z-youtube-cannabinoid-raw-collection-thcb-o-acetate-liquid-ja` |
| **retained / out-of-scope** | `HHC`（裸語） | `hhc-general-ja` | `compound_general` | `all` | 482 | 2006-09-05 〜 2026-11-02 | `20261101T085920Z-youtube-cannabinoid-raw-collection` |

- **request と観測窓は別物**。Actor 入力に `dateFilter` を渡していない run は、絶対日付窓もローリング窓も持たない。`date_filter: "all"` は宣言語彙であり、Actor の enum 値ではない（`src/collection/adapters/youtube/request.py` は `all` を「`dateFilter` を省略」に写す）。
- 観測窓は payload の動画公開日を UTC の半開区間 `[start, end_exclusive)` に正規化したもの: `start` = 最小日の `00:00:00Z`、`end_exclusive` = 最大日 + 1 日の `00:00:00Z`。これは返された項目の範囲であり、検索条件でも完全性の証明でもない。
- `collection_request` には `date_filter` / `reference_time` / actor input（`searchQueries` / `maxResults` / `maxResultsShorts` / `maxResultStreams`）を記録する。
- CBD リキッドの 2 run は `date_filter`（`all` / `year`）と観測窓が異なる別観測である。統合しない。
- **追加 14 run（2026-11-10）** は 1 run 1 クエリ、`maxResults` 500・`maxResultsShorts` 0・`maxResultStreams` 0、`dateFilter` なし、geo filter なしで、登録済み liquid クエリを送った。**CBE 331（3/354 actor requests 失敗）と CBL 269（5/296 失敗）は partial** で、完全な census ではない。**THCA は actor status が SUCCEEDED でも `NO_VIDEOS` で動画行が 0**、no-date/no-video payload から絶対窓を導けないため 2026-11-10 時点の declaration contract では採用しなかった（当時 `thca-liquid-ja` は adopted run 0）。この 11-10 run は世界全体の 0 でも、採用済み primary query でもない。**2026-12-06 の batch で `thca-liquid-ja` は 414 行の run `20261206T034005Z-youtube-cannabinoid-raw-collection-thca-liquid-ja` が採用され、現在は adopted。**
- 裸の `HHC` は `compound_general` であり primary 外。`HHC リキッド` との統合・合算をしない。
- 件数は検索結果として返された動画の標本数であり、YouTube 全体の動画数ではない。run 間で窓が違うため、件数をまたいで合算しない。
- 2026-11-01 の liquid 8 クエリ一括実行は、最初の試行で 2 run（HHCH・THCH）だけが完走し、残り 6 クエリは Apify アカウントの請求サイクル上限で中断した。上限引き上げ後の再実行（同日 11:14〜11:33Z）で 6 クエリすべてが SUCCEEDED になり、CBG・CRDP・THC・THC-O・THCV の 5 run を採用した。CBX はその時点では採用先未決だったが、同じ 2026-11-01 の owner 決定（CBX YouTube はこの study が所有し、CBX の Google Trends / GSC raw は当時 `cbx-search-trends` に残す）を受けて採用した（Google Trends の所有は 2026-11-04 に本 study へ移管。§2.1.6）。中断時の部分 payload は raw に採用していない（[ISS-20261101-YT-019](../../docs/issues/active/30-production-collection-expansion/20261101_p2_youtube-liquid-batch-usage-cap.md)）。
- payload の `date` は動画の公開日時であり、相対時刻ではない。`id` は動画 ID、`title` はタイトル。run 内の重複は `id` で確認する（raw は編集しない）。
- 2026-10-02 の YouTube 7 run は API 疎通検証であり、本研究の観測としては扱わない。exporter の `PUBLISHABLE_RUNS` から除外し、processed YouTube 集計に含めない。2026-10-08 の9 Apify run は別の観測バッチとして扱う（収集条件の未記録項目は推測で補わない。ISS-20261024-YT-013）。

**注意事項:**
- raw は **byte 単位**で保持し、Git 管理外・公開対象外とする（公開承認なし）。列は `id` / `title` / `date` / `input` / `type` などを含む。raw を書き換えない。2026-10-10/11 の 6 run と 2026-11-01 の HHC 2 run は flat CSV（`youtube-dataset-csv-v1`）、2026-11-01 の liquid 8 run（HHCH・THCH・CBG・CRDP・THC・THC-O・THCV・CBX）と 2026-11-04 の THCNM 2 run（`THCNM リキッド`・`THA リキッド`）、2026-11-10 の追加 14 run は Apify dataset JSON（`youtube-search-result-list-v1`）で保存している。
- 保存先は `datasets/<study-id>/data/raw/youtube/<run-id>/`。`run_metadata.json`（`collection-run-v1`）と `artifact-manifest.json`（`artifact-manifest-v1`）は `make stage` / `make adopt-all` が生成する。手書きしない。
- 重複排除は run 内の `id` で確認し、件数だけを宣言の `environment` に記録する。raw は変更せず、分析用 dedup は下流の再現可能な処理で行う。
- 採用宣言は [`20261010-youtube-hhbd-liquid-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261010-youtube-hhbd-liquid-cannabinoid-raw-collection.json)（HHBD）、[`20261015-youtube-liquid-batch-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261015-youtube-liquid-batch-cannabinoid-raw-collection.json)（リキッド 5 run）、[`20261101-youtube-hhc-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261101-youtube-hhc-cannabinoid-raw-collection.json) / [`20261101-youtube-hhc-liquid-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261101-youtube-hhc-liquid-cannabinoid-raw-collection.json)（HHC 2 run）、2026-11-01 の HHCH・THCH 2 run は [`20261101-youtube-liquid-batch-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261101-youtube-liquid-batch-cannabinoid-raw-collection.json)、再実行の CBG・CRDP・THC・THC-O・THCV 5 run は [`20261101-youtube-liquid-batch2-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261101-youtube-liquid-batch2-cannabinoid-raw-collection.json)、CBX は [`20261101-youtube-cbx-liquid-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261101-youtube-cbx-liquid-cannabinoid-raw-collection.json)、THCNM 2 run は [`20261104-youtube-thcnm-tha-liquid-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261104-youtube-thcnm-tha-liquid-cannabinoid-raw-collection.json)、追加14 runは[`20261110-youtube-cbc-cbdv-cannabinoid-raw-collection.json`](../../metadata/provenance/declarations/20261110-youtube-cbc-cbdv-cannabinoid-raw-collection.json)と`20261110-youtube-<query>-cannabinoid-raw-collection.json`12本。候補形式の採用済み19 runは`metadata/provenance/declarations/20261115-youtube-candidate-form-*-cannabinoid-raw-collection.json`の19宣言（Δ8-THCPから9S-HHCまで）に記録する。
- HHC 2 run の request 語彙・actor build・実行状態は [`20261101-youtube-hhc-request-parameters.json`](../../metadata/provenance/corrections/20261101-youtube-hhc-request-parameters.json) が訂正する。元の宣言は handover hash を保つため書き換えず、訂正版 declaration を併置する。
- 結果上限の正規名は現行 Actor の **`maxResults`**。旧宣言の `max_videos`（HHBD の 999999、HHC 2 run の 500）は**歴史的記録**であり、新規入力には使わない。リキッド 5 run の宣言には上限の記録がない（記録がないことを 0 や無制限と読み替えない）。
- このstudyのYouTube raw（adopted catalog / declaration上59 run）は配布物[`cannabinoid-platform-trends`](../cannabinoid-platform-trends/)のCOL-033 sliceに含まれない。配布物の`not_collected`は「sliceに無い」であり、このstudyの未収集ではない。rawはmachine-localで、11-10追加14 run、候補形式19 run、2026-12-06追加8 runのpayloadはこのcheckoutにあるが、歴史的18 runのpayloadはcloneに含まれない。

---

## 3. データ処理

### 3.1 重複排除

| ソース | キー | 方法 |
|--------|------|------|
| X | tweet_id | ユニーク ID で重複排除 |
| YouTube | `id`（flat CSV の動画 ID） | run 内のユニーク `id` で確認。raw は編集しない。run 間は畳まない（同じ動画が 2 run に出れば 2 行）|
| Google Trends | date | 週次データで重複なし |

### 3.2 分類

SKOS Concept ID を使用して化合物カテゴリを分類。

### 3.3 匿名化（X データ）

正本は `docs/data-dictionary.md` の匿名化マッピング。実行規則は
`src/processing/anonymize.py` にあり、`cbx-social-trends` の匿名化済み成果物に対して
列単位で検証されている。

| 元フィールド | 匿名化後 | 方法 |
|-------------|---------|------|
| `screen_name` | `author_id` | 初出順の連番 ID（`author_001` 等）に置換。**ハッシュではない** |
| `author_name` | （削除） | 個人情報のため削除 |
| `text` | `text_length` | 文字数のみ保持、本文は削除 |
| `tweet_id` | `tweet_id_hash` | SHA-256 ハッシュの**先頭 16 文字** |
| `url` | （削除） | 個人情報のため削除 |

> 本表の `author_id` は初出順の連番であり、ハッシュではない。`tweet_id_hash` は SHA-256 の先頭 16 文字である。
> 本 study は X raw をリポジトリに保持していないため、この変換の適用先成果物は `cbx-social-trends` 側にある。

### 3.4 YouTube 月別集計

`make youtube-aggregate` は採用済み59 run（primary 58 + retained 1）のうちHHBDリキッドrunだけを読み、`date`をUTCの暦月に変換して`id`のユニーク件数を集計する。run内の重複IDは1件に数え、同じIDが異なる月に現れた場合は処理を停止する。出力には動画ID、タイトル、チャンネル、説明文、個別の反応数を含めない。HHBD以外の残る57 primary runとretained 1 runはこの月別集計の対象外である（候補形式19 runと2026-12-06追加8 runは別集計、その他は未集計）。

出力は [`data/processed/youtube_monthly_counts.csv`](data/processed/youtube_monthly_counts.csv)。月に結果がない場合は行を作らず、0件とは記録しない。件数は `HHBD リキッド` の YouTube 検索結果に含まれた動画の標本数であり、その月にYouTube全体で公開された動画数を表さない。raw の SHA-256 と件数を run metadata / artifact manifest と照合し、raw は変更しない。月別集計は公開審査済みで、承認は当該 CSV の SHA-256 に限定される（[審査記録](../../metadata/publication/youtube-hhbd-liquid-monthly-counts/decision.json)）。raw は公開対象外。外部公開・リリースは別途実施していない。

`make youtube-aggregate-candidate-forms` は、2026-11-15 の19 adopted JSON run をrun単位で集計し、[`data/processed/youtube_candidate_forms_20261115/monthly_counts.csv`](data/processed/youtube_candidate_forms_20261115/monthly_counts.csv) と [`run_index.csv`](data/processed/youtube_candidate_forms_20261115/run_index.csv) を生成する。各 run / query を分けたまま保持し、動画IDはrun内だけで重複排除する。月別出力は772 run-month rows、run indexは19行で、合計2,040のrun内ユニーク動画出現と一致した。出力に動画ID・タイトル・チャンネル・説明・URL・個別反応数は含めない。rawのSHA-256、metadata、manifest、declarationを照合し、rawは変更しない。HHBDの承認は別CSVのSHA-256に限られ、この候補形式出力は未公開・未承認である。rawを持たないcheckoutでは生成コマンドは失敗し、ファイルを書かない。

`make youtube-aggregate-20261206-batch` は、2026-12-06 の15 query batchで採用された8 adopted JSON run（1 run 1 query、合計1,331返却行）だけを別選択として集計し、[`data/processed/youtube_20261206_batch/monthly_counts.csv`](data/processed/youtube_20261206_batch/monthly_counts.csv) と [`run_index.csv`](data/processed/youtube_20261206_batch/run_index.csv) を生成する。選択は committed な [`staging-declaration-v1`](../../../metadata/provenance/declarations/) の8宣言（`20261206T*-youtube-cannabinoid-raw-collection-*.json`）から行い、ディレクトリ走査や候補形式 batch との混在をしない。行の解析は §3.4 の共通規則（`date` を timezone-aware として UTC の暦月に変換、run 内のユニーク `id` を数え、同じIDが異なる月に現れたら停止、run/query 間は分離・run 間重複排除なし）をそのまま使う。declaration / `run_metadata.json` / `artifact-manifest.json` の study・run・query・件数・completeness・payload SHA-256 を照合し、raw は変更しない。出力は月別の `returned_video_sample_count`（単位 `videos`、`status=observed_nonzero`）と run index のみで、動画ID・タイトル・チャンネル・説明・URL・個別反応数を含めない。

- 条件は宣言の記録で、返却行から推測しない: 各 run は登録 liquid query 1本のみを送る unbounded keyword search で、`maxResults=500`、`maxResultsShorts=0`、`maxResultStreams=0`、`dateFilter` なし、`geo` なし、`sortingOrder` なし。8 run はすべて complete / success。同じ 15 query batch の残る7 query は `NO_VIDEOS` marker のみで declaration・adoption・観測窓を持たないため対象外（0観測でも未収集の0でもない）。
- 件数は検索結果として返された動画の標本数であり、YouTube全体の投稿数でも日本限定の件数でもない。run 間で合算せず、月に行が無い場合は 0 と記録しない。
- 出力は**ローカルな candidate のみ**で、Git ignore 対象としてコミットせず、公開・プライバシー審査は未実施（pending）である。owner への報告対象として、`delta6a-7-thc-liquid-ja` は返却1件なので `2025-08` に値1の月セルを1つ持ち（抑制しない）、他の run を含む小セルの分布は生成された `monthly_counts.csv` から数えて owner に報告し、公開しない。raw を持たない checkout では生成コマンドは失敗し、ファイルを書かない。

### 3.5 Google Trends 週次系列の集計

`make gt-aggregate` は、committed な [`metadata/data-catalog.json`](metadata/data-catalog.json) が `source_id=google-trends`・`artifact_type=timeseries`・`layer=raw`・`window_id=2021-12-05_2026-11-29` で名指す run を読み、[`data/processed/google_trends_2021-12-05_2026-11-29/weekly_series.csv`](data/processed/google_trends_2021-12-05_2026-11-29/weekly_series.csv) と [`run_index.csv`](data/processed/google_trends_2021-12-05_2026-11-29/run_index.csv) を書く。

- 選択は catalog だけから行い、ディレクトリを走査しない。catalog が名指す raw が無い場合は停止し、ファイルを書かない。
- 各 run は catalog の `record_count`、`run_metadata.json` の query 文字列・geo・timeframe と照合する。不一致は書き込み前に失敗する。
- `weekly_series.csv` は **4,698 行（18 run × 261 週）**のロング形式で、`run_id`・`query_id`・`keyword`・`geo`・`timeframe`・`window_id`・`week_start`・`value` を持つ。`run_index.csv` は run ごとの週数・最初/最後の週・run 内平均・ピーク値と週・非ゼロ週数・取集時刻を 18 行で持つ。
- 各系列は自分のピークを 100 とする相対指数なので、**run 間で値を合算・平均しない**。run をまたいだ比較は共通スケール run（§2.1.4・§2.1.6）でのみ行う。
- 同じ入力からはバイト単位で同じ CSV を再生成する（run_id 順、系列順固定）。`processing.reproduce` はこの 2 ファイルを再導出して照合し、現在の自動監査は両方を `reproducible` と判定する。

この集計は 2026-12-05 に window `2021-12-05_2026-11-29` で採用された 18 run（6 topic 4・候補形式 14）を対象にする。同じ登録語の別窓・別 run（−20261115 の系列など）は混ぜない。12ヶ月系列の集計は未作成である。

---

## 4. 品質管理

### 4.1 検証（実行するコマンド）

採用は「ゲートを通った run だけを catalog する」運用（`AGENTS.md` Production Entry Points）。
手作業のチェックリストではなく、次のコマンドが検証の実行点である。数値の正本は各出力ファイル（と `raw/`）。

| 何を確かめるか | 実行 | 出力 |
|---|---|---|
| run の採用可否（構造・意味・欠測・成果物整合） | `validation.cli gate-run --file <run_metadata.json>`（`collect` / `adopt` の内部で自動実行） | 非 0 なら `.quarantine/`（採用しない） |
| 値の範囲（相対指数 0-100） | parser の `value_out_of_range`（`collection.adapters.google_trends.boundary`） | 範囲外の応答は系列にしない |
| クエリの登録照合 | `validation.cli audit-queries` | `docs/audits/g2-query-inventory.json` |
| 時系列と窓の記録 | `validation.cli audit-temporal` | `docs/audits/g3-temporal-inventory.json` |
| 成果物と run の対応 | `validation.cli audit-artifacts` | `docs/audits/g4-storage-inventory.json` |
| 公開契約（PC-1〜PC-8） | `validation.cli audit-publication` | `docs/audits/publication-contract.json` |
| 研究カタログ（study / run の可発見性） | `research.cli audit-studies` | `docs/audits/g7-study-inventory.json` |
| catalog / declaration の run が raw に存在するか | `make audit-raw-completeness` | 標準出力（checkout ローカル） |
| YouTube の liquid-only primary 被覆 | `make audit-youtube-coverage` | 標準出力（クエリ単位・化合物単位。primary と retained を分離） |
| 配布 slice と raw study のスコープ差 | `make audit-distribution-scope` | 標準出力（COL-033 の 6 run と raw の 59 adopted run） |
| 監査スナップショットの前提（raw の完全性） | `make audit-snapshots` の前後の `snapshot-guard` | `.staging/audit-snapshot-guard.json` |
| スナップショットの鮮度 | `pytest tests/validation/test_audit_report_freshness.py` | — |
| 全体 | `pytest -q` | — |

自動化されていない項目（手作業で確認する）: X のシャドウバンによる 0 件、キーワードの含有率。
X raw は Git 管理外のため、run の件数はローカル証跡でしか確認できない。

### 4.2 制約事項

| 制約 | 対策 |
|------|------|
| Google Trends 相対指数 | 絶対検索数ではない点を明記 |
| Google Trends の窓は相対表記 | `today 5-y` / `today 12-m` は収集時刻で解決される（`exact_window_match=false`）。窓ごとに `window_id` を切り、run 間で窓が違えば別観測として扱う（§2.1.2・§2.1.3） |
| 閾値未満で系列が返らない語 | `status=failed` + `errors[].code=NO_DATA` として記録し、0 観測に読み替えない。現行契約では採用記録にできず quarantine 止まり（`ISS-20261023-GT-006`） |
| HTTP 429 | その run は採用せず quarantine に残す。0 観測でも欠測でもない。追加 15 語の初回試行では THCJD 12ヶ月、10-OH-HHC 5年、THXE と THCA の両窓が該当し、10-OH-HHC・THXE・THCA は後続の別 run が採用済み。先行 429 run は失敗証跡として保持する |
| YouTube `NO_VIDEOS` | actorがSUCCEEDEDでも動画行0・絶対窓なしでは採用しない（現在は候補形式7 query。THCAは2026-12-06 batchで採用済み）。世界全体の0ではない |
| YouTube actor request の部分失敗 | CBE（3/354 失敗）・CBL（5/296 失敗）は `partial` として保持し、完全な census と呼ばない |
| X シャドウバン | 0 件でも observed_zero として記録 |
| 多義語（CBD, THC, CBC） | コンテキスト分析で誤検知を排除する。`CBC` はカナダ放送協会などドメイン外の略号と衝突するため、登録文字列は物質の同定ではない（`ISS-20261110-TAX-039`） |
| ソース間の比較 | 単位が異なるため直接比較不可 |
| THCNM の化学的同一性が未確認 | 系列は登録 `canonical_text` に一致する検索需要であり、物質の検出・存在の証拠ではない。同一性・`skos:broader` の確定は `ISS-20261104-TAX-028` の解消条件で扱う（本 doc は taxonomy を変更しない） |
| 2026-11-11 登録 13 語のうち 10 語の化学的同一性が未確認 | 系列は登録 `canonical_text` に一致する検索需要であり、物質の検出・存在の証拠ではない。taxonomy の管理カテゴリ `compound_identity_unverified` は経路・化学クラス・天然存在・構造・別名・規制状態を主張しない。残る 10 語の確定は `ISS-20261111-TAX-040` の解消条件で扱う |
| CBE / CBL / CBGa の同定とクエリ結果の乖離 | 3 語はそれぞれ cannabielsoin・cannabicyclol・cannabigerolic acid と同定済みだが、Google Trends / YouTube の系列は `CBE` / `CBE リキッド`、`CBL` / `CBL リキッド`、`CBGa` / `CBGa リキッド` の文字列一致を測るもので、各結果の内容がその物質であることを確認しない。同定の根拠は `ISS-20261111-TAX-040` 追記と `docs/provenance/compound-taxonomy.md` |

### 4.3 HTTP 429 の観測（2026-12-05）

非公式エンドポイントの rate limit を、同一セッションの連続試行で観測した。

| 項目 | 観測値 |
|---|---|
| 対象試行 | 07:54:51〜07:55:41 UTC の6 request（12ヶ月6 query）、08:07:19〜08:08:38 UTC の31 request（5年6 topic 6 query + 候補形式25 query） |
| 試行間隔 | 5年バッチは約1.8〜2.5秒間隔（試行の所要は1.5〜2.5秒） |
| HTTP 429 の発生 | **37 request 中 1 件**（08:08:32 UTC、`delta9-thcp-general-ja` 5年、バッチの28件目） |
| 429 後の挙動 | その後の3 request（08:08:35・36・38 UTC）は通常応答（`NO_DATA` 2・採用 1）。同一秒内の再試行やクールダウンはしていない |
| 解釈の限界 | 429 の原因（IP・cookie bootstrap・時刻）は payload に残らない。同日・過去分を合わせても、単発で 0 件の状態でも 429 は起きる（2026-12-02・12-03 の 1 件目）。件数は確率を上げる目安で、閾値の保証ではない |

過去の保存済み試行（`interest_over_time` 153 run、2026-10-14〜2026-12-05）全体では **16 件が HTTP 429**。同一バーストで 429 の直前に通常応答していた request 数は 26〜27（2026-11-15・12-05 の長いバースト）、観測された最長の無制限連続は 33 request である。したがって運用上は **1 バースト 25 request まで**を目安とし、それを超える plan は分割して owner の指示を待つ（[`research-google-trends` skill](../../.github/skills/research-google-trends/SKILL.md)）。

同じ 429 でも、run は `status=failed`・`errors[].code=PARSE_FAILED` として保存され、payload 本文にしか HTTP 429 が現れない（§4.2）。

---

## 5. 局所化

### 5.1 関連研究

| Study ID | 関係 |
|----------|------|
| cannabinoid-platform-trends | **配布物**。YouTubeはCOL-033の6 liquid runに限定され、本studyのYouTube raw 59 adopted run（primary 58 + retained 1）は含まれない。THCNMと追加15語、2026-11-11登録6トピック、候補形式20 runはこの配布sliceに入らない（COL-033にYouTube runは無く、Google Trends系列は`gt-summary`の公開化合物集合外） |
| cbx-search-trends | CBX/H4CBH/HHBD の検索需要。**CBX の Google Trends raw は 2026-11-04 に本 study へ所有移管**（§2.1.6）。同 study に残る raw は Google Search Console だけ |
| cbx-social-trends | CBX の SNS 言及（規制前後の比較） |
| cbx-liquid-online-trend | CBX リキッドの週次データ |

### 5.2 既存インフラ

- タクソノミー: `metadata/taxonomy/compound-taxonomy.skos.jsonld`
- 検証スクリプト: `scripts/validation/validate-data-schema.sh`
- エクスポート: `scripts/export/`

## 6. 研究軸の分離

cbx-search-trends は CBX 製品軸（CBX リキッド等の製品需要）の研究であり、cannabinoid-raw-collection は成分横断軸（CBD・THC・CBG・CBN・HHC 等の成分間比較）の研究である。両者は観測対象の軸が異なるため、クエリー設計・比較スケール・解釈を分離する。日本語「○○ リキッド」拡張（GTJA-20261012）は成分横断軸に属する。

CBX の Google Trends は 2026-11-04 から**この study の own raw**である（§2.1.6）。Google Trends は登録63語のうち5年47/63がcatalog-adopted、12ヶ月23/63がcatalog-adopted。12ヶ月はさらに別の8 topicにraw-only legacyのみの記録があり、31/63 topicに系列記録がある（既存15化合物は5年15/15、12ヶ月6 adopted・8 raw-only legacy・1 `NO_DATA`。追加15語は5年14/15・12ヶ月7/15 adopted、候補27形式は5年14/27・12ヶ月9/27 adopted、2026-11-11登録6 topicは5年4/6・12ヶ月1/6 adopted）。CBXのcanonical queryはadoptedだが、disambiguation query 2件にも別個のraw-only legacy attemptがあり、topic数には加えない。歴史的inherited baseline 21は既存記録であり、今回採用した9候補系列と6 topic側の1系列とは別の証拠層である（§1.3）。候補9系列の54週とinherited baseline 21系列の53週は終端週が異なるため、全30系列を同一窓として比較しない。CBXリキッドは製品語であり、CBX化合物語の系列とは別観測である。CBX Google Trendsの扱いは[`ISS-20261024-COL-016`](../../docs/issues/active/30-production-collection-expansion/20261024_p2_cbx-in-scope.md)の決定事項であり、CBX YouTubeの所有は2026-11-01のowner決定で本studyに確定した（[`ISS-20261101-YT-019`](../../docs/issues/active/30-production-collection-expansion/20261101_p2_youtube-liquid-batch-usage-cap.md)）。

YouTube のクエリ設計は [`metadata/query-design.json`](metadata/query-design.json) が正本。primary は liquid-only であり、裸の化合物語は保持しても primary coverage に数えない（§2.3）。
