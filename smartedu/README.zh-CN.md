# 国家中小学智慧教育平台 · 教材检索与下载直链

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

对 `basic.smartedu.cn`（国家中小学智慧教育平台）K12 板块匿名接口的逆向记录。无需登录、无需 API Key、无签名。

## 先说结论

**平台没有关键词搜索接口。** 它把所有教材做成一份完全公开的静态清单，筛选在浏览器里做。网站上的"搜索"就是：一次性下载四个 JSON 分片（约 40 MB），然后在本地内存里过滤。

所以这里的"搜索"是：下载清单 → 按标题 / 标签过滤 → 对单条调详情接口 → 把文件域名换成公开域。

| 环节 | 端点 | 体积 | 鉴权 |
|---|---|---|---|
| 清单指针 | `s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json` | 382 B | 无 |
| 清单分片 ×4 | `s-file-n.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/part_10{0..3}.json` | 各 10 MB | 无 |
| 标签树 | `bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json` | 516 KB | 无 |
| 条目详情 | `s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json` | 5–40 KB | 无 |
| 文件本体 | `r{1,2,3}-ndr.ykt.cbern.com.cn/edu_product/...` | 最大约 100 MB | 无 |

2026-11-13 实测总量：**4 个分片 / 3565 本教材**，每条 31 个字段。

## 1. 清单指针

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

`module_version` 是单调递增的整数。本地缓存清单，只在这个数字变化时重拉——网页端就是这么做的。

`data_version.json` 这个路径下 `s-file-1` / `s-file-2` / `s-file-3` 三个主机可互换；`urls` 字段里还会给出同一批文件的 `bdcs-file-1/2` 变体，内容一致但 `module_version` 不同。选一个主机用到底即可。

## 2. 清单分片

每个分片是一个普通 JSON 数组。`part_100..102` 各 1000 条，`part_103` 565 条。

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

要点：

- `global_title` / `global_description` / `global_label` 是**按语言分键的 i18n 字典**，不是字符串。取 `["zh-CN"]`。
- `global_keywords` 是 **JSON 字符串**（多数条目为 `"{}"`），用之前要先 `json.loads`。
- 过滤靠 `tag_list[].tag_name`：`电子教材`、`教材`、版本（`统编版` / `人教版` / `北京版` / `青岛版` …）、册次（`上册` / `下册`）、年级（`一年级`…`高三`）、学段（`小学` / `初中` / `高中` / `特殊教育`）、学科（`语文` / `数学` / `英语` …）。
- `tag_paths` 是同一批信息的层级形式：一串 `tag_id` 段，从根到叶。名称要通过标签树（第 3 节）解析。
- `ti_items` 在清单里**恒为空**——文件描述只存在于详情响应里。别指望从分片里拿到下载地址。
- `custom_properties.preview` 带几张预览图，可当缩略图用。

网站实际使用的筛选逻辑：标题子串匹配 + 标签与组合。无排序、无分页、无相关度打分，结果就是过滤后的数组，按清单原顺序排列。

## 3. 标签树

```
GET https://bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json
```

```json
{"tag_path": "f5261ccc-b7a5-42f4-b015-610dcec58c60",
 "hierarchies": [{"children": [{"tag_id": "ac92c18a-...", "tag_dimension_id": "5036342742", "hierarchies": [...]}]}]}
```

递归树，节点形如 `{tag_id, tag_dimension_id, hierarchies[].children[]}`。节点对象**不含 `tag_name`**——要做面包屑，得把 `tag_paths` 的每一段拿去树里定位，再对照某条记录的 `tag_list` 取名。实用做法：遍历全量清单所有记录的 `tag_list`，建一张 `tag_id → tag_name` 映射表，这已覆盖 `tag_paths` 里出现的全部 id。

已观察到的维度：`5036342742`（教材种类）、`tagView`、`zxxbb`（版本）、`zxxxd`（学段/年级），以及各学科维度。

## 4. 条目详情

```
GET https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json
```

结构与清单条目相同，另加这些关键字段：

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

已见 `ti_format` 取值：`pdf`（教材正文）、`txt`（页码与章节对照表 `ebook_mapping.txt`）、`folder`（`transcode/image` 下的整页图片，是目录前缀而非文件，直接 GET 会 403）、`folder_thumbnail`、`mp4`。

每个条目按 CDN 节点给出多个 URL（`ti_storages[0..2]`）。`ti_is_source_file: "source"` 表示原始上传件。

## 5. 私有 URL 转公开

`ti_storages` 里的地址都指向 `r{n}-ndr-private.ykt.cbern.com.cn`，匿名访问返回 **401**。去掉 `-private` 后缀，同一路径即公开可取，无签名、无 token：

```
r1-ndr-private.ykt.cbern.com.cn  →  r1-ndr.ykt.cbern.com.cn
r2-ndr-private.ykt.cbern.com.cn  →  r2-ndr.ykt.cbern.com.cn
r3-ndr-private.ykt.cbern.com.cn  →  r3-ndr.ykt.cbern.com.cn
```

实测：5.5 MB PDF 返回 `200 application/pdf`，大小与参考值一致。

**请求前必须做百分号编码。** 教材文件名含中文和 `•`，直接把原始字符串交给 `urllib` / `requests` 会抛 `UnicodeEncodeError`（ascii codec）。除 `:/?&=%,-` 之外全部编码。

```
原始: .../9787200194951_义务教育教科书•数学_八年级_上册_北京出版社_1787020816920.pdf
请求: .../9787200194951_%E4%B9%89%E5%8A%A1%E6%95%99%E8%82%B2%E6%95%99%E7%A7%91%E4%B9%A6%E2%80%A2%E6%95%B0%E5%AD%A6_%E5%85%AB%E5%B9%B4%E7%BA%A7_%E4%B8%8A%E5%86%8C_%E5%8C%97%E4%BA%AC%E5%87%BA%E7%89%88%E7%A4%BE_1787020816920.pdf
```

`r1` / `r2` / `r3` 三节点内容完全一致，`r1` 并不比其它两个更稳。遇 5xx 换下一个节点。

## 6. 可用示例

```bash
# 刷新本地清单缓存（4 个分片，约 40 MB，只需一次）
python3 scripts/smartedu.py index

# 找八年级数学上册
python3 scripts/smartedu.py search 数学 八年级 上册 --limit 5 --pretty

# 取某本书的全部文件直链并实测
python3 scripts/smartedu.py link 039f3930-10a9-4501-bb89-1000dc26348c --check
```

不用脚本的最小实现：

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

## 常见坑

| 现象 | 原因 |
|---|---|
| `ti_storages` 的 URL 返回 `403` | 那是 `folder` 条目，是目录前缀不是文件 |
| `ti_storages` 的 URL 返回 `401` | 忘了去掉 `-private` |
| `UnicodeEncodeError: 'ascii' codec` | URL 里有原始中文，先百分号编码 |
| 清单里 `ti_items` 为空 | 正常，文件信息只在详情接口里 |
| `global_keywords` 看着像 `{}` | 它是 JSON 字符串，不是对象 |
| `s-file` 与 `bdcs-file` 的 `module_version` 不同 | 同一份数据的两份独立副本，用哪个都行 |

## 范围与限制

只覆盖 K12 板块（`/zxx/`）的 `tch_material` 模块，即电子教材。同一主机上的其它模块用的是完全相同的 `data_version.json` → `part_*.json` 模式，可照此读取：

- `ndrs/national_lesson/teachingmaterials/` —— 精品课
- `ndrs/questions/teachingmaterials/` —— 题库
- `ndrs/experiment/teachingmaterials/` —— 实验
- `ndrs/online_judge/teachingmaterials/` —— 在线判题

清单是 CDN 上的静态文件，未观察到限流；但仍应拉一次就缓存——每次查询重下 40 MB 既浪费也没必要。

## 免责声明

本文档记录的接口均为公开、无鉴权接口，通过阅读平台自身前端代码获得。本仓库用于互通与调研；教材版权归原出版社与平台所有。请勿再分发下载所得内容。
