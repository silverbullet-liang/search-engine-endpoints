# search-engine-endpoints

[English](llms.txt) · [简体中文](llms.zh-CN.md) · [繁體中文](llms.zh-TW.md) · **日本語**

> 13 プラットフォームの公開 HTTP エンドポイントを匿名で実測した一覧です。Bing / Baidu / 360 / Sogou / Shenma（汎用）、Bilibili / Douyin（垂直）、Metaso AI / Yuanbao / AnySearch（AI）、Bocha AI（キー必須）、QingSearch（到達不可）。実測期間 2026-10-25 〜 11-13。

機械可読の全量一覧（JSON、12 エンジン / 42 エンドポイント / フィールド表 / 組合せ例）：https://silverbullet-liang.github.io/search-engine-endpoints/api.json

## 匿名でそのまま使える（ログイン不要・キー不要）

- **Bing 画像ページング**：`GET https://cn.bing.com/images/async?q=<kw>&first=<1-based>`、35 件/バッチ、`first` でページング、`md5` で重複排除
- **Bing サジェスト**：`/OSJSON.aspx?query=` が OpenSearch JSON（12 件）を返す
- **Bilibili 動画検索**：`/x/web-interface/search/type?search_type=video&keyword=`、先に `buvid3` 取得、`page_size` ≤50、`order=pubdate|click`
- **Bilibili サジェスト / トレンド**：`s.search.bilibili.com/main/{suggest,hotword}`
- **Douyin サジェスト / トレンド**：`/aweme/v1/web/search/sug/`、`/aweme/v1/web/hot/search/list/?detail_list=1`、署名不要
- **360 画像 JSON**：`image.so.com/j?q=&pn=`、1 回 85〜234 件、38 フィールド、`list` は累積集合
- **360 サジェスト**：`sug.so.360.cn/suggest?word=`
- **Baidu サジェスト**：`www.baidu.com/sugrec?prod=pc&wd=`（JSON）
- **Shenma ライト版検索**：`GET https://m.sm.cn/s/lite?q=<kw>&page=<1..5>`、SSR HTML、WAF なし、署名なし
- **Metaso AI 検索**：`POST https://metaso.cn/api/search/chat`、SSE。必要なのは `Cookie: tid=<任意の UUID>` だけ
- **Yuanbao 検索 / AI 回答**：`GET https://so.qq.com/isearch?query=<kw>&quick=1&page=<1..6>`、SSR + RSC flight
- **Yuanbao サジェスト**：`sor.html5.qq.com/api/getsug?...key=<kw>&m=<cb>`、**GBK** の JSONP
- **AnySearch Web 検索**：`POST https://api.anysearch.com/v1/search`、body `{"query":…,"max_results":≤10,"zone":"cn|intl"}` —— **英語クエリのみ**。中国語クエリは裁判文書のコーパスに落ちます
- **AnySearch 本文抽出**：`POST https://api.anysearch.com/v1/extract`、body `{"url":…}` → `{title, content}`。失敗は HTTP 422 + `error_code:"extract_failed"`
- **AnySearch 垂直検索**：同じエンドポイントに `"tag"` を付ける。`GET /v1/sub-domains?domain=<d>` で有効なタグを列挙。`resource.image` の `content` は画像の直リンク
- **AnySearch キー登録**：`POST /v1/auth/email/register`、メールのみ、平文キーは一度だけ返る（上限が上がるだけで機能は増えません）

## 前提条件が必要なもの

- Bing 画像のバッチ跨ぎページング：ブラウザセッションの Cookie が必要（単一バッチなら不要）
- Bilibili 動画検索：先に `GET https://www.bilibili.com/` で `buvid3` を取らないと 412
- Bing Web 検索：1 ページ目の 10 件のみ安定（`first` は外部クライアントでは効かない）
- Metaso AI 検索：`tid` はローカルで生成したランダム UUID でよい。匿名は IP 単位のクォータがあり、超過時は 200 のストリーム内 `code:429`
- AnySearch：API キーはレート上限を上げるだけで、匿名枠があることはベンダーの文書が明記しています

## 匿名では使えない（理由付き、盲目的に再試行しない）

| エンドポイント | 理由 |
|---|---|
| Douyin コンテンツ検索 | `status_code: 2483`「先にログインしてください」 |
| Baidu Web 検索 | curl は 302 → `wappass` CAPTCHA（実ブラウザは 200） |
| Baidu 画像 `acjson` | `{"antiFlag":1,"message":"Forbid spider access"}` |
| 360 Web 検索 | 302 → `qcaptcha` |
| Sogou Web / 画像 / サジェスト | 302 `antispider` / `info:"forbid"` / 200 + 0 バイト |
| Shenma `/s?q=` | Alibaba の `bixi` punish シェル、`cloud_ip_bl` —— `/s/lite` を使う |
| Metaso 公式 `/api/v1/search` | API キー必須（`errCode 2005`）—— Web 側のエンドポイントを使う |
| Yuanbao 内部 `query_new` | body に `verify{salt,timestamp,sign}`（約 122 hex、RSA と推定）が必要、アルゴリズム非公開 |
| Bocha 消費者向け `/api/v1/question/msearch` | 401 `Invalid token` —— ログイン token が必要 |
| Bocha 開放 API `/v1/web-search`、`/v1/agent-search` | 401 `Invalid API KEY` —— 有料キーが必要 |
| Bocha `/v1/rerank` | 400 `Missing parameter model` → 404 `Invalid rerank model`。同じくキー保護 |
| QingSearch `qingsearch.com` | **ホスト到達不可** —— TCP 80/443/8080/8443/3000 すべてタイムアウト、TLS ハンドシェイクなし |
| AnySearch 中国語クエリ | 遮断ではなく劣化。中国語コーパスは裁判文書と DOI しか返しません |

## フィールドの正確性（最も踏みやすい点）

- Douyin トレンド `word_list` は実測 **49 件**、`position` は 1 始まり、`hot_value` は整数
- Bilibili `duration` は「分:秒」で**秒は 0 埋めされない**（`2398:14`、`189:9`）、`pic` は `//` 始まり
- Bilibili `result` に `type:"ketang"`（`bvid` 空、`pubdate` 0）が混ざるので先に除外。タイトルに `<em class="keyword">`
- 360 `list` は**累積集合**（`pn=30` は `pn=0` を全部含む）。`rn` は無視。`"False"` は文字列
- Bing 画像 `desc` は `U+E000`/`U+E001` でハイライト語を囲む。フラグメントに `<img>` はない
- Baidu `gsm` は `pn` の 16 進（30→`1e`、60→`3c`）
- Shenma `api.m.sm.cn/rest` の最上位は配列ではなく **dict** `{"0":{…}}`。ライト版には `cpc-card` 広告が混ざる
- Yuanbao の結果は **DOM にない**。`self.__next_f.push([1,"…"])` の flight テキスト内。`28:T8738,` は**16 進**のバイト数
- Yuanbao はヒット語を U+E40A/U+E40B で囲む。`base_info.url` は内部ドキュメント id で、実リンクは `sup_url`/`h5_url`
- Metaso SSE は各フレーム `data:{…}`、本文は `choices[0].delta.content`、思考は `delta.reasoning_content`
- AnySearch の `max_results` は 10 で静かに頭打ち（11 も 50 も 10 件）。業務エラーは HTTP 200 + `code:-1` で、4xx は extract の失敗だけ
- AnySearch の `zone` は中国語クエリを地域で絞りません。見るべきはパラメータではなくコーパスです
- Bocha のエラー本体は面ごとに違います。消費者向けは Spring の `{timestamp,status,error,message,path}`、開放 API は `{code,message,log_id}`

## ドキュメント構成

- ブラウズ：https://silverbullet-liang.github.io/search-engine-endpoints/
- エンジンごとに 1 ディレクトリ：`bing/ baidu/ 360/ sogou/ shenma/ bilibili/ douyin/ metaso/ yuanbao/ smartedu/ anysearch/ bocha/ qingsearch/ uapis/`
- 各ドキュメントは 4 言語：`README.md`（英語）、`.zh-CN.md`、`.zh-TW.md`、`.ja.md`
- リポジトリ：https://github.com/silverbullet-liang/search-engine-endpoints

- UAPI の `limit` は metadata にエコーされるだけで効かない：limit=2/3/5 いずれも 25 件。呼び出し側で切り詰めること。`fetch_full` は 6.6 秒
