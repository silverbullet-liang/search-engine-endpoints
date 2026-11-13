# 博查 AI 搜尋（bocha.cn / api.bochaai.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**結論：沒有匿名通道。兩個面都在門後——消費站要登入態 token，開放 API 要付費金鑰。**

| 面 | 端點 | 匿名結果 |
|---|---|---|
| 消費站 | `POST https://bocha.cn/api/v1/question/msearch?rid=<uuid>` | **401** `{"status":401,"error":"Unauthorized","message":"Invalid token"}` |
| 開放 API | `POST https://api.bochaai.com/v1/web-search` | **401** `{"code":"401","message":"Invalid API KEY","log_id":"…"}` |
| 開放 API | `POST https://api.bochaai.com/v1/agent-search` | **401** 同上 |
| 開放 API | `POST https://api.bochaai.com/v1/rerank` | **400** `Missing parameter model` — 參數驗證先於金鑰驗證 |

前端為每個 `/api/v1` 請求附上 `localStorage.access_token` 的 `Bearer` 權杖；bundle 裡還存在一個 `/open/v1` 前綴的免 key 變體，但我們試過的每個路徑都回傳 **404**，`/open/v1/question/msearch` 回傳 `{"status":404,"error":"Not Found","path":"/open/v1/question/msearch"}`。兩個主機上都没找到未認證路徑。

所以本頁記錄的是**契約形態**而不是實際載荷。下面每條要嘛是 (a) 服務端自己的拒絕，實測取得；要嘛是 (b) 從站點 JavaScript bundle 靜態讀出的——沒有猜測。

---

## 1 · 消費站：串流搜尋 `POST /api/v1/question/msearch`

### 形態（靜態證據：chunk `951-0762cf30a4591d9d.js`，模組 6839）

```js
fetch(`https://bocha.cn/api/v1/question/msearch?rid=${rid}`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ query, model, botId })
})
```

- `rid` —— 客戶端產生的請求 id（32 位 UUID 滿足形態即可；服務端拒絕我們是因為缺 token，不是因為 id）。
- 新問題的 body 鍵：`query`、`model`、`botId`；同執行緒追問：`questionId`、`answerId`、`botId`、`model`。使用者未選代理時前端送出的是空 `model` 與空 `botId`。
- 傳輸是 **SSE**，以字面量 `data:[DONE]` 行結束。

### 事件型別

每行 `data:` 是一個帶 `card_type` 判別欄位的 JSON 物件。前端的 `switch`（bundle 原文）恰好處理這些：

| `card_type` | 載荷位置 | 含義 |
|---|---|---|
| `search_question` | `arguments.messages.question_id` | 問題被接受，分配 id |
| `search_tags` | `arguments` | 查詢改寫 / 標籤 |
| `search_sources` | `arguments` | 網頁來源 |
| `search_images` | `arguments` | 圖片結果 |
| `search_videos` | `arguments` | 影片結果 |
| `search_answer` | `arguments` | 串流答案文字 |
| `search_follow` | `arguments` | 追問建議 |
| `search_error` | `arguments.messages` | 錯誤字串；其中 `QUERY_TEXT_NOT_SAFE` 會觸發獨立的內容審核介面 |

其它 `card_type` 被靜默丟棄——解析器沒有 `default` 分支。

### 正規化後的答案物件（靜態證據，chunk `c692.js`）

消費 `search_answer` 的 reducer 產出：

```
answer_id  answer_text  answer_search_engine  feedback_type
bot_id     bot_name     created_at            sources  images  videos  followUps
```

`answer_search_engine` 取值為 `common_chat_agent`、`bocha_search:websearch`、`bocha_search:esgexpert` 時，渲染前會被映射成 `tongyi-turbo`。`sources` / `images` / `videos` 內部元素形態無法觀測——這些陣列只在有效 token 之後才存在。

---

## 2 · 開放 API：`POST /v1/web-search`

文件在 `open.bochaai.com`。需金鑰，`Authorization: Bearer <KEY>`。

```bash
curl --location 'https://api.bochaai.com/v1/web-search' \
--header 'Authorization: Bearer Your-API-KEY' \
--header 'Content-Type: application/json' \
--data '{
  "query": "告诉我阿里巴巴2024年ESG报告的重点",
  "freshness": "oneYear",
  "summary": true,
  "count": 8
}'
```

### 請求

| 欄位 | 型別 | 說明 |
|---|---|---|
| `query` | string | 自然語言查詢；廠商賣點是接受句子而不是關鍵字串 |
| `freshness` | string | 時間視窗。官方範例出現 `oneYear`；其餘列舉值**未驗證** |
| `summary` | bool | 為每筆結果補一段模型寫的 `summary` |
| `count` | int | 結果筆數；官方範例為 `8`，上限**未驗證** |

### 回傳

```json
{
  "_type": "SearchResponse",
  "queryContext": { "originalQuery": "告诉我阿里巴巴2024年ESG报告的重点" },
  "webPages": {
    "webSearchUrl": "https://bochaai.com/search?q=...",
    "totalEstimatedMatches": 606721,
    "value": [
      {
        "id": "https://api.bochaai.com/v1/#WebPages.0",
        "name": "阿里巴巴发布2024年ESG报告 持续推进减碳与数字化普惠",
        "url": "https://www.alibabagroup.com/document-1752073403914780672",
        "siteName": "阿里巴巴集团",
        "siteIcon": "https://th.bochaai.com/favicon?domain_url=...",
        "snippet": "阿里巴巴集团发布《2024 财年环境、社会和治理（ESG）报告》…",
        "summary": "报告显示，阿里巴巴扎实推进减碳举措…",
        "datePublished": "2024-07-22T00:00:00+08:00"
      }
    ]
  }
}
```

信封刻意對齊 Bing 的 `SearchResponse`（`webPages.value`、`totalEstimatedMatches`），已經在解析 Bing 的程式碼幾乎可以直接換用。`summary` 只在請求 `summary:true` 時出現。

### 同一主機上的其它產品

| 產品 | 路徑 | 匿名 |
|---|---|---|
| Web Search API | `/v1/web-search` | 401 Invalid API KEY |
| Agent Search API | `/v1/agent-search` | 401 Invalid API KEY |
| Semantic Reranker | `/v1/rerank` | 400 `Missing parameter model` → 帶模型名則 404 `Invalid rerank model` |

`/v1/rerank` 這一條最有趣：它**先**驗證 `model` 再驗證金鑰，所以格式錯誤與未認證可以區分。該端點接受的模型識別碼在公開頁面没找到（頁面寫的模型族名 `bocha-semantic-reranker` 被拒絕），把確切值當成未知。

---

## 3 · 實踐含義

- **要博查的搜尋結果？** 去 `open.bochaai.com` 註冊、拿金鑰、按價格頁付費。沒有擷取捷徑——兩個面都回 401，消費站的 token 來自它自己的登入流程。
- **已經在解析 Bing？** `webPages.value[]` 的 `name`/`url`/`snippet` 與 Bing 的 `webPages.value[]` 一一對應，多出來的只有 `siteName`、`siteIcon`、`datePublished`。
- **不要假設 `freshness` 的取值。** 只有 `oneYear` 被廠商自己的範例確認。

---

## 4 · 拒絕形態

| 情況 | 回傳 |
|---|---|
| 消費站無 token | HTTP 401 `{"timestamp":"…","status":401,"error":"Unauthorized","message":"Invalid token","path":"/api/v1/question/msearch"}` |
| 開放 API 無 key | HTTP 401 `{"code":"401","message":"Invalid API KEY","log_id":"8ebf3dc5fdc0a3b1"}` |
| 開放 API 未知路徑 | HTTP 404 `{"timestamp":"…","status":404,"error":"Not Found","message":"No message available"}` |
| Rerank 缺 model | HTTP 400 `{"message":"Missing parameter model","code":"400","log_id":"…"}` |

注意錯誤體按面不同：消費站是 Spring 風格 `{timestamp,status,error,message,path}`，開放 API 是 `{code,message,log_id}`。一個解析器吃不掉兩種。

---

## 5 · 合規

`https://bocha.cn/robots.txt` 與 `https://open.bochaai.com/robots.txt` —— 本倉庫記錄公開的 API 契約。帶金鑰的商業層級是受自身條款約束的商業服務；本文不主張繞過金鑰。不涉及指紋偽裝，不涉及權杖竊取。

---

非官方紀錄，2026-11-13 於中國大陸出口實測。靜態證據項已標註；開放 API 下四個端點裡有三個只測到參數驗證層。
