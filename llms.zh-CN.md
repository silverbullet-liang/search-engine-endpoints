# search-engine-endpoints

[English](llms.txt) · **简体中文** · [繁體中文](llms.zh-TW.md) · [日本語](llms.ja.md)

> 13 家平台公开 HTTP 端点的匿名实测清单：Bing / 百度 / 360 / 搜狗 / 神马（通用）、哔哩哔哩 / 抖音（垂直）、秘塔 AI / 元宝 / AnySearch（AI）、博查 AI（需 Key）、轻搜（不可达）。实测于 2026-10-25 ~ 11-13。

机器可读全量清单（JSON，12 引擎 / 42 端点 / 字段表 / 组合方案）：https://silverbullet-liang.github.io/search-engine-endpoints/api.json

## 匿名可直接用（无需登录、无需 Key）

- **Bing 图片分页**：`GET https://cn.bing.com/images/async?q=<kw>&first=<1-based>`，35 条/批，`first` 可翻页，按 `md5` 去重
- **Bing 联想**：`/OSJSON.aspx?query=` 返回 OpenSearch JSON（12 条）
- **B站 视频搜索**：`/x/web-interface/search/type?search_type=video&keyword=`，需先取 `buvid3`，`page_size` ≤50，`order=pubdate|click`
- **B站 联想 / 热搜**：`s.search.bilibili.com/main/{suggest,hotword}`
- **抖音 联想 / 热搜**：`/aweme/v1/web/search/sug/`、`/aweme/v1/web/hot/search/list/?detail_list=1`，无需签名
- **360 图片 JSON**：`image.so.com/j?q=&pn=`，单次 85–234 条、38 字段，`list` 是累积集合
- **360 联想**：`sug.so.360.cn/suggest?word=`
- **百度 联想**：`www.baidu.com/sugrec?prod=pc&wd=`（JSON）
- **神马 极速版搜索**：`GET https://m.sm.cn/s/lite?q=<kw>&page=<1..5>`，SSR HTML，无 WAF、无签名
- **秘塔 AI 搜索**：`POST https://metaso.cn/api/search/chat`，SSE；只需 `Cookie: tid=<任意 UUID>`
- **元宝 搜索 / AI 答案**：`GET https://so.qq.com/isearch?query=<kw>&quick=1&page=<1..6>`，SSR + RSC flight
- **元宝 联想**：`sor.html5.qq.com/api/getsug?...key=<kw>&m=<cb>`，**GBK** JSONP
- **AnySearch 网页搜索**：`POST https://api.anysearch.com/v1/search`，body `{"query":…,"max_results":≤10,"zone":"cn|intl"}` —— **仅英文查询**；中文查询落进裁判文书语料
- **AnySearch 正文提取**：`POST https://api.anysearch.com/v1/extract`，body `{"url":…}` → `{title, content}`；失败是 HTTP 422 + `error_code:"extract_failed"`
- **AnySearch 垂直搜索**：同一端点加 `"tag"`；`GET /v1/sub-domains?domain=<d>` 枚举合法标签。`resource.image` 的 `content` 是图片直链
- **AnySearch 密钥注册**：`POST /v1/auth/email/register`，仅需邮箱，明文 key 只返回一次（只提额度，不加能力）

## 需要前提条件

- Bing 图片跨批翻页：需要一个浏览器会话 Cookie（单批不需要）
- B站 视频搜索：先 `GET https://www.bilibili.com/` 取 `buvid3`，否则 412
- Bing 网页搜索：只能稳定取第 1 页 10 条（`first` 对外部客户端无效）
- 秘塔 AI 搜索：`tid` 可为本地随机 UUID；匿名有 IP 级配额，超限时是 200 流内的 `code:429`
- AnySearch：API Key 只提高限流额度，匿名档由厂商文档明确说明

## 匿名不可用（附原因，避免重复试）

| 端点 | 原因 |
|---|---|
| 抖音内容搜索 | `status_code: 2483`「请先登录」 |
| 百度网页搜索 | curl 302 → `wappass` 验证码（真实浏览器 200） |
| 百度图片 `acjson` | `{"antiFlag":1,"message":"Forbid spider access"}` |
| 360 网页搜索 | 302 → `qcaptcha` |
| 搜狗 网页 / 图片 / 联想 | 302 `antispider` / `info:"forbid"` / 200 + 0 字节 |
| 神马 普通 `/s?q=` | 阿里 `bixi` punish 壳，`cloud_ip_bl` —— 改用 `/s/lite` |
| 秘塔 官方 `/api/v1/search` | 需 API Key（`errCode 2005`）—— 改用网页端端点 |
| 元宝 内部 `query_new` | body 需 `verify{salt,timestamp,sign}`（约 122 hex，疑似 RSA），算法未公开 |
| 博查 消费站 `/api/v1/question/msearch` | 401 `Invalid token` —— 需登录态 |
| 博查 开放 API `/v1/web-search`、`/v1/agent-search` | 401 `Invalid API KEY` —— 需付费 Key |
| 博查 `/v1/rerank` | 400 `Missing parameter model` → 404 `Invalid rerank model`；同样受 Key 保护 |
| 轻搜 `qingsearch.com` | **主机不可达** —— TCP 80/443/8080/8443/3000 全部超时，TLS 无握手 |
| AnySearch 中文查询 | 不是被拦，是被降级：中文语料只回裁判文书与 DOI |

## 字段准确性要点（最容易踩的）

- 抖音热搜 `word_list` 实测 **49 条**，`position` 从 1 开始，`hot_value` 是整数热度
- B站 `duration` 是「分钟:秒」且**秒不补零**（`2398:14`、`189:9`），`pic` 是 `//` 开头
- B站 `result` 混有 `type:"ketang"`（`bvid` 空、`pubdate` 0），必须先过滤；标题含 `<em class="keyword">`
- 360 `list` 是**累积集合**（`pn=30` 含 `pn=0` 全部）；`rn` 被忽略；`"False"` 是字符串
- Bing 图片 `desc` 用 `U+E000`/`U+E001` 包裹高亮词；片段里没有 `<img>`
- 百度 `gsm` 等于 `pn` 的十六进制（30→`1e`、60→`3c`）
- 神马 `api.m.sm.cn/rest` 顶层是 **dict** `{"0":{…}}` 不是数组；极速版混有 `cpc-card` 广告卡
- 元宝结果**不在 DOM 里**，在 `self.__next_f.push([1,"…"])` 的 flight 文本里；`28:T8738,` 是**十六进制**字节数
- 元宝命中词被 U+E40A/U+E40B 包裹；`base_info.url` 是内部文档 id，真链接在 `sup_url`/`h5_url`
- 秘塔 SSE 每帧 `data:{…}`，正文在 `choices[0].delta.content`、思考在 `delta.reasoning_content`
- AnySearch `max_results` 静默封顶 10（11 与 50 都回 10）；业务错误是 HTTP 200 + `code:-1`，只有 extract 失败用 4xx
- AnySearch 的 `zone` 对中文查询不按地区过滤 —— 要测的是语料，不是参数
- 博查错误体按面不同：消费站是 Spring 的 `{timestamp,status,error,message,path}`，开放 API 是 `{code,message,log_id}`

- UAPI 的 `limit` 只在 metadata 回显、实际不生效：limit=2/3/5 都回 25 条，需客户端自行截取；`fetch_full` 耗时 6.6 秒

## 文档结构

- 交互式浏览：https://silverbullet-liang.github.io/search-engine-endpoints/
- 每引擎一目录：`bing/ baidu/ 360/ sogou/ shenma/ bilibili/ douyin/ metaso/ yuanbao/ smartedu/ anysearch/ bocha/ qingsearch/ uapis/`
- 每份文档四种语言：`README.md`（英文）、`.zh-CN.md`、`.zh-TW.md`、`.ja.md`
- 仓库：https://github.com/silverbullet-liang/search-engine-endpoints
