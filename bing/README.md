# Bing

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

## 1. TL;DR

- **Web search (`/search`)**: works for external clients, but **page 1 only** — the `first` parameter never takes effect, no matter which headers, cookies or browser-like context you add.
- **Image search (`/images/async`)**: the only paginatable endpoint. **35 items per batch**, `first` is a **1-based start index**, and an out-of-range `first` still returns the **tail remnant** (11 items at `first=1000`).
- **`/OSJSON.aspx`**: real JSON, OpenSearch-compatible, **12 items**.
- **`/AS/Suggestions`**: declares `Content-Type: application/json` but actually returns an **HTML fragment**.
- **`/instantsearch/getquerylist`**: the only truly structured search-result JSON here; it **requires a `Referer`**, and `Accept` must **not** be `application/json`.
- Microsoft **retired the Bing Search APIs on 2025-08-11**. Everything below is measured behavior (2026-10-25, anonymous session, CN egress), reverse-engineered from browser traffic — not an official contract.

## 2. Endpoint overview

| Endpoint | Protocol | Status (measured 2026-10-25, anonymous session) |
|---|---|---|
| `GET /search?q=` | HTML | Page 1 only; `first` ineffective for external clients |
| `GET /search?q=&format=rss` | XML | Works; fixed 10 items |
| `GET /videos/search?q=` | HTML | Works; same SSR shape (one page measured 610 `div.mc_vtvc` cards) |
| `GET /news/search?q=` | HTML | Returned a 15 KB placeholder page in this environment (`<title>搜索 - Microsoft 必应</title>`, no result cards); content not reliably obtainable |
| `GET /images/search?q=` | HTML | First screen only; 35 items (zh-CN, viewport 1440×900) |
| `GET /images/async?q=&first=&count=` | HTML fragment | **Works; paginates via `first`** (needs a real session Cookie) |
| `GET /AS/Suggestions?...` | HTML fragment | Works; declares JSON; 12 items (zh-CN) / 10 (en-US) |
| `GET /OSJSON.aspx?query=` | JSON | Works; OpenSearch format; 12 items |
| `GET /instantsearch/getquerylist?query=` | JSON | Works; requires `Referer` |
| `/copilotsearch?q=`, `/images/searchbyimage` | — | Explicit `robots.txt` Disallow; not tested, not recorded |

Base URLs used in this document:

```
GET https://cn.bing.com/search?q=<query>
GET https://www.bing.com/search?q=<query>     # a CN egress gets 302-redirected to cn.bing.com
```

The seven pre-merge per-topic notes (`web.md`, `image.md`, `suggest.md`, `related-queries.md`, `fields.md`, `session.md`, `method.md`) are kept untouched in this directory as the original raw records.

## 3. Background: the official API is retired

Microsoft retired the Bing Search APIs on **2025-08-11** ([official announcement](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)). The endpoints documented here were therefore reconstructed by observing what a real browser sends and receives. There is no API key, no SDK, no contract guarantee. Every number below carries its measurement date and environment; treat them as measurements, not promises.

## 4. Web search: `GET /search`

### 4.1 Request

No authentication. Returns `text/html`, server-side rendered (SSR); the results are directly in the HTML.

Request headers: a normal browser `User-Agent` is enough to get the page. No custom header is required — and none of them changes the pagination outcome (see 4.3).

```bash
curl -sS "https://cn.bing.com/search?q=rust+async+runtime" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o page.html
# ~103 KB, 10 results — always page 1, even with first=11
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/search",
                 params={"q": "rust async runtime", "first": 11},
                 headers={"User-Agent": UA}, timeout=10)

print(len(r.content))                   # ~103 KB — the degraded page
print(r.text.count('class="b_algo"'))   # 10 — always page 1
# Results live in #b_results > li.b_algo (10 per page); selectors in 4.4.
```

### 4.2 Parameters

The "measured" column is the measured conclusion (2026-10-25, anonymous session), not documentation guesswork.

| Parameter | Meaning | Measured |
|---|---|---|
| `q` | Query string | Works |
| `first` | Result start index, 1-based | **Works in a browser; never works for external HTTP clients** (see 4.3) |
| `count` | Desired item count | No effect (fixed 10 items) |
| `FORM` | Source code, e.g. `QBLH` / `QBRE` / `PERE` | No effect on result content |
| `mkt` | Market, e.g. `zh-CN` / `en-US` | Works (changes the result set and UI language) |
| `setlang` | UI language | Works (UI only) |
| `ensearch=1` | Force English results | Works (`<title>` becomes `<q> - Search`) |
| `cc` | Country/region | Works |
| `qs` / `sp` / `sc` / `sk` / `pq` | Query continuity and rewrite state | No separate effect observed |
| `cvid` | In-session query ID | No separate effect observed |
| `FPIG` | Pagination fingerprint, generated by the previous page's HTML | Required when paginating (but still not enough for external clients, see 4.3) |
| `IG` | Request-correlation ID (32 hex chars) | Not required |
| `format=rss` | Switch to RSS output | Works (see 4.5) |
| `format=json` | — | **Silently ignored**; HTML is returned as usual |

`first` does not have to be a multiple of 10 (`first=7` starts from the 7th result), but the page renders only 10 items.

### 4.3 Why `first` does not work for external clients

Clicking "next page" in a browser turns the URL into:

```
https://cn.bing.com/search?q=rust+async+runtime&FPIG=D465CFCF56764F37A8A060AD7B4AA9A8&first=11&FORM=PORE
```

The page really changes: the first result goes from `rust-lang.github.io/async-book/...` to `corrode.dev/blog/async/`, and the body is 306 KB.

The same URL via curl:

| Experiment | Result |
|---|---|
| Bare request with `first=11` | Page 1, 10 items |
| `first=11` + anonymous session Cookie | Page 1, 103 KB |
| `first=11` + `FPIG` + `FORM=PORE` | Page 1 |
| Above + `Referer` pointing exactly at page 1 | Page 1 |
| Above + full `sec-fetch-*` set | Page 1 |
| Above + full `sec-ch-ua` set | Page 1 |
| Above + `accept-encoding: gzip, deflate, br, zstd` | Page 1 |
| In-browser `fetch()` (same origin, same cookies) | **Page 2** |
| Browser navigation (click) | **Page 2** |

Three observations:

1. Server-side paging does exist; it is not a pure front-end swap.
2. Between in-browser `fetch` and curl, apart from TLS-stack-level properties, the only difference is the request fingerprint and the browser-initiated context.
3. Adding every enumerable HTTP header still fails → the discriminating signal lives at a layer curl cannot fake (TLS/HTTP2 fingerprint or lower-level connection traits).

Cross-validation with **three different queries × `first=1/11/21`**: the result-set intersection is always 10/10, so this is not a quirk of one query.

Engineering consequence: an external client can stably get **only page 1, 10 items** of web results. To cover more ground, change the query and expand via related queries (§7) instead of fighting pagination.

### 4.4 Response structure

```html
<ol id="b_results">
  <li class="b_algo" data-id iid="SERP.5334">
    <h2><a href="https://www.kimi.com/" h="ID=SERP,…">Title text</a></h2>
    <div class="b_caption">
      <p class="b_lineclamp2 b_algoSlug">Snippet text</p>
    </div>
    <cite>https://www.kimi.com</cite>
  </li>
  …
</ol>
```

| Selector | Content |
|---|---|
| `#b_results` | Result container (exactly 1) |
| `li.b_algo` | One organic result; 10 per page |
| `li.b_algo h2 > a[href]` | Result link; the `h` attribute is the site's internal click-tracking marker, not a required parameter |
| `li.b_algo .b_caption p` | Snippet (class carries `b_lineclampN`, N = truncation line count) |
| `li.b_algo cite` | Display domain/path (not a canonical URL) |
| `span.sb_count` | Total-count blurb, e.g. `83,000 条结果`. A **magnitude hint**, not exact |
| `.b_pag` | Pagination control; `a.sb_pagN` is "next page" |

Note: besides `li.b_algo` there are ad slots, knowledge cards, video cards and other modules with different class names. Do not select "all `<li>`" or "all `<h2><a>`" — you will pick up non-organic modules.

`sb_count` returns different magnitudes for different queries in the same session (measured `kimi 游戏` → 83,000; `cat` → 456,000), but it is not a pageable total.

### 4.5 RSS variant

```
GET /search?q=<query>&format=rss
```

- `Content-Type: text/xml; charset=utf-8`
- Fixed **10 items**; both `first` and `count` are ignored (all four combinations measured byte-identical: 6082)
- Standard RSS 2.0: `channel > item`, each `item` has `title` / `link` / `description`
- `link` is the original target URL (not a redirect link)
- **The body embeds a copyright restriction notice** (original text: [NOTICE.md](../NOTICE.md) §2.2). It restricts use and redistribution of the result content, not just crawling.

Example (`q=cat`, excerpt):

```xml
<rss version="2.0"><channel>
  <title>必应：cat</title>
  <link>http://www.bing.com:80/search?q=cat</link>
  <item>
    <title>产品和服务 — Asia | Cat | Caterpillar</title>
    <link>https://www.cat.com/zh_CN.html</link>
    <description>…</description>
  </item>
</channel></rss>
```

The `channel > link` keeps `:80` and `http://` — legacy formatting; do not build requests from it.

| Element | Content |
|---|---|
| `channel > title` | `必应：<query>` |
| `channel > copyright` | Copyright restriction notice (see `NOTICE.md`) |
| `item > title` | Title (may be wrapped in `CDATA`) |
| `item > link` | Target URL (original, not a redirect) |
| `item > description` | Snippet, may contain HTML fragments |

Fixed 10 items; `item` order is result order.

### 4.6 Degraded page

For the same query two body sizes coexist: ~306 KB (full page, pagination works) vs ~103 KB (only the 10 first-screen results, pagination dead, some scripts trimmed). External clients get the degraded page. Criteria and causes: §8.

### 4.7 Pitfalls

1. `first` never works for external clients; only browser navigation / in-browser `fetch()` reaches page 2.
2. `count` is ignored (fixed 10 items); `format=json` is silently ignored.
3. `li.b_algo` must be selected explicitly; ads (`li.b_ad`), knowledge cards (`li.b_ans`) and other modules otherwise leak in.
4. `cite` is display text, not a canonical URL; `sb_count` is a magnitude hint, not a pageable total.
5. A 103 KB body with 200 OK still means the degraded page (§8).

## 5. Image search: `/images/search` and `/images/async`

### 5.1 Division of labor

| Endpoint | Role | Paginatable | Returns |
|---|---|---|---|
| `/images/search` | First-screen result page | No | Full HTML (shell, scripts, styles) |
| `/images/async` | Subsequent batches | **Yes** | HTML **fragment** (no `<html>`/`<body>`) |

**For data, use `/images/async` only.** The `first` parameter on the first-screen page is ignored; it always returns the first batch.

### 5.2 `/images/async` — request and minimal parameters

```
GET https://cn.bing.com/images/async?q=<query>&first=<1-based>&count=35&mmasync=1
```

Request headers: the browser sends `User-Agent` and `Referer` (the first-screen page URL). For pagination a **real session Cookie is required** (§5.6, §8).

Strip experiment (same session; remove one parameter at a time; compare the `cid` sets):

| Combination | Items | First cid | Same as full-parameter set |
|---|---|---|---|
| A all parameters (`imgbf` + `dgState` + `IG` + `SFX` + `iid` + `cw/ch`) | 35 | `jue+tHyr` | — |
| B without `dgState` | 35 | `jue+tHyr` | ✅ |
| C without `imgbf` | 35 | `jue+tHyr` | ✅ |
| D without `IG` | 35 | `jue+tHyr` | ✅ |
| E only `q / first / count / mmasync` | 35 | `jue+tHyr` | ✅ |
| F `first=71` | 35 | `jcvGxm0i` | New batch (expected) |
| G `first=1` | 35 | `UFcCituS` | Back to first batch (expected) |

**Conclusion: `q` and `first` are enough; `count` has no effect but is worth keeping; every other parameter is optional.**

```bash
curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=1&count=35&mmasync=1" \
  -b cookies.txt \
  -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o batch_1.html
```

```python
import json, re, requests
from html import unescape

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

# cookies.txt: cookies exported from a normal browser session (Netscape format).
# This is a session produced by ordinary browsing, not a forgery.
cookies = dict(
    line.split("\t", 1) for line in open("cookies.dict")  # or use http.cookiejar.MozillaCookieJar
)

r = requests.get(
    "https://cn.bing.com/images/async",
    params={"q": "猫", "first": 36, "count": 35, "mmasync": 1},
    headers={"User-Agent": UA,
             "Referer": "https://cn.bing.com/images/search?q=%E7%8C%AB"},
    cookies=cookies, timeout=10,
)

mobjs = [json.loads(unescape(m))
         for m in re.findall(r'class="iusc"[^>]*? m="([^"]+)"', r.text)]
print(len(mobjs))            # 35 (34 near the tail)
print(mobjs[0]["cid"], mobjs[0]["turl"], mobjs[0]["murl"])
# Deduplicate across batches with md5 (stable), not cid (position-related).
```

### 5.3 `first`: 1-based start index, out-of-range behavior

- The 36th `a.iusc` on the page has exactly the `cid` that `first=36` returns as its first item → the semantics are **"start from item N"**, not "page N".
- Granularity is the returned count: fixed 35 in practice (occasionally 34, see 5.6).
- Out-of-range does not shrink to empty: `first=1000` still returns 200 with **11 tail-remnant items**. Do not use "returns empty" as the exhaustion signal; use "0 items" or "high overlap with the previous batch".

### 5.4 `count` is ignored

`count=10 / 35 / 100` produce byte-identical bodies and item counts (148,482 bytes / 35 items). The server applies its own page size (35). The embedded page config confirms it:

```js
_w["DgConfig"] = {"aurl":"/images/async?q=%QUERY%&async=content&first=%FIRST%&count=%COUNT%&dgst=%DGSTATE%&IID=%IID%&SFX=%SFX%&IG=%IG%&CW=%CW%&CH=%CH%&CT=%CT%","ac":35,…}
```

`ac:35` is the per-batch count.

### 5.5 The full URL the browser sends (reference)

When scroll-triggered infinite loading fires, the browser carries:

```
/images/async?q=猫
  &first=36
  &count=35
  &cw=1440&ch=900          # viewport size
  &relp=35
  &datsrc=I
  &layout=RowBased
  &apc=0
  &imgbf=<base64>          # layout fingerprint, differs per batch
  &mmasync=1
  &dgState=x*430_y*968_h*188_c*2_i*36_r*6   # scroll-position state
  &IG=<32 hex>
  &SFX=2                   # batch sequence number, increments
  &iid=images.5612
```

The `i*` field of `dgState` equals `first`. These parameters look required but are all strippable — they exist for front-end layout recovery, not authentication.

### 5.6 Pagination across batches

`first` works for external clients, but **requires a session Cookie from a real browser session**. Without cookies, or when the session is judged automated, every `first` falls back to batch 1 (§8).

```bash
# 1) Open an image search once in a normal browser and export that site's cookies
#    to a Netscape-format file (browser extension or devtools; this is a session
#    produced by ordinary browsing, not a forgery)
# 2) Request different batches with the cookies
for f in 1 36 71; do
  curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=$f&count=35&mmasync=1" \
    -b cookies.txt \
    -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
    -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
    -o "batch_$f.html"
done
```

Measured:

| Request | Items | First cid | Overlap with previous batch |
|---|---|---|---|
| `first=1` | 35 | `4QyC+UNQ` | — |
| `first=36` | 35 | `qBplLjJ4` | 0 items vs batch 1 |
| `first=71` | 34 | `rGwB5gmm` | 6 items vs batch 2 |

Two things to know:

1. **Adjacent batches contain a few duplicates** (6/35 in this sample). The server-side result set drifts slightly during pagination; dedup key: `cid`.
2. **Results are non-deterministic.** Re-requesting the same `first` after a while changes the `cid`s. This is not "the parameter didn't work".

Keep request intervals at second scale; do not go concurrent. Rate-limit behavior was not stress-tested and is out of scope (see `NOTICE.md` §3).

### 5.7 Response structure and the `a.iusc` field dictionary

The fragment starts with `<style>`, then a `<ul>`; there is **no `<html>` / `<head>` / `<body>`**, so it can be inserted into an existing page directly:

```html
<style type="text/css">.mc_fh{…}</style>
<ul data-row="0" class="dgControl_list" data-infullrow="1">
  <li data-idx="1" style="width:241px; height:234px">
    <div class="iuscp isv smallheight" data-hoverstyle data-evt="1" data-vie="1">
      <div class="imgpt">
        <a aria-label="猫 的图像结果" role="link" class="iusc"
           style="height:180px;width:241px"
           m="{&quot;sid&quot;:&quot;&quot;,&quot;cturl&quot;:&quot;&quot;,&quot;cid&quot;:&quot;UFcCituS&quot;,
              &quot;purl&quot;:&quot;https://www.nipic.com/show/…&quot;,
              &quot;murl&quot;:&quot;https://pic.nximg.cn/…jpg&quot;,
              &quot;turl&quot;:&quot;https://ts1.mm.bing.net/th?id=OIP.…&amp;pid=15.1&quot;,
              &quot;md5&quot;:&quot;5057028adb…&quot;,&quot;shkey&quot;:&quot;JISfICmD…=&quot;,
              &quot;t&quot;:&quot;猫 摄影图__家禽家畜…&quot;,&quot;mid&quot;:&quot;4DFD1E7B…&quot;,
              &quot;desc&quot;:&quot;\ue000猫\ue001 摄影图__家禽家畜…&quot;}"
           data-fnvg="1"></a>
      </div>
    </div>
  </li>
</ul>
```

Key points:

- The `m` attribute is **HTML-escaped JSON** (`&quot;` → `"`, `&amp;` → `&`); unescape before `json.loads`.
- Each `a.iusc` in the fragment has no child elements; thumbnails are injected by front-end scripts from `turl`. **Do not** take images from `<img src>` — there is no `<img>` in the fragment.
- The outer `li` has no stable business key; the only reliable identifier is `cid` inside `m`.
- The fragment tail carries scripts like `sj_evt.bind('dg_init', …)`; ignore them.

The `m` object has 11 keys; in a 35-item sample 9 keys are always non-empty, 2 always empty:

| Key | Type | Non-empty rate | Meaning |
|---|---|---|---|
| `cid` | string | 35/35 | Result identifier, 8-char base64 (with `+` `/`), e.g. `UFcCituS` |
| `purl` | string | 35/35 | URL of the **page containing** the image (not the image itself) |
| `murl` | string | 35/35 | Original image direct link (third-party CDN, not a Bing domain) |
| `turl` | string | 35/35 | Thumbnail URL, Bing CDN |
| `md5` | string | 35/35 | 32 hex chars, presumably a digest of the original image; good for cross-batch dedup |
| `shkey` | string | 35/35 | 44-char base64 (trailing `=`); purpose unverified |
| `t` | string | 35/35 | Title (raw text, usually with a site-name suffix, e.g. `…__财经头条`) |
| `mid` | string | 35/35 | 40 hex chars, presumably an image-content fingerprint; purpose unverified |
| `desc` | string | 35/35 | Description text, contains **private-use-area highlight characters** (see 5.8) |
| `sid` | string | 0/35 | Always empty string |
| `cturl` | string | 0/35 | Always empty string |

One complete sample record:

```json
{
  "sid": "",
  "cturl": "",
  "cid": "4QyC+UNQ",
  "purl": "https://cj.sina.com.cn/articles/view/6225990601/p1731913c902",
  "murl": "https://k.sinaimg.cn/n/sinakd20120/773/w1029h1344/20240704/3…",
  "turl": "https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1",
  "md5": "e10c82f94350d017f8c290122bd704d8",
  "shkey": "sAYpsqtlRIgGxhOq718I+68H0y3rv5fM9i/s4i6T68A=",
  "t": "新手养猫必看！猫咪品种大搜罗__财经头条",
  "mid": "06BDEF4AB881C8A875315125F9B949FEF384F76D",
  "desc": "新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条"
}
```

### 5.8 Dedup keys and the U+E000 / U+E001 highlight wrapper

- `cid`: unique **within one batch**, changes across batches (the same image can have different `cid` in `first=1` and `first=36` — it is a position-related short ID).
- `md5`: content-bound, stable across batches — the better dedup key.
- Adjacent batches measured 6/35 overlap; dedup via `md5` or `murl` both work.

In `desc`, the matched words are wrapped in `U+E000` / `U+E001` (Unicode Private Use Area):

```
新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条
```

- 34/35 items contain this pair.
- Rendering directly shows tofu blocks or nothing; writing them into JSON is also invalid visible characters.
- Two handling options: **strip** (`re.sub(r"[\ue000\ue001]", "", s)`), or **convert to markup** (`\ue000` → `<mark>`, `\ue001` → `</mark>`).
- Note: the `t` field highlights with a different mechanism (sometimes no marker at all); do not apply the same cleaning logic to both fields.

### 5.9 Thumbnail URL anatomy

```
https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1
        └┬─┘                              └┬─┘ └──────────┬──────────┘ └──┬──┘
      shard 1-4                          fixed path     image ID         spec parameter
```

| Part | Meaning |
|---|---|
| `ts{1,2,3,4}.mm.bing.net` | Four shards, evenly distributed in one batch (10/7/7/7 in this sample) |
| `ts{n}.explicit.bing.net` | Content-rating subdomain; 4/35 in this sample (§5.12 note below) |
| `/th` | Thumbnail endpoint; `robots.txt` has `Disallow: /th?` and `/th$` |
| `id=OIP.<…>` | Image identifier, URL-safe base64 |
| `pid=15.1` | Spec/source parameter; changing it yields different image sizes, but its values are not publicly verified |

The `cid`–`OIP` relation (observed, **not verified as a stable rule**): `cid=4QyC+UNQ` vs `id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq` — replacing `+` with `-` in `cid` gives exactly the first 8 chars of the `OIP` value, so `cid` looks like a prefix projection of that ID. Do not rely on this to construct URLs: store `turl` directly.

`th.bing.com` is another entry domain of the same CDN, also seen in some historical results. Interchangeability unverified.

**Do not use `murl` as a thumbnail**: it is the third-party site's original image, can be several MB, and may 404 at any time (the owner deleted it). Use `turl` in list scenarios.

Content-rating subdomain: besides `ts{1..4}.mm.bing.net`, `ts{n}.explicit.bing.net` was observed; 4 of 35 items in this sample landed on the `explicit` subdomain. It is a server-side content-rating marker, **not** a transport error. Filter on it when you need clean results; this repo does not elaborate on that subdomain's content.

### 5.10 The `qft` filter

```
/images/async?q=猫&first=1&count=35&mmasync=1&qft=%2Bfilterui%3Aimagesize-large
```

The `qft` value is `+filterui:<family>:<value>`, URL-encoded (`+` → `%2B`, `:` → `%3A`). Measured effective:

| `qft` | Overlap with the unfiltered set |
|---|---|
| `+filterui:imagesize-large` | 5 / 35 |
| `+filterui:photo-photo` | 4 / 35 |
| `+filterui:color2-color` | 4 / 35 |
| `+filterui:face-face` | 0 / 35 |

`qft` composes with `first` (`first=36` + `imagesize-large` measured 35 items, different from batch 1).

Common families and values (from the page's filter controls, not exhaustive):

| Family | Value examples | Meaning |
|---|---|---|
| `imagesize` | `small` / `medium` / `large` / `wallpaper` | Size tier |
| `photo` | `photo` / `clipart` / `line` / `gif` | Image type |
| `color2` | `color` / `bw` / `mono` | Color / black-white / monochrome |
| `face` | `face` / `portrait` | Contains face / portrait |
| `license` | `public` / `share` / `sharecommercially` / `modify` | License scope |

The `license` family was not measured in this round (it depends on market and compliance state); listed only to help locate the control.

### 5.11 `/images/search` (first screen)

```
GET https://cn.bing.com/images/search?q=<query>
```

- Full HTML; results are the same `a.iusc` + `m="{JSON}"` shape, **35 items** (zh-CN market, viewport 1440×900)
- `first` is ignored: `first=1` and `first=36` return the same batch (first `cid` `UFcCituS` in both)
- Market switching works: with `&ensearch=1&cc=us` it becomes **25 items**, completely different content
- This page's purpose is the shell metadata (`IG`, `DgConfig`, filter options), not the data

### 5.12 Known nonexistent / unusable

| Attempt | Result |
|---|---|
| `/images/api/v2/search` | 404 |
| `/images/api/custom/knowledge?q=&mkt=` | 404 (no such endpoint on the CN site; international site unverified) |
| `/images/async?...&format=json` | `format` ignored; HTML fragment returned |
| `/images/search?...&format=rss` | Ignored; HTML returned |
| empty `q` | 302 redirect to the image home page |
| `/images/searchbyimage` | Explicit `robots.txt` Disallow; not tested, not recorded |

`/images/svctrlpack?mmasync=1` is a resource pack for the "favorites/views" component; it contains no result data.

### 5.13 Pitfalls

1. `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` are all strippable; only `q` + `first` matter.
2. `count` is ignored — the server always returns its own 35-item batch (embedded `ac:35`).
3. curl can paginate **with a session Cookie** exported from a real browser; without it every `first` falls back to batch 1.
4. Batch 1 ∩ batch 2 = 0 in the sample (first=36 vs first=1); batch 3 re-includes 6 items from batch 2 — the result set drifts.
5. Out-of-range `first` still returns the tail remnant (11 items at `first=1000`); do not treat "empty" as exhaustion.
6. The `m` attribute is HTML-escaped JSON; there is no `<img>` in the fragment; take `turl`, not `murl`, for thumbnails.

## 6. Autosuggest: `/AS/Suggestions` and `/OSJSON.aspx`

### 6.1 The two endpoints at a glance

Two endpoints do the same job in completely different formats. Choose by whether you need JSON.

| Endpoint | `Content-Type` | Actual body | Items | Referer needed |
|---|---|---|---|---|
| `/AS/Suggestions` | `application/json` | **HTML `<ul>` fragment** | 12 (zh-CN) / 10 (en-US) | No |
| `/OSJSON.aspx` | `application/json` | Real JSON (OpenSearch-compatible) | 12 | No |

`/AS/Suggestions` declaring a `Content-Type` that contradicts its body is stable server behavior as measured in 2026-10. Do not pick a parser by `Content-Type`.

### 6.2 `/AS/Suggestions`

```
GET /AS/Suggestions?pt=page.home&mkt=zh-CN&qry=<typed>&cp=<len>&cvid=<id>
```

| Parameter | Meaning | Required |
|---|---|---|
| `qry` | Typed text | Yes |
| `pt` | Input location, e.g. `page.home`, `page.result` | Yes |
| `mkt` | Market, e.g. `zh-CN` | Yes (missing → 400) |
| `cp` | Cursor position (character count), i.e. `len(qry)` | Yes (missing → 400 with an empty `application/json` body) |
| `cvid` | In-session query ID, 16 hex chars | Yes (can be generated on the fly; the server echoes it into result URLs) |

A pit actually hit: sending only `pt & qry` returns **400**; `mkt`, `cp`, `cvid` must all be present.

```bash
curl -sS 'https://cn.bing.com/AS/Suggestions?pt=page.home&mkt=zh-CN&qry=cat&cp=3&cvid=1A2B3C4D5E6F' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/AS/Suggestions",
                 params={"pt": "page.home", "mkt": "zh-CN", "qry": "cat",
                         "cp": 3, "cvid": "1A2B3C4D5E6F"},
                 headers={"User-Agent": UA}, timeout=10)
print(r.headers["Content-Type"])   # application/json — but the body is HTML
# Parse li.sa_sg[query]; unescape the url attribute before using it as a query string.
```

Response:

```html
<ul class="sa_drw" id="sa_ul" role="listbox" data-priority="2" aria-label="建议">
  <li class="sa_sg" role="option" id="sa_5006"
      url="/search?q=catti&amp;qs=MT&amp;pq=cat&amp;sk=MT1&amp;sc=12-3&amp;cvid=1A2B3C4D5E6F&amp;FORM=QBLH"
      query="catti" stype="MT" h="ID=autosuggest,5006.1">
    <div class="sa_sg_icon_area"><div class="sa_sg_icon sa_sg_searchicon_rdc"></div></div>
    <div class="sa_tm"><span class="sa_tm_text">cat<strong>ti</strong></span></div>
  </li>
  …
</ul>
```

| Attribute / element | Content |
|---|---|
| `li.sa_sg[query]` | Suggestion text (raw value, unhighlighted) |
| `li.sa_sg[url]` | Relative URL to navigate to (carries `qs`/`pq`/`sk`/`sc`/`cvid` continuity parameters) |
| `li.sa_sg[stype]` | Suggestion type. Measured values `MT` / `FT` / `LT`; semantics unpublished, presumably match-related, **unverified** |
| `li.sa_sg[id]` | `sa_<n>`, incrementing from 5005 |
| `li.sa_sg[h]` | Internal tracking marker (`ID=autosuggest,<n>.<pos>`), no business meaning |
| `span.sa_tm_text` | Highlighted display text; the matched part is wrapped in `<strong>` |

Highlighting uses `<strong>`, not private-use-area characters — unlike the image result's `desc` (§5.8).

The `&amp;` in the `url` attribute must be unescaped before use as query parameters.

### 6.3 `/OSJSON.aspx`

```
GET /OSJSON.aspx?query=<typed>&form=OSDJAS
```

Returns the OpenSearch Suggestions format (the same format Google uses):

```json
["cat",
 ["cat","catti","cat vs dyj","catia下载","category","catena","catl","catti报名官网",
  "catalog","cat paw","cathay pacific","catime"],
 [],
 [],
 {"google:suggestrelevance":[1300,1299,1298,1297,1296,1295,1294,1293,1292,1291,1290,1289]}
]
```

| Index | Content |
|---|---|
| `[0]` | Original query |
| `[1]` | Suggestion string array (12 items in this sample) |
| `[2]` | Description array (always empty on this endpoint) |
| `[3]` | URL array (always empty on this endpoint) |
| `[4]` | Metadata: `google:suggestrelevance`, relevance scores as long as `[1]`, monotonically decreasing |

`form=OSDJAS` does not affect results; it is kept as a source marker (OpenSearch convention).

```bash
curl -sS 'https://cn.bing.com/OSJSON.aspx?query=cat&form=OSDJAS' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/OSJSON.aspx",
                 params={"query": "cat", "form": "OSDJAS"},
                 headers={"User-Agent": UA}, timeout=10)
data = r.json()
print(data[1])   # 12 suggestion strings; data[4]["google:suggestrelevance"] are the scores
# Empty query still returns 200 with the day's top searches — see 6.5.
```

Pros: JSON, no HTML parsing, no highlight markup, straightforward field alignment.
Cons: no `stype`, no ready-to-navigate URL, no `cvid` continuity — you build the search URL yourself.

### 6.4 Choosing between them

- Need **direct navigation** or want to keep the server's ordering/continuity context → `/AS/Suggestions` (parse `li[query]` and `li[url]`)
- Only need a **string list** → `/OSJSON.aspx`
- Neither returns rich suggestions (images/products); both are plain text.

### 6.5 Edge behavior

**Empty input is not an empty response.** This is the easiest way to crash a parser:

| Request | Result |
|---|---|
| `/AS/Suggestions?qry=&cp=0&…` | 200, 5759 bytes, a completely different container `div.sa_drw_zis` (containing the `sa_zis_parent` trending-recommendation module) |
| `/OSJSON.aspx?query=&form=OSDJAS` | 200, 353 bytes, the **day's top search terms**: `["",["首部龙标AI电影上映","任泽平公众号被禁关注",…],…]` |

Neither is an empty array nor `ul#sa_ul`. A parser hardwired to "suggestion list" silently receives the wrong structure on empty input.

**Item count varies by market**: `mkt=zh-CN` → 12 items; `mkt=en-US` → 10 items, and the `<li>` gains an extra `sa_ent` class (entity suggestions), with `url` pointing directly at `/search?q=<entity name>`.

There is no `count` parameter; the item count is not adjustable.

### 6.6 Pitfalls

1. `/AS/Suggestions` declares `application/json` but is an HTML fragment — pick the parser by content, not by header.
2. All five parameters are required; missing `mkt` or `cp` → 400 (the latter with an empty JSON body).
3. Empty input returns a different container / the day's top searches, not an empty list.
4. `url` attribute values are HTML-escaped; `stype` semantics are unpublished and unverified.

## 7. Related queries: `/instantsearch/getquerylist`

### 7.1 Request contract

```
GET /instantsearch/getquerylist?query=<query>
```

Purpose: get "related but different queries". Since web results cap at page 1, 10 items (§4), this endpoint is the main way to expand coverage — changing the query beats fighting pagination.

Returns `application/json` — the **only genuinely structured search-result data** in this endpoint set.

Measured matrix (`query=cat`, other headers default):

| Request | Result |
|---|---|
| No custom headers | **403**, empty body |
| `Accept: */*`, no `Referer` | **404**, 70 KB HTML (the search-page shell) |
| `Accept: */*` + `Referer: https://cn.bing.com/…` | **200**, 374-byte JSON |
| `Accept: application/json` + `Referer` | **404**, same 70 KB HTML |

Two conclusions:

1. **`Referer` is required** (any path on the site works). Without it: 403 or 404 — classic hotlink protection.
2. **`Accept` must not declare `application/json`.** Declaring it routes you to a static-handling branch and 404. Use `*/*` or set nothing.

The second is counter-intuitive: the more "correctly" you do content negotiation, the less data you get.

### 7.2 Request examples

```bash
curl -sS 'https://cn.bing.com/instantsearch/getquerylist?query=cat' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -H 'accept: */*' \
  -e 'https://cn.bing.com/search?q=cat'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/instantsearch/getquerylist",
                 params={"query": "cat"},
                 headers={"User-Agent": UA,
                          "Accept": "*/*",    # NOT application/json — a JSON Accept gets a 404
                          "Referer": "https://cn.bing.com/search?q=cat"},  # required; any path works
                 timeout=10)
d = r.json()
items = (d.get("QueryList") or []) if isinstance(d, dict) else []   # English queries return {} — guard it
for it in items:
    print(it["CandicateQuery"], it["Score"])  # the misspelling is the server's own key
```

### 7.3 Response and fields

```json
{
  "QueryList": [
    { "CandicateQuery": "catia官方下载官网", "Score": 0.74052685, "ModelResolver": null },
    { "CandicateQuery": "catia是什么软件",  "Score": 0.29035133, "ModelResolver": null },
    { "CandicateQuery": "cat5e",            "Score": 0.2802706,  "ModelResolver": null },
    { "CandicateQuery": "cat6是什么线",      "Score": 0.25187534, "ModelResolver": null }
  ],
  "Extension": { "trueSize": "4" },
  "ModelResolver": {}
}
```

| Field | Type | Meaning |
|---|---|---|
| `QueryList[].CandicateQuery` | string | Candidate query. **The field name really is spelled `CandicateQuery`** (server's original text, not `Candidate`); copy it verbatim, do not "fix" it |
| `QueryList[].Score` | float | Relevance, 0–1, descending |
| `QueryList[].ModelResolver` | null | Always null in this sample |
| `Extension.trueSize` | string | Actual item count, **a string, not a number** (`"4"`) |
| `ModelResolver` | object | Empty object in this sample |

`trueSize` equals `len(QueryList)`; the type mismatch means any `if (d.Extension.trueSize > 0)` fails to compile in strongly typed languages.

### 7.4 Edge behavior

| Case | Result |
|---|---|
| English query (`query=rust+async`) | `200`, `{}` — **top-level empty object, no `QueryList` key** |
| Chinese query | 4 items (in this example) |
| Long query strings | No length truncation observed, but the count is unstable (2–6 items) |

The empty `{}` for English queries is measured: this endpoint behaves asymmetrically between the zh and en markets. Guard before reading `QueryList`; never index `d["QueryList"]` directly.

Recommended guard:

```python
items = (d.get("QueryList") or []) if isinstance(d, dict) else []
```

### 7.5 Relation to other endpoints

| Goal | Use |
|---|---|
| The user is typing; complete the input | `/AS/Suggestions` or `/OSJSON.aspx` (§6) |
| One query in hand; expand into related queries | **This endpoint** |
| A full result list | No path: web gives 10 items, images paginate via `/images/async` (§5) |

Versus `/AS/Suggestions`: this endpoint answers "how else can this query be asked", autosuggest answers "what should be completed while the word is half-typed". The results do not overlap (in this sample `cat` yields related queries `catia…`, while autosuggest gives `catti` / `cat vs dyj` etc.).

### 7.6 Pitfalls

1. Missing `Referer` → 403/404; `Accept: application/json` → 404 even with `Referer`.
2. `CandicateQuery` is the server's spelling; `Extension.trueSize` is a string.
3. English queries return a top-level `{}` with no `QueryList` key; counts are unstable (2–6).

## 8. Sessions and degradation: one URL, two responses

### 8.1 Two responses for the same URL

For the same set of URLs the server returns **two different things**, both `HTTP 200`. Missing this produces false conclusions like "the parameter doesn't work".

| | Full response | Degraded response |
|---|---|---|
| `GET /search?q=rust…&first=11` | ~306 KB, pagination works (page 2) | ~103 KB, always page 1 |
| `GET /images/search?q=猫` | Scroll keeps loading (measured 35 → 70 → 205 items) | Fixed 35 items, page height 1701 px |
| Pagination XHR | Sent normally, with `imgbf`/`dgState`/`SFX` | **Never sent** |
| Page scripts | Complete | Partially trimmed; `dgst` logic absent |

The degraded response **looks successful**: status 200, correct `Content-Type`, complete HTML structure, 10 real results parse out. Only comparing body sizes or attempting pagination reveals the problem.

### 8.2 Detection checklist

Any of these signals means the session has degraded, and every "parameter ineffective" conclusion drawn in it is untrustworthy:

| Signal | How to observe |
|---|---|
| Image page `document.body.scrollHeight ≈ 1701` (one screen) | `eval "document.body.scrollHeight"` |
| `a.iusc` count unchanged after scrolling (stuck at 35/70) | Count before/after scroll |
| No `/images/async` request in the network panel | Packet capture |
| `/search` body ~103 KB instead of ~306 KB | Response length |
| `vcf.bing.com/bd/verify?IID=BdVerify&…` appears | Packet capture |
| `/web/chlrate?partner=BD&status=bdvexc` appears | Packet capture |

`bdvexc` is the site's protection verdict marker. Seeing it means this session was classified as non-human browsing.

### 8.3 Controlled experiments

Image `/images/async`, same `first=36`:

| Context | Result of `first=36` |
|---|---|
| Headless browser (degraded session) | Identical to `first=1` (35/35 overlap) |
| curl with legitimate cookies | **Different batch** (overlap 0/35) |
| Anti-detection browser (normal session) | Different batch; keeps loading to 205 items |

Web `/search`, same `first=11`:

| Context | Result |
|---|---|
| curl (no cookies) | Page 1 |
| curl (17 cookies) | Page 1, 103 KB |
| curl (+ `FPIG` + `Referer` + `sec-fetch-*` + `sec-ch-ua` + `br,zstd`) | Page 1, 103 KB |
| Browser **navigation** | Page 2, 306 KB |
| In-browser `fetch()` (same origin, same cookies) | Page 2, 306 KB |

Seven external-client setups all failed; both browser contexts succeeded.

Factors ruled out:

| Hypothesis | Experiment | Verdict |
|---|---|---|
| Missing cookies | Supplied up to 17, incl. `SRCHHPGUSR`/`BFPRResults`/`USRLOC` | Ruled out |
| Missing `FPIG` | Carried the `FPIG` generated by the browser's current page | Ruled out |
| `Referer` mismatch | Pointed exactly at the page-1 URL | Ruled out |
| Missing `sec-fetch-*` | Full `dest/mode/site/user` + `upgrade-insecure-requests` | Ruled out |
| Missing `sec-ch-ua` | Full UA client hints | Ruled out |
| Compression negotiation affecting the backend branch | `accept-encoding: gzip, deflate, br, zstd` + `--compressed` | Ruled out |
| Needs `rdr`/`rdrig` | Added the two parameters sent on click | Ruled out |

The only layer not ruled out: **the fingerprint of the connection itself** (TLS ClientHello / HTTP2 SETTINGS and pseudo-header order). In-browser `fetch` vs curl differs exactly there — same JS, same cookies, only connection traits differ.

curl 8.14.1 lacks this capability (`--impersonate` does not exist in official builds). This repo does not install, recommend or provide any fingerprint-spoofing tool: that is explicitly out of bounds per `NOTICE.md` §3.

### 8.4 What is in the session

One normal session for an anonymous (logged-out) visitor sets these cookies (names only, no values):

```
_SS  _EDGE_V  _EDGE_S  MUID  MUIDB  MMCASM
SRCHUID  SRCHD  SRCHUSR  SRCHHPGUSR
_RwBf  _Rwho  __Host-XY  BFPRResults  USRLOC
.MSA.Auth.Nonce.<long hash>
```

Notes:

- `SRCHHPGUSR` and `SRCHUSR` hold page-view state (size, DPI, timezone, language) and are written only after the browser first renders — which is why "open a browser once, then export" beats "hand-assemble cookies".
- `MUID`/`MUIDB` are the anonymous user ID; `_EDGE_S` carries the `SID` session number.
- `.MSA.Auth.Nonce.*` is login-related yet exists in anonymous sessions; it does not mean logged in.

**These are not access credentials, contain no personal data, and grant no authorization.** Collecting them only makes the server treat your request as "an ordinary visitor who just viewed the page".

### 8.5 Two tiers of gating

Different endpoints of the same site sit behind different risk-control strength:

| Tier | Endpoints | Bar |
|---|---|---|
| Document-navigation tier | `/search`, `/images/search` | High: connection fingerprint + full session |
| Component/fragment tier | `/images/async`, `/AS/Suggestions`, `/OSJSON.aspx` | Low: legitimate cookies suffice (some endpoints need none) |

Engineering consequence: **prefer fragment-tier endpoints; do not touch document-tier endpoints when a fragment-tier one works.** Image pagination via `/images/async` is entirely sufficient; do not dress document-tier requests up as human just because you can.

### 8.6 A reusable decision procedure

```
1. Request the target endpoint; record status / body size / key structure counts
2. Request twice with two clearly different values of one parameter (e.g. first=1 vs first=36)
3. Compare the identifier sets of the two result sets (cid / md5 / url)
   - Different → the parameter works; the endpoint is usable
   - Identical → go to 4
4. Fetch the same URL once inside a real browser; compare identifier sets
   - Different → it is an environment/fingerprint problem, not a parameter problem. Stop tuning.
   - Identical → the parameter really is ineffective; accept it.
```

Step 4 is the key: it separates "parameter problem" from "environment problem" and stops infinite retries in the wrong direction.

### 8.7 What not to do

Degradation is the server's own verdict. Bypassing it requires forging connection fingerprints or evading protection — this repo provides neither and will not discuss it in issues. The right move is to accept "this endpoint is unavailable in my context", switch to an endpoint that works, or use officially authorized channels.

## 9. Cross-cutting parsing pitfalls

1. **The `m` and `url` attributes are both HTML-escaped** (`&quot;` `&amp;`); parsing without unescaping yields a string of literals.
2. **`trueSize` in the JSON is a string** (`"4"`), not a number.
3. **Empty input returns a different structure** (§6.5); never assume keys exist.
4. **Different batches of the same query drift**; do not read "results changed" as "parameter didn't work".
5. **Do not choose a parser by `Content-Type`**: `/AS/Suggestions` declares JSON but is HTML.

## 10. Pitfall summary

| # | Pitfall | Fact |
|---|---|---|
| 1 | Decorative parameters are strippable | `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` all removable; only `q` + `first` remain |
| 2 | `count` is ignored | `/images/async` always returns the server's own 35-item batch (`ac:35`); 148,482 bytes for `count=10/35/100` alike |
| 3 | curl can paginate images | With a session Cookie exported from a real browser, `first` crosses batches (`/images/async`) |
| 4 | p1 ∩ p2 = 0 | `first=1` vs `first=36` share 0 items; batch 3 re-includes 6 items of batch 2 |
| 5 | Out-of-range still returns data | `first=1000` → 200 with 11 tail-remnant items |
| 6 | Web `first` dead externally | Only browser navigation / in-browser `fetch()` reaches page 2 |
| 7 | Content-Type lies | `/AS/Suggestions` declares JSON, body is HTML |
| 8 | getquerylist contract | `Referer` required; `Accept: application/json` → 404 |
| 9 | Server spellings | `CandicateQuery` (not `Candidate`); `trueSize` is a string |
| 10 | Highlight wrappers | `desc` uses `U+E000`/`U+E001` (34/35); `t` uses another mechanism; suggestions use `<strong>` |

## 11. Methodology

### 11.1 The three-step loop

```
① Find clues   →  read the endpoint's shape from the page (templates / parameter names)
② Capture real traffic  →  look at what a real session actually sends
③ Strip-and-compare  →  remove one parameter at a time, compare result sets
```

Only after all three steps are you entitled to write "this parameter is required/optional". Skipping any step produces wrong conclusions — this repo itself once wrote "`first` is ineffective" wrongly (it was session degradation).

### 11.2 Step 1: read what the page says about itself

Modern result pages embed the pagination endpoint template directly in HTML because front-end JS needs it. The image page contains:

```js
_w["DgConfig"] = {
  "aurl": "/images/async?q=%QUERY%\u0026async=content\u0026first=%FIRST%\u0026count=%COUNT%"
          "\u0026dgst=%DGSTATE%\u0026IID=%IID%\u0026SFX=%SFX%\u0026IG=%IG%"
          "\u0026CW=%CW%\u0026CH=%CH%\u0026CT=%CT%",
  "ac": 35, "ptp": 1, "rth": 500, "ella": true, "ellt": 10000,
  "vn": "images", "appns": "images"
};
```

This small block is hugely informative:

- The endpoint path and every parameter name (no guessing)
- `ac: 35` explains why `count=100` still returns 35 items
- `%QUERY%`-style placeholders mark it as a template filled by the front end

How to find it:

```bash
curl -sS 'https://cn.bing.com/images/search?q=%E7%8C%AB' -o page.html
grep -o 'DgConfig[^<]*' page.html | head -c 800
# or search placeholders directly
grep -o '%QUERY%' -B1 -A1 page.html
```

Similar clues: `_G.IG`, `IID`, `SFX`, `sfx`, `async`, `aurl`, `%[A-Z]*%`. Any string the JS uses as a template carries `%PLACEHOLDER%`.

The page also contains actual values (`IG:"<32 hex>"`), but **do not copy those values as required parameters** — step ③ proves they are strippable.

### 11.3 Step 2: capture what the browser really sends

Record `Network.requestWillBeSent` / `responseReceived` via CDP, then **trigger interactions** (scroll, click) — the first-screen requests contain no pagination endpoint.

Key points:

- Scroll to the real bottom; pagination appends asynchronously, wait 2–3 seconds before checking for new requests
- Record **response bodies** (`Network.getResponseBody`), not just URLs; many clues live in the response HTML
- Record `postData` (some endpoints are POST)

The cheapest alternative: `fetch()` in the page plus `performance.getEntriesByType('resource')` afterwards — URL length is not truncated by logging:

```js
performance.getEntriesByType('resource')
  .filter(e => e.name.includes('/images/async'))
  .map(e => e.name)
```

That is how this repo obtained the full URL with `imgbf` / `dgState`.

### 11.4 Step 3: strip-and-compare

After obtaining the "full-parameter" request, remove one parameter per run and compare result sets:

```python
base  = cids(full_url)                  # full parameters
for p in ["imgbf", "dgState", "IG", "SFX", "iid", "cw", "ch"]:
    got = cids(url_without(p))
    print(p, "removable" if got == base else "REQUIRED")
```

Three disciplines:

1. **Do it within one session.** Changing sessions drifts the result set; drift gets misread as "the parameter is required".
2. **Compare sets, not counts.** Counts can wobble by 1–2 items due to dedup; sets tell whether it is the same batch.
3. **Wait ≥ 1 second between variables**, so rate limiting does not skew the judgment.

This round's result: `imgbf/dgState/IG/SFX/iid/cw/ch` all strippable; only `q` + `first` remain.

### 11.5 Verifying `first` semantics: DOM alignment

"What does `first=36` mean" cannot be read off the response alone (item 36? page 36? after item 35?). Align it with the **page's DOM order**:

1. Open image search in a real browser, scroll-load to ≥ 80 items
2. Extract the first 80 `cid`s in DOM order, save as `page_order`
3. Request `first=36`, take its first `cid`
4. Compare: is it `page_order[35]` (0-based) or `page_order[36]`?

Measured: it equals `page_order[35]`, i.e. `first` is a **1-based start index**, item 36. The method needs no guessing about the parameter — the page's own render order is the reference.

This trick applies to any pagination parameter with unclear offset semantics.

### 11.6 Parameter failure vs. environmental degradation

The easiest step to get wrong. Criterion: within the same context, request with two clearly different parameter values (`first=1` vs `first=36`):

- Different results → the parameter works
- Same results → **do not immediately write "the parameter is ineffective"**; switch context (in-browser `fetch` of the same URL) and test again

Different in the browser, same in curl → environment problem. Details: §8.

This round's recorded stumble: seven early curl experiments all "proved" `first` ineffective — until one "next page" click in a normal session (first result `rust-lang.github.io` → `corrode.dev`) showed the conclusion was inverted.

### 11.7 Recording standards

| Requirement | Reason |
|---|---|
| Carry a date | These endpoints have no version numbers; they shift on a quarterly scale |
| Carry the environment (egress region, client, login state) | Regional redirects and degradation both change results |
| Carry the sample size | "35 items" and "35 items × 1 run" are not the same thing |
| Separate "observation" from "inference" | The `cid`–`OIP` relation is only an observation, unverified |
| No untested assertions | Once wrote "empty `qry` returns an empty container"; measurement showed a different recommendation container; corrected |

Inferences must be explicitly labeled as inferences. Readers make engineering decisions based on this; confusing the two is at the reader's cost.

### 11.8 Tools

| Purpose | Minimal setup |
|---|---|
| One-off requests and comparisons | `curl` (`-o` to disk; do not rely on stdout alone) |
| Parsing fragments | Python standard library: `html.unescape` + `json.loads` |
| Capturing real requests | Chrome CDP: `Network.enable` + `getResponseBody` |
| In-page replay | `fetch()` + `performance.getEntriesByType('resource')` |
| Headless browser | chrome-headless-shell (`--remote-debugging-port`) |

No third-party crawler framework needed. Observations at this scale are covered by standard library + curl + one headless browser; frameworks only muddy "who actually sent this request".

### 11.9 Common misjudgments

1. **Treating the degraded response as success**: 200 + complete structure + real results, but only page 1.
2. **Copying the page's `IG`/`SFX` as required parameters**: they are front-end state; stripping changes nothing.
3. **Judging parameters by item counts**: counts wobble with dedup.
4. **Comparing across sessions**: result-set drift gets misread as "the parameter worked".
5. **Choosing parsers by `Content-Type`**: `/AS/Suggestions` declares JSON, actually HTML.

## 12. Disclaimer

- Not affiliated with Microsoft; no authorization or endorsement.
- This is a factual record of publicly observable endpoint behavior, **not** a scraping tool. It provides no collection tooling, no fingerprint spoofing, no IP rotation, no captcha bypass.
- `https://www.bing.com/robots.txt` (108 lines) explicitly Disallows, for `User-agent: *`, most endpoints recorded here:

```
User-agent: *
Disallow: /search
Disallow: /Search
Disallow: /images/async?
Disallow: /images/search?
Disallow: /images/searchbyimage
Disallow: /api/
Disallow: /th?
Disallow: /th$
Disallow: /copilotsearch?q=
Disallow: /url
```

- The RSS output embeds a copyright notice restricting **use and redistribution of result content** (not just crawling); original text in the repo-root [NOTICE.md](../NOTICE.md) §2.2.
- All numbers carry their measurement date and environment (2026-10-25, anonymous session, CN egress); endpoints and results differ across egress regions.
- Degradation is the server's verdict; this repo provides no bypass (§8.7). Full boundaries: repo-root [NOTICE.md](../NOTICE.md).
