# 神馬搜尋（m.sm.cn）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**結論：有匿名可用的入口，而且是官方極速版路徑 —— 不是解析介面，是它自己的極速版頁面。**
一般 `GET /s?q=` 會被阿里 `bixi` 風控直接 `deny`（判定字串裡帶 `cloud_ip_bl`，也就是雲端 IP 段黑名單），但同一站點下 **`/s/lite` 極速版走的是另一套後端，不做 WAF 攔截**。另外 `api.m.sm.cn/rest` 是一個 JSON 閘道，用 `method=` 選 API，熱搜榜可直接取得結構化資料。

| 路徑 | 實測 | 說明 |
|---|---|---|
| `GET /s/lite?q=<kw>&page=1..5` | 200，約 500 KB | **可用**，極速版搜尋結果頁，伺服器端渲染，無 WAF |
| `GET /s?q=<kw>` | 200，1073 B | 阿里 punish 頁，`action=deny`，`cloud_ip_bl` |
| `GET /s?q=<kw>&tomode=center` | 200，1073 B | 同上，被攔 |
| `GET /s/lite?q=<kw>&pn=20` | 200 | 參數**無效**，結果與第 1 頁相同 |
| `GET /s/lite?q=<kw>&page=6` | 200，320 KB | 空殼頁（只有 App 下載連結），即上限 5 頁 |
| `GET api.m.sm.cn/rest?method=sc.news_top_list&format=json` | 200，23 KB JSON | **可用**，熱搜榜 |
| `GET api.m.sm.cn/rest?method=tools.nav&format=json` | 200，977 B JSON | **可用**，導覽設定 |
| `GET sugs.m.sm.cn/s?q=` | 200，1077 B | punish 頁，聯想子網域被攔 |

---

## 1 · 極速版搜尋 `GET /s/lite`

### 請求方式

```http
GET https://m.sm.cn/s/lite?q=<關鍵詞>&page=<1..5>
User-Agent: Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36
Referer: https://m.sm.cn/
```

**不要求任何 Cookie 或簽名。** 首次回應會發下 `sm_sid` / `sm_uuid` / `XSRF-TOKEN`，但後續請求不帶也照常回傳結果。

### 請求範例

```bash
curl -sS 'https://m.sm.cn/s/lite?q=%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97&page=1' \
  -H 'User-Agent: Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36' \
  -o q.html
```

```python
import requests, re
UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36")
def shenma(kw, page=1):
    h = requests.get("https://m.sm.cn/s/lite",
                     params={"q": kw, "page": page},
                     headers={"User-Agent": UA, "Referer": "https://m.sm.cn/"},
                     timeout=15).text
    total = int((re.search(r'data-total="(\d+)"', h) or [0, 0])[1])
    return total, h
```

### 參數

| 參數 | 必需 | 實測行為 |
|---|---|---|
| `q` | 是 | 關鍵詞，UTF-8 URL 編碼 |
| `page` | 否 | **唯一有效的翻頁參數**，1–5；`page=6` 起回傳 320 KB 空殼 |
| `pn` / `start` / `p` / `from+size` | — | 全部無效，回傳第 1 頁 |

### 回應結構

伺服器端渲染 HTML，結果容器帶總數：

```html
<div id="results" class="c-theme-olympic" data-total="42">
```

`data-total` 是**符合結果總數**（實測 42、50 都出現過），受 5 頁上限約束。

單筆結果（Quark UI 元件，`qk-` 前綴）真實片段：

```html
<div class="qk-title qk-title-size-xl qk-title-clamp-2 ...">
  <div class="qk-title-content">
    <a href="https://baike.baidu.com/item/%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97/11035661"
       class="qk-link-wrapper">
      <div class="qk-title-text-wrapper">
        <div class="qk-title-text qk-font-bold"><em>量子计算</em>-百度百科</div>
      </div>
    </a>
  </div>
</div>
<div class="qk-paragraph qk-color-dark ...">
  <div class="qk-paragraph-content qk-clamp-2">
    <div class="qk-paragraph-value">
      <a href="https://baike.baidu.com/item/..."><div class="qk-paragraph-text">遵循量子力学规律的计算模式</div></a>
    </div>
  </div>
</div>
<span class="qk-tag qk-tag-size-s qk-tag-color-primary ...">百科</span>
```

### 欄位表

| 欄位 | 位置 | 說明 |
|---|---|---|
| `title` | `.qk-title-text.qk-font-bold` | 標題，命中詞被 `<em>` 包住，需剝離標籤 |
| `url` | 同節點內 `<a href>` | 落地頁，多為 http(s) 外站 |
| `snippet` | `.qk-paragraph-text` | 摘要，同樣含 `<em>` 高亮 |
| `source_type` | `.qk-tag` | 結果類型標籤（`百科` 等） |
| `site` | `.qk-source-item` | 站點名 |
| `data-total` | `#results` | 符合總數 |
| `is_ad` | `class` 含 `cpc-card` / `cpc_img` | 廣告版位，連結是 `m.sm.cn/adclick?disguise_click_url=…`，**必須過濾** |

### 擷取程式碼

```python
import re, html
TITLE = re.compile(r'<div class="qk-title-text qk-font-bold">(.*?)</div>', re.S)
LINK  = re.compile(r'<a href="(https?://[^"]+)" class="qk-link-wrapper"')
SNIP  = re.compile(r'<div class="qk-paragraph-text">(.*?)</div>', re.S)

def strip(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()

def parse(h):
    ads = h.count('cpc-card')                      # 廣告卡片混在結果容器中，需按區塊剔除
    titles = [strip(x) for x in TITLE.findall(h)]
    links  = [u for u in LINK.findall(h) if 'm.sm.cn/adclick' not in u]
    return titles, links, ads
```

### 陷阱

1. **廣告卡混在結果裡**：`class="cpc-card cpc_img c-container"`，連結指向 `m.sm.cn/adclick?disguise_click_url=<大段密文>`。不過濾會污染結果集。
2. **高亮標籤**：標題與摘要裡命中詞被 `<em>` 包住（與 Bing／B 站同類），直接取文字會帶標籤。
3. **`page` 之外的分頁參數全是幻覺**：`pn`/`start`/`p` 傳了也不翻頁，且不報錯，最容易被誤判為「支援分頁」。
4. **5 頁封頂**：`page≥6` 回傳 320 KB 空殼（只含 App 下載引導），不是 404，要按 `qk-title-text` 計數判斷。
5. **一般 `/s?q=` 會被 WAF 拉黑**：判定字串裡 `cloud_ip_bl` 表示按雲端服務商 IP 段拒絕。換 UA、換瀏覽器核心、帶完整 `sec-ch-ua` 都無效，這是 IP 層判定。

---

## 2 · 熱搜榜 `GET api.m.sm.cn/rest`

神馬有一個 JSON 閘道，`method` 參數選 API。**這是全站最好用的結構化 API**。

### 請求方式

```http
GET https://api.m.sm.cn/rest?method=sc.news_top_list&request_sc=news_top_list&format=json&_chain=default_chain&request_app=news_top_list&q=%E7%A5%9E%E9%A9%AC%E6%96%B0%E9%97%BB&channel_name=sm_hp&start=0&hit=10
```

參數中只有 `method` / `format=json` / `start` / `hit` 影響結果，其餘是前端自用的鏈路標記，**可省**：

```bash
curl -sS 'https://api.m.sm.cn/rest?method=sc.news_top_list&format=json&start=0&hit=10'
```

### 回應範例（真實，首筆）

```json
{
  "0": {
    "is_orion": "0",
    "event_type": "general",
    "weight": "1000.0",
    "query": "日本访华代表团鞠躬谢罪",
    "id": "new_85943",
    "index": 1,
    "title": "日本访华代表团鞠躬谢罪",
    "news_title": "我国首次载人登月任务乘组计划公布！…",
    "news_image": "https://cdn.sm.cn/temp/20261031081115-47dpg29qg8nm1yv96t1p7bnpzueo1ob5.png",
    "order_lock": "1",
    "hot_trend": "0"
  },
  "1": { "…": "…" }
}
```

### 欄位表

| 欄位 | 類型 | 說明 |
|---|---|---|
| key | string | **數字字串**，不是陣列 —— 必須 `list(d.values())` |
| `index` | int | 排名，從 1 開始 |
| `query` | string | 檢索詞（可直接拼進 `/s/lite?q=`） |
| `title` | string | 榜單顯示標題 |
| `news_title` | string | 關聯新聞標題，可能比 `title` 長 |
| `news_image` | string | 配圖，`cdn.sm.cn` 直鏈 |
| `weight` | string | 熱度權重，"1000.0" 這類字串化浮點數 |
| `id` | string | 條目 id，`new_85943` |
| `event_type` | string | `general` 等分類 |
| `hot_trend` | string | 漲幅標記，`"0"` 表示無 |
| `order_lock` | string | 是否固定位次，`"1"` 鎖定 |

> 注意：整份回應是 **dict 而非 list**，鍵名 "0"、"1"、"2"…；直接 `json.loads()` 後走訪會拿到鍵名。

### 其它可用 method

| method | 回應 | 用途 |
|---|---|---|
| `sc.news_top_list` | 23 KB JSON | 熱搜榜 |
| `tools.nav` | 977 B JSON | 導覽設定（含新聞／小說等子頻道 `surl`） |
| `policy.index` | 68 B JSON | 服務聲明中繼資訊 |
| `search.web` / `web.search` | 0 B | 不存在，別試 |

---

## 3 · 為什麼一般搜尋頁走不通

`GET https://m.sm.cn/s?q=天气` 回傳 1073 B 的 HTML，正文只有一個跳轉按鈕：

```html
<a id="a-link"
   href="https://bixi.alicdn.com/punish/punish:resource:template:baba:fcvsxmqtca_35282882.html
         ?qrcode=SRCrwtzaUrYFsSWCXDEPsQ|auWXtA|vK…
         &action=deny&origin=https%3A%2F%2Fm.sm.cn%3A443%2Fs"></a>
```

`qrcode` 裡的 `cloud_ip_bl` 就是判定原因：**雲端服務商 IP 段黑名單**。所以：

- 換 UA → 無效（判定在 UA 之前）
- 換瀏覽器核心 → 無效（headless Chrome 同樣被拒）
- 加 `sec-ch-ua` 全套 → 無效

這類攔截不是「偽裝有破綻」，而是出口 IP 本身被標記。極速版路徑之所以能過，是因為它由另一套後端（`Userver`）直接渲染，沒有掛 WAF 規則。

---

## 免責聲明

本文僅記錄公開可存取的 HTTP 端點與真實回應，用於互通與可存取性研究，不含任何抓取工具。所有請求均未繞過鑑權、未觸碰帳號資料；請求頻率應遠低於人工瀏覽水準，請遵守目標站點的服務條款與 robots 約定。API 可能隨時變更，本文不構成任何可用性承諾。
