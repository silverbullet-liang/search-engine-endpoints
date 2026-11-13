# 秘塔 AI 検索（Metaso、metaso.cn）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

**結論：Web 版の匿名 API は完全に使用可能です。API Key もログインも不要です。**
`POST /api/search/chat` は Web 版で質問するときに実際に飛ぶリクエストで、SSE ストリーム（思考プロセス＋本文）を返します。`POST /api/search-result` で引用項目（30 フィールド）を取得し、`GET /api/knowledge/detail/<id>` でページ本文全体を取得できます。

唯一のハードルは 1 つの Cookie：`tid=<任意の UUID>`。**自分で UUID を生成すれば通ります**（実測：`tid` なしでは 429、ランダム UUID を付けると即座に 50 KB のストリームが返る）。

| API | 前提条件 | 実測 |
|---|---|---|
| `POST /api/search/chat` | `Cookie: tid=<UUID>` | 200、SSE ストリーム 50–90 KB |
| `POST /api/search-result` | `Cookie: tid=<UUID>` | 200、59 KB JSON、citations 6 件 |
| `GET /api/knowledge/detail/<id>` | `Cookie: tid=<UUID>` | 200、2–3 KB JSON、ページ本文 |
| `GET /api/meta-config/by-key?configKey=outputTheme` | 不要 | 200、1.1 KB |
| `GET /api/search-template` | 不要 | 200、6.8 KB |
| `GET /api/my-info` | ログイン | 200 + `{"errCode":401,"errMsg":"需要登录"}` |
| `POST /api/v1/search` | **公式 API Key** | Key なしでは `{"errCode":2005,"errMsg":"API密钥无效"}` |

> 以下はすべて**Web 版の匿名 API** であり、公式のオープン API ではありません。

---

## 1 · 検索の実行 `POST /api/search/chat`

### リクエスト方法

```http
POST https://metaso.cn/api/search/chat
Content-Type: application/json
accept: text/event-stream
metaso-pc: pc
Cookie: tid=<任意の UUID>
Referer: https://metaso.cn/
```

### リクエスト例

```bash
TID=$(python3 -c 'import uuid;print(uuid.uuid4())')

curl -sS -N -X POST 'https://metaso.cn/api/search/chat' \
  -H 'Content-Type: application/json' \
  -H 'accept: text/event-stream' \
  -H 'metaso-pc: pc' \
  -H "Cookie: tid=$TID" \
  -H 'Referer: https://metaso.cn/' \
  -d '{
    "model": "fast_thinking",
    "stream": true,
    "messages": [{
      "id": "temp-11111111-1111-4111-8111-111111111111",
      "key": "temp-22222222-2222-4222-8222-222222222222",
      "conversationId": "temp-33333333-3333-4333-8333-333333333333",
      "role": "user",
      "content": "量子计算是什么",
      "markdownContent": "量子计算是什么",
      "engineType": "",
      "filter": "all",
      "contentType": 0,
      "mode": "detail"
    }],
    "engineType": "",
    "mode": "detail",
    "filter": "all",
    "outputStyle": "正常",
    "darkMode": false,
    "outputLanguage": "中文",
    "htmlNoDisplayEnable": true,
    "metaso-pc": "pc"
  }'
```

### リクエストフィールド

| フィールド | 実測値 | 説明 |
|---|---|---|
| `model` | `fast_thinking` / `fast` / `ds` / `pro` | Web 版デフォルトは `fast_thinking`（思考プロセス付き）。4 つの値すべて受け付け |
| `stream` | `true` | SSE を受け取るには true が必須 |
| `messages[].content` | 質問テキスト | 本体 |
| `messages[].markdownContent` | content と同じ | フロントエンド描画用 |
| `messages[].id` / `key` / `conversationId` | `temp-<uuid>` 形式 | **接頭辞 `temp-` がポイント**。フロントエンドはこれで「まだ保存されていないローカルセッション」をマークする |
| `messages[].filter` | `all` | 検索範囲のフィルタ |
| `messages[].mode` / トップレベル `mode` | `detail` | `detail` は詳細モード |
| `engineType` | `""` / `pdf` / `quanwang` | 空文字列は総合検索。`pdf` は論文ライブラリ、`quanwang` はウェブ全体（`/api/metaso-ai-config` の demos を参照） |
| `outputLanguage` | `中文` | 出力言語 |
| `token` | 152 文字の base64 暗号文 | Web 版は付けてくる。**実測では省略可能**。付けなくても正常に結果が出る |

### レスポンス例（実データ、イベント先頭の数フレーム）

```
data:{"data":{"id":"2116429832413700097"},"type":"conversation_init"}

data:{"data":{"id":"2116429832443060224"},"type":"user_message_init"}

data:{"data":{"id":"2116429832413700096"},"type":"response_message_init"}

data:{"type":"heartbeat"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-e511-7238-a7c5-f9a15ab88ff3","choices":[{"delta":{"role":"assistant","action":"搜索","reasoning_content":"\n搜索 “人工智能 定义 发展现状 2025 2026”\n"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"role":"assistant","reasoning_content":"搜索到15条结果。"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"took":8.99364948272705,"role":"assistant",…},"index":0}],"object":"chat.completion.qa_with_agent"}

data:{"created":1793431168,"model":"metaso-qa-with-agent","id":"01a190d3-…","choices":[{"delta":{"role":"assistant","content":"**人工智能**（Artificial I"},"index":0}],"object":"chat.completion.qa_with_agent"}

data:[DONE]
```

### イベント表

| `type` / `object` | ペイロード | 説明 |
|---|---|---|
| `conversation_init` | `data.id` | **セッション id**。`https://metaso.cn/chat/<id>` を組み立てられる |
| `user_message_init` | `data.id` | ユーザーメッセージの id |
| `response_message_init` | `data.id` | 回答メッセージの id |
| `heartbeat` | `{type:"heartbeat"}` | アイドル時のキープアライブ。頻度は約 1 件/2 秒 |
| `chat.completion.qa_with_agent` | `choices[0].delta` | 本体。`delta` 内のフィールドは下記 |
| `error` | `{msg,code,showToast,type}` | エラー。例：`{"msg":"Too Many Requests","code":429}` |
| `[DONE]` | — | ストリーム終了マーク（`data:` の後ろは JSON ではない） |

`choices[0].delta` にフレームごとに現れるフィールド：

| フィールド | 意味 |
|---|---|
| `role` | 固定で `assistant` |
| `action` | `搜索` —— 検索中 |
| `reasoning_content` | 思考プロセスの増分（「搜索到 15 条结果」のようなもの）。連結すると完全な推論過程になる |
| `took` | この区間の所要時間（秒、浮動小数点） |
| `content` | **本文の増分**。Markdown テキスト。フレームごとに連結 |

> 先頭の `id`（`01a190d3-e511-7238-a7c5-f9a15ab88ff3`）が、次のステップ `search-result` に必要な `resultId` です。

### パースコード

```python
import json, requests, uuid

def metaso(question, model="fast_thinking"):
    tid = str(uuid.uuid4())
    body = {
        "model": model, "stream": True,
        "messages": [{
            "id": f"temp-{uuid.uuid4()}", "key": f"temp-{uuid.uuid4()}",
            "conversationId": f"temp-{uuid.uuid4()}", "role": "user",
            "content": question, "markdownContent": question,
            "engineType": "", "filter": "all", "contentType": 0, "mode": "detail",
        }],
        "engineType": "", "mode": "detail", "filter": "all",
        "outputStyle": "正常", "darkMode": False, "outputLanguage": "中文",
        "htmlNoDisplayEnable": True, "metaso-pc": "pc",
    }
    r = requests.post("https://metaso.cn/api/search/chat", json=body, stream=True, timeout=120,
                      headers={"accept": "text/event-stream", "metaso-pc": "pc",
                               "Cookie": f"tid={tid}", "Referer": "https://metaso.cn/"})
    answer, think, result_id, conv_id = [], [], None, None
    for line in r.iter_lines(decode_unicode=True):
        if not line or not line.startswith("data:"):
            continue
        payload = line[5:].strip()
        if payload == "[DONE]":
            break
        ev = json.loads(payload)
        t = ev.get("type")
        if t == "conversation_init":
            conv_id = ev["data"]["id"]
        elif t == "error":
            raise RuntimeError(ev)
        elif ev.get("object") == "chat.completion.qa_with_agent":
            result_id = ev.get("id") or result_id
            d = ev["choices"][0].get("delta", {})
            if d.get("reasoning_content"):
                think.append(d["reasoning_content"])
            if d.get("content"):
                answer.append(d["content"])
    return {"conversation": conv_id, "resultId": result_id,
            "answer": "".join(answer), "thinking": "".join(think)}
```

---

## 2 · 引用項目の取得 `POST /api/search-result`

前のステップのストリームで取得した `id` が `resultId` です。

### リクエスト方法

```http
POST https://metaso.cn/api/search-result
Content-Type: application/json
Cookie: tid=<UUID>

{"resultId":"01a190d3-e511-7238-a7c5-f9a15ab88ff3"}
```

### レスポンス例（実データ、citations の 1 件目を抜粋）

```json
{
  "errCode": 0,
  "errMsg": "success",
  "data": {
    "citations": [
      {
        "id": "9971e3ba-b937-4add-976d-6ff4b53ab6f4",
        "title": "2026-2030年全球及中国汞监测行业技术与市场分析报告（GEPD7M5K1S2L）",
        "link": "https://m.gepresearch.com/75/view-1108366-1.html",
        "snippet": "▉ 报告目录 第一章 行业概述与研究方法 …",
        "date": "2026年07月09日",
        "publish_date_str": "2026-07-09",
        "publish_date": 1783526400,
        "author": "GEP Research",
        "institution": "GEP Research",
        "site": ["m.gepresearch.com", "gepresearch.com", "com"],
        "authority": 4,
        "article_type": "行业分析报告",
        "language": "ZH",
        "type": "chunk",
        "chunk_id": 7,
        "engine": "meta",
        "version": 4,
        "rank_policy_score": 0.8135359454154968,
        "rank_policy_adjustment": 0.0,
        "display": { "refer_id": 1 },
        "origin_ids": [1],
        "ids": ["https://m.gepresearch.com/75/view-1108366-1.html"]
      }
    ],
    "not_citations": []
  }
}
```

### フィールド表（30 個、実測の全量）

| フィールド | 型 | 説明 |
|---|---|---|
| `id` / `file_uuid` | string | ドキュメント id。`knowledge/detail` に使用可 |
| `title` / `orig_title` / `orig_o_title` | string | タイトル。`orig_*` は切り詰め前の原文 |
| `link` | string | リンク先ページ |
| `snippet` | string | マッチ断片（長い場合あり。本文のスライス） |
| `date` / `publish_date_str` | string | 表示日付 / ISO 日付 |
| `publish_date` / `update_date` | int / string | タイムスタンプ / ISO 時刻 |
| `orig_date` | string | 元の公開日 |
| `author` / `author_ori` / `authors` / `authors_ori` | string / list | 作者。`*_ori` は原文 |
| `institution` | string | 機関 |
| `site` | list | ドメイン分割。例：`["m.gepresearch.com","gepresearch.com","com"]` |
| `ids` | list | `link` と同じ内容の重複除去セット |
| `authority` | int | 権威度（実測 4） |
| `article_type` | string | 記事タイプ（`行业分析报告` など） |
| `language` | string | `ZH` / `EN` |
| `type` | string | `chunk` = 本文スライス |
| `chunk_id` | int | スライスの順番 |
| `engine` | string | 元エンジン。`meta` など |
| `version` | int | ドキュメントバージョン |
| `rank_policy_score` | float | ソートスコア 0–1 |
| `rank_policy_adjustment` | float | ソート補正 |
| `display.refer_id` | int | **本文内の脚注番号**。`[1]` に対応 |
| `origin_ids` | list | 引用番号の集合 |
| `agent_qa_meta` | object | トリガーとなったサブクエリ `{query, display, id}` |
| `meta` | list | 追加メタ情報 |

> `display.refer_id` は、回答本文の `[n]` マークを具体的なリンクへ対応付ける重要フィールドです。

---

## 3 · ページ全文 `GET /api/knowledge/detail/<id>`

```http
GET https://metaso.cn/api/knowledge/detail/8701568319464501249
Cookie: tid=<UUID>
```

```json
{"errCode":0,"errMsg":"success","data":{"id":"…","dirRootId":"…","name":"…","byUser":"…","description":"…"}}
```

該当ドキュメントの本文／説明を返します。`data.id` は citations の `id` / `file_uuid` に対応します。

---

## 4 · URL で直接検索（コード不要）

Web 版は質問をそのまま URL に入れると、サーバー側でセッションを作成してリダイレクトします：

```
https://metaso.cn/?q=<URL エンコードした質問>
```

実測では `https://metaso.cn/chat/2116430779699875841` へリダイレクトされ、ページに完全な回答が表示されます。API が生きているかを手早く確認するのに向いた経路です。

---

## 5 · レート制限（重要）

匿名呼び出しには **IP 単位のレート上限**があります。超過すると SSE の最初のフレームはまだ `conversation_init` で、直後に次が来ます：

```
data:{"msg":"Too Many Requests","code":429,"showToast":false,"type":"error"}
data:[DONE]
```

実測：連続 6–8 回の検索で発動。同一 IP では**ブラウザページも一緒に制限されます**（クライアント指紋の判定ではありません）。65 秒待っても回復しません。判定方法：ストリームに `"code":429` が現れるかを見てください。HTTP ステータスコードだけを見てはいけません（**HTTP は常に 200**）。

`search-result` と `knowledge/detail` はこの制限の影響を受けません（実測で連続リクエストが正常に返る）。

---

## 6 · 公式 API との違い

| 項目 | Web 版匿名 API | 公式 API |
|---|---|---|
| アドレス | `metaso.cn/api/search/chat` | `metaso.cn/api/v1/search` |
| 認証 | `Cookie: tid=<UUID>` | `Authorization: Bearer <Key>` |
| レスポンス | SSE ストリーム（思考プロセス＋本文＋引用 id） | 一括 JSON |
| 費用 | なし | 公式の課金に従う |
| 安定性 | フロントエンド改版で変わる | バージョンの保証あり |

Key なしで公式エンドポイントを叩いたときの実際のレスポンス：

```json
{"errCode":2005,"errMsg":"API密钥无效"}
```

---

## 免責事項

本書は Web 版で公開アクセス可能な HTTP エンドポイントと実際のレスポンスを記録したもので、相互運用とアクセス可能性の研究を目的とし、クロールツールは含みません。リクエストには一切のアカウント認証情報を使用しておらず、`tid` はローカルで生成したランダム UUID です。リクエスト頻度は人間の使用よりはるかに低く抑え、対象サイトの利用規約を守ってください。API はいつでも変更される可能性があります。
