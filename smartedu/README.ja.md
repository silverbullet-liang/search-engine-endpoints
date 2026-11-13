# 国家中小学智慧教育プラットフォーム · 教科書検索とダウンロード直リンク

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

`basic.smartedu.cn`（中国国家小中高智慧教育プラットフォーム）の K12 セクションについて、匿名で使えるインターフェースを解析した記録です。ログイン不要、API キー不要、署名も不要です。

## 結論

**キーワード検索 API は存在しません。** プラットフォームは全教科書のカタログを完全公開の静的ファイルとして配信し、絞り込みはブラウザ側で行っています。サイト上の「検索」は、JSON シャード 4 本（約 40 MB）を一度だけ取得し、ローカルメモリ上でフィルタする処理です。

したがってここでの「検索」は、カタログ取得 → タイトル／タグで絞り込み → 該当 1 件の詳細 API → ファイルのホストを公開ドメインに書き換え、という流れになります。

| 段階 | エンドポイント | サイズ | 認証 |
|---|---|---|---|
| カタログポインタ | `s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json` | 382 B | 不要 |
| カタログシャード ×4 | `s-file-n.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/part_10{0..3}.json` | 各 10 MB | 不要 |
| タグツリー | `bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json` | 516 KB | 不要 |
| 項目詳細 | `s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json` | 5–40 KB | 不要 |
| ファイル本体 | `r{1,2,3}-ndr.ykt.cbern.com.cn/edu_product/...` | 最大約 100 MB | 不要 |

2026-11-13 実測：**シャード 4 本／教科書 3565 冊**、1 レコードあたり 31 フィールド。

## 1. カタログポインタ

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

`module_version` は単調増加の整数です。カタログをローカルにキャッシュし、この数値が変わったときだけ再取得してください。Web アプリも同じことをしています。

このパスでは `s-file-1` / `s-file-2` / `s-file-3` の 3 ホストが相互に使えます。`urls` には同じファイル群の `bdcs-file-1/2` 版も含まれますが、内容は同一で `module_version` だけが異なります。どれか 1 つに決めて使い続ければ十分です。

## 2. カタログシャード

各シャードは単純な JSON 配列です。`part_100..102` が各 1000 件、`part_103` が 565 件です。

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

ポイント：

- `global_title` / `global_description` / `global_label` は**言語ごとのキーを持つ i18n 辞書**で、文字列ではありません。`["zh-CN"]` で取り出します。
- `global_keywords` は **JSON 文字列**です（多くは `"{}"`）。使う前に `json.loads` が必要です。
- 絞り込みは `tag_list[].tag_name` で行います：`电子教材`、`教材`、版（`统编版` / `人教版` / `北京版` / `青岛版` …）、巻（`上册` / `下册`）、学年（`一年级`…`高三`）、学校段階（`小学` / `初中` / `高中` / `特殊教育`）、教科（`语文` / `数学` / `英语` …）。
- `tag_paths` は同じ情報の階層表現で、`tag_id` の並び（根から葉へ）です。名称はタグツリー（第 3 節）で解決します。
- `ti_items` はカタログでは**常に空**です。ファイル記述子は詳細レスポンスにしか存在しません。シャードからダウンロード URL を取ろうとしてはいけません。
- `custom_properties.preview` にプレビュー画像が数枚入っており、サムネイルとして使えます。

サイトが実際に使っている絞り込みロジックは、タイトルの部分一致とタグの AND 結合です。並び替えもページングも関連度スコアもなく、結果はフィルタ後の配列をカタログ順に並べただけです。

## 3. タグツリー

```
GET https://bdcs-file-2.ykt.cbern.com.cn/zxx_secondary/ndrs/tags/tch_material_tag.json
```

```json
{"tag_path": "f5261ccc-b7a5-42f4-b015-610dcec58c60",
 "hierarchies": [{"children": [{"tag_id": "ac92c18a-...", "tag_dimension_id": "5036342742", "hierarchies": [...]}]}]}
```

`{tag_id, tag_dimension_id, hierarchies[].children[]}` 形式の再帰ツリーです。ノードには `tag_name` が**含まれません**。パンくずを作るには `tag_paths` の各セグメントをツリーで特定し、その id を含むいずれかのレコードの `tag_list` と突き合わせて名称を得ます。実用的には、カタログ全件の `tag_list` を走査して `tag_id → tag_name` のマップを作れば、`tag_paths` に出る id はすべて網羅できます。

確認できたディメンション：`5036342742`（教材種別）、`tagView`、`zxxbb`（版）、`zxxxd`（学校段階／学年）、および各教科のディメンション。

## 4. 項目詳細

```
GET https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{contentId}.json
```

カタログのレコードと同じ構造に、次の重要フィールドが加わります。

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

確認できた `ti_format`：`pdf`（教科書本体）、`txt`（ページと章の対応表 `ebook_mapping.txt`）、`folder`（`transcode/image` 配下のページ画像。ファイルではなくディレクトリ前方一致なので直接 GET すると 403）、`folder_thumbnail`、`mp4`。

各項目は CDN ノードごとに複数の URL を持ちます（`ti_storages[0..2]`）。`ti_is_source_file: "source"` はアップロード原本を意味します。

## 5. プライベート URL を公開 URL に変える

`ti_storages` のアドレスはすべて `r{n}-ndr-private.ykt.cbern.com.cn` を指しており、匿名アクセスには **401** を返します。`-private` を外すと同一パスが公開で取得でき、署名もトークンも不要です。

```
r1-ndr-private.ykt.cbern.com.cn  →  r1-ndr.ykt.cbern.com.cn
r2-ndr-private.ykt.cbern.com.cn  →  r2-ndr.ykt.cbern.com.cn
r3-ndr-private.ykt.cbern.com.cn  →  r3-ndr.ykt.cbern.com.cn
```

実測では 5.5 MB の PDF が `200 application/pdf` を返し、サイズも参照値と一致しました。

**リクエスト前にパーセントエンコードが必須です。** 教科書のファイル名には中国語と `•` が含まれ、生の文字列を `urllib` / `requests` に渡すと `UnicodeEncodeError`（ascii codec）になります。`:/?&=%,-` 以外はすべてエンコードしてください。

```
原始: .../9787200194951_义务教育教科书•数学_八年级_上册_北京出版社_1787020816920.pdf
請求: .../9787200194951_%E4%B9%89%E5%8A%A1%E6%95%99%E8%82%B2%E6%95%99%E7%A7%91%E4%B9%A6%E2%80%A2%E6%95%B0%E5%AD%A6_%E5%85%AB%E5%B9%B4%E7%BA%A7_%E4%B8%8A%E5%86%8C_%E5%8C%97%E4%BA%AC%E5%87%BA%E7%89%88%E7%A4%BE_1787020816920.pdf
```

`r1` / `r2` / `r3` の内容は完全に同じで、`r1` が特に安定しているわけではありません。5xx が出たら次のノードに切り替えてください。

## 6. 使用例

```bash
# ローカルカタログキャッシュを更新（4 シャード、約 40 MB、一度だけ）
python3 scripts/smartedu.py index

# 中学 2 年の数学（上巻）を探す
python3 scripts/smartedu.py search 数学 八年级 上册 --limit 5 --pretty

# 1 冊分の全ファイル直リンクを取得して疎通確認
python3 scripts/smartedu.py link 039f3930-10a9-4501-bb89-1000dc26348c --check
```

スクリプトを使わない最小実装：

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

## よくある落とし穴

| 症状 | 原因 |
|---|---|
| `ti_storages` の URL が `403` | `folder` 項目であり、ディレクトリ前方一致であってファイルではない |
| `ti_storages` の URL が `401` | `-private` を外し忘れている |
| `UnicodeEncodeError: 'ascii' codec` | URL に生の中国語が入っている。先にパーセントエンコードする |
| カタログの `ti_items` が空 | 正常。ファイル情報は詳細 API にのみ存在する |
| `global_keywords` が `{}` に見える | JSON 文字列であってオブジェクトではない |
| `s-file` と `bdcs-file` で `module_version` が違う | 同一データの独立した 2 コピー。どちらでもよい |

## 範囲と制限

対象は K12 セクション（`/zxx/`）の `tch_material` モジュール、すなわち電子教科書のみです。同一ホスト上の他のモジュールもまったく同じ `data_version.json` → `part_*.json` パターンなので、同様に読めます。

- `ndrs/national_lesson/teachingmaterials/` — 精選授業
- `ndrs/questions/teachingmaterials/` — 問題バンク
- `ndrs/experiment/teachingmaterials/` — 実験
- `ndrs/online_judge/teachingmaterials/` — オンライン判定

カタログは CDN 上の静的ファイルで、レート制限は観測されていません。それでも一度取得したらキャッシュしてください。クエリごとに 40 MB を再取得するのは無駄であり、必要でもありません。

## 免責事項

本ドキュメントのインターフェースはいずれも公開・認証不要で、プラットフォーム自身のフロントエンドコードを読むことで判明したものです。本リポジトリは相互運用と調査のためのものであり、教科書の著作権は原著出版社とプラットフォームに帰属します。ダウンロードした内容を再配布しないでください。
