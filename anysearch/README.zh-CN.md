# AnySearch（api.anysearch.com）

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**结论：完全匿名可用，四个端点，不需要密钥。** `POST /v1/search` 第一次尝试就返回 `code:0` 和真实网页结果，无 `Authorization` 头、无 Cookie、无签名。API Key 只提高限流额度，不是准入门槛。

有两个性质比端点数量更重要：

1. **索引按查询语言选择，不是按 `zone` 选。** 英文查询返回主流网页（IBM / Wikipedia / NIST）。中文查询会落进中文语料库，而匿名档下这个库几乎被裁判文书和 DOI 记录占满——技术上是"结果"，实际不可用。换四个不同的中文查询实测四次，成分从未变化。
2. **`/v1/extract` 也是匿名的。** 搜索 + 整页正文提取在同一个服务里，都不要密钥。

| 路径 | 实测 | 说明 |
|---|---|---|
| `POST /v1/search` | 200，`code:0`，1.2–1.4 秒 | **匿名可用**，最多 10 条 |
| `POST /v1/extract` | 200，`code:0` | **匿名可用**，返回 `title` + `content` |
| `GET /v1/sub-domains?domain=<d>` | 200 | **匿名可用**，枚举垂直搜索标签 |
| `POST /v1/auth/email/register` | 200 | 仅需邮箱注册，明文密钥**只返回一次** |
| `POST https://api.anysearch.com/mcp` | — | 站点宣传的 MCP 传输，本文未验证 |

---

## 1 · 搜索 `POST /v1/search`

### 请求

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

不需要认证头。`zone` 只接受两个值。

### 参数

| 参数 | 类型 | 实测行为 |
|---|---|---|
| `query` | string | 必填。缺失或为空 → `{"code":-1,"message":"Query is required."}` |
| `max_results` | int | 上限 10。`1`→1、`10`→10、`11`→10、`50`→10 |
| `tag` | string | 垂直标签，如 `finance.quote`。必须是 `/v1/sub-domains` 返回过的值，否则 `Invalid tag: <x>.` |
| `params` | object | 标签参数；标为必填的键必须全部提交，不适用时传 `""` |
| `zone` | string | `cn` 或 `intl`。其它值 → `Invalid zone: us. Valid values: cn, intl.` |
| `language` | string | 实测接受 `zh` / `en` / `ja`；影响结果语言，不改变"中文查询走哪个库" |

### 返回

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

每条结果恰好四个键：`title`、`url`、`snippet`、`content`。`content` 是正文摘录而非全文，要全文用 `/v1/extract`。

### 实测：语言决定语料库

| 查询 | `zone` | 首条结果 |
|---|---|---|
| `quantum computing` | `intl` | IBM《What Is Quantum Computing?》 |
| `quantum computing` | `cn` | 无有效结果，中文裁判文书 |
| `量子计算` | `intl` | 上海孚天量子科技有限公司…买卖合同纠纷民事裁定书 |
| `量子计算` | `cn` | 同一批裁判文书 |
| `苹果发布会` | `cn` | 苹果公司与北京中文在线…侵害作品信息网络传播权纠纷 |
| `deepseek` | `cn` | zenodo.org 的 DOI 记录 |

所以 `zone` 并不像名字暗示的那样按地区过滤；中文查询从未落到英文网页索引上。**做中文检索，这个端点替代不了神马 / 百度 / 元宝。**

### 限流

```http
x-ratelimit-limit: 10
x-ratelimit-remaining: 8
x-ratelimit-reset: 1794571507
```

33 秒内连发 14 次请求全部 200，计数器固定在 8 —— 这个头在这个粒度上不是实时计数。厂商文档只写匿名档"限流与配额更低"，没有公布具体数字。

---

## 2 · 垂直搜索

垂直搜索走同一个 `/v1/search`，加 `tag`。先枚举合法标签：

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

### 2026-11-13 实测到的域与标签

| 域 | 标签 |
|---|---|
| `finance` | `finance.calendar`（同域还有 quote / fundamental / news 等标签） |
| `academic` | `academic.citation`、`academic.dataset`、`academic.paper`、`academic.person` |
| `travel` | `travel.flight`、`travel.flight_status` |
| `health` | `health.drug`、`health.stats`、`health.trial` |
| `code` | `code.doc`、`code.snippet` |
| `legal` | `legal.enforcement`（同域还有法规 / 立法标签） |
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

`domain=web` 与 `domain=none` 不是合法域，返回 `{"code":-1,"message":"Capabilities temporarily unavailable."}`。

### 示例：实时报价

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

`params` 里声明为必填的键必须全给；漏一个就是后端校验错误。不适用时传空串，不要删键。

### 示例：图片搜索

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

`resource.image` 下 `content` 是**图片直链**、`snippet` 是尺寸/作者行——字段角色与网页搜索不同。实测来源：pexels、pixabay。相关性偏松：查"量子计算机"首条给的是办公室会议图，建议按关键词自己复核，不要直接信排序。

---

## 3 · 正文提取 `POST /v1/extract`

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

失败形态（目标站在网络层被拦，或内容纯 JS 渲染）：

```json
{"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

该错误 HTTP 状态是 `422` 而不是 `200`。对一个从本沙箱完全不可达的站点（见轻搜那页）返回的也是这个结果，所以 `/v1/extract` 可以当成一个第三方视角的可达性探测。

---

## 4 · API Key（可选）

注册一次调用，只要邮箱，无验证码：

```bash
curl -s -X POST 'https://api.anysearch.com/v1/auth/email/register' \
  -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com"}'
```

明文密钥在成功响应里**只返回一次**，自行保存。使用时放 `Authorization: Bearer <key>`，换来更高额度，不换来额外能力。**本文档全程走匿名路径产出。**

---

## 5 · 拒绝形态

| 情况 | 返回 |
|---|---|
| 缺 `query` | `{"code":-1,"message":"Query is required."}` |
| `zone` 非法 | `{"code":-1,"message":"Invalid zone: us. Valid values: cn, intl."}` |
| `tag` 非法 | `{"code":-1,"message":"Invalid tag: web."}` |
| 域不存在 | `{"code":-1,"message":"Capabilities temporarily unavailable."}` |
| sub-domains 缺 `domain` | `{"code":-1,"message":"At least one domain parameter is required."}` |
| 提取被拦 | HTTP 422，`error_code:"extract_failed"` |

规律：业务错误一律 HTTP 200 + `code:-1`，只有提取失败用了 4xx。判断请依据 `code`，不要依据 HTTP 状态。

---

## 6 · 合规

`https://api.anysearch.com/robots.txt` —— 服务方自己开源了 skill（`github.com/anysearch-ai/anysearch-skill`，Apache-2.0），并明确说明匿名可访问；本仓库记录的是它公布的契约，并逐条用真实响应验证。带密钥的商业档受厂商条款约束。本文全程不涉及指纹伪装或验证码绕过。

---

非官方记录，2026-11-13 于中国大陆出口实测。字段值是观测结果，不是承诺。
