# Bilibili 検索（ビリビリ）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

3 つの JSON API があり、**すべてログイン不要**です。動画検索だけは、最初にトップページへ 1 度アクセスして `buvid3` Cookie を取得すれば、以後は安定してページ送りできます。

| 欲しいもの | 呼び出す先 | 前提条件 | レスポンス |
|---|---|---|---|
| 動画検索 | `/x/web-interface/search/type` | トップページへ 1 回アクセス | JSON、1 ページ 20 件、最大 50 ページ |
| サジェスト | `s.search.bilibili.com/main/suggest` | 不要 | JSON、10 件、ハイライト付き |
| 急上昇ランキング | `s.search.bilibili.com/main/hotword` | 不要 | JSON、10 件＋スコア |

---

## 1 · 動画検索

### リクエスト方法

```http
GET https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<kw>&page=1&page_size=20
```

| パラメータ | 必須 | 実測 |
|---|---|---|
| `search_type` | はい | `video`（このページで記録するタイプ） |
| `keyword` | はい | キーワード。URL エンコード |
| `page` | いいえ | ページ番号。1 起点。`page=2` は実測で有効 |
| `page_size` | いいえ | 1 ページの件数。実測では `50` が有効（50 件返る） |
| `order` | いいえ | 並び順：`pubdate`（新着）、`click`（再生数）は実測有効。デフォルトは総合 |
| `duration` | いいえ | 長さフィルタ。`1` = 10 分未満、実測有効 |

### 前提条件：トップページの Cookie 1 件

そのままリクエストすると **412** が返ります。まずトップページへ 1 度アクセスして `buvid3` を取得します（通常の閲覧で発行されるセッション Cookie であり、署名ではありません）：

```bash
curl -sS -c bili.jar -o /dev/null https://www.bilibili.com/
grep buvid3 bili.jar        # 取得できたか確認
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://search.bilibili.com/
Cookie: （buvid3 を含む。上のステップで取得）
```

### リクエスト例

```bash
# 1) Cookie を取得
curl -sS -c bili.jar -o /dev/null https://www.bilibili.com/

# 2) 検索
curl -sS -b bili.jar \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://search.bilibili.com/' \
  'https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=%E7%BC%96%E7%A8%8B&page=1'
```

```python
import requests
s = requests.Session()
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"}
s.get("https://www.bilibili.com/", headers=UA, timeout=10)      # buvid3 を取得
r = s.get("https://api.bilibili.com/x/web-interface/search/type",
          params={"search_type": "video", "keyword": "编程", "page": 1},
          headers={**UA, "Referer": "https://search.bilibili.com/"}, timeout=10)
videos = [x for x in r.json()["data"]["result"] if x["type"] == "video"]
```

### レスポンス例（実レスポンスから抜粋）

```json
{
  "code": 0, "message": "OK", "ttl": 1,
  "data": {
    "seid": "5650060432105697602",
    "page": 1, "pagesize": 20,
    "numResults": 1000, "numPages": 50,
    "result": [
      {
        "type": "video",
        "bvid": "BV1rpWjevEip",
        "aid": 113006243481679,
        "title": "【全748集】目前B站最全最细的Python零基础全套教程…",
        "author": "Python官方课程",
        "mid": 3546597933714079,
        "play": 21360579,
        "video_review": 135042,
        "favorites": 905768,
        "like": 588966,
        "duration": "2398:14",
        "pubdate": 1724338758,
        "pic": "//i2.hdslb.com/bfs/archive/a979056b1a32012cdd00d48fbc3732d253e30620.jpg",
        "arcurl": "http://www.bilibili.com/video/av113006243481679",
        "description": "【视频配套籽料、开发环境搭建安装包教程…】

本套教程从零开始讲解…",
        "tag": "程序员,Python教程,Python入门零基础,计算机,编程语言",
        "typename": "计算机技术",
        "is_union_video": 0,
        "badgepay": false
      }
    ],
    "suggest_keyword": "",
    "next": 2
  }
}
```

### フィールド（正確性が重要）

| フィールド | 型 | 説明 |
|---|---|---|
| `bvid` | string | BV 番号。**リンク組み立てはこちらを優先**：`https://www.bilibili.com/video/{bvid}` |
| `aid` | number | 旧 av 番号。`arcurl` に入るのは av リンク |
| `title` | string | **`<em class="keyword">` のハイライトを含む場合がある**（本サンプルでは 13/20 件）。表示前に必ずクレンジングする |
| `duration` | string | **「分:秒」形式で秒はゼロ埋めなし**：`2398:14`、`189:9`、`57:0`。`:` で 2 つに分割して秒を計算し、`datetime.strptime` は使わない |
| `pubdate` | number | Unix 秒。`0` は「なし」（講座系） |
| `pic` | string | **`//` 始まりのスキーマ相対 URL**（17/20 件）。使う前に `https:` を補う |
| `play` / `video_review` / `favorites` / `like` | number | 再生数 / 弾幕数 / お気に入り / 高評価 |
| `mid` | number | UP主の UID |
| `description` | string | 概要。`
` を含む。長いテキストは切り詰める |
| `tag` | string | カンマ区切りのタグ文字列。配列ではない |
| `typename` | string | カテゴリ名 |
| `is_union_video` | number | `0`/`1`。共同投稿かどうか（真偽値ではなく数値） |
| `badgepay` | bool | 有料コンテンツかどうか |
| `numResults` / `numPages` | number | **総数に見えるが実際は 1000 / 50 ページで頭打ち**。実際の結果件数とは考えないこと |

### 必ず処理すべき 3 つの罠

1. **`result` は混在タイプです。** 中には `type: "ketang"`（有料講座）のエントリが混ざります。これらは `bvid` が空、`duration` が空、`pubdate` が 0、`arcurl` は `/cheese/play/ss…` を指します。**フィルタしないと空の BV 番号を拾います**。
2. **タイトルに HTML ハイライトが付きます。** `<em class="keyword">编程</em>` をそのまま描画するとタグが表示され、そのまま保存するとデータが汚染されます。
3. **再生時間は標準の時刻形式ではありません。** `2398:14` は「2398 分 14 秒」（748 話のシリーズ動画）を意味し、23:98 ではありません。

---

## 2 · 検索サジェスト

```http
GET https://s.search.bilibili.com/main/suggest?term=<kw>
```

Cookie も Referer も不要。10 件返ります：

```json
{
  "code": 0,
  "exp_str": "",
  "result": {
    "tag": [
      { "value": "零基础编程入门教程", "term": "零基础编程入门教程", "ref": 0,
        "name": "零基础<em class=\"suggest_high_light\">编程</em>入门教程",
        "spid": 5, "type": "", "item_feature": "" }
    ]
  },
  "stoken": "", "total_count": 0,
  "debug_response_info": null, "user_feature": null
}
```

| フィールド | 説明 |
|---|---|
| `result.tag[].value` / `term` | プレーンテキストのサジェスト語（**こちらを使う**） |
| `result.tag[].name` | ハイライト付きの表示テキスト。`<em class="suggest_high_light">` が一致部分を囲む |
| `spid` | サジェスト元の番号。意味は非公開 |

`value` はハイライトがすでに除去されたものなので、そのまま使えます。「ハイライト表示」が必要なときだけ `name` をパースします。

---

## 3 · 急上昇ランキング

```http
GET https://s.search.bilibili.com/main/hotword
```

```json
{
  "code": 0,
  "list": [
    { "hot_id": 279882, "keyword": "BLG对战HLE生死局前瞻",
      "show_name": "BLG对战HLE生死局前瞻", "score": 0.0, "word_type": 4,
      "goto_type": 0, "icon": "http://i0.hdslb.com/bfs/activity-plat/…png",
      "live_id": [], "call_reason": 1, "heat_layer": 2 }
  ],
  "top_list": [], "seid": "…", "timestamp": 1793469000, "total_count": 10
}
```

| フィールド | 説明 |
|---|---|
| `keyword` / `show_name` | トレンド語（本サンプルでは両者同じ） |
| `hot_id` | ホットワード ID。ジャンプに使用可 |
| `word_type` / `goto_type` | 型コード（4 = 話題系）。意味は非公開 |
| `icon` | アイコン URL。空の場合あり |
| `total_count` | 件数。本サンプルは 10 |

固定 10 件、ページ送りなし。

---

## AI 向けガイド

この部分をそのまま system prompt に入れると、モデルはデータの取り方を把握します：

```
ツール：Bilibili 動画検索
- まず GET https://www.bilibili.com/ で buvid3 を取得（1 回でよい）
- GET https://api.bilibili.com/x/web-interface/search/type
  ?search_type=video&keyword={kw}&page={1..50}&page_size={<=50}
- data.result[] を取り、先に type=="video" をフィルタ
- 各件から bvid(→ https://www.bilibili.com/video/{bvid})、title(<em> タグを除去)、
  author、play、like、favorites、pubdate(Unix秒)、duration(分:秒)、pic(https: を補完)
- data.numResults は 1000 で頭打ち。実際の総数とは考えない
```

機械可読版はリポジトリルートの [`api.json`](../api.json) の `bilibili` セクションを参照。

## ステータスに関する注記

- 3 つの API は 2026-10-31 の匿名実測でいずれも `code: 0` を返し、そのまま使用できます。
- `api.bilibili.com` の `robots.txt` は `*` に対して `Disallow: /`。`search.bilibili.com` も同様です。技術的には呼び出し可能で、判断は利用者に委ねられます。
- リクエスト頻度は人間の操作ペースを保つことを推奨します。負荷テストは行っておらず、行うことも推奨しません。
