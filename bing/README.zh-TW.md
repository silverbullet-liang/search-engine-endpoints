# 必應（Bing）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

## 1. 結論

- **網頁搜尋（`/search`）**：外部用戶端可用，但**只有第 1 頁** —— 無論補上什麼請求標頭、Cookie 或瀏覽器式脈絡，`first` 參數都不會生效。
- **圖片搜尋（`/images/async`）**：唯一可分頁的端點。**每批 35 筆**，`first` 是 **1-based 起始序號**，越界仍回傳**尾端殘餘**（`first=1000` 時 11 筆）。
- **`/OSJSON.aspx`**：真 JSON，OpenSearch 相容，**12 筆**。
- **`/AS/Suggestions`**：宣告 `Content-Type: application/json`，實際回傳的是 **HTML 片段**。
- **`/instantsearch/getquerylist`**：這批端點裡唯一真正結構化的搜尋結果 JSON；**必須帶 `Referer`**，且 `Accept` 不能宣告 `application/json`。
- 微軟已於 **2025-08-11 退場 Bing Search APIs**。下文全部是實測行為（2026-10-25，匿名工作階段，中國出口），從瀏覽器流量反推而來 —— 不是官方契約。

## 2. 端點總表

| 端點 | 協定 | 狀態（2026-10-25 實測，匿名工作階段） |
|---|---|---|
| `GET /search?q=` | HTML | 僅第 1 頁；`first` 對外部用戶端無效 |
| `GET /search?q=&format=rss` | XML | 可用；固定 10 筆 |
| `GET /videos/search?q=` | HTML | 可用；同一套 SSR 形態（單頁實測 610 個 `div.mc_vtvc` 卡片） |
| `GET /news/search?q=` | HTML | 本環境中回傳 15 KB 佔位頁（`<title>搜索 - Microsoft 必应</title>`，無結果卡片）；未能穩定取得內容 |
| `GET /images/search?q=` | HTML | 僅首屏；35 筆（zh-CN，檢視區 1440×900） |
| `GET /images/async?q=&first=&count=` | HTML 片段 | **可用；經 `first` 分頁**（需要真實工作階段 Cookie） |
| `GET /AS/Suggestions?...` | HTML 片段 | 可用；宣告 JSON；12 筆（zh-CN）/ 10 筆（en-US） |
| `GET /OSJSON.aspx?query=` | JSON | 可用；OpenSearch 格式；12 筆 |
| `GET /instantsearch/getquerylist?query=` | JSON | 可用；需要 `Referer` |
| `/copilotsearch?q=`、`/images/searchbyimage` | — | `robots.txt` 明確 Disallow；不測試、不記錄 |

本文使用的基準 URL：

```
GET https://cn.bing.com/search?q=<query>
GET https://www.bing.com/search?q=<query>     # 中國出口會 302 到 cn.bing.com
```

合併前的七篇分主題記錄（`web.md`、`image.md`、`suggest.md`、`related-queries.md`、`fields.md`、`session.md`、`method.md`）仍保留在本目錄，未做更動。

## 3. 背景：官方 API 已退場

微軟已於 **2025-08-11** 退場 Bing Search APIs（[官方公告](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)）。因此本文記錄的端點是透過觀察真實瀏覽器收發行為重建的：沒有 API key、沒有 SDK、沒有契約保證。下文每個數字都帶實測日期與環境；請當實測資料看，不要當承諾。

## 4. 網頁搜尋：`GET /search`

### 4.1 請求

無驗證。回傳 `text/html`，伺服器端渲染（SSR），結果直接在 HTML 裡。

請求標頭：正常的瀏覽器 `User-Agent` 就足以取得頁面。不需要任何自訂標頭 —— 補了也不改變分頁結果（見 4.3）。

```bash
curl -sS "https://cn.bing.com/search?q=rust+async+runtime" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o page.html
# 約 103 KB，10 筆 —— 永遠是第 1 頁，即使帶 first=11
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/search",
                 params={"q": "rust async runtime", "first": 11},
                 headers={"User-Agent": UA}, timeout=10)

print(len(r.content))                   # ~103 KB —— 降級頁
print(r.text.count('class="b_algo"'))   # 10 —— 永遠是第 1 頁
# 結果在 #b_results > li.b_algo（每頁 10 筆）；選擇器見 4.4。
```

### 4.2 參數

下表「實測」一欄是實測結論（2026-10-25，匿名工作階段），不是文件推測。

| 參數 | 語意 | 實測 |
|---|---|---|
| `q` | 查詢字串 | 有效 |
| `first` | 結果起始序號，1-based | **對瀏覽器有效，對外部 HTTP 用戶端無效**（見 4.3） |
| `count` | 期望筆數 | 無效（固定 10 筆） |
| `FORM` | 來源代碼，如 `QBLH` / `QBRE` / `PERE` | 不影響結果內容 |
| `mkt` | 市場，如 `zh-CN` / `en-US` | 生效（影響結果集與介面語言） |
| `setlang` | 介面語言 | 生效（介面） |
| `ensearch=1` | 強制英文結果 | 生效（`<title>` 變為 `<q> - Search`） |
| `cc` | 國家/地區 | 生效 |
| `qs` / `sp` / `sc` / `sk` / `pq` | 查詢連續性與改寫狀態 | 未觀察到單獨影響 |
| `cvid` | 工作階段內查詢 ID | 未觀察到單獨影響 |
| `FPIG` | 分頁指紋，由上一頁 HTML 產生 | 分頁時必需（但對外部用戶端仍不足，見 4.3） |
| `IG` | 請求關聯 ID（32 位十六進位） | 非必需 |
| `format=rss` | 切換到 RSS 輸出 | 生效（見 4.5） |
| `format=json` | —— | **被靜默忽略**，照常回傳 HTML |

`first` 的取值不必是 10 的倍數也可（`first=7` 會從第 7 筆開始），但頁面只算繪 10 筆。

### 4.3 `first` 為什麼對外部用戶端無效

瀏覽器裡點「下一頁」，URL 變成：

```
https://cn.bing.com/search?q=rust+async+runtime&FPIG=D465CFCF56764F37A8A060AD7B4AA9A8&first=11&FORM=PORE
```

結果真的換頁：首筆從 `rust-lang.github.io/async-book/...` 變為 `corrode.dev/blog/async/`，回應本文 306 KB。

同樣的 URL 改用 curl：

| 實驗 | 結果 |
|---|---|
| `first=11` 裸請求 | 第 1 頁，10 筆 |
| `first=11` + 匿名工作階段 Cookie | 第 1 頁，103 KB |
| `first=11` + `FPIG` + `FORM=PORE` | 第 1 頁 |
| 上述 + `Referer` 精確指向第 1 頁 | 第 1 頁 |
| 上述 + `sec-fetch-*` 全套 | 第 1 頁 |
| 上述 + `sec-ch-ua` 全套 | 第 1 頁 |
| 上述 + `accept-encoding: gzip, deflate, br, zstd` | 第 1 頁 |
| 瀏覽器內 `fetch()`（同源、同 Cookie） | **第 2 頁** |
| 瀏覽器導覽（點擊） | **第 2 頁** |

三點觀察：

1. 換頁在伺服器端確實存在，不是純前端替換；
2. 瀏覽器內 `fetch` 與 curl 走同樣的 TLS 堆疊外特性之外，唯一差別是請求指紋與瀏覽器發起的脈絡；
3. 補齊了所有可列舉的 HTTP 標頭仍然無效 → 判定訊號在 curl 無法偽造的層面（TLS/HTTP2 指紋或更底層的連線特徵）。

**三個不同查詢字 × `first=1/11/21` 交叉驗證**，結果集交集恆為 10/10，確認不是某個字的特殊行為。

工程含意：外部用戶端拿網頁搜尋結果**只能穩定拿到第 1 頁 10 筆**。需要更多結果時，正確路徑是換查詢字、用相關查詢擴充（見 §7），而不是琢磨怎麼翻頁。

### 4.4 回應結構

```html
<ol id="b_results">
  <li class="b_algo" data-id iid="SERP.5334">
    <h2><a href="https://www.kimi.com/" h="ID=SERP,…">標題文字</a></h2>
    <div class="b_caption">
      <p class="b_lineclamp2 b_algoSlug">摘要文字</p>
    </div>
    <cite>https://www.kimi.com</cite>
  </li>
  …
</ol>
```

| 選擇器 | 內容 |
|---|---|
| `#b_results` | 結果容器（1 個） |
| `li.b_algo` | 單筆自然結果，每頁 10 筆 |
| `li.b_algo h2 > a[href]` | 結果連結；`h` 屬性是該站內部的點擊追蹤標識，不是必需參數 |
| `li.b_algo .b_caption p` | 摘要（class 帶 `b_lineclampN`，N 為截斷行數） |
| `li.b_algo cite` | 顯示用網域/路徑（非正規 URL） |
| `span.sb_count` | 結果總數文案，如 `83,000 条结果`。這是**量級提示**，不精確 |
| `.b_pag` | 分頁控制；`a.sb_pagN` 為「下一頁」 |

注意：`li.b_algo` 之外還有廣告位、知識卡、影片卡等模組，class 名各不相同。不要用「所有 `<li>`」或「所有 `<h2><a>`」來取結果 —— 會混入非自然結果。

`sb_count` 在同一工作階段內對不同查詢回傳不同量級（實測 `kimi 游戏` → 83,000；`cat` → 456,000），但它不是可翻頁的總量承諾。

### 4.5 RSS 變體

```
GET /search?q=<query>&format=rss
```

- `Content-Type: text/xml; charset=utf-8`
- 固定 **10 筆**，`first` 與 `count` 均被忽略（四種組合實測回應本文位元組數完全相同：6082）
- 結構為標準 RSS 2.0：`channel > item`，`item` 內 `title` / `link` / `description`
- `link` 是原始目標 URL（不是跳轉鏈）
- **回應本文內含版權限制聲明**，原文見 [NOTICE.md](../NOTICE.md) 第 2.2 節。這段話限制的是結果內容的使用與再散布，不只是抓取行為。

範例（`q=cat`，節選）：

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

`channel > link` 裡保留著 `:80` 與 `http://` —— 是歷史遺留格式，不要據此建構請求。

| 元素 | 內容 |
|---|---|
| `channel > title` | `必应：<query>` |
| `channel > copyright` | 版權限制聲明（原文見 `NOTICE.md`） |
| `item > title` | 標題（可能包 `CDATA`） |
| `item > link` | 目標 URL（原始，非跳轉鏈） |
| `item > description` | 摘要，可能含 HTML 片段 |

固定 10 筆。`item` 順序即結果順序。

### 4.6 降級頁

同一查詢，兩種回應本文並存：~306 KB（完整頁，分頁生效）vs ~103 KB（只有 10 筆首屏結果、分頁不生效、部分指令碼被裁）。外部用戶端拿到的是降級頁。判準與成因見 §8。

### 4.7 陷阱

1. `first` 對外部用戶端永遠無效；只有瀏覽器導覽 / 瀏覽器內 `fetch()` 能到第 2 頁。
2. `count` 被忽略（固定 10 筆）；`format=json` 被靜默忽略。
3. 必須明確限定 `li.b_algo`，否則會混入廣告（`li.b_ad`）、知識卡（`li.b_ans`）等模組。
4. `cite` 是顯示文字，不是正規 URL；`sb_count` 是量級提示，不是可翻頁總量。
5. 103 KB + 200 OK 仍是降級頁（§8）。

## 5. 圖片搜尋：`/images/search` 與 `/images/async`

### 5.1 兩個端點分工

| 端點 | 作用 | 分頁 | 回傳 |
|---|---|---|---|
| `/images/search` | 首屏結果頁 | 否 | 完整 HTML（含外殼、指令碼、樣式） |
| `/images/async` | 後續批次 | **是** | HTML **片段**（無 `<html>`/`<body>`） |

**要拿資料只用 `/images/async`。** 首屏頁面的 `first` 參數被忽略，永遠回傳第一批。

### 5.2 `/images/async` —— 請求與最小可用參數

```
GET https://cn.bing.com/images/async?q=<query>&first=<1-based>&count=35&mmasync=1
```

請求標頭：瀏覽器送出 `User-Agent` 與 `Referer`（首屏頁 URL）。要翻頁則**需要真實工作階段 Cookie**（見 5.6 與 §8）。

剝離實驗（同一工作階段內，每次只去掉一個參數，比對結果集 `cid` 集合）：

| 組合 | 筆數 | 首筆 cid | 與全參數組一致 |
|---|---|---|---|
| A 全參數（`imgbf` + `dgState` + `IG` + `SFX` + `iid` + `cw/ch`） | 35 | `jue+tHyr` | — |
| B 去掉 `dgState` | 35 | `jue+tHyr` | ✅ |
| C 去掉 `imgbf` | 35 | `jue+tHyr` | ✅ |
| D 去掉 `IG` | 35 | `jue+tHyr` | ✅ |
| E 只剩 `q / first / count / mmasync` | 35 | `jue+tHyr` | ✅ |
| F `first=71` | 35 | `jcvGxm0i` | 換批（預期） |
| G `first=1` | 35 | `UFcCituS` | 回到首批（預期） |

**結論：`q`、`first` 足夠；`count` 無實際作用但建議帶上；其餘參數全部可選。**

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

# cookies.txt：用一般瀏覽器開一次圖片搜尋後匯出的 Cookie（Netscape 格式）。
# 這是一般瀏覽產生的工作階段，不是偽造。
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
print(len(mobjs))            # 35（接近尾端時偶為 34）
print(mobjs[0]["cid"], mobjs[0]["turl"], mobjs[0]["murl"])
# 跨批去重請用 md5（穩定），不要用 cid（與位置相關）。
```

### 5.3 `first`：1-based 起始序號與越界行為

- 頁面上第 36 筆結果（`a.iusc` 的第 36 個）的 `cid` 恰好是 `first=36` 回應的第一筆 → 語意是**從第 N 筆開始**，不是「第 N 頁」。
- 粒度由回傳筆數決定，實測固定 35（偶為 34，見 5.6）。
- 越界不會減到空：`first=1000` 仍回傳 200 與 **11 筆尾端殘餘**。不要用「回傳空」判斷結果耗盡，用「筆數為 0」或「與上一批重疊率高」來判斷。

### 5.4 `count` 被忽略

`count=10 / 35 / 100` 三種取值，回應本文位元組數與筆數完全相同（148,482 位元組 / 35 筆）。伺服器端依自己的頁面大小（35）回傳。頁面內嵌的設定也印證這一點：

```js
_w["DgConfig"] = {"aurl":"/images/async?q=%QUERY%&async=content&first=%FIRST%&count=%COUNT%&dgst=%DGSTATE%&IID=%IID%&SFX=%SFX%&IG=%IG%&CW=%CW%&CH=%CH%&CT=%CT%","ac":35,…}
```

`ac:35` 即單批筆數。

### 5.5 瀏覽器實際送出的完整 URL（備查）

捲動觸發無限載入時，瀏覽器帶的是：

```
/images/async?q=猫
  &first=36
  &count=35
  &cw=1440&ch=900          # 檢視區尺寸
  &relp=35
  &datsrc=I
  &layout=RowBased
  &apc=0
  &imgbf=<base64>          # 版面指紋，每批不同
  &mmasync=1
  &dgState=x*430_y*968_h*188_c*2_i*36_r*6   # 捲動位置狀態
  &IG=<32 hex>
  &SFX=2                   # 批次序號，遞增
  &iid=images.5612
```

`dgState` 的 `i*` 欄位與 `first` 同值。這些參數看起來像必需，實測全可剝離 —— 它們是給前端做版面復原用的，不是驗證。

### 5.6 翻頁（跨批次取結果）

`first` 對外部用戶端有效，但**需要一次瀏覽器工作階段的 Cookie**。沒有 Cookie 或工作階段被判定為自動化時，任何 `first` 都回落第 1 批（見 §8）。

```bash
# 1) 用一般瀏覽器開一次圖片搜尋，將該站 Cookie 匯出成 Netscape 格式檔案
#    （瀏覽器擴充功能或開發者工具皆可；這是一般瀏覽產生的工作階段，不是偽造）
# 2) 帶 Cookie 請求不同批次
for f in 1 36 71; do
  curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=$f&count=35&mmasync=1" \
    -b cookies.txt \
    -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
    -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
    -o "batch_$f.html"
done
```

實測結果：

| 請求 | 筆數 | 首筆 cid | 相鄰批次重疊 |
|---|---|---|---|
| `first=1` | 35 | `4QyC+UNQ` | — |
| `first=36` | 35 | `qBplLjJ8` | 與第 1 批 0 筆 |
| `first=71` | 34 | `rGwB5gmm` | 與第 2 批 6 筆 |

兩點必須知道：

1. **相鄰批次會有少量重複**（本樣本 6/35）。伺服器端結果集在翻頁過程中會輕微漂移，去重鍵用 `cid`。
2. **結果非確定性**。同一 `first` 隔一段時間再請求，`cid` 會變。這不是參數沒生效。

請求間隔保持在秒級，不要並行。頻率限制行為未做壓力測試，也不在本倉庫範圍內（見 `NOTICE.md` 第 3 節）。

### 5.7 回應結構與 `a.iusc` 欄位字典

片段開頭是 `<style>`，接著是 `<ul>`，**沒有 `<html>` / `<head>` / `<body>`**，可直接插進現有頁面：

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

重點：

- `m` 屬性的值是 **HTML 轉義後的 JSON**（`&quot;` → `"`，`&amp;` → `&`），必須先反轉義再 `json.loads`。
- 每個 `a.iusc` 在片段裡沒有子元素，縮圖由前端指令碼依 `turl` 注入。所以**不要**從 `<img src>` 取圖 —— 片段裡沒有 `<img>`。
- 外層 `li` 沒有穩定業務鍵，唯一可靠標識是 `m` 裡的 `cid`。
- 片段結尾會帶回 `sj_evt.bind('dg_init', …)` 之類的指令碼，忽略即可。

`m` 物件共 11 個鍵。實測 35 筆樣本中有 9 個鍵恆非空，2 個恆為空：

| 鍵 | 型別 | 實測非空率 | 含意 |
|---|---|---|---|
| `cid` | string | 35/35 | 結果標識，8 字元 base64（含 `+` `/`），如 `UFcCituS` |
| `purl` | string | 35/35 | 圖片**所在頁面**的 URL（不是圖片本身） |
| `murl` | string | 35/35 | 原圖直連（第三方 CDN，非該站網域） |
| `turl` | string | 35/35 | 縮圖 URL，該站 CDN |
| `md5` | string | 35/35 | 32 位十六進位，疑為原圖內容摘要，可用於跨批去重 |
| `shkey` | string | 35/35 | 44 字元 base64（結尾 `=`），用途未驗證 |
| `t` | string | 35/35 | 標題（原始文字，常帶網站名後綴，如 `…__财经头条`） |
| `mid` | string | 35/35 | 40 位十六進位，疑為圖片內容指紋，用途未驗證 |
| `desc` | string | 35/35 | 描述文字，含**私用區高亮字元**（見 5.8） |
| `sid` | string | 0/35 | 恆為空字串 |
| `cturl` | string | 0/35 | 恆為空字串 |

樣本（一筆完整記錄）：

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

### 5.8 去重鍵與 `U+E000` / `U+E001` 高亮包裝

- `cid`：**同一批次內**唯一，跨批次會變（同一張圖在 `first=1` 與 `first=36` 裡 `cid` 可能不同 —— 它是結果位置相關的短 ID）。
- `md5`：與內容相關，跨批次穩定，是更好的去重鍵。
- 相鄰批次實測重疊 6/35，用 `md5` 或 `murl` 去重都有效。

`desc` 裡比對詞被 `U+E000` / `U+E001`（Unicode 私用區）包住：

```
新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条
```

- 34/35 筆含這對字元。
- 直接算繪會顯示成豆腐方塊或看不見；寫進 JSON 也是非法可見字元。
- 處理方式二選一：**剝除**（`re.sub(r"[\ue000\ue001]", "", s)`），或**轉成標記**（`\ue000` → `<mark>`，`\ue001` → `</mark>`）。
- 注意：`t` 欄位的高亮用的是不同機制（有時完全不帶標記），兩個欄位不要用同一套清理邏輯。

### 5.9 縮圖 URL 構成

```
https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1
        └┬─┘                              └┬─┘ └──────────┬──────────┘ └──┬──┘
      分片 1-4                          固定路徑        圖片標識            規格參數
```

| 部分 | 說明 |
|---|---|
| `ts{1,2,3,4}.mm.bing.net` | 四台分片。同一批結果裡分布均勻（本樣本 10/7/7/7） |
| `ts{n}.explicit.bing.net` | 內容分級子網域，本樣本 4/35 命中（見下方說明） |
| `/th` | 縮圖端點，`robots.txt` 中 `Disallow: /th?` 與 `/th$` |
| `id=OIP.<…>` | 圖片標識，URL-safe base64 |
| `pid=15.1` | 規格/來源參數。改動它會得到不同尺寸的圖，但取值含意未公開驗證 |

`cid` 與 `OIP` 標識的關係（實測觀察，**未驗證為穩定規則**）：`cid=4QyC+UNQ` 與 `id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq` —— `cid` 的 `+` 換成 `-` 後正好是 `OIP` 值的前 8 個字元。所以 `cid`  看起來是該標識的前綴投影。不要依賴這個關係建構 URL：直接存 `turl`。

`th.bing.com` 是該 CDN 的另一個進入網域，同樣出現在部分歷史結果中。兩者互換性未做驗證。

**不要把 `murl` 當縮圖用**：它是第三方網站的原圖，體積可達數 MB，且隨時可能 404（對方刪圖）。列表情境用 `turl`。

內容分級子網域：除 `ts{1..4}.mm.bing.net` 外，還觀察到 `ts{n}.explicit.bing.net`。本樣本 35 筆中有 4 筆落在 `explicit` 子網域。這是伺服器端的內容分級標記，**不是**傳輸錯誤。需要乾淨結果的情境應據此過濾；本倉庫不展開該子網域的內容特性。

### 5.10 篩選器 `qft`

```
/images/async?q=猫&first=1&count=35&mmasync=1&qft=%2Bfilterui%3Aimagesize-large
```

`qft` 值是 `+filterui:<族>:<值>`，需 URL 編碼（`+` → `%2B`，`:` → `%3A`）。實測有效：

| `qft` | 與無過濾結果的重疊 |
|---|---|
| `+filterui:imagesize-large` | 5 / 35 |
| `+filterui:photo-photo` | 4 / 35 |
| `+filterui:color2-color` | 4 / 35 |
| `+filterui:face-face` | 0 / 35 |

`qft` 與 `first` 可組合（`first=36` + `imagesize-large` 實測回傳 35 筆，與首批不同）。

常見族與值（取自頁面篩選控制項，非窮舉）：

| 族 | 值範例 | 含意 |
|---|---|---|
| `imagesize` | `small` / `medium` / `large` / `wallpaper` | 尺寸級距 |
| `photo` | `photo` / `clipart` / `line` / `gif` | 圖片類型 |
| `color2` | `color` / `bw` / `mono` | 彩色 / 黑白 / 單色 |
| `face` | `face` / `portrait` | 含人臉 / 人像 |
| `license` | `public` / `share` / `sharecommercially` / `modify` | 授權範圍 |

`license` 族未在本輪實測（它依賴市場與合規狀態），列在此處僅供定位控制項之用。

### 5.11 `/images/search`（首屏）

```
GET https://cn.bing.com/images/search?q=<query>
```

- 回傳完整 HTML，結果同樣是 `a.iusc` + `m="{JSON}"`，**35 筆**（中文市場，檢視區 1440×900）
- `first` 參數被忽略：`first=1` 與 `first=36` 回傳同一批（首筆 `cid` 皆為 `UFcCituS`）
- 市場切換生效：`&ensearch=1&cc=us` 後變為 **25 筆**，內容完全不同
- 這個頁面的用途是拿外殼裡的中繼資訊（`IG`、`DgConfig`、篩選選項），不是拿資料

### 5.12 已知不存在 / 不可用

| 嘗試 | 結果 |
|---|---|
| `/images/api/v2/search` | 404 |
| `/images/api/custom/knowledge?q=&mkt=` | 404（CN 站無此端點；國際站未驗證） |
| `/images/async?...&format=json` | 忽略 `format`，回傳 HTML 片段 |
| `/images/search?...&format=rss` | 忽略，回傳 HTML |
| `q` 為空 | 302 轉址到圖片首頁 |
| `/images/searchbyimage` | `robots.txt` 明確 Disallow，本倉庫不測試、不記錄 |

`/images/svctrlpack?mmasync=1` 是「收藏/檢視」元件的資源包，不含結果資料。

### 5.13 陷阱

1. `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` 全部可剝離；真正起作用的只有 `q` + `first`。
2. `count` 被忽略 —— 伺服器端永遠依自己的 35 筆一批回傳（內嵌 `ac:35`）。
3. curl **帶真實瀏覽器匯出的工作階段 Cookie** 可翻頁；不帶則任何 `first` 都回落第 1 批。
4. 樣本中第 1 批 ∩ 第 2 批 = 0（`first=36` vs `first=1`）；第 3 批又與第 2 批重疊 6 筆 —— 結果集會漂移。
5. 越界仍回傳尾端殘餘（`first=1000` → 11 筆）；不要把「空」當耗盡。
6. `m` 屬性是 HTML 轉義後的 JSON；片段裡沒有 `<img>`；縮圖取 `turl`，不要取 `murl`。

## 6. 輸入建議：`/AS/Suggestions` 與 `/OSJSON.aspx`

### 6.1 兩個端點速覽

兩個端點做同一件事，格式完全不同。選哪個取決於你要不要 JSON。

| 端點 | `Content-Type` | 實際回傳 | 筆數 | 需要 Referer |
|---|---|---|---|---|
| `/AS/Suggestions` | `application/json` | **HTML `<ul>` 片段** | 12（zh-CN）/ 10（en-US） | 否 |
| `/OSJSON.aspx` | `application/json` | 真 JSON（OpenSearch 相容） | 12 | 否 |

`/AS/Suggestions` 的 `Content-Type` 宣告與內容不符是伺服器端行為 —— 它在 2026-10 的實測中穩定如此。不要按 `Content-Type` 選解析器。

### 6.2 `/AS/Suggestions`

```
GET /AS/Suggestions?pt=page.home&mkt=zh-CN&qry=<typed>&cp=<len>&cvid=<id>
```

| 參數 | 語意 | 必需 |
|---|---|---|
| `qry` | 已輸入文字 | 是 |
| `pt` | 輸入位置，如 `page.home`、`page.result` | 是 |
| `mkt` | 市場，如 `zh-CN` | 是（缺少時回傳 400） |
| `cp` | 游標位置（字元數），即 `len(qry)` | 是（缺少 → 400 `application/json` 空本文） |
| `cvid` | 工作階段內查詢 ID，16 位十六進位 | 是（可隨手產生，伺服器端會回填到結果 URL 裡） |

實際踩過的坑：只帶 `pt & qry` 會回傳 **400**，必須湊齊 `mkt`、`cp`、`cvid`。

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
print(r.headers["Content-Type"])   # application/json —— 但本文是 HTML
# 解析 li.sa_sg[query]；url 屬性要反轉義後才能當查詢參數用。
```

回應：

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

| 屬性 / 元素 | 內容 |
|---|---|
| `li.sa_sg[query]` | 建議文字（原始值，未高亮） |
| `li.sa_sg[url]` | 點擊後轉址的相對 URL（含 `qs`/`pq`/`sk`/`sc`/`cvid` 連續性參數） |
| `li.sa_sg[stype]` | 建議類型。實測取值 `MT` / `FT` / `LT`，語意未公開，推測與比對方式有關，**未驗證** |
| `li.sa_sg[id]` | `sa_<序號>`，自 5005 起遞增 |
| `li.sa_sg[h]` | 內部埋點標識（`ID=autosuggest,<序號>.<位置>`），無業務含意 |
| `span.sa_tm_text` | 高亮後的顯示文字，比對部分包在 `<strong>` 裡 |

高亮用 `<strong>` 而不是私用區字元，這點與圖片結果的 `desc` 不同（見 5.8）。

`url` 屬性裡的 `&amp;` 必須反轉義後才能當查詢參數用。

### 6.3 `/OSJSON.aspx`

```
GET /OSJSON.aspx?query=<typed>&form=OSDJAS
```

回傳 OpenSearch Suggestions 相容格式（Google 的同名格式）：

```json
["cat",
 ["cat","catti","cat vs dyj","catia下载","category","catena","catl","catti报名官网",
  "catalog","cat paw","cathay pacific","catime"],
 [],
 [],
 {"google:suggestrelevance":[1300,1299,1298,1297,1296,1295,1294,1293,1292,1291,1290,1289]}
]
```

| 索引 | 內容 |
|---|---|
| `[0]` | 原始查詢 |
| `[1]` | 建議字串陣列（本筆 12 項） |
| `[2]` | 描述陣列（本端點恆為空） |
| `[3]` | URL 陣列（本端點恆為空） |
| `[4]` | 中繼資料：`google:suggestrelevance` 為與 `[1]` 等長的相關度分數，單調遞減 |

`form=OSDJAS` 不參與結果，作為來源標記保留（沿用 OpenSearch 慣例）。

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
print(data[1])   # 12 筆建議字串；data[4]["google:suggestrelevance"] 是相關度分數
# 空輸入仍回傳 200 與當日熱搜詞 —— 見 6.5。
```

優點：JSON、不需 HTML 解析、無高亮標記、欄位對齊直觀。
缺點：沒有 `stype`，沒有可直接轉址的 URL，也沒有 `cvid` 連續性 —— 要自己組搜尋 URL。

### 6.4 選擇建議

- 需要**直接轉址**或想保留伺服器端的排序/連續性脈絡 → `/AS/Suggestions`（解析 `li[query]` 與 `li[url]`）
- 只需要**字串清單** → `/OSJSON.aspx`
- 兩者都不回傳圖片/商品等豐富建議，只有純文字。

### 6.5 邊界行為

**空輸入不等於空回應。** 這一點最容易讓解析器崩潰：

| 請求 | 結果 |
|---|---|
| `/AS/Suggestions?qry=&cp=0&…` | 200，5759 位元組，回傳完全不同的容器 `div.sa_drw_zis`（內含 `sa_zis_parent` 熱門推薦模組） |
| `/OSJSON.aspx?query=&form=OSDJAS` | 200，353 位元組，回傳**當日熱搜詞**：`["",["首部龙标AI电影上映","任泽平公众号被禁关注",…],…]` |

兩者都不是空陣列、也不是 `ul#sa_ul`。把解析器寫死成「建議清單」，在空輸入時會靜默拿到錯誤結構。

**筆數隨市場變化**：`mkt=zh-CN` 為 12 筆；`mkt=en-US` 為 10 筆，且 `<li>` 多一個 `sa_ent` 類別（實體類建議），`url` 直接指向 `/search?q=<實體名>`。

無 `count` 參數，筆數不可調。

### 6.6 陷阱

1. `/AS/Suggestions` 宣告 `application/json`，實為 HTML 片段 —— 按內容選解析器，別看標頭。
2. 五個參數全部必需；缺 `mkt` 或 `cp` → 400（後者本文為空 JSON）。
3. 空輸入回傳另一套容器 / 當日熱搜詞，不是空清單。
4. `url` 屬性是 HTML 轉義的；`stype` 語意未公開、未驗證。

## 7. 相關查詢：`/instantsearch/getquerylist`

### 7.1 請求契約

```
GET /instantsearch/getquerylist?query=<query>
```

用途：拿「與該查詢相關但不同的查詢」。因為網頁結果只能穩定拿到第 1 頁 10 筆（見 §4），這個端點是把涵蓋範圍擴出去的主要手段 —— 換查詢字比琢磨翻頁划算。

回傳 `application/json`，是這批端點裡**唯一真正的結構化搜尋結果資料**。

實測矩陣（`query=cat`，其他標頭預設）：

| 請求 | 結果 |
|---|---|
| 不帶任何自訂標頭 | **403**，空本文 |
| `Accept: */*`，無 `Referer` | **404**，70 KB HTML（回傳的是搜尋頁外殼） |
| `Accept: */*` + `Referer: https://cn.bing.com/…` | **200**，374 位元組 JSON |
| `Accept: application/json` + `Referer` | **404**，同樣 70 KB HTML |

兩個結論：

1. **必須帶 `Referer`**（該站任意路徑即可）。少了會 403 或 404 —— 典型防盜連。
2. **`Accept` 不能宣告 `application/json`**。宣告了反而被路由到靜態處理分支而 404。用 `*/*` 或乾脆不設。

第 2 條是反直覺的：越是「正確」地做內容協商，越拿不到資料。

### 7.2 請求範例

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
                          "Accept": "*/*",    # 不能是 application/json —— 宣告 JSON 會 404
                          "Referer": "https://cn.bing.com/search?q=cat"},  # 必需；任意路徑即可
                 timeout=10)
d = r.json()
items = (d.get("QueryList") or []) if isinstance(d, dict) else []   # 英文查詢回傳 {} —— 必須判空
for it in items:
    print(it["CandicateQuery"], it["Score"])  # 拼寫錯誤是伺服器端原文，照抄
```

### 7.3 回應與欄位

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

| 欄位 | 型別 | 說明 |
|---|---|---|
| `QueryList[].CandicateQuery` | string | 候選查詢。**欄位名拼寫就是 `CandicateQuery`**（伺服器端原文，不是 `Candidate`），照抄即可，不要「修正」 |
| `QueryList[].Score` | float | 相關度，0–1，降序排列 |
| `QueryList[].ModelResolver` | null | 本樣本恆為 null |
| `Extension.trueSize` | string | 實際筆數，**是字串不是數字**（`"4"`） |
| `ModelResolver` | object | 本樣本為空物件 |

`trueSize` 與 `len(QueryList)` 一致；型別不一致代表任何 `if (d.Extension.trueSize > 0)` 的寫法在強型別語言裡都會編譯失敗。

### 7.4 邊界行為

| 情況 | 結果 |
|---|---|
| 英文查詢（`query=rust+async`） | `200`，`{}` —— **最外層是空物件，沒有 `QueryList` 鍵** |
| 中文查詢 | 4 筆（本例） |
| 長查詢字串 | 未觀察到長度截斷，但筆數不穩定（2–6 筆） |

英文直接回傳 `{}` 是實測結果：這個端點在中英文市場的行為不對稱，取 `QueryList` 前必須判空，不能直接 `d["QueryList"]`。

建議寫法：

```python
items = (d.get("QueryList") or []) if isinstance(d, dict) else []
```

### 7.5 與其他端點的關係

| 想做的事 | 用哪個 |
|---|---|
| 使用者正在輸入，要補完 | `/AS/Suggestions` 或 `/OSJSON.aspx`（§6） |
| 已有一個查詢，要擴成一批相關查詢 | **本端點** |
| 要完整結果清單 | 無解：網頁只給 10 筆，圖片走 `/images/async` 分頁（§5） |

本端點與 `/AS/Suggestions` 的差別：前者是「這個查詢還能怎麼問」，後者是「這個詞還沒打完時該補什麼」。兩者結果不重疊（本例 `cat` 的相關查詢是 `catia…`，輸入建議是 `catti` / `cat vs dyj` 等）。

### 7.6 陷阱

1. 缺 `Referer` → 403/404；`Accept: application/json` 即使帶 `Referer` 也 404。
2. `CandicateQuery` 是伺服器端拼寫；`Extension.trueSize` 是字串。
3. 英文查詢回傳最外層 `{}`，無 `QueryList` 鍵；筆數不穩定（2–6 筆）。

## 8. 工作階段與降級：同一 URL 的兩種回應

### 8.1 兩種回應並存

同一組 URL，伺服器端會回傳**兩種不同的東西**，而兩者都是 `HTTP 200`。不辨識這一點，會得出「參數無效」這種錯誤結論。

| | 完整回應 | 降級回應 |
|---|---|---|
| `GET /search?q=rust…&first=11` | ~306 KB，分頁生效（第 2 頁） | ~103 KB，永遠是第 1 頁 |
| `GET /images/search?q=猫` | 捲動可持續載入（實測 35 → 70 → 205 筆） | 固定 35 筆，頁面高度 1701 px |
| 分頁 XHR | 正常送出，帶 `imgbf`/`dgState`/`SFX` | **完全不送** |
| 頁面內指令碼 | 完整 | 部分被裁，`dgst` 相關邏輯不存在 |

降級回應**看起來是成功的**：狀態碼 200、`Content-Type` 正確、HTML 結構完整、能解析出 10 筆真結果。只有比對位元組數或嘗試翻頁才會發現不對。

### 8.2 判準清單

出現以下任一訊號，表示目前工作階段已降級，此時「參數無效」的結論全部不可信：

| 訊號 | 觀察方式 |
|---|---|
| 圖片頁 `document.body.scrollHeight ≈ 1701`（一屏） | `eval "document.body.scrollHeight"` |
| 捲動後 `a.iusc` 數量不變（停在 35/70） | 捲動前後計數 |
| 網路面板無 `/images/async` 請求 | 擷取封包 |
| `/search` 回應本文 ~103 KB 而非 ~306 KB | 回應長度 |
| 出現 `vcf.bing.com/bd/verify?IID=BdVerify&…` | 擷取封包 |
| 出現 `/web/chlrate?partner=BD&status=bdvexc` | 擷取封包 |

`bdvexc` 是該站的防護判定結果標記。看到它就表示本次工作階段已被辨識為非人工瀏覽。

### 8.3 對照實驗

圖片 `/images/async`，同一個 `first=36`：

| 脈絡 | `first=36` 的結果 |
|---|---|
| headless 瀏覽器（降級工作階段） | 與 `first=1` 完全相同（35/35 重疊） |
| 帶合法 Cookie 的 curl | **不同批次**（重疊 0/35） |
| 反偵測瀏覽器（正常工作階段） | 不同批次，且可持續載入到 205 筆 |

網頁 `/search`，同一個 `first=11`：

| 脈絡 | 結果 |
|---|---|
| curl（無 Cookie） | 第 1 頁 |
| curl（17 項 Cookie） | 第 1 頁，103 KB |
| curl（+ `FPIG` + `Referer` + `sec-fetch-*` + `sec-ch-ua` + `br,zstd`） | 第 1 頁，103 KB |
| 瀏覽器**導覽** | 第 2 頁，306 KB |
| 瀏覽器內 `fetch()`（同源、同 Cookie） | 第 2 頁，306 KB |

七組外部用戶端全部失敗，兩種瀏覽器脈絡全部成功。

已排除的因素：

| 假設 | 實驗 | 結論 |
|---|---|---|
| 缺 Cookie | 補到 17 項，含 `SRCHHPGUSR`/`BFPRResults`/`USRLOC` | 排除 |
| 缺 `FPIG` | 帶上瀏覽器目前頁面產生的 `FPIG` | 排除 |
| `Referer` 不符 | 精確指向第 1 頁 URL | 排除 |
| 缺 `sec-fetch-*` | 全套 `dest/mode/site/user` + `upgrade-insecure-requests` | 排除 |
| 缺 `sec-ch-ua` | 全套 UA 客戶端提示 | 排除 |
| 壓縮協商影響後端分支 | `accept-encoding: gzip, deflate, br, zstd` + `--compressed` | 排除 |
| 需要 `rdr`/`rdrig` | 補上點擊時帶的這兩個參數 | 排除 |

剩下唯一未被排除的層：**連線本身的指紋**（TLS ClientHello / HTTP2 SETTINGS 與偽標頭順序）。瀏覽器內 `fetch` 與 curl 的差別也恰好在這一層 —— 同樣的 JS，同樣的 Cookie，只有連線特徵不同。

curl 8.14.1 不具備該能力（`--impersonate` 在官方建置中不存在）。本倉庫不安裝、不推薦、不提供任何指紋偽裝工具：那是 `NOTICE.md` 第 3 節明確劃在邊界外的事。

### 8.4 工作階段裡到底有什麼

匿名訪客（未登入）一次正常工作階段會下發這些 Cookie（只列名稱，不含值）：

```
_SS  _EDGE_V  _EDGE_S  MUID  MUIDB  MMCASM
SRCHUID  SRCHD  SRCHUSR  SRCHHPGUSR
_RwBf  _Rwho  __Host-XY  BFPRResults  USRLOC
.MSA.Auth.Nonce.<長雜湊>
```

其中：

- `SRCHHPGUSR` 與 `SRCHUSR` 是頁面檢視狀態（尺寸、DPI、時區、語言），瀏覽器首次算繪後才寫入 —— 這也是「先開一次瀏覽器再匯出」比「自己拼 Cookie」可靠的原因。
- `MUID`/`MUIDB` 是匿名使用者 ID；`_EDGE_S` 帶 `SID` 工作階段編號。
- `.MSA.Auth.Nonce.*` 與登入相關，匿名工作階段裡也存在，但不代表已登入。

**這些不是存取憑證，不含個人資訊，也無法換取任何授權。** 取得它們只是為了讓伺服器端把你的請求當成「一個剛看過頁面的普通訪客」。

### 8.5 兩個層級的門檻

同一網站的不同端點，風控強度不一樣：

| 層級 | 端點 | 門檻 |
|---|---|---|
| 文件導覽級 | `/search`、`/images/search` | 高：連線指紋 + 完整工作階段 |
| 元件/片段級 | `/images/async`、`/AS/Suggestions`、`/OSJSON.aspx` | 低：合法 Cookie 即可（部分端點連 Cookie 都不需要） |

工程含意：**能用片段級端點的，就不要碰文件級端點。** 圖片分頁走 `/images/async` 完全夠用，不需要為了「看起來像人」去做文件級請求。

### 8.6 一份可重用的判定流程

```
1. 請求目標端點，記錄 status / 位元組數 / 關鍵結構計數
2. 用一個參數的兩種取值（如 first=1 與 first=36）各請求一次
3. 比對兩次結果集的標識集合（cid / md5 / url）
   - 有差異 → 參數生效，端點可用
   - 完全一致 → 進入 4
4. 在真實瀏覽器裡對同一 URL 做一次 fetch，比對標識集合
   - 有差異 → 是環境/指紋問題，不是參數問題。停止調參。
   - 仍一致 → 參數確實無效，接受結論。
```

第 4 步是關鍵：它把「參數問題」和「環境問題」分開，避免在錯誤的方向上無限重試。

### 8.7 不要做的事

降級本身是伺服器端的判斷結果。繞過它需要偽造連線指紋或規避防護 —— 本倉庫不提供，也不會在 issue 裡討論。正確做法是接受「這個端點在我的脈絡裡不可用」，改用可用的端點，或是走官方授權管道。

## 9. 欄位與解析的通用陷阱

1. **`m` 與 `url` 屬性都是 HTML 轉義過的**（`&quot;` `&amp;`），不反轉義就解析會得到一串字面值。
2. **JSON 裡的 `trueSize` 是字串**（`"4"`），不是數字。
3. **空輸入回傳不同結構**（見 §6.5），不要假設鍵一定存在。
4. **同一查詢的不同批次結果會漂移**，不要把「結果變了」當成「參數沒生效」。
5. **不要按 `Content-Type` 選解析器**：`/AS/Suggestions` 宣告 JSON、實為 HTML。

## 10. 陷阱彙整

| # | 陷阱 | 事實 |
|---|---|---|
| 1 | 裝飾性參數可剝離 | `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` 全部可去，只剩 `q` + `first` |
| 2 | `count` 被忽略 | `/images/async` 永遠依伺服器端自己的 35 筆一批回傳（`ac:35`）；`count=10/35/100` 均為 148,482 位元組 |
| 3 | curl 可翻圖片頁 | 帶真實瀏覽器匯出的工作階段 Cookie，`first` 可跨批（`/images/async`） |
| 4 | p1 ∩ p2 = 0 | `first=1` 與 `first=36` 重疊 0 筆；第 3 批又與第 2 批重疊 6 筆 |
| 5 | 越界仍回傳資料 | `first=1000` → 200 與 11 筆尾端殘餘 |
| 6 | 網頁 `first` 外部無效 | 只有瀏覽器導覽 / 瀏覽器內 `fetch()` 能到第 2 頁 |
| 7 | Content-Type 說謊 | `/AS/Suggestions` 宣告 JSON，實為 HTML |
| 8 | getquerylist 契約 | 必須帶 `Referer`；`Accept: application/json` → 404 |
| 9 | 伺服器端拼寫 | `CandicateQuery`（不是 `Candidate`）；`trueSize` 是字串 |
| 10 | 高亮包裝 | `desc` 用 `U+E000`/`U+E001`（34/35 筆）；`t` 用另一套機制；輸入建議用 `<strong>` |

## 11. 方法論

### 11.1 三段式

```
① 找線索  →  從頁面裡讀端點的形狀（範本 / 參數名）
② 抓實際  →  看真實工作階段送出的請求長什麼樣
③ 剝離驗證 →  一次只去掉一個參數，比對結果集
```

三段都做完，才有資格寫「這個參數必需/不必要」。少任何一段都會得出錯誤結論 —— 本倉庫前期就因此把「`first` 無效」寫錯過一次（實際是工作階段降級）。

### 11.2 第①步：先看頁面自述

現代搜尋結果頁會把分頁端點範本直接內嵌在 HTML 裡，因為它要交給前端 JS 用。圖片搜尋頁裡有：

```js
_w["DgConfig"] = {
  "aurl": "/images/async?q=%QUERY%\u0026async=content\u0026first=%FIRST%\u0026count=%COUNT%"
          "\u0026dgst=%DGSTATE%\u0026IID=%IID%\u0026SFX=%SFX%\u0026IG=%IG%"
          "\u0026CW=%CW%\u0026CH=%CH%\u0026CT=%CT%",
  "ac": 35, "ptp": 1, "rth": 500, "ella": true, "ellt": 10000,
  "vn": "images", "appns": "images"
};
```

這一小段資訊量極大：

- 端點路徑與全部參數名（不用猜）
- `ac: 35` 解釋了「為什麼 `count=100` 也只回 35 筆」
- `%QUERY%` 這類預留位置表示這是範本，由前端填值

找法：

```bash
curl -sS 'https://cn.bing.com/images/search?q=%E7%8C%AB' -o page.html
grep -o 'DgConfig[^<]*' page.html | head -c 800
# 或直接搜預留位置
grep -o '%QUERY%' -B1 -A1 page.html
```

同類線索：`_G.IG`、`IID`、`SFX`、`sfx`、`async`、`aurl`、`%[A-Z]*%`。凡是被 JS 當範本用的字串，都會帶 `%預留位置%`。

頁面裡還能找到實際值（`IG:"<32 hex>"`），但**不要抄這些值當必需參數** —— 第 ③ 步會證明它們可以剝離。

### 11.3 第②步：讓瀏覽器自己送一次

用 CDP 記錄 `Network.requestWillBeSent` / `responseReceived`，然後**觸發互動**（捲動、點擊），而不是只看首屏 —— 首屏的請求裡沒有分頁端點。

重點：

- 捲動要捲到真正底部，且分頁是非同步追加的，等 2–3 秒再看有沒有新請求
- 記錄**回應本文**（`Network.getResponseBody`），不只看 URL；很多線索在回應 HTML 裡
- 記錄 `postData`（有些端點是 POST）

最省事的替代做法：在頁面內直接 `fetch()` 並用 `performance.getEntriesByType('resource')` 事後取 URL 清單 —— 長度不受日誌截斷影響：

```js
performance.getEntriesByType('resource')
  .filter(e => e.name.includes('/images/async'))
  .map(e => e.name)
```

本倉庫就是這樣拿到帶 `imgbf` / `dgState` 的完整 URL 的。

### 11.4 第③步：剝離驗證，一次只動一個變數

拿到「全參數」請求後，逐次去掉一個參數，比對結果集：

```python
base  = cids(full_url)                  # 全參數
for p in ["imgbf", "dgState", "IG", "SFX", "iid", "cw", "ch"]:
    got = cids(url_without(p))
    print(p, "removable" if got == base else "REQUIRED")
```

三條紀律：

1. **在同一工作階段內做**。換工作階段後結果集會漂移，差異會被誤判成「參數必需」。
2. **用集合比對，不用筆數比對**。筆數可能因為去重浮動 1–2 筆，集合才說明是不是同一批。
3. **每個變數之間隔 1 秒以上**，避免被限速影響判斷。

本次結果：`imgbf/dgState/IG/SFX/iid/cw/ch` 全部可剝離，只剩 `q` + `first`。

### 11.5 驗證 `first` 語意：DOM 對齊法

「`first=36` 是什麼意思」只靠回應看不出來（可能是第 36 筆，也可能是第 36 頁、第 35 筆之後）。做法是把它和**頁面 DOM 的順序**對齊：

1. 真實瀏覽器開啟圖片搜尋，捲動載入到 ≥ 80 筆
2. 依 DOM 順序抽出前 80 筆的 `cid` 清單，存為 `page_order`
3. 請求 `first=36`，取回應的第一筆 `cid`
4. 比對：它等於 `page_order[35]`（0-based）還是 `page_order[36]`？

實測結果等於 `page_order[35]`，即 `first` 是 **1-based 起始序號**，第 36 筆。方法本身不依賴對參數的猜測 —— 用頁面自己的算繪順序當參照物。

這個技巧適用於任何「位移量語意不明」的分頁參數。

### 11.6 區分「參數失效」與「環境降級」

最容易出錯的一步。判準：在同一脈絡裡，用兩個明顯不同的參數值（`first=1` vs `first=36`）請求：

- 結果不同 → 參數生效
- 結果相同 → **不要馬上寫「參數無效」**，先換一個脈絡（真實瀏覽器內 `fetch` 同一 URL）再測一次

在瀏覽器裡不同、在 curl 裡相同，就是環境問題。詳見 §8。

本次踩坑記錄：早期 7 組 curl 實驗全部「證明」`first` 無效，直到在正常工作階段裡點了一次「下一頁」（首筆從 `rust-lang.github.io` 變為 `corrode.dev`），才發現結論反了。

### 11.7 記錄規範

| 要求 | 原因 |
|---|---|
| 帶日期 | 這類端點無版本號，季度級變動 |
| 帶環境（出口地區、用戶端、是否登入） | 地域轉址與降級都會改變結果 |
| 帶樣本數 | 「35 筆」與「35 筆 × 1 次」不是一回事 |
| 區分「觀察」與「推論」 | `cid` 與 `OIP` 的關係只是觀察，未驗證 |
| 不寫未測的斷言 | 曾寫過「空 `qry` 回傳空容器」，實測是另一套推薦容器，已改 |

推論必須明確標註為推論。讀者據此做工程決策，混淆兩者的代價由讀者承擔。

### 11.8 工具

| 用途 | 最小方案 |
|---|---|
| 單次請求與對照 | `curl`（`-o` 落地存檔，別只看 stdout） |
| 解析片段 | Python 標準函式庫：`html.unescape` + `json.loads` |
| 擷取真實請求 | Chrome CDP：`Network.enable` + `getResponseBody` |
| 頁面內重播 | `fetch()` + `performance.getEntriesByType('resource')` |
| 無頭瀏覽器 | chrome-headless-shell（`--remote-debugging-port`） |

不需要第三方爬蟲框架。這個規模的觀測，標準函式庫 + curl + 一個無頭瀏覽器就夠；引入框架只會讓「到底是誰送的請求」變得不清楚。

### 11.9 常見誤判

1. **把降級回應當成功**：200 + 結構完整 + 有真結果，但只有第 1 頁。
2. **抄頁面裡的 `IG`/`SFX` 當必需參數**：它們是前端狀態，剝離後結果不變。
3. **用筆數判斷參數是否生效**：筆數會因去重浮動。
4. **跨工作階段比對**：結果集漂移會被誤讀成「參數生效」。
5. **憑 `Content-Type` 選解析器**：`/AS/Suggestions` 宣告 JSON、實為 HTML。

## 12. 免責聲明

- 與 Microsoft 無關聯，未獲授權或背書。
- 本文是對可公開觀測的端點行為的事實記錄，**不是**採集工具。不提供採集工具、指紋偽裝、IP 輪替、驗證碼繞過方法。
- `https://www.bing.com/robots.txt`（108 行）對 `User-agent: *` 明確 Disallow 了本文記錄的大部分端點：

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

- RSS 輸出內嵌一段版權聲明，限制的是**結果內容的使用與再散布**（不只是抓取），原文見倉庫根目錄 [NOTICE.md](../NOTICE.md) 第 2.2 節。
- 所有數字都帶實測日期與環境（2026-10-25，匿名工作階段，中國出口）；不同出口地區的端點路徑與結果會不同。
- 降級是伺服器端的判定結果，本倉庫不提供繞過（§8.7）。完整邊界見倉庫根目錄 [NOTICE.md](../NOTICE.md)。
