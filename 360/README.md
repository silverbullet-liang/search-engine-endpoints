# 360 Search (so.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

> **Verdict**: 2 of 3 endpoints are usable. The image endpoint `image.so.com/j` is the only JSON endpoint in this repo that returns structured image data directly (22 top-level keys, 38 result fields; `pn` is "already loaded count", not a page number; `list` is a cumulative set; `rn` is ignored). The suggest endpoint `sug.so.360.cn/suggest` returns 10 plain-text suggestions. The web results page `/s` responds 302 to the `qcaptcha` captcha for curl **and for real browsers alike**. Everything in this document comes from measurements taken on 2026-10-25.

## Endpoint Overview (measured 2026-10-25)

| Endpoint | Protocol | Status | Description |
|---|---|---|---|
| `GET https://www.so.com/s?q=` | HTML | **302 → captcha** | Non-browser clients are directed to `qcaptcha.so.com` |
| `GET https://image.so.com/j?q=&pn=&rn=&src=srp` | JSON | **200 usable** | The only endpoint in this repo that directly returns structured image data |
| `GET https://sug.so.360.cn/suggest?word=` | JSON | **200 usable** | 10 plain-text suggestions |

## Endpoint 1: Web Search `/s`

### Request

```http
GET https://www.so.com/s?q=<query>
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

(Headers actually used in the measurement — recorded for reference, not "recommended values".)

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `q` | yes | Query, URL-encoded |
| `src` | no | Source marker. When risk control kicks in, the server writes `src=captcha` |
| `pn` | no | Page number. **Unverified**: no normal results page obtained in this environment |
| `ie` | no | Encoding, `utf-8` |

### Request Example

curl:

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.so.com/' \
  'https://www.so.com/s?q=test'
```

python:

```python
import requests

resp = requests.get(
    "https://www.so.com/s",
    params={"q": "test"},
    allow_redirects=False,  # don't follow the redirect; check for 302 first
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
if resp.status_code == 302 and "qcaptcha.so.com" in resp.headers.get("Location", ""):
    print("blocked: qcaptcha redirect")  # real browsers get the same treatment
```

### Response Example (excerpt from real data)

In this environment (curl and a real browser alike) the response is **302**, not a results page:

```http
HTTP/1.1 302 Found
Location: http://qcaptcha.so.com/?ret=https%3A%2F%2Fwww.so.com%2Fs%3Fq%3Dtest%26src%3Dcaptcha&tk=637949005982971707507298924113098
```

Body is 0 bytes. Following the redirect, the landing page has `<title>` `访问异常页面`, with body text:

```
请输入验证码以便正常访问
网络或服务器异常
您的IP是：49.235.105.51
您使用的浏览器是：Mozilla/5.0 (X11; Linux x86_64) …
```

`tk` differs on every request; it is a captcha session ticket with no reuse value.

### Fields

| Field | Description |
|---|---|
| `ret` | The original request URL (URL-encoded); the server has already rewritten its `src` to `captcha` |
| `tk` | Captcha session ticket, different on every request |

### Pitfalls

1. **This is captcha interception, not a parameter error.** Changing parameters, adding Referer, or switching UA does not change the outcome — the criteria are the source IP and client environment, not the request content.
2. In this session a **real browser** (not curl) visiting the same URL also landed on `qcaptcha`, meaning the egress IP as a whole is under risk control. Results differ per network environment; this record cannot be extrapolated.
3. Therefore this repo has **no** HTML structure record for the 360 web results page: no real results page obtained, no invented structure.
4. The interception page itself states the criteria (IP + browser fingerprint). Bypassing it amounts to "circumventing technical measures" and is out of scope for this repo; see [NOTICE.md](../NOTICE.md) section 3.

## Endpoint 2: Image Search (JSON) `image.so.com/j`

### Request

```http
GET https://image.so.com/j?q=<query>&pn=<already-loaded count>&rn=<requested count>&src=srp
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://image.so.com/
Accept: */*
```

Response headers:

```http
HTTP/2 200
Content-Type: application/javascript; charset=utf-8
```

Note it is `application/javascript`, not `application/json` — don't branch on `Content-Type` when parsing; just `json.loads` the body.

### Parameters

| Parameter | Required | Measured behavior |
|---|---|---|
| `q` | yes | Query, URL-encoded |
| `pn` | advised | **Not a page number — it is the "already loaded count"** (see "Pagination semantics" under Fields) |
| `rn` | advised | Requested count. **Measured to be ignored**: `rn=30` vs `rn=60` differ by ≤2 items |
| `src` | no | Source marker; `srp` = results page |

### Request Example

curl:

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.so.com/' \
  'https://image.so.com/j?q=%E7%8C%AB&pn=0&rn=30&src=srp' -o so.json
```

python (with the correct pagination and dedup approach):

```python
import requests

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "Referer": "https://image.so.com/",
}
seen, items, pn, end = set(), [], 0, False
while not end:
    resp = requests.get(
        "https://image.so.com/j",
        params={"q": "猫", "pn": pn, "rn": 30, "src": "srp"},
        headers=headers,
    )
    data = resp.json()  # Content-Type is application/javascript; just parse it as JSON
    for item in data.get("list", []):
        if item["id"] not in seen:  # dedup only by id (32 hex chars), never by list position
            seen.add(item["id"])
            items.append(item)
    end = data.get("end", False)  # detect the end via `end`, not via "fewer items"
    pn = len(items)               # "next page" = accumulate what you already have, not pn+1
```

### Response Example (excerpt from real data)

A single response is about 124 KB. Structure (field names are real; values replaced with example domains):

```json
{
  "total": 1216,
  "end": false,
  "sid": "8b6dcd93b079…",
  "list": [
    {
      "id": "6a26067faa1f5a64a8a6ca217d25c510",
      "title": "示例标题",
      "litetitle": "",
      "width": "2048",
      "height": "1280",
      "imgsize": "160KB",
      "imgtype": "JPEG",
      "link": "http://p0.so.qhimg.com/t047d76cf7628f4758f.jpg",
      "img": "http://p0.so.qhimg.com/t047d76cf7628f4758f.jpg",
      "thumb": "https://p5.ssl.qhimgs1.com/t047d76cf7628f4758f.jpg",
      "_thumb": "https://p5.ssl.qhimgs1.com/sdr/_240_/t047d76cf7628f4758f.jpg",
      "thumbWidth": "384",
      "thumbHeight": "240",
      "site": "p0.so.qhimg.com",
      "dspurl": "p0.so.qhimg.com",
      "http": "p5.so.qhimg.com",
      "https": "p5.ssl.qhimgs1.com",
      "imgkey": "t047d76cf7628f4758f.jpg",
      "self_key": "8ae8d5adfac6085ca144130bc20540e7.jpg",
      "key": "d2d722580f",
      "index": "0",
      "type": "0",
      "src": "60",
      "source": "copyright_text_aigc",
      "copyright_owner": "0",
      "p_cluster": "861"
    }
  ],
  "boxresult": {},
  "wordguess": [],
  "prevsn": "",
  "lastindex": 0
}
```

### Fields

Top-level fields (22 measured):

| Field | Type | Description |
|---|---|---|
| `total` | int | Total result count. **Fluctuates across repeated requests for the same query** (measured 1216 / 1222 / 1244); not an exact value |
| `end` | bool | Whether the end is reached. `false` means you can keep loading |
| `sid` | string | Session ID |
| `list` | array | Result array, see below |
| `lastindex` | int | Index of the last item |
| `boxresult` | object | Aggregation cards / topic slots; empty object this time |
| `wordguess` | array | Related search terms; empty this time |
| `sens` / `pornn` | — | Content-rating / sensitivity markers |
| `ran` / `ras` / `cuben` / `manun` / `kn` / `cn` / `gn` / `ps` / `pc` / `adstar` / `query_class` / `ceg` / `prevsn` | — | Server-internal state; semantics unverified, safe to ignore |

Result fields (`list[]`, 38 keys measured):

| Field | Description |
|---|---|
| `id` | Unique result ID, 32 hex chars — **use this for dedup** |
| `title` | Title, may carry a site-name suffix |
| `litetitle` | Short title, often empty |
| `width` / `height` | Original image pixel size (**strings**, not numbers) |
| `imgsize` | File-size label, e.g. `160KB` |
| `imgtype` | Format, e.g. `JPEG` / `PNG` |
| `link` | Direct link to the original image (`http://`, mostly 360's own CDN) |
| `img` | Same value as `link` (legacy duplicate field) |
| `thumb` | Thumbnail direct link (`https://`) |
| `_thumb` | Thumbnail with a size prefix, e.g. `/sdr/_240_/…` — **use this for lists** |
| `thumb_bak` / `_thumb_bak` | Backup fields duplicating `thumb` / `_thumb` |
| `grpcnt` | String `"False"` |
| `thumbWidth` / `thumbHeight` | Thumbnail size (strings) |
| `site` / `dspurl` | Display domains |
| `http` / `https` | CDN hostnames (no protocol prefix) |
| `imgkey` | File name on the CDN |
| `self_key` | Content key (with extension); stable across queries, usable as a fallback dedup key |
| `key` | 10-char short key |
| `index` | Index (string). **Measured to contain duplicates** (see below) |
| `type` / `src` / `color` | Internal type and filter encodings, unverified |
| `source` | Source / copyright marker, e.g. `copyright_text_aigc` |
| `copyright_owner` | Copyright owner code; `0` means none |
| `p_cluster` | Cluster number, shared by images in the same group |
| `grpmd5` / `downurl` / `qqface_down_url` | Always the string `"False"` — legacy boolean placeholders |
| `downurl_true` / `dsptime` / `comm_purl` | Always empty strings |
| `fnum` | String `"0"` |
| `fixedSize` | String `"False"` |

#### Pagination semantics (important)

`pn` is not a page number. Three measured runs:

| Request | `list` count | `index` first/last | Overlap with previous |
|---|---|---|---|
| `pn=0&rn=30` | 85 | 0 / 49 | — |
| `pn=30&rn=30` | 176 | 0 / 140 | 85 (all included) |
| `pn=60&rn=30` | 234 | 0 / 140+ | all included |

Three conclusions:

1. **`list` is a cumulative set, not a per-page delta.** The `pn=30` response contains all of the `pn=0` results.
2. **Ordering reshuffles as `pn` grows.** The first 3 `id`s of two responses are not identical (same batch of content, different order).
3. **`rn` has no effect.** The server supplies its own amounts (about 85–110 items per screen, growing with `pn`).

Practical implications: dedup must use `id` (or `self_key`), never array position; "next page" is not `pn=1`, `pn=2` but accumulating "how many items you already have"; detect the end via `end`, not by "fewer items returned".

The `index` field was measured to contain a repeating sequence (`[0,0,0,1,0,2,0,3…]`); semantics unverified — don't use it as a cursor.

### Pitfalls

1. **The endpoint is open to non-browser clients** (curl works directly) — in contrast to this site's web search endpoint.
2. **Stringified booleans** like `"False"` are the easiest trap: `if (item["grpmd5"])` is always truthy in Python (non-empty string). Compare strings explicitly.
3. Images are served from 360's own CDN (`qhimg.com` / `qhimgs1.com`), not third-party origins — lower hotlink risk than Bing, but **still cache them to your own storage**; don't reference them directly in production.
4. `total` is unreliable (fluctuates ±30); don't compute page counts from it.
5. `index` semantics unverified; don't use as a cursor.
6. Unverified: behavior with empty `q`, `pn` limit, existence of size/color/type filter parameters. No web results page was obtained in this environment, so these parameter names cannot be cross-checked from page controls.

## Endpoint 3: Suggest `sug.so.360.cn/suggest`

### Request

```http
GET https://sug.so.360.cn/suggest?word=<typed>
```

### Request Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
```

### Parameters

| Parameter | Required | Description |
|---|---|---|
| `word` | yes | Currently typed text, URL-encoded (Chinese and English both work) |

Other parameters (`type`, `output`, `callback`, …) are **unverified**; no effect observed this time.

### Request Example

curl:

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.so.com/' \
  'https://sug.so.360.cn/suggest?word=cat'
```

python:

```python
import requests

resp = requests.get(
    "https://sug.so.360.cn/suggest",
    params={"word": "cat"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
data = resp.json()
if data.get("errorcode") == 0:
    words = [r["word"] for r in data["result"]]  # fixed 10 items, no highlight markers
```

### Response Example (excerpt from real data)

Response headers:

```http
HTTP/2 200
Content-Type: text/plain; charset=UTF-8
```

Body:

```json
{
  "errorcode": 0,
  "ext": "nlpv=test_403",
  "query": "cat",
  "result": [
    { "face": "", "word": "cat是什么意思" },
    { "face": "", "word": "cat gpt" },
    { "face": "", "word": "cat6是什么线" },
    { "face": "", "word": "catalog.update.microsoft.com" },
    { "face": "", "word": "catia是什么软件" }
    …10 items total
  ],
  "sleep": 21600,
  "sp": "",
  "src": "other",
  "ssid": "29d71c0f1d9a4be8a7751f53ef64c6c2",
  "version": "revise"
}
```

### Fields

| Field | Type | Description |
|---|---|---|
| `errorcode` | int | `0` is normal. When non-zero, `result` may be missing |
| `query` | string | Echo of the input |
| `result` | array | Suggestion list, **fixed 10 items** |
| `result[].word` | string | Suggestion text (raw, no highlight markers) |
| `result[].face` | string | Suggestion type marker; always an empty string in this sample |
| `sleep` | int | `21600` (= 6 hours), presumably the cache lifetime for this query's suggestions. **Unverified** |
| `ssid` | string | Session ID, 32 hex chars |
| `ext` / `sp` / `src` / `version` | — | Internal markers (`src` was `other`, `version` was `revise` this time) |

### Pitfalls

1. Plain JSON — no JSONP wrapper, no HTML, no highlight markers; the easiest of the four engines to parse.
2. Both Chinese and English queries return 10 items; Chinese suggestions are complete phrases (e.g. `猫和老鼠动画片免费观看`), not completion fragments.
3. Suggestion strings are public query text with no third-party content; fine for autocomplete use.
4. Unverified: behavior with empty `word`, whether the count is adjustable, pinyin/correction type distinctions (`face` is always empty, so it cannot be used to tell).

## Compliance (robots.txt)

`https://www.so.com/robots.txt` (4 lines in full):

```
User-agent: *
Disallow: /s
Disallow: /link
Disallow: /brw
```

`https://image.so.com/robots.txt` (6 lines in full):

```
User-agent: *
Disallow: /j?
Disallow: /i?
Disallow: /z?
Disallow: /zv?
Disallow: /zj?
```

Two things must be clear:

1. This robots file **targets only the wildcard agent** (no exceptions carved out for named search engines), so "I'm just a regular user" is not an exemption.
2. The only working image endpoint `/j` is **exactly** on the disallow list (`Disallow: /j?`). "Technically callable" and "permitted for automated access" are two different things.

## Disclaimer

The content of this directory is a factual record of publicly observable HTTP endpoints, for interoperability research and technical analysis.

- No affiliation with 360 / Qihoo Technology; not authorized or endorsed.
- No harvesting tools, no methods to bypass the captcha (`qcaptcha`), no fingerprint or IP spoofing methods.
- Endpoints have no version and no SLA and may change at any time; all numbers carry the measurement date and expire with it.
- Building a product on these endpoints means staking availability on a third-party service that explicitly discourages automated access.
- Full boundaries: [NOTICE.md](../NOTICE.md) at the repo root.
