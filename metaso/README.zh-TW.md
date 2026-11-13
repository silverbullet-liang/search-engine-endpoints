# 秘塔 AI 搜尋（metaso.cn）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**結論：網頁端匿名 API 完全可用，不需要 API Key、不需要登入。**
`POST /api/search/chat` 是網頁版提問時發出的真實請求，回傳 SSE 串流（思考鏈＋正文）；`POST /api/search-result` 取引用條目（30 個欄位）；`GET /api/knowledge/detail/<id>` 取網頁全文。

唯一門檻是一個 Cookie：`tid=<任意 UUID>`。**自己生成一個 UUID 就能過**（實測：不帶 `tid` 回傳 429，帶上隨機 UUID 立即回傳 50 KB 串流）。

| API | 前提 | 實測 |
|---|---|---|
| `POST /api/search/chat` | `Cookie: tid=<UUID>` | 200，SSE 串流 50–90 KB |
| `POST /api/search-result` | `Cookie: tid=<UUID>` | 200，59 KB JSON，6 筆 citations |
| `GET /api/knowledge/detail/<id>` | `Cookie: tid=<UUID>` | 200，2–3 KB JSON，網頁正文 |
| `GET /api/meta-config/by-key?configKey=outputTheme` | 無 | 200，1.1 KB |
| `GET /api/search-template` | 無 | 200，6.8 KB |
| `GET /api/my-info` | 登入 | 200 + `{"errCode":401,"errMsg":"需要登录"}` |
| `POST /api/v1/search` | **官方 API Key** | 無 Key 回傳 `{"errCode":2005,"errMsg":"API密钥无效"}` |

> 下面全部是**網頁端匿名 API**，不是官方開放 API。

---

## 1 · 發起搜尋 `POST /api/search/chat`

### 請求方式

```http
POST https://metaso.cn/api/search/chat
Content-Type: application/json
accept: text/event-stream
metaso-pc: pc
Cookie: tid=<任意 UUID>
Referer: https://metaso.cn/
```

### 請求範例

```bash
TID=$(python3 -c 'import uuid;print(uuid.uuid4())')

curl -sS -N -X POST 'https://metaso.cn/api/search/chat' \
  -H 'Content-Type: application/json' \
  -H 'accept: text/event-stream' \
  -H 'metaso-pc: pc' \
  -H "Cookie: tid=$TID" \
  -H 'Referer: https://metaso.cn/' \
  -d '{
    "model": "fast_thinking",
    "stream": true,
    "messages": [{
      "id": "temp-11111111-1111-4111-8111-111111111111",
      "key": "temp-22222222-2222-4222-8222-222222222222",
      "conversationId": "temp-33333333-3333-4333-8333-333333333333",
      "role": "user",
      "content": "量子计算是什么",
      "markdownContent": "量子计算是什么",
      "engineType": "",
      "filter": "all",
      "contentType": 0,
      "mode": "detail"
    }],
    "engineType": "",
    "mode": "detail",
    "filter": "all",
    "outputStyle": "正常",
    "darkMode": false,
    "outputLanguage": "中文",
    "htmlNoDisplayEnable": true,
    "metaso-pc": "pc"
  }'
```

### 請求欄位

| 欄位 | 實測取值 | 說明 |
|---|---|---|
| `model` | `fast_thinking` / `fast` / `ds` / `pro` | 網頁預設 `fast_thinking`（帶思考鏈）；四個值都被接受 |
| `stream` | `true` | 必須 true 才拿得到 SSE |
| `messages[].content` | 問題文字 | 主體 |
| `messages[].markdownContent` | 同 content | 前端渲染用 |
| `messages[].id` / `key` / `conversationId` | `temp-<uuid>` 形式 | **前綴 `temp-` 是關鍵**，前端用它標記「尚未落庫的本機會話」 |
| `messages[].filter` | `all` | 搜尋範圍過濾 |
| `messages[].mode` / 頂層 `mode` | `detail` | `detail` 深度模式 |
| `engineType` | `""` / `pdf` / `quanwang` | 空字串為綜合搜尋；`pdf` 論文庫、`quanwang` 全網（見 `/api/metaso-ai-config` 的 demos） |
| `outputLanguage` | `中文` | 輸出語言 |
| `token` | 152 字元 base64 密文 | 網頁端會帶；**實測可省**，不帶也能正常出結果 |

### 回應範例（真實，事件頭幾幀）

```
data:{"data":{"id":"2116429832413700097"},"type":"conversation_init"}

data:{"data":{"id":"2116429832443060224"},"type":"user_message_init"}

data:{"data":{"id":"2116429832413700096"},"type":"response_message_init"}

data:{"type":"heartbeat"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-e511-7238-a7c5-f9a15ab88ff3","choices":[{"delta":{"role":"assistant","action":"搜索","reasoning_content":"\n搜索 “人工智能 定义 发展现状 2025 2026”\n"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"role":"assistant","reasoning_content":"搜索到15条结果。"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"took":8.99364948272705,"role":"assistant",…},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"role":"assistant","content":"**人工智能**（Artificial I"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:[DONE]
```

### 事件表

| `type` / `object` | 酬載 | 說明 |
|---|---|---|
| `conversation_init` | `data.id` | **會話 id**，可拼成 `https://metaso.cn/chat/<id>` |
| `user_message_init` | `data.id` | 使用者訊息 id |
| `response_message_init` | `data.id` | 回答訊息 id |
| `heartbeat` | `{type:"heartbeat"}` | 空轉保活，頻率約 1 條/2 秒 |
| `chat.completion.qa_with_agent` | `choices[0].delta` | 主體。`delta` 內欄位見下 |
| `error` | `{msg,code,showToast,type}` | 出錯，如 `{"msg":"Too Many Requests","code":429}` |
| `[DONE]` | — | 串流結束標記（`data:` 前綴之後不是 JSON） |

`choices[0].delta` 逐幀出現的欄位：

| 欄位 | 含義 |
|---|---|
| `role` | 固定 `assistant` |
| `action` | `搜索` —— 正在檢索 |
| `reasoning_content` | 思考鏈增量（「搜索到 15 条结果」這類），拼接成完整推理過程 |
| `took` | 本段耗時（秒，浮點） |
| `content` | **正文增量**，Markdown 文字，逐幀拼接 |

> 頂部 `id`（`01a190d3-e511-7238-a7c5-f9a15ab88ff3`）就是下一步 `search-result` 需要的 `resultId`。

### 解析程式碼

```python
import json, requests, uuid

def metaso(question, model="fast_thinking"):
    tid = str(uuid.uuid4())
    body = {
        "model": model, "stream": True,
        "messages": [{
            "id": f"temp-{uuid.uuid4()}", "key": f"temp-{uuid.uuid4()}",
            "conversationId": f"temp-{uuid.uuid4()}", "role": "user",
            "content": question, "markdownContent": question,
            "engineType": "", "filter": "all", "contentType": 0, "mode": "detail",
        }],
        "engineType": "", "mode": "detail", "filter": "all",
        "outputStyle": "正常", "darkMode": False, "outputLanguage": "中文",
        "htmlNoDisplayEnable": True, "metaso-pc": "pc",
    }
    r = requests.post("https://metaso.cn/api/search/chat", json=body, stream=True, timeout=120,
                      headers={"accept": "text/event-stream", "metaso-pc": "pc",
                               "Cookie": f"tid={tid}", "Referer": "https://metaso.cn/"})
    answer, think, result_id, conv_id = [], [], None, None
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        ev = json.loads(payload)
        t = ev.get("type")
        if t == "conversation_init":
            conv_id = ev["data"]["id"]
        elif t == "error":
            raise RuntimeError(ev)
        elif ev.get("object") == "chat.completion.qa_with_agent":
            result_id = ev.get("id") or result_id
            d = ev["choices"][0].get("delta", {})
            if d.get("reasoning_content"):
                think.append(d["reasoning_content"])
            if d.get("content"):
                answer.append(d["content"])
    return {"conversation": conv_id, "resultId": result_id,
            "answer": "".join(answer), "thinking": "".join(think)}
```

---

## 2 · 取引用條目 `POST /api/search-result`

上一步串流裡拿到的 `id` 就是 `resultId`。

### 請求方式

```http
POST https://metaso.cn/api/search-result
Content-Type: application/json
Cookie: tid=<UUID>

{"resultId":"01a190d3-e511-7238-a7c5-f9a15ab88ff3"}
```

### 回應範例（真實，節錄首筆 citations）

```json
{
  "errCode": 0,
  "errMsg": "success",
  "data": {
    "citations": [
      {
        "id": "9971e3ba-b937-4add-976d-6ff4b53ab6f4",
        "title": "2026-2030年全球及中国汞监测行业技术与市场分析报告（GEPD7M5K1S2L）",
        "link": "https://m.gepresearch.com/75/view-1108366-1.html",
        "snippet": "▉ 报告目录 第一章 行业概述与研究方法 …",
        "date": "2026年07月09日",
        "publish_date_str": "2026-07-09",
        "publish_date": 1783526400,
        "author": "GEP Research",
        "institution": "GEP Research",
        "site": ["m.gepresearch.com", "gepresearch.com", "com"],
        "authority": 4,
        "article_type": "行业分析报告",
        "language": "ZH",
        "type": "chunk",
        "chunk_id": 7,
        "engine": "meta",
        "version": 4,
        "rank_policy_score": 0.8135359454154968,
        "rank_policy_adjustment": 0.0,
        "display": { "refer_id": 1 },
        "origin_ids": [1],
        "ids": ["https://m.gepresearch.com/75/view-1108366-1.html"]
      }
    ],
    "not_citations": []
  }
}
```

### 欄位表（30 個，實測全量）

| 欄位 | 類型 | 說明 |
|---|---|---|
| `id` / `file_uuid` | string | 文件 id，可用於 `knowledge/detail` |
| `title` / `orig_title` / `orig_o_title` | string | 標題；`orig_*` 為未截斷原文 |
| `link` | string | 落地頁 |
| `snippet` | string | 命中片段（可能很長，是正文切片） |
| `date` / `publish_date_str` | string | 顯示日期 / ISO 日期 |
| `publish_date` / `update_date` | int / string | 時間戳 / ISO 時間 |
| `orig_date` | string | 原始發布日期 |
| `author` / `author_ori` / `authors` / `authors_ori` | string / list | 作者，`*_ori` 為原文 |
| `institution` | string | 機構 |
| `site` | list | 網域拆分，如 `["m.gepresearch.com","gepresearch.com","com"]` |
| `ids` | list | 同 `link` 的去重集合 |
| `authority` | int | 權威度（實測 4） |
| `article_type` | string | 文章類型（`行业分析报告` 等） |
| `language` | string | `ZH` / `EN` |
| `type` | string | `chunk` = 正文切片 |
| `chunk_id` | int | 切片序號 |
| `engine` | string | 來源引擎，`meta` 等 |
| `version` | int | 文件版本 |
| `rank_policy_score` | float | 排序打分 0–1 |
| `rank_policy_adjustment` | float | 排序修正 |
| `display.refer_id` | int | **正文裡的角標編號**，與 `[1]` 對應 |
| `origin_ids` | list | 引用編號集合 |
| `agent_qa_meta` | object | 觸發它的子查詢 `{query, display, id}` |
| `meta` | list | 附加中繼資訊 |

> `display.refer_id` 是把答案正文裡的 `[n]` 標記對應回具體連結的關鍵欄位。

---

## 3 · 網頁全文 `GET /api/knowledge/detail/<id>`

```http
GET https://metaso.cn/api/knowledge/detail/8701568319464501249
Cookie: tid=<UUID>
```

```json
{"errCode":0,"errMsg":"success","data":{"id":"…","dirRootId":"…","name":"…","byUser":"…","description":"…"}}
```

回傳該文件的正文／描述，`data.id` 與 citations 的 `id` / `file_uuid` 對應。

---

## 4 · URL 直接搜尋（不需寫程式）

網頁端支援把問題直接放進 URL，伺服器端建立會話並跳轉：

```
https://metaso.cn/?q=<URL 編碼的問題>
```

實測跳轉到 `https://metaso.cn/chat/2116430779699875841`，頁面直接給出完整答案。這條路徑適合快速驗證 API 是否還活著。

---

## 5 · 限流（重要）

匿名呼叫有 **IP 級頻次上限**。超限時 SSE 首幀仍是 `conversation_init`，隨後立刻給出：

```
data:{"msg":"Too Many Requests","code":429,"showToast":false,"type":"error"}
data:[DONE]
```

實測：連續 6–8 次搜尋後觸發；同一 IP 下**瀏覽器頁面也一起被限**（不是客戶端指紋判定）；等待 65 秒未恢復。判斷方法：看串流裡是否出現 `"code":429`，不要只看 HTTP 狀態碼（**HTTP 一直是 200**）。

`search-result` 與 `knowledge/detail` 不受該限制影響（實測連續請求正常回應）。

---

## 6 · 與官方 API 的差別

| 項 | 網頁端匿名 API | 官方 API |
|---|---|---|
| 位址 | `metaso.cn/api/search/chat` | `metaso.cn/api/v1/search` |
| 鑑權 | `Cookie: tid=<UUID>` | `Authorization: Bearer <Key>` |
| 回應 | SSE 串流（思考鏈＋正文＋引用 id） | 一次性 JSON |
| 費用 | 無 | 按官方計費 |
| 穩定性 | 會隨前端改版變化 | 有版本承諾 |

無 Key 時官方端點真實回應：

```json
{"errCode":2005,"errMsg":"API密钥无效"}
```

---

## 免責聲明

本文僅記錄網頁端公開可存取的 HTTP 端點與真實回應，用於互通與可存取性研究，不含抓取工具。請求中未使用任何帳號憑證，`tid` 為本機隨機 UUID。請控制請求頻率（遠低於人工使用強度），遵守目標站點服務條款。API 隨時可能變更。
