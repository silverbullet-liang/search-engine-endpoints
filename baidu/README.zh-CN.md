# 百度搜索（baidu.com）

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

> **结论**：4 个端点里只有输入联想可用。`sugrec` 返回纯 JSON（UTF-8），`su` 返回 JSONP（GBK，需剥回调并按 GBK 解码）；Web 结果页 `/s` 对 curl 302 到 `wappass` 图形验证码（同一 URL 在真实浏览器 200）；图片接口 `search/acjson` 对 curl 返回 200 + `{"antiFlag":1,"message":"Forbid spider access"}` 拒绝 JSON。风控判定对象是客户端环境，不是 IP。本文全部内容来自 2026-10-25 实测。

## 端点总表（2026-10-25 实测）

| 端点 | 协议 | curl | 真实浏览器 |
|---|---|---|---|
| `GET https://www.baidu.com/s?wd=` | HTML | **302 → 验证码** | **200 正常结果** |
| `GET https://image.baidu.com/search/acjson` | JSON | **200 但拒绝** | 响应体未取得¹ |
| `GET https://www.baidu.com/sugrec?prod=pc&wd=` | JSON | **200 可用** | 可用 |
| `GET https://suggestion.baidu.com/su?wd=&cb=` | JSONP（GBK） | **200 可用** | 可用 |

¹ 该接口在 headless 浏览器里响应体为空（`len=0`）；首屏图片由服务端渲染在 HTML 里，接口只用于翻页。本仓库不记录获取正常响应的规避方式。

百度是本仓库三家里唯一「Web 结果页在真实浏览器里可用」的——风控判定对象是客户端环境（TLS / HTTP2 指纹、浏览器行为特征），不是 IP：同一台机器、同一个出口 IP，只是换了客户端，结果就不同。

## 端点 1：Web 搜索 `/s`

### 请求方式

```http
GET https://www.baidu.com/s?wd=<query>&ie=utf-8
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `wd` | 是 | 查询词，URL 编码 |
| `ie` | 否 | 输入编码，`utf-8` 或 `gbk` |
| `rn` | 否 | 每页条数。**未验证**：本次环境未取得结果页，无法确认语义 |
| `pn` | 否 | 起始偏移。**未验证**，原因同上 |
| `tn` | 否 | 结果页模板，如 `baiduhome_pg`、`index`。未验证 |
| `rsv_spt` / `f` / `rsv_pq` | 否 | 内部标记，未见影响 |

`rn` / `pn` 这类分页参数没有实测结论——拿不到正常结果页就不写，这是本仓库的规矩。

### 请求示例

curl：

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://www.baidu.com/s?wd=test'
```

python：

```python
import requests

resp = requests.get(
    "https://www.baidu.com/s",
    params={"wd": "test"},
    allow_redirects=False,  # 不跟随跳转，先看是不是 302
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
if resp.status_code == 302 and "wappass.baidu.com" in resp.headers.get("Location", ""):
    print("blocked: captcha redirect")  # 外部 HTTP 客户端的常态
```

### 返回示例（真实数据节选）

外部 HTTP 客户端拿到 **302**（不是结果页）：

```http
HTTP/1.1 302 Found
Location: https://wappass.baidu.com/static/captcha/tuxing_v2.html?&logid=8955532809027633370
          &ak=c27bbc89afca0463650ac9bde68ebe06
          &backurl=https%3A%2F%2Fwww.baidu.com%2Fs%3Fwd%3Dtest
          &ext=x9G9QDmMXq%2FNo87gjGO0P3dtEn33CQi4lxdPt6U…
          &signature=2d587565ad3cdea241df38605aec4664
          &timestamp=1792895283
Content-Type: text/html; charset=utf-8
```

响应体 416 字节：

```html
<a href="https://wappass.baidu.com/static/captcha/tuxing_v2.html?&amp;logid=…">Found</a>.
```

`tuxing_v2` 是图形验证码页。

同一 URL 在真实浏览器里：

```
location.href      https://www.baidu.com/s?wd=test
document.title     test_百度搜索
body.scrollHeight  3232
body.innerText     "百度一下 百度首页设置登录 网页 图片 资讯 视频 笔记 地图 贴吧 文库 更多 搜索工具 相关搜索 test的用法和搭配 …"
```

**结论：同一个 URL，curl 302 到验证码，浏览器 200 正常返回结果。**

### 字段表

`Location` 的参数含义（按字面推断，未验证）：

| 字段 | 说明 |
|---|---|
| `logid` | 请求日志 ID |
| `ak` | 应用标识（固定值） |
| `backurl` | 验证后回跳地址 |
| `ext` | 加密上下文 |
| `signature` | 签名 |
| `timestamp` | 秒级时间戳 |

### 陷阱

1. **302 的 `Location` 每次都不同**（`logid`、`ext`、`signature`、`timestamp` 变化），不可复用。
2. 页面需要 JS 才能完整渲染（浏览器里 `scrollHeight` 3232，含异步模块），纯 HTML 解析即便拿到响应也不完整。
3. 想稳定取百度搜索结果，唯一正当路径是官方 API（百度智能云千帆 / 搜索开放平台），不是这个端点。
4. 本文档不提供任何「让 curl 变成浏览器」的方法。

## 端点 2：图片搜索（JSON）`search/acjson`

### 请求方式

```http
GET https://image.baidu.com/search/acjson?tn=resultjson_com&word=<query>&pn=<offset>&rn=30&gsm=<hex>
```

### 请求头

浏览器内观测到的请求头：

```http
User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/156.0.8078.47 Safari/537.36
Referer: https://image.baidu.com/search/index?tn=baiduimage&word=%E7%8C%AB
Accept: application/json, text/plain, */*
```

响应头（值得注意的两条）：

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://image.baidu.com
Access-Control-Allow-Credentials: true
Bdqid: 7cc748a2122f5c47
Lid: 7cc748a2122f5c47
```

`Access-Control-Allow-Origin` 被锁定为 `https://image.baidu.com`，所以**跨域页面无法直接读这个接口**（CORS 会拦），只能在同源页面内调用。

### 参数

| 参数 | 必填 | 实测说明 |
|---|---|---|
| `tn` | 是 | 固定值 `resultjson_com`，决定返回 JSON |
| `word` | 是 | 查询词，URL 编码 |
| `pn` | 是 | 起始偏移。浏览器实测只对 `pn=30`、`pn=60` 发请求（首屏是服务端渲染，不调接口） |
| `rn` | 否 | 每页条数，实测固定 `30` |
| `gsm` | 否 | 分页标记，**实测等于 `pn` 的十六进制**：`pn=30 → 1e`、`pn=60 → 3c`。两例吻合，未见其它取值说明 |
| `ie` | 否 | 编码，`utf-8` |
| `fp` | 否 | 固定 `result` |
| `fr` | 否 | 空串 |
| `ala` | 否 | `0` |
| `applid` | 否 | 19 位会话级应用 ID，由页面生成（每次会话不同） |
| `nojc` | 否 | `0` |
| `newReq` | 否 | `1` |
| `ipn` / `ct` / `queryWord` | 否 | 历史参数，`rn=30` 场景下可省略（实测仍返回拒绝响应，未验证正常场景） |

浏览器实际发出的完整 URL（观测值，`applid` 每次不同）：

```
https://image.baidu.com/search/acjson
  ?tn=resultjson_com&word=%E7%8C%AB&ie=utf-8&fp=result&fr=&ala=0
  &applid=8964688226984249294
  &pn=30&rn=30&nojc=0&gsm=1e&newReq=1
```

### 请求示例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.baidu.com/' \
  'https://image.baidu.com/search/acjson?tn=resultjson_com&word=%E7%8C%AB&pn=30&rn=30&gsm=1e'
```

python：

```python
import requests

resp = requests.get(
    "https://image.baidu.com/search/acjson",
    params={"tn": "resultjson_com", "word": "猫", "pn": 30, "rn": 30, "gsm": "1e"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://image.baidu.com/",
    },
)
data = resp.json()  # HTTP 200，但内容可能是拒绝
if data.get("antiFlag") == 1:
    # antiFlag=1 必须当失败处理：{"antiFlag":1,"message":"Forbid spider access",...}
    raise RuntimeError(data.get("message"))
```

### 返回示例（真实数据节选）

外部客户端（curl）得到 **HTTP 200 + 拒绝 JSON**，83 字节：

```json
{"antiFlag":1,"message":"Forbid spider access","bfe_log_id":"10155720265341393354"}
```

在 headless 浏览器（`HeadlessChrome/156` UA）里，同一个请求返回 **200 且响应体为空**（`len=0`）。

这两种表现都是拒绝，不是「参数不对」：换成浏览器 UA、补 `applid`、改 `gsm` 都不会变成正常结果。正常结果只会在被认可的真实浏览器会话里出现，本仓库不记录获取它的方式。

### 字段表

| 字段 | 说明 |
|---|---|
| `antiFlag` | `1` = 命中反爬。**这是关键判据**：HTTP 200 但内容不是结果 |
| `message` | `Forbid spider access`，服务端明示拒绝 |
| `bfe_log_id` | 请求追踪 ID，反馈问题时可提供 |

### 陷阱

1. **首屏不走这个接口。** 浏览器打开 `/search/index?tn=baiduimage&word=` 时，首屏图片由服务端渲染进 HTML；接口从 `pn=30` 才开始用。所以「接口」与「页面结构」是两套数据源。
2. **`antiFlag` 必须当失败处理。** 任何只判断 `status == 200` 的客户端都会把拒绝当成功。
3. `gsm` 与 `pn` 的十六进制对应是可验证的规律（两个样本：`30 → 1e`、`60 → 3c`），但未做穷举验证，不要据此构造非常规偏移。
4. CORS 锁定同源，跨域页面拿不到（这是服务端的正常配置，不是 bug）。
5. 未验证：`rn` 上限、`pn` 上限、`gsm` 缺失时的行为、是否有尺寸/颜色过滤器参数。本次环境没有拿到正常响应，这些一律不写。

## 端点 3：输入联想 `sugrec`（JSON）

### 请求方式

```http
GET https://www.baidu.com/sugrec?prod=pc&wd=<typed>&ie=utf-8
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `prod` | 是 | 固定 `pc`（PC 端） |
| `wd` | 是 | 已输入文本 |
| `ie` | 否 | 编码，`utf-8` |

### 请求示例

curl：

```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://www.baidu.com/sugrec?prod=pc&wd=cat'
```

python：

```python
import requests

resp = requests.get(
    "https://www.baidu.com/sugrec",
    params={"prod": "pc", "wd": "cat"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
sugs = [item["q"] for item in resp.json().get("g", [])]  # 10 条建议文本
```

### 返回示例（真实数据节选）

`Content-Type: text/plain; charset=UTF-8`，1385 字节：

```json
{
  "q": "cat",
  "p": false,
  "g": [
    { "type": "sug", "sa": "s_1", "q": "catch",      "no_ai_sug": false },
    { "type": "sug", "sa": "s_2", "q": "catia软件",   "no_ai_sug": false },
    { "type": "sug", "sa": "s_3", "q": "cat怎么读音", "no_ai_sug": false },
    { "type": "sug", "sa": "s_4", "q": "cat中文翻译", "no_ai_sug": false }
    …共 10 条
  ],
  "slid": "…",
  "queryid": "…"
}
```

### 字段表

| 字段 | 说明 |
|---|---|
| `q` | 回显输入 |
| `p` | 布尔，语义未验证（样本恒 `false`） |
| `g` | 建议数组，固定 10 条 |
| `g[].q` | 建议文本 |
| `g[].type` | 样本恒 `sug` |
| `g[].sa` | 埋点标识 `s_1`…`s_10`，无业务含义 |
| `g[].no_ai_sug` | 布尔，是否抑制 AI 建议，样本恒 `false` |
| `slid` / `queryid` | 会话 / 查询 ID |

优点：纯 JSON、UTF-8、字段规整。缺点：建议文本**不带高亮**，无法知道匹配了哪几个字。

### 陷阱

1. 固定返回 10 条，无 `count` 参数（未验证其它参数能否改条数）。
2. 建议文本无高亮标记；需要高亮位置时两个联想端点都拿不到。
3. 空输入行为未测——不写未验证的结论。

## 端点 4：输入联想 `su`（JSONP / GBK）

### 请求方式

```http
GET https://suggestion.baidu.com/su?wd=<typed>&cb=<callback>
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `wd` | 是 | 已输入文本 |
| `cb` | 否 | 回调函数名（未验证省略时的默认值） |

### 请求示例

curl：

```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://suggestion.baidu.com/su?wd=cat&cb=cb' | iconv -f gbk -t utf-8
```

python：

```python
import json, re, requests

resp = requests.get(
    "https://suggestion.baidu.com/su",
    params={"wd": "cat", "cb": "cb"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
text = resp.content.decode("gbk")                   # 内容按 GBK 解码，别用 UTF-8（否则中文乱码）
inner = re.match(r"^cb\((.*)\);$", text, re.S).group(1)  # 剥掉 cb( 与 );
inner = re.sub(r"([{,])(\w+):", r'\1"\2":', inner)  # 裸键名补引号
sugs = json.loads(inner)["s"]                        # 这才是合法 JSON，10 条
```

### 返回示例（真实数据节选）

`Content-Type: text/javascript; charset=gbk`，160 字节：

```javascript
cb({q:"cat",p:false,s:["catch","cat中文翻译","catia软件","cat怎么读音","category","catch up","cater","catalog","catalogue","cathy"]});
```

### 字段表

| 字段 | 说明 |
|---|---|
| `cb(...)` | 回调名即请求里的 `cb` 参数（未验证省略时的默认值） |
| `q` | 回显输入 |
| `p` | 布尔，样本恒 `false` |
| `s` | 建议字符串数组，10 条 |

### 陷阱

1. **这不是合法 JSON**：键名没有引号，外层是函数调用。解析前必须：剥掉 `<cb>(` 与 `);`；把裸键名补引号（或直接用 `json5` / 正则提取）；内容按 **GBK** 解码，别用 UTF-8（否则中文全是乱码）。
2. 固定 10 条，无 `count` 参数。
3. `suggestion.baidu.com/robots.txt` 返回 **302**，跳转到 `http://www.baidu.com/search/error.html`——该子域没有独立规则文件，适用父域约束。

## 合规状态（robots.txt）

`https://www.baidu.com/robots.txt` 共 165 行，16 个 `User-agent` 段，末尾是通配段：

```
User-agent: *
Disallow: /
```

`https://image.baidu.com/robots.txt` 共 50 行，15 个 `User-agent` 段。注意它给具名爬虫的是 `Allow: /`：

```
User-agent: Baiduspider
Allow: /
Disallow: /pcdutu
…

User-agent: *
Disallow: /
```

两条必须看清：

1. 对**具名**搜索引擎爬虫基本全站放行；
2. 对**通配代理**（也就是任何未报名的客户端）是 `Disallow: /`，全站禁止。

所以「百度允许抓取」这句话只对被认可的爬虫成立。第三方程序属于通配，落在 `Disallow: /` 之内。

## 免责声明

- 与百度 / 北京百度网讯科技无任何关联，未获授权或背书。
- 不提供采集工具，不提供绕过 `wappass` / `antiFlag` 验证的方法，不提供指纹或 IP 伪装方法。
- 端点无版本、无 SLA；数值带实测日期，环境不同结论可能不同（尤其风控相关结论）。
- 完整边界见仓库根目录 [NOTICE.md](../NOTICE.md)。
