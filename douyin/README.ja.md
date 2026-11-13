# 抖音（Douyin）検索

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

**サジェストと急上昇ランキングは署名不要・ログイン不要で、完全な JSON がそのまま返ります。** コンテンツ検索にはログイン状態が必要です（`status_code: 2483` が返る）。本書ではその状態だけを記録し、取得方法は提供しません。

| 欲しいもの | 呼び出す先 | 前提条件 | レスポンス |
|---|---|---|---|
| サジェスト | `/aweme/v1/web/search/sug/` | 不要 | JSON、10 件、ハイライト区間付き |
| 急上昇ランキング | `/aweme/v1/web/hot/search/list/` | 不要 | JSON、49 件＋ホット値 |
| 動画／ユーザー検索 | `/aweme/v1/web/general/search/single/` | **ログイン必須** | `2483 请先登录`（要ログイン） |

---

## 1 · サジェスト

### リクエスト方法

```http
GET https://www.douyin.com/aweme/v1/web/search/sug/?keyword=<kw>&aid=6383
```

| パラメータ | 必須 | 説明 |
|---|---|---|
| `keyword` | はい | 入力済みのテキスト |
| `aid` | はい | アプリ ID。Web 版は固定で `6383` |

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.douyin.com/
Accept: */*
```

### リクエスト例

```bash
curl -sS 'https://www.douyin.com/aweme/v1/web/search/sug/?keyword=test&aid=6383' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.douyin.com/'
```

```python
import requests
r = requests.get("https://www.douyin.com/aweme/v1/web/search/sug/",
                 params={"keyword": "test", "aid": 6383},
                 headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
                          "Referer": "https://www.douyin.com/"}, timeout=10)
words = [x["content"] for x in r.json()["sug_list"]]
```

### レスポンス例（実レスポンスから抜粋）

```json
{
  "status_code": 0,
  "status_msg": "",
  "sug_list": [
    {
      "pos": [{ "begin": 0, "end": 3 }],
      "content": "testflight兑换码",
      "sug_type": "",
      "word_record": {
        "group_id": "6567089457927820552",
        "words_position": 1,
        "words_content": "testflight",
        "words_source": "sug"
      },
      "extra_info": { "ctr_score": "0.009927", "deep_think": 0, "ecpm_score": 2.03, "…": "…”" }
    }
  ],
  "sug_virtual_list": [],
  "words_query_record": null,
  "rid": "…", "time_cost": 0.03, "log_pb": { "impr_id": "…" },
  "cache_conf": {}, "extra": {}
}
```

| フィールド | 型 | 説明 |
|---|---|---|
| `status_code` | number | `0` = 成功 |
| `sug_list` | array | サジェスト一覧。固定で 10 件 |
| `sug_list[].content` | string | サジェスト語（プレーンテキスト。**これを使う**） |
| `sug_list[].pos` | array | ハイライト区間 `[{begin, end}]`。`content` の文字インデックスで、左閉右開 |
| `sug_list[].word_record` | object | トラッキング記録（`group_id` / `words_content` / `words_source`）。ソート用で、語の取得には不要 |
| `sug_list[].extra_info` | object | ソート用特徴量（ctr/ecpm/ecom など 40 項目以上）。**使わない**。方針変更で変わる |

`pos` は「入力のどの文字がマッチしたか」を知る唯一の信頼できる情報源です —— `content` 自体にはハイライト記号が含まれず、自分で接頭辞を推測するより安全です。

---

## 2 · 急上昇ランキング

### リクエスト方法

```http
GET https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1
```

| パラメータ | 必須 | 説明 |
|---|---|---|
| `aid` | はい | `6383` |
| `detail_list` | いいえ | `1` を付けると完全なフィールドが返る（付けないと `word_list` 以外の明細が欠ける） |

### リクエスト例

```bash
curl -sS 'https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.douyin.com/'
```

### レスポンス例（実レスポンスから抜粋）

```json
{
  "status_code": 0,
  "data": {
    "active_time": "2026-10-31 14:41:30",
    "display_style": 0,
    "banner_display": { "uri": "32e5200049fac86168117", "url_list": ["…"] },
    "trending_desc": "",
    "trending_list": [],
    "word_list": [
      {
        "word": "冬天奶茶要挖着吃才满足",
        "sentence_id": 2720819,
        "position": 1,
        "hot_value": 11362235,
        "label": 3,
        "event_time": 1793337690,
        "video_count": 3,
        "discuss_video_count": 1,
        "article_detail_count": 0,
        "word_cover": { "uri": "tos-cn-p-0015/o0IDq5B26waAABeFWIgATwnAELNLkCTE8gfF9C",
                        "url_list": ["https://p26-sign.douyinpic.com/…"] },
        "max_rank": 0, "sentence_tag": 130001, "word_type": 1,
        "is_n1": false, "display_style": 0,
        "group_id": "7700253299685545275",
        "hotlist_param": "{\"version\":1}",
        "label_url": "https://lf3-static.bytednsdoc.com/…"
      }
    ]
  }
}
```

| フィールド | 型 | 説明 |
|---|---|---|
| `data.word_list` | array | ランキング本体。本サンプルは **49 件**（きっちり 50 ではない） |
| `word` | string | トレンド語 |
| `position` | number | 順位。**1 起点** |
| `hot_value` | number | ホット値（整数。例：11362235）。ソートや表示に使用 |
| `sentence_id` | number | トピック ID |
| `event_time` | number | Unix 秒 |
| `label` / `word_type` / `sentence_tag` | number | 型／タグコード（3 = ホット、1 = 新着）。意味は非公開 |
| `video_count` / `discuss_video_count` / `article_detail_count` | number | 関連動画／ディスカッション／記事数。0 や 1 の場合あり |
| `word_cover` | object | カバー画像。`url_list[0]` はそのまま使える（署名付き CDN リンクで期限あり） |
| `hotlist_param` / `label_url` / `max_rank` / `is_n1` | — | フロントエンド表示用。ランキング取得には不要 |

並び順はすでに `position` でソート済みなので、そのまま先頭から走査すればよいです。

---

## 3 · コンテンツ検索（要ログイン）

```http
GET https://www.douyin.com/aweme/v1/web/general/search/single/?keyword=<kw>&aid=6383&…
```

匿名で呼ぶと HTTP 200 ＋ 127 バイトが返ります：

```json
{"log_pb":{"impr_id":"2026103114485182B956C13336E654BD93"},"status_code":2483,"status_msg":"请先登录，再继续搜索吧"}
```

- `status_code: 2483` は「ログイン状態が必要」という意味で、パラメータ誤りでも署名問題でもありません。
- このため本リポジトリには抖音動画検索の結果フィールドの記録がありません —— 取れないものは書かない方針です。

---

## AI 向けガイド

```
ツール：抖音サジェスト（ログイン不要）
GET https://www.douyin.com/aweme/v1/web/search/sug/?keyword={kw}&aid=6383
→ sug_list[].content を取得（10 件）

ツール：抖音急上昇（ログイン不要）
GET https://www.douyin.com/aweme/v1/web/hot/search/list/?aid=6383&detail_list=1
→ data.word_list[] を取得：word / position(1起) / hot_value(ホット値) / event_time(Unix秒)
注意：本サンプルは 49 件。word_cover.url_list[0] は署名付きリンクで期限切れになる
```

機械可読版は [`api.json`](../api.json) の `douyin` セクションを参照。

## ステータスに関する注記

- サジェストと急上昇は 2026-10-31 の匿名実測で `status_code: 0`。そのまま使用できます。
- `www.douyin.com/robots.txt` には 28 件の具名クローラー（GPTBot、PerplexityBot、deepseekbot を含む）が列挙されていますが、**`User-agent: *` のセクションはありません**。
- コンテンツ検索にはログインが必要で、本リポジトリはログイン状態の取得には関与しません。
