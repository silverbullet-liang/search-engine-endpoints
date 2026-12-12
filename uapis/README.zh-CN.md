# UAPI Pro Search（uapis.cn）· AI 聚合搜索

实测日期：2026-12-12（沙箱出口：中国大陆）。所有数字均为当日观测值，不是服务方承诺。

## 结论

`uapis.cn` 提供两个**免注册、免 API Key** 的搜索端点，匿名访客积分即可调用：

| 端点 | 方法 | 路径 | 用途 |
|---|---|---|---|
| 智能搜索 | POST | `/api/v1/search/aggregate` | 网页搜索，多源聚合 + 重排，支持站内 / 文件类型 / 时间过滤 |
| 搜索引擎配置 | GET | `/api/v1/search/engines` | 取引擎版本、支持特性、参数默认值与上限 |

它是这批端点里唯一一个**服务端把多个搜索源合并、去重、重排后统一返回**的：响应里的 `sources[]` 会列出本次实际命中的源、各自结果数与耗时，`metadata.rerank_applied` 说明是否执行了重排。调用方拿到的不是某一家搜索引擎的原始列表，而是聚合后的结果。

## 请求

```bash
curl -X POST 'https://uapis.cn/api/v1/search/aggregate' \
  -H 'Content-Type: application/json' \
  -d '{"query":"量子计算 最新进展"}'
```

配置接口：

```bash
curl 'https://uapis.cn/api/v1/search/engines'
```

### 请求体字段

文档与配置接口实际暴露的字段：

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | string | 是 | 搜索词，中英文均可；空串返回 400 |
| `site` | string | 否 | 限定站点，不写 `site:` 前缀，例 `github.com` |
| `filetype` | string | 否 | 限定文件类型，不写 `filetype:` 前缀；支持 `pdf/doc/docx/ppt/pptx/xls/xlsx/txt` |
| `fetch_full` | boolean | 否 | 是否抓取页面完整正文，显著增加耗时 |
| `sort` | string | 否 | `relevance`（默认）/ `date` |
| `time_range` | string | 否 | 时间范围过滤，实测回显 `week` 等值 |
| `limit` | int | 否 | 文档称默认 10、上限 100；**实测不生效**，见下方「坑」 |
| `page` | int | 否 | 页码，配置接口声明默认 1 |
| `timeout_ms` | int | 否 | 请求预算，配置接口声明 1000–20000，默认 20000 |

配置接口返回的 `engine.version` 为 `2.2`（文档示例写 `2.0`，以实测为准），`features` 含分级顺序搜索、主备通道自动切换、站内搜索、文件类型过滤、分页、按时间排序、时间范围过滤。

## 返回

```json
{
  "query": "Go最新的版本是多少",
  "total_results": 25,
  "results": [
    {
      "title": "Go 1.26 正式发布",
      "url": "https://go.dev/blog/go1.26",
      "snippet": "2026年2月10日，Go 团队正式发布了 Go 1.26 版本。",
      "domain": "go.dev",
      "source": "uapi-searchv1",
      "position": 1,
      "score": 0.93,
      "publish_time": "2026-02-10T00:00:00Z"
    }
  ],
  "sources": [
    {
      "name": "uapi-searchv1",
      "status": "success",
      "result_count": 15,
      "elapsed_ms": 3675,
      "first_result_host": "go.dev"
    }
  ],
  "process_time_ms": 3675,
  "metadata": {
    "request_params": {
      "query": "Go最新的版本是多少",
      "limit": 10,
      "page": 1,
      "timeout_ms": 60000,
      "sort": "relevance"
    },
    "dedupe_removed": 0,
    "rerank_applied": true,
    "content_fetched": 0
  }
}
```

### 字段真值

- `total_results`：本次聚合条数，与 `len(results)` 一致；不是全网命中总数。
- `results[].position`：原始排名，聚合后顺序与它不一定一致。
- `results[].score`：0–1 综合分，重排后生成。
- `results[].publish_time`：ISO 8601；部分结果没有该字段。
- `sources[].status`：本次该源的调用状态，`success` 之外还有降级/失败。
- `metadata.dedupe_removed`：去重移除条数。
- `metadata.content_fetched`：`fetch_full=true` 时实际抓到正文的条数。

错误体：

| 状态 | `code` | 含义 |
|---|---|---|
| 400 | `INVALID_REQUEST` / `INVALID_PARAMETER` | 参数错误（空 `query` 实测为 `INVALID_PARAMETER`） |
| 401 | `UNAUTHORIZED` | 访问令牌无效 |
| 429 | `RATE_LIMIT_EXCEEDED` | 调用过频 |
| 500 | `INTERNAL_ERROR` | 服务端错误 |

## 四条必须记住的坑

**1. `limit` 写了也白写。** 请求 `limit:3`，`metadata.request_params` 会忠实回显 `"limit":3`，但 `results` 仍返回 25 条；`limit:5`、`limit:2` 同样回 25。调用方必须自己截取。文档写的默认 10 / 上限 100 与实测不符。

**2. `fetch_full` 很慢。** 同一查询不开时 1–2 秒，打开后 6.6 秒。默认别开，需要正文时按需。

**3. 匿名有积分上限。** 平台对访客发放免费积分，用尽需注册账号。429 有专门错误码，客户端要退避重试，不要硬循环。

**4. `robots.txt` 明确 `Disallow: /api/`（对 `User-agent: *`）。** 文档页可读，API 路径不在通用爬虫许可范围。本仓库把它作为**显式调用的接口**记录，不是用于爬取站点内容；集成时遵守其 fair use 与积分规则。

## 实测记录

2026-12-12，同一出口，所有请求匿名：

| 请求 | HTTP | 耗时 | 返回条数 | 备注 |
|---|---|---|---|---|
| 中文 `量子计算 最新进展`, `limit:5` | 200 | 2.57s | 25 | 中文结果正常，含高校讲座、学术页 |
| 英文 `OpenAI latest model`, `sort:date`, `limit:3` | 200 | 0.98s | 25 | `sort` 生效并回显 |
| `site:github.com`, `limit:3` | 200 | 2.13s | 25 | `site` 生效并回显 |
| `filetype:pdf`, `limit:3` | 200 | 1.97s | 19 | 过滤后条数下降 |
| `time_range:week`, `limit:3` | 200 | 2.15s | 25 | 回显生效 |
| `fetch_full:true`, `limit:2` | 200 | 6.62s | 25 | 明显变慢 |
| 空 `query` | 400 | 0.04s | — | `INVALID_PARAMETER` |

与 AnySearch 的关键差别：AnySearch 匿名档的中文查询几乎全是裁判文书与 DOI；UAPI 的中文查询返回正常中文网页结果，因此**中文场景优先用它**。

## 在 aggregate-search 技能里的位置

- 引擎 id：`uapis`
- 模态：`web`
- 默认启用，无需环境变量或 Key
- 归一化后的字段：`title / url / snippet / site / label=uapis / score / publish_time`

```bash
python3 scripts/search.py "量子计算 最新进展" --engines uapis
python3 scripts/search.py "量子计算 最新进展" --kind web --fresh
```

## 相关

- 搜索引擎配置：https://uapis.cn/docs/api-reference/get-search-engines
- 智能搜索文档：https://uapis.cn/docs/api-reference/post-search-aggregate
- 公平使用与限流：https://uapis.cn/docs/getting-started/fair-use-and-rate-limiting
- robots.txt：https://uapis.cn/robots.txt
