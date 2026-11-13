# 博查 AI 搜索（bocha.cn / api.bochaai.com）

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**结论：没有匿名通道。两个面都在门后——消费站要登录态 token，开放 API 要付费密钥。**

| 面 | 端点 | 匿名结果 |
|---|---|---|
| 消费站 | `POST https://bocha.cn/api/v1/question/msearch?rid=<uuid>` | **401** `{"status":401,"error":"Unauthorized","message":"Invalid token"}` |
| 开放 API | `POST https://api.bochaai.com/v1/web-search` | **401** `{"code":"401","message":"Invalid API KEY","log_id":"…"}` |
| 开放 API | `POST https://api.bochaai.com/v1/agent-search` | **401** 同上 |
| 开放 API | `POST https://api.bochaai.com/v1/rerank` | **400** `Missing parameter model` — 参数校验先于密钥校验 |

前端给每个 `/api/v1` 请求附带 `localStorage.access_token` 的 `Bearer` 令牌；bundle 里还存在一个 `/open/v1` 前缀的免 key 变体，但我们试过的每个路径都返回 **404**，`/open/v1/question/msearch` 返回 `{"status":404,"error":"Not Found","path":"/open/v1/question/msearch"}`。两个主机上都没找到未认证路径。

所以本页记录的是**契约形态**而不是实际载荷。下面每条要么是 (a) 服务端自己的拒绝，实测得到；要么是 (b) 从站点 JavaScript bundle 里静态读出的——没有猜测。

---

## 1 · 消费站：流式搜索 `POST /api/v1/question/msearch`

### 形态（静态证据：chunk `951-0762cf30a4591d9d.js`，模块 6839）

```js
fetch(`https://bocha.cn/api/v1/question/msearch?rid=${rid}`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ query, model, botId })
})
```

- `rid` —— 客户端生成的请求 id（32 位 UUID 满足形态即可；服务端拒绝我们是因为缺 token，不是因为 id）。
- 新问题的 body 键：`query`、`model`、`botId`；同一线程追问：`questionId`、`answerId`、`botId`、`model`。用户未选智能体时前端发的是空 `model` 与空 `botId`。
- 传输是 **SSE**，以字面量 `data:[DONE]` 行结束。

### 事件类型

每行 `data:` 是一个带 `card_type` 判别字段的 JSON 对象。前端的 `switch`（bundle 原文）恰好处理这些：

| `card_type` | 载荷位置 | 含义 |
|---|---|---|
| `search_question` | `arguments.messages.question_id` | 问题被接受，分配 id |
| `search_tags` | `arguments` | 查询改写 / 标签 |
| `search_sources` | `arguments` | 网页来源 |
| `search_images` | `arguments` | 图片结果 |
| `search_videos` | `arguments` | 视频结果 |
| `search_answer` | `arguments` | 流式答案文本 |
| `search_follow` | `arguments` | 追问建议 |
| `search_error` | `arguments.messages` | 错误串；其中 `QUERY_TEXT_NOT_SAFE` 会触发独立的内容审核 UI |

其它 `card_type` 被静默丢弃——解析器没有 `default` 分支。

### 归一化后的答案对象（静态证据，chunk `c692.js`）

消费 `search_answer` 的 reducer 产出：

```
answer_id  answer_text  answer_search_engine  feedback_type
bot_id     bot_name     created_at            sources  images  videos  followUps
```

`answer_search_engine` 取值为 `common_chat_agent`、`bocha_search:websearch`、`bocha_search:esgexpert` 时，渲染前会被映射成 `tongyi-turbo`。`sources` / `images` / `videos` 内部元素形态无法观测——这些数组只在有效 token 之后才存在。

---

## 2 · 开放 API：`POST /v1/web-search`

文档在 `open.bochaai.com`。需密钥，`Authorization: Bearer <KEY>`。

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

### 请求

| 字段 | 类型 | 说明 |
|---|---|---|
| `query` | string | 自然语言查询；厂商卖点是接受句子而不是关键词串 |
| `freshness` | string | 时间窗口。官方示例出现 `oneYear`；其余枚举值**未验证** |
| `summary` | bool | 为每条结果补一段模型写的 `summary` |
| `count` | int | 结果条数；官方示例为 `8`，上限**未验证** |

### 返回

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

信封刻意对齐 Bing 的 `SearchResponse`（`webPages.value`、`totalEstimatedMatches`），已经在解析 Bing 的代码几乎可以直接换用。`summary` 只在请求 `summary:true` 时出现。

### 同一主机上的其它产品

| 产品 | 路径 | 匿名 |
|---|---|---|
| Web Search API | `/v1/web-search` | 401 Invalid API KEY |
| Agent Search API | `/v1/agent-search` | 401 Invalid API KEY |
| Semantic Reranker | `/v1/rerank` | 400 `Missing parameter model` → 带模型名则 404 `Invalid rerank model` |

`/v1/rerank` 这一条最有意思：它**先**校验 `model` 再校验密钥，所以格式错误和未认证可以区分。该端点接受的模型标识在公开页面上没找到（页面写的模型族名 `bocha-semantic-reranker` 被拒绝），把确切值当成未知。

---

## 3 · 实践含义

- **要博查的搜索结果？** 去 `open.bochaai.com` 注册、拿密钥、按价格页付费。没有抓取捷径——两个面都回 401，消费站的 token 来自它自己的登录流程。
- **已经在解析 Bing？** `webPages.value[]` 的 `name`/`url`/`snippet` 与 Bing 的 `webPages.value[]` 一一对应，多出来的只有 `siteName`、`siteIcon`、`datePublished`。
- **不要假设 `freshness` 的取值。** 只有 `oneYear` 被厂商自己的示例确认。

---

## 4 · 拒绝形态

| 情况 | 返回 |
|---|---|
| 消费站无 token | HTTP 401 `{"timestamp":"…","status":401,"error":"Unauthorized","message":"Invalid token","path":"/api/v1/question/msearch"}` |
| 开放 API 无 key | HTTP 401 `{"code":"401","message":"Invalid API KEY","log_id":"8ebf3dc5fdc0a3b1"}` |
| 开放 API 未知路径 | HTTP 404 `{"timestamp":"…","status":404,"error":"Not Found","message":"No message available"}` |
| Rerank 缺 model | HTTP 400 `{"message":"Missing parameter model","code":"400","log_id":"…"}` |

注意错误体按面不同：消费站是 Spring 风格 `{timestamp,status,error,message,path}`，开放 API 是 `{code,message,log_id}`。一个解析器吃不掉两种。

---

## 5 · 合规

`https://bocha.cn/robots.txt` 与 `https://open.bochaai.com/robots.txt` —— 本仓库记录公开的 API 契约。带密钥的商业档是受自身条款约束的商业服务；本文不主张绕过密钥。不涉及指纹伪装，不涉及令牌窃取。

---

非官方记录，2026-11-13 于中国大陆出口实测。静态证据项已标注；开放 API 下四个端点里有三个只测到参数校验层。
