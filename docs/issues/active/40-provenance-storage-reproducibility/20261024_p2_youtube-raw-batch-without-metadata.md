# Issue: YouTube 2026-10-08 バッチを再現可能な手順で集計へ統合する

**ID:** ISS-20261024-YT-013  
**優先度:** P2 (Medium)  
**ステータス:** OPEN  
**対象:** `datasets/cannabinoid-raw-collection/data/raw/youtube/20261008T12*`（ローカル raw）,
`src/processing/youtube_export.py` の `PUBLISHABLE_RUNS`, `datasets/cannabinoid-raw-collection/README.md` の
「YouTube（公開分）」列, `methodology.md` §2.3  
**GitHub:** [#10](https://github.com/routeflags/japan-cannabinoid-trends/issues/10)

## 前提の訂正（2026-10-29）

2026-10-02 の7 runはAPI疎通検証であり研究観測ではない（owner 2026-10-29、methodology §2.3）。旧16 run / 397行の集計はこの7 test runを含むため、研究成果として使わない。`PUBLISHABLE_RUNS` は7 runを除外し、2026-10-08 の9 Apify runのみを対象に更新した。9 runの歴史的raw棚卸しは215ユニーク動画行だが、現在アクセス可能なcheckoutと `/Users/bookair18/Documents/csv` に該当run IDのraw / exportは見つからず、再生成・再検算はできていない。新規収集で置き換えない。

## 概要

2026-10-08 の YouTube raw 9 run（HHC / THC-O / THCH / CBN / CRDH / CRDP / H4CBH / HHBD / HHCH）は、当時の一次checkoutでは実在し、owner は研究観測として集計へ統合することを承認した。2026-10-02 の7 runはAPI接続試験であり、HHCを含め観測・反復データとして扱わない。現在アクセス可能なcheckoutでは10-08 rawが不在のため、当時の実データ内容は再検証できない。

判断と実装の基準は、収集時に記録が揃っているかではなく、**実データに対して同じ処理を何度実行しても同じ成果物になること**とする。
収集条件が残っていない項目（actor・検索語・取得上限）は「未記録」と記載し、ディレクトリ名や行数から補わない。
再取得は要件にしない。raw は不変のまま、成果物を作る処理とその規則をコード・methodology に明記する。

## 用語: run と「9 run」の定義

- **run** = `data/raw/youtube/<run-id>/` の 1 ディレクトリ。`run-id` は `<UTC>Z-youtube-<slug>` で、1 run = 1 回の検索実行（1 検索語・1 時点）。
  エクスポートは run 単位で行い、`youtube_runs.csv` の 1 行が 1 run に対応する。
- **「9 run」= 2026-10-08 に取得されたApify batch**（8 化合物 + HHC 1 run）を指す。これは新規収集ではなく、当時の一次checkoutにあったrawを集計へ追加する作業だった。現在はアクセス可能なcheckoutでrawの所在を確認できていない。
- 10-08 の HHC run は単独の観測であり、2026-10-02 の HHC API接続試験（28 行）との反復測定ではない。9 run を対象とする根拠は当時のraw台帳であり、現在の入力として再検証済みという意味ではない。

| # | run-id | 語 | `records.json` 行（run 内ユニーク `videoId`） |
|---|---|---|---:|
| 1 | `20261008T122515Z-youtube-hhc` | HHC | 27 |
| 2 | `20261008T122605Z-youtube-thch` | THCH | 20 |
| 3 | `20261008T122647Z-youtube-thc-o` | THC-O | 30 |
| 4 | `20261008T125306Z-youtube-h4cbh` | H4CBH | 24 |
| 5 | `20261008T125348Z-youtube-hhbd` | HHBD | 22 |
| 6 | `20261008T125428Z-youtube-hhch` | HHCH | 20 |
| 7 | `20261008T125501Z-youtube-crdp` | CRDP | 27 |
| 8 | `20261008T125544Z-youtube-crdh` | CRDH | 21 |
| 9 | `20261008T145348Z-youtube-cbn` | CBN | 24 |
| | **合計** | | **215** |

- 正しい研究対象は 2026-10-08 の9 run。歴史的raw棚卸しの行数合計は215（run内ユニーク）。旧16 run / 397行から、10-02の7 test runと182行を研究観測として数えない。
- `20261004T132844Z-youtube-cbn-2026-09-01-to-2026-10-01`（v3由来、50件）は別runであり、10-08 Apify CBN runに含めない。#1 の方針に従い削除済み。
- 「run 内重複排除」= 1 run の中の同じ `videoId` を 1 行に畳む（既存の規則）。
  「run 間重複保持」= 別 run に同じ `videoId` が現れても畳まず、それぞれの `run_id` で残す（10-08 の9 run間に重複がある場合も同様）。
- 「安定した再実行」= 同じ raw と同じコードで再実行したとき、行の集合だけでなく並び順も一致する（`videos.sort` のキーで固定）。

## 実データ（履歴確認と現在の所在）

raw は gitignored（`.gitignore` の `**/data/raw/*`、例外は `google_trends`）で、Delta worktreeには複製されない。2026-10-24 の読み取り確認では、一次 checkout に2026-10-08の9 runが存在し、上表の行数を確認していた（以下はその時点の記録）。

2026-11-16 に現在アクセスできる一次 checkout とDelta worktreeを再確認したところ、9 runのディレクトリも `youtube_runs.csv` / `youtube_videos.csv` も見つからなかった。指定された `/Users/bookair18/Documents/csv` にも9 run IDの一致や同名のexport CSVは無く、そこにある別日付の `dataset_youtube-scraper` CSVはこの9 runの代替とは確認できない。したがって本環境では、10-08 batchの出力を再生成・再検算できていない。これは10-24の存在確認を取り消すものではなく、現在の取得可能な場所に入力rawが見当たらないという記録である。

| run ディレクトリ | 語 | `records_raw.json` 行（重複込み） | ユニーク `videoId`（= `records.json` 行） | タイトルに語を含む本数（ユニーク中） |
|---|---|---:|---:|---:|
| `20261008T122515Z-youtube-hhc` | HHC | 60 | 27 | 24 |
| `20261008T122605Z-youtube-thch` | THCH | 60 | 20 | 5 |
| `20261008T122647Z-youtube-thc-o` | THC-O | 60 | 30 | 15 |
| `20261008T125306Z-youtube-h4cbh` | H4CBH | 60 | 24 | 17 |
| `20261008T125348Z-youtube-hhbd` | HHBD | 60 | 22 | 17 |
| `20261008T125428Z-youtube-hhch` | HHCH | 60 | 20 | 15 |
| `20261008T125501Z-youtube-crdp` | CRDP | 60 | 27 | 15 |
| `20261008T125544Z-youtube-crdh` | CRDH | 60 | 21 | 7 |
| `20261008T145348Z-youtube-cbn` | CBN | 60 | 24 | 18 |

実データから直接確かめられること:

- **`records.json` は `records_raw.json` の `videoId` 重複除去**であり、別の選別はしていない（両者の集合は一致し、行数差は重複のみ）。これは当時のraw棚卸しで確認した処理であり、10-02 test runを研究観測として採用する根拠ではない。
- **エラーペイロードは無い**（各 run のファイルは payload 2 つのみ、`{"error": ...}` を含む文書なし）。
  取得失敗を 0 件と読み替える心配はない。
- **ペイロード形状**は `kind: youtube#searchResult` で、`snippet` に `description` を含まない。これはexporterが処理できる形式の確認であり、2026-10-02 test runを研究観測として扱う根拠ではない。
- **語はペイロード自身で裏づけられる**。検索語そのものは記録されていないが、タイトルに化合物語を含む動画が
  20 本中 5〜24 本ある（用語の揺れ・英字表記の差があるため 100% にはならない）。ディレクトリ名の語と整合する。
- 9 run 合計で **215 行**、run をまたぐ重複が **41 件**あるが、これは公開済みの run 同士でも起きている
  （例: 公開 CBD run ∩ THCH run = 1 件）。重複除去は run 単位という既存の規則のままでよい。
- `snippet.timestamp`（投稿日時）は大半の項目で null（60 行中 5〜14 件のみ非 null）。README の
  「公開日は含まれない」という記載と矛盾しない。

検証コマンド（一次 checkout で実行・読み取りのみ）:

```bash
python3 - <<'EOF'
import json,glob
for d in sorted(glob.glob('datasets/*/data/raw/youtube/20261008T12*')):
    raw=json.load(open(f'{d}/records_raw.json')); flt=json.load(open(f'{d}/records.json'))
    def u(rows):
        s=set()
        for it in rows:
            i=it.get('id'); v=i.get('videoId') if isinstance(i,dict) else i
            if v or (v:=it.get('videoId')): s.add(v)
        return s
    term=d.split('-youtube-',1)[1]
    hits=sum(1 for it in flt if term.replace('-','') in ((it.get('snippet') or {}).get('title') or '').lower().replace('-','').replace(' ',''))
    print(d, len(raw), len(u(raw)), len(flt), len(u(flt)), hits)
EOF
```

## 来歴の制約（再現処理の条件にはしない）

- actor・検索語・取得上限は確認できる記録が無いため「未記録」とする。`records_raw.json` の行数や run ディレクトリ名から
  収集パラメータを推定して記録しない。
- 6 run には `run_metadata.json` が無く、残り 3 run の同名ファイルも収集条件を記述していない。raw は変更・改名・削除せず、
  いずれの `run_metadata.json` もエクスポート手順の入力根拠にしない。
- エクスポートで使う検索語が不明な run は `youtube_runs.csv` の `search_term` を空欄にする。run ID は観測の識別に使うが、
  未記録の検索条件を復元したものとは扱わない。

## owner が決定したこと

- 2026-10-08 の **9 Apify run 全件**（8 化合物 + HHC 1 run）を研究観測の集計対象とする。2026-10-02 の7 runはAPI疎通試験として除外する。
- 2026-10-08 の HHC run は独立した観測として残す。2026-10-02 HHC は試験runであり、反復観測として扱わない。run間の共通 `videoId` は各 `run_id` で保持する。
- actor・検索語・取得上限が未記録であることを methodology と limitation に明記する。推測で埋めない。
- raw は不変とし、3 キーの `run_metadata.json` もそのまま残す。名前変更・削除はしない。
- 同じ raw と同じ exporter から再実行したとき、同じ run 別行・同じ順序の CSV が得られることを実装要件とする。videoId の重複除去は run 内だけで行う。

### CBN の YouTube Data API v3 run（#1 で解決）

`20261004T132844Z-youtube-cbn-2026-09-01-to-2026-10-01` は10-08 Apify CBN runとは別の v3 runで、50件はCBN観測ではない。#1 の owner 決定に従って対象フォルダは削除され、GitHub issue #1 もCLOSED。v3 runは本issueの集計対象に含めない。

## 完了条件

- [x] Exporter allowlist は10-08の9 Apify runのみを含み、10-02の7 API接続テストを除外する。
- [x] テストは試験runの除外、run内重複排除、run間重複保持、安定した行順を検証する。
- [x] 収集条件が未記録の項目は推測せず空欄にする。methodology §2.3 に10-02 test runと10-08観測runの区別を記録する。
- [x] CBN v3 runは #1 に従って除外・削除済み。10-08 Apify CBN runとは別に扱う。
- [ ] 10-08の9 raw runを利用できる場所を確認し、`youtube_runs.csv` / `youtube_videos.csv` を再生成して、9 run / 215 unique rowsとrun別件数を実データから再検算する。現時点ではアクセス可能なcheckoutと `/Users/bookair18/Documents/csv` に該当raw / exportが無く未実施。
- [ ] 出力検算後にREADME・`collection-summary.md`・`reproduce.py`・監査スナップショットを実際の成果物と照合して更新する。新規収集は行わない。
