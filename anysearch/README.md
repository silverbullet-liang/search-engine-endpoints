# AnySearch (api.anysearch.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Conclusion: fully anonymous, four endpoints, no key needed.** `POST /v1/search` returned `code:0` with real web results on the first try, with no `Authorization` header, no cookie and no signature. An API key only raises the rate limit — it is not a gate.

Two properties matter more than the endpoint count:

1. **The index is selected by the query language, not by `zone`.** An English query returns mainstream web pages (IBM / Wikipedia / NIST). A Chinese query falls back to a Chinese-language corpus that, for anonymous callers, is dominated by court judgments and DOI records — technically "results", practically useless. Measured four times with four different Chinese queries, the composition never changed.
2. **`/v1/extract` is anonymous too.** Search plus full-page text extraction in one service, no key.

| Path | Observed | Notes |
|---|---|---|
| `POST /v1/search` | 200, `code:0`, 1.2–1.4 s | **Works anonymously.** 10 results max |
| `POST /v1/extract` | 200, `code:0` | **Works anonymously.** Returns `title` + `content` |
| `GET /v1/sub-domains?domain=<d>` | 200 | **Works anonymously.** Enumerates vertical search tags |
| `POST /v1/auth/email/register` | 200 | Email-only registration, returns a plaintext key **once** |
| `POST https://api.anysearch.com/mcp` | — | MCP transport advertised on the site; not exercised here |

---

## 1 · Search `POST /v1/search`

### Request

```http
POST https://api.anysearch.com/v1/search
Content-Type: application/json
```

```json
{
  "query": "quantum computing",
  "max_results": 5,
  "zone": "intl"
}
```

No auth header required. `zone` accepts exactly two values.

### Parameters

| Param | Type | Observed behaviour |
|---|---|---|
| `query` | string | Required. Empty or missing → `{"code":-1,"message":"Query is required."}` |
| `max_results` | int | Clamped to 10. `1`→1, `10`→10, `11`→10, `50`→10 |
| `tag` | string | Vertical tag, e.g. `finance.quote`. Must be a value returned by `/v1/sub-domains`, otherwise `Invalid tag: <x>.` |
| `params` | object | Per-tag parameters; required ones must be present, pass `""` when not applicable |
| `zone` | string | `cn` or `intl`. Anything else → `Invalid zone: us. Valid values: cn, intl.` |
| `language` | string | `zh` / `en` / `ja` observed accepted; affects result language, not which corpus answers a Chinese query |

### Response

```json
{
  "code": 0,
  "message": "success",
  "request_id": "7f6734cde59b43ac9d82cdc13e5291f4",
  "data": {
    "results": [
      {
        "title": "What Is Quantum Computing? | IBM",
        "url": "https://www.ibm.com/think/topics/quantum-computing",
        "snippet": "…",
        "content": "…"
      }
    ],
    "metadata": { "total_results": 3, "search_time_ms": 1384 }
  }
}
```

Every result carries exactly four keys: `title`, `url`, `snippet`, `content`. `content` is a longer extract of the page, not the full text — use `/v1/extract` for that.

### Measured: language decides the corpus

| Query | `zone` | First result |
|---|---|---|
| `quantum computing` | `intl` | IBM, "What Is Quantum Computing?" |
| `quantum computing` | `cn` | Nothing useful — Chinese court judgments |
| `量子计算` | `intl` | 上海孚天量子科技有限公司…买卖合同纠纷民事裁定书 |
| `量子计算` | `cn` | Same court-judgment corpus |
| `苹果发布会` | `cn` | 苹果公司与北京中文在线…侵害作品信息网络传播权纠纷 |
| `deepseek` | `cn` | zenodo.org DOI records |

`zone` therefore does not filter by region the way one would expect; a Chinese query never reached the English web index. **For Chinese-language retrieval this endpoint is not a substitute for Shenma / Baidu / Yuanbao.**

### Rate limit

```http
x-ratelimit-limit: 10
x-ratelimit-remaining: 8
x-ratelimit-reset: 1794571507
```

14 sequential requests in 33 s all returned 200 with the counter pinned at 8 — the header is not a live counter at this granularity. Anonymous access is documented by the vendor as "lower rate limits and quota", without publishing numbers.

---

## 2 · Vertical search

Vertical search goes through the same `/v1/search` endpoint with `tag`. Enumerate valid tags first:

```bash
curl -sS 'https://api.anysearch.com/v1/sub-domains?domain=academic'
```

```json
{
  "code": 0,
  "data": {
    "domains": [{
      "domain": "academic",
      "description": "Scholarly paper search, biomedical literature, preprints, citations, datasets",
      "sub_domains": [
        {"sub_domain": "academic.citation", "description": "Citation relationships…"},
        {"sub_domain": "academic.dataset",  "description": "Research datasets…"},
        {"sub_domain": "academic.paper",    "description": "Cross-discipline paper search…"},
        {"sub_domain": "academic.person",   "description": "Academic person search by name or ORCID…"}
      ]
    }],
    "topology_version": 5
  }
}
```

### Domains and tags measured 2026-11-13

| Domain | Tags |
|---|---|
| `finance` | `finance.calendar` (+ quote/fundamental/news tags in the same domain) |
| `academic` | `academic.citation`, `academic.dataset`, `academic.paper`, `academic.person` |
| `travel` | `travel.flight`, `travel.flight_status` |
| `health` | `health.drug`, `health.stats`, `health.trial` |
| `code` | `code.doc`, `code.snippet` |
| `legal` | `legal.enforcement` (+ statutes/legislation tags) |
| `gaming` | `gaming.esports`, `gaming.store` |
| `film` | `film.torrent` |
| `business` | `business.company`, `business.jobs`, `business.people`, `business.trade` |
| `security` | `security.intel`, `security.noise`, `security.scan`, `security.vuln` |
| `ip` | `ip.global` |
| `energy` | `energy.electricity`, `energy.production` |
| `environment` | `environment.aqi` |
| `agriculture` | `agriculture.fao` |
| `resource` | `resource.image` |
| `social_media` | `social_media.social_media` |

`domain=web` and `domain=none` are not domains: they return `{"code":-1,"message":"Capabilities temporarily unavailable."}`.

### Example: live quote

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/search' \
  -H 'Content-Type: application/json' \
  -d '{"query":"AAPL","max_results":2,"tag":"finance.quote",
       "params":{"type":"stock","symbol":"AAPL","cn_code":""}}'
```

```
Apple Inc. (AAPL) | $354.88 ▼-0.14% · 7d: High $359.37 / Low $338.30
LS 1x Apple Tracker ETC (AAPL.L) | $672.65 ▲5.48%
```

`params` keys declared as required must all be sent; omitting one is a backend validation error. Send the empty string rather than dropping the key.

### Example: image search

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/search' \
  -H 'Content-Type: application/json' \
  -d '{"query":"data center server room","max_results":3,"tag":"resource.image"}'
```

```json
{
  "title": "Contemporary computer on support between telecommunication racks…",
  "url": "https://www.pexels.com/photo/black-hardwares-on-data-server-room-4597280/",
  "snippet": "📷 Brett Sayles · 5568×3712",
  "content": "https://images.pexels.com/photos/4597280/pexels-photo-4597280.jpeg"
}
```

For `resource.image`, `content` is the **direct image URL** and `snippet` is a size/author line — the field roles differ from web search. Sources observed: pexels, pixabay. Relevance is loose: a query about a quantum computer returned an office-meeting photo first, so validate by keyword rather than trusting rank.

---

## 3 · Extract `POST /v1/extract`

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/extract' \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
```

```json
{
  "code": 0,
  "data": {
    "url": "https://example.com",
    "title": "Example Domain",
    "content": "This domain is for use in documentation examples…"
  }
}
```

Failure shape — a host blocked at the network layer, or JS-only content:

```json
{"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

HTTP status is `422` for that error, not `200`. This was also the response for a site that is unreachable from this sandbox entirely (see the QingSearch page), which makes `/v1/extract` a usable reachability probe from a third-party vantage point.

---

## 4 · API key (optional)

Registration is one call, email only, no verification code:

```bash
curl -s -X POST 'https://api.anysearch.com/v1/auth/email/register' \
  -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com"}'
```

The plaintext key is returned **once** in the success payload; store it yourself. A key is sent as `Authorization: Bearer <key>` and buys higher limits, no extra capability. **This document was produced entirely on the anonymous path.**

---

## 5 · Refusal shapes

| Situation | Response |
|---|---|
| No `query` | `{"code":-1,"message":"Query is required."}` |
| Bad `zone` | `{"code":-1,"message":"Invalid zone: us. Valid values: cn, intl."}` |
| Bad `tag` | `{"code":-1,"message":"Invalid tag: web."}` |
| Unknown domain | `{"code":-1,"message":"Capabilities temporarily unavailable."}` |
| No `domain` on sub-domains | `{"code":-1,"message":"At least one domain parameter is required."}` |
| Extract blocked | HTTP 422, `error_code:"extract_failed"` |

Note the pattern: business errors are HTTP 200 with `code:-1`; only the extract failure used a 4xx status. Branch on `code`, not on the HTTP status.

---

## 6 · Compliance

`https://api.anysearch.com/robots.txt` — the service publishes its own skill (`github.com/anysearch-ai/anysearch-skill`, Apache-2.0) and documents anonymous access explicitly; this repository records the contract it publishes, verified against live responses. Vendor terms govern commercial use of the keyed tier. No fingerprint spoofing or captcha bypass is involved anywhere in this document.

---

Unofficial notes, verified 2026-11-13 from a China-mainland egress. Field values are observations, not guarantees.
