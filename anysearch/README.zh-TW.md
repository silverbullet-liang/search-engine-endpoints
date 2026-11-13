# AnySearch（api.anysearch.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**結論：完全匿名可用，四個端點，不需要金鑰。** `POST /v1/search` 第一次嘗試就回傳 `code:0` 和真實網頁結果，無 `Authorization` 標頭、無 Cookie、無簽章。API Key 只提高限流額度，不是准入門檻。

有兩個性質比端點數量更重要：

1. **索引按查詢語言選擇，不是按 `zone` 選。** 英文查詢回傳主流網頁（IBM / Wikipedia / NIST）。中文查詢會落進中文語料庫，而匿名層級下這個庫幾乎被裁判文書和 DOI 紀錄佔滿——技術上是「結果」，實際不可用。換四個不同的中文查詢實測四次，成分從未改變。
2. **`/v1/extract` 也是匿名的。** 搜尋 + 整頁正文擷取在同一個服務裡，都不要金鑰。

| 路徑 | 實測 | 說明 |
|---|---|---|
| `POST /v1/search` | 200，`code:0`，1.2–1.4 秒 | **匿名可用**，最多 10 筆 |
| `POST /v1/extract` | 200，`code:0` | **匿名可用**，回傳 `title` + `content` |
| `GET /v1/sub-domains?domain=<d>` | 200 | **匿名可用**，列舉垂直搜尋標籤 |
| `POST /v1/auth/email/register` | 200 | 僅需電子郵件註冊，明文金鑰**只回傳一次** |
| `POST https://api.anysearch.com/mcp` | — | 站點宣傳的 MCP 傳輸，本文未驗證 |

---

## 1 · 搜尋 `POST /v1/search`

### 請求

```http
POST https://api.anysearch.com/v1/search
Content-Type: application/json
```

```json
{
  "query": "quantum computing",
  "max_results": 5,
  "zone": "intl"
}
```

不需要認證標頭。`zone` 只接受兩個值。

### 參數

| 參數 | 型別 | 實測行為 |
|---|---|---|
| `query` | string | 必填。缺少或為空 → `{"code":-1,"message":"Query is required."}` |
| `max_results` | int | 上限 10。`1`→1、`10`→10、`11`→10、`50`→10 |
| `tag` | string | 垂直標籤，如 `finance.quote`。必須是 `/v1/sub-domains` 回傳過的值，否則 `Invalid tag: <x>.` |
| `params` | object | 標籤參數；標為必填的鍵必須全部送出，不適用時傳 `""` |
| `zone` | string | `cn` 或 `intl`。其它值 → `Invalid zone: us. Valid values: cn, intl.` |
| `language` | string | 實測接受 `zh` / `en` / `ja`；影響結果語言，不改變「中文查詢走哪個庫」 |

### 回傳

```json
{
  "code": 0,
  "message": "success",
  "request_id": "7f6734cde59b43ac9d82cdc13e5291f4",
  "data": {
    "results": [
      {
        "title": "What Is Quantum Computing? | IBM",
        "url": "https://www.ibm.com/think/topics/quantum-computing",
        "snippet": "…",
        "content": "…"
      }
    ],
    "metadata": { "total_results": 3, "search_time_ms": 1384 }
  }
}
```

每筆結果恰好四個鍵：`title`、`url`、`snippet`、`content`。`content` 是正文節錄而非全文，要全文用 `/v1/extract`。

### 實測：語言決定語料庫

| 查詢 | `zone` | 首筆結果 |
|---|---|---|
| `quantum computing` | `intl` | IBM《What Is Quantum Computing?》 |
| `quantum computing` | `cn` | 無有效結果，中文裁判文書 |
| `量子计算` | `intl` | 上海孚天量子科技有限公司…買賣契約糾紛民事裁定書 |
| `量子计算` | `cn` | 同一批裁判文書 |
| `苹果发布会` | `cn` | 蘋果公司與北京中文在線…侵害作品資訊網路傳播權糾紛 |
| `deepseek` | `cn` | zenodo.org 的 DOI 紀錄 |

所以 `zone` 並不像名稱暗示的那樣按地區過濾；中文查詢從未落到英文網頁索引上。**做中文檢索，這個端點替代不了神馬 / 百度 / 元寶。**

### 限流

```http
x-ratelimit-limit: 10
x-ratelimit-remaining: 8
x-ratelimit-reset: 1794571507
```

33 秒內連發 14 次請求全部 200，計數器固定在 8 —— 這個標頭在這個粒度上不是即時計數。廠商文件只寫匿名層級「限流與配額較低」，沒有公布具體數字。

---

## 2 · 垂直搜尋

垂直搜尋走同一個 `/v1/search`，加 `tag`。先列舉合法標籤：

```bash
curl -sS 'https://api.anysearch.com/v1/sub-domains?domain=academic'
```

```json
{
  "code": 0,
  "data": {
    "domains": [{
      "domain": "academic",
      "description": "Scholarly paper search, biomedical literature, preprints, citations, datasets",
      "sub_domains": [
        {"sub_domain": "academic.citation", "description": "Citation relationships…"},
        {"sub_domain": "academic.dataset",  "description": "Research datasets…"},
        {"sub_domain": "academic.paper",    "description": "Cross-discipline paper search…"},
        {"sub_domain": "academic.person",   "description": "Academic person search by name or ORCID…"}
      ]
    }],
    "topology_version": 5
  }
}
```

### 2026-11-13 實測到的域與標籤

| 域 | 標籤 |
|---|---|
| `finance` | `finance.calendar`（同域還有 quote / fundamental / news 等標籤） |
| `academic` | `academic.citation`、`academic.dataset`、`academic.paper`、`academic.person` |
| `travel` | `travel.flight`、`travel.flight_status` |
| `health` | `health.drug`、`health.stats`、`health.trial` |
| `code` | `code.doc`、`code.snippet` |
| `legal` | `legal.enforcement`（同域還有法規 / 立法標籤） |
| `gaming` | `gaming.esports`、`gaming.store` |
| `film` | `film.torrent` |
| `business` | `business.company`、`business.jobs`、`business.people`、`business.trade` |
| `security` | `security.intel`、`security.noise`、`security.scan`、`security.vuln` |
| `ip` | `ip.global` |
| `energy` | `energy.electricity`、`energy.production` |
| `environment` | `environment.aqi` |
| `agriculture` | `agriculture.fao` |
| `resource` | `resource.image` |
| `social_media` | `social_media.social_media` |

`domain=web` 與 `domain=none` 不是合法域，回傳 `{"code":-1,"message":"Capabilities temporarily unavailable."}`。

### 範例：即時報價

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/search' \
  -H 'Content-Type: application/json' \
  -d '{"query":"AAPL","max_results":2,"tag":"finance.quote",
       "params":{"type":"stock","symbol":"AAPL","cn_code":""}}'
```

```
Apple Inc. (AAPL) | $354.88 ▼-0.14% · 7d: High $359.37 / Low $338.30
LS 1x Apple Tracker ETC (AAPL.L) | $672.65 ▲5.48%
```

`params` 裡宣告為必填的鍵必須全給；漏一個就是後端驗證錯誤。不適用時傳空字串，不要刪鍵。

### 範例：圖片搜尋

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/search' \
  -H 'Content-Type: application/json' \
  -d '{"query":"data center server room","max_results":3,"tag":"resource.image"}'
```

```json
{
  "title": "Contemporary computer on support between telecommunication racks…",
  "url": "https://www.pexels.com/photo/black-hardwares-on-data-server-room-4597280/",
  "snippet": "📷 Brett Sayles · 5568×3712",
  "content": "https://images.pexels.com/photos/4597280/pexels-photo-4597280.jpeg"
}
```

`resource.image` 下 `content` 是**圖片直連**、`snippet` 是尺寸/作者列——欄位角色與網頁搜尋不同。實測來源：pexels、pixabay。相關性偏鬆：查「量子電腦」首筆給的是辦公室會議圖，建議按關鍵字自行複核，不要直接相信排序。

---

## 3 · 正文擷取 `POST /v1/extract`

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/extract' \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
```

```json
{
  "code": 0,
  "data": {
    "url": "https://example.com",
    "title": "Example Domain",
    "content": "This domain is for use in documentation examples…"
  }
}
```

失敗形態（目標站在網路層被攔，或內容純 JS 渲染）：

```json
{"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

該錯誤 HTTP 狀態是 `422` 而不是 `200`。對一個從本沙箱完全不可達的站點（見輕搜那頁）回傳的也是這個結果，所以 `/v1/extract` 可以當成一個第三方視角的可達性探測。

---

## 4 · API Key（可選）

註冊一次呼叫，只要電子郵件，無驗證碼：

```bash
curl -s -X POST 'https://api.anysearch.com/v1/auth/email/register' \
  -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com"}'
```

明文金鑰在成功回應裡**只回傳一次**，自行保存。使用時放 `Authorization: Bearer <key>`，換來更高額度，不換來額外能力。**本文全程走匿名路徑產出。**

---

## 5 · 拒絕形態

| 情況 | 回傳 |
|---|---|
| 缺 `query` | `{"code":-1,"message":"Query is required."}` |
| `zone` 不合法 | `{"code":-1,"message":"Invalid zone: us. Valid values: cn, intl."}` |
| `tag` 不合法 | `{"code":-1,"message":"Invalid tag: web."}` |
| 域不存在 | `{"code":-1,"message":"Capabilities temporarily unavailable."}` |
| sub-domains 缺 `domain` | `{"code":-1,"message":"At least one domain parameter is required."}` |
| 擷取被攔 | HTTP 422，`error_code:"extract_failed"` |

規律：業務錯誤一律 HTTP 200 + `code:-1`，只有擷取失敗用了 4xx。判斷請依據 `code`，不要依據 HTTP 狀態。

---

## 6 · 合規

`https://api.anysearch.com/robots.txt` —— 服務方自己開源了 skill（`github.com/anysearch-ai/anysearch-skill`，Apache-2.0），並明確說明匿名可存取；本倉庫記錄的是它公布的契約，並逐條用真實回應驗證。帶金鑰的商業層級受廠商條款約束。本文全程不涉及指紋偽裝或驗證碼繞過。

---

非官方紀錄，2026-11-13 於中國大陸出口實測。欄位值是觀測結果，不是承諾。
