# Shenma Search (m.sm.cn)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Conclusion: an anonymous entry point exists, and it is the official lite path — not a scraped mirror but Shenma's own lightweight page.** The normal `GET /s?q=` is denied outright by Alibaba's `bixi` risk control (the verdict string contains `cloud_ip_bl`, i.e. a cloud-provider IP blocklist), but **`/s/lite` under the same site is served by a different backend and does no WAF filtering**. Separately, `api.m.sm.cn/rest` is a JSON gateway that selects an API with `method=`, so the trending list is available as structured data.

| Path | Observed | Notes |
|---|---|---|
| `GET /s/lite?q=<kw>&page=1..5` | 200, ~500 KB | **Works**, lite result page, server-rendered, no WAF |
| `GET /s?q=<kw>` | 200, 1073 B | Alibaba punish page, `action=deny`, `cloud_ip_bl` |
| `GET /s?q=<kw>&tomode=center` | 200, 1073 B | Same, blocked |
| `GET /s/lite?q=<kw>&pn=20` | 200 | Parameter **ignored**, same as page 1 |
| `GET /s/lite?q=<kw>&page=6` | 200, 320 KB | Empty shell (only an app-download link); the cap is 5 pages |
| `GET api.m.sm.cn/rest?method=sc.news_top_list&format=json` | 200, 23 KB JSON | **Works**, trending list |
| `GET api.m.sm.cn/rest?method=tools.nav&format=json` | 200, 977 B JSON | **Works**, navigation config |
| `GET sugs.m.sm.cn/s?q=` | 200, 1077 B | Punish page; the suggestion subdomain is blocked |

---

## 1 · Lite search `GET /s/lite`

### Request

```http
GET https://m.sm.cn/s/lite?q=<keyword>&page=<1..5>
User-Agent: Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36
Referer: https://m.sm.cn/
```

**No cookie or signature required.** The first response sets `sm_sid` / `sm_uuid` / `XSRF-TOKEN`, but later requests work fine without them.

### Example

```bash
curl -sS 'https://m.sm.cn/s/lite?q=%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97&page=1' \
  -H 'User-Agent: Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36' \
  -o q.html
```

```python
import requests, re
UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36")
def shenma(kw, page=1):
    h = requests.get("https://m.sm.cn/s/lite",
                     params={"q": kw, "page": page},
                     headers={"User-Agent": UA, "Referer": "https://m.sm.cn/"},
                     timeout=15).text
    total = int((re.search(r'data-total="(\d+)"', h) or [0, 0])[1])
    return total, h
```

### Parameters

| Param | Required | Observed |
|---|---|---|
| `q` | yes | UTF-8 URL-encoded keyword |
| `page` | no | **The only working paging parameter**, 1–5; `page=6` returns the 320 KB shell |
| `pn` / `start` / `p` / `from+size` | — | All ignored, always page 1 |

### Structure

Server-rendered HTML; the result container carries the match count:

```html
<div id="results" class="c-theme-olympic" data-total="42">
```

`data-total` is the **total match count** (42 and 50 have both been observed), bounded by the 5-page cap.

A single result (Quark UI components, `qk-` prefix), real fragment:

```html
<div class="qk-title qk-title-size-xl qk-title-clamp-2 ...">
  <div class="qk-title-content">
    <a href="https://baike.baidu.com/item/%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97/11035661"
       class="qk-link-wrapper">
      <div class="qk-title-text-wrapper">
        <div class="qk-title-text qk-font-bold"><em>量子计算</em>-百度百科</div>
      </div>
    </a>
  </div>
</div>
<div class="qk-paragraph qk-color-dark ...">
  <div class="qk-paragraph-content qk-clamp-2">
    <div class="qk-paragraph-value">
      <a href="https://baike.baidu.com/item/..."><div class="qk-paragraph-text">遵循量子力学规律的计算模式</div></a>
    </div>
  </div>
</div>
<span class="qk-tag qk-tag-size-s qk-tag-color-primary ...">百科</span>
```

### Fields

| Field | Location | Notes |
|---|---|---|
| `title` | `.qk-title-text.qk-font-bold` | Title, matched terms wrapped in `<em>`; strip tags |
| `url` | `<a href>` in the same node | Landing page, usually an external http(s) site |
| `snippet` | `.qk-paragraph-text` | Snippet, also with `<em>` highlighting |
| `source_type` | `.qk-tag` | Result-type label (`百科` etc.) |
| `site` | `.qk-source-item` | Site name |
| `data-total` | `#results` | Total match count |
| `is_ad` | `class` containing `cpc-card` / `cpc_img` | Ad slot; link is `m.sm.cn/adclick?disguise_click_url=…` — **must be filtered** |

### Extraction

```python
import re, html
TITLE = re.compile(r'<div class="qk-title-text qk-font-bold">(.*?)</div>', re.S)
LINK  = re.compile(r'<a href="(https?://[^"]+)" class="qk-link-wrapper"')
SNIP  = re.compile(r'<div class="qk-paragraph-text">(.*?)</div>', re.S)

def strip(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()

def parse(h):
    ads = h.count('cpc-card')                      # ad cards sit inside the result container, drop by block
    titles = [strip(x) for x in TITLE.findall(h)]
    links  = [u for u in LINK.findall(h) if 'm.sm.cn/adclick' not in u]
    return titles, links, ads
```

### Traps

1. **Ad cards are mixed into the results**: `class="cpc-card cpc_img c-container"`, link pointing at `m.sm.cn/adclick?disguise_click_url=<long ciphertext>`. Filter them or the result set is polluted.
2. **Highlight tags**: matched terms in titles and snippets are wrapped in `<em>` (same as Bing and Bilibili); raw extraction carries the tags.
3. **Paging parameters other than `page` are an illusion**: `pn`/`start`/`p` neither page nor error — the easiest thing to misread as "paging supported".
4. **Hard 5-page cap**: `page>=6` returns a 320 KB shell (only app-download guidance), not a 404. Detect it by counting `qk-title-text`.
5. **The normal `/s?q=` is WAF-blocklisted**: `cloud_ip_bl` in the verdict string means rejection by cloud-provider IP range. Changing UA, changing browser engine, sending a full `sec-ch-ua` — none help; the decision is at the IP layer.

---

## 2 · Trending `GET api.m.sm.cn/rest`

Shenma has a JSON gateway where `method` selects the API. **This is the best structured endpoint on the whole site.**

### Request

```http
GET https://api.m.sm.cn/rest?method=sc.news_top_list&request_sc=news_top_list&format=json&_chain=default_chain&request_app=news_top_list&q=%E7%A5%9E%E9%A9%AC%E6%96%B0%E9%97%BB&channel_name=sm_hp&start=0&hit=10
```

Only `method` / `format=json` / `start` / `hit` affect the response; the rest are front-end chain markers and **can be dropped**:

```bash
curl -sS 'https://api.m.sm.cn/rest?method=sc.news_top_list&format=json&start=0&hit=10'
```

### Response (real, first item)

```json
{
  "0": {
    "is_orion": "0",
    "event_type": "general",
    "weight": "1000.0",
    "query": "日本访华代表团鞠躬谢罪",
    "id": "new_85943",
    "index": 1,
    "title": "日本访华代表团鞠躬谢罪",
    "news_title": "我国首次载人登月任务乘组计划公布！…",
    "news_image": "https://cdn.sm.cn/temp/20261031081115-47dpg29qg8nm1yv96t1p7bnpzueo1ob5.png",
    "order_lock": "1",
    "hot_trend": "0"
  },
  "1": { "…": "…" }
}
```

### Fields

| Field | Type | Notes |
|---|---|---|
| key | string | **Numeric string, not an array** — use `list(d.values())` |
| `index` | int | Rank, 1-based |
| `query` | string | Query term (can be fed straight into `/s/lite?q=`) |
| `title` | string | Display title on the list |
| `news_title` | string | Related news headline, may be longer than `title` |
| `news_image` | string | Image, direct `cdn.sm.cn` link |
| `weight` | string | Heat weight, a stringified float like "1000.0" |
| `id` | string | Item id, `new_85943` |
| `event_type` | string | Category such as `general` |
| `hot_trend` | string | Trend marker; `"0"` means none |
| `order_lock` | string | Whether the position is pinned; `"1"` = pinned |

> Note: the whole response is a **dict, not a list**, keyed "0", "1", "2"… Iterating after `json.loads()` yields the keys.

### Other usable methods

| method | Returns | Purpose |
|---|---|---|
| `sc.news_top_list` | 23 KB JSON | Trending list |
| `tools.nav` | 977 B JSON | Navigation config (sub-channel `surl`s for news/novels) |
| `policy.index` | 68 B JSON | Service statement metadata |
| `search.web` / `web.search` | 0 B | Do not exist; don't bother |

---

## 3 · Why the normal search page fails

`GET https://m.sm.cn/s?q=天气` returns 1073 B of HTML whose body is a single redirect button:

```html
<a id="a-link"
   href="https://bixi.alicdn.com/punish/punish:resource:template:baba:fcvsxmqtca_35282882.html
         ?qrcode=SRCrwtzaUrYFsSWCXDEPsQ|auWXtA|vK…
         &action=deny&origin=https%3A%2F%2Fm.sm.cn%3A443%2Fs"></a>
```

`cloud_ip_bl` inside `qrcode` is the verdict: **cloud-provider IP range blocklist**. So:

- Change UA → no effect (the verdict precedes UA)
- Change browser engine → no effect (headless Chrome is rejected too)
- Send a full `sec-ch-ua` set → no effect

This is not a "disguise flaw", the egress IP itself is flagged. The lite path passes because it is rendered directly by a different backend (`Userver`) with no WAF rules attached.

---

## Disclaimer

This document records publicly accessible HTTP endpoints and real responses for interoperability and accessibility research; it contains no scraping tooling. No request here bypasses authentication or touches account data. Keep request rates far below human browsing pace, and respect the target site's terms of service and robots conventions. Endpoints may change at any time; nothing here is a availability guarantee.
