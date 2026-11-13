# Yuanbao Search (so.qq.com)

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

**結論：匿名で利用可能。エンドポイントは 2 つ、キーもログインも不要です。**
検索は完全なサーバーサイドレンダリングです。`GET /isearch?query=&quick=1` が結果ページそのものを返し、データは Next.js の **RSC flight** として HTML 内の `self.__next_f.push([1,\"...\"])` に埋め込まれています。DOM に見えるのは `<template>` のプレースホルダだけで、実体はすべて flight テキストの中にあります。サジェストは別系統の、JSONP + **GBK** という古いインターフェースです。

| パス | 実測 | 説明 |
|---|---|---|
| `GET /isearch?query=<kw>&quick=1` | 200、約 350–420 KB | **利用可**、AI 回答 + 出典 + 図文 + 関連検索 |
| `GET /isearch?query=<kw>&quick=1&page=2` | 200、約 210 KB | **利用可**、真のページング（1 ページ目との重複 ≤2 件） |
| `GET /isearch?...&page=10` | 200、約 63 KB | 空結果、上限は約 6–8 ページ |
| `GET sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<kw>&m=<cb>` | 200、424 B | **利用可**、サジェスト（JSONP + GBK） |
| `POST lizhiassistant.search.qq.com/browser_aimode/aimode/session_list_page` | 200 | セッション一覧。body に `uid` と `verify{salt,timestamp,sign}` 署名が必要 |
| `POST .../browser_aimode/aimode/query_new` | — | フロントエンドが実際に使う検索 API。署名アルゴリズムは非公開（第 5 節） |

---

## 1 · 検索 `GET /isearch`

### リクエスト

```http
GET https://so.qq.com/isearch?query=<キーワード>&quick=1&page=<1..6>
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36
```

**Cookie も署名も不要です。** 初回レスポンスで `cuid=…` が発行されますが、付けなくても結果は返ります。

### パラメータ

| パラメータ | 必須 | 実測挙動 |
|---|---|---|
| `query` | はい | キーワード、UTF-8 で URL エンコード |
| `quick=1` | 推奨 | クイックモード。付けなくても結果は出るが、AI 回答が生成されるかはクエリの形に依存 |
| `page` | いいえ | 1–6 が有効。`page=10` は空結果。`pn` は無効（0 バイト） |
| `sessiontime` / `sourceid` / `bddn` / `brnd` | — | フロントエンドの遷移時に付くトラッキング用。省略可 |

### リクエスト例

```bash
curl -sS 'https://so.qq.com/isearch?query=%E9%87%8F%E5%AD%90%E8%A8%88%E7%AE%97%E3%81%A8%E3%81%AF&quick=1' \
  -H 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36' \
  -o yb.html
```

### レスポンス構造

HTTP 200 + HTML。結果は DOM ではなく flight ストリームにあります。

```html
<script>self.__next_f.push([1,"28:T8738,{\"base_info\":{\"classid\":\"81208005\",…\"])
</script>
```

すべての `self.__next_f.push([1,\"…\"])` の文字列を連結し、アンエスケープすると 1 本の flight テキストになります。その中身は：

- `<id>:T<hex_len>,<JSON断片>` — テキストブロック。実データ（`T` の後ろの長さは**16 進数のバイト数**）
- `<id>:<JSON>` — 通常の RSC 行

データはクエリの形によって 2 種類のどちらかになります。

### レスポンス例（AI 回答型、実データの抜粋）

- `base_info.longanswer` — AI 回答本体（Markdown、実測 681 文字）
- `data.sup_list[]` — 番号付き引用元。各 `sup_num` が本文中の `[n]` に対応
- `data.extend_docs.doc_list[]` — 図文の関連ドキュメント（6 件）
- `data.extend_queries.query_list[]` — 関連検索（5 件）
- `data.steps.step[].answer_summary_exp` — 推論ステップ
- `data.session_id` / `answer_id` / `fake_search_doccnt`

### フィールド表

| フィールド | 型 | 説明 |
|---|---|---|
| `base_info.longanswer` | string | AI 回答（Markdown）。疑問文形式のクエリでのみ生成 |
| `data.sup_list[].sup_num` | int | 引用番号。本文の `[n]` に対応 |
| `data.sup_list[].sup_title` | string | 出典タイトル |
| `data.sup_list[].sup_url` | string | 出典 URL |
| `data.sup_list[].sup_source` | string | サイト名 |
| `data.sup_list[].sup_passage` | string | 引用段落 |
| `data.extend_docs.doc_list[].content` | string | ドキュメント要約 |
| `data.extend_docs.doc_list[].h5_url` | string | ドキュメント URL |
| `data.extend_docs.doc_list[].image` | string | サムネイル画像 |
| `data.extend_docs.doc_list[].datetime` | string | 日時 |
| `data.extend_queries.query_list[]` | string[] | 関連検索語 |
| `data.session_id` | string | セッション ID |
| `data.fake_search_doccnt` | int | 表示上の件数（実測 20、実際の件数ではない） |

### 抽出コード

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

### 注意点

- ヒット語は私用領域の文字で囲まれます：`\ue40a量子計算\ue40b`（U+E40A / U+E40B）。表示前に除去してください。
- flight の `28:T8738,` は**16 進数のバイト長**で、文字数ではありません。
- 回答は疑問文形式のクエリでのみ生成されます。`量子計算` には回答がなく、`量子計算是什么` には付きます。
- ページングは本物で、無限スクロールではありません。`page=1/2/3` は相互に ≤2 件しか重複しません。

---

## 2 · サジェスト `GET sor.html5.qq.com/api/getsug`

### リクエスト

```http
GET https://sor.html5.qq.com/api/getsug?type=pc&pid=aimode&pagename=sgresult&key=<kw>&m=<callback>
```

Cookie 不要。レスポンスは **GBK エンコードの JSONP** で、`jsonp_1([...],-1)` の形です。

### レスポンス例（実データ、GBK デコード後）

```javascript
jsonp_1(["量子計算とは","量子コンピュータ","量子計算の原理"],-1)
```

### 構造

`jsonp_1(<文字列配列>,-1)`。配列の要素がサジェスト語で、人気順に並びます。

### 注意点

- `response.read().decode("gbk")` が必須です。UTF-8 でデコードすると文字化けします。
- 末尾の `,-1` のため全体は正しい JSON ではありません。`json.loads` は失敗するので、`json.JSONDecoder().raw_decode(text, text.find("(") + 1)` で最初の値だけを取り出します。
- `m` はコールバック名で任意。レスポンスでもそのまま使われます。

---

## 3 · 通常結果型（AI 回答なし）

叙述的なクエリ（`量子計算`、`iPhone 16 レビュー`）では AI 回答は生成されず、flight には通常の検索結果だけが入ります。データは `data.doc_list[]` にあり、各要素は `title` / `url` / `source` / `time` / `snippet` / `image` を持ちます。

ページングの挙動は AI 回答型と同じです。

---

## 4 · ボット対策とランタイム

- CAPTCHA もリスク制御もなく、直接アクセスできます。
- 初回で `cuid` Cookie が発行されますが、なくても動作します。
- レスポンスが大きい（350–420 KB）ので、全体を一度に `json.loads` しないでください。
- 5 並列を超えると 200 でも flight が空になることがあります。並列度を下げてください。

---

## 5 · 内部業務 API（解析未完了、記録のみ）

`lizhiassistant.search.qq.com/browser_aimode/aimode/*` はフロントエンドが使う実際の業務 API で、`query_new` が検索の入口、`session_list_page` がセッション一覧です。リクエスト body には `verify{salt,timestamp,sign}` が必要で、`sign` は約 122 桁の 16 進数（1024-bit RSA 署名と推定）です。アルゴリズムは非公開です。

**使う必要はありません。** SSR 経路（第 1 節）のほうが得られるデータが多く、署名も不要です。

---

## 6 · 取得できるもの

| 能力 | 取得元 |
|---|---|
| AI 要約回答（Markdown） | `base_info.longanswer` |
| 番号付き引用元（17 件） | `data.sup_list[]` |
| 図文の関連ドキュメント（6 件） | `data.extend_docs.doc_list[]` |
| 関連検索（5 件） | `data.extend_queries.query_list[]` |
| 推論ステップ | `data.steps.step[]` |
| 通常の検索結果（ページング） | `data.doc_list[]` |
| サジェスト語 | `sor.html5.qq.com/api/getsug` |

---

## 免責事項

本ドキュメントのインターフェースはいずれも公開・認証不要です。本リポジトリは相互運用と調査のためのもので、リクエスト頻度は控えめにしてください。商業的なスクレイピングには使用しないでください。検索結果の著作権は元のサイトに帰属します。
