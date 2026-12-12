# search-engine-endpoints

新增 **UAPI Pro Search**（[uapis/](uapis/README.md)）：服務端多來源聚合、去重與重排的 AI 搜尋，匿名免金鑰；中文查詢回傳正常中文網頁結果，`limit` 參數雖回顯但不生效（實測固定 25 筆）。


[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

十四家平台的公開 HTTP 端點實測紀錄：**Bing / 百度 / 360 / 搜狗**（通用搜尋）+ **哔哩哔哩 / 抖音 / 神馬**（垂直）+ **秘塔 AI / 元寶搜尋 / AnySearch**（AI 搜尋）+ **博查 AI**（需金鑰，無匿名通道）+ **輕搜 QingSearch**（主機不可達，記為否定結果）+ **智慧教育平台**（國家中小學教材平台）。每一條都寫清楚能不能用、怎麼呼叫才對、欄位真值是什麼。

**線上瀏覽：https://silverbullet-liang.github.io/search-engine-endpoints/** ← 全部內容也做成了單檔文件站，含參數表、請求標頭、請求範例與回應範例。

所有結論來自 2026-10-25 至 2026-11-13 的可重現實驗。方法見 [bing/method.md](bing/method.md)。

> **非官方專案**。與 Microsoft、百度、360、搜狗、哔哩哔哩、位元組跳動、阿里巴巴、秘塔、騰訊、博查、AnySearch、輕搜、智慧教育平台均無關聯，未獲授權或背書。
> 本倉庫**不提供擷取工具**，也不提供繞過驗證碼、偽造指紋、輪換 IP 的方法。
> 使用前請讀 [NOTICE.md](NOTICE.md)。

---

## 一張表看清十四家

**通用搜尋**

| | Bing | 百度 | 360 | 搜狗 |
|---|---|---|---|---|
| **Web 結果頁** | 200，但只有第 1 頁 | 302 驗證碼¹ | 302 驗證碼 | 302 antispider |
| **圖片介面** | 片段，**可分頁** | 200 + `antiFlag` | **200 可用**（累積集合） | 200 + `forbid` |
| **輸入聯想** | 可用（HTML/JSON） | **可用**（JSON/JSONP） | **可用**（JSON） | 200 + 0 位元組 |
| **回應格式** | 幾乎全是 HTML | JSON | JSON | — |
| **文件** | [bing/](bing/README.md) | [baidu/](baidu/README.md) | [360/](360/README.md) | [sogou/](sogou/README.md) |

**垂直、AI 與教育**

| | 哔哩哔哩 | 抖音 | 神馬 | 秘塔 AI | 元寶搜尋 | 智慧教育 |
|---|---|---|---|---|---|---|
| **內容搜尋** | **影片搜尋可用**（需 buvid3） | 200 + `2483` 需登入 | **極速版可用**（`/s/lite`，5 頁） | **匿名 SSE 可用**（免 Key） | **SSR 可用**（`/isearch`，6 頁） | **清單分片 + 本機篩選**（3565 本教材） |
| **AI 答案** | — | — | — | **可用**（SSE 串流） | **可用**（問句式查詢） | — |
| **輸入聯想** | **可用**（帶高亮區間） | **可用**（無需簽章） | punish 腳本（`sugs` 子網域被攔） | — | **可用**（JSONP + GBK） | — |
| **榜單/熱榜** | **可用**（10 筆） | **可用**（49 筆 + 熱度值） | **可用**（`api.m.sm.cn/rest` JSON） | — | — | — |
| **引用條目** | — | — | — | **可用**（30 欄位） | **可用**（帶角標 `sup_num`） | — |
| **下載直鏈** | — | — | — | — | — | **可用**（PDF，公開 CDN） |
| **回應格式** | JSON | JSON | HTML + JSON | SSE + JSON | HTML（RSC flight） | JSON |
| **文件** | [bilibili/](bilibili/README.md) | [douyin/](douyin/README.md) | [shenma/](shenma/README.md) | [metaso/](metaso/README.md) | [yuanbao/](yuanbao/README.md) | [smartedu/](smartedu/README.md) |

**AI 聚合，以及一家沒回應的**

| | AnySearch | 博查 AI | 輕搜 QingSearch |
|---|---|---|---|
| **匿名** | **是**——全部端點 | **否**——兩個面都 401 | **無回應**——TCP 逾時 |
| **網頁搜尋** | **可用**（≤10 筆） | 401 `Invalid token` / `Invalid API KEY` | — |
| **圖片搜尋** | **可用**，走 `tag: resource.image` | 需登入 | — |
| **正文擷取** | **可用**（`/v1/extract`） | — | — |
| **垂直搜尋** | 16 個域，標籤由介面列舉 | — | — |
| **回應格式** | JSON（`code` 信封） | SSE（消費站）/ Bing 形 JSON（開放 API） | 無 |
| **文件** | [anysearch/](anysearch/README.md) | [bocha/](bocha/README.md) | [qingsearch/](qingsearch/README.md) |

¹ 百度 Web 結果頁在**真實瀏覽器**裡回 200 正常結果，curl 則被 302 到驗證碼 —— 同一 IP、同一 URL，只有客戶端不同。

可匿名穩定取得結構化資料的，集中在：圖片（Bing、360、AnySearch）、聯想（百度、360、B 站、抖音、元寶）、榜單（B 站 10 筆、抖音 49 筆、神馬熱搜）、影片（B 站）、**網頁搜尋（神馬極速版 5 頁、元寶 6 頁、AnySearch 10 筆，僅英文查詢）**、**正文擷取（AnySearch `/v1/extract`）**、**AI 搜尋（秘塔 SSE、元寶 SSR）**，以及**教材清單與下載直鏈（智慧教育平台）**。百度 / 360 / 搜狗的 Web 結果頁仍是驗證碼；博查兩個面都回 401。

---

## 五條硬結論

**1. 只有 Bing 把圖片分頁做成了「片段級介面」，也只有它能被外部客戶端重現。**
`/images/async` 回傳一段可直接嵌入的 HTML，`first` 是 1-based 起始序號。帶工作階段 Cookie 後 `first=1 / 36 / 71` 得到三批互不重疊的結果，且與頁面上第 1/36/71 筆精確對齊。`imgbf`、`dgState`、`IG`、`SFX` 等參數全部可剝離。

**2. 同一批「看起來是 200」的回應裡，有六種完全不同的拒絕。**

| 形態 | 出現位置 | 判據 |
|---|---|---|
| `302` → 驗證碼 | 百度 `/s`、360 `/s` | `Location` 含 `wappass` / `qcaptcha` |
| `302` → antispider | 搜狗 `/web` | `Location` 含 `/antispider/`，帶 `antip=` |
| `200` + `antiFlag:1` | 百度 `acjson` | `body["antiFlag"] == 1` |
| `200` + `info:"forbid"` | 搜狗 `napi` | `body["status"] == 1`，`data` 為 `null` |
| `200` + punish 殼 | 神馬 `/s?q=` | 1 KB 跳轉頁，`qrcode` 裡帶 `cloud_ip_bl` |
| `200` + SSE `code:429` | 秘塔 `/api/search/chat` | **HTTP 200**，流內 `{"code":429,"type":"error"}` |

只判斷 `status == 200` 的客戶端，會把這些全部當成成功。

**3. 同一站點裡，攔與不攔常常是兩套後端。**
神馬 `GET /s?q=` 被 WAF 依雲端 IP 段拉黑（`cloud_ip_bl`），同網域的 `GET /s/lite?q=` 卻不經 WAF、直接回 500 KB 結果頁；秘塔網頁端匿名可用，官方 `/api/v1/search` 卻要 Key。**遇到「沒介面」的結論，先把同站的其它路徑列舉一遍。**

**4. 這些端點沒有版本、沒有 SLA。**
風控判定會隨出口 IP、客戶端指紋、時段變化。今天測通的，明天可能 302。所有數值都帶日期與環境，請在自己的環境裡複測後再採信。

**5. 「匿名可用」是語料的屬性，不是端點的屬性；「不可用」同理。**

這次新收的三家，給出三種完全不同的「不是簡單可用」：

- **AnySearch** 每次呼叫都不要金鑰，但答案取決於查詢語言。`quantum computing` 回傳 IBM、Wikipedia、NIST；`量子计算` 回傳中文裁判文書，而且 `zone: cn` 與 `zone: intl` 沒有差別。端點沒問題，匿名層級能拿到的中文語料有問題。
- **博查** 有兩個面，都在同一條線上拒絕——消費站 `401 Invalid token`，開放 API `401 Invalid API KEY`。沒有可列舉的未認證路徑。
- **輕搜** 連 TCP 握手都没完成。什麼都没記錄，因為什麼都觀測不到。

所以結論必須帶上語料與視角，而不只是狀態碼。「匿名：是」卻不說「對什麼查詢」，和只看 `status == 200` 就判定成功是同一個錯誤。


---

## 技能包：一次呼叫，一份 JSON

[skill/aggregate-search/](skill/aggregate-search/) 把其中十一家端點封裝成聚合搜尋技能。它與常見搜尋封裝的差別不在「能不能搜」，而在**失敗怎麼處理、結果怎麼歸一**：

| 維度 | 常見搜尋封裝 | 本技能 |
|---|---|---|
| 驗證 | 要 API Key（Serper / Tavily / Bing API），按次計費 | 十一家全是網頁端匿名端點，**零金鑰、零帳號、零費用**（博查作為可選帶金鑰引擎接入） |
| 覆蓋 | 通常只包一家引擎 | 11 引擎 / 6 模態，一次呼叫並行 |
| 失敗 | 單源失敗即整體失敗，或回空陣列讓人猜 | **fail-soft**：錯誤進 `engines[].error`，其餘引擎結果照常回傳 |
| 結構 | 各源欄位各異，下游為每個源寫分支 | **統一 schema**，`rank / score / engine / engines / type` 恆在 |
| 去重 | 多是把幾個陣列接起來 | URL 正規化（去 utm/spm/尾斜線/錨點）+ **RRF 融合**，多引擎命中自動上浮 |
| 異質源 | 只管 JSON，HTML 留給你 | 神馬的 SSR HTML 在適配器內解析成同構 JSON，`<em>` 高亮已剝離、廣告卡已剔除 |
| 影片 | 只給標題和連結 | 封面 / 簡介 / 時長 / 播放量進主結果；**影片直鏈與字幕由二次腳本現取**，不撐大 JSON |
| AI 搜尋 | 只給一段文字 | 秘塔給 `answer + thinking + citations[]`，引用 30 欄位含 `refer_id`（對應正文角標） |
| 依賴 | requests + bs4 + lxml | **純標準庫**，Python 3.9+ 直接跑 |
| 排查 | 出錯只有一句 traceback | `--fresh` 看各引擎原始結果、`--debug` 帶堆疊、`engines[]` 報每引擎耗時與錯誤 |

```bash
python3 scripts/search.py "量子計算"                      # 網頁：神馬 + Bing
python3 scripts/search.py "貓" --kind image --limit 40     # 圖片：Bing + 360
python3 scripts/search.py "量子計算" --kind bundle         # web + image + video + hot
```

詳見 [SKILL.md](skill/aggregate-search/SKILL.md)。

## 給 AI 用

兩個機器可讀產物，專門給模型與 Agent 消費：

| 檔案 | 用途 |
|---|---|
| [`api.json`](api.json) | 12 引擎、42 端點的結構化清單：`available`、參數、欄位型別、翻頁方式、坑。可直接當 tool 目錄讀 |
| [`llms.txt`](llms.txt) | 純文字索引，五十行內說清「哪些能用、哪些不行、欄位哪裡會錯」 |

線上地址：

- https://silverbullet-liang.github.io/search-engine-endpoints/api.json
- https://silverbullet-liang.github.io/search-engine-endpoints/llms.txt

站內還有一頁 [給 AI 用](https://silverbullet-liang.github.io/search-engine-endpoints/#/ai-usage)，給出可直接貼進 system prompt 的呼叫說明。

## 引擎導覽

### [bing/](bing/README.md) · Bing / 必應

最完整。核心是 [image.md](bing/image.md)（分頁契約與剝離實驗）與 [session.md](bing/session.md)（同一 URL 兩種回應的判據）。

- 微軟已於 2025-08-11 退役 Bing Search APIs（[官方公告](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)），端點因此只能從瀏覽器行為裡反推。
- 唯一有 `first` 語意實證的分頁介面，也是唯一有完整欄位字典的（[fields.md](bing/fields.md)）。

### [baidu/](baidu/README.md) · 百度

`/s`（Web）、`/search/acjson`（圖片）、`sugrec` + `su`（聯想）。
看點：`acjson` 的完整參數是從瀏覽器實際請求裡抄的，`gsm` 與 `pn` 的十六進位對應關係可驗證；`antiFlag` 是最容易誤判的拒絕形態。

### [360/](360/README.md) · 360 搜尋

`/s`（Web，驗證碼）、`image.so.com/j`（圖片，可用）、`sug.so.360.cn/suggest`（聯想，可用）。
看點：`list` 是**累積集合**而非單頁增量，`pn` 不是頁碼；`rn` 被忽略；大量欄位是字串化的布林（`"False"`）。

### [sogou/](sogou/README.md) · 搜狗

三端點全部被攔，文件重點在「拒絕形態識別」。
看點：`/napi` 回 200 + 合法 JSON + `{"status":1,"info":"forbid","data":null}`，結構最規整、最容易被誤判為成功。

### [bilibili/](bilibili/README.md) · 哔哩哔哩

影片搜尋、聯想、熱搜三個端點，全部匿名可用。
看點：`search/type` 與 `main/suggest` / `main/hotword` 不需要登入；影片搜尋需先取一次 `buvid3`；`page_size` 最大 50；`order=pubdate|click` 實測生效。三個欄位陷阱（`ketang` 混入、`<em>` 高亮、`duration` 是「分:秒」且秒不補零）見文件。

### [douyin/](douyin/README.md) · 抖音

聯想與熱搜免簽章直接可用，內容搜尋回 `2483`「請先登入」。
看點：`word_list` 實測 **49 筆**（不是整 50），`position` 從 1 開始，`hot_value` 是整數熱度。

### [shenma/](shenma/README.md) · 神馬

**極速版搜尋 `GET /s/lite?q=&page=1..5` 匿名可用**，無 Cookie、無簽章；同站普通 `/s?q=` 被 `cloud_ip_bl` 拒絕。另有一個 JSON 閘道 `api.m.sm.cn/rest`，`method=sc.news_top_list` 取熱搜榜。
看點：`page` 是唯一有效的翻頁參數（`pn`/`start`/`p` 靜默無效）；5 頁封頂；廣告卡 `cpc-card` 混在結果裡必須過濾；熱搜回應頂層是 `{"0":{…}}` 的 dict 不是陣列。

### [metaso/](metaso/README.md) · 秘塔 AI

**網頁端匿名介面免 Key 可用**：`POST /api/search/chat` 回 SSE（思考鏈 + 正文），`POST /api/search-result` 取 30 欄位引用條目，`GET /api/knowledge/detail/<id>` 取全文。
門檻只有一個 `Cookie: tid=<任意 UUID>`（自己生成即可）；匿名有 IP 級頻次限制，超限時 HTTP 仍是 200、流內回 `code:429`。官方 `/api/v1/search` 需 Key，與這條鏈是兩回事。

### [yuanbao/](yuanbao/README.md) · 元寶搜尋

`GET /isearch?query=&quick=1` 是純 SSR：資料藏在 Next.js **RSC flight** 流（`self.__next_f.push([1,"…"])`）而非 DOM 裡。聯想是 `sor.html5.qq.com/api/getsug` 的 JSONP + **GBK**。
看點：AI 答案只對問句式查詢生成；`T<hex_len>` 的長度是十六進位位元組數；命中詞被私用區字元 U+E40A/U+E40B 包裹；真分頁上限約 6 頁。

### [smartedu/](smartedu/README.md) · 智慧教育平台（國家中小學教材）

**沒有關鍵字搜尋介面** —— 平台把所有教材做成一份靜態公開清單，篩選在瀏覽器裡做。`version/data_version.json` 指向 4 個分片（3565 本，各約 10 MB）；條目詳情在 `ndrv2/resources/tch_material/details/{id}.json`；下載直鏈指向 `r{n}-ndr-private`（匿名 401）—— **去掉 `-private` 同一路徑即公開**。
看點：清單裡 `ti_items` 恆為空；`global_title` 是 i18n 字典、`global_keywords` 是 JSON 字串；URL 含中文必須百分號編碼；`folder` 條目是目錄前綴，直接 GET 會 403。

### [anysearch/](anysearch/README.md) · AnySearch

四個端點全部匿名：`POST /v1/search`、`POST /v1/extract`、`GET /v1/sub-domains`、`POST /v1/auth/email/register`。金鑰只提額度。
看點：語料跟著**查詢語言**走而不是 `zone`（`quantum computing` → IBM/Wikipedia/NIST；`量子计算` → 裁判文書）；`max_results` 超過 10 靜默截斷；業務錯誤一律 HTTP 200 + `code:-1`，只有 `/v1/extract` 失敗用 422；16 個垂直域，標籤由介面自己列舉，`resource.image` 的 `content` 是圖片直連。

### [bocha/](bocha/README.md) · 博查 AI 搜尋

**沒有匿名通道。** 消費站 `POST /api/v1/question/msearch?rid=` → `401 Invalid token`；開放 API `POST https://api.bochaai.com/v1/web-search` → `401 Invalid API KEY`。
看點：消費站的 SSE 流按 `card_type` 分派（`search_question` / `search_tags` / `search_sources` / `search_images` / `search_videos` / `search_answer` / `search_follow` / `search_error`），從 bundle 靜態讀出；開放 API 信封對齊 Bing 的 `SearchResponse`（`webPages.value[]`、`totalEstimatedMatches`），既有 Bing 解析器幾乎可直接換用；`/v1/rerank` **先驗證 `model` 再驗證金鑰**。

### [qingsearch/](qingsearch/README.md) · 輕搜 QingSearch

**主機不可達。** `207.56.162.56`（AS54801 Zillion Network，香港），TCP 80/443/8080/8443/3000 全部逾時，TLS 無 alert，無頭 Chrome 得到空白文件，第三方伺服器端擷取同樣失敗。
看點：否定結果連同完整探測表一起記錄，並留給能存取的人一份自查清單；**刻意不記錄任何介面**。憑證透明度紀錄顯示 58 張憑證涵蓋 11 個子網域（app / apps / api / fanyi / image / movie / news / video / emoji）。


---

## 快速開始（離線，不連網）

倉庫自帶去識別化樣本與解析器，用來驗證解析邏輯：

```bash
python3 examples/parse_images.py samples/async-fragment.html --limit 3
python3 test/test_parse.py
```

`parse_images.py` 只做兩件事：發**一個**請求（或不發）、解析。沒有翻頁迴圈、沒有並行、沒有 Cookie 生成、沒有指紋偽裝。

需要真實回應時，請自行按各家文件手動請求一次，並把節奏控制在自己能負責的範圍內 —— 詳見 [NOTICE.md](NOTICE.md)。

---

## 倉庫結構

```
.
├── index.html      線上文件站（單檔、零依賴，GitHub Pages 部署）
├── bing/           Bing：7 篇（web / image / suggest / related-queries / fields / session / method）
├── baidu/          百度：README + web / image / suggest
├── 360/            360：README + web / image / suggest
├── sogou/          搜狗：README + web / image / suggest
├── bilibili/       哔哩哔哩：README（search / suggest / hotword）
├── douyin/         抖音：README（suggest / hot list）
├── shenma/         神馬：README（lite search / trending）
├── metaso/         秘塔 AI：README（chat SSE / citations / knowledge）
├── yuanbao/        元寶：README（isearch SSR / suggest）
├── smartedu/       智慧教育平台：README + scripts/smartedu.py（清單檢索 / 直鏈提取）
├── anysearch/      AnySearch：README（搜尋 / 正文擷取 / 垂直標籤 / 註冊）
├── bocha/          博查 AI：README（消費站 SSE / 開放 API，都要金鑰）
├── qingsearch/     輕搜：README（不可達，否定結果 + 探測表）
├── skill/          聚合搜尋技能包（aggregate-search：search.py / bili_detail.py / engines.py / normalize.py / yuanbao.py / anysearch.py）
├── tools/          build_site.py（由四語言 README 重建 index.html）
├── api.json        機器可讀端點清單（12 引擎 / 42 端點）
├── llms.txt        LLM 索引
├── examples/       parse_images.py（零依賴解析器）
├── samples/        去識別化片段樣本
├── test/           離線自查
├── NOTICE.md       各家 robots 原文與版權聲明原文
└── README.md       本檔案
```

每家的介面文件統一結構：**請求方式 → 請求標頭 → 請求範例 → 回應範例 → 欄位說明 → 限制 / 坑**。

每份文件都有四種語言：`README.md`（英文）、`README.zh-CN.md`、`README.zh-TW.md`、`README.ja.md`。

---

## 實測環境

| 項 | 值 |
|---|---|
| 時間 | 2026-10-25 ~ 2026-11-13 |
| 出口 | 中國大陸 |
| 客戶端 | curl 8.14.1 + Chrome for Testing 156 headless |
| 工作階段 | 全部匿名（未登入、無 Key） |
| 重現 | 每個數值都標註了觸發條件與失敗形態 |
