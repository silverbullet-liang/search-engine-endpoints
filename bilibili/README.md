# Bilibili Search

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

Three JSON endpoints, **none of them require login**. Video search needs one homepage visit to pick up a `buvid3` cookie; after that paging is stable.

| What you want | Endpoint | Prerequisite | Returns |
|---|---|---|---|
| Video search | `/x/web-interface/search/type` | one homepage cookie | JSON, 20 per page, up to 50 pages |
| Suggestions | `s.search.bilibili.com/main/suggest` | none | JSON, 10 items, highlighted |
| Trending | `s.search.bilibili.com/main/hotword` | none | JSON, 10 items + heat |

---

## 1 · Video search

### Request

```http
GET https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<kw>&page=1&page_size=20
```

| Param | Required | Observed |
|---|---|---|
| `search_type` | yes | `video` (the only type recorded here) |
| `keyword` | yes | URL-encoded |
| `page` | no | 1-based. `page=2` verified working |
| `page_size` | no | Per page. `50` verified (returns 50 items) |
| `order` | no | `pubdate` (newest), `click` (views) verified; default is relevance |
| `duration` | no | Length filter, `1` = under 10 minutes, verified |

### Prerequisite: one homepage cookie

A direct request returns **412**. Visit the homepage once to obtain `buvid3` — this is a normal browsing session cookie, not a signature:

```bash
curl -sS -c bili.jar -o /dev/null https://www.bilibili.com/
grep buvid3 bili.jar        # confirm it arrived
```

### Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://search.bilibili.com/
Cookie: (contains buvid3 from the step above)
```

### Example

```bash
# 1) get the cookie
curl -sS -c bili.jar -o /dev/null https://www.bilibili.com/

# 2) search
curl -sS -b bili.jar \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://search.bilibili.com/' \
  'https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=%E7%BC%96%E7%A8%8B&page=1'
```

```python
import requests
s = requests.Session()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"}
s.get("https://www.bilibili.com/", headers=UA, timeout=10)      # obtain buvid3
r = s.get("https://api.bilibili.com/x/web-interface/search/type",
          params={"search_type": "video", "keyword": "programming", "page": 1},
          headers={**UA, "Referer": "https://search.bilibili.com/"}, timeout=10)
videos = [x for x in r.json()["data"]["result"] if x["type"] == "video"]
```

### Response (real, trimmed)

```json
{
  "code": 0, "message": "OK", "ttl": 1,
  "data": {
    "seid": "5650060432105697602",
    "page": 1, "pagesize": 20,
    "numResults": 1000, "numPages": 50,
    "result": [
      {
        "type": "video",
        "bvid": "BV1rpWjevEip",
        "aid": 113006243481679,
        "title": "【全748集】目前B站最全最细的Python零基础全套教程…",
        "author": "Python官方课程",
        "mid": 3546597933714079,
        "play": 21360579,
        "video_review": 135042,
        "favorites": 905768,
        "like": 588966,
        "duration": "2398:14",
        "pubdate": 1724338758,
        "pic": "//i2.hdslb.com/bfs/archive/a979056b1a32012cdd00d48fbc3732d253e30620.jpg",
        "arcurl": "http://www.bilibili.com/video/av113006243481679",
        "description": "【视频配套籽料、开发环境搭建安装包教程…】\r\n本套教程从零开始讲解…",
        "tag": "程序员,Python教程,Python入门零基础,计算机,编程语言",
        "typename": "计算机技术",
        "is_union_video": 0,
        "badgepay": false
      }
    ],
    "suggest_keyword": "",
    "next": 2
  }
}
```

### Fields (accuracy matters here)

| Field | Type | Notes |
|---|---|---|
| `bvid` | string | BV id. **Prefer it for links**: `https://www.bilibili.com/video/{bvid}` |
| `aid` | number | Legacy av id. `arcurl` points at an av URL |
| `title` | string | **May contain `<em class="keyword">` highlighting** (13/20 in the sample). Strip before display |
| `duration` | string | **"minutes:seconds", seconds not zero-padded**: `2398:14`, `189:9`, `57:0`. Split on `:`, do not use `strptime` |
| `pubdate` | number | Unix seconds. `0` means none (classroom items) |
| `pic` | string | **Protocol-relative `//` URL** (17/20 in the sample). Prepend `https:` |
| `play` / `video_review` / `favorites` / `like` | number | Views / danmaku / favorites / likes |
| `mid` | number | Uploader UID |
| `description` | string | Contains `\r\n`; truncate long text |
| `tag` | string | Comma-separated tag string, **not an array** |
| `typename` | string | Category name |
| `is_union_video` | number | `0`/`1` — numeric, not boolean |
| `badgepay` | bool | Paid content flag |
| `numResults` / `numPages` | number | **Look like totals but are capped at 1000 / 50 pages.** Not the real result count |

### Three traps you must handle

1. **`result` is mixed-type.** Items with `type: "ketang"` (paid classroom) appear too — empty `bvid`, empty `duration`, `pubdate` 0, `arcurl` pointing at `/cheese/play/ss…`. **Filter them or you will collect empty BV ids.**
2. **Titles carry HTML highlighting.** `<em class="keyword">` renders as literal tags and pollutes stored data.
3. **Duration is not a normal time.** `2398:14` means "2398 minutes 14 seconds" (a 748-episode collection), not 23:98.

---

## 2 · Suggestions

```http
GET https://s.search.bilibili.com/main/suggest?term=<kw>
```

No cookie, no Referer needed. Returns 10 items:

```json
{
  "code": 0,
  "exp_str": "",
  "result": {
    "tag": [
      { "value": "零基础编程入门教程", "term": "零基础编程入门教程", "ref": 0,
        "name": "零基础<em class=\"suggest_high_light\">编程</em>入门教程",
        "spid": 5, "type": "", "item_feature": "" }
    ]
  },
  "stoken": "", "total_count": 0,
  "debug_response_info": null, "user_feature": null
}
```

| Field | Notes |
|---|---|
| `result.tag[].value` / `term` | Plain-text suggestion (**use this**) |
| `result.tag[].name` | Display text with `<em class="suggest_high_light">` around the match |
| `spid` | Source code, semantics undocumented |

`value` is already stripped of markup — use it directly; only parse `name` when you need the highlight.

---

## 3 · Trending

```http
GET https://s.search.bilibili.com/main/hotword
```

```json
{
  "code": 0,
  "list": [
    { "hot_id": 279882, "keyword": "BLG对战HLE生死局前瞻",
      "show_name": "BLG对战HLE生死局前瞻", "score": 0.0, "word_type": 4,
      "goto_type": 0, "icon": "http://i0.hdslb.com/bfs/activity-plat/…png",
      "live_id": [], "call_reason": 1, "heat_layer": 2 }
  ],
  "top_list": [], "seid": "…", "timestamp": 1793469000, "total_count": 10
}
```

| Field | Notes |
|---|---|
| `keyword` / `show_name` | Trending term (identical in the sample) |
| `hot_id` | Term id, usable for navigation |
| `word_type` / `goto_type` | Type codes (4 = topic), semantics undocumented |
| `icon` | Icon URL, may be empty |
| `total_count` | Item count, 10 in the sample |

Fixed at 10 items, no paging.

---

## For LLM use

Drop this into a system prompt and the model knows how to fetch data:

```
Tool: Bilibili video search
- First GET https://www.bilibili.com/ to obtain buvid3 (once)
- GET https://api.bilibili.com/x/web-interface/search/type
  ?search_type=video&keyword={kw}&page={1..50}&page_size={<=50}
- Take data.result[], filter type=="video" first
- Per item take: bvid (→ https://www.bilibili.com/video/{bvid}), title (strip <em>),
  author, play, like, favorites, pubdate (Unix seconds), duration (minutes:seconds), pic (prepend https:)
- data.numResults is capped at 1000; do not treat it as the real total
```

Machine-readable version: the `bilibili` block in [`api.json`](../api.json) at the repository root.

## Status

- All three endpoints returned `code: 0` anonymously on 2026-10-31 and are directly usable.
- `api.bilibili.com`'s `robots.txt` says `Disallow: /` for `*`; `search.bilibili.com` the same. Technically callable — the call is yours.
- Keep request rates at a human pace. No stress testing was done, and none is recommended.
