# 百度搜尋（baidu.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

> **結論**：4 個端點裡只有輸入聯想可用。`sugrec` 回傳純 JSON（UTF-8），`su` 回傳 JSONP（GBK，需剝除回呼並以 GBK 解碼）；Web 結果頁 `/s` 對 curl 302 至 `wappass` 圖形驗證碼（同一 URL 在真實瀏覽器為 200）；圖片介面 `search/acjson` 對 curl 回傳 200 + `{"antiFlag":1,"message":"Forbid spider access"}` 拒絕 JSON。風控判定對象是用戶端環境，不是 IP。本文全部內容來自 2026-10-25 實測。

## 端點總表（2026-10-25 實測）

| 端點 | 協定 | curl | 真實瀏覽器 |
|---|---|---|---|
| `GET https://www.baidu.com/s?wd=` | HTML | **302 → 驗證碼** | **200 正常結果** |
| `GET https://image.baidu.com/search/acjson` | JSON | **200 但拒絕** | 回應主體未取得¹ |
| `GET https://www.baidu.com/sugrec?prod=pc&wd=` | JSON | **200 可用** | 可用 |
| `GET https://suggestion.baidu.com/su?wd=&cb=` | JSONP（GBK） | **200 可用** | 可用 |

¹ 該介面在 headless 瀏覽器裡回應主體為空（`len=0`）；首屏圖片由伺服器端渲染進 HTML，介面只用於翻頁。本倉庫不記錄取得正常回應的規避方式。

百度是本倉庫三家中唯一「Web 結果頁在真實瀏覽器裡可用」的——風控判定對象是用戶端環境（TLS / HTTP2 指紋、瀏覽器行為特徵），不是 IP：同一台機器、同一個出口 IP，只是換了用戶端，結果就不同。

## 端點 1：Web 搜尋 `/s`

### 請求方式

```http
GET https://www.baidu.com/s?wd=<query>&ie=utf-8
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `wd` | 是 | 查詢詞，URL 編碼 |
| `ie` | 否 | 輸入編碼，`utf-8` 或 `gbk` |
| `rn` | 否 | 每頁筆數。**未驗證**：本次環境未取得結果頁，無法確認語義 |
| `pn` | 否 | 起始偏移。**未驗證**，原因同上 |
| `tn` | 否 | 結果頁模板，如 `baiduhome_pg`、`index`。未驗證 |
| `rsv_spt` / `f` / `rsv_pq` | 否 | 內部標記，未見影響 |

`rn` / `pn` 這類分頁參數沒有實測結論——拿不到正常結果頁就不寫，這是本倉庫的規矩。

### 請求範例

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
    allow_redirects=False,  # 不跟隨跳轉，先看是不是 302
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
if resp.status_code == 302 and "wappass.baidu.com" in resp.headers.get("Location", ""):
    print("blocked: captcha redirect")  # 外部 HTTP 用戶端的常態
```

### 回應範例（真實資料節錄）

外部 HTTP 用戶端拿到 **302**（不是結果頁）：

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

回應主體 416 位元組：

```html
<a href="https://wappass.baidu.com/static/captcha/tuxing_v2.html?&amp;logid=…">Found</a>.
```

`tuxing_v2` 是圖形驗證碼頁。

同一 URL 在真實瀏覽器裡：

```
location.href      https://www.baidu.com/s?wd=test
document.title     test_百度搜索
body.scrollHeight  3232
body.innerText     "百度一下 百度首页设置登录 网页 图片 资讯 视频 笔记 地图 贴吧 文库 更多 搜索工具 相关搜索 test的用法和搭配 …"
```

**結論：同一個 URL，curl 302 到驗證碼，瀏覽器 200 正常回傳結果。**

### 欄位表

`Location` 的參數含義（按字面推斷，未驗證）：

| 欄位 | 說明 |
|---|---|
| `logid` | 請求日誌 ID |
| `ak` | 應用識別（固定值） |
| `backurl` | 驗證後回跳位址 |
| `ext` | 加密上下文 |
| `signature` | 簽章 |
| `timestamp` | 秒級時間戳 |

### 陷阱

1. **302 的 `Location` 每次都不同**（`logid`、`ext`、`signature`、`timestamp` 會變化），不可複用。
2. 頁面需要 JS 才能完整渲染（瀏覽器裡 `scrollHeight` 3232，含非同步模組），純 HTML 解析即便拿到回應也不完整。
3. 想穩定取得百度搜尋結果，唯一正當路徑是官方 API（百度智能雲千帆 / 搜尋開放平台），不是這個端點。
4. 本文件不提供任何「讓 curl 變成瀏覽器」的方法。

## 端點 2：圖片搜尋（JSON）`search/acjson`

### 請求方式

```http
GET https://image.baidu.com/search/acjson?tn=resultjson_com&word=<query>&pn=<offset>&rn=30&gsm=<hex>
```

### 請求標頭

瀏覽器內觀測到的請求標頭：

```http
User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/156.0.8078.47 Safari/537.36
Referer: https://image.baidu.com/search/index?tn=baiduimage&word=%E7%8C%AB
Accept: application/json, text/plain, */*
```

回應標頭（值得注意的兩條）：

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://image.baidu.com
Access-Control-Allow-Credentials: true
Bdqid: 7cc748a2122f5c47
Lid: 7cc748a2122f5c47
```

`Access-Control-Allow-Origin` 被鎖定為 `https://image.baidu.com`，所以**跨網域頁面無法直接讀取這個介面**（CORS 會擋），只能在同源頁面內呼叫。

### 參數

| 參數 | 必填 | 實測說明 |
|---|---|---|
| `tn` | 是 | 固定值 `resultjson_com`，決定回傳 JSON |
| `word` | 是 | 查詢詞，URL 編碼 |
| `pn` | 是 | 起始偏移。瀏覽器實測只對 `pn=30`、`pn=60` 發請求（首屏是伺服器端渲染，不呼叫介面） |
| `rn` | 否 | 每頁筆數，實測固定 `30` |
| `gsm` | 否 | 分頁標記，**實測等於 `pn` 的十六進位**：`pn=30 → 1e`、`pn=60 → 3c`。兩例吻合，未見其它取值說明 |
| `ie` | 否 | 編碼，`utf-8` |
| `fp` | 否 | 固定 `result` |
| `fr` | 否 | 空字串 |
| `ala` | 否 | `0` |
| `applid` | 否 | 19 位會話級應用 ID，由頁面生成（每次會話不同） |
| `nojc` | 否 | `0` |
| `newReq` | 否 | `1` |
| `ipn` / `ct` / `queryWord` | 否 | 歷史參數，`rn=30` 情境下可省略（實測仍回傳拒絕回應，未驗證正常情境） |

瀏覽器實際發出的完整 URL（觀測值，`applid` 每次不同）：

```
https://image.baidu.com/search/acjson
  ?tn=resultjson_com&word=%E7%8C%AB&ie=utf-8&fp=result&fr=&ala=0
  &applid=8964688226984249294
  &pn=30&rn=30&nojc=0&gsm=1e&newReq=1
```

### 請求範例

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
data = resp.json()  # HTTP 200，但內容可能是拒絕
if data.get("antiFlag") == 1:
    # antiFlag=1 必須當作失敗處理：{"antiFlag":1,"message":"Forbid spider access",...}
    raise RuntimeError(data.get("message"))
```

### 回應範例（真實資料節錄）

外部用戶端（curl）得到 **HTTP 200 + 拒絕 JSON**，83 位元組：

```json
{"antiFlag":1,"message":"Forbid spider access","bfe_log_id":"10155720265341393354"}
```

在 headless 瀏覽器（`HeadlessChrome/156` UA）裡，同一個請求回傳 **200 且回應主體為空**（`len=0`）。

這兩種表現都是拒絕，不是「參數不對」：換成瀏覽器 UA、補 `applid`、改 `gsm` 都不會變成正常結果。正常結果只會在被認可的真實瀏覽器會話裡出現，本倉庫不記錄取得它的方式。

### 欄位表

| 欄位 | 說明 |
|---|---|
| `antiFlag` | `1` = 命中反爬。**這是關鍵判據**：HTTP 200 但內容不是結果 |
| `message` | `Forbid spider access`，伺服器端明示拒絕 |
| `bfe_log_id` | 請求追蹤 ID，回報問題時可提供 |

### 陷阱

1. **首屏不走這個介面。** 瀏覽器開啟 `/search/index?tn=baiduimage&word=` 時，首屏圖片由伺服器端渲染進 HTML；介面從 `pn=30` 才開始使用。所以「介面」與「頁面結構」是兩套資料來源。
2. **`antiFlag` 必須當作失敗處理。** 任何只判斷 `status == 200` 的用戶端都會把拒絕當成功。
3. `gsm` 與 `pn` 的十六進位對應是可驗證的規律（兩個樣本：`30 → 1e`、`60 → 3c`），但未做窮舉驗證，不要據此構造非常規偏移。
4. CORS 鎖定同源，跨網域頁面拿不到（這是伺服器端的正常配置，不是 bug）。
5. 未驗證：`rn` 上限、`pn` 上限、`gsm` 缺失時的行為、是否有尺寸/顏色過濾器參數。本次環境沒有拿到正常回應，這些一律不寫。

## 端點 3：輸入聯想 `sugrec`（JSON）

### 請求方式

```http
GET https://www.baidu.com/sugrec?prod=pc&wd=<typed>&ie=utf-8
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `prod` | 是 | 固定 `pc`（桌面端） |
| `wd` | 是 | 已輸入文字 |
| `ie` | 否 | 編碼，`utf-8` |

### 請求範例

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
sugs = [item["q"] for item in resp.json().get("g", [])]  # 10 條建議文字
```

### 回應範例（真實資料節錄）

`Content-Type: text/plain; charset=UTF-8`，1385 位元組：

```json
{
  "q": "cat",
  "p": false,
  "g": [
    { "type": "sug", "sa": "s_1", "q": "catch",      "no_ai_sug": false },
    { "type": "sug", "sa": "s_2", "q": "catia软件",   "no_ai_sug": false },
    { "type": "sug", "sa": "s_3", "q": "cat怎么读音", "no_ai_sug": false },
    { "type": "sug", "sa": "s_4", "q": "cat中文翻译", "no_ai_sug": false }
    …共 10 條
  ],
  "slid": "…",
  "queryid": "…"
}
```

### 欄位表

| 欄位 | 說明 |
|---|---|
| `q` | 回顯輸入 |
| `p` | 布林，語義未驗證（樣本恆 `false`） |
| `g` | 建議陣列，固定 10 條 |
| `g[].q` | 建議文字 |
| `g[].type` | 樣本恆 `sug` |
| `g[].sa` | 埋點標識 `s_1`…`s_10`，無業務含義 |
| `g[].no_ai_sug` | 布林，是否抑制 AI 建議，樣本恆 `false` |
| `slid` / `queryid` | 會話 / 查詢 ID |

優點：純 JSON、UTF-8、欄位規整。缺點：建議文字**不帶高亮**，無法知道匹配了哪幾個字。

### 陷阱

1. 固定回傳 10 條，無 `count` 參數（未驗證其它參數能否改條數）。
2. 建議文字無高亮標記；兩個聯想端點都拿不到匹配位置。
3. 空輸入行為未測——不寫未驗證的結論。

## 端點 4：輸入聯想 `su`（JSONP / GBK）

### 請求方式

```http
GET https://suggestion.baidu.com/su?wd=<typed>&cb=<callback>
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `wd` | 是 | 已輸入文字 |
| `cb` | 否 | 回呼函式名稱（未驗證省略時的預設值） |

### 請求範例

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
text = resp.content.decode("gbk")                        # 內容以 GBK 解碼，別用 UTF-8（否則中文亂碼）
inner = re.match(r"^cb\((.*)\);$", text, re.S).group(1)  # 剝掉 cb( 與 );
inner = re.sub(r"([{,])(\w+):", r'\1"\2":', inner)       # 裸鍵名補引號
sugs = json.loads(inner)["s"]                            # 這才是合法 JSON，10 條
```

### 回應範例（真實資料節錄）

`Content-Type: text/javascript; charset=gbk`，160 位元組：

```javascript
cb({q:"cat",p:false,s:["catch","cat中文翻译","catia软件","cat怎么读音","category","catch up","cater","catalog","catalogue","cathy"]});
```

### 欄位表

| 欄位 | 說明 |
|---|---|
| `cb(...)` | 回呼名稱即請求裡的 `cb` 參數（未驗證省略時的預設值） |
| `q` | 回顯輸入 |
| `p` | 布林，樣本恆 `false` |
| `s` | 建議字串陣列，10 條 |

### 陷阱

1. **這不是合法 JSON**：鍵名沒有引號，外層是函式呼叫。解析前必須：剝掉 `<cb>(` 與 `);`；把裸鍵名補引號（或直接用 `json5` / 正規表示式提取）；內容以 **GBK** 解碼，別用 UTF-8（否則中文全是亂碼）。
2. 固定 10 條，無 `count` 參數。
3. `suggestion.baidu.com/robots.txt` 回傳 **302**，跳轉到 `http://www.baidu.com/search/error.html`——該子網域沒有獨立規則檔，適用父網域約束。

## 合規狀態（robots.txt）

`https://www.baidu.com/robots.txt` 共 165 行，16 個 `User-agent` 段，結尾是萬用字元段：

```
User-agent: *
Disallow: /
```

`https://image.baidu.com/robots.txt` 共 50 行，15 個 `User-agent` 段。注意它給具名爬蟲的是 `Allow: /`：

```
User-agent: Baiduspider
Allow: /
Disallow: /pcdutu
…

User-agent: *
Disallow: /
```

兩條必須看清：

1. 對**具名**搜尋引擎爬蟲基本全站放行；
2. 對**萬用字元代理**（也就是任何未報名的用戶端）是 `Disallow: /`，全站禁止。

所以「百度允許抓取」這句話只對被認可的爬蟲成立。第三方程式屬於萬用字元，落在 `Disallow: /` 之內。

## 免責聲明

- 與百度 / 北京百度網訊科技無任何關聯，未獲授權或背書。
- 不提供採集工具，不提供繞過 `wappass` / `antiFlag` 驗證的方法，不提供指紋或 IP 偽裝方法。
- 端點無版本、無 SLA；數值帶實測日期，環境不同結論可能不同（尤其風控相關結論）。
- 完整邊界見倉庫根目錄 [NOTICE.md](../NOTICE.md)。
