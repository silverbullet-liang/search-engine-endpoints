# 360 検索（so.com）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

> **結論**：3 つのエンドポイントのうち 2 つが使えます。画像エンドポイント `image.so.com/j` は、本リポジトリが扱う 4 エンジンの中で、構造化された画像データを直接取得できる唯一の JSON エンドポイントです（トップレベル 22 キー、結果フィールド 38 個。`pn` はページ番号ではなく「読み込み済み件数」であり、`list` は累積集合、`rn` は無視されます）。サジェスト `sug.so.360.cn/suggest` はプレーンテキストの候補を 10 件返します。Web 検索結果ページ `/s` は curl **と実ブラウザーの双方**で `qcaptcha` の認証コードへ 302 します。本文の内容はすべて 2026-10-25 の実測に基づきます。

## エンドポイント一覧（2026-10-25 実測）

| エンドポイント | プロトコル | ステータス | 説明 |
|---|---|---|---|
| `GET https://www.so.com/s?q=` | HTML | **302 → 認証コード** | ブラウザー以外のクライアントは `qcaptcha.so.com` へ誘導される |
| `GET https://image.so.com/j?q=&pn=&rn=&src=srp` | JSON | **200 で使用可** | 本リポジトリ 4 エンジン中で、構造化された画像データを直接取得できる唯一のエンドポイント |
| `GET https://sug.so.360.cn/suggest?word=` | JSON | **200 で使用可** | プレーンテキストの候補 10 件 |

## エンドポイント 1：Web 検索 `/s`

### リクエスト

```http
GET https://www.so.com/s?q=<query>
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
Accept: text/html,application/xhtml+xml
Accept-Language: zh-CN,zh;q=0.9
```

（実測で使用したリクエストヘッダー。記録用であり「推奨値」ではありません。）

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `q` | 必須 | クエリ語、URL エンコード |
| `src` | 任意 | ソースマーカー。リスク制御で遷移发生时、サーバーが `src=captcha` を書き込む |
| `pn` | 任意 | ページ番号。**未検証**：この環境では通常の結果ページを取得できず、意味を確認できていません |
| `ie` | 任意 | エンコーディング、`utf-8` |

### リクエスト例

curl：

```bash
curl -sS -D - -o /dev/null \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.so.com/' \
  'https://www.so.com/s?q=test'
```

python：

```python
import requests

resp = requests.get(
    "https://www.so.com/s",
    params={"q": "test"},
    allow_redirects=False,  # リダイレクトを追わない。まず 302 かどうかを見る
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
if resp.status_code == 302 and "qcaptcha.so.com" in resp.headers.get("Location", ""):
    print("blocked: qcaptcha redirect")  # 実ブラウザーでも同様に遮断される
```

### レスポンス例（実データ抜粋）

この環境では（curl と実ブラウザーは同じ結果）、**302** が返ります。結果ページではありません。

```http
HTTP/1.1 302 Found
Location: http://qcaptcha.so.com/?ret=https%3A%2F%2Fwww.so.com%2Fs%3Fq%3Dtest%26src%3Dcaptcha&tk=637949005982971707507298924113098
```

ボディは 0 バイトです。リダイレクトを追従した先のランディングページは `<title>` が `访问异常页面` で、本文は次のとおりです。

```
请输入验证码以便正常访问
网络或服务器异常
您的IP是：49.235.105.51
您使用的浏览器是：Mozilla/5.0 (X11; Linux x86_64) …
```

`tk` はリクエストごとに異なり、認証コードのセッション・チケットです。再利用価値はありません。

### フィールド一覧

| フィールド | 説明 |
|---|---|
| `ret` | 元のリクエスト URL（URL エンコード）。サーバー側で `src` が `captcha` に書き換え済み |
| `tk` | 認証コードのセッション・チケット。リクエストごとに異なる |

### 落とし穴

1. **これは認証コードによる遮断であり、パラメーターの誤りではありません。** パラメーターを変える、Referer を足す、UA を変える、いずれも結果は変わりません。判定対象は送信元 IP とクライアント環境であり、リクエスト内容ではありません。
2. 今回 **実ブラウザー**（curl 以外）で同一 URL にアクセスしても `qcaptcha` に落ちました。つまりこの出口 IP 全体がリスク制御状態です。ネットワーク環境が変われば結果も変わり、本記録を他環境に外挿することはできません。
3. したがって本リポジトリには 360 の Web 検索結果ページの HTML 構造の記録はありません。実際の結果ページが取得できないなら、構造を作り置きはしません。
4. 遮断ページは判定根拠（IP + ブラウザフィンガープリント）を明示しています。これを回避することは「技術的measuresの回避」に当たり、本リポジトリの対象外です。[NOTICE.md](../NOTICE.md) 第 3 節を参照してください。

## エンドポイント 2：画像検索（JSON）`image.so.com/j`

### リクエスト

```http
GET https://image.so.com/j?q=<query>&pn=<読み込み済み件数>&rn=<要求件数>&src=srp
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://image.so.com/
Accept: */*
```

レスポンスヘッダー：

```http
HTTP/2 200
Content-Type: application/javascript; charset=utf-8
```

`application/json` ではなく `application/javascript` である点に注意してください。解析時に `Content-Type` で分岐せず、そのまま `json.loads` してください。

### パラメーター

| パラメーター | 必須 | 実測挙動 |
|---|---|---|
| `q` | 必須 | クエリ語、URL エンコード |
| `pn` | 推奨 | **ページ番号ではなく「読み込み済み件数」**（「ページングの意味」参照） |
| `rn` | 推奨 | 要求件数。**実測で無視される**：`rn=30` と `rn=60` の件数差は 2 以下 |
| `src` | 任意 | ソースマーカー、`srp` は結果ページ |

### リクエスト例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://image.so.com/' \
  'https://image.so.com/j?q=%E7%8C%AB&pn=0&rn=30&src=srp' -o so.json
```

python（正しいページングと重複排除の方法を含む）：

```python
import requests

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
    "Referer": "https://image.so.com/",
}
seen, items, pn, end = set(), [], 0, False
while not end:
    resp = requests.get(
        "https://image.so.com/j",
        params={"q": "猫", "pn": pn, "rn": 30, "src": "srp"},
        headers=headers,
    )
    data = resp.json()  # Content-Type は application/javascript。JSON としてそのまま解析する
    for item in data.get("list", []):
        if item["id"] not in seen:  # 重複排除は id（32 桁の 16 進）だけを使う。配列の位置は使わない
            seen.add(item["id"])
            items.append(item)
    end = data.get("end", False)  # 終端判定は end で行う。「件数が減ったか」では見ない
    pn = len(items)               # 「次のページ」は取得済み件数の積み上げであり pn+1 ではない
```

### レスポンス例（実データ抜粋）

1 回のレスポンスは約 124 KB です。構造（フィールド名は実測値、値はサンプルドメインに置換）：

```json
{
  "total": 1216,
  "end": false,
  "sid": "8b6dcd93b079…",
  "list": [
    {
      "id": "6a26067faa1f5a64a8a6ca217d25c510",
      "title": "示例标题",
      "litetitle": "",
      "width": "2048",
      "height": "1280",
      "imgsize": "160KB",
      "imgtype": "JPEG",
      "link": "http://p0.so.qhimg.com/t047d76cf7628f4758f.jpg",
      "img": "http://p0.so.qhimg.com/t047d76cf7628f4758f.jpg",
      "thumb": "https://p5.ssl.qhimgs1.com/t047d76cf7628f4758f.jpg",
      "_thumb": "https://p5.ssl.qhimgs1.com/sdr/_240_/t047d76cf7628f4758f.jpg",
      "thumbWidth": "384",
      "thumbHeight": "240",
      "site": "p0.so.qhimg.com",
      "dspurl": "p0.so.qhimg.com",
      "http": "p5.so.qhimg.com",
      "https": "p5.ssl.qhimgs1.com",
      "imgkey": "t047d76cf7628f4758f.jpg",
      "self_key": "8ae8d5adfac6085ca144130bc20540e7.jpg",
      "key": "d2d722580f",
      "index": "0",
      "type": "0",
      "src": "60",
      "source": "copyright_text_aigc",
      "copyright_owner": "0",
      "p_cluster": "861"
    }
  ],
  "boxresult": {},
  "wordguess": [],
  "prevsn": "",
  "lastindex": 0
}
```

### フィールド一覧

トップレベルフィールド（実測 22 個）：

| フィールド | 型 | 説明 |
|---|---|---|
| `total` | int | 結果総数。**同一クエリでもリクエストごとに変動する**（実測 1216 / 1222 / 1244）。正確な値としては扱えない |
| `end` | bool | 終端かどうか。`false` はさらに読み込めることを示す |
| `sid` | string | セッション ID |
| `list` | array | 結果の配列。以下を参照 |
| `lastindex` | int | 最後の項目のインデックス |
| `boxresult` | object | 集約カード / 特異枠。今回は空オブジェクト |
| `wordguess` | array | 関連検索語。今回は空 |
| `sens` / `pornn` | — | コンテンツレーティング / センシティブ度マーカー |
| `ran` / `ras` / `cuben` / `manun` / `kn` / `cn` / `gn` / `ps` / `pc` / `adstar` / `query_class` / `ceg` / `prevsn` | — | サーバー内部の状態。意味は未検証。データ取得時は無視してよい |

結果フィールド（`list[]`、実測 38 キー）：

| フィールド | 説明 |
|---|---|
| `id` | 結果の一意な識別子、32 桁の 16 進。**重複排除にはこれを使う** |
| `title` | タイトル。サイト名を含む場合がある |
| `litetitle` | 短縮タイトル。空のことが多い |
| `width` / `height` | 元画像のピクセルサイズ（**文字列**であり数値ではない） |
| `imgsize` | 元画像の容量表記（例：`160KB`） |
| `imgtype` | フォーマット（例：`JPEG` / `PNG`） |
| `link` | 元画像への直リンク（`http://`、多くは 360 自社 CDN） |
| `img` | `link` と同値（歴史的に残った重複フィールド） |
| `thumb` | サムネイル直リンク（`https://`） |
| `_thumb` | サイズ接頭辞付きのサムネイル（例：`/sdr/_240_/…`）。**一覧表示にはこちらを使う** |
| `thumb_bak` / `_thumb_bak` | `thumb` / `_thumb` と同値のバックアップフィールド |
| `grpcnt` | 文字列 `"False"` |
| `thumbWidth` / `thumbHeight` | サムネイルのサイズ（文字列） |
| `site` / `dspurl` | 表示用ドメイン |
| `http` / `https` | CDN のホスト名（プロトコル接頭辞なし） |
| `imgkey` | CDN 上のファイル名 |
| `self_key` | コンテンツキー（拡張子込み）。クエリをまたいで安定するため、重複排除の予備キーとして使える |
| `key` | 10 文字のショートキー |
| `index` | インデックス（文字列）。**実測で重複が出現する**（後述） |
| `type` / `src` / `color` | 内部の種別・絞り込みコード。未検証 |
| `source` | 出典 / 著作権マーカー（例：`copyright_text_aigc`） |
| `copyright_owner` | 著作権者コード。`0` は無し |
| `p_cluster` | クラスター番号。同一グループの画像で共通 |
| `grpmd5` / `downurl` / `qqface_down_url` | 実測で常に文字列 `"False"`。歴史的に残ったブール値のプレースホルダー |
| `downurl_true` / `dsptime` / `comm_purl` | 実測で常に空文字 |
| `fnum` | 文字列 `"0"` |
| `fixedSize` | 文字列 `"False"` |

#### ページングの意味（重要）

`pn` はページ番号ではありません。実測 3 組：

| リクエスト | `list` 件数 | `index` 先頭/末尾 | 前グループとの重複 |
|---|---|---|---|
| `pn=0&rn=30` | 85 | 0 / 49 | — |
| `pn=30&rn=30` | 176 | 0 / 140 | 85（すべて含む） |
| `pn=60&rn=30` | 234 | 0 / 140+ | すべて含む |

結論は 3 点です。

1. **`list` は累積集合であり、ページ分の増分ではありません。** `pn=30` のレスポンスは `pn=0` の結果をすべて含みます。
2. **`pn` を増やすと並び順が変わります。** 2 つのレスポンスの先頭 3 件の `id` は完全一致しません（同一バッチの内容ですが順序が違います）。
3. **`rn` は無効です。** サーバーは自分のペースで件数を返します（1 画面あたり約 85–110 件、`pn` に伴って増加）。

実務上の意味：重複排除には `id`（または `self_key`）を使い、配列の位置は使いません。「次のページ」は `pn=1`、`pn=2` と増やすのではなく「取得済みの件数」を積み上げて指定します。終端判定は `end` で行い、「件数が減ったか」では判断しません。

`index` フィールドは実測で反復列（`[0,0,0,1,0,2,0,3…]`）が現れました。意味は未検証であり、カーソルとして使えません。

### 落とし穴

1. **このエンドポイントはブラウザー以外のクライアントにも開いています**（curl で直接通ります）。同じサイトの Web 検索エンドポイントとは対照的です。
2. `"False"` のような**文字列化されたブール値**が最も踏みやすい罠です。Python で `if (item["grpmd5"])` は常に真です（空でない文字列のため）。判定時は文字列との明示的な比較が必要です。
3. 返るのは 360 自社 CDN（`qhimg.com` / `qhimgs1.com`）の画像であり、第三者の元画像ではありません。ホットリンクリスクは Bing より低いものの、**それでも自分のストレージにキャッシュし、本番環境で直接参照しないでください**。
4. `total` の数字は信頼できません（±30 程度浮动）。ページ数を `total` から計算してはいけません。
5. `index` フィールドの意味は未検証です。カーソルにしないでください。
6. 未検証：`q` が空の場合の挙動、`pn` の上限、サイズ／色／種別の絞り込みパラメーターの有無。この環境では Web 結果ページを取得できなかったため、ページ上のコントロールからパラメーター名を逆に辿ることもできません。

## エンドポイント 3：サジェスト `sug.so.360.cn/suggest`

### リクエスト

```http
GET https://sug.so.360.cn/suggest?word=<typed>
```

### リクエストヘッダー

```http
User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36
Referer: https://www.so.com/
```

### パラメーター

| パラメーター | 必須 | 説明 |
|---|---|---|
| `word` | 必須 | 入力済みテキスト、URL エンコード（中文・英文どちらでも可） |

その他のパラメーター（`type`、`output`、`callback` など）は**未検証**で、今回は影響が観測されませんでした。

### リクエスト例

curl：

```bash
curl -sS \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -e 'https://www.so.com/' \
  'https://sug.so.360.cn/suggest?word=cat'
```

python：

```python
import requests

resp = requests.get(
    "https://sug.so.360.cn/suggest",
    params={"word": "cat"},
    headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36",
        "Referer": "https://www.so.com/",
    },
)
data = resp.json()
if data.get("errorcode") == 0:
    words = [r["word"] for r in data["result"]]  # 固定 10 件。ハイライト情報はない
```

### レスポンス例（実データ抜粋）

レスポンスヘッダー：

```http
HTTP/2 200
Content-Type: text/plain; charset=UTF-8
```

ボディ：

```json
{
  "errorcode": 0,
  "ext": "nlpv=test_403",
  "query": "cat",
  "result": [
    { "face": "", "word": "cat是什么意思" },
    { "face": "", "word": "cat gpt" },
    { "face": "", "word": "cat6是什么线" },
    { "face": "", "word": "catalog.update.microsoft.com" },
    { "face": "", "word": "catia是什么软件" }
    …合計 10 件
  ],
  "sleep": 21600,
  "sp": "",
  "src": "other",
  "ssid": "29d71c0f1d9a4be8a7751f53ef64c6c2",
  "version": "revise"
}
```

### フィールド一覧

| フィールド | 型 | 説明 |
|---|---|---|
| `errorcode` | int | `0` が正常。0 以外では `result` が存在しない場合がある |
| `query` | string | 入力のエコー |
| `result` | array | 候補リスト。**固定 10 件** |
| `result[].word` | string | 候補テキスト（生の値。ハイライト情報なし） |
| `result[].face` | string | 候補種別のマーカー。今回のサンプルでは常に空文字 |
| `sleep` | int | `21600`（= 6 時間）。このクエリの候補のキャッシュ有効期間と推測。**未検証** |
| `ssid` | string | セッション ID、32 桁の 16 進 |
| `ext` / `sp` / `src` / `version` | — | 内部マーカー（今回は `src` が `other`、`version` が `revise`） |

### 落とし穴

1. 純 JSON で、JSONP のラップも HTML もハイライト情報もありません。4 エンジンの中で最も解析しやすい形式です。
2. 中文・英文いずれも 10 件を返します。中文の候補は完全なフレーズ（例：`猫和老鼠动画片免费观看`）であり、補完の断片ではありません。
3. 候補語自体は公開のクエリ文字列で、第三者のコンテンツを含まないため、入力欄の補完にそのまま使えます。
4. 未検証：空の `word` の挙動、件数を変更できるか、拼音／誤字纠正の種別区別（`face` が常に空のため判別できません）。

## コンプライアンス（robots.txt）

`https://www.so.com/robots.txt`（全文 4 行）：

```
User-agent: *
Disallow: /s
Disallow: /link
Disallow: /brw
```

`https://image.so.com/robots.txt`（全文 6 行）：

```
User-agent: *
Disallow: /j?
Disallow: /i?
Disallow: /z?
Disallow: /zv?
Disallow: /zj?
```

確認すべき点が 2 つあります。

1. この robots は**ワイルドカードエージェントのみを対象**としており、検索エンジン名別の例外は設けられていません。「我只是一般ユーザーである」という理由での免除は成立しません。
2. 唯一使える画像エンドポイント `/j` は、ちょうど Disallow リストに載っています（`Disallow: /j?`）。「技術的には呼べる」と「自動アクセスが許可されている」は別の問題です。

## 免責事項

本ディレクトリの内容は、公開的に観測できる HTTP エンドポイントに関する事実記録であり、相互運用性研究と技術分析のためのものです。

- 360 / 奇虎科技とは一切関係がなく、授權・承認も受けていません。
- 収集ツール、認証コード（`qcaptcha`）の回避方法、指紋や IP の偽装方法は提供しません。
- エンドポイントにバージョン番号も SLA もなく、いつでも変更される可能性があります。数値には実測日が付いており、期限が切れると失効します。
- これらのエンドポイントに製品依赖于、自動アクセスを明確に歓迎していないサードパーティサービスの可用性に乗せることになります。
- 全体の境界はリポジトリルートの [NOTICE.md](../NOTICE.md) を参照してください。
