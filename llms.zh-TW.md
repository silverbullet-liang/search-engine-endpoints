# search-engine-endpoints

[English](llms.txt) · [简体中文](llms.zh-CN.md) · **繁體中文** · [日本語](llms.ja.md)

> 13 家平台公開 HTTP 端點的匿名實測清單：Bing / 百度 / 360 / 搜狗 / 神馬（通用）、B 站 / 抖音（垂直）、秘塔 AI / 元寶 / AnySearch（AI）、博查 AI（需金鑰）、輕搜（不可達）。實測於 2026-10-25 ~ 11-13。

機器可讀全量清單（JSON，12 引擎 / 42 端點 / 欄位表 / 組合方案）：https://silverbullet-liang.github.io/search-engine-endpoints/api.json

## 匿名可直接用（無需登入、無需金鑰）

- **Bing 圖片分頁**：`GET https://cn.bing.com/images/async?q=<kw>&first=<1-based>`，35 筆/批，`first` 可翻頁，按 `md5` 去重
- **Bing 聯想**：`/OSJSON.aspx?query=` 回傳 OpenSearch JSON（12 筆）
- **B 站 影片搜尋**：`/x/web-interface/search/type?search_type=video&keyword=`，需先取 `buvid3`，`page_size` ≤50，`order=pubdate|click`
- **B 站 聯想 / 熱搜**：`s.search.bilibili.com/main/{suggest,hotword}`
- **抖音 聯想 / 熱搜**：`/aweme/v1/web/search/sug/`、`/aweme/v1/web/hot/search/list/?detail_list=1`，無需簽章
- **360 圖片 JSON**：`image.so.com/j?q=&pn=`，單次 85–234 筆、38 欄位，`list` 是累積集合
- **360 聯想**：`sug.so.360.cn/suggest?word=`
- **百度 聯想**：`www.baidu.com/sugrec?prod=pc&wd=`（JSON）
- **神馬 極速版搜尋**：`GET https://m.sm.cn/s/lite?q=<kw>&page=<1..5>`，SSR HTML，無 WAF、無簽章
- **秘塔 AI 搜尋**：`POST https://metaso.cn/api/search/chat`，SSE；只需 `Cookie: tid=<任意 UUID>`
- **元寶 搜尋 / AI 答案**：`GET https://so.qq.com/isearch?query=<kw>&quick=1&page=<1..6>`，SSR + RSC flight
- **元寶 聯想**：`sor.html5.qq.com/api/getsug?...key=<kw>&m=<cb>`，**GBK** JSONP
- **AnySearch 網頁搜尋**：`POST https://api.anysearch.com/v1/search`，body `{"query":…,"max_results":≤10,"zone":"cn|intl"}` —— **僅英文查詢**；中文查詢落進裁判文書語料
- **AnySearch 正文擷取**：`POST https://api.anysearch.com/v1/extract`，body `{"url":…}` → `{title, content}`；失敗是 HTTP 422 + `error_code:"extract_failed"`
- **AnySearch 垂直搜尋**：同一端點加 `"tag"`；`GET /v1/sub-domains?domain=<d>` 列舉合法標籤。`resource.image` 的 `content` 是圖片直連
- **AnySearch 金鑰註冊**：`POST /v1/auth/email/register`，僅需電子郵件，明文 key 只回傳一次（只提額度，不加能力）

## 需要前提條件

- Bing 圖片跨批翻頁：需要一個瀏覽器工作階段 Cookie（單批不需要）
- B 站 影片搜尋：先 `GET https://www.bilibili.com/` 取 `buvid3`，否則 412
- Bing 網頁搜尋：只能穩定取第 1 頁 10 筆（`first` 對外部客戶端無效）
- 秘塔 AI 搜尋：`tid` 可為本地隨機 UUID；匿名有 IP 級配額，超限時是 200 流內的 `code:429`
- AnySearch：API Key 只提高限流額度，匿名層級由廠商文件明確說明

## 匿名不可用（附原因，避免重複試）

| 端點 | 原因 |
|---|---|
| 抖音內容搜尋 | `status_code: 2483`「請先登入」 |
| 百度網頁搜尋 | curl 302 → `wappass` 驗證碼（真實瀏覽器 200） |
| 百度圖片 `acjson` | `{"antiFlag":1,"message":"Forbid spider access"}` |
| 360 網頁搜尋 | 302 → `qcaptcha` |
| 搜狗 網頁 / 圖片 / 聯想 | 302 `antispider` / `info:"forbid"` / 200 + 0 位元組 |
| 神馬 普通 `/s?q=` | 阿里 `bixi` punish 殼，`cloud_ip_bl` —— 改用 `/s/lite` |
| 秘塔 官方 `/api/v1/search` | 需 API Key（`errCode 2005`）—— 改用網頁端端點 |
| 元寶 內部 `query_new` | body 需 `verify{salt,timestamp,sign}`（約 122 hex，疑似 RSA），演算法未公開 |
| 博查 消費站 `/api/v1/question/msearch` | 401 `Invalid token` —— 需登入態 |
| 博查 開放 API `/v1/web-search`、`/v1/agent-search` | 401 `Invalid API KEY` —— 需付費金鑰 |
| 博查 `/v1/rerank` | 400 `Missing parameter model` → 404 `Invalid rerank model`；同樣受金鑰保護 |
| 輕搜 `qingsearch.com` | **主機不可達** —— TCP 80/443/8080/8443/3000 全部逾時，TLS 無握手 |
| AnySearch 中文查詢 | 不是被封鎖，是被降級：中文語料只回裁判文書與 DOI |

## 欄位準確性要點（最容易踩的）

- 抖音熱搜 `word_list` 實測 **49 筆**，`position` 從 1 開始，`hot_value` 是整數熱度
- B 站 `duration` 是「分鐘:秒」且**秒不補零**（`2398:14`、`189:9`），`pic` 是 `//` 開頭
- B 站 `result` 混有 `type:"ketang"`（`bvid` 空、`pubdate` 0），必須先過濾；標題含 `<em class="keyword">`
- 360 `list` 是**累積集合**（`pn=30` 含 `pn=0` 全部）；`rn` 被忽略；`"False"` 是字串
- Bing 圖片 `desc` 用 `U+E000`/`U+E001` 包裹高亮詞；片段裡沒有 `<img>`
- 百度 `gsm` 等於 `pn` 的十六進位（30→`1e`、60→`3c`）
- 神馬 `api.m.sm.cn/rest` 頂層是 **dict** `{"0":{…}}` 不是陣列；極速版混有 `cpc-card` 廣告卡
- 元寶結果**不在 DOM 裡**，在 `self.__next_f.push([1,"…"])` 的 flight 文字裡；`28:T8738,` 是**十六進位**位元組數
- 元寶命中詞被 U+E40A/U+E40B 包裹；`base_info.url` 是內部文件 id，真連結在 `sup_url`/`h5_url`
- 秘塔 SSE 每幀 `data:{…}`，正文在 `choices[0].delta.content`、思考在 `delta.reasoning_content`
- AnySearch `max_results` 靜默封頂 10（11 與 50 都回 10）；業務錯誤是 HTTP 200 + `code:-1`，只有 extract 失敗用 4xx
- AnySearch 的 `zone` 對中文查詢不按地區過濾 —— 要測的是語料，不是參數
- 博查錯誤主體按面不同：消費站是 Spring 的 `{timestamp,status,error,message,path}`，開放 API 是 `{code,message,log_id}`

## 文件結構

- 互動式瀏覽：https://silverbullet-liang.github.io/search-engine-endpoints/
- 每引擎一目錄：`bing/ baidu/ 360/ sogou/ shenma/ bilibili/ douyin/ metaso/ yuanbao/ smartedu/ anysearch/ bocha/ qingsearch/ uapis/`
- 每份文件四種語言：`README.md`（英文）、`.zh-CN.md`、`.zh-TW.md`、`.ja.md`
- 倉庫：https://github.com/silverbullet-liang/search-engine-endpoints

- UAPI 的 `limit` 只在 metadata 回顯、實際不生效：limit=2/3/5 都回 25 筆，需客戶端自行截取；`fetch_full` 耗時 6.6 秒
