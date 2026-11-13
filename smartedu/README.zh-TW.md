# 國家中小學智慧教育平台 · 教材檢索與下載直鏈

[English](README.md) · [简体中文](README.zh-CN.md) · **繁體中文** · [日本語](README.ja.md)

對 `basic.smartedu.cn`（國家中小學智慧教育平台）K12 板塊匿名介面的逆向記錄。無需登入、無需 API Key、無簽章。

## 先說結論

**平台沒有關鍵字搜尋介面。** 它把所有教材做成一份完全公開的靜態清單，篩選在瀏覽器裡做。網站上的「搜尋」就是：一次性下載四個 JSON 分片（約 40 MB），然後在本機記憶體裡過濾。

所以這裡的「搜尋」是：下載清單 → 依標題／標籤過濾 → 對單筆呼叫詳情介面 → 把檔案網域換成公開網域。

| 環節 | 端點 | 體積 | 驗證 |
|---|---|---|---|
| 清單指標 | `s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json` | 382 B | 無 |
| 清單分片 ×4 | `s-file-n.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/part_10{0..3}.json` | 各 10 MB | 無 |
| 標籤樹 | `bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json` | 516 KB | 無 |
| 條目詳情 | `s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json` | 5–40 KB | 無 |
| 檔案本體 | `r{1,2,3}-ndr.ykt.cbern.com.cn/edu_product/...` | 最大約 100 MB | 無 |

2026-11-13 實測總量：**4 個分片／3565 本教材**，每筆 31 個欄位。

## 1. 清單指標

```
GET https://s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json
```

```json
{
  "module": "tch_material",
  "module_version": 1254188463,
  "urls": "https://s-file-2.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/part_100.json,https://s-file-2....part_103.json"
}
```

`module_version` 是單調遞增的整數。在本機快取清單，只在這個數字變動時重拉——網頁端就是這麼做的。

`data_version.json` 這個路徑下 `s-file-1`／`s-file-2`／`s-file-3` 三個主機可互換；`urls` 欄位裡還會給出同一批檔案的 `bdcs-file-1/2` 變體，內容一致但 `module_version` 不同。挑一個主機用到底即可。

## 2. 清單分片

每個分片是一個普通 JSON 陣列。`part_100..102` 各 1000 筆，`part_103` 565 筆。

```json
{
  "id": "039f3930-10a9-4501-bb89-1000dc26348c",
  "global_title": {"zh-CN": "（根据2022年版课程标准修订）义务教育教科书•数学八年级上册"},
  "global_description": {"zh-CN": ""},
  "global_keywords": "{}",
  "global_label": {"zh-CN": ["zxx", "义务教育教科书 数学 八年级上册", "..."]},
  "custom_properties": {"preview": {"Slide6": "https://r2-ndr.ykt.cbern.com.cn/..."}},
  "resource_type_code": "assets_document",
  "create_time": "2022-09-29T17:56:54.123+0800",
  "update_time": "2026-08-18T11:38:05.668+0800",
  "tag_list": [
    {"tag_id": "ac92c18a-58c8-41da-86a5-f44afe3a90f7", "tag_name": "电子教材", "tag_dimension_id": "5036342742", "order_num": 0},
    {"tag_id": "44bee8bc-54e6-11ed-9c34-850ba61fa9f4", "tag_name": "统编版", "tag_dimension_id": "zxxbb", "order_num": 224}
  ],
  "tag_paths": ["f5261ccc-.../ac92c18a-.../e7bbb2de-.../6a74973a-.../44bee8bc-..."],
  "ti_items": [],
  "chapter_ids": ["..."],
  "status": "online"
}
```

要點：

- `global_title`／`global_description`／`global_label` 是**依語言分鍵的 i18n 字典**，不是字串。取 `["zh-CN"]`。
- `global_keywords` 是 **JSON 字串**（多數條目為 `"{}"`），使用前要先 `json.loads`。
- 過濾靠 `tag_list[].tag_name`：`电子教材`、`教材`、版本（`统编版`／`人教版`／`北京版`／`青岛版` …）、冊次（`上册`／`下册`）、年級（`一年级`…`高三`）、學段（`小学`／`初中`／`高中`／`特殊教育`）、學科（`语文`／`数学`／`英语` …）。
- `tag_paths` 是同一批資訊的階層形式：一串 `tag_id` 段落，從根到葉。名稱要透過標籤樹（第 3 節）解析。
- `ti_items` 在清單裡**恆為空**——檔案描述只存在於詳情回應裡。別指望從分片拿到下載位址。
- `custom_properties.preview` 帶幾張預覽圖，可當縮圖用。

網站實際使用的過濾邏輯：標題子字串比對＋標籤 AND 組合。無排序、無分頁、無相關度評分，結果就是過濾後的陣列，依清單原順序排列。

## 3. 標籤樹

```
GET https://bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json
```

```json
{"tag_path": "f5261ccc-b7a5-42f4-b015-610dcec58c60",
 "hierarchies": [{"children": [{"tag_id": "ac92c18a-...", "tag_dimension_id": "5036342742", "hierarchies": [...]}]}]}
```

遞迴樹，節點形如 `{tag_id, tag_dimension_id, hierarchies[].children[]}`。節點物件**不含 `tag_name`**——要做麵包屑，得把 `tag_paths` 的每一段拿去樹裡定位，再對照某筆記錄的 `tag_list` 取名。實用做法：走訪全量清單所有記錄的 `tag_list`，建一張 `tag_id → tag_name` 對照表，這已覆蓋 `tag_paths` 裡出現的全部 id。

已觀察到的維度：`5036342742`（教材種類）、`tagView`、`zxxbb`（版本）、`zxxxd`（學段／年級），以及各學科維度。

## 4. 條目詳情

```
GET https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json
```

結構與清單條目相同，另加這些關鍵欄位：

```json
{
  "ti_items": [
    {"ti_format": "pdf", "ti_size": 5582689, "ti_is_source_file": "source",
     "ti_storages": [
       "https://r1-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/039f3930-....pkg/9787200194951_义务教育教科书•数学_八年级_上册_北京出版社_1787020816920.pdf",
       "https://r2-ndr-private.ykt.cbern.com.cn/edu_product/esp/assets/039f3930-....pkg/....pdf"
     ]},
    {"ti_format": "txt", "ti_size": 4858, "ti_storages": ["https://r1-ndr-private..../ebook_mapping.txt"]},
    {"ti_format": "folder", "ti_size": 84352843, "ti_storages": ["https://r1-ndr-private..../transcode/image"]}
  ],
  "chapter_ids": ["..."],
  "resource_structure": {},
  "smart_link": "..."
}
```

已見 `ti_format` 取值：`pdf`（教材正文）、`txt`（頁碼與章節對照表 `ebook_mapping.txt`）、`folder`（`transcode/image` 下的整頁圖片，是目錄前綴而非檔案，直接 GET 會 403）、`folder_thumbnail`、`mp4`。

每個條目依 CDN 節點給出多個 URL（`ti_storages[0..2]`）。`ti_is_source_file: "source"` 表示原始上傳件。

## 5. 私有 URL 轉公開

`ti_storages` 裡的位址都指向 `r{n}-ndr-private.ykt.cbern.com.cn`，匿名存取回 **401**。去掉 `-private` 後綴，同一路徑即公開可取，無簽章、無 token：

```
r1-ndr-private.ykt.cbern.com.cn  →  r1-ndr.ykt.cbern.com.cn
r2-ndr-private.ykt.cbern.com.cn  →  r2-ndr.ykt.cbern.com.cn
r3-ndr-private.ykt.cbern.com.cn  →  r3-ndr.ykt.cbern.com.cn
```

實測：5.5 MB PDF 回 `200 application/pdf`，大小與參考值一致。

**請求前必須做百分號編碼。** 教材檔名含中文和 `•`，直接把原始字串交給 `urllib`／`requests` 會拋 `UnicodeEncodeError`（ascii codec）。除 `:/?&=%,-` 之外全部編碼。

```
原始: .../9787200194951_义务教育教科书•数学_八年级_上册_北京出版社_1787020816920.pdf
請求: .../9787200194951_%E4%B9%89%E5%8A%A1%E6%95%99%E8%82%B2%E6%95%99%E7%A7%91%E4%B9%A6%E2%80%A2%E6%95%B0%E5%AD%A6_%E5%85%AB%E5%B9%B4%E7%BA%A7_%E4%B8%8A%E5%86%8C_%E5%8C%97%E4%BA%AC%E5%87%BA%E7%89%88%E7%A4%BE_1787020816920.pdf
```

`r1`／`r2`／`r3` 三節點內容完全一致，`r1` 並不比其它兩個更穩。遇 5xx 換下一個節點。

## 6. 可用範例

```bash
# 重新整理本機清單快取（4 個分片，約 40 MB，只需一次）
python3 scripts/smartedu.py index

# 找八年級數學上冊
python3 scripts/smartedu.py search 数学 八年级 上册 --limit 5 --pretty

# 取某本書的全部檔案直鏈並實測
python3 scripts/smartedu.py link 039f3930-10a9-4501-bb89-1000dc26348c --check
```

不用腳本的最小實作：

```python
import json, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0", "Referer": "https://basic.smartedu.cn/"}
def get(u):
    r = urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%,-"), headers=UA)
    return urllib.request.urlopen(r, timeout=60).read()

ver = json.loads(get("https://s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json"))
rows = [r for u in ver["urls"].split(",") for r in json.loads(get(u))]
hits = [r for r in rows
        if "数学" in r["global_title"]["zh-CN"]
        and any(t["tag_name"] == "八年级" for t in r["tag_list"])]

d = json.loads(get(f"https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{hits[0]['id']}.json"))
pdf = [i for i in d["ti_items"] if i["ti_format"] == "pdf"][0]
print(pdf["ti_storages"][0].replace("-ndr-private.", "-ndr."))
```

## 常見坑

| 現象 | 原因 |
|---|---|
| `ti_storages` 的 URL 回 `403` | 那是 `folder` 條目，是目錄前綴不是檔案 |
| `ti_storages` 的 URL 回 `401` | 忘了去掉 `-private` |
| `UnicodeEncodeError: 'ascii' codec` | URL 裡有原始中文，先百分號編碼 |
| 清單裡 `ti_items` 為空 | 正常，檔案資訊只在詳情介面裡 |
| `global_keywords` 看著像 `{}` | 它是 JSON 字串，不是物件 |
| `s-file` 與 `bdcs-file` 的 `module_version` 不同 | 同一份資料的兩份獨立副本，用哪個都行 |

## 範圍與限制

只涵蓋 K12 板塊（`/zxx/`）的 `tch_material` 模組，即電子教材。同一主機上的其它模組用的是完全相同的 `data_version.json` → `part_*.json` 模式，可照此讀取：

- `ndrs/national_lesson/teachingmaterials/` —— 精品課
- `ndrs/questions/teachingmaterials/` —— 題庫
- `ndrs/experiment/teachingmaterials/` —— 實驗
- `ndrs/online_judge/teachingmaterials/` —— 線上評測

清單是 CDN 上的靜態檔案，未觀察到限流；但仍應拉一次就快取——每次查詢重下 40 MB 既浪費也沒必要。

## 免責聲明

本文檔記錄的介面均為公開、無驗證介面，透過閱讀平台自身前端程式碼取得。本倉庫用於互通與調研；教材版權歸原出版社與平台所有。請勿再散布下載所得內容。
