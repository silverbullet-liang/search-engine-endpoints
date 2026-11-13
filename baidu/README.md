# Baidu (baidu.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

> **Verdict**: only the suggestion endpoints are usable out of 4. `sugrec` returns plain JSON (UTF-8); `su` returns JSONP (GBK — strip the callback wrapper and decode as GBK). The web results page `/s` responds 302 to a `wappass` captcha for curl (the same URL returns 200 in a real browser); the image endpoint `search/acjson` returns 200 + the rejection JSON `{"antiFlag":1,"message":"Forbid spider access"}` for curl. Risk control targets the client environment, not the IP. Everything in this document comes from measurements taken on 2026-10-25.

## Endpoint Overview (measured 2026-10-25)

| Endpoint | Protocol | curl | Real browser |
|---|---|---|---|
| `GET https://www.baidu.com/s?wd=` | HTML | **302 → captcha** | **200 normal results** |
| `GET https://image.baidu.com/search/acjson` | JSON | **200 but rejected** | Body not obtained¹ |
| `GET https://www.baidu.com/sugrec?prod=pc&wd=` | JSON | **200 usable** | usable |
| `GET https://suggestion.baidu.com/su?wd=&cb=` | JSONP (GBK) | **200 usable** | usable |

¹ Inside a headless browser this endpoint returns an empty body (`len=0`); first-screen images are server-rendered into the HTML and the endpoint is only used for pagination. This repo does not document any workaround to obtain the normal response.

Baidu is the only engine in this repo whose web results page works in a real browser — risk control targets the client environment (TLS / HTTP2 fingerprint, browser behavior), not the IP: same machine, same egress IP, only the client changed, and the outcome changes.

## Endpoint 1: Web Search `/s`

### Request

```http
GET https://www.baidu.com/s?wd=<query>&ie=utf-8
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `wd` | yes | Query, URL-encoded |
| `ie` | no | Input encoding, `utf-8` or `gbk` |
| `rn` | no | Results per page. **Unverified**: no results page obtained in this environment, semantics unconfirmed |
| `pn` | no | Start offset. **Unverified**, same reason |
| `tn` | no | Results page template, e.g. `baiduhome_pg`, `index`. Unverified |
| `rsv_spt` / `f` / `rsv_pq` | no | Internal markers; no effect observed |

Pagination parameters like `rn` / `pn` have no measured conclusions here — if the normal results page cannot be obtained, we don't write about it. That's this repo's rule.

### Request Example

curl:

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://www.baidu.com/s?wd=test'
```

python:

```python
import requests

resp = requests.get(
    "https://www.baidu.com/s",
    params={"wd": "test"},
    allow_redirects=False,  # don't follow the redirect; check for 302 first
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
if resp.status_code == 302 and "wappass.baidu.com" in resp.headers.get("Location", ""):
    print("blocked: captcha redirect")  # the normal outcome for external HTTP clients
```

### Response Example (excerpt from real data)

An external HTTP client gets **302** (not a results page):

```http
HTTP/1.1 302 Found
Location: https://wappass.baidu.com/static/captcha/tuxing_v2.html?&logid=8955532809027633370
          &ak=c27bbc89afca0463650ac9bde68ebe06
          &backurl=https%3A%2F%2Fwww.baidu.com%2Fs%3Fwd%3Dtest
          &ext=x9G9QDmMXq%2FNo87gjGO0P3dtEn33CQi4lxdPt6U…
          &signature=2d587565ad3cdea241df38605aec4664
          &timestamp=1792895283
Content-Type: text/html; charset=utf-8
```

Body is 416 bytes:

```html
<a href="https://wappass.baidu.com/static/captcha/tuxing_v2.html?&amp;logid=…">Found</a>.
```

`tuxing_v2` is the image-captcha page.

The same URL in a real browser:

```
location.href      https://www.baidu.com/s?wd=test
document.title     test_百度搜索
body.scrollHeight  3232
body.innerText     "百度一下 百度首页设置登录 网页 图片 资讯 视频 笔记 地图 贴吧 文库 更多 搜索工具 相关搜索 test的用法和搭配 …"
```

**Conclusion: same URL — curl 302 to the captcha, browser 200 with normal results.**

### Fields

Meaning of the `Location` parameters (inferred literally, unverified):

| Field | Description |
|---|---|
| `logid` | Request log ID |
| `ak` | Application identifier (fixed value) |
| `backurl` | Post-verification redirect target |
| `ext` | Encrypted context |
| `signature` | Signature |
| `timestamp` | Unix timestamp in seconds |

### Pitfalls

1. **The 302 `Location` differs on every request** (`logid`, `ext`, `signature`, `timestamp` change); it cannot be reused.
2. The page needs JS to fully render (`scrollHeight` 3232 in the browser, with async modules); pure HTML parsing is incomplete even if you get the response.
3. The only legitimate path to stable Baidu search results is the official API (Baidu AI Cloud Qianfan / Search Open Platform), not this endpoint.
4. This document does not provide any method to "make curl look like a browser".

## Endpoint 2: Image Search (JSON) `search/acjson`

### Request

```http
GET https://image.baidu.com/search/acjson?tn=resultjson_com&word=<query>&pn=<offset>&rn=30&gsm=<hex>
```

### Request Headers

Headers observed inside a browser:

```http
User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/156.0.8078.47 Safari/537.36
Referer: https://image.baidu.com/search/index?tn=baiduimage&word=%E7%8C%AB
Accept: application/json, text/plain, */*
```

Response headers (two notable ones):

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://image.baidu.com
Access-Control-Allow-Credentials: true
Bdqid: 7cc748a2122f5c47
Lid: 7cc748a2122f5c47
```

`Access-Control-Allow-Origin` is locked to `https://image.baidu.com`, so **cross-origin pages cannot read this endpoint directly** (CORS blocks it); only same-origin pages can call it.

### Parameters

| Parameter | Required | Measured behavior |
|---|---|---|
| `tn` | yes | Fixed value `resultjson_com`; selects the JSON response |
| `word` | yes | Query, URL-encoded |
| `pn` | yes | Start offset. In the browser, requests are only observed for `pn=30` and `pn=60` (first screen is server-rendered, no endpoint call) |
| `rn` | no | Results per page; fixed `30` in measurements |
| `gsm` | no | Pagination marker, **measured to equal the hexadecimal of `pn`**: `pn=30 → 1e`, `pn=60 → 3c`. Two matching samples; no other values documented |
| `ie` | no | Encoding, `utf-8` |
| `fp` | no | Fixed `result` |
| `fr` | no | Empty string |
| `ala` | no | `0` |
| `applid` | no | 19-digit session-level app ID generated by the page (differs per session) |
| `nojc` | no | `0` |
| `newReq` | no | `1` |
| `ipn` / `ct` / `queryWord` | no | Legacy parameters; omissible in the `rn=30` scenario (still returned the rejection response; normal scenario unverified) |

Full URL actually issued by the browser (observed; `applid` differs per session):

```
https://image.baidu.com/search/acjson
  ?tn=resultjson_com&word=%E7%8C%AB&ie=utf-8&fp=result&fr=&ala=0
  &applid=8964688226984249294
  &pn=30&rn=30&nojc=0&gsm=1e&newReq=1
```

### Request Example

curl:

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.baidu.com/' \
  'https://image.baidu.com/search/acjson?tn=resultjson_com&word=%E7%8C%AB&pn=30&rn=30&gsm=1e'
```

python:

```python
import requests

resp = requests.get(
    "https://image.baidu.com/search/acjson",
    params={"tn": "resultjson_com", "word": "猫", "pn": 30, "rn": 30, "gsm": "1e"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://image.baidu.com/",
    },
)
data = resp.json()  # HTTP 200, but the body may be a rejection
if data.get("antiFlag") == 1:
    # antiFlag=1 must be treated as failure: {"antiFlag":1,"message":"Forbid spider access",...}
    raise RuntimeError(data.get("message"))
```

### Response Example (excerpt from real data)

External clients (curl) get **HTTP 200 + rejection JSON**, 83 bytes:

```json
{"antiFlag":1,"message":"Forbid spider access","bfe_log_id":"10155720265341393354"}
```

In a headless browser (`HeadlessChrome/156` UA), the same request returns **200 with an empty body** (`len=0`).

Both are rejections, not "wrong parameters": switching to a browser UA, adding `applid`, or changing `gsm` never turns this into a normal result. The normal result only appears in a recognized real-browser session; this repo does not document how to obtain it.

### Fields

| Field | Description |
|---|---|
| `antiFlag` | `1` = anti-spider hit. **This is the key signal**: HTTP 200 but the content is not a result |
| `message` | `Forbid spider access` — the server explicitly refuses |
| `bfe_log_id` | Request tracking ID, useful when reporting issues |

### Pitfalls

1. **The first screen does not use this endpoint.** When the browser opens `/search/index?tn=baiduimage&word=`, first-screen images are server-rendered into the HTML; the endpoint only kicks in from `pn=30`. So "the endpoint" and "the page structure" are two different data sources.
2. **`antiFlag` must be treated as failure.** Any client that only checks `status == 200` will mistake the rejection for success.
3. The `gsm`-hex-of-`pn` rule is verifiable (two samples: `30 → 1e`, `60 → 3c`) but not exhaustively verified — don't use it to construct unusual offsets.
4. CORS is locked to same origin; cross-origin pages cannot read it (normal server-side configuration, not a bug).
5. Unverified: `rn` limit, `pn` limit, behavior when `gsm` is missing, existence of size/color filter parameters. No normal response was obtained in this environment, so none of these are documented.

## Endpoint 3: Suggest `sugrec` (JSON)

### Request

```http
GET https://www.baidu.com/sugrec?prod=pc&wd=<typed>&ie=utf-8
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `prod` | yes | Fixed `pc` (desktop) |
| `wd` | yes | Currently typed text |
| `ie` | no | Encoding, `utf-8` |

### Request Example

curl:

```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://www.baidu.com/sugrec?prod=pc&wd=cat'
```

python:

```python
import requests

resp = requests.get(
    "https://www.baidu.com/sugrec",
    params={"prod": "pc", "wd": "cat"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
sugs = [item["q"] for item in resp.json().get("g", [])]  # 10 suggestion strings
```

### Response Example (excerpt from real data)

`Content-Type: text/plain; charset=UTF-8`, 1385 bytes:

```json
{
  "q": "cat",
  "p": false,
  "g": [
    { "type": "sug", "sa": "s_1", "q": "catch",      "no_ai_sug": false },
    { "type": "sug", "sa": "s_2", "q": "catia软件",   "no_ai_sug": false },
    { "type": "sug", "sa": "s_3", "q": "cat怎么读音", "no_ai_sug": false },
    { "type": "sug", "sa": "s_4", "q": "cat中文翻译", "no_ai_sug": false }
    …10 items total
  ],
  "slid": "…",
  "queryid": "…"
}
```

### Fields

| Field | Description |
|---|---|
| `q` | Echo of the input |
| `p` | Boolean; semantics unverified (always `false` in samples) |
| `g` | Suggestion array, fixed 10 items |
| `g[].q` | Suggestion text |
| `g[].type` | Always `sug` in samples |
| `g[].sa` | Tracking marker `s_1`…`s_10`, no business meaning |
| `g[].no_ai_sug` | Boolean, whether to suppress AI suggestions; always `false` in samples |
| `slid` / `queryid` | Session / query ID |

Strengths: plain JSON, UTF-8, tidy fields. Weakness: suggestion text carries **no highlight**, so you can't tell which characters matched.

### Pitfalls

1. Always returns 10 items; no `count` parameter (whether other parameters can change the count is unverified).
2. No highlight markers in the suggestion text; neither suggest endpoint provides match positions.
3. Empty-input behavior untested — unverified conclusions are not written.

## Endpoint 4: Suggest `su` (JSONP / GBK)

### Request

```http
GET https://suggestion.baidu.com/su?wd=<typed>&cb=<callback>
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `wd` | yes | Currently typed text |
| `cb` | no | Callback function name (default when omitted is unverified) |

### Request Example

curl:

```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://suggestion.baidu.com/su?wd=cat&cb=cb' | iconv -f gbk -t utf-8
```

python:

```python
import json, re, requests

resp = requests.get(
    "https://suggestion.baidu.com/su",
    params={"wd": "cat", "cb": "cb"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
text = resp.content.decode("gbk")                        # decode as GBK, not UTF-8 (or Chinese turns to mojibake)
inner = re.match(r"^cb\((.*)\);$", text, re.S).group(1)  # strip the cb( ... ); wrapper
inner = re.sub(r"([{,])(\w+):", r'\1"\2":', inner)       # quote the bare keys
sugs = json.loads(inner)["s"]                            # only now is it valid JSON; 10 items
```

### Response Example (excerpt from real data)

`Content-Type: text/javascript; charset=gbk`, 160 bytes:

```javascript
cb({q:"cat",p:false,s:["catch","cat中文翻译","catia软件","cat怎么读音","category","catch up","cater","catalog","catalogue","cathy"]});
```

### Fields

| Field | Description |
|---|---|
| `cb(...)` | The callback name is the `cb` parameter from the request (default when omitted is unverified) |
| `q` | Echo of the input |
| `p` | Boolean; always `false` in samples |
| `s` | Array of suggestion strings, 10 items |

### Pitfalls

1. **This is not valid JSON**: keys are unquoted and the payload is wrapped in a function call. Before parsing you must: strip the `<cb>(` and `);`; quote the bare keys (or use `json5` / regex extraction); decode the content as **GBK**, not UTF-8 (otherwise Chinese becomes mojibake).
2. Fixed 10 items, no `count` parameter.
3. `suggestion.baidu.com/robots.txt` returns **302**, redirecting to `http://www.baidu.com/search/error.html` — the subdomain has no rules file of its own, so the parent domain's constraints apply.

## Compliance (robots.txt)

`https://www.baidu.com/robots.txt` is 165 lines with 16 `User-agent` blocks, ending with the wildcard block:

```
User-agent: *
Disallow: /
```

`https://image.baidu.com/robots.txt` is 50 lines with 15 `User-agent` blocks. Note that named crawlers get `Allow: /`:

```
User-agent: Baiduspider
Allow: /
Disallow: /pcdutu
…

User-agent: *
Disallow: /
```

Two things must be clear:

1. **Named** search engine crawlers are basically allowed site-wide;
2. **Wildcard agents** (i.e., any client that has not registered itself) get `Disallow: /` — the whole site is forbidden.

So "Baidu allows crawling" only holds for recognized crawlers. Third-party programs fall under the wildcard and land inside `Disallow: /`.

## Disclaimer

- No affiliation with Baidu / Beijing Baidu Netcom Science and Technology; not authorized or endorsed.
- No harvesting tools; no methods to bypass `wappass` / `antiFlag` verification; no fingerprint or IP spoofing methods.
- Endpoints have no version and no SLA; numbers carry the measurement date, and conclusions may differ in other environments (especially risk-control conclusions).
- Full boundaries: [NOTICE.md](../NOTICE.md) at the repo root.
