# 搜狗搜尋（sogou.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

> **結論**：3 個端點在本次環境全部被攔截，而且都以「看起來像成功」的方式拒絕：Web 結果頁 `/web` 302 至 `/antispider/?antip=web_sh2`；圖片介面 `napi/pc/searchList` 回傳 200 + `{"status":1,"info":"forbid","data":null}`（結構最規整、最容易誤判成成功）；輸入聯想 `suggnew/ajajjson` 回傳 200 + 0 位元組。本文的重點是辨識這三種拒絕形態——不要把它們當成參數錯誤或解析問題。本文全部內容來自 2026-10-25 實測。

## 端點總表（2026-10-25 實測）

| 端點 | 協定 | 結果 |
|---|---|---|
| `GET https://www.sogou.com/web?query=` | HTML | **302 → `/antispider/`** |
| `GET https://pic.sogou.com/napi/pc/searchList` | JSON | **200 但 `info: forbid`** |
| `GET https://www.sogou.com/suggnew/ajajjson` | JSON | **200 但 0 位元組** |

三種不同的拒絕形態都值得認識——它們的共同點是**看起來像成功**（除了 Web 的 302 之外，其餘兩個都是 HTTP 200）。

## 端點 1：Web 搜尋 `/web`

### 請求方式

```http
GET https://www.sogou.com/web?query=<query>&ie=utf8
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
Accept: text/html,application/xhtml+xml
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `query` | 是 | 查詢詞，URL 編碼 |
| `ie` | 否 | 編碼，`utf8` / `gbk` |
| `page` | 否 | 頁碼。**未驗證**：本次未取得結果頁 |
| `_asf` / `_ast` | 否 | 內部標記。未驗證 |

### 請求範例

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
    allow_redirects=False,  # 不跟隨跳轉，先看 Location
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 302 and "/antispider/" in resp.headers.get("Location", ""):
    print("blocked: antispider redirect")  # antip=web_sh2 是觸發的規則名稱
```

### 回應範例（真實資料節錄）

```http
HTTP/1.1 302 Found
Location: http://www.sogou.com/antispider/?m=1&antip=web_sh2&from=%2Fweb%3Fquery%3Dtest&suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696
Content-Type: text/html; charset=utf-8
```

回應主體 295 位元組：

```html
Redirecting to <a href="http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696">http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696</a>.
```

### 欄位表

`Location` 的參數：

| 參數 | 說明 |
|---|---|
| `m` | `1`，跳轉標記 |
| `antip` | 觸發的規則名稱，本次為 `web_sh2` |
| `from` | 原始請求路徑（URL 編碼） |
| `suuid` | 驗證會話 UUID，每次請求都不同 |

落地頁（`/antispider/`）：真實瀏覽器造訪同一 URL 也會落到這裡，頁面內容：

```
返回首页>>  IP：223.74.76.56  访问时间：2026.10.25 10:26:11  SourceVerifyCode：2998e5a7284c
```

`SourceVerifyCode` 與跳轉參數裡的 `suuid` 是同一套會話識別（值不同是因為兩次請求不同）。

注意：本次瀏覽器出口 IP（`223.74.76.56`）與 curl 出口（`49.235.105.51`）不同——沙箱有多個出口，取哪台由環境決定。這解釋了為何同一天內不同工具的攔截結果會不一致。

### 陷阱

1. **判定對象是 IP + 用戶端環境**，兩者任一不合格都會跳 `antispider`。
2. 本次 curl 與真實瀏覽器**都被擋**，所以本倉庫沒有搜狗 Web 結果頁的 HTML 結構記錄。拿不到就不編。
3. `/antispider/` 頁面本身可存取（200），但它只是攔截說明，不含結果。
4. `page` 參數未驗證：沒拿到正常結果頁，無法確認其語義與上限。

## 端點 2：圖片搜尋（JSON）`napi/pc/searchList`

### 請求方式

```http
GET https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=<query>
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://pic.sogou.com/
Accept: application/json, text/plain, */*
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `query` | 是 | 查詢詞，URL 編碼 |
| `mode` | 是 | `1`（圖片搜尋模式）。其它取值未驗證 |
| `start` | 是 | 起始偏移，`0` 起。步進應為 `xml_len`，**未驗證**（未取得正常回應） |
| `xml_len` | 是 | 請求筆數，本次 `48` |

### 請求範例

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
data = resp.json()  # HTTP 200 + 合法 JSON，仍可能是拒絕
if data.get("status") != 0 or data.get("data") is None:
    print("forbidden:", data.get("info"))  # {"status":1,"info":"forbid","data":null}
```

### 回應範例（真實資料節錄）

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
```

回應主體 40 位元組：

```json
{"status":1,"info":"forbid","data":null}
```

頁面側觀察：用真實瀏覽器（headless）開啟 `https://pic.sogou.com/pics?query=猫` 時，**沒有觀察到對 `/napi/pc/searchList` 的請求**——首屏圖片由伺服器端渲染進 HTML，介面只用於後續載入。因此本倉庫沒有該介面的正常回應樣本。

### 欄位表

| 欄位 | 說明 |
|---|---|
| `status` | `1` 表示**拒絕**（不是「成功」）。正常回應應為 `0` 並帶 `data`——該正常結構本倉庫未取得，不做推測 |
| `info` | `forbid`，伺服器端明示拒絕 |
| `data` | `null` |

### 陷阱

1. 這是四家中最容易誤判的一種拒絕：**HTTP 200 + 合法 JSON + 結構規整**，只有 `status` / `data` 兩個欄位揭露了真相。任何「200 就解析 `data`」的程式都會在 `null` 上出錯。
2. 拒絕是確定性的：換 UA、補 Referer、改 `start` 都不會改變結果。不要把它當參數問題排查。
3. 正常回應的欄位結構**未驗證**。網路上流傳的欄位名稱（如 `picUrl`、`thumbUrl`、`width`、`height`）本倉庫不予採信、不予列出——沒實測過的不寫。
4. `start` 的步進關係未知，分頁語義未知。

## 端點 3：輸入聯想 `suggnew/ajajjson`

### 請求方式

```http
GET https://www.sogou.com/suggnew/ajajjson?key=<typed>&type=web
```

### 請求標頭

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
```

### 參數

| 參數 | 必填 | 說明 |
|---|---|---|
| `key` | 是 | 已輸入文字 |
| `type` | 是 | 搜尋類型，`web` 表示網頁 |
| `ori` | 否 | `yes`，測試中未見影響 |

### 請求範例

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
    print("HTTP 200 but empty body")  # Content-Length: 0，在閘道層就被拒絕，沒有錯誤碼
```

### 回應範例（真實資料節錄）

```http
HTTP/1.1 200 OK
Content-Type: application/octet-stream
Content-Length: 0
```

**回應主體 0 位元組。**

這不是解析問題，是伺服器端沒有回傳內容：`Content-Type` 也是 `application/octet-stream`（而不是 `application/json`），顯示請求在閘道層就被處理掉了，沒有走到業務邏輯。

### 欄位表

無欄位可列——本次環境未取得搜狗聯想資料，正常回應的結構（欄位名稱、包裝形式）沒有樣本，不列、不推測。

嘗試過的變體：

| 請求 | 結果 |
|---|---|
| `?key=cat&type=web` | 200，0 位元組 |
| `?key=cat&type=web&ori=yes` | 200，0 位元組 |
| `/suggnew/web?key=cat` | 404（3407 位元組錯誤頁） |
| `/web-ajax/sugg?key=cat` | 404（同上） |
| `/sug?key=cat` | 301 |

### 陷阱

1. 0 位元組 + 200 是最難排查的一種拒絕：沒有錯誤碼、沒有錯誤文案，只有空。
2. `Content-Type: application/octet-stream` + `Content-Length: 0` 顯示請求在閘道層就被處理掉，沒有走到業務邏輯。
3. 判斷依據與 `/web`、`/napi` 一致（IP + 用戶端環境），本次環境整體被拒。
4. 若將來取得正常回應，請依本倉庫的規矩補上：附日期、附環境、附真實樣本節錄，並區分「觀察」與「推論」。

## 合規狀態（robots.txt）

`https://www.sogou.com/robots.txt`：520 行，15 個 `User-agent` 段（自家各產品線爬蟲 + Googlebot / MSNBot / Baiduspider / 360spider 等），結尾：

```
User-agent: *
Disallow: /
```

`https://pic.sogou.com/robots.txt`：26 行，只有萬用字元段：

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

圖片站是「白名單式」：只放行 6 個目錄，其餘全禁，而且 **`/napi` 在禁止清單裡**（正是那個 JSON 介面）。

## 免責聲明

- 與搜狗 / 北京搜狗科技無任何關聯，未獲授權或背書。
- 不提供採集工具，不提供繞過 `antispider` 的方法。
- 端點無版本、無 SLA；風控結論與出口 IP 強相關，換環境可能不同。
- 完整邊界見倉庫根目錄 [NOTICE.md](../NOTICE.md)。
