# 搜狗搜索（sogou.com）

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

> **结论**：3 个端点在本次环境全部被拦截，而且都以「看起来像成功」的方式拒绝：Web 结果页 `/web` 302 到 `/antispider/?antip=web_sh2`；图片接口 `napi/pc/searchList` 返回 200 + `{"status":1,"info":"forbid","data":null}`（结构最规整、最容易误判成成功）；输入联想 `suggnew/ajajjson` 返回 200 + 0 字节。本文的重点是识别这三种拒绝形态——不要把它们当成参数错误或解析问题。本文全部内容来自 2026-10-25 实测。

## 端点总表（2026-10-25 实测）

| 端点 | 协议 | 结果 |
|---|---|---|
| `GET https://www.sogou.com/web?query=` | HTML | **302 → `/antispider/`** |
| `GET https://pic.sogou.com/napi/pc/searchList` | JSON | **200 但 `info: forbid`** |
| `GET https://www.sogou.com/suggnew/ajajjson` | JSON | **200 但 0 字节** |

三种不同的拒绝形态都值得认识——它们的共同点是**看起来像成功**（除 Web 的 302 外，其余两个都是 HTTP 200）。

## 端点 1：Web 搜索 `/web`

### 请求方式

```http
GET https://www.sogou.com/web?query=<query>&ie=utf8
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
Accept: text/html,application/xhtml+xml
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `query` | 是 | 查询词，URL 编码 |
| `ie` | 否 | 编码，`utf8` / `gbk` |
| `page` | 否 | 页码。**未验证**：本次未取得结果页 |
| `_asf` / `_ast` | 否 | 内部标记。未验证 |

### 请求示例

curl：

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.sogou.com/' \
  'https://www.sogou.com/web?query=test'
```

python：

```python
import requests

resp = requests.get(
    "https://www.sogou.com/web",
    params={"query": "test"},
    allow_redirects=False,  # 不跟随跳转，先看 Location
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 302 and "/antispider/" in resp.headers.get("Location", ""):
    print("blocked: antispider redirect")  # antip=web_sh2 是触发的规则名
```

### 返回示例（真实数据节选）

```http
HTTP/1.1 302 Found
Location: http://www.sogou.com/antispider/?m=1&antip=web_sh2&from=%2Fweb%3Fquery%3Dtest&suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696
Content-Type: text/html; charset=utf-8
```

响应体 295 字节：

```html
Redirecting to <a href="http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696">http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696</a>.
```

### 字段表

`Location` 的参数：

| 参数 | 说明 |
|---|---|
| `m` | `1`，跳转标记 |
| `antip` | 触发的规则名，本次为 `web_sh2` |
| `from` | 原始请求路径（URL 编码） |
| `suuid` | 验证会话 UUID，每次请求不同 |

落地页（`/antispider/`）：真实浏览器访问同一 URL 也会落到这里，页面内容：

```
返回首页>>  IP：223.74.76.56  访问时间：2026.10.25 10:26:11  SourceVerifyCode：2998e5a7284c
```

`SourceVerifyCode` 与跳转参数里的 `suuid` 是同一套会话标识（值不同是因为两次请求不同）。

注意：本次浏览器出口 IP（`223.74.76.56`）与 curl 出口（`49.235.105.51`）不同——沙箱有多出口，取哪台由环境决定。这解释了为什么同一天内不同工具的拦截结果会不一致。

### 陷阱

1. **判定对象是 IP + 客户端环境**，两者任一不合格都会跳 `antispider`。
2. 本次 curl 与真实浏览器**都被拦**，所以本仓库没有搜狗 Web 结果页的 HTML 结构记录。拿不到就不编。
3. `/antispider/` 页面本身是可访问的（200），但它只是拦截说明，不含结果。
4. `page` 参数未验证：没拿到正常结果页，无法确认其语义与上限。

## 端点 2：图片搜索（JSON）`napi/pc/searchList`

### 请求方式

```http
GET https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=<query>
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://pic.sogou.com/
Accept: application/json, text/plain, */*
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `query` | 是 | 查询词，URL 编码 |
| `mode` | 是 | `1`（图片搜索模式）。其它取值未验证 |
| `start` | 是 | 起始偏移，`0` 起。步进应为 `xml_len`，**未验证**（未取得正常响应） |
| `xml_len` | 是 | 请求条数，本次 `48` |

### 请求示例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://pic.sogou.com/' \
  'https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=%E7%8C%AB'
```

python：

```python
import requests

resp = requests.get(
    "https://pic.sogou.com/napi/pc/searchList",
    params={"mode": 1, "start": 0, "xml_len": 48, "query": "猫"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://pic.sogou.com/",
    },
)
data = resp.json()  # HTTP 200 + 合法 JSON，仍可能是拒绝
if data.get("status") != 0 or data.get("data") is None:
    print("forbidden:", data.get("info"))  # {"status":1,"info":"forbid","data":null}
```

### 返回示例（真实数据节选）

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
```

响应体 40 字节：

```json
{"status":1,"info":"forbid","data":null}
```

页面侧观察：用真实浏览器（headless）打开 `https://pic.sogou.com/pics?query=猫` 时，**没有观察到对 `/napi/pc/searchList` 的请求**——首屏图片由服务端渲染进 HTML，接口只用于后续加载。因此本仓库没有该接口的正常响应样本。

### 字段表

| 字段 | 说明 |
|---|---|
| `status` | `1` 表示**拒绝**（不是「成功」）。正常响应应为 `0` 并带 `data`——该正常结构本仓库未取得，不做推测 |
| `info` | `forbid`，服务端明示拒绝 |
| `data` | `null` |

### 陷阱

1. 这是四家里最容易误判的一种拒绝：**HTTP 200 + 合法 JSON + 结构规整**，只有 `status` / `data` 两个字段暴露了真相。任何「200 就解析 `data`」的代码都会在 `null` 上崩掉。
2. 拒绝是确定性的：换 UA、补 Referer、改 `start` 都不会改变结果。不要把它当参数问题排查。
3. 正常响应的字段结构**未验证**。网上流传的字段名（如 `picUrl`、`thumbUrl`、`width`、`height`）本仓库不予采信、不予列出——没实测过的不写。
4. `start` 的步进关系未知，分页语义未知。

## 端点 3：输入联想 `suggnew/ajajjson`

### 请求方式

```http
GET https://www.sogou.com/suggnew/ajajjson?key=<typed>&type=web
```

### 请求头

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
```

### 参数

| 参数 | 必填 | 说明 |
|---|---|---|
| `key` | 是 | 已输入文本 |
| `type` | 是 | 搜索类型，`web` 表示网页 |
| `ori` | 否 | `yes`，测试中未见影响 |

### 请求示例

curl：

```bash
curl -sS -D - \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.sogou.com/' \
  'https://www.sogou.com/suggnew/ajajjson?key=cat&type=web'
```

python：

```python
import requests

resp = requests.get(
    "https://www.sogou.com/suggnew/ajajjson",
    params={"key": "cat", "type": "web"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 200 and len(resp.content) == 0:
    print("HTTP 200 but empty body")  # Content-Length: 0，网关层拒绝，无错误码
```

### 返回示例（真实数据节选）

```http
HTTP/1.1 200 OK
Content-Type: application/octet-stream
Content-Length: 0
```

**响应体 0 字节。**

这不是解析问题，是服务端没有返回内容：`Content-Type` 也是 `application/octet-stream`（而不是 `application/json`），说明请求在网关层就被处理掉了，没有走到业务逻辑。

### 字段表

无字段可列——本次环境未取得搜狗联想数据，正常响应的结构（字段名、包裹形式）没有样本，不列、不推测。

尝试过的变体：

| 请求 | 结果 |
|---|---|
| `?key=cat&type=web` | 200，0 字节 |
| `?key=cat&type=web&ori=yes` | 200，0 字节 |
| `/suggnew/web?key=cat` | 404（3407 字节错误页） |
| `/web-ajax/sugg?key=cat` | 404（同上） |
| `/sug?key=cat` | 301 |

### 陷阱

1. 0 字节 + 200 是最难排查的一种拒绝：没有错误码、没有错误文案，只有空。
2. `Content-Type: application/octet-stream` + `Content-Length: 0` 表明请求在网关层就被处理掉，没有走到业务逻辑。
3. 判断依据与 `/web`、`/napi` 一致（IP + 客户端环境），本次环境整体被拒。
4. 如果将来拿到正常响应，请按本仓库的规矩补：带日期、带环境、带真实样本片段，并区分「观察」与「推断」。

## 合规状态（robots.txt）

`https://www.sogou.com/robots.txt`：520 行，15 个 `User-agent` 段（自家各产品线爬虫 + Googlebot / MSNBot / Baiduspider / 360spider 等），末尾：

```
User-agent: *
Disallow: /
```

`https://pic.sogou.com/robots.txt`：26 行，只有通配段：

```
User-agent: *
Allow: /imgcate/
Allow: /help/
Allow: /fuwu/
Allow: /cate/
Allow: /venus/
Allow: /index.html
Disallow: /pics
Disallow: /pics?
Disallow: /d
Disallow: /d?
Disallow: /websnapshot.do?
Disallow: /websearch/
Disallow: /xml?
Disallow: /pic
Disallow: /napi
Disallow: /ris
Disallow: /ipics
Disallow: /idetail
…
```

图片站是「白名单式」：只放行 6 个目录，其余全禁，且 **`/napi` 在禁止列表里**（正是那个 JSON 接口）。

## 免责声明

- 与搜狗 / 北京搜狗科技无任何关联，未获授权或背书。
- 不提供采集工具，不提供绕过 `antispider` 的方法。
- 端点无版本、无 SLA；风控结论与出口 IP 强相关，换环境可能不同。
- 完整边界见仓库根目录 [NOTICE.md](../NOTICE.md)。
