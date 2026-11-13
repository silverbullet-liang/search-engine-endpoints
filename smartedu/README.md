# 国家中小学智慧教育平台 · Textbook Search & Download Links

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

Reverse-engineered anonymous interfaces of `basic.smartedu.cn` (National Smart Education Platform of China, K-12 section). No login, no API key, no signature.

## Conclusion first

**There is no keyword-search API.** The platform ships a static, fully public catalogue of every textbook and does the filtering in the browser. The search you see on the website is client-side: it downloads four JSON shards (~40 MB) once, then filters local memory.

So "search" here means: download the catalogue → filter by title / tags → call the detail endpoint for one item → rewrite the file host to a public domain.

| Step | Endpoint | Size | Auth |
|---|---|---|---|
| Catalogue pointer | `s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json` | 382 B | none |
| Catalogue shards ×4 | `s-file-n.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/part_10{0..3}.json` | 10 MB each | none |
| Tag tree | `bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json` | 516 KB | none |
| Item detail | `s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json` | 5–40 KB | none |
| File binary | `r{1,2,3}-ndr.ykt.cbern.com.cn/edu_product/...` | up to 100 MB | none |

Totals observed on 2026-11-13: **4 shards / 3565 textbooks**, 31 fields per record.

## 1. Catalogue pointer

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

`module_version` is a monotonic integer. Cache the catalogue locally and re-fetch only when this number changes — that is exactly what the web app does.

Host aliases `s-file-1` / `s-file-2` / `s-file-3` are interchangeable for this path; the `urls` field also points at `bdcs-file-1/2` variants of the same files, which return the same content with a different `module_version`. Pick one host consistently.

## 2. Catalogue shards

Each shard is a plain JSON array of resource objects. `part_100..102` hold 1000 records, `part_103` holds 565.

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

Key points:

- `global_title` / `global_description` / `global_label` are **i18n maps keyed by language**, not strings. Read `["zh-CN"]`.
- `global_keywords` is a **JSON string** (`"{}"` for most records) — parse it before use.
- `tag_list[].tag_name` is what you filter on: `电子教材`, `教材`, the edition (`统编版` / `人教版` / `北京版` / `青岛版` …), the volume (`上册` / `下册`), the grade (`一年级`…`高三`), the stage (`小学` / `初中` / `高中` / `特殊教育`), and the subject (`语文` / `数学` / `英语` …).
- `tag_paths` gives the same information as an ordered list of `tag_id` segments, root → leaf. Resolve the names through the tag tree (§3).
- `ti_items` is **empty in the catalogue** — file descriptors only exist in the detail response. Do not try to get download URLs from the shards.
- `custom_properties.preview` carries a few preview images per book, usable as thumbnails.

Filtering logic actually used by the site: title substring match plus tag AND-combination. There is no ranking, no paging, no relevance score — the result is just the filtered array in catalogue order.

## 3. Tag tree

```
GET https://bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json
```

```json
{"tag_path": "f5261ccc-b7a5-42f4-b015-610dcec58c60",
 "hierarchies": [{"children": [{"tag_id": "ac92c18a-...", "tag_dimension_id": "5036342742", "hierarchies": [...]}]}]}
```

A recursive tree of `{tag_id, tag_dimension_id, hierarchies[].children[]}`. Node objects carry no `tag_name` — to render a breadcrumb you must join `tag_paths` segments against the tree and then against `tag_list` of any record containing that id. In practice: build a `tag_id → tag_name` map by walking every catalogue record's `tag_list`, which covers all ids that appear in `tag_paths`.

Common dimensions observed: `5036342742` (material kind), `tagView`, `zxxbb` (edition), `zxxxd` (stage/grade), plus subject dimensions.

## 4. Item detail

```
GET https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json
```

Same shape as a catalogue record plus the fields that matter:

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

`ti_format` values seen: `pdf` (the textbook itself), `txt` (page-to-chapter map, `ebook_mapping.txt`), `folder` (page images under `transcode/image`, a directory prefix rather than a file — returns 403 if you GET it directly), `folder_thumbnail`, `mp4`.

Each item lists one URL per CDN node (`ti_storages[0..2]`). `ti_is_source_file: "source"` marks the original upload.

## 5. Turning private URLs into public ones

All `ti_storages` entries point at `r{n}-ndr-private.ykt.cbern.com.cn`, which answers **401** to anonymous clients. Drop the `-private` label and the same path is served publicly, no signature, no token:

```
r1-ndr-private.ykt.cbern.com.cn  →  r1-ndr.ykt.cbern.com.cn
r2-ndr-private.ykt.cbern.com.cn  →  r2-ndr.ykt.cbern.com.cn
r3-ndr-private.ykt.cbern.com.cn  →  r3-ndr.ykt.cbern.com.cn
```

Verified: a 5.5 MB PDF returns `200 application/pdf`, byte-identical to the reference size.

**Percent-encode the URL before requesting it.** Textbook filenames contain Chinese characters and `•`; `urllib`/`requests` will raise `UnicodeEncodeError` (ascii codec) if you pass the raw string. Encode everything except `:/?&=%,-`.

```
原始: .../9787200194951_义务教育教科书•数学_八年级_上册_北京出版社_1787020816920.pdf
请求: .../9787200194951_%E4%B9%89%E5%8A%A1%E6%95%99%E8%82%B2%E6%95%99%E7%A7%91%E4%B9%A6%E2%80%A2%E6%95%B0%E5%AD%A6_%E5%85%AB%E5%B9%B4%E7%BA%A7_%E4%B8%8A%E5%86%8C_%E5%8C%97%E4%BA%AC%E5%87%BA%E7%89%88%E7%A4%BE_1787020816920.pdf
```

All `r1` / `r2` / `r3` nodes serve the same bytes; `r1` is not more reliable than the others. Try the next node on 5xx.

## 6. Working example

```bash
# refresh the local catalogue cache (4 shards, ~40 MB, one time)
python3 scripts/smartedu.py index

# find eighth-grade math textbooks
python3 scripts/smartedu.py search 数学 八年级 上册 --limit 5 --pretty

# get every file link of one book, and test it
python3 scripts/smartedu.py link 039f3930-10a9-4501-bb89-1000dc26348c --check
```

Minimal implementation without the script:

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

## Pitfalls

| Symptom | Cause |
|---|---|
| `403` on a `ti_storages` URL | It is a `folder` item — a directory prefix, not a file |
| `401` on `ti_storages` | You forgot to strip `-private` |
| `UnicodeEncodeError: 'ascii' codec` | Raw Chinese characters in the URL — percent-encode first |
| Empty `ti_items` from the catalogue | Expected: files live only in the detail endpoint |
| `global_keywords` looks like `{}` | It is a JSON string, not an object |
| Different `module_version` between `s-file` and `bdcs-file` | Two independent copies of the same data; either works |

## Scope and limits

Only the K-12 section (`/zxx/`) is covered — the teaching-material module `tch_material`, i.e. the electronic textbooks. Related modules on the same host share the exact same `data_version.json` → `part_*.json` pattern and can be read the same way:

- `ndrs/national_lesson/teachingmaterials/` — 精品课 / national lesson
- `ndrs/questions/teachingmaterials/` — question bank
- `ndrs/experiment/teachingmaterials/` — experiments
- `ndrs/online_judge/teachingmaterials/` — online judging

Catalogues are static files on a CDN, so no rate limiting was observed; still, fetch the four shards once and cache — re-downloading 40 MB per query is wasteful and unnecessary.

## Disclaimer

All interfaces documented here are public and unauthenticated, discovered by reading the platform's own front-end bundle. This repository is for interoperability and research; textbook copyright remains with the original publishers and the platform. Do not redistribute downloaded material.
