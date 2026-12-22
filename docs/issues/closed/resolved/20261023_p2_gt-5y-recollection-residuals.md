# Issue record: GT 5年系列の窓差・反復未測定・公開審査・12ヶ月状態

**ID:** ISS-20261023-GT-005
**優先度:** P2 (Medium)
**ステータス:** RESOLVED (2026-11-16)
**対象:** `metadata/windows/`, `datasets/cannabinoid-raw-collection/data/raw/google_trends/20261014T*`・`20261015T*`・`20261023T*`,
`datasets/cannabinoid-platform-trends/data/processed/`, `publication/research_{thc,cbg,hhc,thcv}.html`,
`metadata/publication/research-{thc,cbg,hhc,thcv}/`
**GitHub:** [#2](https://github.com/routeflags/japan-cannabinoid-trends/issues/2)
**関連:** `ISS-20261023-GT-006`（12ヶ月再取得の所見・`20261023_p2_gt-12m-recollection-findings.md`）、
`ISS-20261023-GT-007`（CRDH 12ヶ月 summary-only・`20261023_p2_crdh-12m-summary-only.md`）、
`ISS-20261023-GT-008`（5年リキッド 5/13 語・`20261023_p2_gt-rikiddo-5y-incomplete.md`）、
`ISS-20261023-GT-009`（5年共通スケール・`20261023_p2_gt-5y-no-common-scale.md`）

## 現状（実測）

13 化合物の5年単独系列と、共通スケールによる化合物間比較がある。D1〜D4の確認・判断は完了した。5年系列のrun-to-run安定性は測定せず、未測定の limitation として受け入れる。

### 1. 5年単独系列の期間差と共通スケール比較（D1 解決済み）

5年の単独系列は、CBD など9化合物の窓 `2021-10-10_2026-10-12`（観測 2021-10-10〜2026-10-11）と、
THC・CBG・HHC・THCVの窓 `2021-10-17_2026-10-18`（観測 2021-10-17〜2026-10-18）に分かれる。
各単独系列は語ごとに正規化されるので、窓の異なる単独系列の平均値を並べて化合物間比較はしない。

**クロス集計（化合物間の比較）はすでに共通スケールで実施されている。** 旧 setA〜D は CBD / THC をアンカーとして
13化合物を4セットで測定し、同一窓 `2021-10-17_2026-10-18` の比較を橋渡しする。さらに現行ポリシーの
窓 `2021-10-31_2026-11-08` の setA〜D と THCNM アンカー付き run も catalog にある。
旧 setA〜D は歴史観測であり現行窓の被覆には数えない。追加トピックすべてに共通スケール run がある、という意味ではない。

したがって D1 は**解決済み**: 単独系列の異なる窓を直接比較せず、化合物間比較には共通スケール run を使う。
この運用は [README](../../../../datasets/cannabinoid-raw-collection/README.md#L296-L303) と
[methodology §2.1.2 / §2.1.6](../../../../datasets/cannabinoid-raw-collection/methodology.md#L221-L226) に明記済み。
既存の比較を可能にするために13単独系列を取り直したり、比較スキーマを追加したりする必要はない。

### 2. 反復測定の決定（D2 解決済み）

- 5年の単独系列と共通スケール setA〜D は各1回のrunで、run-to-runの変動は未測定。別 query intent のリキッド12ヶ月repeatは、この5年系列の安定性を示さない。
- **owner decision:** このissueの5年runについて追加repeatは行わない。既存runをそのまま保持し、「安定性は未測定」と limitation に明記する。これはデータが安定しているという主張ではない。
- 将来、変動を測る研究上の必要が生じた場合は、対象 query / timeframe / attempts を別途 owner が決める。今回の決定は将来のrepeatを一律禁止するものではない。

### 3. 再生成した公開4ページの内容審査（D3 解決済み）

THC・CBG・HHC・THCV の現行 HTML は各 `decision.json` で `approved`。現行 HTML の SHA-256 は4件すべて decision / artifact / `evidence.content_review` の hash と一致する。
D3 の owner 承認は完了している。これはレビュー承認の状態であり、公開・release を実行したという意味ではない。

### 4. 12ヶ月データの注記（D4 解決済み）

- THCV の単独系列は53週あり、非ゼロは1週（他52週は系列内のゼロ値）。これは欠測ではない。
- THC-O は canonical query に系列が返らず `NO_DATA`。これは需要ゼロではない。
- CRDH の公開12ヶ月共通スケール表は旧 summary-only の歴史記録で、raw payload / weekly series が無く、現行窓の比較値ではない。CRDH の単独12ヶ月週次 run は別に2026-10-24に採用済み。
- 公開ページはこれらを区別して記載している（[THCV](../../../../publication/research_thcv.html#L386-L401)、[THC-O](../../../../publication/research_thc-o.html#L78-L79)、[CRDH](../../../../publication/research_crdh.html#L85-L115)）。D4 の注記は対応済みで、欠測を0観測に変換する作業や追加収集は行わない。

## 完了条件

- [x] D1: 窓の異なる単独系列は比較せず、共通スケールで化合物間比較（README / methodology に記録済み）
- [x] D2: 5年runはrepeatせず、安定性未測定を limitation として受け入れる。既存runは保持し、新規収集なし
- [x] D3: 4ページの decision は approved、現行 HTML / review hash と一致
- [x] D4: THCV / THC-O / CRDH の12ヶ月状態を公開ページで区別し、欠測を0観測としていない
- [x] 追加収集・公開・release は本issueの完了条件に含めず、実施していない
