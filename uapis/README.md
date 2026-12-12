# UAPI Pro Search (uapis.cn) — AI aggregate search

Verified 2026-12-12 from a mainland-China egress. All numbers are observations, not SLA.

## Verdict

Two **anonymous, no-key** endpoints:

| Endpoint | Method | Path | Purpose |
|---|---|---|---|
| Smart search | POST | `/api/v1/search/aggregate` | Web search merging multiple sources, dedupe + rerank, site/filetype/time filters |
| Engine config | GET | `/api/v1/search/engines` | Engine version, features, parameter defaults and caps |

Unique trait: the server merges, dedupes and reranks several search sources. `sources[]` reports which sources actually answered and how long each took; `metadata.rerank_applied` tells whether reranking ran.

```bash
curl -X POST 'https://uapis.cn/api/v1/search/aggregate' \
  -H 'Content-Type: application/json' \
  -d '{"query":"Go latest version"}'
curl 'https://uapis.cn/api/v1/search/engines'
```

Body: `query` (required), `site`, `filetype`, `fetch_full`, `sort` (`relevance|date`), `time_range`, plus undocumented `limit` / `page` / `timeout_ms` exposed by the config endpoint. Response: `total_results`, `results[]{title,url,snippet,domain,source,position,score,publish_time}`, `sources[]{name,status,result_count,elapsed_ms,first_result_host}`, `process_time_ms`, `metadata{dedupe_removed,rerank_applied,content_fetched}`. Errors: 400 `INVALID_REQUEST`/`INVALID_PARAMETER`, 401 `UNAUTHORIZED`, 429 `RATE_LIMIT_EXCEEDED`, 500 `INTERNAL_ERROR`.

## Four traps

1. `limit` is ignored: `limit:3` is echoed in `metadata.request_params` but 25 items come back. Slice client-side.
2. `fetch_full:true` raises latency from 1–2 s to 6.6 s.
3. Guest credits are finite; 429 needs backoff.
4. `robots.txt` has `Disallow: /api/` for `User-agent: *`. These are deliberately called APIs, not a site crawl; respect fair use.

Measured: Chinese query 2.57 s / 25 items; English 0.98 s / 25; `site` 2.13 s; `filetype=pdf` 1.97 s / 19; `time_range=week` 2.15 s; `fetch_full` 6.62 s; empty `query` 400.

Unlike AnySearch (whose anonymous Chinese corpus is court judgments and DOIs), UAPI returns normal Chinese web results — prefer it for Chinese queries.

Skill id: `uapis`, kind `web`, enabled by default, no key required.

Docs: https://uapis.cn/docs/api-reference/post-search-aggregate · https://uapis.cn/docs/api-reference/get-search-engines
