# 博查 AI 検索（bocha.cn / api.bochaai.com）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

**結論：匿名の経路はありません。2 つの面がどちらも認証の内側にあります。消費者向けサイトはログイン済みの token、開放 API は有料のキーを要求します。**

| 面 | エンドポイント | 匿名での結果 |
|---|---|---|
| 消費者向けサイト | `POST https://bocha.cn/api/v1/question/msearch?rid=<uuid>` | **401** `{"status":401,"error":"Unauthorized","message":"Invalid token"}` |
| 開放 API | `POST https://api.bochaai.com/v1/web-search` | **401** `{"code":"401","message":"Invalid API KEY","log_id":"…"}` |
| 開放 API | `POST https://api.bochaai.com/v1/agent-search` | **401** 同上 |
| 開放 API | `POST https://api.bochaai.com/v1/rerank` | **400** `Missing parameter model` — パラメータ検証がキー検証より先に走ります |

フロントエンドは `/api/v1` の各リクエストに `localStorage.access_token` の `Bearer` トークンを付けます。bundle にはキー不要の `/open/v1` プレフィックスも存在しますが、試したすべてのパスが **404** を返し、`/open/v1/question/msearch` は `{"status":404,"error":"Not Found","path":"/open/v1/question/msearch"}` でした。どちらのホストにも未認証のパスは見つかりませんでした。

したがって本ページが記録するのは**契約の形**であり、実データではありません。以下の各項目は (a) サーバー自身の拒否を実測したもの、または (b) サイトの JavaScript bundle から静的に読み取ったもので、推測は含みません。

---

## 1 · 消費者向けサイト：ストリーム検索 `POST /api/v1/question/msearch`

### 形（静的証拠：chunk `951-0762cf30a4591d9d.js`、モジュール 6839）

```js
fetch(`https://bocha.cn/api/v1/question/msearch?rid=${rid}`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ query, model, botId })
})
```

- `rid` — クライアントが生成するリクエスト id です（形としては 32 桁の UUID で足ります。サーバーが我々を拒否したのは token の欠落が理由で、id ではありません）。
- 新しい質問の body キーは `query`、`model`、`botId`。同じスレッドへの追加質問は `questionId`、`answerId`、`botId`、`model`。ユーザーがエージェントを選んでいないとき、フロントは空の `model` と空の `botId` を送ります。
- 転送は **SSE** で、リテラルの `data:[DONE]` 行で終わります。

### イベント種別

`data:` の各行は `card_type` を判別子とする 1 つの JSON オブジェクトです。フロントの `switch`（bundle の原文）は次のものだけを処理します。

| `card_type` | ペイロードの位置 | 意味 |
|---|---|---|
| `search_question` | `arguments.messages.question_id` | 質問が受理され id が振られる |
| `search_tags` | `arguments` | クエリ書き換え / タグ |
| `search_sources` | `arguments` | ウェブの出典 |
| `search_images` | `arguments` | 画像結果 |
| `search_videos` | `arguments` | 動画結果 |
| `search_answer` | `arguments` | ストリームされる回答テキスト |
| `search_follow` | `arguments` | 追加質問の候補 |
| `search_error` | `arguments.messages` | エラー文字列。`QUERY_TEXT_NOT_SAFE` は別系統のコンテンツ審査 UI を起動します |

それ以外の `card_type` は黙って捨てられます。パーサーに `default` 分岐はありません。

### 正規化された回答オブジェクト（静的証拠、chunk `c692.js`）

`search_answer` を消費する reducer は次を生成します。

```
answer_id  answer_text  answer_search_engine  feedback_type
bot_id     bot_name     created_at            sources  images  videos  followUps
```

`answer_search_engine` が `common_chat_agent`、`bocha_search:websearch`、`bocha_search:esgexpert` の場合、描画前に `tongyi-turbo` へ写像されます。`sources` / `images` / `videos` の内部要素の形は観測できませんでした。これらの配列は有効な token の内側にしか存在しません。

---

## 2 · 開放 API：`POST /v1/web-search`

ドキュメントは `open.bochaai.com` にあります。キーが必要で、`Authorization: Bearer <KEY>` を付けます。

```bash
curl --location 'https://api.bochaai.com/v1/web-search' \
--header 'Authorization: Bearer Your-API-KEY' \
--header 'Content-Type: application/json' \
--data '{
  "query": "告诉我阿里巴巴2024年ESG报告的重点",
  "freshness": "oneYear",
  "summary": true,
  "count": 8
}'
```

### リクエスト

| フィールド | 型 | 説明 |
|---|---|---|
| `query` | string | 自然言語クエリ。キーワード列ではなく文を受け取れる点が売りです |
| `freshness` | string | 時間窓。公式例に `oneYear` があり、他の列挙値は**未検証**です |
| `summary` | bool | 各結果にモデル生成の `summary` を付けます |
| `count` | int | 件数。公式例は `8`、上限は**未検証**です |

### レスポンス

```json
{
  "_type": "SearchResponse",
  "queryContext": { "originalQuery": "告诉我阿里巴巴2024年ESG报告的重点" },
  "webPages": {
    "webSearchUrl": "https://bochaai.com/search?q=...",
    "totalEstimatedMatches": 606721,
    "value": [
      {
        "id": "https://api.bochaai.com/v1/#WebPages.0",
        "name": "阿里巴巴发布2024年ESG报告 持续推进减碳与数字化普惠",
        "url": "https://www.alibabagroup.com/document-1752073403914780672",
        "siteName": "阿里巴巴集团",
        "siteIcon": "https://th.bochaai.com/favicon?domain_url=...",
        "snippet": "阿里巴巴集团发布《2024 财年环境、社会和治理（ESG）报告》…",
        "summary": "报告显示，阿里巴巴扎实推进减碳举措…",
        "datePublished": "2024-07-22T00:00:00+08:00"
      }
    ]
  }
}
```

封筒は意図的に Bing の `SearchResponse`（`webPages.value`、`totalEstimatedMatches`）に合わせてあり、Bing を解析しているコードはほぼそのまま流用できます。`summary` は `summary:true` を要求したときだけ現れます。

### 同じホストの他の製品

| 製品 | パス | 匿名 |
|---|---|---|
| Web Search API | `/v1/web-search` | 401 Invalid API KEY |
| Agent Search API | `/v1/agent-search` | 401 Invalid API KEY |
| Semantic Reranker | `/v1/rerank` | 400 `Missing parameter model` → モデル名を付けると 404 `Invalid rerank model` |

`/v1/rerank` が最も興味深い点です。キーより**先に** `model` を検証するため、書式の誤りと未認証を区別できます。受け付けるモデル識別子は公開ページからは特定できませんでした（ページにあるモデルファミリ名 `bocha-semantic-reranker` は拒否されました）ので、正確な値は不明として扱ってください。

---

## 3 · 実務的な意味

- **博查の検索結果が欲しい場合** は `open.bochaai.com` で登録し、キーを取得し、価格ページに従って課金します。スクレイピングの近道はありません。2 つの面はどちらも 401 を返し、消費者向けサイトの token は自前のログインフローから得られます。
- **すでに Bing を解析している場合**、`webPages.value[]` の `name`/`url`/`snippet` は Bing の `webPages.value[]` と 1 対 1 で対応し、増えているのは `siteName`、`siteIcon`、`datePublished` だけです。
- **`freshness` の値を推測しないでください。** ベンダー自身の例で確認できるのは `oneYear` のみです。

---

## 4 · 拒否の形

| 状況 | レスポンス |
|---|---|
| 消費者向けサイト、token なし | HTTP 401 `{"timestamp":"…","status":401,"error":"Unauthorized","message":"Invalid token","path":"/api/v1/question/msearch"}` |
| 開放 API、キーなし | HTTP 401 `{"code":"401","message":"Invalid API KEY","log_id":"8ebf3dc5fdc0a3b1"}` |
| 開放 API、未知のパス | HTTP 404 `{"timestamp":"…","status":404,"error":"Not Found","message":"No message available"}` |
| Rerank、model なし | HTTP 400 `{"message":"Missing parameter model","code":"400","log_id":"…"}` |

エラー本体が面ごとに違う点に注意してください。消費者向けサイトは Spring 形式の `{timestamp,status,error,message,path}`、開放 API は `{code,message,log_id}` です。1 つのパーサーで両方は扱えません。

---

## 5 · コンプライアンス

`https://bocha.cn/robots.txt` と `https://open.bochaai.com/robots.txt` — 本リポジトリは公開された API 契約を記録します。キー付きの商用枠は独自規約に従う商用サービスであり、本稿はキーの迂回を提案しません。フィンガープリント偽装もトークン窃取も含みません。

---

非公式な記録です。2026-11-13 に中国大陸の出口から実測しました。静的証拠の項目はその旨を明記しています。開放 API 側の 4 エンドポイントのうち 3 つは、パラメータ検証の段階までしか確認できていません。
