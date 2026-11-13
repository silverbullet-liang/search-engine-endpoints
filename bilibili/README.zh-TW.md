# 嗶哩嗶哩搜尋

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

三個 JSON API，**全部不需要登入**。影片搜尋只需先造訪一次首頁拿 `buvid3` cookie，之後就能穩定分頁。

| 我要什麼 | 呼叫哪個 | 前提 | 回應 |
|---|---|---|---|
| 搜影片 | `/x/web-interface/search/type` | 一次首頁 cookie | JSON，每頁 20 筆，最多 50 頁 |
| 輸入聯想 | `s.search.bilibili.com/main/suggest` | 無 | JSON，10 筆，帶高亮 |
| 熱搜榜 | `s.search.bilibili.com/main/hotword` | 無 | JSON，10 筆＋熱度 |

---

## 1 · 影片搜尋

### 請求方式

```http
GET https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<kw>&page=1&page_size=20
```

| 參數 | 必填 | 實測 |
|---|---|---|
| `search_type` | 是 | `video`（本頁記錄的類型） |
| `keyword` | 是 | 關鍵詞，URL 編碼 |
| `page` | 否 | 頁碼，從 1 起。`page=2` 實測生效 |
| `page_size` | 否 | 每頁筆數。實測 `50` 生效（回傳 50 筆） |
| `order` | 否 | 排序：`pubdate`（最新）、`click`（播放）實測生效；預設綜合 |
| `duration` | 否 | 時長篩選，`1` = 10 分鐘以下，實測生效 |

### 前提：一條首頁 cookie

直接請求會回傳 **412**。先造訪一次首頁拿到 `buvid3` 即可（這是正常瀏覽產生的 session cookie，不是簽名）：

```bash
curl -sS -c bili.jar -o /dev/null https://www.bilibili.com/
grep buvid3 bili.jar        # 確認已取得
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://search.bilibili.com/
Cookie: （含 buvid3，來自上面那一步）
```

### 請求範例

```bash
# 1) 取 cookie
curl -sS -c bili.jar -o /dev/null https://www.bilibili.com/

# 2) 搜尋
curl -sS -b bili.jar \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://search.bilibili.com/' \
  'https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=%E7%BC%96%E7%A8%8B&page=1'
```

```python
import requests
s = requests.Session()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"}
s.get("https://www.bilibili.com/", headers=UA, timeout=10)      # 取得 buvid3
r = s.get("https://api.bilibili.com/x/web-interface/search/type",
          params={"search_type": "video", "keyword": "编程", "page": 1},
          headers={**UA, "Referer": "https://search.bilibili.com/"}, timeout=10)
videos = [x for x in r.json()["data"]["result"] if x["type"] == "video"]
```

### 回應範例（真實回應節錄）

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
        "description": "【视频配套籽料、开发环境搭建安装包教程…】本套教程从零开始讲解…",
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

### 欄位（準確性重點）

| 欄位 | 類型 | 說明 |
|---|---|---|
| `bvid` | string | BV 號。**組連結優先用它**：`https://www.bilibili.com/video/{bvid}` |
| `aid` | number | 舊 av 號。`arcurl` 給的是 av 連結 |
| `title` | string | **可能含 `<em class="keyword">` 高亮**（本樣本 13/20 筆），顯示前必須清洗 |
| `duration` | string | **「分:秒」且秒不補零**：`2398:14`、`189:9`、`57:0`。按 `:` 切兩段算秒，不要用 `datetime.strptime` |
| `pubdate` | number | Unix 秒。`0` 表示無（課堂類） |
| `pic` | string | **`//` 開頭的協定相對 URL**（17/20 筆），使用前補 `https:` |
| `play` / `video_review` / `favorites` / `like` | number | 播放 / 彈幕 / 收藏 / 按讚 |
| `mid` | number | UP 主 UID |
| `description` | string | 簡介，含 ``，長文字需截斷 |
| `tag` | string | 逗號分隔的標籤字串，不是陣列 |
| `typename` | string | 分區名 |
| `is_union_video` | number | `0`/`1`，是否共同投稿（是數字不是布林） |
| `badgepay` | bool | 是否付費內容 |
| `numResults` / `numPages` | number | **看起來像總數，實際封頂 1000 / 50 頁**，不要當成真實結果量 |

### 三個必須處理的坑

1. **`result` 是混合類型。** 裡面會混進 `type: "ketang"`（付費課堂）的條目，它們 `bvid` 為空、`duration` 為空、`pubdate` 為 0、`arcurl` 指向 `/cheese/play/ss…`。**不過濾就會拿到空 BV 號**。
2. **標題帶 HTML 高亮。** `<em class="keyword">编程</em>` 直接渲染會顯示標籤，直接入庫會污染資料。
3. **時長不是標準時間。** `2398:14` 是「2398 分 14 秒」（合集影片，748 集），不是 23:98。

---

## 2 · 搜尋聯想

```http
GET https://s.search.bilibili.com/main/suggest?term=<kw>
```

無需 cookie、無需 Referer。回傳 10 筆：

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

| 欄位 | 說明 |
|---|---|
| `result.tag[].value` / `term` | 純文字建議詞（**用這個**） |
| `result.tag[].name` | 帶高亮的顯示文字，`<em class="suggest_high_light">` 包住命中片段 |
| `spid` | 建議來源編號，語義未公開 |

`value` 已去掉高亮，直接拿來用即可；只有在需要「高亮顯示」時才解析 `name`。

---

## 3 · 熱搜榜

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

| 欄位 | 說明 |
|---|---|
| `keyword` / `show_name` | 熱搜詞（兩者在本樣本相同） |
| `hot_id` | 熱詞 ID，可用於跳轉 |
| `word_type` / `goto_type` | 類型編碼（4 = 話題類），語義未公開 |
| `icon` | 圖示 URL，可能為空 |
| `total_count` | 筆數，本樣本 10 |

固定 10 筆，無分頁。

---

## 給 AI 用

直接把這段放進 system prompt，模型就知道怎麼取資料：

```
工具：B站影片搜尋
- 先 GET https://www.bilibili.com/ 拿 buvid3（一次即可）
- GET https://api.bilibili.com/x/web-interface/search/type
  ?search_type=video&keyword={kw}&page={1..50}&page_size={<=50}
- 取 data.result[]，先過濾 type=="video"
- 每筆取：bvid(→ https://www.bilibili.com/video/{bvid})、title(去 <em> 標籤)、
  author、play、like、favorites、pubdate(Unix秒)、duration(分:秒)、pic(補 https:)
- data.numResults 封頂 1000，不要當真實總數
```

機器可讀版本見倉庫根目錄 [`api.json`](../api.json) 中的 `bilibili` 段。

## 狀態說明

- 三個 API 於 2026-10-31 以匿名身分實測，全部回傳 `code: 0`，可直接使用。
- `api.bilibili.com` 的 `robots.txt` 對 `*` 為 `Disallow: /`；`search.bilibili.com` 同。技術上可呼叫，取捨由使用者自行判斷。
- 請求頻率建議維持人工節奏；沒有做壓力測試，也不建議做。
