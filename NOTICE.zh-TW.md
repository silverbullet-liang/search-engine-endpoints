# NOTICE

[English](NOTICE.md) · [简体中文](NOTICE.zh-CN.md) · **繁體中文** · [日本語](NOTICE.ja.md)

本文件不是法律意見，而是本倉庫**自己給自己劃的線**，以及劃線依據的原始證據。你在使用本倉庫任何內容前，應當自行評估所在地法律與目標站點條款。

---

## 1. 定性

本倉庫記錄的是**可公開觀測的 HTTP 端點的事實**：路徑、參數名、參數語義、回應結構。這類記錄屬於對公開介面行為的描述性研究，常用於互通性分析、無障礙工具、搜尋結果可存取性研究，以及安全研究中的攻擊面梳理。

它**不是**：官方 SDK、官方 API 的替代、資料供應商、爬蟲框架、自動化擷取工具。

授權範圍：本倉庫的**文件與範例程式**以 MIT 釋出（見 [LICENSE](LICENSE)）。文件所記錄的搜尋結果內容**不屬於本倉庫** —— 其權利歸各來源方與各搜尋引擎公司所有，本倉庫不轉售、不再散布這些內容。

## 2. 目標站點的明確意願（原文）

### 2.1 `robots.txt`：四家對萬用代理的規則

**四家的搜尋端點，對 `User-agent: *` 全部處於禁止或受限狀態。** 這是本倉庫一切做法的前提。

| 站點 | `User-agent: *` 段 | 與本倉庫記錄端點的關係 |
|---|---|---|
| `www.bing.com` | `Disallow: /search`、`/images/async?`、`/images/search?`、`/th?`、`/api/` … | 涵蓋全部搜尋端點 |
| `www.baidu.com` | `Disallow: /` | 全站禁止 |
| `image.baidu.com` | `Disallow: /` | 全站禁止（對具名爬蟲則為 `Allow: /`） |
| `www.so.com` | `Disallow: /s`、`/link`、`/brw` | 涵蓋 Web 搜尋 |
| `image.so.com` | `Disallow: /j?`、`/i?`、`/z?`、`/zv?`、`/zj?` | 涵蓋圖片介面 |
| `www.sogou.com` | `Disallow: /` | 全站禁止 |
| `pic.sogou.com` | 白名單：僅放行 6 個目錄，其餘 Disallow（含 `/napi`） | 涵蓋圖片介面 |

原文照錄：

```
# www.bing.com
User-agent: *
Disallow: /search
Disallow: /images/async?
Disallow: /images/search?
Disallow: /th?
Disallow: /api/

# www.baidu.com / image.baidu.com
User-agent: *
Disallow: /

# www.so.com
User-agent: *
Disallow: /s
Disallow: /link
Disallow: /brw

# image.so.com
User-agent: *
Disallow: /j?
Disallow: /i?
Disallow: /z?
Disallow: /zv?
Disallow: /zj?

# www.sogou.com
User-agent: *
Disallow: /
```

#### 2.1.1 一個反直覺的事實

360 的 `image.so.com/j` 是四家裡唯一能直接回傳結構化圖片資料的介面（單次 124 KB、38 個欄位），而它恰好被 `Disallow: /j?` 點名禁止。

**技術可達與授權允許是兩件事。** 本倉庫記錄前者，不以後者背書。

### 2.2 2026-11 增補的三家

三家均於 2026-11-13 實測。

**AnySearch —— 明確允許。**

```
# https://www.anysearch.com/robots.txt  (200)
User-Agent: *
Allow: /
Allow: /docs
Allow: /pricing
Disallow: /console$
Disallow: /console?
Disallow: /console/
```

萬用代理 `Allow: /`，只關閉主控台。服務方同時開源了自己的客戶端（`github.com/anysearch-ai/anysearch-skill`，Apache-2.0），其中寫明匿名可存取與同一批端點。所以那一頁記錄的是**服務方自己公布的契約**，並逐條用真實回應驗證。

**博查 AI —— 兩面都合於本倉庫的劃線。**

```
# https://open.bochaai.com/robots.txt  (200)
User-agent: *
Allow: /
Disallow: /dashboard
Disallow: /login
Disallow: /api-keys
…                                    # 僅主控台路徑
```

文件站允許擷取、只關閉帳號主控台。`bocha.cn/robots.txt` 與 `api.bochaai.com/robots.txt` 都回傳 404 —— 不存在 robots 檔。本倉庫不繞過金鑰：記錄的是拒絕形態與契約形態，不提供繞過 `401` 的辦法。

**輕搜 QingSearch —— 什麼都沒取。** 主機連 TCP 握手都没完成，頁面、bundle、`robots.txt` 全部未取回。那一頁不存在需要回答的條款問題，也不記錄任何介面。

### 2.3 RSS 輸出的版權聲明

`/search?format=rss` 的回應主體裡帶有這段文字（原文，未改動）：

> 版权所有 © 2026 Microsoft。保留所有权利。不得以任何方式或出于任何目的使用、复制或传输这些 XML 结果，除非出于个人的非商业用途在 RSS 聚合器中呈现必应结果。对这些结果的任何其他使用都需要获得 Microsoft Corporation 的明确书面许可。一经访问此网页或以任何方式使用这些结果，即表示您同意受上述限制的约束。

這條比 `robots.txt` 更嚴格：它限制的不只是「擷取」，而是**結果內容本身的使用、複製與傳輸**。所以：

- 本倉庫**不散布任何搜尋結果內容**。`samples/` 裡的樣本是裁剪後的結構範例，欄位值已替換為 `example.com` / 佔位字串。
- 任何把 RSS 結果存庫、再散布、餵給第三方、用於商業產品的做法，都需要自行取得 Microsoft 的書面許可 —— 本倉庫不為這類用法提供支援。

### 2.4 服務條款

使用各家服務分別受其條款約束：Microsoft Services Agreement、百度使用者協議、360 服務協議、搜狗服務協議，以及後來收錄平台的同類條款。這類條款通常包含「禁止以自動化方式存取」「禁止繞過技術措施」「禁止給服務造成不合理負載」的條目。

本倉庫**不逐條引錄**條款正文 —— 條款會改版，引錄容易過期失真。以各家官網目前版本為準。

## 3. 本倉庫明確不做的事

以下行為**不在本倉庫範圍內**，文件中也不會給出做法：

1. **批次或持續性擷取**搜尋結果。
2. **繞過**任何人機驗證、風控挑戰或存取限制。文件中觀察到的全部拒絕形態都在此列：`vcf.bing.com/bd/verify`、`status=bdvexc`、`wappass` 圖形驗證碼、`qcaptcha`、`/antispider/`、`antiFlag`、`info:"forbid"`、博查的 `401`。
3. **偽造客戶端指紋**（TLS/HTTP2 指紋、瀏覽器指紋）以改變伺服器端對待方式。
4. **輪換 IP / 代理池**以規避按來源的限額或封禁。
5. **再散布**搜尋結果內容、圖像、或其中的第三方連結集合。
6. 把端點用於**替代官方商業授權**的生產資料源。

第 2、3、4 條尤其重要：文件裡「Web 搜尋分頁對外部客戶端無效」「圖片介面回傳 forbid」這類陳述是**結論**，不是待解決的障礙。本倉庫不提供攻克它們的方法，也不在 issue 中討論。

## 4. 讀者應當知道的現實風險

- 端點無版本、無 SLA、隨時變更。文件裡每個數字都帶實測日期，過期即失效。
- 伺服器端可能在不通知的情況下回傳降級頁或空回應，這類拒絕**看起來像成功**（HTTP 200）：見各家「拒絕形態」小節。
- 風控結論與出口 IP 強相關。同一份程式在不同網路下結果可能相反 —— 搜狗的攔截頁會直接顯示它看到的 IP。
- 依賴這些端點做產品，等於把可用性押在明確表示不歡迎自動化存取的第三方服務上。工程上這是負債，不是方案。

## 5. 商標

「Bing」、「必應」、「Microsoft」是 Microsoft Corporation 的商標；「百度」是北京百度網訊科技有限公司的商標；「360」是三六零科技集團的商標；「搜狗」是北京搜狗科技發展有限公司的商標；「博查」、「AnySearch」、「輕搜」分別為其各自權利人的商標。

本倉庫在**指稱性**意義上使用這些名稱（說明記錄對象是什麼），不使用任何 Logo，不暗示關聯、贊助或背書。

## 6. 侵權處理

若權利人認為本倉庫內容侵犯其權利，請開 issue 說明具體檔案與理由，維護者會在核實後刪除相關內容。

## 7. UAPI Pro Search 的 robots 口徑

`https://uapis.cn/robots.txt` 對 `User-agent: *` 宣告 `Disallow: /api/`，文件頁則允許抓取。本倉庫將 `/api/v1/search/*` 記錄為**明確呼叫的公開介面**，不用於爬行網站內容；整合時須遵守其公平使用政策與訪客積分限制。原文關鍵段：

```
User-agent: *
Allow: /
Allow: /api/llms.txt
Disallow: /api/
Disallow: /dashboard/
Disallow: /editor/
Disallow: /console/
```
