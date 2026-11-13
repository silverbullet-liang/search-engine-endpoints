# 360 搜索（so.com）

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

> **结论**：3 个端点里 2 个可用。图片接口 `image.so.com/j` 是本仓库四家引擎里唯一能直接取到结构化图片数据的 JSON 接口（22 个顶层键、38 个结果字段；`pn` 是「已加载条数」而非页码，`list` 是累积集合，`rn` 被忽略）；输入联想 `sug.so.360.cn/suggest` 返回 10 条纯文本建议；Web 结果页 `/s` 对 curl **和真实浏览器**都 302 到 `qcaptcha` 验证码。本文全部内容来自 2026-10-25 实测。

## 端点总表（2026-10-25 实测）

| 端点 | 协议 | 状态 | 说明 |
|---|---|---|---|
| `GET https://www.so.com/s?q=` | HTML | **302 → 验证码** | 非浏览器客户端被导向 `qcaptcha.so.com` |
| `GET https://image.so.com/j?q=&pn=&rn=&src=srp` | JSON | **200 可用** | 本仓库四家里唯一可直接取到图片结构化数据的接口 |
| `GET https://sug.so.360.cn/suggest?word=` | JSON | **200 可用** | 10 条纯文本建议 |

## 端点 1：Web 搜索 `/s`

### 请求方式

```http
GET https://www.so.com/s?q=<query>
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

（实测使用的请求头，记录用，非「推荐值」。）

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `q` | 是 | 查询词，URL 编码 |
| `src` | 否 | 来源标记。被风控跳转时服务端会写入 `src=captcha` |
| `pn` | 否 | 页码。**未验证**：本次环境未取得正常结果页，无法确认语义 |
| `ie` | 否 | 编码，`utf-8` |

### 请求示例

curl：

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.so.com/' \
  'https://www.so.com/s?q=test'
```

python：

```python
import requests

resp = requests.get(
    "https://www.so.com/s",
    params={"q": "test"},
    allow_redirects=False,  # 不跟随跳转，先看是不是 302
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
if resp.status_code == 302 and "qcaptcha.so.com" in resp.headers.get("Location", ""):
    print("blocked: qcaptcha redirect")  # 真实浏览器同样被拦
```

### 返回示例（真实数据节选）

本次环境（curl 与真实浏览器一致）返回 **302**，不是结果页：

```http
HTTP/1.1 302 Found
Location: http://qcaptcha.so.com/?ret=https%3A%2F%2Fwww.so.com%2Fs%3Fq%3Dtest%26src%3Dcaptcha&tk=637949005982971707507298924113098
```

响应体 0 字节。跟随跳转后落地页 `<title>` 为 `访问异常页面`，正文：

```
请输入验证码以便正常访问
网络或服务器异常
您的IP是：49.235.105.51
您使用的浏览器是：Mozilla/5.0 (X11; Linux x86_64) …
```

`tk` 每次请求不同，是验证码会话票据，无复用价值。

### 字段表

| 字段 | 说明 |
|---|---|
| `ret` | 原始请求地址（URL 编码）；服务端已把其中 `src` 写为 `captcha` |
| `tk` | 验证码会话票据，每次请求不同 |

### 陷阱

1. **这是验证码拦截，不是参数错误。** 换参数、补 Referer、换 UA 都不会改变结果——判据是来源 IP 与客户端环境，不是请求内容。
2. 本次用**真实浏览器**（非 curl）访问同一 URL，同样落到 `qcaptcha`，说明该出口 IP 整体处于风控状态。不同网络环境下的结果会不同，本记录不能外推。
3. 因此本仓库**没有** 360 Web 结果页的 HTML 结构记录：拿不到真实结果页，就不编造结构。
4. 拦截页明示了判定依据（IP + 浏览器指纹）。绕过它属于「规避技术措施」，不在本仓库范围内，见 [NOTICE.md](../NOTICE.md) 第 3 节。

## 端点 2：图片搜索（JSON）`image.so.com/j`

### 请求方式

```http
GET https://image.so.com/j?q=<query>&pn=<已加载条数>&rn=<请求条数>&src=srp
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://image.so.com/
Accept: */*
```

响应头：

```http
HTTP/2 200
Content-Type: application/javascript; charset=utf-8
```

注意是 `application/javascript` 而不是 `application/json`——解析时不要按 `Content-Type` 判断，直接 `json.loads` 即可。

### 参数

| 参数 | 必填 | 实测行为 |
|---|---|---|
| `q` | 是 | 查询词，URL 编码 |
| `pn` | 建议 | **不是页码，是「已加载条数」**（见字段表后的「分页语义」） |
| `rn` | 建议 | 请求条数。**实测被忽略**：`rn=30` 与 `rn=60` 返回条数差 ≤2 |
| `src` | 否 | 来源标记，`srp` 为结果页 |

### 请求示例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.so.com/' \
  'https://image.so.com/j?q=%E7%8C%AB&pn=0&rn=30&src=srp' -o so.json
```

python（含正确的翻页与去重姿势）：

```python
import requests

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "Referer": "https://image.so.com/",
}
seen, items, pn, end = set(), [], 0, False
while not end:
    resp = requests.get(
        "https://image.so.com/j",
        params={"q": "猫", "pn": pn, "rn": 30, "src": "srp"},
        headers=headers,
    )
    data = resp.json()  # Content-Type 是 application/javascript，直接按 JSON 解析
    for item in data.get("list", []):
        if item["id"] not in seen:  # 去重只能靠 id（32 位十六进制），不能用数组位置
            seen.add(item["id"])
            items.append(item)
    end = data.get("end", False)  # 判断到底看 end，不要看「条数是否变少」
    pn = len(items)               # 「下一页」是累加已拿到的条数，不是 pn+1
```

### 返回示例（真实数据节选）

单次响应约 124 KB。结构（字段名真实，取值已替换为示例域）：

```json
{
  "total": 1216,
  "end": false,
  "sid": "8b6dcd93b079…",
  "list": [
    {
      "id": "6a26067faa1f5a64a8a6ca217d25c510",
      "title": "示例标题",
      "litetitle": "",
      "width": "2048",
      "height": "1280",
      "imgsize": "160KB",
      "imgtype": "JPEG",
      "link": "http://p0.so.qhimg.com/t047d76cf7628f4758f.jpg",
      "img": "http://p0.so.qhimg.com/t047d76cf7628f4758f.jpg",
      "thumb": "https://p5.ssl.qhimgs1.com/t047d76cf7628f4758f.jpg",
      "_thumb": "https://p5.ssl.qhimgs1.com/sdr/_240_/t047d76cf7628f4758f.jpg",
      "thumbWidth": "384",
      "thumbHeight": "240",
      "site": "p0.so.qhimg.com",
      "dspurl": "p0.so.qhimg.com",
      "http": "p5.so.qhimg.com",
      "https": "p5.ssl.qhimgs1.com",
      "imgkey": "t047d76cf7628f4758f.jpg",
      "self_key": "8ae8d5adfac6085ca144130bc20540e7.jpg",
      "key": "d2d722580f",
      "index": "0",
      "type": "0",
      "src": "60",
      "source": "copyright_text_aigc",
      "copyright_owner": "0",
      "p_cluster": "861"
    }
  ],
  "boxresult": {},
  "wordguess": [],
  "prevsn": "",
  "lastindex": 0
}
```

### 字段表

顶层字段（实测 22 个）：

| 字段 | 类型 | 说明 |
|---|---|---|
| `total` | int | 结果总数。**同一查询多次请求会浮动**（实测 1216 / 1222 / 1244），不能当精确值 |
| `end` | bool | 是否到底。`false` 表示还能继续加 |
| `sid` | string | 会话 ID |
| `list` | array | 结果数组，见下 |
| `lastindex` | int | 最后一条的序号 |
| `boxresult` | object | 聚合卡 / 专题位，本次为空对象 |
| `wordguess` | array | 相关搜索词，本次为空 |
| `sens` / `pornn` | — | 内容分级 / 敏感度标记 |
| `ran` / `ras` / `cuben` / `manun` / `kn` / `cn` / `gn` / `ps` / `pc` / `adstar` / `query_class` / `ceg` / `prevsn` | — | 服务端内部状态，语义未验证，取数据时忽略即可 |

结果字段（`list[]`，实测 38 个键）：

| 字段 | 说明 |
|---|---|
| `id` | 结果唯一标识，32 位十六进制——**去重就用它** |
| `title` | 标题，可能含站点名后缀 |
| `litetitle` | 短标题，常为空 |
| `width` / `height` | 原图像素尺寸（**字符串**，不是数字） |
| `imgsize` | 原图体积文案，如 `160KB` |
| `imgtype` | 格式，如 `JPEG` / `PNG` |
| `link` | 原图直链（`http://`，多为 360 自家 CDN） |
| `img` | 与 `link` 同值（历史遗留的重复字段） |
| `thumb` | 缩略图直链（`https://`） |
| `_thumb` | 带尺寸前缀的缩略图，如 `/sdr/_240_/…`——**列表场景用这个** |
| `thumb_bak` / `_thumb_bak` | 与 `thumb` / `_thumb` 同值的备份字段 |
| `grpcnt` | 字符串 `"False"` |
| `thumbWidth` / `thumbHeight` | 缩略图尺寸（字符串） |
| `site` / `dspurl` | 展示用域名 |
| `http` / `https` | CDN 主机名（无协议前缀） |
| `imgkey` | CDN 上的文件名 |
| `self_key` | 内容键（含扩展名），跨查询稳定，可作备用去重键 |
| `key` | 10 位短键 |
| `index` | 序号（字符串）。**实测可出现重复值**（见下） |
| `type` / `src` / `color` | 内部类型与筛选项编码，未验证 |
| `source` | 来源 / 版权标记，如 `copyright_text_aigc` |
| `copyright_owner` | 版权方编码，`0` 表示无 |
| `p_cluster` | 聚类号，同组图片共享 |
| `grpmd5` / `downurl` / `qqface_down_url` | 实测恒为字符串 `"False"`，是历史遗留的布尔占位 |
| `downurl_true` / `dsptime` / `comm_purl` | 实测恒为空串 |
| `fnum` | 字符串 `"0"` |
| `fixedSize` | 字符串 `"False"` |

#### 分页语义（重要）

`pn` 不是页码。实测三组：

| 请求 | `list` 条数 | `index` 首/末 | 与上一组重叠 |
|---|---|---|---|
| `pn=0&rn=30` | 85 | 0 / 49 | — |
| `pn=30&rn=30` | 176 | 0 / 140 | 85（全部包含） |
| `pn=60&rn=30` | 234 | 0 / 140+ | 全部包含 |

三条结论：

1. **`list` 是累积集合，不是本页增量。** `pn=30` 的响应包含 `pn=0` 的全部结果。
2. **`pn` 增大时顺序会重排。** 两次响应的前 3 条 `id` 不完全相同（同一批内容，排序不同）。
3. **`rn` 无效。** 服务端按自己的节奏给量（一屏约 85–110 条，随 `pn` 增长）。

实践含义：去重必须用 `id`（或 `self_key`），不能用数组位置；「下一页」不是加 `pn=1`、`pn=2`，而是累加「已拿到的条数」；判断到底看 `end`，不要看「条数是否变少」。

`index` 字段实测出现重复序列（`[0,0,0,1,0,2,0,3…]`），语义未验证，不要用它做游标。

### 陷阱

1. **接口对非浏览器客户端开放**（curl 直接可用），这与该站的 Web 搜索端点形成对比。
2. `"False"` 这类**字符串化的布尔**是最容易踩的坑：`if (item["grpmd5"])` 在 Python 里恒为真（非空字符串）。判断时必须显式比较字符串。
3. 返回的是 360 自家 CDN 的图（`qhimg.com` / `qhimgs1.com`），不是第三方站点原图——热链风险低于 Bing，但**仍应缓存到自己的存储**，不要在生产环境直接引用。
4. `total` 数字不可信（浮动 ±30），分页不能按 `total` 计算页数。
5. `index` 字段语义未验证，不要当游标。
6. 未验证：`q` 为空的行为、`pn` 上限、是否有尺寸/颜色/类型过滤器参数。本次环境未取得 Web 结果页，无法从页面控件反查这些参数名。

## 端点 3：输入联想 `sug.so.360.cn/suggest`

### 请求方式

```http
GET https://sug.so.360.cn/suggest?word=<typed>
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `word` | 是 | 已输入文本，URL 编码（中文、英文均可） |

其它参数（`type`、`output`、`callback` 等）**未验证**，本次未观察到影响。

### 请求示例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.so.com/' \
  'https://sug.so.360.cn/suggest?word=cat'
```

python：

```python
import requests

resp = requests.get(
    "https://sug.so.360.cn/suggest",
    params={"word": "cat"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
data = resp.json()
if data.get("errorcode") == 0:
    words = [r["word"] for r in data["result"]]  # 固定 10 条，无高亮标记
```

### 返回示例（真实数据节选）

响应头：

```http
HTTP/2 200
Content-Type: text/plain; charset=UTF-8
```

响应体：

```json
{
  "errorcode": 0,
  "ext": "nlpv=test_403",
  "query": "cat",
  "result": [
    { "face": "", "word": "cat是什么意思" },
    { "face": "", "word": "cat gpt" },
    { "face": "", "word": "cat6是什么线" },
    { "face": "", "word": "catalog.update.microsoft.com" },
    { "face": "", "word": "catia是什么软件" }
    …共 10 条
  ],
  "sleep": 21600,
  "sp": "",
  "src": "other",
  "ssid": "29d71c0f1d9a4be8a7751f53ef64c6c2",
  "version": "revise"
}
```

### 字段表

| 字段 | 类型 | 说明 |
|---|---|---|
| `errorcode` | int | `0` 为正常。非 0 时 `result` 可能缺失 |
| `query` | string | 回显输入 |
| `result` | array | 建议列表，**固定 10 条** |
| `result[].word` | string | 建议文本（原始，无高亮标记） |
| `result[].face` | string | 建议类型标记。本次样本恒为空串 |
| `sleep` | int | `21600`（= 6 小时），疑为该查询建议的缓存有效期。**未验证** |
| `ssid` | string | 会话 ID，32 位十六进制 |
| `ext` / `sp` / `src` / `version` | — | 内部标记（`src` 本次为 `other`，`version` 为 `revise`） |

### 陷阱

1. 纯 JSON，无 JSONP 包裹、无 HTML、无高亮标记——四家里最容易解析的一个。
2. 中英文都返回 10 条；中文建议词为完整短语（如 `猫和老鼠动画片免费观看`），不是补全片段。
3. 建议词本身是公开的查询串，不含第三方内容，可直接用于输入框联想。
4. 未验证：空 `word` 行为、条数是否可调、是否有拼音/纠错类型区分（`face` 恒空，无法据此判断）。

## 合规状态（robots.txt）

`https://www.so.com/robots.txt`（全文 4 行）：

```
User-agent: *
Disallow: /s
Disallow: /link
Disallow: /brw
```

`https://image.so.com/robots.txt`（全文 6 行）：

```
User-agent: *
Disallow: /j?
Disallow: /i?
Disallow: /z?
Disallow: /zv?
Disallow: /zj?
```

两点必须看清：

1. 这份 robots **只针对通配代理**（没有为各家搜索引擎单独开口子），所以「我是普通用户」不能作为例外。
2. 唯一可用的图片接口 `/j` **恰好**在禁止列表里（`Disallow: /j?`）。「技术上能调通」与「被允许自动化访问」是两件事。

## 免责声明

本目录内容为公开可观测的 HTTP 接口事实记录，用于互操作性研究与技术分析。

- 与 360 / 奇虎科技无任何关联，未获授权或背书。
- 不提供采集工具、不提供绕过验证码（`qcaptcha`）的方法、不提供指纹或 IP 伪装方法。
- 端点无版本、无 SLA，随时变更；所有数值带实测日期，过期即失效。
- 依赖这些端点做产品，等于把可用性押在明确不欢迎自动化访问的第三方服务上。
- 完整边界见仓库根目录 [NOTICE.md](../NOTICE.md)。
