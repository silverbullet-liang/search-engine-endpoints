# AnySearch（api.anysearch.com）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

**結論：完全に匿名で利用できます。エンドポイントは 4 つ、キーは不要です。** `POST /v1/search` は最初の試行で `code:0` と実際のウェブ結果を返しました。`Authorization` ヘッダーも Cookie も署名も不要です。API キーはレート制限を緩和するだけで、利用の前提条件ではありません。

エンドポイントの数より重要な性質が 2 つあります。

1. **インデックスは `zone` ではなくクエリの言語で選ばれます。** 英語クエリは一般的なウェブページ（IBM / Wikipedia / NIST）を返します。中国語クエリは中国語コーパスに落ち、匿名枠ではそのコーパスが裁判文書と DOI レコードでほぼ埋まっています。形式上は「結果」ですが、実用には耐えません。異なる中国語クエリ 4 本で 4 回試しても構成は変わりませんでした。
2. **`/v1/extract` も匿名で使えます。** 検索と本文抽出が同じサービスにあり、どちらもキー不要です。

| パス | 実測 | 説明 |
|---|---|---|
| `POST /v1/search` | 200、`code:0`、1.2〜1.4 秒 | **匿名で利用可**、最大 10 件 |
| `POST /v1/extract` | 200、`code:0` | **匿名で利用可**、`title` と `content` を返す |
| `GET /v1/sub-domains?domain=<d>` | 200 | **匿名で利用可**、バーティカル検索のタグを列挙 |
| `POST /v1/auth/email/register` | 200 | メールのみで登録、平文キーは**一度だけ**返る |
| `POST https://api.anysearch.com/mcp` | — | サイトが案内する MCP トランスポート、本稿では未検証 |

---

## 1 · 検索 `POST /v1/search`

### リクエスト

```http
POST https://api.anysearch.com/v1/search
Content-Type: application/json
```

```json
{
  "query": "quantum computing",
  "max_results": 5,
  "zone": "intl"
}
```

認証ヘッダーは不要です。`zone` は 2 つの値だけを受け付けます。

### パラメータ

| パラメータ | 型 | 実測した挙動 |
|---|---|---|
| `query` | string | 必須。欠落または空 → `{"code":-1,"message":"Query is required."}` |
| `max_results` | int | 上限は 10。`1`→1、`10`→10、`11`→10、`50`→10 |
| `tag` | string | バーティカルタグ（例 `finance.quote`）。`/v1/sub-domains` が返した値以外は `Invalid tag: <x>.` |
| `params` | object | タグのパラメータ。必須とされたキーはすべて送る必要があり、該当しない場合も `""` を渡します |
| `zone` | string | `cn` または `intl`。それ以外 → `Invalid zone: us. Valid values: cn, intl.` |
| `language` | string | `zh` / `en` / `ja` を受け付けることを確認。結果の言語に影響し、「中国語クエリがどのコーパスに行くか」は変わりません |

### レスポンス

```json
{
  "code": 0,
  "message": "success",
  "request_id": "7f6734cde59b43ac9d82cdc13e5291f4",
  "data": {
    "results": [
      {
        "title": "What Is Quantum Computing? | IBM",
        "url": "https://www.ibm.com/think/topics/quantum-computing",
        "snippet": "…",
        "content": "…"
      }
    ],
    "metadata": { "total_results": 3, "search_time_ms": 1384 }
  }
}
```

各結果のキーはちょうど 4 つ、`title`、`url`、`snippet`、`content` です。`content` は本文の抜粋であり全文ではないため、全文が必要なら `/v1/extract` を使います。

### 実測：言語がコーパスを決める

| クエリ | `zone` | 先頭の結果 |
|---|---|---|
| `quantum computing` | `intl` | IBM「What Is Quantum Computing?」 |
| `quantum computing` | `cn` | 有効な結果なし、中国語の裁判文書 |
| `量子计算` | `intl` | 上海孚天量子科技有限公司…売買契約紛争の民事裁定書 |
| `量子计算` | `cn` | 同じ裁判文書群 |
| `苹果发布会` | `cn` | アップルと北京中文在線…著作権侵害の紛争 |
| `deepseek` | `cn` | zenodo.org の DOI レコード |

つまり `zone` は名前から連想されるような地域フィルタとしては働いておらず、中国語クエリが英語ウェブのインデックスに到達することはありませんでした。**中国語の検索では、このエンドポイントは神馬 / 百度 / 元宝の代わりにはなりません。**

### レート制限

```http
x-ratelimit-limit: 10
x-ratelimit-remaining: 8
x-ratelimit-reset: 1794571507
```

33 秒間に 14 回連続で投げてもすべて 200 で、カウンタは 8 に固定されていました。この粒度ではリアルタイムのカウンタではありません。ベンダーの文書は匿名枠について「レート制限とクォータが低い」とだけ述べ、数値は公開していません。

---

## 2 · バーティカル検索

バーティカル検索も同じ `/v1/search` に `tag` を付けて行います。まず有効なタグを列挙します。

```bash
curl -sS 'https://api.anysearch.com/v1/sub-domains?domain=academic'
```

```json
{
  "code": 0,
  "data": {
    "domains": [{
      "domain": "academic",
      "description": "Scholarly paper search, biomedical literature, preprints, citations, datasets",
      "sub_domains": [
        {"sub_domain": "academic.citation", "description": "Citation relationships…"},
        {"sub_domain": "academic.dataset",  "description": "Research datasets…"},
        {"sub_domain": "academic.paper",    "description": "Cross-discipline paper search…"},
        {"sub_domain": "academic.person",   "description": "Academic person search by name or ORCID…"}
      ]
    }],
    "topology_version": 5
  }
}
```

### 2026-11-13 に実測したドメインとタグ

| ドメイン | タグ |
|---|---|
| `finance` | `finance.calendar`（同ドメインに quote / fundamental / news など） |
| `academic` | `academic.citation`、`academic.dataset`、`academic.paper`、`academic.person` |
| `travel` | `travel.flight`、`travel.flight_status` |
| `health` | `health.drug`、`health.stats`、`health.trial` |
| `code` | `code.doc`、`code.snippet` |
| `legal` | `legal.enforcement`（同ドメインに法令・立法のタグ） |
| `gaming` | `gaming.esports`、`gaming.store` |
| `film` | `film.torrent` |
| `business` | `business.company`、`business.jobs`、`business.people`、`business.trade` |
| `security` | `security.intel`、`security.noise`、`security.scan`、`security.vuln` |
| `ip` | `ip.global` |
| `energy` | `energy.electricity`、`energy.production` |
| `environment` | `environment.aqi` |
| `agriculture` | `agriculture.fao` |
| `resource` | `resource.image` |
| `social_media` | `social_media.social_media` |

`domain=web` と `domain=none` は有効なドメインではなく、`{"code":-1,"message":"Capabilities temporarily unavailable."}` を返します。

### 例：リアルタイム株価

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/search' \
  -H 'Content-Type: application/json' \
  -d '{"query":"AAPL","max_results":2,"tag":"finance.quote",
       "params":{"type":"stock","symbol":"AAPL","cn_code":""}}'
```

```
Apple Inc. (AAPL) | $354.88 ▼-0.14% · 7d: High $359.37 / Low $338.30
LS 1x Apple Tracker ETC (AAPL.L) | $672.65 ▲5.48%
```

`params` で必須とされたキーはすべて送ってください。1 つでも欠けるとバックエンドの検証エラーになります。該当しない場合もキーを削らず空文字を渡します。

### 例：画像検索

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/search' \
  -H 'Content-Type: application/json' \
  -d '{"query":"data center server room","max_results":3,"tag":"resource.image"}'
```

```json
{
  "title": "Contemporary computer on support between telecommunication racks…",
  "url": "https://www.pexels.com/photo/black-hardwares-on-data-server-room-4597280/",
  "snippet": "📷 Brett Sayles · 5568×3712",
  "content": "https://images.pexels.com/photos/4597280/pexels-photo-4597280.jpeg"
}
```

`resource.image` では `content` が**画像の直リンク**、`snippet` がサイズと撮影者の行になり、フィールドの役割がウェブ検索と異なります。確認できた取得元は pexels と pixabay です。関連性は緩めで、「量子コンピュータ」のクエリで先頭にオフィスの会議写真が返りました。順位をそのまま信じず、キーワードで検証してください。

---

## 3 · 本文抽出 `POST /v1/extract`

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/extract' \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://example.com"}'
```

```json
{
  "code": 0,
  "data": {
    "url": "https://example.com",
    "title": "Example Domain",
    "content": "This domain is for use in documentation examples…"
  }
}
```

失敗時の形（対象サイトがネットワーク層で遮断されている、または JS のみで描画される場合）：

```json
{"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

このエラーの HTTP ステータスは `200` ではなく `422` です。本サンドボックスからまったく到達できないサイト（QingSearch のページを参照）でも同じ結果だったため、`/v1/extract` は第三者視点の到達性プローブとしても使えます。

---

## 4 · API キー（任意）

登録は 1 回の呼び出し、メールのみ、確認コードなしです。

```bash
curl -s -X POST 'https://api.anysearch.com/v1/auth/email/register' \
  -H 'Content-Type: application/json' \
  -d '{"email":"you@example.com"}'
```

平文キーは成功レスポンスで**一度だけ**返るので、自分で保管してください。利用時は `Authorization: Bearer <key>` として送ります。得られるのは高い上限であり、追加の機能ではありません。**本稿はすべて匿名の経路で作成しました。**

---

## 5 · 拒否の形

| 状況 | レスポンス |
|---|---|
| `query` なし | `{"code":-1,"message":"Query is required."}` |
| `zone` が不正 | `{"code":-1,"message":"Invalid zone: us. Valid values: cn, intl."}` |
| `tag` が不正 | `{"code":-1,"message":"Invalid tag: web."}` |
| 存在しないドメイン | `{"code":-1,"message":"Capabilities temporarily unavailable."}` |
| sub-domains に `domain` なし | `{"code":-1,"message":"At least one domain parameter is required."}` |
| 抽出が遮断 | HTTP 422、`error_code:"extract_failed"` |

規則性として、業務エラーはすべて HTTP 200 + `code:-1` で、4xx を使ったのは抽出失敗だけでした。判定は HTTP ステータスではなく `code` で行ってください。

---

## 6 · コンプライアンス

`https://api.anysearch.com/robots.txt` — 提供元は自ら skill を公開しており（`github.com/anysearch-ai/anysearch-skill`、Apache-2.0）、匿名アクセスが可能であることも明記しています。本リポジトリは公開された契約を記録し、実際のレスポンスで 1 項目ずつ検証したものです。キー付きの商用枠は提供元の規約に従います。本稿にはフィンガープリント偽装も captcha 回避も含まれません。

---

非公式な記録です。2026-11-13 に中国大陸の出口から実測しました。フィールドの値は観測結果であり、保証ではありません。
