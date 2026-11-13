# Sogou (sogou.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

> **Verdict**: all 3 endpoints were blocked in this environment, and each rejection **looks like success**: the web results page `/web` responds 302 to `/antispider/?antip=web_sh2`; the image endpoint `napi/pc/searchList` returns 200 + `{"status":1,"info":"forbid","data":null}` (the tidiest structure, and the easiest to mistake for success); the suggest endpoint `suggnew/ajajjson` returns 200 + 0 bytes. The point of this document is recognizing these three rejection shapes — do not treat them as parameter errors or parsing problems. Everything here comes from measurements taken on 2026-10-25.

## Endpoint Overview (measured 2026-10-25)

| Endpoint | Protocol | Result |
|---|---|---|
| `GET https://www.sogou.com/web?query=` | HTML | **302 → `/antispider/`** |
| `GET https://pic.sogou.com/napi/pc/searchList` | JSON | **200 but `info: forbid`** |
| `GET https://www.sogou.com/suggnew/ajajjson` | JSON | **200 but 0 bytes** |

Three different rejection shapes, all worth knowing — what they share is **looking like success** (apart from the web 302, the other two are HTTP 200).

## Endpoint 1: Web Search `/web`

### Request

```http
GET https://www.sogou.com/web?query=<query>&ie=utf8
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
Accept: text/html,application/xhtml+xml
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `query` | yes | Query, URL-encoded |
| `ie` | no | Encoding, `utf8` / `gbk` |
| `page` | no | Page number. **Unverified**: no results page obtained this time |
| `_asf` / `_ast` | no | Internal markers. Unverified |

### Request Example

curl:

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.sogou.com/' \
  'https://www.sogou.com/web?query=test'
```

python:

```python
import requests

resp = requests.get(
    "https://www.sogou.com/web",
    params={"query": "test"},
    allow_redirects=False,  # don't follow the redirect; inspect Location first
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 302 and "/antispider/" in resp.headers.get("Location", ""):
    print("blocked: antispider redirect")  # antip=web_sh2 is the name of the triggered rule
```

### Response Example (excerpt from real data)

```http
HTTP/1.1 302 Found
Location: http://www.sogou.com/antispider/?m=1&antip=web_sh2&from=%2Fweb%3Fquery%3Dtest&suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696
Content-Type: text/html; charset=utf-8
```

Body is 295 bytes:

```html
Redirecting to <a href="http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696">http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696</a>.
```

### Fields

Parameters of `Location`:

| Parameter | Description |
|---|---|
| `m` | `1`, redirect marker |
| `antip` | Name of the triggered rule; `web_sh2` this time |
| `from` | Original request path (URL-encoded) |
| `suuid` | Verification-session UUID, different on every request |

Landing page (`/antispider/`): a real browser visiting the same URL also lands here; page content:

```
返回首页>>  IP：223.74.76.56  访问时间：2026.10.25 10:26:11  SourceVerifyCode：2998e5a7284c
```

`SourceVerifyCode` and the `suuid` in the redirect parameters are the same session-identifier mechanism (the values differ because they come from two different requests).

Note: the browser's egress IP this time (`223.74.76.56`) differs from curl's (`49.235.105.51`) — the sandbox has multiple egress points, and which one is used depends on the environment. This explains why different tools on the same day can receive inconsistent interception results.

### Pitfalls

1. **The criteria are IP + client environment**; failing either one sends you to `antispider`.
2. This time curl **and** a real browser were both blocked, so this repo has no HTML structure record for the Sogou web results page. If we can't get it, we don't invent it.
3. The `/antispider/` page itself is accessible (200), but it is only an interception notice and contains no results.
4. The `page` parameter is unverified: without a normal results page, its semantics and limits cannot be confirmed.

## Endpoint 2: Image Search (JSON) `napi/pc/searchList`

### Request

```http
GET https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=<query>
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://pic.sogou.com/
Accept: application/json, text/plain, */*
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `query` | yes | Query, URL-encoded |
| `mode` | yes | `1` (image search mode). Other values unverified |
| `start` | yes | Start offset, from `0`. The step is presumably `xml_len`, **unverified** (no normal response obtained) |
| `xml_len` | yes | Requested count, `48` this time |

### Request Example

curl:

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://pic.sogou.com/' \
  'https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=%E7%8C%AB'
```

python:

```python
import requests

resp = requests.get(
    "https://pic.sogou.com/napi/pc/searchList",
    params={"mode": 1, "start": 0, "xml_len": 48, "query": "猫"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://pic.sogou.com/",
    },
)
data = resp.json()  # HTTP 200 + valid JSON can still be a rejection
if data.get("status") != 0 or data.get("data") is None:
    print("forbidden:", data.get("info"))  # {"status":1,"info":"forbid","data":null}
```

### Response Example (excerpt from real data)

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
```

Body is 40 bytes:

```json
{"status":1,"info":"forbid","data":null}
```

Page-side observation: when a real browser (headless) opens `https://pic.sogou.com/pics?query=猫`, **no request to `/napi/pc/searchList` is observed** — first-screen images are server-rendered into the HTML, and the endpoint is only used for subsequent loading. Hence this repo has no sample of the normal response.

### Fields

| Field | Description |
|---|---|
| `status` | `1` means **rejected** (not "success"). A normal response should be `0` with a `data` payload — that normal structure was never obtained, so it is not speculated about |
| `info` | `forbid`, the server's explicit refusal |
| `data` | `null` |

### Pitfalls

1. This is the easiest rejection of the four engines to misread: **HTTP 200 + valid JSON + tidy structure**, with only the `status` / `data` pair revealing the truth. Any code that "parses `data` because status is 200" will crash on `null`.
2. The rejection is deterministic: changing UA, adding Referer, or altering `start` does not change the outcome. Don't debug it as a parameter problem.
3. The field structure of the normal response is **unverified**. Field names circulating online (e.g. `picUrl`, `thumbUrl`, `width`, `height`) are not adopted or listed here — we don't write what we haven't measured.
4. The stepping of `start` is unknown; pagination semantics unknown.

## Endpoint 3: Suggest `suggnew/ajajjson`

### Request

```http
GET https://www.sogou.com/suggnew/ajajjson?key=<typed>&type=web
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `key` | yes | Currently typed text |
| `type` | yes | Search type; `web` for web pages |
| `ori` | no | `yes`; no effect observed in testing |

### Request Example

curl:

```bash
curl -sS -D - \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.sogou.com/' \
  'https://www.sogou.com/suggnew/ajajjson?key=cat&type=web'
```

python:

```python
import requests

resp = requests.get(
    "https://www.sogou.com/suggnew/ajajjson",
    params={"key": "cat", "type": "web"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 200 and len(resp.content) == 0:
    print("HTTP 200 but empty body")  # Content-Length: 0 — rejected at the gateway, no error code
```

### Response Example (excerpt from real data)

```http
HTTP/1.1 200 OK
Content-Type: application/octet-stream
Content-Length: 0
```

**The body is 0 bytes.**

This is not a parsing problem — the server simply returns no content: the `Content-Type` is `application/octet-stream` (rather than `application/json`), which indicates the request was disposed of at the gateway layer without ever reaching business logic.

### Fields

No fields to list — no Sogou suggestion data was obtained in this environment; the structure of the normal response (field names, wrapper form) has no sample here, so it is neither listed nor speculated about.

Variants tried:

| Request | Result |
|---|---|
| `?key=cat&type=web` | 200, 0 bytes |
| `?key=cat&type=web&ori=yes` | 200, 0 bytes |
| `/suggnew/web?key=cat` | 404 (3407-byte error page) |
| `/web-ajax/sugg?key=cat` | 404 (same) |
| `/sug?key=cat` | 301 |

### Pitfalls

1. 0 bytes + 200 is the hardest rejection to troubleshoot: no error code, no error message, only emptiness.
2. `Content-Type: application/octet-stream` + `Content-Length: 0` shows the request was disposed of at the gateway layer, never reaching business logic.
3. The criteria are the same as for `/web` and `/napi` (IP + client environment); this environment was rejected as a whole.
4. If a normal response is ever obtained, follow this repo's rules: include the date, the environment, a real sample excerpt, and distinguish "observation" from "inference".

## Compliance (robots.txt)

`https://www.sogou.com/robots.txt`: 520 lines, 15 `User-agent` blocks (their own product-line crawlers + Googlebot / MSNBot / Baiduspider / 360spider etc.), ending with:

```
User-agent: *
Disallow: /
```

`https://pic.sogou.com/robots.txt`: 26 lines, wildcard block only:

```
User-agent: *
Allow: /imgcate/
Allow: /help/
Allow: /fuwu/
Allow: /cate/
Allow: /venus/
Allow: /index.html
Disallow: /pics
Disallow: /pics?
Disallow: /d
Disallow: /d?
Disallow: /websnapshot.do?
Disallow: /websearch/
Disallow: /xml?
Disallow: /pic
Disallow: /napi
Disallow: /ris
Disallow: /ipics
Disallow: /idetail
…
```

The image site uses a "whitelist-style" robots: only 6 directories are allowed, everything else is forbidden — and **`/napi` is on the disallow list** (exactly that JSON endpoint).

## Disclaimer

- No affiliation with Sogou / Beijing Sogou Technology; not authorized or endorsed.
- No harvesting tools; no methods to bypass `antispider`.
- Endpoints have no version and no SLA; risk-control conclusions are strongly tied to the egress IP and may differ in other environments.
- Full boundaries: [NOTICE.md](../NOTICE.md) at the repo root.
