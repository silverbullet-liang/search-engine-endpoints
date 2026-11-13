# 抖音搜尋

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**聯想與熱榜不需要簽名、不需要登入，直接回傳完整 JSON。** 內容搜尋需要登入態（回傳 `status_code: 2483`），本文只記錄其狀態，不提供取得方式。

| 我要什麼 | 呼叫哪個 | 前提 | 回應 |
|---|---|---|---|
| 輸入聯想 | `/aweme/v1/web/search/sug/` | 無 | JSON，10 筆，帶高亮區間 |
| 熱搜榜 | `/aweme/v1/web/hot/search/list/` | 無 | JSON，49 筆＋熱度值 |
| 搜影片／使用者 | `/aweme/v1/web/general/search/single/` | **需登入** | `2483 请先登录` |

---

## 1 · 輸入聯想

### 請求方式

```http
GET https://www.douyin.com/aweme/v1/web/search/sug/?keyword=<kw>&aid=6383
```

| 參數 | 必填 | 說明 |
|---|---|---|
| `keyword` | 是 | 已輸入的文字 |
| `aid` | 是 | 應用程式 ID，網頁端固定 `6383` |

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.douyin.com/
Accept: */*
```

### 請求範例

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

### 回應範例（真實回應節錄）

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
      "extra_info": { "ctr_score": "0.009927", "deep_think": 0, "ecpm_score": 2.03, "…": "…”" }
    }
  ],
  "sug_virtual_list": [],
  "words_query_record": null,
  "rid": "…", "time_cost": 0.03, "log_pb": { "impr_id": "…" },
  "cache_conf": {}, "extra": {}
}
```

| 欄位 | 類型 | 說明 |
|---|---|---|
| `status_code` | number | `0` = 成功 |
| `sug_list` | array | 建議列表，固定 10 筆 |
| `sug_list[].content` | string | 建議詞（純文字，**直接用這個**） |
| `sug_list[].pos` | array | 高亮區間 `[{begin, end}]`，對 `content` 的字元下標，左閉右開 |
| `sug_list[].word_record` | object | 埋點記錄（`group_id` / `words_content` / `words_source`），排序用，取詞不需要 |
| `sug_list[].extra_info` | object | 排序特徵（ctr/ecpm/ecom 等 40+ 項），**不要用**，會隨策略變化 |

`pos` 是「哪幾個字與輸入匹配」的唯一可靠來源 —— `content` 本身不含任何高亮標記，比自己猜前綴安全。

---

## 2 · 熱搜榜

### 請求方式

```http
GET https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1
```

| 參數 | 必填 | 說明 |
|---|---|---|
| `aid` | 是 | `6383` |
| `detail_list` | 否 | `1` 時回傳完整欄位（不加會缺 `word_list` 之外的明細） |

### 請求範例

```bash
curl -sS 'https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.douyin.com/'
```

### 回應範例（真實回應節錄）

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

| 欄位 | 類型 | 說明 |
|---|---|---|
| `data.word_list` | array | 榜單，本樣本 **49 筆**（不是整 50） |
| `word` | string | 熱搜詞 |
| `position` | number | 排名，**從 1 開始** |
| `hot_value` | number | 熱度值（整數，如 11362235），用於排序或顯示 |
| `sentence_id` | number | 話題 ID |
| `event_time` | number | Unix 秒 |
| `label` / `word_type` / `sentence_tag` | number | 類型／標籤編碼（3 = 熱，1 = 新），語義未公開 |
| `video_count` / `discuss_video_count` / `article_detail_count` | number | 關聯影片／討論／文章數，可能為 0 或 1 |
| `word_cover` | object | 封面圖，`url_list[0]` 可直接用（簽名的 CDN 連結，會過期） |
| `hotlist_param` / `label_url` / `max_rank` / `is_n1` | — | 前端顯示用，取榜單不需要 |

排序已經按 `position` 排好，直接順序走訪即可。

---

## 3 · 內容搜尋（需登入）

```http
GET https://www.douyin.com/aweme/v1/web/general/search/single/?keyword=<kw>&aid=6383&…
```

匿名呼叫回傳 HTTP 200 + 127 位元組：

```json
{"log_pb":{"impr_id":"2026103114485182B956C13336E654BD93"},"status_code":2483,"status_msg":"请先登录，再继续搜索吧"}
```

- `status_code: 2483` = 需要登入態，不是參數錯誤，也不是簽名問題。
- 因此本倉庫**沒有**抖音影片搜尋的結果欄位記錄 —— 拿不到就不寫。

---

## 給 AI 用

```
工具：抖音聯想（無需登入）
GET https://www.douyin.com/aweme/v1/web/search/sug/?keyword={kw}&aid=6383
→ 取 sug_list[].content（10 筆）

工具：抖音熱搜（無需登入）
GET https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1
→ 取 data.word_list[]：word / position(1起) / hot_value(熱度) / event_time(Unix秒)
注意：本樣本 49 筆；word_cover.url_list[0] 是簽名連結，會過期
```

機器可讀版本見 [`api.json`](../api.json) 的 `douyin` 段。

## 狀態說明

- 聯想與熱搜 2026-10-31 匿名實測 `status_code: 0`，可直接用。
- `www.douyin.com/robots.txt` 裡列了 28 個具名爬蟲（含 GPTBot、PerplexityBot、deepseekbot），**沒有 `User-agent: *` 段**。
- 內容搜尋需登入，本倉庫不涉及登入態的取得。
