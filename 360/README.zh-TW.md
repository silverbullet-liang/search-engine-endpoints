# 360 搜尋（so.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

> **結論**：3 個端點裡 2 個可用。圖片介面 `image.so.com/j` 是本倉庫四家引擎中唯一能直接取得結構化圖片資料的 JSON 介面（22 個頂層欄位、38 個結果欄位；`pn` 是「已載入筆數」而非頁碼，`list` 是累積集合，`rn` 被忽略）；輸入聯想 `sug.so.360.cn/suggest` 回傳 10 條純文字建議；Web 結果頁 `/s` 對 curl **與真實瀏覽器**都 302 至 `qcaptcha` 驗證碼。本文全部內容來自 2026-10-25 實測。

## 端點總表（2026-10-25 實測）

| 端點 | 協定 | 狀態 | 說明 |
|---|---|---|---|
| `GET https://www.so.com/s?q=` | HTML | **302 → 驗證碼** | 非瀏覽器用戶端被導向 `qcaptcha.so.com` |
| `GET https://image.so.com/j?q=&pn=&rn=&src=srp` | JSON | **200 可用** | 本倉庫四家中唯一可直接取得圖片結構化資料的介面 |
| `GET https://sug.so.360.cn/suggest?word=` | JSON | **200 可用** | 10 條純文字建議 |

## 端點 1：Web 搜尋 `/s`

### 請求方式

```http
GET https://www.so.com/s?q=<query>
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

（實測使用的請求標頭，記錄用，非「建議值」。）

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `q` | 是 | 查詢詞，URL 編碼 |
| `src` | 否 | 來源標記。觸發風控跳轉時伺服器端會寫入 `src=captcha` |
| `pn` | 否 | 頁碼。**未驗證**：本次環境未取得正常結果頁，無法確認語義 |
| `ie` | 否 | 編碼，`utf-8` |

### 請求範例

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
    allow_redirects=False,  # 不跟隨跳轉，先看是不是 302
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
if resp.status_code == 302 and "qcaptcha.so.com" in resp.headers.get("Location", ""):
    print("blocked: qcaptcha redirect")  # 真實瀏覽器同樣被擋
```

### 回應範例（真實資料節錄）

本次環境（curl 與真實瀏覽器結果一致）回傳 **302**，不是結果頁：

```http
HTTP/1.1 302 Found
Location: http://qcaptcha.so.com/?ret=https%3A%2F%2Fwww.so.com%2Fs%3Fq%3Dtest%26src%3Dcaptcha&tk=637949005982971707507298924113098
```

回應主體 0 位元組。跟隨跳轉後落地頁 `<title>` 為 `访问异常页面`，內文：

```
请输入验证码以便正常访问
网络或服务器异常
您的IP是：49.235.105.51
您使用的浏览器是：Mozilla/5.0 (X11; Linux x86_64) …
```

`tk` 每次請求都不同，是驗證碼會話票據，沒有複用價值。

### 欄位表

| 欄位 | 說明 |
|---|---|
| `ret` | 原始請求位址（URL 編碼）；伺服器端已把其中 `src` 寫為 `captcha` |
| `tk` | 驗證碼會話票據，每次請求都不同 |

### 陷阱

1. **這是驗證碼攔截，不是參數錯誤。** 換參數、補 Referer、換 UA 都不會改變結果——判據是來源 IP 與用戶端環境，不是請求內容。
2. 本次用**真實瀏覽器**（非 curl）造訪同一 URL，同樣落到 `qcaptcha`，說明該出口 IP 整體處於風控狀態。不同網路環境下的結果會不同，本記錄不能外推。
3. 因此本倉庫**沒有** 360 Web 結果頁的 HTML 結構記錄：拿不到真實結果頁，就不編造結構。
4. 攔截頁明示了判定依據（IP + 瀏覽器指紋）。繞過它屬於「規避技術措施」，不在本倉庫範圍內，見 [NOTICE.md](../NOTICE.md) 第 3 節。

## 端點 2：圖片搜尋（JSON）`image.so.com/j`

### 請求方式

```http
GET https://image.so.com/j?q=<query>&pn=<已載入筆數>&rn=<請求筆數>&src=srp
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://image.so.com/
Accept: */*
```

回應標頭：

```http
HTTP/2 200
Content-Type: application/javascript; charset=utf-8
```

注意是 `application/javascript` 而不是 `application/json`——解析時不要依 `Content-Type` 判斷，直接 `json.loads` 即可。

### 參數

| 參數 | 必填 | 實測行為 |
|---|---|---|
| `q` | 是 | 查詢詞，URL 編碼 |
| `pn` | 建議 | **不是頁碼，是「已載入筆數」**（見欄位表後的「分頁語義」） |
| `rn` | 建議 | 請求筆數。**實測被忽略**：`rn=30` 與 `rn=60` 回傳筆數差 ≤2 |
| `src` | 否 | 來源標記，`srp` 為結果頁 |

### 請求範例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.so.com/' \
  'https://image.so.com/j?q=%E7%8C%AB&pn=0&rn=30&src=srp' -o so.json
```

python（含正確的翻頁與去重方式）：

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
    data = resp.json()  # Content-Type 是 application/javascript，直接當 JSON 解析
    for item in data.get("list", []):
        if item["id"] not in seen:  # 去重只能靠 id（32 位十六進位），不能用陣列位置
            seen.add(item["id"])
            items.append(item)
    end = data.get("end", False)  # 是否到底看 end，不要看「筆數是否變少」
    pn = len(items)               # 「下一頁」是累加已取得的筆數，不是 pn+1
```

### 回應範例（真實資料節錄）

單次回應約 124 KB。結構（欄位名稱為真實值，取值已替換為範例網域）：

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

### 欄位表

頂層欄位（實測 22 個）：

| 欄位 | 型別 | 說明 |
|---|---|---|
| `total` | int | 結果總數。**同一查詢多次請求會浮動**（實測 1216 / 1222 / 1244），不能當精確值 |
| `end` | bool | 是否到底。`false` 表示還能繼續載入 |
| `sid` | string | 會話 ID |
| `list` | array | 結果陣列，見下 |
| `lastindex` | int | 最後一筆的序號 |
| `boxresult` | object | 聚合卡 / 專題位，本次為空物件 |
| `wordguess` | array | 相關搜尋詞，本次為空 |
| `sens` / `pornn` | — | 內容分級 / 敏感度標記 |
| `ran` / `ras` / `cuben` / `manun` / `kn` / `cn` / `gn` / `ps` / `pc` / `adstar` / `query_class` / `ceg` / `prevsn` | — | 伺服器端內部狀態，語義未驗證，取資料時忽略即可 |

結果欄位（`list[]`，實測 38 個鍵）：

| 欄位 | 說明 |
|---|---|
| `id` | 結果唯一識別，32 位十六進位——**去重就用它** |
| `title` | 標題，可能含網站名後綴 |
| `litetitle` | 短標題，常為空 |
| `width` / `height` | 原圖像素尺寸（**字串**，不是數字） |
| `imgsize` | 原圖體積文案，如 `160KB` |
| `imgtype` | 格式，如 `JPEG` / `PNG` |
| `link` | 原圖直連（`http://`，多為 360 自家 CDN） |
| `img` | 與 `link` 同值（歷史遺留的重複欄位） |
| `thumb` | 縮圖直連（`https://`） |
| `_thumb` | 帶尺寸前綴的縮圖，如 `/sdr/_240_/…`——**列表場景用這個** |
| `thumb_bak` / `_thumb_bak` | 與 `thumb` / `_thumb` 同值的備份欄位 |
| `grpcnt` | 字串 `"False"` |
| `thumbWidth` / `thumbHeight` | 縮圖尺寸（字串） |
| `site` / `dspurl` | 展示用網域 |
| `http` / `https` | CDN 主機名稱（無協定前綴） |
| `imgkey` | CDN 上的檔名 |
| `self_key` | 內容鍵（含副檔名），跨查詢穩定，可作備用去重鍵 |
| `key` | 10 碼短鍵 |
| `index` | 序號（字串）。**實測可能出現重複值**（見下） |
| `type` / `src` / `color` | 內部類型與篩選編碼，未驗證 |
| `source` | 來源 / 版權標記，如 `copyright_text_aigc` |
| `copyright_owner` | 版權方編碼，`0` 表示無 |
| `p_cluster` | 叢集編號，同組圖片共用 |
| `grpmd5` / `downurl` / `qqface_down_url` | 實測恆為字串 `"False"`，是歷史遺留的布林佔位 |
| `downurl_true` / `dsptime` / `comm_purl` | 實測恆為空字串 |
| `fnum` | 字串 `"0"` |
| `fixedSize` | 字串 `"False"` |

#### 分頁語義（重要）

`pn` 不是頁碼。實測三組：

| 請求 | `list` 筆數 | `index` 首/末 | 與上一組重疊 |
|---|---|---|---|
| `pn=0&rn=30` | 85 | 0 / 49 | — |
| `pn=30&rn=30` | 176 | 0 / 140 | 85（全部包含） |
| `pn=60&rn=30` | 234 | 0 / 140+ | 全部包含 |

三條結論：

1. **`list` 是累積集合，不是本頁增量。** `pn=30` 的回應包含 `pn=0` 的全部結果。
2. **`pn` 增大時順序會重排。** 兩次回應的前 3 筆 `id` 不完全相同（同一批內容，排序不同）。
3. **`rn` 無效。** 伺服器端依自己的節奏供應數量（一屏約 85–110 筆，隨 `pn` 增長）。

實務含意：去重必須用 `id`（或 `self_key`），不能用陣列位置；「下一頁」不是加 `pn=1`、`pn=2`，而是累加「已取得的筆數」；是否到底看 `end`，不要看「筆數是否變少」。

`index` 欄位實測出現重複序列（`[0,0,0,1,0,2,0,3…]`），語義未驗證，不要用它做游標。

### 陷阱

1. **介面對非瀏覽器用戶端開放**（curl 可直接呼叫），這與該網站的 Web 搜尋端點形成對比。
2. `"False"` 這類**字串化的布林**是最容易踩到的坑：`if (item["grpmd5"])` 在 Python 裡恆為真（非空字串）。判斷時必須明確比較字串。
3. 回傳的是 360 自家 CDN 的圖（`qhimg.com` / `qhimgs1.com`），不是第三方網站原圖——熱連線風險低於 Bing，但**仍應快取到自己的儲存空間**，不要在正式環境直接引用。
4. `total` 數字不可信（浮動 ±30），分頁不能依 `total` 計算頁數。
5. `index` 欄位語義未驗證，不要當游標使用。
6. 未驗證：`q` 為空時的行為、`pn` 上限、是否有尺寸/顏色/類型過濾器參數。本次環境未取得 Web 結果頁，無法從頁面控制項反查這些參數名。

## 端點 3：輸入聯想 `sug.so.360.cn/suggest`

### 請求方式

```http
GET https://sug.so.360.cn/suggest?word=<typed>
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `word` | 是 | 已輸入文字，URL 編碼（中文、英文皆可） |

其它參數（`type`、`output`、`callback` 等）**未驗證**，本次未觀察到影響。

### 請求範例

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
    words = [r["word"] for r in data["result"]]  # 固定 10 條，無高亮標記
```

### 回應範例（真實資料節錄）

回應標頭：

```http
HTTP/2 200
Content-Type: text/plain; charset=UTF-8
```

回應主體：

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
    …共 10 條
  ],
  "sleep": 21600,
  "sp": "",
  "src": "other",
  "ssid": "29d71c0f1d9a4be8a7751f53ef64c6c2",
  "version": "revise"
}
```

### 欄位表

| 欄位 | 型別 | 說明 |
|---|---|---|
| `errorcode` | int | `0` 為正常。非 0 時 `result` 可能不存在 |
| `query` | string | 回顯輸入 |
| `result` | array | 建議清單，**固定 10 條** |
| `result[].word` | string | 建議文字（原始值，無高亮標記） |
| `result[].face` | string | 建議類型標記。本次樣本恆為空字串 |
| `sleep` | int | `21600`（＝ 6 小時），推測為該查詢建議的快取有效期。**未驗證** |
| `ssid` | string | 會話 ID，32 位十六進位 |
| `ext` / `sp` / `src` / `version` | — | 內部標記（`src` 本次為 `other`，`version` 為 `revise`） |

### 陷阱

1. 純 JSON，無 JSONP 包裝、無 HTML、無高亮標記——四家中最容易解析的一個。
2. 中英文都回傳 10 條；中文建議詞為完整片語（如 `猫和老鼠动画片免费观看`），不是補全片段。
3. 建議詞本身是公開的查詢字串，不含第三方內容，可直接用於輸入框聯想。
4. 未驗證：空 `word` 的行為、筆數是否可調、是否有拼音/纠錯類型區分（`face` 恆空，無法據此判斷）。

## 合規狀態（robots.txt）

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

兩點必須看清：

1. 這份 robots **只針對萬用字元代理**（沒有為各家搜尋引擎單獨開口子），所以「我只是普通使用者」不能作為例外。
2. 唯一可用的圖片介面 `/j` **恰好**在禁止清單裡（`Disallow: /j?`）。「技術上打得通」與「被允許自動化存取」是兩件事。

## 免責聲明

本目錄內容為公開可觀測的 HTTP 介面事實記錄，用於互操作性研究與技術分析。

- 與 360 / 奇虎科技無任何關聯，未獲授權或背書。
- 不提供採集工具、不提供繞過驗證碼（`qcaptcha`）的方法、不提供指紋或 IP 偽裝方法。
- 端點無版本、無 SLA，隨時可能變更；所有數值帶實測日期，過期即失效。
- 依賴這些端點做產品，等於把可用性押在明確不歡迎自動化存取的第三方服務上。
- 完整邊界見倉庫根目錄 [NOTICE.md](../NOTICE.md)。
