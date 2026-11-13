# 百度検索（baidu.com）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

> **結論**：4 つのエンドポイント（endpoint）のうち、使えるのはサジェストのみです。`sugrec` は純 JSON（UTF-8）を返し、`su` は JSONP（GBK、コールバックラップの除去と GBK デコードが必要）を返します。Web 検索結果ページ `/s` は curl に対して `wappass` の画像認証（image captcha）へ 302 し（同一 URL は実際のブラウザーでは 200）、画像エンドポイント `search/acjson` は curl に対して 200 + 拒否 JSON `{"antiFlag":1,"message":"Forbid spider access"}` を返します。リスク制御（risk control）の判定対象は IP ではなくクライアント環境です。本文の内容はすべて 2026-10-25 の実測に基づきます。

## エンドポイント一覧（2026-10-25 実測）

| エンドポイント | プロトコル | curl | 実ブラウザー |
|---|---|---|---|
| `GET https://www.baidu.com/s?wd=` | HTML | **302 → 認証コード** | **200 で通常結果** |
| `GET https://image.baidu.com/search/acjson` | JSON | **200 だが拒否** | ボディ未取得¹ |
| `GET https://www.baidu.com/sugrec?prod=pc&wd=` | JSON | **200 で使用可** | 使用可 |
| `GET https://suggestion.baidu.com/su?wd=&cb=` | JSONP（GBK） | **200 で使用可** | 使用可 |

¹ このエンドポイントは headless ブラウザーではボディが空（`len=0`）になります。初回画面の画像はサーバーサイドレンダリング（server-side rendering）で HTML に埋め込まれ、エンドポイントはページ送り（pagination）にだけ使われます。本リポジトリは通常レスポンスの取得回避方法は記載しません。

百度は本リポジトリの 3 社の中で唯一「Web 検索結果ページが実ブラウザーで動く」エンジンです。リスク制御の判定対象はクライアント環境（TLS / HTTP2 フィンガープリント、ブラウザーの挙動特徴）であり、IP ではありません。同一マシン・同一出口 IP・クライアントだけ変更という条件でも結果が変わります。

## エンドポイント 1：Web 検索 `/s`

### リクエスト

```http
GET https://www.baidu.com/s?wd=<query>&ie=utf-8
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `wd` | 必須 | クエリ語、URL エンコード |
| `ie` | 任意 | 入力エンコーディング、`utf-8` または `gbk` |
| `rn` | 任意 | 1 ページあたりの件数。**未検証**：この環境では結果ページを取得できず、意味を確認できていません |
| `pn` | 任意 | 開始オフセット。**未検証**、理由は同上 |
| `tn` | 任意 | 結果ページのテンプレート（例：`baiduhome_pg`、`index`）。未検証 |
| `rsv_spt` / `f` / `rsv_pq` | 任意 | 内部マーカー、影響は観測されず |

`rn` / `pn` のようなページング用パラメーターには実測に基づく結論がありません。通常の結果ページが取得できないなら書かない——これが本リポジトリの規則です。

### リクエスト例

curl：

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://www.baidu.com/s?wd=test'
```

python：

```python
import requests

resp = requests.get(
    "https://www.baidu.com/s",
    params={"wd": "test"},
    allow_redirects=False,  # リダイレクトを追わない。まず 302 かどうかを見る
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
if resp.status_code == 302 and "wappass.baidu.com" in resp.headers.get("Location", ""):
    print("blocked: captcha redirect")  # 外部 HTTP クライアントでの通常挙動
```

### レスポンス例（実データ抜粋）

外部 HTTP クライアントは **302** を受け取ります（結果ページではありません）。

```http
HTTP/1.1 302 Found
Location: https://wappass.baidu.com/static/captcha/tuxing_v2.html?&logid=8955532809027633370
          &ak=c27bbc89afca0463650ac9bde68ebe06
          &backurl=https%3A%2F%2Fwww.baidu.com%2Fs%3Fwd%3Dtest
          &ext=x9G9QDmMXq%2FNo87gjGO0P3dtEn33CQi4lxdPt6U…
          &signature=2d587565ad3cdea241df38605aec4664
          &timestamp=1792895283
Content-Type: text/html; charset=utf-8
```

ボディは 416 バイトです。

```html
<a href="https://wappass.baidu.com/static/captcha/tuxing_v2.html?&amp;logid=…">Found</a>.
```

`tuxing_v2` は画像認証のページです。

同一 URL を実ブラウザーで開いた場合：

```
location.href      https://www.baidu.com/s?wd=test
document.title     test_百度搜索
body.scrollHeight  3232
body.innerText     "百度一下 百度首页设置登录 网页 图片 资讯 视频 笔记 地图 贴吧 文库 更多 搜索工具 相关搜索 test的用法和搭配 …"
```

**結論：同一 URL で、curl は 302 で認証コードへ、ブラウザーは 200 で通常結果を返します。**

### フィールド一覧

`Location` のパラメーターの意味（字義からの推測、未検証）：

| フィールド | 説明 |
|---|---|
| `logid` | リクエストログ ID |
| `ak` | アプリケーション識別子（固定値） |
| `backurl` | 認証後の戻り先 |
| `ext` | 暗号化コンテキスト |
| `signature` | 署名 |
| `timestamp` | 秒単位のタイムスタンプ |

### 落とし穴

1. **302 の `Location` は毎回異なります**（`logid`、`ext`、`signature`、`timestamp` が変化）。再利用はできません。
2. ページは JS がないと完全に描画されません（ブラウザーでは `scrollHeight` 3232、非同期モジュールを含む）。HTML のパースだけでは、レスポンスが得られても不完全です。
3. 百度の検索結果を安定して取得する正当な方法は公式 API（百度智能雲千帆 / 検索オープンプラットフォーム）であり、このエンドポイントではありません。
4. 本書は「curl をブラウザーに見せる」いかなる手法も提供しません。

## エンドポイント 2：画像検索（JSON）`search/acjson`

### リクエスト

```http
GET https://image.baidu.com/search/acjson?tn=resultjson_com&word=<query>&pn=<offset>&rn=30&gsm=<hex>
```

### リクエストヘッダー

ブラウザー内で観測されたリクエストヘッダー：

```http
User-Agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/156.0.8078.47 Safari/537.36
Referer: https://image.baidu.com/search/index?tn=baiduimage&word=%E7%8C%AB
Accept: application/json, text/plain, */*
```

レスポンスヘッダー（注目すべき 2 行）：

```http
HTTP/1.1 200 OK
Content-Type: application/json
Access-Control-Allow-Origin: https://image.baidu.com
Access-Control-Allow-Credentials: true
Bdqid: 7cc748a2122f5c47
Lid: 7cc748a2122f5c47
```

`Access-Control-Allow-Origin` は `https://image.baidu.com` に固定されているため、**クロスオリジンのページからはこのエンドポイントを直接読めません**（CORS で遮断）。同一オリジンのページ内からのみ呼び出せます。

### パラメーター

| パラメーター | 必須 | 実測挙動 |
|---|---|---|
| `tn` | 必須 | 固定値 `resultjson_com`。JSON 応答を返す指定 |
| `word` | 必須 | クエリ語、URL エンコード |
| `pn` | 必須 | 開始オフセット。ブラウザー実測では `pn=30` と `pn=60` のリクエストのみ観測（初回画面はサーバーサイドレンダリングで、エンドポイントを呼ばない） |
| `rn` | 任意 | 1 ページあたりの件数。実測で固定 `30` |
| `gsm` | 任意 | ページングマーカー、**実測で `pn` の 16 進表記と一致**：`pn=30 → 1e`、`pn=60 → 3c`。2 例が一致しただけで、他の値は未確認 |
| `ie` | 任意 | エンコーディング、`utf-8` |
| `fp` | 任意 | 固定 `result` |
| `fr` | 任意 | 空文字 |
| `ala` | 任意 | `0` |
| `applid` | 任意 | 19 桁のセッション単位アプリケーション ID。ページが生成（セッションごとに異なる） |
| `nojc` | 任意 | `0` |
| `newReq` | 任意 | `1` |
| `ipn` / `ct` / `queryWord` | 任意 | 旧パラメーター。`rn=30` のシナリオでは省略可（実測では拒否レスポンスのまま。通常シナリオは未検証） |

ブラウザーが出力した完全な URL（観測値。`applid` は毎回異なる）：

```
https://image.baidu.com/search/acjson
  ?tn=resultjson_com&word=%E7%8C%AB&ie=utf-8&fp=result&fr=&ala=0
  &applid=8964688226984249294
  &pn=30&rn=30&nojc=0&gsm=1e&newReq=1
```

### リクエスト例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.baidu.com/' \
  'https://image.baidu.com/search/acjson?tn=resultjson_com&word=%E7%8C%AB&pn=30&rn=30&gsm=1e'
```

python：

```python
import requests

resp = requests.get(
    "https://image.baidu.com/search/acjson",
    params={"tn": "resultjson_com", "word": "猫", "pn": 30, "rn": 30, "gsm": "1e"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://image.baidu.com/",
    },
)
data = resp.json()  # HTTP 200 でも中身は拒否かもしれない
if data.get("antiFlag") == 1:
    # antiFlag=1 は失敗として扱うこと：{"antiFlag":1,"message":"Forbid spider access",...}
    raise RuntimeError(data.get("message"))
```

### レスポンス例（実データ抜粋）

外部クライアント（curl）は **HTTP 200 + 拒否 JSON**（83 バイト）を取得します。

```json
{"antiFlag":1,"message":"Forbid spider access","bfe_log_id":"10155720265341393354"}
```

headless ブラウザー（`HeadlessChrome/156` の UA）では、同一リクエストが **200 かつボディが空**（`len=0`）になります。

どちらの挙動も拒否であり、「パラメーターが間違っている」ことではありません。ブラウザー UA に変更しても、`applid` を補っても、`gsm` を変えても通常結果にはなりません。通常結果が出るのは承認された実ブラウザーセッションのみであり、その取得方法は本リポジトリでは記録しません。

### フィールド一覧

| フィールド | 説明 |
|---|---|
| `antiFlag` | `1` = アンチスパイター判定に該当。**これが最重要の判定基準**：HTTP 200 でも中身は結果ではない |
| `message` | `Forbid spider access`。サーバーが明示的に拒否 |
| `bfe_log_id` | リクエスト追跡 ID。問題報告時に提示できる |

### 落とし穴

1. **初回画面はこのエンドポイントを使いません。** ブラウザーが `/search/index?tn=baiduimage&word=` を開くと、初回画面の画像はサーバーサイドレンダリングで HTML に埋め込まれます。エンドポイントは `pn=30` から使われます。「エンドポイント」と「ページ構造」は別のデータソースです。
2. **`antiFlag` は失敗として扱わなければなりません。** `status == 200` しか見ないクライアントは拒否を成功と誤認します。
3. `gsm` と `pn` の 16 進対応は検証可能な規則です（2 サンプル：`30 → 1e`、`60 → 3c`）が、網羅的な検証はしていません。異常に大きいオフセットの生成に流用しないでください。
4. CORS は同一オリジンに固定されており、クロスオリジンのページからは取得できません（サーバー側の正常な設定であり、バグではありません）。
5. 未検証：`rn` の上限、`pn` の上限、`gsm` 欠落時の挙動、サイズ／色の絞り込みパラメーターの有無。この環境では通常レスポンスを取得できなかったため、どれも記載しません。

## エンドポイント 3：サジェスト `sugrec`（JSON）

### リクエスト

```http
GET https://www.baidu.com/sugrec?prod=pc&wd=<typed>&ie=utf-8
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `prod` | 必須 | 固定 `pc`（PC 版） |
| `wd` | 必須 | 入力済みテキスト |
| `ie` | 任意 | エンコーディング、`utf-8` |

### リクエスト例

curl：

```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://www.baidu.com/sugrec?prod=pc&wd=cat'
```

python：

```python
import requests

resp = requests.get(
    "https://www.baidu.com/sugrec",
    params={"prod": "pc", "wd": "cat"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
sugs = [item["q"] for item in resp.json().get("g", [])]  # 10 件の候補テキスト
```

### レスポンス例（実データ抜粋）

`Content-Type: text/plain; charset=UTF-8`、1385 バイト：

```json
{
  "q": "cat",
  "p": false,
  "g": [
    { "type": "sug", "sa": "s_1", "q": "catch",      "no_ai_sug": false },
    { "type": "sug", "sa": "s_2", "q": "catia软件",   "no_ai_sug": false },
    { "type": "sug", "sa": "s_3", "q": "cat怎么读音", "no_ai_sug": false },
    { "type": "sug", "sa": "s_4", "q": "cat中文翻译", "no_ai_sug": false }
    …合計 10 件
  ],
  "slid": "…",
  "queryid": "…"
}
```

### フィールド一覧

| フィールド | 説明 |
|---|---|
| `q` | 入力のエコー |
| `p` | ブール値。意味は未検証（サンプルでは常に `false`） |
| `g` | 候補の配列。固定 10 件 |
| `g[].q` | 候補テキスト |
| `g[].type` | サンプルでは常に `sug` |
| `g[].sa` | 計測用マーカー `s_1`…`s_10`。業務上の意味はない |
| `g[].no_ai_sug` | ブール値。AI 候補を抑制するかどうか。サンプルでは常に `false` |
| `slid` / `queryid` | セッション / クエリ ID |

利点：純 JSON、UTF-8、フィールドが整齐。欠点：候補テキストに**ハイライト（highlight）が付かない**ため、どの文字が一致したのか分かりません。

### 落とし穴

1. 常に 10 件で、`count` パラメーターはありません（他パラメーターで件数を変更できるかは未検証）。
2. 候補テキストにハイライトマーカーはありません。マッチ位置が要る場合、どちらのサジェストエンドポイントでも取得できません。
3. 空入力時の挙動は未テストです。未検証の結論は書きません。

## エンドポイント 4：サジェスト `su`（JSONP / GBK）

### リクエスト

```http
GET https://suggestion.baidu.com/su?wd=<typed>&cb=<callback>
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.baidu.com/
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `wd` | 必須 | 入力済みテキスト |
| `cb` | 任意 | コールバック関数名（省略時の既定値は未検証） |

### リクエスト例

curl：

```bash
curl -sS -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.baidu.com/' \
  'https://suggestion.baidu.com/su?wd=cat&cb=cb' | iconv -f gbk -t utf-8
```

python：

```python
import json, re, requests

resp = requests.get(
    "https://suggestion.baidu.com/su",
    params={"wd": "cat", "cb": "cb"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.baidu.com/",
    },
)
text = resp.content.decode("gbk")                        # UTF-8 ではなく GBK でデコードする（さもないと文字化け）
inner = re.match(r"^cb\((.*)\);$", text, re.S).group(1)  # cb( と ); を取り除く
inner = re.sub(r"([{,])(\w+):", r'\1"\2":', inner)       # 裸のキーにクォートを補う
sugs = json.loads(inner)["s"]                            # ここまででようやく正当な JSON。10 件
```

### レスポンス例（実データ抜粋）

`Content-Type: text/javascript; charset=gbk`、160 バイト：

```javascript
cb({q:"cat",p:false,s:["catch","cat中文翻译","catia软件","cat怎么读音","category","catch up","cater","catalog","catalogue","cathy"]});
```

### フィールド一覧

| フィールド | 説明 |
|---|---|
| `cb(...)` | コールバック名はリクエストの `cb` パラメーターと一致（省略時の既定値は未検証） |
| `q` | 入力のエコー |
| `p` | ブール値。サンプルでは常に `false` |
| `s` | 候補文字列の配列。10 件 |

### 落とし穴

1. **これは正当な JSON ではありません。** キーにクォートが無く、外側は関数呼び出しです。解析前に 3 つ必要です。`<cb>(` と `);` を取り除く、裸のキーにクォートを補う（または `json5` / 正規表現で抽出する）、内容を **GBK** でデコードする（UTF-8 だと中国語がすべて文字化けします）。
2. 固定 10 件で、`count` パラメーターはありません。
3. `suggestion.baidu.com/robots.txt` は **302** を返し、`http://www.baidu.com/search/error.html` へ転送します。このサブドメインに独立したルールファイルはなく、親ドメインの制約が適用されます。

## コンプライアンス（robots.txt）

`https://www.baidu.com/robots.txt` は 165 行、16 個の `User-agent` セクションで、末尾はワイルドカード部分です。

```
User-agent: *
Disallow: /
```

`https://image.baidu.com/robots.txt` は 50 行、15 個の `User-agent` セクションです。名前付きクローラーには `Allow: /` が与えられている点に注意してください。

```
User-agent: Baiduspider
Allow: /
Disallow: /pcdutu
…

User-agent: *
Disallow: /
```

確認すべき点が 2 つあります。

1. **名前付き**の検索エンジンクローラーには実質サイト全体が許可されています。
2. **ワイルドカードエージェント**（つまり名乗っていないあらゆるクライアント）には `Disallow: /` が適用され、サイト全体が禁止です。

したがって「百度はクロールを許可している」という記述は、承認されたクローラーに限って成立します。サードパーティのプログラムはワイルドカードに該当し、`Disallow: /` の範囲内にあります。

## 免責事項

- 百度 / 北京百度网讯科技とは一切関係がなく、授权・承認も受けていません。
- 収集ツール、`wappass` / `antiFlag` の検証を回避する方法、指紋や IP の偽装方法は提供しません。
- エンドポイントにバージョン番号も SLA もありません。数値には実測日が付っており、環境が違えば結論も異なる可能性があります（特にリスク制御に関する結論）。
- 全体の境界はリポジトリルートの [NOTICE.md](../NOTICE.md) を参照してください。
