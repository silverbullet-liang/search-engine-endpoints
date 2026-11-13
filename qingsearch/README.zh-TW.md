# 輕搜 QingSearch（qingsearch.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**結論：從目前視角這台主機不可達。沒有取得任何端點，本頁也不記錄任何端點。** 全部探測都止步於 TCP 層，沒有 HTML、沒有 bundle、沒有 XHR——沒有可供逆向的對象。本頁存在的意義是把否定結果精確記錄下來，讓別人不必重複這十一次探測，並陳述唯一可以確定的事：網域是真的，子網域齊全，DNS 有回應。

**本頁不記錄任何介面。** 在這裡編一個出來，比留白更糟。

---

## 1 · 探測結果（2026-11-13，中國大陸出口）

### DNS：每個主機同一個位址

| 主機 | A 紀錄 |
|---|---|
| `qingsearch.com` | `207.56.162.56` |
| `www.qingsearch.com` | `207.56.162.56` |
| `app.qingsearch.com` | `207.56.162.56` |
| `apps.qingsearch.com` | `207.56.162.56` |
| `api.qingsearch.com` | `207.56.162.56` |
| `fanyi.qingsearch.com` | `207.56.162.56` |
| `image.qingsearch.com` | `207.56.162.56` |
| `movie.qingsearch.com` | `207.56.162.56` |
| `news.qingsearch.com` | `207.56.162.56` |
| `video.qingsearch.com` | `207.56.162.56` |
| `emoji.qingsearch.com` | `207.56.162.56` |

子網域清單本身來自憑證透明度紀錄：`https://crt.sh/?q=%25.qingsearch.com&output=json` 回傳了 **58 張憑證**，涵蓋上述 11 個名稱。所以主機名暗示的產品面是：主站、app、翻譯、圖片、影視、新聞、影片、表情——一個很不尋常、明顯面向消費者的佈局，也說明這個服務確實以可部署的形態存在過。

該位址段是 **`207.56.162.0/24`，由 AS54801（Zillion Network Inc.，香港）宣告**；同一地址也可見於 AS2914（NTT）與 AS18186（Nebula Global）。共享主機 IP，不是 CDN 邊緣節點。

### 傳輸：所有連接埠逾時，沒有 RST

```bash
$ curl -sS -m 20 -o /dev/null -w '%{http_code} %{size_download}\n' https://www.qingsearch.com/
curl: (28) Connection timed out after 20002 milliseconds
000 0
```

| 探測 | 結果 |
|---|---|
| `https://www.qingsearch.com/` | 連線逾時，0 位元組 |
| `https://qingsearch.com/` | 連線逾時 |
| `http://www.qingsearch.com/` | 連線逾時 |
| `--resolve :443:207.56.162.56` | 逾時（排除 DNS 投毒） |
| `--resolve :80:207.56.162.56` | 逾時 |
| `curl --http3` | 逾時（排除「僅 HTTP/3」） |
| `openssl s_client -connect 207.56.162.56:443 -servername www.qingsearch.com` | 無握手輸出，無 alert |
| TCP 80 / 443 / 8080 / 8443 / 3000 | 全部逾時 |
| 無頭 Chrome `--dump-dom`（15 秒預算） | 空白文件 |

起決定作用的診斷細節是**逾時**而不是重置或被拒：封包被丟棄，而不是被監聽方拒絕。TLS 層也沒有任何 alert。兩者合起來，要嘛是主機級防火牆（來源位址過濾），要嘛是後端已停但 IP 仍回應 ARP/路由——如果是 `403` 或 `captcha`，含義會是「可達但設防」，也就是本倉庫裡其它多數引擎的樣子。

### 第三方視角：同樣失敗

為了排除純本地網路問題，把這個 URL 交給另一個服務的伺服器端抓取器：

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/extract' \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://www.qingsearch.com/"}'
# HTTP 422
# {"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

`https://qingsearch.com/` 同樣結果。那個抓取器在同一次工作階段裡能正常取到 `example.com`，所以失敗是這台主機特有的。

### 索引可見性：未被收錄

對這個網域做網頁檢索，沒有回傳任何屬於該站的頁面，只有無關的字形匹配（`wingsearch`、`wingsearch2020`）。與一個年輕或已被去索引的網域相符。

---

## 2 · 不作聲明的內容

- 不記錄輕搜的任何端點、參數、請求標頭或回應欄位。
- 不斷言服務已停止。它可能只對沙箱之外的網路開放；「丟包而非拒絕」這個現象同時符合「已下線」和「被過濾」兩種解釋。
- 子網域**不**代表對應路由在線。萬用憑證或預先設定的 zone 會產生完全一樣的 DNS 圖景，而後面什麼都沒有在監聽。

---

## 3 · 如果你能存取它，按這個清單來

按順序執行，每條都在回答本頁回答不了的問題。

```bash
# 1. 你的網路能否到達？這裡出現 200/403 會改變全部判斷。
curl -sS -m 15 -o /dev/null -w '%{http_code} %{size_download} %{content_type}\n' https://www.qingsearch.com/

# 2. 通用代理能取什麼？寫任何客戶端之前先讀這個。
curl -sS -m 15 https://www.qingsearch.com/robots.txt

# 3. 外殼是伺服器端渲染還是客戶端渲染？
#    在 HTML 裡找 __NEXT_DATA__ / window.__NUXT__ / self.__next_f。
curl -sS -m 20 https://www.qingsearch.com/ | grep -oE '__NEXT_DATA__|__NUXT__|self\.__next_f|data-server-rendered' | sort -u

# 4. 哪個 bundle 負責搜尋頁？先列出來，再 grep fetch/axios 呼叫點。
curl -sS -m 20 https://www.qingsearch.com/ | grep -oE 'src="[^"]+\.js"' | sort -u
```

然後帶開發者工具開啟搜尋頁，提交一次查詢，記錄 (a) XHR 的 URL，(b) 回應是 SSE 還是 JSON，(c) 有沒有哪個標頭帶簽章、時間戳或 nonce。如果出現無需認證的 JSON 端點，它就屬於這個倉庫——按其它引擎同樣的版式加到 `qingsearch/` 下：結論、端點表、每個介面一節、拒絕形態。

本倉庫另外兩條能省時間的約定：

- **動手之前先看 `robots.txt`。** 這裡五家引擎禁的正是它們自己前端在用的路徑；無論端點行為如何，這個事實都要寫進 `NOTICE.md`。
- **第一次探測就要區分「設防」和「壞了」。** 帶挑戰主體的 `403` 意味著下一步去逆向挑戰；逾時意味著停下。

---

## 4 · 合規

本頁沒有從這台主機取回任何東西——沒有頁面、沒有 bundle、沒有 robots.txt——所以這一頁不存在需要回答的服務條款問題。等它真的可達時，先讀 `robots.txt`，並把原文逐字記進 `NOTICE.md`，與其它廠商並列。

---

非官方紀錄，2026-11-13 於中國大陸出口實測。否定結果：未記錄任何介面。
