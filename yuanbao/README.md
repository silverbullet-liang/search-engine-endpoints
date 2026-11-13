# Yuanbao Search (so.qq.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Conclusion: anonymously usable, two endpoints, zero keys and zero login.**
Search is pure server-side rendering: `GET /isearch?query=&quick=1` returns the result page itself, with the data hidden inside the HTML as a Next.js **RSC flight** payload (`self.__next_f.push([1,\"…\"])`). What you see in the DOM is a `<template>` placeholder; the real content is entirely inside that flight text. Suggestions are a separate legacy JSONP + **GBK** endpoint.

| Path | Observed | Notes |
|---|---|---|
| `GET /isearch?query=<kw>&quick=1` | 200, ~350–420 KB | **Works**, AI answer + sources + image-text + related searches |
| `GET /isearch?query=<kw>&quick=1&page=2` | 200, ~210 KB | **Works**, real paging (≤2 items overlap with page 1) |
| `GET /isearch?...&page=10` | 200, ~63 KB | Empty results; the ceiling is roughly 6–8 pages |
| `GET sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<kw>&m=<cb>` | 200, 424 B | **Works**, suggestions (JSONP + GBK) |
| `POST lizhiassistant.search.qq.com/browser_aimode/aimode/session_list_page` | 200 | Session list. Body needs `uid` + `verify{salt,timestamp,sign}` |
| `POST .../browser_aimode/aimode/query_new` | — | The front end's actual search API; signature algorithm unpublished (§5) |

---

## 1 · Search `GET /isearch`

### Request

```http
GET https://so.qq.com/isearch?query=<keyword>&quick=1&page=<1..6>
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36
```

**No cookie, no signature.** The first response sets `cuid=…`, but results come back without it too.

### Parameters

| Param | Required | Observed behaviour |
|---|---|---|
| `query` | yes | Keyword, UTF-8 URL-encoded |
| `quick=1` | recommended | Quick mode; without it results still arrive, but whether an AI answer is generated depends on query shape |
| `page` | no | 1–6 valid; `page=10` returns nothing; `pn` is ignored (0 bytes) |
| `sessiontime` / `sourceid` / `bddn` / `brnd` | — | Front-end navigation tracking, droppable |

### Example

```bash
curl -sS 'https://so.qq.com/isearch?query=%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97%E6%98%AF%E4%BB%80%E4%B9%88&quick=1' \
  -H 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36' \
  -o yb.html
```

### Response structure

HTTP 200 + HTML. Results are not in the DOM but in the flight stream:

```html
<script>self.__next_f.push([1,"28:T8738,{\"base_info\":{\"classid\":\"81208005\",…\"])
</script>
```

Concatenate every `self.__next_f.push([1,\"…\"])` string and unescape it to get one flight text containing:

- `<id>:T<hex_len>,<JSON fragment>` — text block with real data (the length after `T` is a **hex byte count**)
- `<id>:<JSON>` — ordinary RSC rows

Two payload shapes appear, depending on query form:

| Query shape | Example | Returns |
|---|---|---|
| Question form | `量子计算是什么` | AI answer (`longanswer`) + 17 sources + 6 image-text + 5 related searches |
| Keyword form | `量子计算` | Web/image-text results only (19 items), no AI answer |

### Response example (AI-answer type, real data trimmed)

```json
{
  "base_info": {
    "classid": "81208005",
    "classtag": "MULTIHIT.YOUZHIWENDA.81208005",
    "longanswer": "\n量子计算是一种**遵循量子力学规律、利用量子比特进行信息处理的全新计算模式**，与传统计算机（经典计算）有本质区别。\n\n**核心区别：**\n…",
    "shortanswer": "",
    "title": "量子计算是什么意思",
    "tplid": "40_249",
    "url": "doc_lizhi_yuanbao_nearline_v23cb31b43d00ce90eefbf82a1be4dd830"
  },
  "data": {
    "answer_id": "deb95d77b4ae5554b0d57677e8324b34_1793472913",
    "display_type": "hunyuan",
    "debug_model": "元宝api",
    "fake_search_doccnt": 20,
    "gen_time": "1793472913",
    "session_id": "yuanbao_nearline_v2_b055d14a-2634-4e8e-9c3f-1109eb539634",
    "sup_list": [
      {
        "sup_num": "1",
        "sup_title": "祖冲之三号：让“计算”不走寻常路",
        "sup_url": "https://www.kepuchina.cn/article/articleinfo?business_type=100&ar_id=560392",
        "sup_source": "www.kepuchina.cn",
        "sup_passage": "什么是量子计算 量子计算是一种基于量子力学原理的新型计算模式,…",
        "sup_date": "",
        "sup_passage_score": 0
      }
    ],
    "extend_docs": {
      "doc_list": [
        {
          "content": "什么是量子计算，什么是量子计算机",
          "datetime": "2025-11-15",
          "h5_url": "https://news.html5.qq.com/article?tabId=0&tagId=0&docId=8218263443315435842&showAttach=0&ch=999892",
          "image": "http://qqpublic.qpic.cn/qq_public/0/28-…",
          "ext": { "cid": "8218263443315435842", "res_type": "qieimagetext" }
        }
      ]
    },
    "extend_queries": {
      "version": "Hunyuan13B",
      "query_list": [
        { "query": "量子计算需要多少钱一台？" },
        { "query": "量子计算机的十大误区是什么？" }
      ]
    },
    "steps": {
      "step": [
        {
          "answer_summary_exp": "量子计算是一种遵循量子力学规律的全新计算模式，其核心区别在于<highlight>…</highlight>。",
          "answer_summary_module_exp": "<summary-module>…"
        }
      ]
    }
  }
}
```

### Fields

**`base_info`**

| Field | Notes |
|---|---|
| `longanswer` | **AI answer body, Markdown**, with `**bold**`, lists, footnote markers |
| `shortanswer` | Short answer, empty most of the time |
| `title` | Rewritten title at generation time (may differ from your query) |
| `url` | Internal document id, e.g. `doc_lizhi_yuanbao_nearline_v…` — not a fetchable link |
| `classid` / `classtag` / `tplid` | Classification and template ids |

**`data.sup_list[]` (cited sources)**

| Field | Notes |
|---|---|
| `sup_num` | **Footnote number**, matching `[n]` in `longanswer` |
| `sup_title` | Source title |
| `sup_url` | Source link |
| `sup_source` | Source domain |
| `sup_passage` | The quoted passage |
| `sup_date` | Date, often empty |
| `sup_passage_score` | Passage match score, 0 in testing |

**`data.extend_docs.doc_list[]` (image-text results)**

| Field | Notes |
|---|---|
| `content` | Title/summary text |
| `h5_url` / `url` | Landing page |
| `image` | Thumbnail (`qqpublic.qpic.cn`) |
| `datetime` | Date |
| `ext` | Extras: `cid` / `res_type` (`qieimagetext` etc.); videos add `vid`, `video_duration` |
| `source` | `{icon, name}` site info (present on some items) |

**`data.extend_queries.query_list[]`** — related searches, `{query}`

**`data.steps.step[]`** — reasoning steps, `answer_summary_exp` (contains `<highlight>` tags) and `answer_summary_module_exp`

**Other useful `data` fields**

| Field | Notes |
|---|---|
| `session_id` | Conversation id, `yuanbao_nearline_v2_<uuid>` |
| `answer_id` | Answer id |
| `fake_search_doccnt` | Documents retrieved (20 in testing) |
| `display_type` / `debug_model` / `model_type` | `hunyuan` / `元宝api` |
| `head_video` | Top video card |
| `entity_infos` | Entity hints, `{entity_idx, entity_type, search_query, text}` |

### Extraction

```python
import json, re, urllib.parse, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/156.0.0.0"

def flight_text(html):
    parts = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html)
    return "".join(json.loads(p) for p in parts)

def object_at(text, start):
    """Bracket-match a JSON object starting at `start`, honouring string escapes."""
    depth, i, in_str, esc = 0, start, False, False
    while i < len(text):
        c = text[i]
        if in_str:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': in_str = False
        else:
            if c == '"': in_str = True
            elif c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0: return text[start:i + 1]
        i += 1
    return None

def search(kw, page=1):
    url = "https://so.qq.com/isearch?query=%s&quick=1&page=%d" % (urllib.parse.quote(kw), page)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    t = flight_text(html)
    i = t.find('{"base_info"')
    return json.loads(object_at(t, i)) if i >= 0 else None
```

### Traps

1. **Results are not in the DOM.** Scraping `<li class="js-result-card-data">` only yields the `<template>` placeholder; the content is pushed later via flight chunks. You must parse the RSC stream.
2. **The `T` block length is hexadecimal**: `28:T8738,` means the next 0x8738 = 34616 bytes of text, not characters.
3. **Matched terms are wrapped in private-use characters**: `\ue40a量子计算\ue40b` (U+E40A / U+E40B), the same trick Bing uses with U+E000. Strip them.
4. **AI answers are generated only for question-form queries.** `量子计算` has no answer, `量子计算是什么` does — the endpoint is not flaky.
5. **Two kinds of `url`**: `base_info.url` is an internal document id; `sup_url` / `h5_url` are the real links.
6. **Paging parameters other than `page` fail silently**: `pn=2` returns 0 bytes without an error.

---

## 2 · Suggestions `GET sor.html5.qq.com/api/getsug`

### Request

```http
GET https://sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<keyword>&m=<jsonp callback name>
Referer: https://so.qq.com/
```

### Response example (real, GBK-decoded)

```javascript
jsonp_1(["量子",["量子密信","量子资源网","量子战队","量子计算","量子纠缠","量子理论","量子领域是什么概念","量子特攻","量子宇宙","量子纠缠与心灵感应"],["0;3;0;0","1;15;0;0",…],["","","",…],["0"],"","suglabId_1",{"SessionId":"07beb7a0ab78e1d183a1355da32672e2"},-1)
```

### Structure

| Position | Content |
|---|---|
| `[0]` | Original query |
| `[1]` | **Suggestion array** (10 items) |
| `[2]` | Per-item type/weight string, e.g. `0;3;0;0` |
| `[3]` | Extra flags, mostly empty strings |
| `[4]` | Constant `["0"]` |
| `[6]` | `{"SessionId": "…"}` |
| trailing `-1` | **Not part of the JSON** — drop it when parsing |

### Traps

1. **The response is GBK, not UTF-8.** `.decode("utf-8")` produces mojibake.
2. **It is not a single JSON value**: the whole body is `jsonp_1(<array>,-1)` with an extra `,-1`. Use `JSONDecoder().raw_decode()` for the first value only, or cut at the first `]`.
3. The callback name `m` is arbitrary and echoed back verbatim.

```python
import json, urllib.request
url = ("https://sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult"
       "&key=%E9%87%8F%E5%AD%90&m=jsonp_1")
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://so.qq.com/"})
raw = urllib.request.urlopen(req, timeout=15).read().decode("gbk", "replace")
data, _ = json.JSONDecoder().raw_decode(raw, raw.find("(") + 1)
suggestions = data[1]          # 10 strings
```

---

## 3 · Plain-result type (no AI answer)

Statements such as `量子计算` or `iPhone 16 评测` produce no AI answer; the flight carries ordinary search results instead, in `data.doc_list[]`. Each item has `title` / `url` / `source` / `time` / `snippet` / `image`.

Paging behaves identically to the AI-answer type.

---

## 4 · Anti-bot and runtime

- No CAPTCHA, no risk-control wall; direct calls work.
- The first response sets a `cuid` cookie; omitting it changes nothing.
- Responses are large (350–420 KB) — do not `json.loads` the whole page.
- Above ~5 concurrent requests you will occasionally get 200 with an empty flight. Lower the concurrency.

---

## 5 · Internal business API (not fully reversed, recorded only)

`lizhiassistant.search.qq.com/browser_aimode/aimode/*` is the front end's real business API: `query_new` for search, `session_list_page` for the session list. The request body carries `verify{salt,timestamp,sign}` where `sign` is about 122 hex characters (probably a 1024-bit RSA signature). The algorithm is not public — `generateAuthSign(query)` is invoked but its implementation is not exposed in the downloaded chunks.

Only `session_list_page` was confirmed callable anonymously (it returns an empty list). Search itself goes through the SSR path in §1. **So this document does not provide a way to construct that signature** — it is not needed.

---

## 6 · What you can get

| Need | Source |
|---|---|
| AI answer (Markdown) | `base_info.longanswer` |
| Cited sources with footnote numbers | `data.sup_list[]`, `sup_num` matching `[n]` |
| Web/image-text results | `data.extend_docs.doc_list[]`; for the no-answer type see §3 |
| Related searches | `data.extend_queries.query_list[]` |
| How many documents were retrieved | `data.fake_search_doccnt` |
| Suggestion completion | `sor.html5.qq.com/api/getsug` |

---

## Disclaimer

This document records publicly accessible HTTP endpoints and real responses for interoperability and accessibility research; it contains no scraping tooling. All requests are anonymous — no verification is bypassed and no account credentials are used. Keep request rates at human levels and respect the site's terms of service. Endpoints may break with front-end releases.
