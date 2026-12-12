# UAPI Pro Search（uapis.cn）· AI 集約検索

実測日：2026-12-12（中国大陸からの出口）。数値は当日の観測値であり、保証値ではない。

## 結論

**登録不要・API Key 不要**の 2 エンドポイント。匿名ゲスト枠で呼び出せる。

| エンドポイント | メソッド | パス | 用途 |
|---|---|---|---|
| スマート検索 | POST | `/api/v1/search/aggregate` | 複数ソースを統合し、重複排除と再ランクを行う Web 検索。サイト／ファイル種別／期間フィルタ対応 |
| 検索エンジン設定 | GET | `/api/v1/search/engines` | エンジン版数、対応機能、パラメータ既定値と上限 |

特徴：サーバ側で複数ソースを統合・重複排除・再ランクして返す。`sources[]` に実際に応答したソースと所要時間、`metadata.rerank_applied` に再ランク実施有無が入る。

```bash
curl -X POST 'https://uapis.cn/api/v1/search/aggregate' \
  -H 'Content-Type: application/json' \
  -d '{"query":"量子計算 最新動向"}'
```

リクエスト：`query`（必須）、`site`、`filetype`、`fetch_full`、`sort`（`relevance|date`）、`time_range`、および設定 API が開示する未記載パラメータ `limit`／`page`／`timeout_ms`。レスポンス：`total_results`、`results[]{title,url,snippet,domain,source,position,score,publish_time}`、`sources[]{name,status,result_count,elapsed_ms,first_result_host}`、`process_time_ms`、`metadata{dedupe_removed,rerank_applied,content_fetched}`。エラー：400 `INVALID_REQUEST`／`INVALID_PARAMETER`、401 `UNAUTHORIZED`、429 `RATE_LIMIT_EXCEEDED`、500 `INTERNAL_ERROR`。

## 覚えておくべき 4 点

1. `limit` は効かない。`limit:3` は `metadata.request_params` にエコーされるが、実際は 25 件返る。呼び出し側で切り詰めること。
2. `fetch_full:true` は 1〜2 秒を 6.6 秒に延ばす。
3. ゲスト枠には上限があり、429 にはバックオフで対応する。
4. `robots.txt` は `User-agent: *` に対して `Disallow: /api/`。ここでは明示的な API 呼び出しとして扱い、サイトのクロールには使わない。

実測：中文 2.57 秒／25 件、英文 0.98 秒／25 件、`site` 2.13 秒、`filetype=pdf` 1.97 秒／19 件、`time_range=week` 2.15 秒、`fetch_full` 6.62 秒、空 `query` は 400。

AnySearch の匿名中文コーパスが裁判文書と DOI に偏るのに対し、UAPI は通常の中国語 Web 結果を返す。中文検索ではこちらを優先する。

スキル id：`uapis`、種別 `web`、既定で有効、キー不要。

ドキュメント：https://uapis.cn/docs/api-reference/post-search-aggregate
