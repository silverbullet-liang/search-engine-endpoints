# 元寶搜尋（so.qq.com）

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

**結論：匿名可用，兩個端點，零金鑰零登入。**
搜尋是純伺服器端渲染：`GET /isearch?query=&quick=1` 直接回傳結果頁，資料以 Next.js **RSC flight** 的形式藏在 HTML 的 `self.__next_f.push([1,\"...\"])` 裡。DOM 裡看到的是 `<template>` 佔位，真實內容全在那串 flight 文字中。聯想是另一條 JSONP + **GBK** 的老介面。

| 路徑 | 實測 | 說明 |
|---|---|---|
| `GET /isearch?query=<kw>&quick=1` | 200，約 350–420 KB | **可用**，AI 答案 + 來源 + 圖文 + 相關搜尋 |
| `GET /isearch?query=<kw>&quick=1&page=2` | 200，約 210 KB | **可用**，真分頁（與第 1 頁重疊 ≤2 筆） |
| `GET /isearch?...&page=10` | 200，約 63 KB | 空結果，上限約 6–8 頁 |
| `GET sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<kw>&m=<cb>` | 200，424 B | **可用**，聯想（JSONP + GBK） |
| `POST lizhiassistant.search.qq.com/browser_aimode/aimode/session_list_page` | 200 | 會話清單。body 需 `uid` + `verify{salt,timestamp,sign}` 簽章 |
| `POST .../browser_aimode/aimode/query_new` | — | 前端實際搜尋介面，簽章演算法未公開（見第 5 節） |

---

## 1 · 搜尋 `GET /isearch`

### 請求方式

```http
GET https://so.qq.com/isearch?query=<關鍵詞>&quick=1&page=<1..6>
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36
```

**不需要 Cookie、不需要簽章。** 首次回應會下發 `cuid=…`，但不帶也照常回傳結果。

### 參數

| 參數 | 必需 | 實測行為 |
|---|---|---|
| `query` | 是 | 關鍵詞，UTF-8 URL 編碼 |
| `quick=1` | 建議 | 快速模式；不帶也出結果，但 AI 答案生成與否取決於查詢形態 |
| `page` | 否 | 1–6 有效，`page=10` 回傳空結果；`pn` 無效（回傳 0 位元組） |
| `sessiontime` / `sourceid` / `bddn` / `brnd` | — | 前端跳轉時帶上的鏈路參數，可省 |

### 請求範例

```bash
curl -sS 'https://so.qq.com/isearch?query=%E9%87%8F%E5%AD%90%E8%A8%88%E7%AE%97%E6%98%AF%E4%BB%80%E9%BA%BC&quick=1' \
  -H 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36' \
  -o yb.html
```

### 回傳結構

HTTP 200 + HTML。結果不在 DOM 裡，而在 flight 流：

```html
<script>self.__next_f.push([1,"28:T8738,{\"base_info\":{\"classid\":\"81208005\",…\"])
</script>
```

把全部 `self.__next_f.push([1,\"…\"])` 的字串接起來、反轉義，得到一條 flight 文字，裡面有：

- `<id>:T<hex_len>,<JSON片段>` —— 文字區塊，真實資料（`T` 後面的長度是十六進位位元組數）
- `<id>:<JSON>` —— 普通 RSC 行

其中含有兩類資料，依查詢形態二選一：

### 回傳範例（AI 答案型，節錄真實資料）

- `base_info.longanswer` —— AI 答案本體（Markdown，實測 681 字）
- `data.sup_list[]` —— 帶角標的引用來源，每筆 `sup_num` 對應正文中的 `[n]`
- `data.extend_docs.doc_list[]` —— 圖文延伸文件（6 筆）
- `data.extend_queries.query_list[]` —— 相關搜尋（5 筆）
- `data.steps.step[].answer_summary_exp` —— 推理步驟
- `data.session_id` / `answer_id` / `fake_search_doccnt`

### 欄位表

| 欄位 | 型別 | 說明 |
|---|---|---|
| `base_info.longanswer` | string | AI 答案，Markdown；僅問句式查詢才有 |
| `data.sup_list[].sup_num` | int | 角標序號，對應正文 `[n]` |
| `data.sup_list[].sup_title` | string | 來源標題 |
| `data.sup_list[].sup_url` | string | 來源連結 |
| `data.sup_list[].sup_source` | string | 站點名稱 |
| `data.sup_list[].sup_passage` | string | 引用段落 |
| `data.extend_docs.doc_list[].content` | string | 文件摘要 |
| `data.extend_docs.doc_list[].h5_url` | string | 文件連結 |
| `data.extend_docs.doc_list[].image` | string | 配圖 |
| `data.extend_docs.doc_list[].datetime` | string | 時間 |
| `data.extend_queries.query_list[]` | string[] | 相關搜尋詞 |
| `data.session_id` | string | 會話 id |
| `data.fake_search_doccnt` | int | 宣稱的結果數（實測 20，非真實數） |

### 提取程式

```python
import json, re, urllib.parse, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/156.0.0.0"

def flight_text(html):
    parts = re.findall(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)', html)
    return "".join(json.loads(p) for p in parts)

def bracket_json(text, start):
    depth, i, in_str, esc = 0, start, False, False
    while i < len(text):
        c = text[i]
        if in_str:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': in_str = False
        else:
            if c == '"': in_str = True
            elif c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0: return text[start:i + 1]
        i += 1
    return None

def search(kw, page=1):
    url = "https://so.qq.com/isearch?query=%s&quick=1&page=%d" % (urllib.parse.quote(kw), page)
    html = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=20).read().decode("utf-8", "replace")
    txt = flight_text(html)
    pos = txt.find('{"base_info"')
    if pos < 0: return None
    return json.loads(bracket_json(txt, pos))
```

### 陷阱

- 命中詞被私用區字元包裹：`\ue40a量子計算\ue40b`（U+E40A / U+E40B），顯示前要剝離。
- flight 裡的 `28:T8738,` 是**十六進位位元組數**，不是字元數。
- 答案只對問句式查詢生成：`量子計算` 沒有答案，`量子計算是什么` 才有。
- 分頁是真分頁，不是滾動載入；`page=1/2/3` 互相重疊 ≤2 筆。

---

## 2 · 聯想 `GET sor.html5.qq.com/api/getsug`

### 請求方式

```http
GET https://sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<kw>&m=<callback>
```

無需 Cookie，回應是 **GBK 編碼的 JSONP**：`jsonp_1([...],-1)`。

### 回傳範例（真實，已按 GBK 解碼）

```javascript
jsonp_1(["量子計算是什么","量子計算機","量子計算原理"],-1)
```

### 結構

`jsonp_1(<字串陣列>,-1)`。陣列元素就是聯想詞，按熱度排序。

### 陷阱

- 必須用 `response.read().decode("gbk")`，用 UTF-8 會得到亂碼。
- 尾部的 `,-1` 讓整體不是合法 JSON。`json.loads` 會失敗，要用 `json.JSONDecoder().raw_decode(text, text.find("(") + 1)` 只解第一個值。
- `m` 是 callback 名，可任意；回傳時會沿用。

---

## 3 · 普通結果型（無 AI 答案）

陳述式查詢（`量子計算`、`iPhone 16 評測`）不產生 AI 答案，flight 裡只有普通搜尋結果。此時資料在 `data.doc_list[]`，每筆含 `title` / `url` / `source` / `time` / `snippet` / `image`。

分頁行為與 AI 答案型一致。

---

## 4 · 反爬與執行時

- 無驗證碼、無風控攔截，直連可用。
- 首次回應下發 `cuid` Cookie，但不帶也不影響。
- 回應體積大（350–420 KB），解析前不要整段 `json.loads`。
- 併發 5 條以上會偶發 200 但空 flight，降低併發即可。

---

## 5 · 內部業務介面（未逆向完成，僅記錄）

`lizhiassistant.search.qq.com/browser_aimode/aimode/*` 是前端的真實業務介面，`query_new` 為搜尋入口、`session_list_page` 為會話清單。請求 body 需帶 `verify{salt,timestamp,sign}`，`sign` 為約 122 個十六進位字元（疑似 1024-bit RSA 簽章），演算法未公開。

**用不上。** SSR 路徑（第 1 節）拿到的資料比這個介面更全，且零簽章。

---

## 6 · 能拿到什麼

| 能力 | 來源 |
|---|---|
| AI 摘要答案（Markdown） | `base_info.longanswer` |
| 帶角標的引用來源（17 筆） | `data.sup_list[]` |
| 圖文延伸文件（6 筆） | `data.extend_docs.doc_list[]` |
| 相關搜尋（5 筆） | `data.extend_queries.query_list[]` |
| 推理步驟 | `data.steps.step[]` |
| 普通結果（分頁） | `data.doc_list[]` |
| 聯想詞 | `sor.html5.qq.com/api/getsug` |

---

## 免責聲明

本文檔記錄的介面均為公開、無驗證介面。本倉庫用於互通與調研，請控制請求頻率，勿用於商業擷取。搜尋結果的著作權歸原始網站所有。
