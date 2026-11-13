# 搜狗検索（sogou.com）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

> **結論**：3 つのエンドポイントすべてがこの環境では遮断され、しかもいずれも「成功のように見える」形で拒否されます。Web 検索結果ページ `/web` は `/antispider/?antip=web_sh2` へ 302 し、画像エンドポイント `napi/pc/searchList` は 200 + `{"status":1,"info":"forbid","data":null}`（構造が最も整っており、成功と誤認しやすい）、サジェスト `suggnew/ajajjson` は 200 + 0 バイトを返します。本稿の要点はこの 3 種類の拒否形態を見分けることです。パラメーターの誤りやパースの問題として扱わないでください。本文の内容はすべて 2026-10-25 の実測に基づきます。

## エンドポイント一覧（2026-10-25 実測）

| エンドポイント | プロトコル | 結果 |
|---|---|---|
| `GET https://www.sogou.com/web?query=` | HTML | **302 → `/antispider/`** |
| `GET https://pic.sogou.com/napi/pc/searchList` | JSON | **200 だが `info: forbid`** |
| `GET https://www.sogou.com/suggnew/ajajjson` | JSON | **200 だが 0 バイト** |

3 つの異なる拒否形態はどれも知っておく価値があります。共通点は**成功のように見える**こと（Web の 302 を除けば、残り 2 つは HTTP 200 です）。

## エンドポイント 1：Web 検索 `/web`

### リクエスト

```http
GET https://www.sogou.com/web?query=<query>&ie=utf8
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
Accept: text/html,application/xhtml+xml
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `query` | 必須 | クエリ語、URL エンコード |
| `ie` | 任意 | エンコーディング、`utf8` / `gbk` |
| `page` | 任意 | ページ番号。**未検証**：今回は結果ページを取得できませんでした |
| `_asf` / `_ast` | 任意 | 内部マーカー。未検証 |

### リクエスト例

curl：

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.sogou.com/' \
  'https://www.sogou.com/web?query=test'
```

python：

```python
import requests

resp = requests.get(
    "https://www.sogou.com/web",
    params={"query": "test"},
    allow_redirects=False,  # リダイレクトを追わない。まず Location を見る
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 302 and "/antispider/" in resp.headers.get("Location", ""):
    print("blocked: antispider redirect")  # antip=web_sh2 は作動したルール名
```

### レスポンス例（実データ抜粋）

```http
HTTP/1.1 302 Found
Location: http://www.sogou.com/antispider/?m=1&antip=web_sh2&from=%2Fweb%3Fquery%3Dtest&suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696
Content-Type: text/html; charset=utf-8
```

ボディは 295 バイトです。

```html
Redirecting to <a href="http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696">http://www.sogou.com/antispider/?m=1&amp;antip=web_sh2&amp;from=%2Fweb%3Fquery%3Dtest&amp;suuid=1fc84ebf-3ff3-4c9b-b0a2-5116fd559696</a>.
```

### フィールド一覧

`Location` のパラメーター：

| パラメーター | 説明 |
|---|---|
| `m` | `1`。遷移マーカー |
| `antip` | 作動したルール名。今回は `web_sh2` |
| `from` | 元のリクエストパス（URL エンコード） |
| `suuid` | 検証セッションの UUID。リクエストごとに異なる |

ランディングページ（`/antispider/`）：実ブラウザーで同一 URL にアクセスしてもここに到達し、ページ内容は次のとおりです。

```
返回首页>>  IP：223.74.76.56  访问时间：2026.10.25 10:26:11  SourceVerifyCode：2998e5a7284c
```

`SourceVerifyCode` と遷移パラメーターの `suuid` は同じセッション識別子の仕組みです（値が異なるのは 2 回のリクエストがあったため）。

注意：今回のブラウザー出口 IP（`223.74.76.56`）は curl の出口（`49.235.105.51`）と異なります。サンドボックスには複数の出口があり、どれが使われるかは環境に依存します。これは同一天に異なるツールで遮断結果が一貫しなかった理由です。

### 落とし穴

1. **判定対象は IP + クライアント環境**であり、どちらかが条件を満たさなければ `antispider` へ遷移します。
2. 今回は curl と実ブラウザーの**双方が遮断**されたため、本リポジトリには搜狗の Web 検索結果ページの HTML 構造の記録がありません。取得できないなら作り置きはしません。
3. `/antispider/` ページ自体はアクセス可能（200）ですが、遮断の案内のみであり、結果は含みません。
4. `page` パラメーターは未検証です。通常の結果ページが取得できないため、その意味と上限は確認できません。

## エンドポイント 2：画像検索（JSON）`napi/pc/searchList`

### リクエスト

```http
GET https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=<query>
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://pic.sogou.com/
Accept: application/json, text/plain, */*
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `query` | 必須 | クエリ語、URL エンコード |
| `mode` | 必須 | `1`（画像検索モード）。他の値は未検証 |
| `start` | 必須 | 開始オフセット、`0` から。刻みは `xml_len` と推測されるが**未検証**（通常レスポンスを取得できていない） |
| `xml_len` | 必須 | 要求件数。今回は `48` |

### リクエスト例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://pic.sogou.com/' \
  'https://pic.sogou.com/napi/pc/searchList?mode=1&start=0&xml_len=48&query=%E7%8C%AB'
```

python：

```python
import requests

resp = requests.get(
    "https://pic.sogou.com/napi/pc/searchList",
    params={"mode": 1, "start": 0, "xml_len": 48, "query": "猫"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://pic.sogou.com/",
    },
)
data = resp.json()  # HTTP 200 + 正当な JSON でも拒否の可能性がある
if data.get("status") != 0 or data.get("data") is None:
    print("forbidden:", data.get("info"))  # {"status":1,"info":"forbid","data":null}
```

### レスポンス例（実データ抜粋）

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
```

ボディは 40 バイトです。

```json
{"status":1,"info":"forbid","data":null}
```

ページ側の観測：実ブラウザー（headless）で `https://pic.sogou.com/pics?query=猫` を開いたとき、**`/napi/pc/searchList` へのリクエストは観測されませんでした**。初回画面の画像はサーバーサイドレンダリングで HTML に埋め込まれ、エンドポイントは後続の読み込みにだけ使われます。そのため本リポジトリにはこのエンドポイントの通常レスポンスのサンプルがありません。

### フィールド一覧

| フィールド | 説明 |
|---|---|
| `status` | `1` は**拒否**を表す（「成功」ではない）。通常レスポンスは `0` で `data` を持つはずだが、その通常構造は取得できておらず、推測はしない |
| `info` | `forbid`。サーバーによる明示的な拒否 |
| `data` | `null` |

### 落とし穴

1. 4 エンジンの中で誤認しやすい拒否形態です。**HTTP 200 + 正当な JSON + 整った構造**であり、真実を暴くのは `status` と `data` の 2 フィールドだけです。「200 なら `data` をパースする」ようなコードは `null` で落ちます。
2. 拒否は決定的です。UA を変える、Referer を足す、`start` を変えても結果は変わりません。パラメーターの問題として調査しないでください。
3. 通常レスポンスのフィールド構造は**未検証**です。インターネットで流传しているフィールド名（`picUrl`、`thumbUrl`、`width`、`height` など）は本書では採録も掲載もしません。実測していないものは書かないという原則です。
4. `start` の刻み方は未知で、ページングの意味も不明です。

## エンドポイント 3：サジェスト `suggnew/ajajjson`

### リクエスト

```http
GET https://www.sogou.com/suggnew/ajajjson?key=<typed>&type=web
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.sogou.com/
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `key` | 必須 | 入力済みテキスト |
| `type` | 必須 | 検索種別、`web` はウェブページ |
| `ori` | 任意 | `yes`。テストで影響は観測されなかった |

### リクエスト例

curl：

```bash
curl -sS -D - \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.sogou.com/' \
  'https://www.sogou.com/suggnew/ajajjson?key=cat&type=web'
```

python：

```python
import requests

resp = requests.get(
    "https://www.sogou.com/suggnew/ajajjson",
    params={"key": "cat", "type": "web"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.sogou.com/",
    },
)
if resp.status_code == 200 and len(resp.content) == 0:
    print("HTTP 200 but empty body")  # Content-Length: 0。ゲートウェイ層で拒否され、エラーコードもなし
```

### レスポンス例（実データ抜粋）

```http
HTTP/1.1 200 OK
Content-Type: application/octet-stream
Content-Length: 0
```

**ボディは 0 バイトです。**

これはパースの問題ではなく、サーバーが内容を返していないことです。`Content-Type` が `application/json` ではなく `application/octet-stream` である点から、ゲートウェイ層で処理され、アプリケーションロジックに到達していないことが分かります。

### フィールド一覧

記載できるフィールドはありません。この環境では搜狗のサジェストデータを取得できておらず、通常レスポンスの構造（フィールド名、ラップ形式）のサンプルがないため、掲載も推測もしません。

試行したバリエーション：

| リクエスト | 結果 |
|---|---|
| `?key=cat&type=web` | 200、0 バイト |
| `?key=cat&type=web&ori=yes` | 200、0 バイト |
| `/suggnew/web?key=cat` | 404（3407 バイトのエラーページ） |
| `/web-ajax/sugg?key=cat` | 404（同上） |
| `/sug?key=cat` | 301 |

### 落とし穴

1. 0 バイト + 200 は最も調査しづらい拒否です。エラーコードもエラーメッセージもなく、ただ空だけです。
2. `Content-Type: application/octet-stream` + `Content-Length: 0` は、リクエストがゲートウェイ層で処理され、アプリケーションロジックに到達していないことを示します。
3. 判定基準は `/web` および `/napi` と同じです（IP + クライアント環境）。この環境全体が拒否されました。
4. 将来通常レスポンスを取得できた場合は、本リポジトリの規則に従ってください。日付、環境、実サンプルを併記し、「観察」と「推測」を区別してください。

## コンプライアンス（robots.txt）

`https://www.sogou.com/robots.txt`：520 行、15 個の `User-agent` セクション（自社各製品線のクローラーおよび Googlebot / MSNBot / Baiduspider / 360spider など）。末尾は次のとおりです。

```
User-agent: *
Disallow: /
```

`https://pic.sogou.com/robots.txt`：26 行、ワイルドカード部分のみ。

```
User-agent: *
Allow: /imgcate/
Allow: /help/
Allow: /fuwu/
Allow: /cate/
Allow: /venus/
Allow: /index.html
Disallow: /pics
Disallow: /pics?
Disallow: /d
Disallow: /d?
Disallow: /websnapshot.do?
Disallow: /websearch/
Disallow: /xml?
Disallow: /pic
Disallow: /napi
Disallow: /ris
Disallow: /ipics
Disallow: /idetail
…
```

画像サイトは「ホワイトリスト式」です。許可されるのは 6 つのディレクトリだけで、それ以外はすべて禁止，而且 **`/napi` は Disallow リストに載っています**（まさにその JSON エンドポイントです）。

## 免責事項

- 搜狗 / 北京搜狗科技とは一切関係がなく、認可・承認も受けていません。
- 収集ツール、`antispider` の回避方法は提供しません。
- エンドポイントにバージョン番号も SLA もありません。リスク制御に関する結論は出口 IP に強く依存し、環境が変われば異なる可能性があります。
- 全体の境界はリポジトリルートの [NOTICE.md](../NOTICE.md) を参照してください。
