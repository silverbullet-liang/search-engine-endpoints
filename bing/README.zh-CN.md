# 必应（Bing）

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

## 1. 结论

- **Web 搜索（`/search`）**：外部客户端可用，但**只有第 1 页** —— 无论补什么请求头、Cookie 或浏览器式上下文，`first` 参数都不会生效。
- **图片搜索（`/images/async`）**：唯一可分页的端点。**每批 35 条**，`first` 是 **1-based 起始序号**，越界仍返回**尾部残余**（`first=1000` 时 11 条）。
- **`/OSJSON.aspx`**：真 JSON，OpenSearch 兼容，**12 条**。
- **`/AS/Suggestions`**：声明 `Content-Type: application/json`，实际返回的是 **HTML 片段**。
- **`/instantsearch/getquerylist`**：这批端点里唯一真正结构化的搜索结果 JSON；**必须带 `Referer`**，且 `Accept` 不能声明 `application/json`。
- 微软已于 **2025-08-11 退役 Bing Search APIs**。下文全部是实测行为（2026-10-25，匿名会话，中国出口），从浏览器流量反推而来 —— 不是官方契约。

## 2. 端点总表

| 端点 | 协议 | 状态（2026-10-25 实测，匿名会话） |
|---|---|---|
| `GET /search?q=` | HTML | 仅第 1 页；`first` 对外部客户端无效 |
| `GET /search?q=&format=rss` | XML | 可用；固定 10 条 |
| `GET /videos/search?q=` | HTML | 可用；同一套 SSR 形态（单页实测 610 个 `div.mc_vtvc` 卡片） |
| `GET /news/search?q=` | HTML | 本环境中返回 15 KB 占位页（`<title>搜索 - Microsoft 必应</title>`，无结果卡片）；未能稳定取得内容 |
| `GET /images/search?q=` | HTML | 仅首屏；35 条（zh-CN，视口 1440×900） |
| `GET /images/async?q=&first=&count=` | HTML 片段 | **可用；经 `first` 分页**（需要真实会话 Cookie） |
| `GET /AS/Suggestions?...` | HTML 片段 | 可用；声明 JSON；12 条（zh-CN）/ 10 条（en-US） |
| `GET /OSJSON.aspx?query=` | JSON | 可用；OpenSearch 格式；12 条 |
| `GET /instantsearch/getquerylist?query=` | JSON | 可用；需要 `Referer` |
| `/copilotsearch?q=`、`/images/searchbyimage` | — | `robots.txt` 明确 Disallow；不测试、不记录 |

本文使用的基准 URL：

```
GET https://cn.bing.com/search?q=<query>
GET https://www.bing.com/search?q=<query>     # 中国出口会 302 到 cn.bing.com
```

合并前的七篇分主题记录（`web.md`、`image.md`、`suggest.md`、`related-queries.md`、`fields.md`、`session.md`、`method.md`）仍保留在本目录，未作改动。

## 3. 背景：官方 API 已退役

微软已于 **2025-08-11** 退役 Bing Search APIs（[官方公告](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)）。因此本文记录的端点是通过观察真实浏览器收发行为重建的：没有 API key、没有 SDK、没有契约保证。下文每个数字都带实测日期与环境；把它们当实测数据，不要当承诺。

## 4. Web 搜索：`GET /search`

### 4.1 请求

无鉴权。返回 `text/html`，服务端渲染（SSR），结果直接在 HTML 里。

请求头：正常的浏览器 `User-Agent` 就足够拿到页面。不需要任何自定义头 —— 补了也不改变分页结果（见 4.3）。

```bash
curl -sS "https://cn.bing.com/search?q=rust+async+runtime" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o page.html
# 约 103 KB，10 条 —— 永远是第 1 页，即使带 first=11
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/search",
                 params={"q": "rust async runtime", "first": 11},
                 headers={"User-Agent": UA}, timeout=10)

print(len(r.content))                   # ~103 KB —— 降级页
print(r.text.count('class="b_algo"'))   # 10 —— 永远是第 1 页
# 结果在 #b_results > li.b_algo（每页 10 条）；选择器见 4.4。
```

### 4.2 参数

下表"实测"一列是实测结论（2026-10-25，匿名会话），不是文档推测。

| 参数 | 语义 | 实测 |
|---|---|---|
| `q` | 查询串 | 有效 |
| `first` | 结果起始序号，1-based | **对浏览器有效，对外部 HTTP 客户端无效**（见 4.3） |
| `count` | 期望条数 | 无效（固定 10 条） |
| `FORM` | 来源代码，如 `QBLH` / `QBRE` / `PERE` | 不影响结果内容 |
| `mkt` | 市场，如 `zh-CN` / `en-US` | 生效（影响结果集与界面语言） |
| `setlang` | 界面语言 | 生效（界面） |
| `ensearch=1` | 强制英文结果 | 生效（`<title>` 变为 `<q> - Search`） |
| `cc` | 国家/地区 | 生效 |
| `qs` / `sp` / `sc` / `sk` / `pq` | 查询连续性与改写状态 | 未观察到单独影响 |
| `cvid` | 会话内查询 ID | 未观察到单独影响 |
| `FPIG` | 分页指纹，由上一页 HTML 生成 | 分页时必需（但对外部客户端仍不足，见 4.3） |
| `IG` | 请求关联 ID（32 位十六进制） | 非必需 |
| `format=rss` | 切换到 RSS 输出 | 生效（见 4.5） |
| `format=json` | —— | **被静默忽略**，照常返回 HTML |

`first` 的取值不是 10 的倍数也可（`first=7` 会从第 7 条开始），但页面只渲染 10 条。

### 4.3 `first` 为什么对外部客户端无效

浏览器里点"下一页"，URL 变成：

```
https://cn.bing.com/search?q=rust+async+runtime&FPIG=D465CFCF56764F37A8A060AD7B4AA9A8&first=11&FORM=PORE
```

结果真的换页：首条从 `rust-lang.github.io/async-book/...` 变为 `corrode.dev/blog/async/`，响应体 306 KB。

同样的 URL 改用 curl：

| 实验 | 结果 |
|---|---|
| `first=11` 裸请求 | 第 1 页，10 条 |
| `first=11` + 匿名会话 Cookie | 第 1 页，103 KB |
| `first=11` + `FPIG` + `FORM=PORE` | 第 1 页 |
| 上述 + `Referer` 精确指向第 1 页 | 第 1 页 |
| 上述 + `sec-fetch-*` 全套 | 第 1 页 |
| 上述 + `sec-ch-ua` 全套 | 第 1 页 |
| 上述 + `accept-encoding: gzip, deflate, br, zstd` | 第 1 页 |
| 浏览器内 `fetch()`（同源、同 Cookie） | **第 2 页** |
| 浏览器导航（点击） | **第 2 页** |

三点观察：

1. 换页在服务端确实存在，不是纯前端替换；
2. 浏览器内 `fetch` 与 curl 走同样的 TLS 栈外特性之外，唯一差别是请求指纹与浏览器发起的上下文；
3. 补齐了所有可枚举的 HTTP 头仍然无效 → 判定信号在 curl 无法伪造的层面（TLS/HTTP2 指纹或更底层的连接特征）。

**三个不同查询词 × `first=1/11/21` 交叉验证**，结果集交集恒为 10/10，确认不是某个词的特殊行为。

工程含义：外部客户端拿 Web 搜索结果**只能稳定拿到第 1 页 10 条**。需要更多结果时，正确路径是换查询词、用相关查询扩展（见 §7），而不是琢磨怎么翻页。

### 4.4 响应结构

```html
<ol id="b_results">
  <li class="b_algo" data-id iid="SERP.5334">
    <h2><a href="https://www.kimi.com/" h="ID=SERP,…">标题文本</a></h2>
    <div class="b_caption">
      <p class="b_lineclamp2 b_algoSlug">摘要文本</p>
    </div>
    <cite>https://www.kimi.com</cite>
  </li>
  …
</ol>
```

| 选择器 | 内容 |
|---|---|
| `#b_results` | 结果容器（1 个） |
| `li.b_algo` | 单条自然结果，10 条/页 |
| `li.b_algo h2 > a[href]` | 结果链接；`h` 属性是该站内部的点击追踪标识，不是必需参数 |
| `li.b_algo .b_caption p` | 摘要（class 带 `b_lineclampN`，N 为截断行数） |
| `li.b_algo cite` | 展示用域名/路径（非规范 URL） |
| `span.sb_count` | 结果总数文案，如 `83,000 条结果`。这是**量级提示**，不精确 |
| `.b_pag` | 分页控件；`a.sb_pagN` 为"下一页" |

注意：`li.b_algo` 之外还有广告位、知识卡、视频卡等模块，class 名各不相同。不要用"所有 `<li>`"或"所有 `<h2><a>`"来取结果 —— 会混入非自然结果。

`sb_count` 在同一会话内对不同查询返回不同量级（实测 `kimi 游戏` → 83,000；`cat` → 456,000），但它不是可翻页的总量承诺。

### 4.5 RSS 变体

```
GET /search?q=<query>&format=rss
```

- `Content-Type: text/xml; charset=utf-8`
- 固定 **10 条**，`first` 与 `count` 均被忽略（四种组合实测响应体字节数完全相同：6082）
- 结构为标准 RSS 2.0：`channel > item`，`item` 内 `title` / `link` / `description`
- `link` 是原始目标 URL（不是跳转链）
- **响应体内含版权限制声明**，原文见 [NOTICE.md](../NOTICE.md) 第 2.2 节。这段话限制的是结果内容的使用与再分发，不只是抓取行为。

示例（`q=cat`，节选）：

```xml
<rss version="2.0"><channel>
  <title>必应：cat</title>
  <link>http://www.bing.com:80/search?q=cat</link>
  <item>
    <title>产品和服务 — Asia | Cat | Caterpillar</title>
    <link>https://www.cat.com/zh_CN.html</link>
    <description>…</description>
  </item>
</channel></rss>
```

`channel > link` 里保留着 `:80` 与 `http://` —— 是历史遗留格式，不要据此构造请求。

| 元素 | 内容 |
|---|---|
| `channel > title` | `必应：<query>` |
| `channel > copyright` | 版权限制声明（原文见 `NOTICE.md`） |
| `item > title` | 标题（可能包 `CDATA`） |
| `item > link` | 目标 URL（原始，非跳转链） |
| `item > description` | 摘要，可能含 HTML 片段 |

固定 10 条。`item` 顺序即结果顺序。

### 4.6 降级页

同一查询，两种响应体并存：~306 KB（完整页，分页生效）vs ~103 KB（只有 10 条首屏结果、分页不生效、部分脚本被裁）。外部客户端拿到的是降级页。判据与成因见 §8。

### 4.7 陷阱

1. `first` 对外部客户端永远无效；只有浏览器导航 / 浏览器内 `fetch()` 能到第 2 页。
2. `count` 被忽略（固定 10 条）；`format=json` 被静默忽略。
3. 必须显式限定 `li.b_algo`，否则会混入广告（`li.b_ad`）、知识卡（`li.b_ans`）等模块。
4. `cite` 是展示文本，不是规范 URL；`sb_count` 是量级提示，不是可翻页总量。
5. 103 KB + 200 OK 仍是降级页（§8）。

## 5. 图片搜索：`/images/search` 与 `/images/async`

### 5.1 两个端点分工

| 端点 | 作用 | 分页 | 返回 |
|---|---|---|---|
| `/images/search` | 首屏结果页 | 否 | 完整 HTML（含外壳、脚本、样式） |
| `/images/async` | 后续批次 | **是** | HTML **片段**（无 `<html>`/`<body>`） |

**要拿数据只用 `/images/async`。** 首屏页面的 `first` 参数被忽略，永远返回第一批。

### 5.2 `/images/async` —— 请求与最小可用参数

```
GET https://cn.bing.com/images/async?q=<query>&first=<1-based>&count=35&mmasync=1
```

请求头：浏览器发送 `User-Agent` 与 `Referer`（首屏页 URL）。要翻页则**需要真实会话 Cookie**（见 5.6 与 §8）。

剥离实验（同一会话内，每次只去掉一个参数，比对结果集 `cid` 集合）：

| 组合 | 条数 | 首条 cid | 与全参数组一致 |
|---|---|---|---|
| A 全参数（`imgbf` + `dgState` + `IG` + `SFX` + `iid` + `cw/ch`） | 35 | `jue+tHyr` | — |
| B 去掉 `dgState` | 35 | `jue+tHyr` | ✅ |
| C 去掉 `imgbf` | 35 | `jue+tHyr` | ✅ |
| D 去掉 `IG` | 35 | `jue+tHyr` | ✅ |
| E 只剩 `q / first / count / mmasync` | 35 | `jue+tHyr` | ✅ |
| F `first=71` | 35 | `jcvGxm0i` | 换批（预期） |
| G `first=1` | 35 | `UFcCituS` | 回到首批（预期） |

**结论：`q`、`first` 足够；`count` 无实际作用但建议带上；其余参数全部可选。**

```bash
curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=1&count=35&mmasync=1" \
  -b cookies.txt \
  -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o batch_1.html
```

```python
import json, re, requests
from html import unescape

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

# cookies.txt：用普通浏览器打开一次图片搜索后导出的 Cookie（Netscape 格式）。
# 这是正常浏览产生的会话，不是伪造。
cookies = dict(
    line.split("\t", 1) for line in open("cookies.dict")  # 或用 http.cookiejar.MozillaCookieJar
)

r = requests.get(
    "https://cn.bing.com/images/async",
    params={"q": "猫", "first": 36, "count": 35, "mmasync": 1},
    headers={"User-Agent": UA,
             "Referer": "https://cn.bing.com/images/search?q=%E7%8C%AB"},
    cookies=cookies, timeout=10,
)

mobjs = [json.loads(unescape(m))
         for m in re.findall(r'class="iusc"[^>]*? m="([^"]+)"', r.text)]
print(len(mobjs))            # 35（接近尾部时偶为 34）
print(mobjs[0]["cid"], mobjs[0]["turl"], mobjs[0]["murl"])
# 跨批去重用 md5（稳定），不要用 cid（与位置相关）。
```

### 5.3 `first`：1-based 起始序号与越界行为

- 页面上第 36 条结果（`a.iusc` 的第 36 个）的 `cid` 恰是 `first=36` 响应的第一条 → 语义是**从第 N 条开始**，不是"第 N 页"。
- 粒度由返回条数决定，实测固定 35（偶尔 34，见 5.6）。
- 越界不减到空：`first=1000` 仍返回 200 与 **11 条尾部残余**。不要用"返回空"判断结果耗尽，用"条数为 0"或"与上一批重叠率高"来判断。

### 5.4 `count` 被忽略

`count=10 / 35 / 100` 三种取值，响应体字节数与条数完全相同（148,482 字节 / 35 条）。服务端按自己的页大小（35）返回。页面内嵌的配置也印证这一点：

```js
_w["DgConfig"] = {"aurl":"/images/async?q=%QUERY%&async=content&first=%FIRST%&count=%COUNT%&dgst=%DGSTATE%&IID=%IID%&SFX=%SFX%&IG=%IG%&CW=%CW%&CH=%CH%&CT=%CT%","ac":35,…}
```

`ac:35` 即单批条数。

### 5.5 浏览器实际发出的完整 URL（备查）

滚动触发无限加载时，浏览器带的是：

```
/images/async?q=猫
  &first=36
  &count=35
  &cw=1440&ch=900          # 视口尺寸
  &relp=35
  &datsrc=I
  &layout=RowBased
  &apc=0
  &imgbf=<base64>          # 布局指纹，每批不同
  &mmasync=1
  &dgState=x*430_y*968_h*188_c*2_i*36_r*6   # 滚动位置状态
  &IG=<32 hex>
  &SFX=2                   # 批次序号，递增
  &iid=images.5612
```

`dgState` 的 `i*` 字段与 `first` 同值。这些参数看着像必需，实测全可剥离 —— 它们是给前端做布局恢复用的，不是鉴权。

### 5.6 翻页（跨批次取结果）

`first` 对外部客户端有效，但**需要一次浏览器会话的 Cookie**。没有 Cookie 或会话被判为自动化时，任何 `first` 都回落第 1 批（见 §8）。

```bash
# 1) 用普通浏览器打开一次图片搜索，导出该站 Cookie 到 Netscape 格式文件
#    （浏览器扩展或开发者工具均可；这是正常浏览产生的会话，不是伪造）
# 2) 带 Cookie 请求不同批次
for f in 1 36 71; do
  curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=$f&count=35&mmasync=1" \
    -b cookies.txt \
    -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
    -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
    -o "batch_$f.html"
done
```

实测结果：

| 请求 | 条数 | 首条 cid | 相邻批次重叠 |
|---|---|---|---|
| `first=1` | 35 | `4QyC+UNQ` | — |
| `first=36` | 35 | `qBplLjJ4` | 与第 1 批 0 条 |
| `first=71` | 34 | `rGwB5gmm` | 与第 2 批 6 条 |

两点必须知道：

1. **相邻批次会有少量重复**（本样本 6/35）。服务端结果集在翻页过程中会轻微漂移，去重键用 `cid`。
2. **结果非确定性**。同一 `first` 隔一段时间再请求，`cid` 会变。这不是参数没生效。

请求间隔保持在秒级，不要并发。频控行为未做压力测试，也不在本仓库范围内（见 `NOTICE.md` 第 3 节）。

### 5.7 响应结构与 `a.iusc` 字段字典

片段开头是 `<style>`，随后是 `<ul>`，**没有 `<html>` / `<head>` / `<body>`**，可直接插进现有页面：

```html
<style type="text/css">.mc_fh{…}</style>
<ul data-row="0" class="dgControl_list" data-infullrow="1">
  <li data-idx="1" style="width:241px; height:234px">
    <div class="iuscp isv smallheight" data-hoverstyle data-evt="1" data-vie="1">
      <div class="imgpt">
        <a aria-label="猫 的图像结果" role="link" class="iusc"
           style="height:180px;width:241px"
           m="{&quot;sid&quot;:&quot;&quot;,&quot;cturl&quot;:&quot;&quot;,&quot;cid&quot;:&quot;UFcCituS&quot;,
              &quot;purl&quot;:&quot;https://www.nipic.com/show/…&quot;,
              &quot;murl&quot;:&quot;https://pic.nximg.cn/…jpg&quot;,
              &quot;turl&quot;:&quot;https://ts1.mm.bing.net/th?id=OIP.…&amp;pid=15.1&quot;,
              &quot;md5&quot;:&quot;5057028adb…&quot;,&quot;shkey&quot;:&quot;JISfICmD…=&quot;,
              &quot;t&quot;:&quot;猫 摄影图__家禽家畜…&quot;,&quot;mid&quot;:&quot;4DFD1E7B…&quot;,
              &quot;desc&quot;:&quot;\ue000猫\ue001 摄影图__家禽家畜…&quot;}"
           data-fnvg="1"></a>
      </div>
    </div>
  </li>
</ul>
```

要点：

- `m` 属性的值是 **HTML 转义后的 JSON**（`&quot;` → `\"`，`&amp;` → `&`），必须先反转义再 `json.loads`。
- 每个 `a.iusc` 在片段里没有子元素，缩略图由前端脚本按 `turl` 注入。所以**不要**从 `<img src>` 取图 —— 片段里没有 `<img>`。
- 外层 `li` 没有稳定业务键，唯一可靠标识是 `m` 里的 `cid`。
- 片段末尾会带回 `sj_evt.bind('dg_init', …)` 之类的脚本，忽略即可。

`m` 对象共 11 个键。实测 35 条样本中 9 个键恒非空，2 个恒为空：

| 键 | 类型 | 实测非空率 | 含义 |
|---|---|---|---|
| `cid` | string | 35/35 | 结果标识，8 字符 base64（含 `+` `/`），如 `UFcCituS` |
| `purl` | string | 35/35 | 图片**所在页面**的 URL（不是图片本身） |
| `murl` | string | 35/35 | 原图直链（第三方 CDN，非该站域名） |
| `turl` | string | 35/35 | 缩略图 URL，该站 CDN |
| `md5` | string | 35/35 | 32 位十六进制，疑为原图内容摘要，可用于跨批去重 |
| `shkey` | string | 35/35 | 44 字符 base64（尾部 `=`），用途未验证 |
| `t` | string | 35/35 | 标题（原始文本，常带站点名后缀，如 `…__财经头条`） |
| `mid` | string | 35/35 | 40 位十六进制，疑为图片内容指纹，用途未验证 |
| `desc` | string | 35/35 | 描述文本，含**私有区高亮字符**（见 5.8） |
| `sid` | string | 0/35 | 恒为空串 |
| `cturl` | string | 0/35 | 恒为空串 |

样本（一条完整记录）：

```json
{
  "sid": "",
  "cturl": "",
  "cid": "4QyC+UNQ",
  "purl": "https://cj.sina.com.cn/articles/view/6225990601/p1731913c902",
  "murl": "https://k.sinaimg.cn/n/sinakd20120/773/w1029h1344/20240704/3…",
  "turl": "https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1",
  "md5": "e10c82f94350d017f8c290122bd704d8",
  "shkey": "sAYpsqtlRIgGxhOq718I+68H0y3rv5fM9i/s4i6T68A=",
  "t": "新手养猫必看！猫咪品种大搜罗__财经头条",
  "mid": "06BDEF4AB881C8A875315125F9B949FEF384F76D",
  "desc": "新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条"
}
```

### 5.8 去重键与 `U+E000` / `U+E001` 高亮包裹

- `cid`：**同一批次内**唯一，跨批次会变（同一张图在 `first=1` 与 `first=36` 里 `cid` 可能不同 —— 它是结果位置相关的短 ID）。
- `md5`：内容相关，跨批次稳定，是更好的去重键。
- 相邻批次实测重叠 6/35，用 `md5` 或 `murl` 去重都有效。

`desc` 里匹配词被 `U+E000` / `U+E001`（Unicode 私用区）包裹：

```
新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条
```

- 34/35 条含这对字符。
- 直接渲染会显示为豆腐块或不可见；写进 JSON 也是非法可见字符。
- 处理方式二选一：**剥离**（`re.sub(r"[\ue000\ue001]", "", s)`），或**转成标记**（`\ue000` → `<mark>`，`\ue001` → `</mark>`）。
- 注意：`t` 字段的高亮用的是不同机制（有时完全不带标记），两个字段不要用同一套清洗逻辑。

### 5.9 缩略图 URL 构成

```
https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1
        └┬─┘                              └┬─┘ └──────────┬──────────┘ └──┬──┘
      分片 1-4                          固定路径        图片标识            规格参数
```

| 部分 | 说明 |
|---|---|
| `ts{1,2,3,4}.mm.bing.net` | 四台分片。同一批结果里分布均匀（本样本 10/7/7/7） |
| `ts{n}.explicit.bing.net` | 内容分级子域，本样本 4/35 命中（见下方说明） |
| `/th` | 缩略图端点，`robots.txt` 中 `Disallow: /th?` 与 `/th$` |
| `id=OIP.<…>` | 图片标识，URL-safe base64 |
| `pid=15.1` | 规格/来源参数。改动它会得到不同尺寸的图，但取值含义未公开验证 |

`cid` 与 `OIP` 标识的关系（实测观察，**未验证为稳定规则**）：`cid=4QyC+UNQ` 与 `id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq` —— `cid` 的 `+` 换成 `-` 后正好是 `OIP` 值的前 8 字符。所以 `cid` 看起来是该标识的前缀投影。不要依赖这个关系构造 URL：直接存 `turl`。

`th.bing.com` 是该 CDN 的另一个入口域名，同样出现在部分历史结果中。两者互换性未做验证。

**不要把 `murl` 当缩略图用**：它是第三方站点的原图，体积可达数 MB，且随时可能 404（对方删图）。列表场景用 `turl`。

内容分级子域：除 `ts{1..4}.mm.bing.net` 外，还观察到 `ts{n}.explicit.bing.net`。本样本 35 条中 4 条落在 `explicit` 子域。这是服务端的内容分级标记，**不是**传输错误。需要干净结果的场景应据此过滤；本仓库不展开该子域的内容特性。

### 5.10 过滤器 `qft`

```
/images/async?q=猫&first=1&count=35&mmasync=1&qft=%2Bfilterui%3Aimagesize-large
```

`qft` 值是 `+filterui:<族>:<值>`，需 URL 编码（`+` → `%2B`，`:` → `%3A`）。实测有效：

| `qft` | 与无过滤结果的重叠 |
|---|---|
| `+filterui:imagesize-large` | 5 / 35 |
| `+filterui:photo-photo` | 4 / 35 |
| `+filterui:color2-color` | 4 / 35 |
| `+filterui:face-face` | 0 / 35 |

`qft` 与 `first` 可组合（`first=36` + `imagesize-large` 实测返回 35 条，与首批不同）。

常见族与值（取自页面过滤器控件，非穷举）：

| 族 | 值示例 | 含义 |
|---|---|---|
| `imagesize` | `small` / `medium` / `large` / `wallpaper` | 尺寸档 |
| `photo` | `photo` / `clipart` / `line` / `gif` | 图片类型 |
| `color2` | `color` / `bw` / `mono` | 彩色 / 黑白 / 单色 |
| `face` | `face` / `portrait` | 含人脸 / 人像 |
| `license` | `public` / `share` / `sharecommercially` / `modify` | 授权范围 |

`license` 族未在本轮实测（它依赖市场与合规状态），列在此处仅供定位控件用。

### 5.11 `/images/search`（首屏）

```
GET https://cn.bing.com/images/search?q=<query>
```

- 返回完整 HTML，结果同样是 `a.iusc` + `m="{JSON}"`，**35 条**（中文市场，视口 1440×900）
- `first` 参数被忽略：`first=1` 与 `first=36` 返回同一批（首条 `cid` 均为 `UFcCituS`）
- 市场切换生效：`&ensearch=1&cc=us` 后变为 **25 条**，内容完全不同
- 这个页面的用途是拿外壳里的元信息（`IG`、`DgConfig`、过滤器选项），不是拿数据

### 5.12 已知不存在 / 不可用

| 尝试 | 结果 |
|---|---|
| `/images/api/v2/search` | 404 |
| `/images/api/custom/knowledge?q=&mkt=` | 404（CN 站无此端点；国际站未验证） |
| `/images/async?...&format=json` | 忽略 `format`，返回 HTML 片段 |
| `/images/search?...&format=rss` | 忽略，返回 HTML |
| `q` 为空 | 302 重定向到图片首页 |
| `/images/searchbyimage` | `robots.txt` 明确 Disallow，本仓库不测试、不记录 |

`/images/svctrlpack?mmasync=1` 是"收藏/视图"组件的资源包，不含结果数据。

### 5.13 陷阱

1. `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` 全部可剥离；起作用的只有 `q` + `first`。
2. `count` 被忽略 —— 服务端永远按自己的 35 条一批返回（内嵌 `ac:35`）。
3. curl **带真实浏览器导出的会话 Cookie** 可翻页；不带则任何 `first` 都回落第 1 批。
4. 样本中第 1 批 ∩ 第 2 批 = 0（`first=36` vs `first=1`）；第 3 批又与第 2 批重叠 6 条 —— 结果集会漂移。
5. 越界仍返回尾部残余（`first=1000` → 11 条）；不要把"空"当耗尽。
6. `m` 属性是 HTML 转义后的 JSON；片段里没有 `<img>`；缩略图取 `turl`，不要取 `murl`。

## 6. 输入联想：`/AS/Suggestions` 与 `/OSJSON.aspx`

### 6.1 两个端点速览

两个端点做同一件事，格式完全不同。选哪个取决于你要不要 JSON。

| 端点 | `Content-Type` | 实际返回 | 条数 | 需要 Referer |
|---|---|---|---|---|
| `/AS/Suggestions` | `application/json` | **HTML `<ul>` 片段** | 12（zh-CN）/ 10（en-US） | 否 |
| `/OSJSON.aspx` | `application/json` | 真 JSON（OpenSearch 兼容） | 12 | 否 |

`/AS/Suggestions` 的 `Content-Type` 声明与内容不符是服务端行为 —— 它在 2026-10 的实测中稳定如此。不要按 `Content-Type` 选解析器。

### 6.2 `/AS/Suggestions`

```
GET /AS/Suggestions?pt=page.home&mkt=zh-CN&qry=<typed>&cp=<len>&cvid=<id>
```

| 参数 | 语义 | 必需 |
|---|---|---|
| `qry` | 已输入文本 | 是 |
| `pt` | 输入位置，如 `page.home`、`page.result` | 是 |
| `mkt` | 市场，如 `zh-CN` | 是（缺失时返回 400） |
| `cp` | 光标位置（字符数），即 `len(qry)` | 是（缺失 → 400 `application/json` 空体） |
| `cvid` | 会话内查询 ID，16 位十六进制 | 是（可随手生成，服务端会回填到结果 URL 里） |

实际踩过的坑：只带 `pt & qry` 会返回 **400**，必须凑齐 `mkt`、`cp`、`cvid`。

```bash
curl -sS 'https://cn.bing.com/AS/Suggestions?pt=page.home&mkt=zh-CN&qry=cat&cp=3&cvid=1A2B3C4D5E6F' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/AS/Suggestions",
                 params={"pt": "page.home", "mkt": "zh-CN", "qry": "cat",
                         "cp": 3, "cvid": "1A2B3C4D5E6F"},
                 headers={"User-Agent": UA}, timeout=10)
print(r.headers["Content-Type"])   # application/json —— 但响应体是 HTML
# 解析 li.sa_sg[query]；url 属性要反转义后才能当查询参数用。
```

响应：

```html
<ul class="sa_drw" id="sa_ul" role="listbox" data-priority="2" aria-label="建议">
  <li class="sa_sg" role="option" id="sa_5006"
      url="/search?q=catti&amp;qs=MT&amp;pq=cat&amp;sk=MT1&amp;sc=12-3&amp;cvid=1A2B3C4D5E6F&amp;FORM=QBLH"
      query="catti" stype="MT" h="ID=autosuggest,5006.1">
    <div class="sa_sg_icon_area"><div class="sa_sg_icon sa_sg_searchicon_rdc"></div></div>
    <div class="sa_tm"><span class="sa_tm_text">cat<strong>ti</strong></span></div>
  </li>
  …
</ul>
```

| 属性 / 元素 | 内容 |
|---|---|
| `li.sa_sg[query]` | 建议文本（原始值，未高亮） |
| `li.sa_sg[url]` | 点击后跳转的相对 URL（含 `qs`/`pq`/`sk`/`sc`/`cvid` 连续性参数） |
| `li.sa_sg[stype]` | 建议类型。实测取值 `MT` / `FT` / `LT`，语义未公开，推测与匹配方式有关，**未验证** |
| `li.sa_sg[id]` | `sa_<序号>`，从 5005 起递增 |
| `li.sa_sg[h]` | 内部埋点标识（`ID=autosuggest,<序号>.<位置>`），无业务含义 |
| `span.sa_tm_text` | 高亮后的展示文本，匹配部分包在 `<strong>` 里 |

高亮用 `<strong>` 而不是私用区字符，这点与图片结果的 `desc` 不同（见 5.8）。

`url` 属性里的 `&amp;` 必须反转义后才能当查询参数用。

### 6.3 `/OSJSON.aspx`

```
GET /OSJSON.aspx?query=<typed>&form=OSDJAS
```

返回 OpenSearch Suggestions 兼容格式（Google 的同名格式）：

```json
["cat",
 ["cat","catti","cat vs dyj","catia下载","category","catena","catl","catti报名官网",
  "catalog","cat paw","cathay pacific","catime"],
 [],
 [],
 {"google:suggestrelevance":[1300,1299,1298,1297,1296,1295,1294,1293,1292,1291,1290,1289]}
]
```

| 下标 | 内容 |
|---|---|
| `[0]` | 原始查询 |
| `[1]` | 建议字符串数组（本条 12 项） |
| `[2]` | 描述数组（本端点恒为空） |
| `[3]` | URL 数组（本端点恒为空） |
| `[4]` | 元数据：`google:suggestrelevance` 为与 `[1]` 等长的相关度分数，单调递减 |

`form=OSDJAS` 不参与结果，作为来源标记保留（沿用 OpenSearch 惯例）。

```bash
curl -sS 'https://cn.bing.com/OSJSON.aspx?query=cat&form=OSDJAS' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/OSJSON.aspx",
                 params={"query": "cat", "form": "OSDJAS"},
                 headers={"User-Agent": UA}, timeout=10)
data = r.json()
print(data[1])   # 12 条建议字符串；data[4]["google:suggestrelevance"] 是相关度分数
# 空输入仍返回 200 与当日热搜词 —— 见 6.5。
```

优点：JSON、无 HTML 解析、无高亮标记、字段对齐直观。
缺点：没有 `stype`，没有可直接跳转的 URL，也没有 `cvid` 连续性 —— 要自己拼搜索 URL。

### 6.4 选择建议

- 需要**直接跳转**或想保留服务端的排序/连续性上下文 → `/AS/Suggestions`（解析 `li[query]` 与 `li[url]`）
- 只需要**字符串列表** → `/OSJSON.aspx`
- 两者都不返回图片/商品等富建议，只有纯文本。

### 6.5 边界行为

**空输入不等于空响应。** 这一点最容易让解析器崩：

| 请求 | 结果 |
|---|---|
| `/AS/Suggestions?qry=&cp=0&…` | 200，5759 字节，返回完全不同的容器 `div.sa_drw_zis`（内含 `sa_zis_parent` 热门推荐模块） |
| `/OSJSON.aspx?query=&form=OSDJAS` | 200，353 字节，返回**当日热搜词**：`["",["首部龙标AI电影上映","任泽平公众号被禁关注",…],…]` |

两者都不是空数组、也不是 `ul#sa_ul`。按"建议列表"写死的解析器在空输入时会静默拿到错结构。

**条数随市场变化**：`mkt=zh-CN` 为 12 条；`mkt=en-US` 为 10 条，且 `<li>` 多一个 `sa_ent` 类（实体类建议），`url` 直接指向 `/search?q=<实体名>`。

无 `count` 参数，条数不可调。

### 6.6 陷阱

1. `/AS/Suggestions` 声明 `application/json`，实为 HTML 片段 —— 按内容选解析器，别按头。
2. 五个参数全部必需；缺 `mkt` 或 `cp` → 400（后者响应体为空 JSON）。
3. 空输入返回另一套容器 / 当日热搜词，不是空列表。
4. `url` 属性是 HTML 转义的；`stype` 语义未公开、未验证。

## 7. 相关查询：`/instantsearch/getquerylist`

### 7.1 请求契约

```
GET /instantsearch/getquerylist?query=<query>
```

用途：拿"与该查询相关但不同的查询"。因为 Web 结果只能稳定拿到第 1 页 10 条（见 §4），这个端点是把覆盖面扩出去的主要手段 —— 换查询词比琢磨翻页划算。

返回 `application/json`，是这批端点里**唯一真正的结构化搜索结果数据**。

实测矩阵（`query=cat`，其他头默认）：

| 请求 | 结果 |
|---|---|
| 不带任何自定义头 | **403**，空体 |
| `Accept: */*`，无 `Referer` | **404**，70 KB HTML（返回的是搜索页外壳） |
| `Accept: */*` + `Referer: https://cn.bing.com/…` | **200**，374 字节 JSON |
| `Accept: application/json` + `Referer` | **404**，同样 70 KB HTML |

两个结论：

1. **必须带 `Referer`**（该站任意路径即可）。缺了会 403 或 404 —— 典型防盗链。
2. **`Accept` 不能声明 `application/json`**。声明了反而被路由到静态处理分支而 404。用 `*/*` 或干脆不设。

第 2 条是反直觉的：越是"正确"地做内容协商，越拿不到数据。

### 7.2 请求示例

```bash
curl -sS 'https://cn.bing.com/instantsearch/getquerylist?query=cat' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -H 'accept: */*' \
  -e 'https://cn.bing.com/search?q=cat'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/instantsearch/getquerylist",
                 params={"query": "cat"},
                 headers={"User-Agent": UA,
                          "Accept": "*/*",    # 不能是 application/json —— 声明 JSON 会 404
                          "Referer": "https://cn.bing.com/search?q=cat"},  # 必需；任意路径即可
                 timeout=10)
d = r.json()
items = (d.get("QueryList") or []) if isinstance(d, dict) else []   # 英文查询返回 {} —— 必须判空
for it in items:
    print(it["CandicateQuery"], it["Score"])  # 拼写错误是服务端原文，照抄
```

### 7.3 响应与字段

```json
{
  "QueryList": [
    { "CandicateQuery": "catia官方下载官网", "Score": 0.74052685, "ModelResolver": null },
    { "CandicateQuery": "catia是什么软件",  "Score": 0.29035133, "ModelResolver": null },
    { "CandicateQuery": "cat5e",            "Score": 0.2802706,  "ModelResolver": null },
    { "CandicateQuery": "cat6是什么线",      "Score": 0.25187534, "ModelResolver": null }
  ],
  "Extension": { "trueSize": "4" },
  "ModelResolver": {}
}
```

| 字段 | 类型 | 说明 |
|---|---|---|
| `QueryList[].CandicateQuery` | string | 候选查询。**字段名拼写就是 `CandicateQuery`**（服务端原文，不是 `Candidate`），照抄即可，不要"纠正" |
| `QueryList[].Score` | float | 相关度，0–1，降序排列 |
| `QueryList[].ModelResolver` | null | 本样本恒为 null |
| `Extension.trueSize` | string | 实际条数，**是字符串不是数字**（`\"4\"`） |
| `ModelResolver` | object | 本样本为空对象 |

`trueSize` 与 `len(QueryList)` 一致；类型不一致意味着任何 `if (d.Extension.trueSize > 0)` 的写法在强类型语言里都会编译失败。

### 7.4 边界行为

| 情况 | 结果 |
|---|---|
| 英文查询（`query=rust+async`） | `200`，`{}` —— **顶层是空对象，没有 `QueryList` 键** |
| 中文查询 | 4 条（本例） |
| 长查询串 | 未观察到长度截断，但条数不稳定（2–6 条） |

英文直接返回 `{}` 是实测结果：这个端点在中英文市场的行为不对称，取 `QueryList` 前必须判空，不能直接 `d[\"QueryList\"]`。

推荐写法：

```python
items = (d.get(\"QueryList\") or []) if isinstance(d, dict) else []
```

### 7.5 与其他端点的关系

| 想做的事 | 用哪个 |
|---|---|
| 用户正在输入，要补全 | `/AS/Suggestions` 或 `/OSJSON.aspx`（§6） |
| 已有一个查询，要扩成一批相关查询 | **本端点** |
| 要完整结果列表 | 无解：Web 只给 10 条，图片走 `/images/async` 分页（§5） |

本端点与 `/AS/Suggestions` 的差别：前者是"这个查询还能怎么问"，后者是"这个词还没打完时该补什么"。两者结果不重叠（本例 `cat` 的相关查询是 `catia…`，联想建议是 `catti` / `cat vs dyj` 等）。

### 7.6 陷阱

1. 缺 `Referer` → 403/404；`Accept: application/json` 即使带 `Referer` 也 404。
2. `CandicateQuery` 是服务端拼写；`Extension.trueSize` 是字符串。
3. 英文查询返回顶层 `{}`，无 `QueryList` 键；条数不稳定（2–6 条）。

## 8. 会话与降级：同一 URL 的两种响应

### 8.1 两种响应并存

同一组 URL，服务端会返回**两种不同的东西**，而两者都是 `HTTP 200`。不识别这一点，会得出\"参数无效\"这种错误结论。

| | 完整响应 | 降级响应 |
|---|---|---|
| `GET /search?q=rust…&first=11` | ~306 KB，分页生效（第 2 页） | ~103 KB，永远是第 1 页 |
| `GET /images/search?q=猫` | 滚动可持续加载（实测 35 → 70 → 205 条） | 固定 35 条，页面高度 1701 px |
| 分页 XHR | 正常发出，带 `imgbf`/`dgState`/`SFX` | **完全不发** |
| 页面内脚本 | 完整 | 部分被裁，`dgst` 相关逻辑不存在 |

降级响应**看起来是成功的**：状态码 200、`Content-Type` 正确、HTML 结构完整、能解析出 10 条真结果。只有对比字节数或尝试翻页才会发现不对。

### 8.2 判据清单

出现以下任一信号，说明当前会话已降级，此时\"参数无效\"的结论全部不可信：

| 信号 | 观察方式 |
|---|---|
| 图片页 `document.body.scrollHeight ≈ 1701`（一屏） | `eval \"document.body.scrollHeight\"` |
| 滚动后 `a.iusc` 数量不变（停在 35/70） | 滚动前后计数 |
| 网络面板无 `/images/async` 请求 | 抓包 |
| `/search` 响应体 ~103 KB 而非 ~306 KB | 响应长度 |
| 出现 `vcf.bing.com/bd/verify?IID=BdVerify&…` | 抓包 |
| 出现 `/web/chlrate?partner=BD&status=bdvexc` | 抓包 |

`bdvexc` 是该站的防护判定结果标记。看到它就说明本次会话已被识别为非人工浏览。

### 8.3 对照实验

图片 `/images/async`，同一个 `first=36`：

| 上下文 | `first=36` 的结果 |
|---|---|
| headless 浏览器（降级会话） | 与 `first=1` 完全相同（35/35 重叠） |
| 带合法 Cookie 的 curl | **不同批次**（重叠 0/35） |
| 反检测浏览器（正常会话） | 不同批次，且可持续加载到 205 条 |

Web `/search`，同一个 `first=11`：

| 上下文 | 结果 |
|---|---|
| curl（无 Cookie） | 第 1 页 |
| curl（17 项 Cookie） | 第 1 页，103 KB |
| curl（+ `FPIG` + `Referer` + `sec-fetch-*` + `sec-ch-ua` + `br,zstd`） | 第 1 页，103 KB |
| 浏览器**导航** | 第 2 页，306 KB |
| 浏览器内 `fetch()`（同源、同 Cookie） | 第 2 页，306 KB |

七组外部客户端全部失败，两种浏览器上下文全部成功。

已排除的因素：

| 假设 | 实验 | 结论 |
|---|---|---|
| 缺 Cookie | 补到 17 项，含 `SRCHHPGUSR`/`BFPRResults`/`USRLOC` | 排除 |
| 缺 `FPIG` | 带上浏览器当前页生成的 `FPIG` | 排除 |
| `Referer` 不匹配 | 精确指向第 1 页 URL | 排除 |
| 缺 `sec-fetch-*` | 全套 `dest/mode/site/user` + `upgrade-insecure-requests` | 排除 |
| 缺 `sec-ch-ua` | 全套 UA 客户端提示 | 排除 |
| 压缩协商影响后端分支 | `accept-encoding: gzip, deflate, br, zstd` + `--compressed` | 排除 |
| 需要 `rdr`/`rdrig` | 补上点击时带的这两个参数 | 排除 |

剩下唯一未被排除的层：**连接本身的指纹**（TLS ClientHello / HTTP2 SETTINGS 与伪头顺序）。浏览器内 `fetch` 与 curl 的区别也恰好在这一层 —— 同样的 JS，同样的 Cookie，只有连接特征不同。

curl 8.14.1 不带该能力（`--impersonate` 在官方构建中不存在）。本仓库不安装、不推荐、不提供任何指纹伪装工具：那是 `NOTICE.md` 第 3 节明确划在边界外的事。

### 8.4 会话里到底有什么

匿名访客（未登录）一次正常会话会下发这些 Cookie（只列名字，不含值）：

```
_SS  _EDGE_V  _EDGE_S  MUID  MUIDB  MMCASM
SRCHUID  SRCHD  SRCHUSR  SRCHHPGUSR
_RwBf  _Rwho  __Host-XY  BFPRResults  USRLOC
.MSA.Auth.Nonce.<长哈希>
```

其中：

- `SRCHHPGUSR` 与 `SRCHUSR` 是页面视图状态（尺寸、DPI、时区、语言），浏览器首次渲染后才写入 —— 这也是\"先开一次浏览器再导出\"比\"自己拼 Cookie\"可靠的原因。
- `MUID`/`MUIDB` 是匿名用户 ID；`_EDGE_S` 带 `SID` 会话号。
- `.MSA.Auth.Nonce.*` 与登录相关，匿名会话里也存在，但不代表已登录。

**这些不是访问凭证，不含个人信息，也无法换取任何授权。** 抓它们只是为了让服务端把你的请求当成\"一个刚看过页面的普通访客\"。

### 8.5 两个层级的门槛

同一站点的不同端点，风控强度不一样：

| 层级 | 端点 | 门槛 |
|---|---|---|
| 文档导航级 | `/search`、`/images/search` | 高：连接指纹 + 完整会话 |
| 组件/片段级 | `/images/async`、`/AS/Suggestions`、`/OSJSON.aspx` | 低：合法 Cookie 即可（部分端点连 Cookie 都不要） |

工程含义：**能用片段级端点的，就不要碰文档级端点。** 图片分页走 `/images/async` 完全够用，不需要为了\"看起来像人\"去做文档级请求。

### 8.6 一份可复用的判定流程

```
1. 请求目标端点，记录 status / 字节数 / 关键结构计数
2. 用一个参数的两种取值（如 first=1 与 first=36）各请求一次
3. 比较两次结果集的标识集合（cid / md5 / url）
   - 有差异 → 参数生效，接口可用
   - 完全一致 → 进入 4
4. 在真实浏览器里对同一 URL 做一次 fetch，比较标识集合
   - 有差异 → 是环境/指纹问题，不是参数问题。停止调参。
   - 仍一致 → 参数确实无效，接受结论。
```

第 4 步是关键：它把\"参数问题\"和\"环境问题\"分开，避免在错误的方向上无限重试。

### 8.7 不要做的事

降级本身是服务端的判断结果。绕过它需要伪造连接指纹或规避防护 —— 本仓库不提供，也不会在 issue 里讨论。正确做法是接受\"这个端点在我的上下文里不可用\"，改用可用的端点，或者走官方授权渠道。

## 9. 字段与解析的通用坑

1. **`m` 与 `url` 属性都是 HTML 转义过的**（`&quot;` `&amp;`），不解转义就解析会得到一串字面量。
2. **JSON 里的 `trueSize` 是字符串**（`\"4\"`），不是数字。
3. **空输入返回不同结构**（见 §6.5），不要假设键一定存在。
4. **同一查询的不同批次结果会漂移**，不要把\"结果变了\"当成\"参数没生效\"。
5. **不要按 `Content-Type` 选解析器**：`/AS/Suggestions` 声明 JSON、实为 HTML。

## 10. 陷阱汇总

| # | 陷阱 | 事实 |
|---|---|---|
| 1 | 装饰性参数可剥离 | `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` 全部可去，只剩 `q` + `first` |
| 2 | `count` 被忽略 | `/images/async` 永远按服务端自己的 35 条一批返回（`ac:35`）；`count=10/35/100` 均为 148,482 字节 |
| 3 | curl 可翻图片页 | 带真实浏览器导出的会话 Cookie，`first` 可跨批（`/images/async`） |
| 4 | p1 ∩ p2 = 0 | `first=1` 与 `first=36` 重叠 0 条；第 3 批又与第 2 批重叠 6 条 |
| 5 | 越界仍返回数据 | `first=1000` → 200 与 11 条尾部残余 |
| 6 | Web `first` 外部无效 | 只有浏览器导航 / 浏览器内 `fetch()` 能到第 2 页 |
| 7 | Content-Type 说谎 | `/AS/Suggestions` 声明 JSON，实为 HTML |
| 8 | getquerylist 契约 | 必须带 `Referer`；`Accept: application/json` → 404 |
| 9 | 服务端拼写 | `CandicateQuery`（不是 `Candidate`）；`trueSize` 是字符串 |
| 10 | 高亮包裹 | `desc` 用 `U+E000`/`U+E001`（34/35 条）；`t` 用另一套机制；联想用 `<strong>` |

## 11. 方法论

### 11.1 三段式

```
① 找线索  →  从页面里读接口的形状（模板 / 参数名）
② 抓实际  →  看真实会话发出的请求长什么样
③ 剥离验证 →  一次只去掉一个参数，比较结果集
```

三段都做完，才有资格写\"这个参数必需/不必要\"。少任何一段都会得出错结论 —— 本仓库前期就因此把\"`first` 无效\"写错过一次（实际是会话降级）。

### 11.2 第①步：先看页面自述

现代搜索结果页会把分页接口模板直接内嵌在 HTML 里，因为它要交给前端 JS 用。图片搜索页里有：

```js
_w[\"DgConfig\"] = {
  \"aurl\": \"/images/async?q=%QUERY%\u0026async=content\u0026first=%FIRST%\u0026count=%COUNT%\"
          \"\u0026dgst=%DGSTATE%\u0026IID=%IID%\u0026SFX=%SFX%\u0026IG=%IG%\"
          \"\u0026CW=%CW%\u0026CH=%CH%\u0026CT=%CT%\",
  \"ac\": 35, \"ptp\": 1, \"rth\": 500, \"ella\": true, \"ellt\": 10000,
  \"vn\": \"images\", \"appns\": \"images\"
};
```

这一小段信息量极大：

- 端点路径与全部参数名（不用猜）
- `ac: 35` 解释了\"为什么 `count=100` 也只回 35 条\"
- `%QUERY%` 这类占位符说明这是模板，由前端填值

找法：

```bash
curl -sS 'https://cn.bing.com/images/search?q=%E7%8C%AB' -o page.html
grep -o 'DgConfig[^<]*' page.html | head -c 800
# 或直接搜占位符
grep -o '%QUERY%' -B1 -A1 page.html
```

同类线索：`_G.IG`、`IID`、`SFX`、`sfx`、`async`、`aurl`、`%[A-Z]*%`。凡是被 JS 当模板用的字符串，都会带 `%占位符%`。

页面里还能找到实际值（`IG:\"<32 hex>\"`），但**不要抄这些值当必需参数** —— 第 ③ 步会证明它们可以剥离。

### 11.3 第②步：让浏览器自己发一次

用 CDP 记录 `Network.requestWillBeSent` / `responseReceived`，然后**触发交互**（滚动、点击），而不是只看首屏 —— 首屏的请求里没有分页接口。

关键点：

- 滚动要滚动到真实底部，且分页是异步追加的，等 2–3 秒再看有没有新请求
- 记录**响应体**（`Network.getResponseBody`），不只看 URL；很多线索在响应 HTML 里
- 记录 `postData`（有些端点是 POST）

最省事的替代：页面内直接 `fetch()` 并用 `performance.getEntriesByType('resource')` 事后取 URL 列表 —— 长度不受日志截断影响：

```js
performance.getEntriesByType('resource')
  .filter(e => e.name.includes('/images/async'))
  .map(e => e.name)
```

本仓库就是这样拿到带 `imgbf` / `dgState` 的完整 URL 的。

### 11.4 第③步：剥离验证，一次只动一个变量

拿到\"全参数\"请求后，逐次去掉一个参数，比较结果集：

```python
base  = cids(full_url)                  # 全参数
for p in [\"imgbf\", \"dgState\", \"IG\", \"SFX\", \"iid\", \"cw\", \"ch\"]:
    got = cids(url_without(p))
    print(p, \"removable\" if got == base else \"REQUIRED\")
```

三条纪律：

1. **同一会话内做**。换会话后结果集会漂移，差异会被误判成\"参数必需\"。
2. **用集合比较，不用条数比较**。条数可能因为去重浮动 1–2 条，集合才说明是不是同一批。
3. **每个变量之间隔 1 秒以上**，避免被限速影响判断。

本次结果：`imgbf/dgState/IG/SFX/iid/cw/ch` 全部可剥离，只剩 `q` + `first`。

### 11.5 验证 `first` 语义：DOM 对齐法

\"`first=36` 是什么意思\"只靠响应看不出（可能是第 36 条，也可能是第 36 页、第 35 条之后）。做法是把它和**页面 DOM 的顺序**对齐：

1. 真实浏览器打开图片搜索，滚动加载到 ≥ 80 条
2. 按 DOM 顺序抽出前 80 条的 `cid` 列表，存为 `page_order`
3. 请求 `first=36`，取响应的第一条 `cid`
4. 比较：它等于 `page_order[35]`（0-based）还是 `page_order[36]`？

实测结果等于 `page_order[35]`，即 `first` 是 **1-based 起始序号**，第 36 条。方法本身不依赖对参数的猜测 —— 用页面自己的渲染顺序当参照物。

这个技巧适用于任何\"偏移量语义不明\"的分页参数。

### 11.6 区分\"参数失效\"与\"环境降级\"

最容易出错的一步。判据：在同一上下文里，用两个明显不同的参数值（`first=1` vs `first=36`）请求：

- 结果不同 → 参数生效
- 结果相同 → **不要马上写\"参数无效\"**，先换一个上下文（真实浏览器内 `fetch` 同一 URL）再测一次

在浏览器里不同、在 curl 里相同，就是环境问题。详见 §8。

本次踩坑记录：早期 7 组 curl 实验全部\"证明\" `first` 无效，直到在正常会话里点了一次\"下一页\"（首条从 `rust-lang.github.io` 变为 `corrode.dev`），才发现结论反了。

### 11.7 记录规范

| 要求 | 原因 |
|---|---|
| 带日期 | 这类接口无版本号，季度级变动 |
| 带环境（出口地区、客户端、是否登录） | 地域跳转与降级都会改变结果 |
| 带样本量 | \"35 条\"与\"35 条 × 1 次\"不是一回事 |
| 区分\"观察\"与\"推断\" | `cid` 与 `OIP` 的关系只是观察，未验证 |
| 不写未测的断言 | 曾写过\"空 `qry` 返回空容器\"，实测是另一套推荐容器，已改 |

推断必须显式标注为推断。读者据此做工程决策，混淆两者的代价由读者承担。

### 11.8 工具

| 用途 | 最小方案 |
|---|---|
| 单次请求与对照 | `curl`（`-o` 落盘，别只看 stdout） |
| 解析片段 | Python 标准库：`html.unescape` + `json.loads` |
| 抓真实请求 | Chrome CDP：`Network.enable` + `getResponseBody` |
| 页面内重放 | `fetch()` + `performance.getEntriesByType('resource')` |
| 无头浏览器 | chrome-headless-shell（`--remote-debugging-port`） |

不需要第三方爬虫框架。这个规模的观测，标准库 + curl + 一个无头浏览器就够；引入框架只会让\"到底谁发的请求\"变得不清楚。

### 11.9 常见误判

1. **把降级响应当成功**：200 + 结构完整 + 有真结果，但只有第 1 页。
2. **抄页面里的 `IG`/`SFX` 当必需参数**：它们是前端状态，剥离后结果不变。
3. **用条数判断参数是否生效**：条数会因去重浮动。
4. **跨会话比较**：结果集漂移会被误读成\"参数生效\"。
5. **凭 `Content-Type` 选解析器**：`/AS/Suggestions` 声明 JSON、实为 HTML。

## 12. 免责声明

- 与 Microsoft 无关联，未获授权或背书。
- 本文是对可公开观测的端点行为的事实记录，**不是**采集工具。不提供采集工具、指纹伪装、IP 轮换、验证码绕过方法。
- `https://www.bing.com/robots.txt`（108 行）对 `User-agent: *` 明确 Disallow 了本文记录的大部分端点：

```
User-agent: *
Disallow: /search
Disallow: /Search
Disallow: /images/async?
Disallow: /images/search?
Disallow: /images/searchbyimage
Disallow: /api/
Disallow: /th?
Disallow: /th$
Disallow: /copilotsearch?q=
Disallow: /url
```

- RSS 输出内嵌一段版权声明，限制的是**结果内容的使用与再分发**（不只是抓取），原文见仓库根目录 [NOTICE.md](../NOTICE.md) 第 2.2 节。
- 所有数字带实测日期与环境（2026-10-25，匿名会话，中国出口）；不同出口地区的端点路径与结果会不同。
- 降级是服务端的判定结果，本仓库不提供绕过（§8.7）。完整边界见仓库根目录 [NOTICE.md](../NOTICE.md)。
