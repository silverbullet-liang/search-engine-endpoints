---
name: aggregate-search
description: 聚合十一家搜索引擎的匿名接口，一次调用把网页、图片、视频、热榜、联想、AI 回答、单页正文全部拉齐并规整成统一 JSON。当用户说「搜一下 XX」「帮我查资料」「聚合搜索」「多个引擎一起搜」「找几张图片」「搜图」「查热点/热搜」「AI 搜一下这个概念」「把搜索结果整理成 JSON」「抓一下这个网页的正文」「读一下这个 URL 的内容」，或需要给下游程序/模型提供结构化检索结果时触发。不适用于：需要登录态的搜索（微博/知乎登录后内容）、需要付费 Key 且无匿名通道的搜索 API（如博查 open API、秘塔 /api/v1/search）、纯站内搜索、需要真实浏览器的验证码页面、主机本身不可达的站点。
---

# 聚合搜索

把十一家搜索引擎的**匿名可达接口**收敛成一次调用、一份统一 JSON。

不解析页面外观，只取结构化字段；单引擎失败不影响整体输出。

## 快速开始

```bash
# 网页（神马 + Bing）
python3 scripts/search.py "量子计算"

# 图片（Bing + 360）
python3 scripts/search.py "猫" --kind image --limit 40

# 一次跑 web + image + video + hot
python3 scripts/search.py "量子计算" --kind bundle --out r.json

# AI 回答：秘塔（SSE）+ 元宝（SSR）两家并列
python3 scripts/search.py "什么是向量数据库" --kind ai --citations

# 英文检索：Bing + AnySearch（中文引擎对英文查询基本无结果）
python3 scripts/search.py "quantum computing" --engines bing,anysearch

# 单页正文：给一个 URL，拿回 title + content
python3 scripts/search.py --extract https://example.com --pretty
```

> AnySearch 的索引跟着**查询语言**走。中文查询会自动跳过这个引擎（详见下方「代价」）。

输出默认打到 stdout，`--out` 写文件，`--pretty` 缩进。

## 与常见的搜索技能包有什么不同

| 维度 | 常见形态 | 本技能 |
|---|---|---|
| 鉴权 | 需要 API Key（Serper / Tavily / Bing API / 秘塔官方 API），按次计费 | 十一家全是网页端匿名端点，**零密钥、零账号、零费用**；博查作为可选带 Key 引擎 |
| 覆盖 | 通常只包一家引擎 | 11 个引擎、6 种模态（web/image/video/ai/suggest/hot）+ 单页正文，一次调用并发 |
| 失败处理 | 单源失败即整体失败，或返回空数组让你自己猜 | **fail-soft**：失败写进 `engines[].error`，其余引擎结果照常返回 |
| 结果形态 | 各源字段各异，下游要为每个源写分支 | **统一 schema**，`rank / score / engine / engines / type` 恒在 |
| 去重 | 多数只把多个数组拼起来 | URL 规范化（去 utm/spm/尾斜杠/锚点）+ **RRF 融合**，多引擎命中自动上浮 |
| 异构源 | 只管 JSON 接口，HTML 源留给你 | 神马是 SSR HTML，脚本内部解析成同构 JSON，并剥离 `<em>` 高亮、剔除广告卡 |
| 视频详情 | 只给标题和链接 | 直链、封面、简介在搜索结果里给轻量字段；字幕由二次脚本现取（官方 CC 优先，没有则走必剪匿名 ASR），不撑大主结果 |
| AI 搜索 | 只给一段文本 | 秘塔给 `answer + thinking + citations[]`（30 字段，含 `refer_id` 对应正文角标） |
| 依赖 | requests + bs4 + lxml | **纯标准库**（`urllib` + `re`），Python 3.9+ 直接跑 |
| 可排查 | 出错只有一句 traceback | `--fresh` 看各引擎原始结果，`--debug` 带堆栈，`engines[]` 报每个引擎的耗时/条数/错误 |

### 它是怎么做到的

1. **先验证再封装**。每个端点都在真实匿名会话里跑通，记下可用性、参数语义、拒绝形态，再写适配器。
2. **把坑写进代码而不是文档**。B站必须先取 `buvid3`、神马普通 `/s?q=` 被 `cloud_ip_bl` 拒绝只能走 `/s/lite`、`page` 是唯一有效翻页参数且 5 页封顶、360 `list` 是累积集合必须按 `id` 去重、抖音联想缺 `Referer` 返回 0 字节、神马热搜少传五个参数就 500 —— 这些都在适配器里处理掉了。
3. **归一化放在合并层**。每个引擎只负责把自己的响应拆成最小字段集；判重、打分、字段互补统一在 `normalize.py` 做，新增引擎不用碰合并逻辑。

### 代价（它不适合什么）

- **覆盖不等于全互联网**：只有这十一家，百度/360/搜狗的网页结果页被验证码挡住，取不到；博查没有匿名通道（两个面都 401）；轻搜的主机从中国大陆出口完全不可达。
- **稳定性跟着对方前端走**：这些是网页端端点，随时可能改版失效。失效时 `engines[].error` 会如实报出，而不是静默返回空。
- **有 IP 级限流**：秘塔匿名连续 6–8 次会 429；神马高频也可能触发风控。这是配额问题，不是代码问题。
- **语料分语言**：神马、B站、抖音、秘塔、元宝是中文场景；英文检索用 `--engines bing,anysearch`。
- **AnySearch 的中文语料不可用**：同一个端点，英文查询返回 IBM/Wikipedia/NIST，中文查询返回裁判文书与 DOI 记录，`zone` 参数不改变这一点。所以适配器对含中日韩字符的查询直接返回空 —— 不是故障，是设计。


## 参数

| 参数 | 说明 |
|---|---|
| `--kind` | `web`（默认）/ `image` / `video` / `ai` / `suggest` / `hot` / `bundle` |
| `--engines` | 逗号分隔，默认全用。如 `bing,so360` |
| `--pages` | 每个引擎取几批（神马最多 5，Bing 图片每批 35 条） |
| `--limit` | 每类最多几条，0 = 不截断 |
| `--citations` | `ai` 类型额外拉取结构化引用（30 字段） |
| `--fresh` | 不跨引擎合并，按引擎原样返回（排查用） |
| `--timeout` | 单请求超时秒数，默认 15 |
| `--extract URL` | 改为抓取该 URL 的整页正文（AnySearch `/v1/extract`），输出 `{url,title,content}` |

## 输出格式

```json
{
  "query": "量子计算",
  "kind": "web",
  "took_ms": 4416,
  "count": 20,
  "engines": [
    {"id": "shenma", "ok": true, "count": 7,  "took_ms": 1100, "error": null},
    {"id": "bing",   "ok": true, "count": 10, "took_ms": 720,  "error": null}
  ],
  "items": [
    {
      "title": "量子计算-百度百科",
      "url": "https://baike.baidu.com/item/量子计算/11035661",
      "snippet": "遵循量子力学规律的计算模式",
      "site": "baike.baidu.com",
      "label": "百科",
      "date": null,
      "rank": 1,
      "score": 0.032787,
      "engine": "shenma",
      "engines": ["shenma", "bing"],
      "type": "web"
    }
  ]
}
```

`bundle` 模式把四类结果放在 `groups.web / groups.image / groups.video / groups.hot`，另给 `counts` 汇总。

### 各类 items 的字段

**web**：`title` `url` `snippet` `site` `label` `date`

**image**：`title` `image`（原图）`thumb` `page`（来源页）`width` `height` `format`

**video**：`title` `url` `cover`（封面直链）`desc`（简介，截 300 字）`author` `play` `duration`（原始「分:秒」）`duration_sec` `pubdate` `bvid` `detail`（二次取详情的命令）

**ai**：`question` `answer`（Markdown）`thinking`（思考链）`conversation`（会话链接）`resultId` `citations[]`
　　citations 每项：`title` `url` `snippet` `site` `date` `author` `authority` `refer_id`

**suggest**：`text`（B站另给 `highlight` 高亮片段）

**hot**：`rank` `title` `query` `hot` `cover`

### 合并规则

- 判重键：网页按 `url`（去协议、去 utm/spm 等追踪参数、去尾斜杠、去锚点），图片按原图地址，联想按文本
- 打分：RRF，`score = Σ 1/(60 + 该引擎内排名)`，多引擎同时命中的条目自然上浮
- 同一引擎内重复出现（360 图片是累积集合）只计一次分
- 字段补全：某一引擎缺的字段用其它引擎的补，不覆盖已有值；摘要取更长的那条

## 引擎矩阵（全部匿名，实测 2026-10-31）

| kind | 引擎 | 端点 | 单次 |
|---|---|---|---|
| web | `shenma` | `m.sm.cn/s/lite?q=&page=1..5` | 约 7–10 条/页 |
| web | `bing` | `cn.bing.com/search?q=` | 10 条（仅第 1 页） |
| web | `yuanbao` | `so.qq.com/isearch?query=&quick=1&page=1..6` | 19–35 条/页，6 页 |
| web | `anysearch` | `api.anysearch.com/v1/search`（POST） | ≤10 条，**仅英文查询** |
| web | `bocha`（可选） | `api.bochaai.com/v1/web-search`（Bearer） | `count` 条，需 `BOCHA_API_KEY` |
| image | `bing` | `cn.bing.com/images/async?q=&first=` | 25–35 条/批 |
| image | `so360` | `image.so.com/j?q=&pn=` | 累积集合，100+ 条 |
| image | `anysearch` | `api.anysearch.com/v1/search`（`tag=resource.image`） | ≤10 条，`content` 是图片直链 |
| video | `bilibili` | `api.bilibili.com/x/web-interface/search/type` | 47 条/页，上限 50 |
| ai | `metaso` | `metaso.cn/api/search/chat`（SSE） | 1 条答案 |
| ai | `yuanbao` | `so.qq.com/isearch?query=`（SSR + RSC flight） | 1 条答案 + 17 条引用 |
| suggest | `baidu` / `so360` / `yuanbao` / `bilibili` / `douyin` | 各家联想接口 | 10 条 |
| hot | `douyin` / `bilibili` / `shenma` | 各家榜单 | 48 / 10 / 30 条 |

## 已知失败与处理

| 现象 | 原因 | 处理 |
|---|---|---|
| `shenma` 返回 punish 壳 | 普通 `/s?q=` 按云 IP 段拉黑（`cloud_ip_bl`） | 只走 `/s/lite`，脚本已内置 |
| `metaso` 报 `Too Many Requests (code=429)` | 匿名 IP 级频次上限（连续 6–8 次触发） | 等几分钟再试；`search-result` 不受限 |
| `bing` web 只 10 条 | `first` 对外部客户端无效 | 需要更多结果换 `shenma` 或换关键词 |
| `baidu` suggest 偶发失败 | 并发时被限 | 单独重试，或 `--engines so360,bilibili` |
| 神马热搜返回 500 | 少传了 `request_sc`/`_chain`/`request_app`/`channel_name`/`q` | 脚本已用全参 |
| 抖音联想返回 0 字节 | 缺 `Referer` | 脚本已带 |
| `yuanbao` 答案为空 | 只用关键词查询（`量子计算`），AI 答案只对问句式（`量子计算是什么`）生成 | 换问句式，或读 `docs` 字段（网页结果照常有） |
| `yuanbao` 联想乱码 | 响应是 GBK，且是 `jsonp_1(<数组>,-1)` | 脚本已按 gbk 解 + `raw_decode` 只取第一个值 |

| `anysearch` 返回 0 条（中文查询） | 匿名档的中文语料只有裁判文书与 DOI，相关性不可用 | 设计如此：适配器对含 CJK 的查询直接跳过；换 `bing` / `shenma` / `yuanbao` |
| `bocha` 报 `BOCHA_API_KEY 未设置` | 博查两个面都要认证，没有匿名通道 | 去 open.bochaai.com 申请 key 并导出环境变量，否则不要把它放进 `--engines` |

所有引擎都是 fail-soft：失败只在 `engines[].error` 里体现，不影响其它引擎的结果。

## 字段准确性提醒

- 神马标题与摘要里的命中词被 `<em>` 包裹 —— 已剥离
- 神马广告卡（`cpc-card`）链接是 `adclick?disguise_click_url=`，已过滤
- B站 `duration` 是「分:秒」且秒不补零（`2398:14`），本技能同时给 `duration_sec`
- B站 `result` 混有 `type:"ketang"`（bvid 为空），已过滤
- AnySearch 的 `max_results` 静默封顶 10（传 11 或 50 都回 10 条）；业务错误是 HTTP 200 + `code:-1`，只有 `/v1/extract` 失败用 422
- AnySearch 图片结果的 `content` 是图片直链、`snippet` 是尺寸行，字段角色与网页搜索相反
- 抖音 `word_list` 实测 48–49 条，`position` 从 1 开始
- 神马 `data-total` 是匹配总数，不等于本页条数
- 元宝结果**不在 DOM 里**：DOM 是 `<template>` 占位，数据在 `self.__next_f.push([1,"…"])` 的 RSC flight 流；`28:T8738,` 的长度是十六进制字节数
- 元宝命中词被 U+E40A/U+E40B 包裹；`base_info.url` 是内部文档 id，真链接在 `sup_url` / `h5_url`

## B站视频详情（二次请求）

搜索只返回轻量字段（标题 / 封面 / 简介 / 时长 / 播放量）。视频直链带时效、字幕动辄几千行，全塞进搜索结果会让 JSON 膨胀到几 MB —— 所以详情单独一个脚本按需取：

```bash
python3 scripts/bili_detail.py BV1eN4y1w7SS            # 直链 + 封面 + 简介 + 官方字幕
python3 scripts/bili_detail.py BV1eN4y1w7SS --asr      # 没有官方字幕时，走必剪匿名 ASR
python3 scripts/bili_detail.py BV1eN4y1w7SS --page 2   # 多 P 视频取第 2 P
```

输出：

```json
{
  "bvid": "BV1eN4y1w7SS", "aid": 0, "cid": 0,
  "title": "...", "desc": "...", "cover": "https://i0.hdslb.com/...",
  "duration": 1073, "owner": "...", "pubdate": 0,
  "pages": [{"page": 1, "cid": 0, "part": "...", "duration": 1073}],
  "has_subtitle": false,
  "streams": {
    "quality": 32,
    "accept": ["高清 1080P60", "高清 1080P", "..."],
    "video": [{"id": 32, "codec": "avc1.640033", "width": 1920, "height": 1080,
               "bandwidth": 433188, "url": "https://upos-....bilivideo.com/....m4s?...", "backup": null}],
    "audio": [{"id": 30216, "codec": "mp4a.40.2", "bandwidth": 65999, "url": "...", "backup": null}],
    "durl": []
  },
  "subtitles": {
    "source": "bcut",
    "lan": "zh", "lan_doc": "必剪自动识别",
    "cues": [{"from": 0.5, "to": 2.1, "text": "..."}]
  },
  "note": "直链带时效，播放前请现取"
}
```

### 字幕的两条路

1. **官方 CC**：`player/v2` → `subtitle.subtitles[]` → 取 `subtitle_url`（JSON，`body[].from/to/content`）。优先选 `lan` 以 `zh` 开头的轨。
2. **必剪匿名 ASR**（无官方字幕时，`--asr` 开启）：下载最低码率音频流 → ffmpeg 转 16k 单声道 mp3 → 必剪 `rubick-interface` 五步（create → 分片 PUT 取 Etag → complete → task → 轮询 result）→ `utterances[]` 转成同结构的 `cues`。

`source` 字段会明确写 `official` 还是 `bcut`，不会把 ASR 结果冒充官方字幕。

### 几个要注意的点

- **`--max-audio` 默认 1800 秒**：超长音频会被拒绝，这是对 ASR 服务的保护（一个 40 小时的合集上传上去既慢又不礼貌）。确实需要时手动放大。
- **直链有时效**（`deadline` 参数，通常几小时），存下来隔天再播会 403。要缓存就缓存 `bvid`，播放前重新调一次。
- **下载用 ffmpeg 直拉**，带页面级 `Referer: https://www.bilibili.com/video/<bvid>/`。用裸 urllib 抓 CDN 偶发 403 —— 防盗链校验的就是页面 Referer。
- **必须带 `buvid3`**：`view` / `playurl` / `player` 三个接口在没有 cookie 时返回 412，脚本会先访问一次首页取。

## 扩展新引擎

在 `scripts/engines.py` 里加一个函数 `def xxx(query, pages=1, limit=50, timeout=12, **kw) -> list[dict]`，返回统一字段的 list，再注册进 `WEB` / `IMAGE` / `VIDEO` / `AI` / `SUGGEST` / `HOT` 中对应的表即可。合并与打分不需要改。

## 免责

接口均为公开可访问的网页端端点，未绕过鉴权、未使用账号凭证。请把请求频率控制在人工使用量级，遵守各站点服务条款。端点随对方改版可能失效，`engines[].error` 会如实反映。
