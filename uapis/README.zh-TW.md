# UAPI Pro Search（uapis.cn）· AI 聚合搜尋

實測日期：2026-12-12（中國大陸出口）。以下數字均為當日觀測值，非服務方承諾。

## 結論

兩個**免註冊、免 API Key** 的端點，匿名訪客積分即可呼叫：

| 端點 | 方法 | 路徑 | 用途 |
|---|---|---|---|
| 智慧搜尋 | POST | `/api/v1/search/aggregate` | 網頁搜尋，多來源合併去重與重排，支援站內／檔案類型／時間過濾 |
| 搜尋引擎設定 | GET | `/api/v1/search/engines` | 引擎版本、支援特性、參數預設值與上限 |

特點：服務端把多個來源合併、去重、重排後統一回傳。`sources[]` 列出實際命中的來源與耗時，`metadata.rerank_applied` 說明是否執行重排。

```bash
curl -X POST 'https://uapis.cn/api/v1/search/aggregate' \
  -H 'Content-Type: application/json' \
  -d '{"query":"量子計算 最新進展"}'
```

請求體：`query`（必填）、`site`、`filetype`、`fetch_full`、`sort`（`relevance|date`）、`time_range`，以及設定端點揭露但未寫入文件的 `limit`／`page`／`timeout_ms`。回傳：`total_results`、`results[]{title,url,snippet,domain,source,position,score,publish_time}`、`sources[]{name,status,result_count,elapsed_ms,first_result_host}`、`process_time_ms`、`metadata{dedupe_removed,rerank_applied,content_fetched}`。錯誤：400 `INVALID_REQUEST`／`INVALID_PARAMETER`、401 `UNAUTHORIZED`、429 `RATE_LIMIT_EXCEEDED`、500 `INTERNAL_ERROR`。

## 四個必記的坑

1. `limit` 無效：`limit:3` 會在 `metadata.request_params` 回顯，但仍回 25 筆，需自行截斷。
2. `fetch_full:true` 讓耗時從 1–2 秒升到 6.6 秒。
3. 訪客積分有限，429 需退避重試。
4. `robots.txt` 對 `User-agent: *` 明列 `Disallow: /api/`；本倉庫將其視為明確呼叫的 API，不用於爬取網站內容。

實測：中文 2.57 秒／25 筆；英文 0.98 秒／25 筆；`site` 2.13 秒；`filetype=pdf` 1.97 秒／19 筆；`time_range=week` 2.15 秒；`fetch_full` 6.62 秒；空 `query` 回 400。

技能 id：`uapis`，模組 `web`，預設啟用，無須金鑰。

文件：https://uapis.cn/docs/api-reference/post-search-aggregate
