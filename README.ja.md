# search-engine-endpoints

追加：**UAPI Pro Search**（[uapis/](uapis/README.md)）。複数ソースをサーバ側で統合し重複排除と再ランクを行う AI 検索。匿名・キー不要。中文クエリは通常の中国語 Web 結果を返す。`limit` はエコーされるが効かず、実測では 25 件固定。


[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

13 のプラットフォームの公開 HTTP エンドポイントを実測した記録です。**Bing / Baidu / 360 / Sogou**（汎用検索）+ **Bilibili / Douyin / Shenma**（垂直）+ **Metaso AI / Yuanbao / AnySearch**（AI 検索）+ **Bocha AI**（キー必須、匿名経路なし）+ **QingSearch**（ホスト到達不可、否定結果として記録）+ **SmartEdu**（中国国家小中高教材プラットフォーム）。それぞれについて、使えるかどうか、正しい呼び方、フィールドの実際の値までを書いています。

**オンライン版：https://silverbullet-liang.github.io/search-engine-endpoints/** ← 全内容を単一ファイルのドキュメントサイト（パラメータ表、ヘッダー、リクエスト例、レスポンス例）としても公開しています。

結論はすべて 2026-10-25 〜 2026-11-13 に再現可能な形で実測したものです。手法は [bing/method.md](bing/method.md) を参照してください。

> **非公式プロジェクトです。** Microsoft、Baidu、360、Sogou、Bilibili、ByteDance、Alibaba、Metaso、Tencent、Bocha、AnySearch、QingSearch、SmartEdu プラットフォームのいずれとも関係なく、認可も受けていません。
> 本リポジトリは**収集ツールを提供せず**、CAPTCHA の回避、フィンガープリントの偽装、IP ローテーションの方法も提供しません。
> 利用前に [NOTICE.md](NOTICE.md) をお読みください。

---

## 13 サービス一覧

**汎用検索**

| | Bing | Baidu | 360 | Sogou |
|---|---|---|---|---|
| **Web 結果ページ** | 200 だが 1 ページ目のみ | 302 CAPTCHA¹ | 302 CAPTCHA | 302 antispider |
| **画像エンドポイント** | フラグメント、**ページング可** | 200 + `antiFlag` | **200 利用可**（累積集合） | 200 + `forbid` |
| **サジェスト** | 利用可（HTML/JSON） | **利用可**（JSON/JSONP） | **利用可**（JSON） | 200 + 0 バイト |
| **レスポンス形式** | ほぼ HTML | JSON | JSON | — |
| **ドキュメント** | [bing/](bing/README.md) | [baidu/](baidu/README.md) | [360/](360/README.md) | [sogou/](sogou/README.md) |

**垂直・AI・教育**

| | Bilibili | Douyin | Shenma | Metaso AI | Yuanbao | SmartEdu |
|---|---|---|---|---|---|---|
| **コンテンツ検索** | **動画検索は利用可**（buvid3 必要） | 200 + `2483` ログイン必要 | **ライト版は利用可**（`/s/lite`、5 ページ） | **匿名 SSE 利用可**（キー不要） | **SSR 利用可**（`/isearch`、6 ページ） | **カタログ分割 + ローカル絞り込み**（3565 冊） |
| **AI 回答** | — | — | — | **利用可**（SSE ストリーム） | **利用可**（疑問文形式のクエリ） | — |
| **サジェスト** | **利用可**（ハイライト範囲付き） | **利用可**（署名不要） | punish スクリプト（`sugs` サブドメイン遮断） | — | **利用可**（JSONP + GBK） | — |
| **ランキング** | **利用可**（10 件） | **利用可**（49 件 + ヒート値） | **利用可**（`api.m.sm.cn/rest` JSON） | — | — | — |
| **引用項目** | — | — | — | **利用可**（30 フィールド） | **利用可**（`sup_num` の脚注付き） | — |
| **ダウンロード直リンク** | — | — | — | — | — | **利用可**（PDF、公開 CDN） |
| **レスポンス形式** | JSON | JSON | HTML + JSON | SSE + JSON | HTML（RSC flight） | JSON |
| **ドキュメント** | [bilibili/](bilibili/README.md) | [douyin/](douyin/README.md) | [shenma/](shenma/README.md) | [metaso/](metaso/README.md) | [yuanbao/](yuanbao/README.md) | [smartedu/](smartedu/README.md) |

**AI アグリゲータと、応答しなかった 1 社**

| | AnySearch | Bocha AI | QingSearch |
|---|---|---|---|
| **匿名** | **可**——全エンドポイント | **不可**——両面とも 401 | **応答なし**——TCP タイムアウト |
| **Web 検索** | **利用可**（≤10 件） | 401 `Invalid token` / `Invalid API KEY` | — |
| **画像検索** | **利用可**、`tag: resource.image` | ログイン必須 | — |
| **本文抽出** | **利用可**（`/v1/extract`） | — | — |
| **垂直検索** | 16 ドメイン、タグは API で列挙 | — | — |
| **レスポンス形式** | JSON（`code` 封筒） | SSE（消費者向け）/ Bing 形式 JSON（開放 API） | なし |
| **ドキュメント** | [anysearch/](anysearch/README.md) | [bocha/](bocha/README.md) | [qingsearch/](qingsearch/README.md) |

¹ Baidu の Web 結果ページは**実ブラウザ**では 200 で正常な結果を返し、curl では CAPTCHA へ 302 されます。同一 IP・同一 URL で、違うのはクライアントだけです。

匿名で安定して構造化データが取れるのは、画像（Bing、360、AnySearch）、サジェスト（Baidu、360、Bilibili、Douyin、Yuanbao）、ランキング（Bilibili 10、Douyin 49、Shenma トレンド）、動画（Bilibili）、**Web 検索（Shenma ライト版 5 ページ、Yuanbao 6 ページ、AnySearch 10 件＝英語クエリのみ）**、**本文抽出（AnySearch `/v1/extract`）**、**AI 検索（Metaso SSE、Yuanbao SSR）**、そして**教材カタログとダウンロード直リンク（SmartEdu）**です。Baidu / 360 / Sogou の Web 結果ページは依然として CAPTCHA の向こう側にあり、Bocha は両面とも 401 を返します。

---

## 5 つの明確な結論

**1. 画像ページングを「フラグメント単位のエンドポイント」にしているのは Bing だけで、外部クライアントから再現できるのも Bing だけです。**
`/images/async` はそのまま埋め込める HTML 断片を返し、`first` は 1 始まりの開始番号です。セッション Cookie を付ければ `first=1 / 36 / 71` で重複しない 3 バッチが得られ、ページ上の 1/36/71 件目と正確に一致します。`imgbf`、`dgState`、`IG`、`SFX` などはすべて削除できます。

**2. 「200 に見える」レスポンスには、6 種類のまったく異なる拒否が混ざっています。**

| 形 | 出現箇所 | 判定 |
|---|---|---|
| `302` → CAPTCHA | Baidu `/s`、360 `/s` | `Location` に `wappass` / `qcaptcha` |
| `302` → antispider | Sogou `/web` | `Location` に `/antispider/`、`antip=` 付き |
| `200` + `antiFlag:1` | Baidu `acjson` | `body["antiFlag"] == 1` |
| `200` + `info:"forbid"` | Sogou `napi` | `body["status"] == 1`、`data` は `null` |
| `200` + punish シェル | Shenma `/s?q=` | 1 KB のリダイレクトページ、`qrcode` に `cloud_ip_bl` |
| `200` + SSE `code:429` | Metaso `/api/search/chat` | **HTTP 200**、ストリーム内に `{"code":429,"type":"error"}` |

`status == 200` だけを見るクライアントは、これらすべてを成功と誤認します。

**3. 同じサイト内で、遮断する側としない側は別バックエンドであることが多い。**
Shenma の `GET /s?q=` はクラウド IP 帯で WAF にブロックされます（`cloud_ip_bl`）が、同一ホストの `GET /s/lite?q=` は WAF を通らず 500 KB の結果ページを返します。Metaso の Web 側は匿名で使えるのに、公式 `/api/v1/search` はキーを要求します。**「エンドポイントがない」と結論する前に、同じサイトの他のパスを一通り列挙してください。**

**4. これらのエンドポイントにバージョンも SLA もありません。**
リスク判定は出口 IP、クライアント指紋、時間帯で変わります。今日通ったものが明日 302 になることもあります。本リポジトリの数値にはすべて日付と環境が付いています。自分の環境で再測定してから信用してください。

**5. 「匿名で使える」はエンドポイントではなくコーパスの性質です。「使えない」も同じです。**

今回加わった 3 社は、「単純に使える／使えない」ではない 3 通りの状態を示しました。

- **AnySearch** はどの呼び出しもキー不要ですが、答えはクエリの言語で変わります。`quantum computing` は IBM、Wikipedia、NIST を返し、`量子计算` は中国語の裁判文書を返します。しかも `zone: cn` と `zone: intl` に差はありません。エンドポイントは正常で、匿名枠で得られる中国語コーパスの側に問題があります。
- **Bocha** は 2 つの面があり、どちらも同じ線で拒否します。消費者向けサイトは `401 Invalid token`、開放 API は `401 Invalid API KEY` です。列挙できる未認証パスはありません。
- **QingSearch** は TCP ハンドシェイクすら完了しませんでした。観測できないものは記録していません。

したがって結論には、ステータスコードだけでなくコーパスと視点を添える必要があります。「匿名：可」とだけ書いて「どのクエリに対して」を書かないのは、`status == 200` だけで成功と判断するのと同じ誤りです。


---

## スキル：1 回の呼び出しで 1 つの JSON

[skill/aggregate-search/](skill/aggregate-search/) はこのうち 11 サービスのエンドポイントを集約検索スキルとしてまとめたものです。一般的な検索ラッパーとの違いは「検索できるか」ではなく、**失敗をどう扱い、結果をどう正規化するか**にあります。

| 観点 | 一般的な検索ラッパー | 本スキル |
|---|---|---|
| 認証 | API キーが必要（Serper / Tavily / Bing API）、従量課金 | 11 すべて Web 側の匿名エンドポイント、**キーもアカウントも費用も不要**（Bocha は任意のキー付きエンジンとして接続） |
| 範囲 | 通常 1 エンジン | 11 エンジン / 6 モダリティ、1 回の呼び出しで並行取得 |
| 失敗 | 1 ソースの失敗で全体失敗、または空配列 | **fail-soft**：エラーは `engines[].error` に入り、他のエンジンの結果はそのまま返る |
| 構造 | ソースごとにフィールドが異なり下流で分岐 | **統一スキーマ**、`rank / score / engine / engines / type` は常に存在 |
| 重複排除 | 配列を連結するだけのことが多い | URL 正規化（utm/spm/末尾スラッシュ/アンカーの除去）+ **RRF 融合**で複数エンジン一致が浮上 |
| 異種ソース | JSON のみ、HTML は利用者任せ | Shenma の SSR HTML はアダプタ内で同一 JSON に変換、`<em>` ハイライト除去・広告カード除外済み |
| 動画 | タイトルとリンクのみ | カバー / 概要 / 長さ / 再生数はメイン結果に含み、**直リンクと字幕は 2 段目のスクリプトで取得**し JSON を肥大化させない |
| AI 検索 | テキスト 1 塊 | Metaso は `answer + thinking + citations[]`、引用 30 フィールドに `refer_id`（本文の脚注に対応） |
| 依存 | requests + bs4 + lxml | **標準ライブラリのみ**、Python 3.9+ で動作 |
| デバッグ | traceback 1 行 | `--fresh` で各エンジンの生結果、`--debug` でスタックトレース、`engines[]` が各エンジンの所要時間とエラーを報告 |

```bash
python3 scripts/search.py "量子コンピュータ"                    # Web：shenma + bing
python3 scripts/search.py "猫" --kind image --limit 40          # 画像：bing + 360
python3 scripts/search.py "量子コンピュータ" --kind bundle       # web + image + video + hot
```

詳細は [SKILL.md](skill/aggregate-search/SKILL.md) を参照してください。

## AI 向け

モデルとエージェント向けの機械可読な成果物が 2 つあります。

| ファイル | 用途 |
|---|---|
| [`api.json`](api.json) | 12 エンジン / 42 エンドポイントの構造化一覧：`available`、パラメータ、フィールド型、ページング方式、落とし穴。そのままツールカタログとして読めます |
| [`llms.txt`](llms.txt) | プレーンテキスト索引。50 行以内で「何が使える／使えない／どこでフィールドが嘘をつく」を説明 |

オンライン：

- https://silverbullet-liang.github.io/search-engine-endpoints/api.json
- https://silverbullet-liang.github.io/search-engine-endpoints/llms.txt

サイトには [AI 向けページ](https://silverbullet-liang.github.io/search-engine-endpoints/#/ai-usage)もあり、system prompt にそのまま貼れる呼び出し手順を載せています。

## エンジン一覧

### [bing/](bing/README.md) · Bing

最も充実しています。中心は [image.md](bing/image.md)（ページング契約とパラメータ削除実験）と [session.md](bing/session.md)（同一 URL で 2 種類のレスポンスを見分ける判定）。

- Microsoft は 2025-08-11 に Bing Search API を廃止しました（[公式告知](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)）。そのためエンドポイントはブラウザの挙動から逆算するしかありません。
- `first` の意味が実証されている唯一のページングエンドポイントであり、完全なフィールド辞書がある唯一のものでもあります（[fields.md](bing/fields.md)）。

### [baidu/](baidu/README.md) · Baidu

`/s`（Web）、`/search/acjson`（画像）、`sugrec` + `su`（サジェスト）。
見どころ：`acjson` の全パラメータは実際のブラウザリクエストから写したもの、`gsm` と `pn` の 16 進対応は検証可能、`antiFlag` は最も誤認しやすい拒否形態です。

### [360/](360/README.md) · 360 Search

`/s`（Web、CAPTCHA）、`image.so.com/j`（画像、利用可）、`sug.so.360.cn/suggest`（サジェスト、利用可）。
見どころ：`list` は**累積集合**でページ単位の差分ではなく、`pn` はページ番号ではありません。`rn` は無視されます。多くのフィールドは文字列化された真偽値（`"False"`）です。

### [sogou/](sogou/README.md) · Sogou

3 つのエンドポイントはすべて遮断され、ドキュメントの主眼は「拒否形態の識別」です。
見どころ：`/napi` は 200 + 正しい JSON + `{"status":1,"info":"forbid","data":null}` を返します。最も整った形で、最も成功と誤認しやすいレスポンスです。

### [bilibili/](bilibili/README.md) · Bilibili

動画検索、サジェスト、トレンドの 3 エンドポイントで、すべて匿名で利用できます。
見どころ：`search/type` と `main/suggest` / `main/hotword` はログイン不要、動画検索は `buvid3` を一度取る必要あり、`page_size` は最大 50、`order=pubdate|click` は実測で有効。3 つのフィールド罠（`ketang` の混入、`<em>` ハイライト、`duration` が「分:秒」で秒が 0 埋めされない）はドキュメント参照。

### [douyin/](douyin/README.md) · Douyin

サジェストとトレンドは署名なしで利用可、コンテンツ検索は `2483`「先にログインしてください」を返します。
見どころ：`word_list` は実測 **49 件**（ちょうど 50 ではない）、`position` は 1 始まり、`hot_value` は整数のヒート値。

### [shenma/](shenma/README.md) · Shenma

**ライト版検索 `GET /s/lite?q=&page=1..5` は匿名で利用可**、Cookie も署名も不要。同一サイトの通常 `/s?q=` は `cloud_ip_bl` で拒否されます。JSON ゲートウェイ `api.m.sm.cn/rest` もあり、`method=sc.news_top_list` でトレンドを取得できます。
見どころ：`page` が唯一有効なページングパラメータ（`pn`/`start`/`p` は静かに無効）、5 ページ上限、`cpc-card` の広告カードが結果に混ざるので除外必須、トレンドのレスポンス最上位は配列ではなく dict `{"0":{…}}`。

### [metaso/](metaso/README.md) · Metaso AI

**Web 側の匿名エンドポイントがキーなしで利用可**：`POST /api/search/chat` は SSE（推論 + 本文）、`POST /api/search-result` は 30 フィールドの引用、`GET /api/knowledge/detail/<id>` は全文を返します。
唯一の関門は `Cookie: tid=<任意の UUID>`（自分で生成可）。匿名は IP 単位のレート制限があり、超過時も HTTP は 200 のまま、ストリーム内に `code:429` が来ます。公式 `/api/v1/search` はキー必須で、これとは別物です。

### [yuanbao/](yuanbao/README.md) · Yuanbao Search

`GET /isearch?query=&quick=1` は純粋な SSR で、データは DOM ではなく Next.js の **RSC flight** ストリーム（`self.__next_f.push([1,"…"])`）に隠れています。サジェストは `sor.html5.qq.com/api/getsug` の JSONP + **GBK**。
見どころ：AI 回答は疑問文形式のクエリでのみ生成、`T<hex_len>` の長さは 16 進のバイト数、ヒット語は私用領域文字 U+E40A/U+E40B で囲まれる、実際のページングは約 6 ページまで。

### [smartedu/](smartedu/README.md) · SmartEdu（国家小中高教材）

**キーワード検索 API はありません。** プラットフォームは全教材のカタログを静的公開ファイルとして配信し、絞り込みはブラウザ側で行います。`version/data_version.json` が 4 つのシャード（3565 冊、各約 10 MB）を指し、項目詳細は `ndrv2/resources/tch_material/details/{id}.json`、ダウンロード URL は `r{n}-ndr-private`（匿名では 401）—— **`-private` を外せば同じパスが公開**になります。
見どころ：カタログの `ti_items` は常に空、`global_title` は i18n 辞書で `global_keywords` は JSON 文字列、URL に中国語が含まれるため百分号エンコード必須、`folder` 項目はディレクトリ前方一致で直接 GET すると 403。

### [anysearch/](anysearch/README.md) · AnySearch

4 つのエンドポイントがすべて匿名です。`POST /v1/search`、`POST /v1/extract`、`GET /v1/sub-domains`、`POST /v1/auth/email/register`。キーは上限を上げるだけです。
見どころ：コーパスは `zone` ではなく**クエリの言語**に従います（`quantum computing` → IBM/Wikipedia/NIST、`量子计算` → 裁判文書）。`max_results` は 10 を超えると黙って切り詰められます。業務エラーはすべて HTTP 200 + `code:-1` で、4xx を使うのは `/v1/extract` の失敗だけです。16 の垂直ドメインがあり、タグは API で列挙できます。`resource.image` の `content` は画像の直リンクです。

### [bocha/](bocha/README.md) · Bocha AI Search

**匿名経路はありません。** 消費者向けサイト `POST /api/v1/question/msearch?rid=` → `401 Invalid token`、開放 API `POST https://api.bochaai.com/v1/web-search` → `401 Invalid API KEY`。
見どころ：消費者向けサイトの SSE は `card_type` で分派されます（`search_question` / `search_tags` / `search_sources` / `search_images` / `search_videos` / `search_answer` / `search_follow` / `search_error`）。これは bundle から静的に読み取りました。開放 API の封筒は Bing の `SearchResponse`（`webPages.value[]`、`totalEstimatedMatches`）に揃えてあり、既存の Bing パーサがほぼそのまま使えます。`/v1/rerank` は**キーより先に `model` を検証**します。

### [qingsearch/](qingsearch/README.md) · QingSearch

**ホスト到達不可。** `207.56.162.56`（AS54801 Zillion Network、香港）で TCP 80/443/8080/8443/3000 がすべてタイムアウトし、TLS alert もなく、ヘッドレス Chrome は空のドキュメントを返し、第三者のサーバー側フェッチャーも失敗します。
見どころ：否定結果を探査表ごと記録し、到達できる人向けのチェックリストを添えています。**インターフェースは意図的に 1 つも記録していません。** 証明書の透明性ログには 58 枚の証明書が 11 のサブドメイン（app / apps / api / fanyi / image / movie / news / video / emoji）を覆っていることが示されています。


---

## クイックスタート（オフライン、ネットワーク不要）

リポジトリにはサニタイズ済みサンプルとパーサが同梱されており、解析ロジックを検証できます。

```bash
python3 examples/parse_images.py samples/async-fragment.html --limit 3
python3 test/test_parse.py
```

`parse_images.py` がやることは 2 つだけ：**1 回**リクエストを送る（または送らない）、そして解析する。ページングループも並行処理も Cookie 生成も指紋偽装もありません。

実際のレスポンスが必要な場合は、各ドキュメントに従って手動で 1 回ずつリクエストし、自分で責任を持てる範囲のペースに抑えてください —— 詳細は [NOTICE.md](NOTICE.md)。

---

## リポジトリ構成

```
.
├── index.html      オンラインドキュメントサイト（単一ファイル、依存ゼロ、GitHub Pages）
├── bing/           Bing：7 本（web / image / suggest / related-queries / fields / session / method）
├── baidu/          Baidu：README + web / image / suggest
├── 360/            360：README + web / image / suggest
├── sogou/          Sogou：README + web / image / suggest
├── bilibili/       Bilibili：README（search / suggest / hotword）
├── douyin/         Douyin：README（suggest / hot list）
├── shenma/         Shenma：README（lite search / trending）
├── metaso/         Metaso AI：README（chat SSE / citations / knowledge）
├── yuanbao/        Yuanbao：README（isearch SSR / suggest）
├── smartedu/       SmartEdu：README + scripts/smartedu.py（カタログ検索 / 直リンク抽出）
├── anysearch/      AnySearch：README（検索 / 本文抽出 / 垂直タグ / 登録）
├── bocha/          Bocha AI：README（消費者向け SSE / 開放 API、いずれもキー必須）
├── qingsearch/     QingSearch：README（到達不可、否定結果 + 探査表）
├── skill/          集約検索スキル（aggregate-search：search.py / bili_detail.py / engines.py / normalize.py / yuanbao.py / anysearch.py）
├── tools/          build_site.py（4 言語 README から index.html を再生成）
├── api.json        機械可読エンドポイント一覧（12 エンジン / 42 エンドポイント）
├── llms.txt        LLM 索引
├── examples/       parse_images.py（依存ゼロパーサ）
├── samples/        サニタイズ済み断片サンプル
├── test/           オフライン自己チェック
├── NOTICE.md       各サイトの robots 原文と著作権表示
└── README.md       本ファイル
```

各エンジンのドキュメントは同じ構成です：**リクエスト → ヘッダー → 例 → レスポンス → フィールド → 制限 / 落とし穴**。

各ドキュメントは 4 言語で用意しています：`README.md`（英語）、`README.zh-CN.md`、`README.zh-TW.md`、`README.ja.md`。

---

## 実測環境

| 項目 | 値 |
|---|---|
| 期間 | 2026-10-25 〜 2026-11-13 |
| 出口 | 中国本土 |
| クライアント | curl 8.14.1 + Chrome for Testing 156 headless |
| セッション | すべて匿名（未ログイン、キーなし） |
| 再現性 | 各数値にトリガ条件と失敗形態を注記 |
