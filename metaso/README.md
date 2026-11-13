# Metaso AI Search (metaso.cn)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Conclusion: the web app's anonymous endpoints are fully usable — no API key, no login.**
`POST /api/search/chat` is the real request the web app sends when you ask a question; it returns an SSE stream (reasoning + answer body). `POST /api/search-result` returns the citation records (30 fields). `GET /api/knowledge/detail/<id>` returns a page's full text.

The only gate is one cookie: `tid=<any UUID>`. **Generate a UUID yourself and you are through** (observed: without `tid` the response is 429; with a random UUID a 50 KB stream arrives immediately).

| Endpoint | Prerequisite | Observed |
|---|---|---|
| `POST /api/search/chat` | `Cookie: tid=<UUID>` | 200, SSE stream 50–90 KB |
| `POST /api/search-result` | `Cookie: tid=<UUID>` | 200, 59 KB JSON, 6 citations |
| `GET /api/knowledge/detail/<id>` | `Cookie: tid=<UUID>` | 200, 2–3 KB JSON, page text |
| `GET /api/meta-config/by-key?configKey=outputTheme` | none | 200, 1.1 KB |
| `GET /api/search-template` | none | 200, 6.8 KB |
| `GET /api/my-info` | login | 200 + `{"errCode":401,"errMsg":"需要登录"}` |
| `POST /api/v1/search` | **official API key** | without a key: `{"errCode":2005,"errMsg":"API密钥无效"}` |

> Everything below documents the **web app's anonymous endpoints**, not the official open API.

---

## 1 · Start a search `POST /api/search/chat`

### Request

```http
POST https://metaso.cn/api/search/chat
Content-Type: application/json
accept: text/event-stream
metaso-pc: pc
Cookie: tid=<any UUID>
Referer: https://metaso.cn/
```

### Example

```bash
TID=$(python3 -c 'import uuid;print(uuid.uuid4())')

curl -sS -N -X POST 'https://metaso.cn/api/search/chat' \
  -H 'Content-Type: application/json' \
  -H 'accept: text/event-stream' \
  -H 'metaso-pc: pc' \
  -H "Cookie: tid=$TID" \
  -H 'Referer: https://metaso.cn/' \
  -d '{
    "model": "fast_thinking",
    "stream": true,
    "messages": [{
      "id": "temp-11111111-1111-4111-8111-111111111111",
      "key": "temp-22222222-2222-4222-8222-222222222222",
      "conversationId": "temp-33333333-3333-4333-8333-333333333333",
      "role": "user",
      "content": "量子计算是什么",
      "markdownContent": "量子计算是什么",
      "engineType": "",
      "filter": "all",
      "contentType": 0,
      "mode": "detail"
    }],
    "engineType": "",
    "mode": "detail",
    "filter": "all",
    "outputStyle": "正常",
    "darkMode": false,
    "outputLanguage": "中文",
    "htmlNoDisplayEnable": true,
    "metaso-pc": "pc"
  }'
```

### Request fields

| Field | Observed values | Notes |
|---|---|---|
| `model` | `fast_thinking` / `fast` / `ds` / `pro` | Web default is `fast_thinking` (with reasoning chain); all four are accepted |
| `stream` | `true` | Must be true to get SSE |
| `messages[].content` | Question text | The payload |
| `messages[].markdownContent` | Same as content | For front-end rendering |
| `messages[].id` / `key` / `conversationId` | `temp-<uuid>` form | **The `temp-` prefix is essential** — the front end uses it to mark a local, not-yet-persisted conversation |
| `messages[].filter` | `all` | Search scope |
| `messages[].mode` / top-level `mode` | `detail` | Deep mode |
| `engineType` | `""` / `pdf` / `quanwang` | Empty string = combined; `pdf` = paper library, `quanwang` = whole web (see the demos in `/api/metaso-ai-config`) |
| `outputLanguage` | `中文` | Output language |
| `token` | 152-char base64 ciphertext | The web app sends it; **omitting works** — results still arrive |

### Response (real, first frames)

```
data:{"data":{"id":"2116429832413700097"},"type":"conversation_init"}

data:{"data":{"id":"2116429832443060224"},"type":"user_message_init"}

data:{"data":{"id":"2116429832413700096"},"type":"response_message_init"}

data:{"type":"heartbeat"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-e511-7238-a7c5-f9a15ab88ff3","choices":[{"delta":{"role":"assistant","action":"搜索","reasoning_content":"\n搜索 “人工智能 定义 发展现状 2025 2026”\n"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"role":"assistant","reasoning_content":"搜索到15条结果。"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"took":8.99364948272705,"role":"assistant"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"role":"assistant","content":"**人工智能**（Artificial I"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:[DONE]
```

### Events

| `type` / `object` | Payload | Notes |
|---|---|---|
| `conversation_init` | `data.id` | **Conversation id**, forms `https://metaso.cn/chat/<id>` |
| `user_message_init` | `data.id` | User message id |
| `response_message_init` | `data.id` | Answer message id |
| `heartbeat` | `{type:"heartbeat"}` | Keep-alive, roughly one every 2 s |
| `chat.completion.qa_with_agent` | `choices[0].delta` | The body; see below |
| `error` | `{msg,code,showToast,type}` | Failure, e.g. `{"msg":"Too Many Requests","code":429}` |
| `[DONE]` | — | End of stream |

Fields appearing frame by frame inside `choices[0].delta`:

| Field | Meaning |
|---|---|
| `role` | Always `assistant` |
| `action` | `搜索` — retrieval in progress |
| `reasoning_content` | Reasoning increment ("found 15 results" etc.); concatenate for the full chain |
| `took` | Time for this segment (seconds, float) |
| `content` | **Answer body increment**, Markdown; concatenate frame by frame |

> The top-level `id` (`01a190d3-e511-7238-a7c5-f9a15ab88ff3`) is the `resultId` the next step needs.

### Parsing

```python
import json, requests, uuid

def metaso(question, model="fast_thinking"):
    tid = str(uuid.uuid4())
    body = {
        "model": model, "stream": True,
        "messages": [{
            "id": f"temp-{uuid.uuid4()}", "key": f"temp-{uuid.uuid4()}",
            "conversationId": f"temp-{uuid.uuid4()}", "role": "user",
            "content": question, "markdownContent": question,
            "engineType": "", "filter": "all", "contentType": 0, "mode": "detail",
        }],
        "engineType": "", "mode": "detail", "filter": "all",
        "outputStyle": "正常", "darkMode": False, "outputLanguage": "中文",
        "htmlNoDisplayEnable": True, "metaso-pc": "pc",
    }
    r = requests.post("https://metaso.cn/api/search/chat", json=body, stream=True, timeout=120,
                      headers={"accept": "text/event-stream", "metaso-pc": "pc",
                               "Cookie": f"tid={tid}", "Referer": "https://metaso.cn/"})
    answer, think, result_id, conv_id = [], [], None, None
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        ev = json.loads(payload)
        t = ev.get("type")
        if t == "conversation_init":
            conv_id = ev["data"]["id"]
        elif t == "error":
            raise RuntimeError(ev)
        elif ev.get("object") == "chat.completion.qa_with_agent":
            result_id = ev.get("id") or result_id
            d = ev["choices"][0].get("delta", {})
            if d.get("reasoning_content"):
                think.append(d["reasoning_content"])
            if d.get("content"):
                answer.append(d["content"])
    return {"conversation": conv_id, "resultId": result_id,
            "answer": "".join(answer), "thinking": "".join(think)}
```

---

## 2 · Fetch citations `POST /api/search-result`

The `id` from the previous stream is the `resultId`.

### Request

```http
POST https://metaso.cn/api/search-result
Content-Type: application/json
Cookie: tid=<UUID>

{"resultId":"01a190d3-e511-7238-a7c5-f9a15ab88ff3"}
```

### Response (real, first citation trimmed)

```json
{
  "errCode": 0,
  "errMsg": "success",
  "data": {
    "citations": [
      {
        "id": "9971e3ba-b937-4add-976d-6ff4b53ab6f4",
        "title": "2026-2030年全球及中国汞监测行业技术与市场分析报告（GEPD7M5K1S2L）",
        "link": "https://m.gepresearch.com/75/view-1108366-1.html",
        "snippet": "▉ 报告目录 第一章 行业概述与研究方法 …",
        "date": "2026年07月09日",
        "publish_date_str": "2026-07-09",
        "publish_date": 1783526400,
        "author": "GEP Research",
        "institution": "GEP Research",
        "site": ["m.gepresearch.com", "gepresearch.com", "com"],
        "authority": 4,
        "article_type": "行业分析报告"
      }
    ]
  }
}
```

### Fields (30, as observed in full)

| Field | Type | Notes |
|---|---|---|
| `id` / `file_uuid` | string | Document id, usable with `knowledge/detail` |
| `title` / `orig_title` / `orig_o_title` | string | Title; `orig_*` are untruncated originals |
| `link` | string | Landing page |
| `snippet` | string | Matched fragment (may be long — a slice of the body) |
| `date` / `publish_date_str` | string | Display date / ISO date |
| `publish_date` / `update_date` | int / string | Timestamp / ISO time |
| `orig_date` | string | Original publication date |
| `author` / `author_ori` / `authors` / `authors_ori` | string / list | Authors; `*_ori` are the originals |
| `institution` | string | Institution |
| `site` | list | Domain split, e.g. `["m.gepresearch.com","gepresearch.com","com"]` |
| `ids` | list | Deduplicated set equivalent to `link` |
| `authority` | int | Authority score (4 observed) |
| `article_type` | string | Article type (`行业分析报告` etc.) |
| `language` | string | `ZH` / `EN` |
| `type` | string | `chunk` = body slice |
| `chunk_id` | int | Slice index |
| `engine` | string | Source engine, e.g. `meta` |
| `version` | int | Document version |
| `rank_policy_score` | float | Ranking score 0–1 |
| `rank_policy_adjustment` | float | Ranking adjustment |
| `display.refer_id` | int | **The footnote number used in the answer body**, matching `[1]` |
| `origin_ids` | list | Set of citation numbers |
| `agent_qa_meta` | object | The sub-query that produced it: `{query, display, id}` |
| `meta` | list | Extra metadata |

> `display.refer_id` is the key that maps an `[n]` marker in the answer back to a concrete link.

---

## 3 · Page full text `GET /api/knowledge/detail/<id>`

```http
GET https://metaso.cn/api/knowledge/detail/8701568319464501249
Cookie: tid=<UUID>
```

```json
{"errCode":0,"errMsg":"success","data":{"id":"…","dirRootId":"…","name":"…","byUser":"…","description":"…"}}
```

Returns the document's text/description; `data.id` corresponds to a citation's `id` / `file_uuid`.

---

## 4 · Search via URL (no code required)

The web app accepts the question straight in the URL; the server creates the conversation and redirects:

```
https://metaso.cn/?q=<URL-encoded question>
```

Observed: redirects to `https://metaso.cn/chat/2116430779699875841` with the full answer rendered. Good for a quick liveness check of the endpoint.

---

## 5 · Rate limiting (important)

Anonymous calls are capped **per IP**. When exceeded, the stream still opens with `conversation_init`, then immediately emits:

```
data:{"msg":"Too Many Requests","code":429,"showToast":false,"type":"error"}
data:[DONE]
```

Detection: look for `"code":429` inside the stream, never at the HTTP status (**it is always 200**).

`search-result` and `knowledge/detail` are not affected by this cap (repeated requests returned normally in testing).

---

## 6 · How this differs from the official API

| Aspect | Web anonymous endpoint | Official API |
|---|---|---|
| Address | `metaso.cn/api/search/chat` | `metaso.cn/api/v1/search` |
| Auth | `Cookie: tid=<UUID>` | `Authorization: Bearer <Key>` |
| Response | SSE stream (reasoning + body + citation ids) | One-shot JSON |
| Cost | none | billed per official pricing |
| Stability | changes with front-end releases | versioned commitment |

Real response from the official endpoint without a key:

```json
{"errCode":2005,"errMsg":"API密钥无效"}
```

---

## Disclaimer

This document records publicly accessible HTTP endpoints and real responses of the web app for interoperability and accessibility research; it contains no scraping tooling. No account credentials are used — `tid` is a locally generated random UUID. Keep request rates well below human usage, and respect the target site's terms of service. Endpoints may change at any time.
