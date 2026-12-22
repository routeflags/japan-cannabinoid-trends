# data

この研究のデータ置き場。raw は不変の原記録、interim は補正作業、processed は再現可能な集計成果物。

raw は machine-local（`.gitignore` の `**/data/raw/*`、例外は `google_trends`）であり、clone によっては `raw/youtube/` が存在しない。catalog / declaration は committed な事実、payload はその checkout の証跡として分けて読む。

| ディレクトリ | 内容 |
|---|---|
| [`raw/google_trends/`](raw/google_trends/) | 追跡する Google Trends raw **128 run directories**（catalog採用96、manifestなし32）。登録63トピックの被覆は5年47/63・12ヶ月31/63。候補27形式は12ヶ月9 adopted /18 `NO_DATA`、5年14 adopted（系列なし13: HTTP 429 2 query、`NO_DATA` 11 query）。12ヶ月21/63のinherited baselineは既存値。2026-11-11登録6 queryは5年4 adopted（`delta8-thca-general-ja`・`delta9-thcb-general-ja`は`NO_DATA`）、12ヶ月は1 adopted（`delta8-thcb-general-ja`）・5 query 系列なし（`NO_DATA` 3、HTTP 429 の後 `NO_DATA` 2）。詳細は[`README.md`](raw/google_trends/README.md)と[`metadata/data-catalog.json`](../metadata/data-catalog.json) |
| [`raw/youtube/`](raw/youtube/) | YouTube raw **catalog / declaration上59 adopted run**（primary58 + retained1。rawは`git_untracked`・公開対象外）。primaryはliquid-onlyで**56/63 compounds・57/64 required queries**を被覆。未被覆7は候補形式の`NO_VIDEOS`7（HHC 6形式と`Δ7-THC`）。候補27 queryは20 adopted、全27試行済み。2026-12-06の15 query batchで8 queryを追加採用し、7 queryは`NO_VIDEOS` markerのまま未採用（0観測ではない）。CBE331（3/354 actor requests失敗）とCBL269（5/296失敗）はpartial。payloadの有無はcheckoutごとに異なり、11-10追加14 run、候補形式19 run、2026-12-06追加8 runのrawはこのcheckout、歴史的18 runのpayloadはcloneに含まれない（declarations / catalogはtracked）。query designは[`metadata/query-design.json`](../metadata/query-design.json)、declarationsは[`metadata/provenance/declarations/`](../../../metadata/provenance/declarations/) |
| [`interim/google_trends/`](interim/google_trends/) | 作業中の補正ファイル |
| [`processed/youtube_monthly_counts.csv`](processed/youtube_monthly_counts.csv) | YouTube 検索結果の月別件数（HHBD リキッド run のみ。公開承認済み。raw は公開対象外） |
| [`processed/youtube_20261206_batch/`](processed/youtube_20261206_batch/) | 2026-12-06 の15 query batchで採用された8 YouTube run（各run 1 liquid query、返却合計1,331行を独立標本として保持）の月別検索結果件数（`monthly_counts.csv`・`run_index.csv` 8行）。`make youtube-aggregate-20261206-batch` で再生成するlocal candidateで、Git ignore対象・未公開・未承認（privacy / publication reviewはpending）。run / queryは分離し、run内の`id`のみ重複排除、run間合算なし。各run 1 liquid queryのunbounded search（`maxResults=500`、`maxResultsShorts=0`、`maxResultStreams=0`、`dateFilter`・`geo`・`sortingOrder`なし）で、`date`はUTC月へ変換。件数は検索結果標本数で、YouTube全体の投稿数でも日本限定でもない。同じbatchの7 `NO_VIDEOS` queryはdeclaration / adoption / 窓が無く対象外（0観測ではない）。`delta6a-7-thc-liquid-ja`は1件のため値1の月セルを1つ持ち、抑制しない。詳細は[`methodology.md`](../methodology.md) §3.4と[`README.md`](../README.md) |
| [`processed/google_trends_2021-12-05_2026-11-29/`](processed/google_trends_2021-12-05_2026-11-29/) | Google Trends 単独系列の週次集計（window `2021-12-05_2026-11-29` の adopted 18 run。`weekly_series.csv` 4,698 行・`run_index.csv` 18 行）。run ごとに 0-100 の相対指数で、run 間で合算しない。`make gt-aggregate` で再生成する（methodology §3.5） |

Google Trends の値は run ごとの相対指数（0-100）、YouTube の値は検索結果として返された動画件数であり、単位が異なる。両者を比較・合算しない。Google Trends の追加 15 語は 12ヶ月・5年とも相対 timeframe の宣言窓で収集しており、窓は近似である（[`methodology.md`](../methodology.md) §2.1.2・§2.1.3）。
