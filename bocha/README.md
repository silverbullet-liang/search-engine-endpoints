# Bocha AI Search (bocha.cn / api.bochaai.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Conclusion: no anonymous channel. Two separate surfaces, both gated — the consumer site needs a logged-in account token, the open API needs a paid API key.**

| Surface | Endpoint | Anonymous result |
|---|---|---|
| Consumer site | `POST https://bocha.cn/api/v1/question/msearch?rid=<uuid>` | **401** `{"status":401,"error":"Unauthorized","message":"Invalid token"}` |
| Open API | `POST https://api.bochaai.com/v1/web-search` | **401** `{"code":"401","message":"Invalid API KEY","log_id":"…"}` |
| Open API | `POST https://api.bochaai.com/v1/agent-search` | **401** same body |
| Open API | `POST https://api.bochaai.com/v1/rerank` | **400** `Missing parameter model` — parameter check runs before the key check |

A `Bearer` token from `localStorage.access_token` is attached by the front end to every `/api/v1` call; the `/open/v1` prefix exists in the bundle as a keyless variant but every path under it that we guessed returned **404**, and `/open/v1/question/msearch` returned `{"status":404,"error":"Not Found","path":"/open/v1/question/msearch"}`. No unauthenticated path was found on either host.

This page therefore documents the contract shape rather than expected payloads. Everything below is either (a) the server's own refusal, observed live, or (b) read statically from the site's JavaScript bundle — never guessed.

---

## 1 · Consumer site: streamed search `POST /api/v1/question/msearch`

### Shape (static evidence: chunk `951-0762cf30a4591d9d.js`, module 6839)

```js
fetch(`https://bocha.cn/api/v1/question/msearch?rid=${rid}`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ query, model, botId })
})
```

- `rid` — a client-generated request id (a 32-hex UUID works as a shape; the server rejected ours for the missing token, not the id).
- Body keys: `query`, `model`, `botId` for a new question; `questionId`, `answerId`, `botId`, `model` for a follow-up on the same thread. An empty `model` and empty `botId` are what the front end sends when the user has not picked an agent.
- Transport is **SSE**, terminated by a literal `data:[DONE]` line.

### Event types

Each SSE `data:` line is one JSON object with a `card_type` discriminator. The front end's `switch` (verbatim from the bundle) handles exactly these:

| `card_type` | Payload location | Meaning |
|---|---|---|
| `search_question` | `arguments.messages.question_id` | Question accepted, id assigned |
| `search_tags` | `arguments` | Query rewrites / tags |
| `search_sources` | `arguments` | Web sources |
| `search_images` | `arguments` | Image results |
| `search_videos` | `arguments` | Video results |
| `search_answer` | `arguments` | Streamed answer text |
| `search_follow` | `arguments` | Follow-up suggestions |
| `search_error` | `arguments.messages` | Error string; one value, `QUERY_TEXT_NOT_SAFE`, triggers a separate content-moderation UI |

Any other `card_type` is silently dropped — the parser has no `default` branch.

### Normalised answer object (static evidence, chunk `c692.js`)

The reducer that consumes `search_answer` produces:

```
answer_id  answer_text  answer_search_engine  feedback_type
bot_id     bot_name     created_at            sources  images  videos  followUps
```

`answer_search_engine` values `common_chat_agent`, `bocha_search:websearch`, `bocha_search:esgexpert` are mapped to `tongyi-turbo` before rendering. Element shapes inside `sources` / `images` / `videos` could not be observed — those arrays only exist behind a valid token.

---

## 2 · Open API: `POST /v1/web-search`

Documented on `open.bochaai.com`. Keyed, `Authorization: Bearer <KEY>`.

```bash
curl --location 'https://api.bochaai.com/v1/web-search' \
--header 'Authorization: Bearer Your-API-KEY' \
--header 'Content-Type: application/json' \
--data '{
  "query": "告诉我阿里巴巴2024年ESG报告的重点",
  "freshness": "oneYear",
  "summary": true,
  "count": 8
}'
```

### Request

| Field | Type | Notes |
|---|---|---|
| `query` | string | Natural-language query; the vendor's selling point is that it accepts sentences, not keyword strings |
| `freshness` | string | Time window. `oneYear` appears in the official example; other enumerations were **not verified** |
| `summary` | bool | Adds a model-written `summary` per result |
| `count` | int | Result count; `8` in the official example, upper bound **not verified** |

### Response

```json
{
  "_type": "SearchResponse",
  "queryContext": { "originalQuery": "告诉我阿里巴巴2024年ESG报告的重点" },
  "webPages": {
    "webSearchUrl": "https://bochaai.com/search?q=...",
    "totalEstimatedMatches": 606721,
    "value": [
      {
        "id": "https://api.bochaai.com/v1/#WebPages.0",
        "name": "阿里巴巴发布2024年ESG报告 持续推进减碳与数字化普惠",
        "url": "https://www.alibabagroup.com/document-1752073403914780672",
        "siteName": "阿里巴巴集团",
        "siteIcon": "https://th.bochaai.com/favicon?domain_url=...",
        "snippet": "阿里巴巴集团发布《2024 财年环境、社会和治理（ESG）报告》…",
        "summary": "报告显示，阿里巴巴扎实推进减碳举措…",
        "datePublished": "2024-07-22T00:00:00+08:00"
      }
    ]
  }
}
```

The envelope deliberately mirrors Bing's `SearchResponse` (`webPages.value`, `totalEstimatedMatches`), which makes it a near drop-in for code already parsing Bing. `summary` only appears when `summary:true` is requested.

### Other products on the same host

| Product | Path | Anonymous |
|---|---|---|
| Web Search API | `/v1/web-search` | 401 Invalid API KEY |
| Agent Search API | `/v1/agent-search` | 401 Invalid API KEY |
| Semantic Reranker | `/v1/rerank` | 400 `Missing parameter model` → with a model name, 404 `Invalid rerank model` |

`/v1/rerank` is the interesting one: it validates `model` **before** the key, so malformed calls are distinguishable from unauthenticated ones. The model identifier that the endpoint accepts was not found in the public page (the page names the model family `bocha-semantic-reranker`, but that string was rejected), so treat the exact value as unknown.

---

## 3 · What this means in practice

- **Want Bocha search results?** Register at `open.bochaai.com`, get a key, pay per the pricing page. There is no scraping shortcut — both surfaces answer 401, and the consumer site's token comes from its own login flow.
- **Already parsing Bing?** `webPages.value[]` with `name`/`url`/`snippet` maps one-to-one onto Bing's `webPages.value[]` with `name`/`url`/`snippet`; only `siteName`, `siteIcon` and `datePublished` are additions.
- **Don't assume `freshness` values.** Only `oneYear` is confirmed by the vendor's own example.

---

## 4 · Refusal shapes

| Situation | Response |
|---|---|
| Consumer site, no token | HTTP 401 `{"timestamp":"…","status":401,"error":"Unauthorized","message":"Invalid token","path":"/api/v1/question/msearch"}` |
| Open API, no key | HTTP 401 `{"code":"401","message":"Invalid API KEY","log_id":"8ebf3dc5fdc0a3b1"}` |
| Open API, unknown path | HTTP 404 `{"timestamp":"…","status":404,"error":"Not Found","message":"No message available"}` |
| Rerank, missing model | HTTP 400 `{"message":"Missing parameter model","code":"400","log_id":"…"}` |

Note that error bodies differ by surface: the consumer site emits a Spring-style `{timestamp,status,error,message,path}` envelope, the open API emits `{code,message,log_id}`. A single parser will not handle both.

---

## 5 · Compliance

`https://bocha.cn/robots.txt` and `https://open.bochaai.com/robots.txt` — this repository records published API contracts. The keyed tier is a commercial service governed by its own terms; nothing here proposes bypassing the key. No fingerprint spoofing, no token harvesting.

---

Unofficial notes, verified 2026-11-13 from a China-mainland egress. Static-evidence items are labelled as such; three of the four endpoints below the open API were not exercised past their parameter check.
