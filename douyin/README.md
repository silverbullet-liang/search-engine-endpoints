# Douyin Search

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Suggestions and the trending list need no signature and no login — they return complete JSON.** Content search requires a login session (`status_code: 2483`); this document records that state only and does not describe how to obtain a session.

| What you want | Endpoint | Prerequisite | Returns |
|---|---|---|---|
| Suggestions | `/aweme/v1/web/search/sug/` | none | JSON, 10 items with highlight ranges |
| Trending | `/aweme/v1/web/hot/search/list/` | none | JSON, 49 items + heat values |
| Video/user search | `/aweme/v1/web/general/search/single/` | **login required** | `2483 请先登录` |

---

## 1 · Suggestions

### Request

```http
GET https://www.douyin.com/aweme/v1/web/search/sug/?keyword=<kw>&aid=6383
```

| Param | Required | Notes |
|---|---|---|
| `keyword` | yes | Text typed so far |
| `aid` | yes | App id, fixed `6383` on web |

### Headers

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.douyin.com/
Accept: */*
```

### Example

```bash
curl -sS 'https://www.douyin.com/aweme/v1/web/search/sug/?keyword=test&aid=6383' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.douyin.com/'
```

```python
import requests
r = requests.get("https://www.douyin.com/aweme/v1/web/search/sug/",
                 params={"keyword": "test", "aid": 6383},
                 headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
                          "Referer": "https://www.douyin.com/"}, timeout=10)
words = [x["content"] for x in r.json()["sug_list"]]
```

### Response (real, trimmed)

```json
{
  "status_code": 0,
  "status_msg": "",
  "sug_list": [
    {
      "pos": [{ "begin": 0, "end": 3 }],
      "content": "testflight兑换码",
      "sug_type": "",
      "word_record": {
        "group_id": "6567089457927820552",
        "words_position": 1,
        "words_content": "testflight",
        "words_source": "sug"
      },
      "extra_info": { "ctr_score": "0.009927", "deep_think": 0, "ecpm_score": 2.03 }
    }
  ],
  "sug_virtual_list": [],
  "words_query_record": null,
  "rid": "…", "time_cost": 0.03, "log_pb": { "impr_id": "…" },
  "cache_conf": {}, "extra": {}
}
```

| Field | Type | Notes |
|---|---|---|
| `status_code` | number | `0` = success |
| `sug_list` | array | Fixed at 10 items |
| `sug_list[].content` | string | Suggestion, plain text (**use this**) |
| `sug_list[].pos` | array | Highlight ranges `[{begin, end}]`, character offsets into `content`, half-open |
| `sug_list[].word_record` | object | Tracking record (`group_id` / `words_content` / `words_source`) for ranking; not needed for extraction |
| `sug_list[].extra_info` | object | Ranking features (ctr/ecpm/ecom, 40+ fields). **Do not use** — they change with strategy |

`pos` is the only reliable source for "which characters matched the input" — `content` carries no markup at all, and `pos` is safer than guessing a prefix.

---

## 2 · Trending

### Request

```http
GET https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1
```

| Param | Required | Notes |
|---|---|---|
| `aid` | yes | `6383` |
| `detail_list` | no | `1` returns the full field set; without it, details beyond `word_list` are missing |

### Example

```bash
curl -sS 'https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.douyin.com/'
```

### Response (real, trimmed)

```json
{
  "status_code": 0,
  "data": {
    "active_time": "2026-10-31 14:41:30",
    "display_style": 0,
    "banner_display": { "uri": "32e5200049fac86168117", "url_list": ["…"] },
    "trending_desc": "",
    "trending_list": [],
    "word_list": [
      {
        "word": "冬天奶茶要挖着吃才满足",
        "sentence_id": 2720819,
        "position": 1,
        "hot_value": 11362235,
        "label": 3,
        "event_time": 1793337690,
        "video_count": 3,
        "discuss_video_count": 1,
        "article_detail_count": 0,
        "word_cover": { "uri": "tos-cn-p-0015/o0IDq5B26waAABeFWIgATwnAELNLkCTE8gfF9C",
                        "url_list": ["https://p26-sign.douyinpic.com/…"] },
        "max_rank": 0, "sentence_tag": 130001, "word_type": 1,
        "is_n1": false, "display_style": 0,
        "group_id": "7700253299685545275",
        "hotlist_param": "{\"version\":1}",
        "label_url": "https://lf3-static.bytednsdoc.com/…"
      }
    ]
  }
}
```

| Field | Type | Notes |
|---|---|---|
| `data.word_list` | array | The list — **49 items** in the sample (not a round 50) |
| `word` | string | Trending term |
| `position` | number | Rank, **1-based** |
| `hot_value` | number | Heat as an integer (e.g. 11362235), for sorting or display |
| `sentence_id` | number | Topic id |
| `event_time` | number | Unix seconds |
| `label` / `word_type` / `sentence_tag` | number | Type/label codes (3 = hot, 1 = new); semantics undocumented |
| `video_count` / `discuss_video_count` / `article_detail_count` | number | Related videos/discussions/articles, may be 0 or 1 |
| `word_cover` | object | Cover image; `url_list[0]` is directly usable (signed CDN link, expires) |
| `hotlist_param` / `label_url` / `max_rank` / `is_n1` | — | Front-end display only; not needed |

The list is already sorted by `position` — iterate in order.

---

## 3 · Content search (login required)

```http
GET https://www.douyin.com/aweme/v1/web/general/search/single/?keyword=<kw>&aid=6383&…
```

Anonymous calls return HTTP 200 with 127 bytes:

```json
{"log_pb":{"impr_id":"2026103114485182B956C13336E654BD93"},"status_code":2483,"status_msg":"请先登录，再继续搜索吧"}
```

- `status_code: 2483` means a login session is required — not a parameter error, not a signature problem.
- Therefore this repository contains **no** result-field documentation for Douyin video search. If it cannot be obtained, it does not get written down.

---

## For LLM use

```
Tool: Douyin suggestions (no login)
GET https://www.douyin.com/aweme/v1/web/search/sug/?keyword={kw}&aid=6383
→ take sug_list[].content (10 items)

Tool: Douyin trending (no login)
GET https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1
→ take data.word_list[]: word / position (1-based) / hot_value (heat) / event_time (Unix seconds)
Note: 49 items in the sample; word_cover.url_list[0] is a signed link that expires
```

Machine-readable version: the `douyin` block in [`api.json`](../api.json).

## Status

- Suggestions and trending both returned `status_code: 0` anonymously on 2026-10-31 and are directly usable.
- `www.douyin.com/robots.txt` lists 28 named crawlers (including GPTBot, PerplexityBot, deepseekbot) and has **no `User-agent: *` section**.
- Content search needs login; this repository does not cover obtaining a session.
