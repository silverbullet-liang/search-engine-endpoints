# 元宝搜索（so.qq.com）

**结论：匿名可用，两个端点，零密钥零登录。**
搜索是纯服务端渲染：`GET /isearch?query=&quick=1` 直接返回结果页，数据以 Next.js **RSC flight** 的形式藏在 HTML 的 `self.__next_f.push([1,"..."])` 里。DOM 里看到的是 `<template>` 占位，真实内容全在那串 flight 文本中。联想是另一条 JSONP + **GBK** 的老接口。

| 路径 | 实测 | 说明 |
|---|---|---|
| `GET /isearch?query=<kw>&quick=1` | 200，约 350–420 KB | **可用**，AI 答案 + 来源 + 图文 + 相关搜索 |
| `GET /isearch?query=<kw>&quick=1&page=2` | 200，约 210 KB | **可用**，真分页（与第 1 页重合 ≤2 条） |
| `GET /isearch?...&page=10` | 200，约 63 KB | 空结果，上限约 6–8 页 |
| `GET sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<kw>&m=<cb>` | 200，424 B | **可用**，联想（JSONP + GBK） |
| `POST lizhiassistant.search.qq.com/browser_aimode/aimode/session_list_page` | 200 | 会话列表。body 需 `uid` + `verify{salt,timestamp,sign}` 签名 |
| `POST .../browser_aimode/aimode/query_new` | — | 前端实际搜索接口，签名算法未公开（见第 5 节） |

---

## 1 · 搜索 `GET /isearch`

### 请求方式

```http
GET https://so.qq.com/isearch?query=<关键词>&quick=1&page=<1..6>
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36
```

**不需要 Cookie、不需要签名。** 首次响应会下发 `cuid=…`，但不带也照常返回结果。

### 参数

| 参数 | 必需 | 实测行为 |
|---|---|---|
| `query` | 是 | 关键词，UTF-8 URL 编码 |
| `quick=1` | 建议 | 快速模式；不带也出结果，但 AI 答案生成与否取决于查询形态 |
| `page` | 否 | 1–6 有效，`page=10` 返回空结果；`pn` 无效（返回 0 字节） |
| `sessiontime` / `sourceid` / `bddn` / `brnd` | — | 前端跳转时带上的链路参数，可省 |

### 请求示例

```bash
curl -sS 'https://so.qq.com/isearch?query=%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97%E6%98%AF%E4%BB%80%E4%B9%88&quick=1' \
  -H 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36' \
  -o yb.html
```

### 返回结构

HTTP 200 + HTML。结果不在 DOM 里，而在 flight 流：

```html
<script>self.__next_f.push([1,"28:T8738,{\"base_info\":{\"classid\":\"81208005\",…"])
</script>
```

把全部 `self.__next_f.push([1,"…"])` 的字符串拼起来、反转义，得到一条 flight 文本，里面有：

- `<id>:T<hex_len>,<JSON片段>` —— 文本块，真实数据（`T` 后面的长度是十六进制字节数）
- `<id>:<JSON>` —— 普通 RSC 行

其中含有两类数据，按查询形态二选一：

| 查询形态 | 例子 | 返回 |
|---|---|---|
| 问句式 | `量子计算是什么` | AI 答案（`longanswer`）+ 17 条来源 + 6 条图文 + 5 条相关搜索 |
| 关键词式 | `量子计算` | 只有网页/图文结果（19 条），无 AI 答案 |

### 返回示例（AI 答案型，节选真实数据）

```json
{
  "base_info": {
    "classid": "81208005",
    "classtag": "MULTIHIT.YOUZHIWENDA.81208005",
    "longanswer": "\n量子计算是一种**遵循量子力学规律、利用量子比特进行信息处理的全新计算模式**，与传统计算机（经典计算）有本质区别。\n\n**核心区别：**\n…",
    "shortanswer": "",
    "title": "量子计算是什么意思",
    "tplid": "40_249",
    "url": "doc_lizhi_yuanbao_nearline_v23cb31b43d00ce90eefbf82a1be4dd830"
  },
  "data": {
    "answer_id": "deb95d77b4ae5554b0d57677e8324b34_1793472913",
    "display_type": "hunyuan",
    "debug_model": "元宝api",
    "fake_search_doccnt": 20,
    "gen_time": "1793472913",
    "session_id": "yuanbao_nearline_v2_b055d14a-2634-4e8e-9c3f-1109eb539634",
    "sup_list": [
      {
        "sup_num": "1",
        "sup_title": "祖冲之三号：让“计算”不走寻常路",
        "sup_url": "https://www.kepuchina.cn/article/articleinfo?business_type=100&ar_id=560392",
        "sup_source": "www.kepuchina.cn",
        "sup_passage": "什么是量子计算 量子计算是一种基于量子力学原理的新型计算模式,…",
        "sup_date": "",
        "sup_passage_score": 0
      }
    ],
    "extend_docs": {
      "doc_list": [
        {
          "content": "什么是量子计算，什么是量子计算机",
          "datetime": "2025-11-15",
          "h5_url": "https://news.html5.qq.com/article?tabId=0&tagId=0&docId=8218263443315435842&showAttach=0&ch=999892",
          "image": "http://qqpublic.qpic.cn/qq_public/0/28-…",
          "ext": { "cid": "8218263443315435842", "res_type": "qieimagetext" }
        }
      ]
    },
    "extend_queries": {
      "version": "Hunyuan13B",
      "query_list": [
        { "query": "量子计算需要多少钱一台？" },
        { "query": "量子计算机的十大误区是什么？" }
      ]
    },
    "steps": {
      "step": [
        {
          "answer_summary_exp": "量子计算是一种遵循量子力学规律的全新计算模式，其核心区别在于<highlight>…</highlight>。",
          "answer_summary_module_exp": "<summary-module>…"
        }
      ]
    }
  }
}
```

### 字段表

**`base_info`**

| 字段 | 说明 |
|---|---|
| `longanswer` | **AI 答案正文，Markdown**，带 `**加粗**`、列表、脚注角标 |
| `shortanswer` | 短答案，多数为空 |
| `title` | 生成时的改写标题（可能与你输入的 query 不同） |
| `url` | 内部文档 id，形如 `doc_lizhi_yuanbao_nearline_v…`，不是可访问链接 |
| `classid` / `classtag` / `tplid` | 分类与模板标识 |

**`data.sup_list[]`（引用来源）**

| 字段 | 说明 |
|---|---|
| `sup_num` | **角标编号**，与 `longanswer` 里的 `[n]` 对应 |
| `sup_title` | 来源标题 |
| `sup_url` | 来源链接 |
| `sup_source` | 来源站点域名 |
| `sup_passage` | 被引用的原文片段 |
| `sup_date` | 日期，常为空 |
| `sup_passage_score` | 片段匹配分，实测为 0 |

**`data.extend_docs.doc_list[]`（图文结果）**

| 字段 | 说明 |
|---|---|
| `content` | 标题/摘要文本 |
| `h5_url` / `url` | 落地页 |
| `image` | 配图（`qqpublic.qpic.cn`） |
| `datetime` | 日期 |
| `ext` | 扩展：`cid` / `res_type`（`qieimagetext` 等）/ 视频的 `vid` `video_duration` 等 |
| `source` | `{icon, name}` 站点信息（部分条目有） |

**`data.extend_queries.query_list[]`** —— 相关搜索，`{query}`

**`data.steps.step[]`** —— 推理步骤，`answer_summary_exp`（含 `<highlight>` 标签）与 `answer_summary_module_exp`

**`data` 的其它可用字段**

| 字段 | 说明 |
|---|---|
| `session_id` | 会话 id，`yuanbao_nearline_v2_<uuid>` |
| `answer_id` | 答案 id |
| `fake_search_doccnt` | 检索文档数（实测 20） |
| `display_type` / `debug_model` / `model_type` | `hunyuan` / `元宝api` |
| `head_video` | 顶部视频卡片 |
| `entity_infos` | 实体提示，`{entity_idx, entity_type, search_query, text}` |

### 提取代码

```python
import json, re

FLIGHT = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')

def flight_text(html):
    raw = "".join(FLIGHT.findall(html))
    return json.loads('"' + raw + '"')          # 反转义

def object_at(text, i):
    """text[i]=='{'，做括号配对（考虑字符串转义）拿到完整 JSON。"""
    depth = inq = esc = False
    depth = 0
    for k in range(i, len(text)):
        c = text[k]
        if inq:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': inq = False
            continue
        if c == '"': inq = True
        elif c == "{": depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0: return text[i:k + 1]

def parse(html):
    t = flight_text(html)
    i = t.find('{"base_info"')
    return json.loads(object_at(t, i)) if i >= 0 else None
```

### 陷阱

1. **结果不在 DOM 里**。用选择器抓 `<li class="js-result-card-data">` 只能拿到 `<template>` 占位，内容是后续 flight chunk 推的。必须解 RSC 流。
2. **`T` 块的长度是十六进制**：`28:T8738,` 表示后面 0x8738 = 34616 字节的文本，不是字符数。
3. **命中词被私用区字符包裹**：`\ue40a量子计算\ue40b`（U+E40A / U+E40B），与 Bing 的 U+E000 同类，需剥离。
4. **AI 答案只对问句式查询生成**。`量子计算` 没有答案，`量子计算是什么` 才有 —— 不是接口不稳定。
5. **`url` 字段有两套**：`base_info.url` 是内部文档 id，`sup_url` / `h5_url` 才是真链接。
6. **`page` 之外的分页参数静默失败**：`pn=2` 返回 0 字节，不报错。

---

## 2 · 联想 `GET sor.html5.qq.com/api/getsug`

### 请求方式

```http
GET https://sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<关键词>&m=<jsonp回调名>
Referer: https://so.qq.com/
```

### 返回示例（真实，已按 GBK 解码）

```javascript
jsonp_1(["量子",["量子密信","量子资源网","量子战队","量子计算","量子纠缠","量子理论","量子领域是什么概念","量子特攻","量子宇宙","量子纠缠与心灵感应"],["0;3;0;0","1;15;0;0",…],["","","",…],["0"],"","suglabId_1",{"SessionId":"07beb7a0ab78e1d183a1355da32672e2"},-1)
```

### 结构

| 位置 | 内容 |
|---|---|
| `[0]` | 原 query |
| `[1]` | **建议词数组**（10 条） |
| `[2]` | 每条的类型权重串，形如 `0;3;0;0` |
| `[3]` | 附加标记，多为空串 |
| `[4]` | 固定 `["0"]` |
| `[6]` | `{"SessionId": "…"}` |
| 末尾 `-1` | **不是 JSON 的一部分**，解析时要丢掉 |

### 陷阱

1. **响应是 GBK**，不是 UTF-8。直接 `.decode("utf-8")` 会得到一堆乱码 `Դ`、`ս`。
2. **JSONP 不是单个 JSON 值**：整体是 `jsonp_1(<数组>,-1)`，末尾多一个 `,-1`。要用 `JSONDecoder().raw_decode()` 只解第一个值，或按第一个 `]` 截断。
3. 回调名 `m` 任意，服务端会原样包回来。

```python
import json, urllib.request
url = ("https://sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult"
       "&key=%E9%87%8F%E5%AD%90&m=jsonp_1")
raw = urllib.request.urlopen(urllib.request.Request(
    url, headers={"Referer": "https://so.qq.com/"}), timeout=10).read()
text = raw.decode("gbk")                      # 关键：GBK
data, _ = json.JSONDecoder().raw_decode(text, text.find("(") + 1)
words = data[1]                               # 10 条建议词
```

---

## 3 · 普通结果型（无 AI 答案）

问句式以外的查询，`base_info` 不存在，flight 里是搜狗的结果对象，层级不固定：

```json
{
  "title": "中国量子计算有多强？0.01秒解决亿亿亿变量方程，它是怎么做到的？",
  "url": "https://ldvideo.qq.com/videoURL/3521423/?appid=&cid=…",
  "dynAbstract": "量子计算是一种遵循量子力学规律调控量子信息单元进行计算的新型计算模式。…",
  "docID": "70000025_093609e3adb019ah",
  "pv": 114753,
  "secDuration": 0,
  "baikeUrl": "https://baike.sogou.com/m/videoList?lid=7700328&…"
}
```

处理方法：按深度 0 切出 flight 里的顶层 JSON 块，逐个 `json.loads`，递归收集同时含 `title` 与 `url` 的对象（见 `scripts/yuanbao.py` 的 `_top_blocks` / `_walk_docs`）。

---

## 4 · 反爬与运行时

| 机制 | 位置 | 说明 |
|---|---|---|
| `newanti/uigs` + `newanti/approve` | `so.qq.com/newanti/*` | 腾讯 UIGS 风控，页面加载时自动打点，返回 12 字节。不通过会跳验证页 |
| `snowflake.qq.com/ola/v2` | 前端埋点 | 与搜索无关 |
| `h.trace.qq.com/kv`、`aegis` | 前端埋点 | 与搜索无关 |

直接用 `curl` 取 `/isearch` 不需要过 UIGS（实测 200），说明这条路径没有挂验证。

---

## 5 · 内部业务接口（未逆向完成，仅记录）

浏览器里实际发搜索请求的域名是：

```http
POST https://lizhiassistant.search.qq.com/browser_aimode/aimode/<action>
Content-Type: application/json
Referer: https://so.qq.com/

{"uid":"cuid_AAEzS4OBXgAAABWd2Sy5AwAAbgQ=","page":1,"page_size":20,
 "verify":{"salt":"37c16ee4d899bf3f6fc7817893b90711","timestamp":1794405516,
           "sign":"e483c61c8d45d43d0c686ab6a23db9cb0c4684f3fb575128078dfff68a629c0a7…"}}
```

- `uid` 来自 Cookie `cuid`，格式为 `cuid_<base64>`
- `verify` 三件套：`salt`（32 hex）、`timestamp`（秒）、`sign`（约 122 hex，长度不是 SHA-256 的 64，更像 1024-bit RSA 的十六进制签名）
- 签名算法在前端 chunk 里以 `generateAuthSign(query)` 形式被调用，实现未在已下载的 chunk 中暴露

已实测可匿名调用的只有 `session_list_page`（返回空列表），搜索本身走的是 `/isearch` 的 SSR 路径。**因此本文不提供该签名的构造方式** —— 用不上，也没必要。

---

## 6 · 能拿到什么

| 需要 | 从哪取 |
|---|---|
| AI 答案（Markdown） | `base_info.longanswer` |
| 答案引用的来源（带角标） | `data.sup_list[]`，`sup_num` 对应正文 `[n]` |
| 网页/图文结果 | `data.extend_docs.doc_list[]`；无答案型走第 3 节 |
| 相关搜索 | `data.extend_queries.query_list[]` |
| 检索了多少文档 | `data.fake_search_doccnt` |
| 联想补全 | `sor.html5.qq.com/api/getsug` |

---

## 免责声明

本文仅记录公开可访问的 HTTP 端点与真实响应，用于互通与可访问性研究，不含抓取工具。所有请求均为匿名，未绕过验证、未使用账号凭证。请把请求频率控制在人工使用量级，遵守站点服务条款。接口随前端改版可能失效。
