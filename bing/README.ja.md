# Bing

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

## 1. 結論

- **Web 検索（`/search`）**：外部クライアントからは利用できますが、**第 1 ページのみ**です。`first` パラメーターは、どのヘッダー、Cookie、ブラウザーを模したコンテキストを足しても効きません。
- **画像検索（`/images/async`）**：ページ送りが 가능한唯一のエンドポイント。**1 バッチ 35 件**、`first` は **1-based の開始位置番号**で、範囲外でも**末尾の残件**が返ります（`first=1000` のとき 11 件）。
- **`/OSJSON.aspx`**：本物の JSON、OpenSearch 互換、**12 件**。
- **`/AS/Suggestions`**：`Content-Type: application/json` と宣言している，实际は **HTML フラグメント**を返します。
- **`/instantsearch/getquerylist`**：このエンドポイント群で唯一、構造化された検索結果を返す JSON。**`Referer` が必須**で、`Accept` に `application/json` を**指定してはいけません**。
-  fibres は 2025-08-11 に Bing Search APIs を**提供終了**しました。以下はすべて実測した挙動（2026-10-25、匿名セッション、中国側の出口）から逆引きしたもので、公式な契約ではありません。

## 2. エンドポイント一覧

| エンドポイント | プロトコル | 状態（2026-10-25 実測、匿名セッション） |
|---|---|---|
| `GET /search?q=` | HTML | 第 1 ページのみ。`first` は外部クライアントでは無効 |
| `GET /search?q=&format=rss` | XML | 利用可能。固定 10 件 |
| `GET /videos/search?q=` | HTML | 利用可能。同じ SSR 形態（1 ページで `div.mc_vtvc` カード 610 個を実測） |
| `GET /news/search?q=` | HTML | 本環境では 15 KB のプレースホルダーページ（`<title>搜索 - Microsoft 必应</title>`、結果カードなし）。内容を安定して取得できず |
| `GET /images/search?q=` | HTML | ファーストスクリーンのみ。35 件（zh-CN、ビューポート 1440×900） |
| `GET /images/async?q=&first=&count=` | HTML フラグメント | **利用可能。`first` でページ送り可**（実際のセッション Cookie が必要） |
| `GET /AS/Suggestions?...` | HTML フラグメント | 利用可能。JSON を宣言。12 件（zh-CN）/ 10 件（en-US） |
| `GET /OSJSON.aspx?query=` | JSON | 利用可能。OpenSearch 形式。12 件 |
| `GET /instantsearch/getquerylist?query=` | JSON | 利用可能。`Referer` が必要 |
| `/copilotsearch?q=`、`/images/searchbyimage` | — | `robots.txt` で明確に Disallow。テストも記録もしない |

本稿で使用する基準 URL：

```
GET https://cn.bing.com/search?q=<query>
GET https://www.bing.com/search?q=<query>     # 中国側の出口は cn.bing.com へ 302 される
```

統合前の 7 編の個別記録（`web.md`、`image.md`、`suggest.md`、`related-queries.md`、`fields.md`、`session.md`、`method.md`）は、このディレクトリにそのまま残しています。

## 3. 背景：公式 API は提供終了

fibres は **2025-08-11** に Bing Search APIs を提供終了しました（[公式発表](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)）。そのため本稿のエンドポイントは、実際にブラウザーが送受信する内容を観察して再構成したものです。API key も SDK も契約上の保証もありません。以下の数値にはすべて実測日と環境が付いています。約束ではなく実測データとして扱ってください。

## 4. Web 検索：`GET /search`

### 4.1 リクエスト

認証は不要です。`text/html` を返し、サーバーサイドレンダリング（SSR）なので結果 は HTML に直接入っています。

リクエストヘッダー：通常のブラウザーの `User-Agent` があればページは取得できます。カスタムヘッダーは不要 —— しかも足してもページ送りの結果は変わりません（4.3 参照）。

```bash
curl -sS "https://cn.bing.com/search?q=rust+async+runtime" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o page.html
# 約 103 KB、10 件 —— first=11 を付けても常に第 1 ページ
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/search",
                 params={"q": "rust async runtime", "first": 11},
                 headers={"User-Agent": UA}, timeout=10)

print(len(r.content))                   # ~103 KB —— 簡易版ページ
print(r.text.count('class="b_algo"'))   # 10 —— 常に第 1 ページ
# 結果は #b_results > li.b_algo（1 ページ 10 件）。セレクターは 4.4 参照。
```

### 4.2 パラメーター

下表の「実測」列は実測による結論（2026-10-25、匿名セッション）で、文書の推測ではありません。

| パラメーター | 意味 | 実測 |
|---|---|---|
| `q` | クエリ文字列 | 有効 |
| `first` | 結果の開始位置番号（1-based） | **ブラウザーでは有効、外部 HTTP クライアントでは無効**（4.3 参照） |
| `count` | 期望する件数 | 無効（固定 10 件） |
| `FORM` | ソースコード、例 `QBLH` / `QBRE` / `PERE` | 結果内容には影響しない |
| `mkt` | マーケット、例 `zh-CN` / `en-US` | 有効（結果セットと UI 言語が変わる） |
| `setlang` | UI 言語 | 有効（UI のみ） |
| `ensearch=1` | 英語結果を強制 | 有効（`<title>` が `<q> - Search` になる） |
| `cc` | 国/地域 | 有効 |
| `qs` / `sp` / `sc` / `sk` / `pq` | クエリの連続性と書き換え状態 | 単独での影響は観察されず |
| `cvid` | セッション内クエリ ID | 単独での影響は観察されず |
| `FPIG` | ページ送りフィンガープリント。前のページの HTML から生成 | ページ送りに必要（ただし外部クライアントには依然として不十分。4.3 参照） |
| `IG` | リクエスト correlation ID（32 桁 16 進） | 必須ではない |
| `format=rss` | RSS 出力に切り替え | 有効（4.5 参照） |
| `format=json` | —— | **静かに無視**され、いつも通り HTML が返る |

`first` の値は 10 の倍数でなくても構いません（`first=7` は 7 件目から始まります）。ただしページは 10 件しか描画しません。

### 4.3 外部クライアントで `first` が効かない理由

ブラウザーで「次へ」をクリックすると URL は次のようになります。

```
https://cn.bing.com/search?q=rust+async+runtime&FPIG=D465CFCF56764F37A8A060AD7B4AA9A8&first=11&FORM=PORE
```

実際にページは切り替わります。先頭の結果が `rust-lang.github.io/async-book/...` から `corrode.dev/blog/async/` に変わり、レスポンスボディは 306 KB になります。

同じ URL を curl で叩くと：

| 実験 | 結果 |
|---|---|
| `first=11` のみ | 第 1 ページ、10 件 |
| `first=11` + 匿名セッション Cookie | 第 1 ページ、103 KB |
| `first=11` + `FPIG` + `FORM=PORE` | 第 1 ページ |
| 上記 + 第 1 ページを指す `Referer` | 第 1 ページ |
| 上記 + `sec-fetch-*` を一通り | 第 1 ページ |
| 上記 + `sec-ch-ua` を一通り | 第 1 ページ |
| 上記 + `accept-encoding: gzip, deflate, br, zstd` | 第 1 ページ |
| ブラウザー内 `fetch()`（同一オリジン、同一 Cookie） | **第 2 ページ** |
| ブラウザーのナビゲーション（クリック） | **第 2 ページ** |

3 つの観察：

1. ページ送りはサーバー側に実在する。純フロントエンドの差し替えではない。
2. ブラウザー内 `fetch` と curl の差は、TLS スタック外の特性は同一で、唯一リクエストのフィンガープリントとブラウザー起点のコンテキスト。
3. 列挙可能な HTTP ヘッダーをすべて足しても無効 → 判定信号は curl が偽装できない層にある（TLS/HTTP2 フィンガープリント、またはより下層の接続特性）。

**3 つの異なるクエリ × `first=1/11/21` のクロス検証**では結果セットの共通部分は常に 10/10 であり、特定のクエリだけの挙動ではないことを確認しました。

工学的意味：外部クライアントが Web 検索結果として**安定して得られるのは第 1 ページの 10 件だけ**です。結果をBroad するには、クエリを変えるか、関連クエリで拡張する（§7）のが正しい道で、ページ送りの仕組みを struggled する意味はありません。

### 4.4 レスポンス構造

```html
<ol id="b_results">
  <li class="b_algo" data-id iid="SERP.5334">
    <h2><a href="https://www.kimi.com/" h="ID=SERP,…">タイトルテキスト</a></h2>
    <div class="b_caption">
      <p class="b_lineclamp2 b_algoSlug">スニペット</p>
    </div>
    <cite>https://www.kimi.com</cite>
  </li>
  …
</ol>
```

| セレクター | 内容 |
|---|---|
| `#b_results` | 結果コンテナ（1 個） |
| `li.b_algo` | 1 件の自然検索結果。1 ページ 10 件 |
| `li.b_algo h2 > a[href]` | 結果リンク。`h` 属性はサイト内のクリック計測用識別子で、必須パラメーターではない |
| `li.b_algo .b_caption p` | スニペット（class に `b_lineclampN`、N は切り詰め行数） |
| `li.b_algo cite` | 表示用のドメイン/パス（正規 URL ではない） |
| `span.sb_count` | 結果総数の文言、例 `83,000 条结果`。**量Sellerの目安**であり、厳密ではない |
| `.b_pag` | ページ送り UI。`a.sb_pagN` が「次へ」 |

注意：`li.b_algo` 以外にも広告枠、知識カード、ビデオカードなど class 名の異なるモジュールがあります。「すべての `<li>`」「すべての `<h2><a>`」で取得すると自然検索以外の結果が混ざります。

`sb_count` は同じセッションでもクエリごとに異なる量級を返します（実測 `kimi 游戏` → 83,000、`cat` → 456,000）。ただしこれはページ送れる総数を保証するものではありません。

### 4.5 RSS バリアント

```
GET /search?q=<query>&format=rss
```

- `Content-Type: text/xml; charset=utf-8`
- **10 件固定**。`first` と `count` はどちらも無視（4 通りの組み合わせでレスポンスのバイト数は完全に同一：6082）
- 標準 RSS 2.0：`channel > item`、各 `item` に `title` / `link` / `description`
- `link` は元のターゲット URL（リダイレクトではない）
- **レスポンス本文に著作権制限の声明が含まれます**。原文はリポジトリ直下の [NOTICE.md](../NOTICE.md) 2.2 節。制限対象はクロール行為だけでなく、結果内容の利用と再配布です。

例（`q=cat`、抜粋）：

```xml
<rss version="2.0"><channel>
  <title>必应：cat</title>
  <link>http://www.bing.com:80/search?q=cat</link>
  <item>
    <title>产品和服务 — Asia | Cat | Caterpillar</title>
    <link>https://www.cat.com/zh_CN.html</link>
    <description>…</description>
  </item>
</channel></rss>
```

`channel > link` には `:80` と `http://` が残っています。歴史的な出力形式なので、この値からリクエストを組み立てないでください。

| 要素 | 内容 |
|---|---|
| `channel > title` | `必应：<query>` |
| `channel > copyright` | 著作権制限の声明（原文は `NOTICE.md`） |
| `item > title` | タイトル（`CDATA` で包まれる場合あり） |
| `item > link` | ターゲット URL（元の URL、リダイレクトではない） |
| `item > description` | スニペット。HTML 断片を含む場合あり |

10 件固定。`item` の順序が結果順です。

### 4.6 簡易版ページ

同じクエリに対して 2 種類のボディサイズが存在します：~306 KB（完全版、分页が効く）/~103 KB（先頭 10 件のみ、ページ送り無効、一部スクリプトが削られている）。外部クライアントが受け取るのは簡易版です。判別基準と成因は §8。

### 4.7 落とし穴

1. `first` は外部クライアントでは決して効かない。第 2 ページCCE に到達できるのはブラウザーのナビゲーションまたはブラウザー内 `fetch()` のみ。
2. `count` は無視される（固定 10 件）。`format=json` も静かに無視される。
3. `li.b_algo` を明示的に指定すること。指定しないと広告（`li.b_ad`）、知識カード（`li.b_ans`）などが混ざる。
4. `cite` は表示文字列であって正規 URL ではない。`sb_count` は量の目安であってページ送りできる総数ではない。
5. 103 KB ＋ 200 OK でも簡易版ページ（§8）。

## 5. 画像検索：`/images/search` と `/images/async`

### 5.1 2 つのエンドポイントの役割分担

| エンドポイント | 役割 | ページ送り | 返り値 |
|---|---|---|---|
| `/images/search` | ファーストスクリーンの結果ページ | 不可 | 完全な HTML（外殻、スクリプト、スタイル） |
| `/images/async` | 続くバッチ | **可** | HTML **フラグメント**（`<html>`/`<body>` なし） |

**データを取得するなら `/images/async` だけを使ってください。** ファーストスクリーン側の `first` は無視され、常に最初のバッチが返ります。

### 5.2 `/images/async` — リクエストと最小パラメーター

```
GET https://cn.bing.com/images/async?q=<query>&first=<1-based>&count=35&mmasync=1
```

リクエストヘッダー：ブラウザーは `User-Agent` と `Referer`（ファーストスクリーンのページ URL）を送ります。ページ送りには**実際のセッション Cookie が必要**です（5.6 と §8 参照）。

除去実験（同一セッション内で、1 回に 1 パラメーターだけ外し、結果セットの `cid` 集合を比較）：

| 組み合わせ | 件数 | 先頭 cid | 全パラメーター版と一致 |
|---|---|---|---|
| A 全パラメーター（`imgbf` + `dgState` + `IG` + `SFX` + `iid` + `cw/ch`） | 35 | `jue+tHyr` | — |
| B `dgState` を除く | 35 | `jue+tHyr` | ✅ |
| C `imgbf` を除く | 35 | `jue+tHyr` | ✅ |
| D `IG` を除く | 35 | `jue+tHyr` | ✅ |
| E `q / first / count / mmasync` のみ | 35 | `jue+tHyr` | ✅ |
| F `first=71` | 35 | `jcvGxm0i` | 別バッチ（想定どおり） |
| G `first=1` | 35 | `UFcCituS` | 最初へ戻る（想定どおり） |

**結論：`q` と `first` があれば十分。`count` は実効性がない(Value を持つが)付けているのが望ましい。他のパラメーターはすべて任意。**

```bash
curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=1&count=35&mmasync=1" \
  -b cookies.txt \
  -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -o batch_1.html
```

```python
import json, re, requests
from html import unescape

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

# cookies.txt：通常のブラウザーで画像検索を 1 回開いて書き出した Cookie（Netscape 形式）。
# これは通常の閲覧で得られたセッションであり、偽造ではない。
cookies = dict(
    line.split("\t", 1) for line in open("cookies.dict")  # または http.cookiejar.MozillaCookieJar
)

r = requests.get(
    "https://cn.bing.com/images/async",
    params={"q": "猫", "first": 36, "count": 35, "mmasync": 1},
    headers={"User-Agent": UA,
             "Referer": "https://cn.bing.com/images/search?q=%E7%8C%AB"},
    cookies=cookies, timeout=10,
)

mobjs = [json.loads(unescape(m))
         for m in re.findall(r'class="iusc"[^>]*? m="([^"]+)"', r.text)]
print(len(mobjs))            # 35（終端付近では 34 になることもある）
print(mobjs[0]["cid"], mobjs[0]["turl"], mobjs[0]["murl"])
# バッチをまたぐ重複排除は md5（安定）で行う。cid は位置依存で使わない。
```

### 5.3 `first`：1-based の開始位置番号と範囲外の挙動

- ページ上の 36 件目（`a.iusc` の 36 番目）の `cid` は、`first=36` のレスポンスの先頭項目とちょうど一致する → 意味は**「N 件目から開始」**であり「第 N ページ」ではない。
- 粒度は返る件数で決まります。実測で固定 35（たまに 34。5.6 参照）。
- 範囲外でも空にはなりません。`first=1000` でも **11 件の末尾残件**とともに 200 が返ります。「空が返る」を結果枯渇の判定基準にしないでください。基準は「件数が 0」または「直前のバッチとの重複率が高い」です。

### 5.4 `count` は無視される

`count=10 / 35 / 100` のいずれでも、レスポンスのバイト数と件数は完全に同じ（148,482 バイト / 35 件）。サーバーは自分のページサイズ（35）で返します。ページに埋め込まれた設定もこれを裏付けます：

```js
_w["DgConfig"] = {"aurl":"/images/async?q=%QUERY%&async=content&first=%FIRST%&count=%COUNT%&dgst=%DGSTATE%&IID=%IID%&SFX=%SFX%&IG=%IG%&CW=%CW%&CH=%CH%&CT=%CT%","ac":35,…}
```

`ac:35` が 1 バッチの件数です。

### 5.5 ブラウザーが実際に送る完全な URL（参考）

スクロールによる無限読み込みで発火するリクエストには、ブラウザーは次を付けます：

```
/images/async?q=猫
  &first=36
  &count=35
  &cw=1440&ch=900          # ビューポートサイズ
  &relp=35
  &datsrc=I
  &layout=RowBased
  &apc=0
  &imgbf=<base64>          # レイアウトフィンガープリント。バッチごとに異なる
  &mmasync=1
  &dgState=x*430_y*968_h*188_c*2_i*36_r*6   # スクロール位置の状態
  &IG=<32 hex>
  &SFX=2                   # バッチ連番。増加する
  &iid=images.5612
```

`dgState` の `i*` フィールドは `first` と同じ値です。これらは必須に見えますが、実測ではすべて外せます。フロントエンドのレイアウト復元用であり、認証ではありません。

### 5.6 バッチをまたぐページ送り

`first` は外部クライアントでも効きますが、**実ブラウザーのセッション Cookie が必要**です。Cookie がない場合や、セッションが自動化と判定された場合は、どの `first` でも第 1 バッチへフォールバックします（§8）。

```bash
# 1) 通常のブラウザーで画像検索を 1 回開き、そのサイトの Cookie を Netscape 形式で書き出す
#    （拡張機能でも開発者ツールでも可。これは通常の閲覧で得られたセッションであり、偽造ではない）
# 2) Cookie を付けて別バッチをリクエストする
for f in 1 36 71; do
  curl -sS "https://cn.bing.com/images/async?q=%E7%8C%AB&first=$f&count=35&mmasync=1" \
    -b cookies.txt \
    -e "https://cn.bing.com/images/search?q=%E7%8C%AB" \
    -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
    -o "batch_$f.html"
done
```

実測結果：

| リクエスト | 件数 | 先頭 cid | 直前バッチとの重複 |
|---|---|---|---|
| `first=1` | 35 | `4QyC+UNQ` | — |
| `first=36` | 35 | `qBplLjJ4` | 第 1 バッチと 0 件 |
| `first=71` | 34 | `rGwB5gmm` | 第 2 バッチと 6 件 |

知っておくべき 2 点：

1. **隣接バッチには少量の重複があります**（このサンプルでは 6/35）。ページ送り中にサーバー側の結果セットがわずかに揺れるため、重複排除キーは `cid` を使います。
2. **結果は非決定的です**。同じ `first` でもしばらく経ってから再 요청すると `cid` が変わります。パラメーターが効いていないわけではありません。

リクエスト間隔は秒単位に保ち、並列化しないでください。レート制限の挙動は負荷試験をしておらず、本リポジトリの範囲外です（`NOTICE.md` 3 節参照）。

### 5.7 レスポンス構造と `a.iusc` のフィールド辞書

フラグメントは `<style>` で始まり、続いて `<ul>` が続きます。`<html>` / `<head>` / `<body>` は**ありません**。そのまま既存ページに挿入できます：

```html
<style type="text/css">.mc_fh{…}</style>
<ul data-row="0" class="dgControl_list" data-infullrow="1">
  <li data-idx="1" style="width:241px; height:234px">
    <div class="iuscp isv smallheight" data-hoverstyle data-evt="1" data-vie="1">
      <div class="imgpt">
        <a aria-label="猫 的图像结果" role="link" class="iusc"
           style="height:180px;width:241px"
           m="{&quot;sid&quot;:&quot;&quot;,&quot;cturl&quot;:&quot;&quot;,&quot;cid&quot;:&quot;UFcCituS&quot;,
              &quot;purl&quot;:&quot;https://www.nipic.com/show/…&quot;,
              &quot;murl&quot;:&quot;https://pic.nximg.cn/…jpg&quot;,
              &quot;turl&quot;:&quot;https://ts1.mm.bing.net/th?id=OIP.…&amp;pid=15.1&quot;,
              &quot;md5&quot;:&quot;5057028adb…&quot;,&quot;shkey&quot;:&quot;JISfICmD…=&quot;,
              &quot;t&quot;:&quot;猫 摄影图__家禽家畜…&quot;,&quot;mid&quot;:&quot;4DFD1E7B…&quot;,
              &quot;desc&quot;:&quot;\ue000猫\ue001 摄影图__家禽家畜…&quot;}"
           data-fnvg="1"></a>
      </div>
    </div>
  </li>
</ul>
```

要点：

- `m` 属性の値は **HTML エスケープ済みの JSON**（`&quot;` → `"`、`&amp;` → `&`）です。`json.loads` の前に必ずア beware 解除します。
- フラグメント内の `a.iusc` に子要素はありません。サムネイルはフロントエンドのスクリプトが `turl` から挿入します。したがって `<img src>` から画像を取ってはいけません。フラグメントに `<img>` は**ありません**。
- 外側の `li` に安定した業務キーはなく、信頼できる識別子は `m` 内の `cid` だけです。
- フラグメント末尾に `sj_evt.bind('dg_init', …)` などのスクリプトが戻ります。無視して構いません。

`m` オブジェクトは 11 個のキーで構成されます。35 件のサンプルでは 9 キーが常に非空、2 キーが常に空でした：

| キー | 型 | 非空率 | 意味 |
|---|---|---|---|
| `cid` | string | 35/35 | 結果識別子。8 文字の base64（`+` `/` を含む）、例 `UFcCituS` |
| `purl` | string | 35/35 | 画像が**置かれているページ**の URL（画像そのものではない） |
| `murl` | string | 35/35 | 原画像の直リンク（サードパーティ CDN。Bing のドメインではない） |
| `turl` | string | 35/35 | サムネイル URL。Bing の CDN |
| `md5` | string | 35/35 | 32 桁 16 進。原画像のコンテンツダイジェストと推測。バッチ横断の重複排除に使える |
| `shkey` | string | 35/35 | 44 文字の base64（末尾 `=`）。用途は未検証 |
| `t` | string | 35/35 | タイトル（元のテキスト。サイト名の接尾辞が付くoften、例 `…__财经头条`） |
| `mid` | string | 35/35 | 40 桁 16 進。画像コンテンツフィンガープリントと推測。用途は未検証 |
| `desc` | string | 35/35 | 説明文。**私用領域のハイライト文字**を含む（5.8 参照） |
| `sid` | string | 0/35 | 常に空文字列 |
| `cturl` | string | 0/35 | 常に空文字列 |

1 レコード分の完全なサンプル：

```json
{
  "sid": "",
  "cturl": "",
  "cid": "4QyC+UNQ",
  "purl": "https://cj.sina.com.cn/articles/view/6225990601/p1731913c902",
  "murl": "https://k.sinaimg.cn/n/sinakd20120/773/w1029h1344/20240704/3…",
  "turl": "https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1",
  "md5": "e10c82f94350d017f8c290122bd704d8",
  "shkey": "sAYpsqtlRIgGxhOq718I+68H0y3rv5fM9i/s4i6T68A=",
  "t": "新手养猫必看！猫咪品种大搜罗__财经头条",
  "mid": "06BDEF4AB881C8A875315125F9B949FEF384F76D",
  "desc": "新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条"
}
```

### 5.8 重複排除キーと `U+E000` / `U+E001` のハイライト囲み

- `cid`：**同一バッチ内では**一意ですが、バッチをまたぐと変わります（同じ画像でも `first=1` と `first=36` で `cid` が異なることがあります。位置関連の短い ID です）。
- `md5`：コンテンツ関連で、バッチをまたぎ安定。より良い重複排除キー。
- 隣接バッチの重複は実測 6/35。`md5` でも `murl` でも重複排除は有効です。

`desc` では一致した語が `U+E000` / `U+E001`（Unicode Private Use Area）で囲まれます：

```
新手养\ue000猫\ue001必看！猫咪品种大搜罗__财经头条
```

- 35 件中 34 件がこの組を含みます。
- そのまま描画すると豆腐（tofu）や不可視文字になり、JSON に書いても不正な可視文字になります。
- 対処は 2 択：**除去**（`re.sub(r"[\ue000\ue001]", "", s)`）、または**マークアップに変換**（`\ue000` → `<mark>`、`\ue001` → `</mark>`）。
- 注意：`t` フィールドのハイライトは別の仕組みです（印がまったくない場合もあります）。同じ後処理_logic を両フィールドに適用しないでください。

### 5.9 サムネイル URL の構造

```
https://ts2.mm.bing.net/th?id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq&pid=15.1
        └┬─┘                              └┬─┘ └──────────┬──────────┘ └──┬──┘
      シャード 1-4                     固定パス       画像識別子          仕様パラメーター
```

| 部位 | 説明 |
|---|---|
| `ts{1,2,3,4}.mm.bing.net` | 4 台のシャード。同一バッチ内に均等に分布（このサンプルでは 10/7/7/7） |
| `ts{n}.explicit.bing.net` | コンテンツレーティングのサブドメイン。このサンプルでは 4/35（下記参照） |
| `/th` | サムネイル用エンドポイント。`robots.txt` に `Disallow: /th?` と `/th$` |
| `id=OIP.<…>` | 画像識別子。URL-safe base64 |
| `pid=15.1` | 仕様/出典パラメーター。変更すると異なるサイズの画像になるが、値の含义は未検証 |

`cid` と `OIP` 識別子の関係（実測の観察であり、**安定した規則としては未検証**）：`cid=4QyC+UNQ` と `id=OIP.4QyC-UNQ0Bf4wpASK9cE2AHaJq` —— `cid` の `+` を `-` に置き換えると `OIP` 値の先頭 8 文字と一致します。`cid` はその識別子の接頭辞の投影と見えます。この関係で URL を組み立てないでください。`turl` をそのまま保存してください。

`th.bing.com` は同じ CDN のもう一つの入口ドメインで、一部の過去の結果にも現れます。両者の互換性は未検証です。

**`murl` をサムネイルとして使わないでください**：サードパーティサイトの原画像であり、数 MB になることがあり、相手が削除すれば 404 になります。一覧用途には `turl` を使ってください。

コンテンツレーティングのサブドメイン：`ts{1..4}.mm.bing.net` 以外にも `ts{n}.explicit.bing.net` が観測されました。このサンプルの 35 件中 4 件が `explicit` サブドメイン上的にありました。サーバー側のコンテンツレーティング表示であり、**通信エラーではありません**。きれいな結果が必要な場面ではこれでフィルタリングしてください。本リポジトリではこのサブドメインの内容特性には立ち入りません。

### 5.10 フィルター `qft`

```
/images/async?q=猫&first=1&count=35&mmasync=1&qft=%2Bfilterui%3Aimagesize-large
```

`qft` の値は `+filterui:<ファミリー>:<値>` で、URL エンコードが必要です（`+` → `%2B`、`:` → `%3A`）。実測で有効を確認：

| `qft` | フィルタなしの結果との重複 |
|---|---|
| `+filterui:imagesize-large` | 5 / 35 |
| `+filterui:photo-photo` | 4 / 35 |
| `+filterui:color2-color` | 4 / 35 |
| `+filterui:face-face` | 0 / 35 |

`qft` は `first` と組み合わせられます（`first=36` + `imagesize-large` は実測 35 件で、最初のバッチとは異なります）。

主なファミリーと値（ページのフィルターコントロールから取得。網羅的ではない）：

| ファミリー | 値の例 | 意味 |
|---|---|---|
| `imagesize` | `small` / `medium` / `large` / `wallpaper` | サイズ区分 |
| `photo` | `photo` / `clipart` / `line` / `gif` | 画像の種類 |
| `color2` | `color` / `bw` / `mono` | カラー / モノクロ / グレースケール |
| `face` | `face` / `portrait` | 顔を含む / ポートレート |
| `license` | `public` / `share` / `sharecommercially` / `modify` | ライセンス範囲 |

`license` ファミリーは今回の実測対象外です（マーケットとコンプライアンス状態に依存します）。コントロールの位置を特定する目的でのみ記載しています。

### 5.11 `/images/search`（ファーストスクリーン）

```
GET https://cn.bing.com/images/search?q=<query>
```

- 完全な HTML を返す。結果は同じ `a.iusc` + `m="{JSON}"` 形式で **35 件**（zh-CN マーケット、ビューポート 1440×900）
- `first` は無視されます：`first=1` と `first=36` は同じバッチ（先頭 cid はどちらも `UFcCituS`）
- マーケット切替は有効：`&ensearch=1&cc=us` で **25 件** になり、中身もまったく別になります
- このページの用途は外殻内のメタ情報（`IG`、`DgConfig`、フィルター選択肢）を取ること。データではありません

### 5.12 存在しない／利用できない既知のエンドポイント

| 試行 | 結果 |
|---|---|
| `/images/api/v2/search` | 404 |
| `/images/api/custom/knowledge?q=&mkt=` | 404（CN サイトにはこのエンドポイントがない。国際サイトは未検証） |
| `/images/async?...&format=json` | `format` は無視。HTML フラグメントが返る |
| `/images/search?...&format=rss` | 無視。HTML が返る |
| `q` が空 | 画像ホームページへ 302 リダイレクト |
| `/images/searchbyimage` | `robots.txt` で明確に Disallow。テストも記録もしない |

`/images/svctrlpack?mmasync=1` は「お気に入り/表示」コンポーネントのリソースパックで、結果データは含みません。

### 5.13 落とし穴

1. `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` はすべて外せる。実際に効くのは `q` + `first` だけ。
2. `count` は無視される。サーバーは常に自分の 35 件バッチを返す（埋込みの `ac:35`）。
3. curl でも、**実ブラウザーから書き出したセッション Cookie**があればページ送りできる。なければどの `first` でも第 1 バッチへフォールバックする。
4. サンプルでは第 1 バッチ ∩ 第 2 バッチ = 0（`first=36` vs `first=1`）。第 3 バッチは第 2 バッチと 6 件重複し、結果セットは揺れる。
5. 範囲外の `first` でも末尾残件が返る（`first=1000` → 11 件）。「空」を枯渇の判定にしない。
6. `m` 属性は HTML エスケープ済み JSON。フラグメントに `<img>` はなく、サムネイルは `turl` を使う（`murl` ではない）。

## 6. 検索候補：`/AS/Suggestions` と `/OSJSON.aspx`

### 6.1 2 つのエンドポイント早見表

同じことをする 2 つのエンドポイントで、形式がまったく違います。JSON が必要かどうかで選びます。

| エンドポイント | `Content-Type` | 実際のボディ | 件数 | Referer が必要か |
|---|---|---|---|---|
| `/AS/Suggestions` | `application/json` | **HTML の `<ul>` フラグメント** | 12（zh-CN）/ 10（en-US） | 不要 |
| `/OSJSON.aspx` | `application/json` | 本物の JSON（OpenSearch 互換） | 12 | 不要 |

`/AS/Suggestions` が宣言する `Content-Type` と中身が食い違うのはサーバー側の挙動で、2026-10 の実測でも安定しています。`Content-Type` でパーサーを選ばないでください。

### 6.2 `/AS/Suggestions`

```
GET /AS/Suggestions?pt=page.home&mkt=zh-CN&qry=<typed>&cp=<len>&cvid=<id>
```

| パラメーター | 意味 | 必須 |
|---|---|---|
| `qry` | 入力済みテキスト | はい |
| `pt` | 入力位置、例 `page.home`、`page.result` | はい |
| `mkt` | マーケット、例 `zh-CN` | はい（欠くと 400） |
| `cp` | カーソル位置（文字数）、すなわち `len(qry)` | はい（欠くと 400、`application/json` の空ボディ） |
| `cvid` | セッション内クエリ ID、16 桁 16 進 | はい（その場で生成してよい。サーバーが結果 URL に書き戻す） |

実際に踏んだ罠：`pt & qry` だけを送ると **400** が返ります。`mkt`、`cp`、`cvid` を揃える必要があります。

```bash
curl -sS 'https://cn.bing.com/AS/Suggestions?pt=page.home&mkt=zh-CN&qry=cat&cp=3&cvid=1A2B3C4D5E6F' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/AS/Suggestions",
                 params={"pt": "page.home", "mkt": "zh-CN", "qry": "cat",
                         "cp": 3, "cvid": "1A2B3C4D5E6F"},
                 headers={"User-Agent": UA}, timeout=10)
print(r.headers["Content-Type"])   # application/json —— だが中身は HTML
# li.sa_sg[query] を解析。url 属性はクエリパラメーターとして使う前にエスケープ解除する。
```

レスポンス：

```html
<ul class="sa_drw" id="sa_ul" role="listbox" data-priority="2" aria-label="建议">
  <li class="sa_sg" role="option" id="sa_5006"
      url="/search?q=catti&amp;qs=MT&amp;pq=cat&amp;sk=MT1&amp;sc=12-3&amp;cvid=1A2B3C4D5E6F&amp;FORM=QBLH"
      query="catti" stype="MT" h="ID=autosuggest,5006.1">
    <div class="sa_sg_icon_area"><div class="sa_sg_icon sa_sg_searchicon_rdc"></div></div>
    <div class="sa_tm"><span class="sa_tm_text">cat<strong>ti</strong></span></div>
  </li>
  …
</ul>
```

| 属性 / 要素 | 内容 |
|---|---|
| `li.sa_sg[query]` | 候補テキスト（生の値。ハイライトなし） |
| `li.sa_sg[url]` | クリック時に遷移する相対 URL（`qs`/`pq`/`sk`/`sc`/`cvid` の連続性パラメーターを含む） |
| `li.sa_sg[stype]` | 候補タイプ。実測値は `MT` / `FT` / `LT`。意味は非公開で、マッチング方式と関係すると推測されるが**未検証** |
| `li.sa_sg[id]` | `sa_<連番>`。5005 から増加 |
| `li.sa_sg[h]` | 内部計測用識別子（`ID=autosuggest,<連番>.<位置>`）。業務上の意味はない |
| `span.sa_tm_text` | ハイライト済みの表示テキスト。一致部分は `<strong>` で囲まれる |

ハイライトは `<strong>` であり、画像結果の `desc` のような私用領域文字ではありません（5.8 参照）。

`url` 属性の `&amp;` は.Query パラメーターとして使う前にエスケープ解除が必要です。

### 6.3 `/OSJSON.aspx`

```
GET /OSJSON.aspx?query=<typed>&form=OSDJAS
```

OpenSearch Suggestions 互換形式（Google と同名の形式）を返します：

```json
["cat",
 ["cat","catti","cat vs dyj","catia下载","category","catena","catl","catti报名官网",
  "catalog","cat paw","cathay pacific","catime"],
 [],
 [],
 {"google:suggestrelevance":[1300,1299,1298,1297,1296,1295,1294,1293,1292,1291,1290,1289]}
]
```

| インデックス | 内容 |
|---|---|
| `[0]` | 元のクエリ |
| `[1]` | 候補文字列の配列（この例では 12 件） |
| `[2]` | 説明の配列（このエンドポイントでは常に空） |
| `[3]` | URL の配列（このエンドポイントでは常に空） |
| `[4]` | メタデータ：`google:suggestrelevance` は `[1]` と同じ長さの関連度スコア、単調減少 |

`form=OSDJAS` は結果に影響せず、OpenSearch の慣習に従った出典マーカーとして残されています。

```bash
curl -sS 'https://cn.bing.com/OSJSON.aspx?query=cat&form=OSDJAS' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/OSJSON.aspx",
                 params={"query": "cat", "form": "OSDJAS"},
                 headers={"User-Agent": UA}, timeout=10)
data = r.json()
print(data[1])   # 12 件の候補文字列。data[4]["google:suggestrelevance"] がスコア
# 空入力でも 200 と当日の人気検索ワードが返る —— 6.5 参照。
```

利点：JSON、HTML 解析不要、ハイライトマークアップ不要、フィールドの対応が明快。
欠点：`stype` がなく、そのまま遷移できる URL もなく、`cvid` の連続性もありません。検索 URL は自前で組み立てる必要があります。

### 6.4 どちらを選ぶか

- **直接遷移したい**、またはサーバーの並び順/連続性コンテキストを残したい → `/AS/Suggestions`（`li[query]` と `li[url]` を解析）
- **文字列リストだけ**欲しい → `/OSJSON.aspx`
- どちらも画像や商品などのリッチな候補は返さず、プレーンテキストのみ

### 6.5 境界挙動

**空入力が空レスポンスを意味しません。** ここがパーサーを最も壊しやすいポイントです：

| リクエスト | 結果 |
|---|---|
| `/AS/Suggestions?qry=&cp=0&…` | 200、5759 バイト-voxel立方米 totally 別のコンテナ `div.sa_drw_zis`（`sa_zis_parent` の人気候補モジュールを含む） |
| `/OSJSON.aspx?query=&form=OSDJAS` | 200、353 バイト、**当日の人気検索ワード**：`["",["首部龙标AI电影上映","任泽平公众号被禁关注",…],…]` |

どちらも空配列でも `ul#sa_ul` でもありません。「候補リスト」とハードコードしたパーサーは、空入力時に静かに誤った構造を受け取ります。

**件数はマーケットで変わります**：`mkt=zh-CN` は 12 件、`mkt=en-US` は 10 件で、`<li>` に `sa_ent` クラス（エンティティ候補）が追加され、`url` は直接 `/search?q=<エンティティ名>` を指します。

`count` パラメーターは存在せず、件数は調整できません。

### 6.6 落とし穴

1. `/AS/Suggestions` は `application/json` と宣言しているが中身は HTML フラグメント。ヘッダーではなく中身でパーサーを選ぶ。
2. 5 つのパラメーターすべてが必須。`mkt` か `cp` が欠けると 400（後者は空の JSON ボディ）。
3. 空入力は別のコンテナ／当日の人気検索ワードを返し、空リストではない。
4. `url` 属性は HTML エスケープ済み。`stype` の意味は非公開かつ未検証。

## 7. 関連クエリ：`/instantsearch/getquerylist`

### 7.1 リクエスト契約

```
GET /instantsearch/getquerylist?query=<query>
```

用途：「そのクエリと関連はあるが別物」のクエリを取得すること。Web 検索結果は第 1 ページ 10 件しか安定して取れないため（§4）、カバレッジを広げる主な手段がこのエンドポイントです。ページ送りを Connolly するよりクエリを変えるほうが{bmargin}です。

`application/json` を返します。このエンドポイント群の中で**唯一本当的结构化された検索結果データ**です。

実測マトリクス（`query=cat`、他のヘッダーは既定）：

| リクエスト | 結果 |
|---|---|
| カスタムヘッダーなし | **403**、空ボディ |
| `Accept: */*`、`Referer` なし | **404**、70 KB の HTML（検索ページの外殻が返る） |
| `Accept: */*` + `Referer: https://cn.bing.com/…` | **200**、374 バイトの JSON |
| `Accept: application/json` + `Referer` | **404**、同じく 70 KB の HTML |

2 つの結論：

1. **`Referer` は必須**（サイト内の任意のパスで可）。無いと 403 か 404。典型的なホットリンク防止です。
2. **`Accept` に `application/json` を宣言してはいけません**。宣言すると静的処理のブランチにルーティングされ 404 になります。`*/*` にするか、未指定にしてください。

2 番目は逆説的です。コンテンツネゴシエーションを「正しく」行うほど、データは得られなくなります。

### 7.2 リクエスト例

```bash
curl -sS 'https://cn.bing.com/instantsearch/getquerylist?query=cat' \
  -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36' \
  -H 'accept: */*' \
  -e 'https://cn.bing.com/search?q=cat'
```

```python
import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

r = requests.get("https://cn.bing.com/instantsearch/getquerylist",
                 params={"query": "cat"},
                 headers={"User-Agent": UA,
                          "Accept": "*/*",    # application/json ではない —— JSON を宣言すると 404
                          "Referer": "https://cn.bing.com/search?q=cat"},  # 必須。任意のパスで可
                 timeout=10)
d = r.json()
items = (d.get("QueryList") or []) if isinstance(d, dict) else []   # 英語クエリは {} —— 必ず空チェック
for it in items:
    print(it["CandicateQuery"], it["Score"])  # 綴り間違いはサーバー側の原文そのまま
```

### 7.3 レスポンスとフィールド

```json
{
  "QueryList": [
    { "CandicateQuery": "catia官方下载官网", "Score": 0.74052685, "ModelResolver": null },
    { "CandicateQuery": "catia是什么软件",  "Score": 0.29035133, "ModelResolver": null },
    { "CandicateQuery": "cat5e",            "Score": 0.2802706,  "ModelResolver": null },
    { "CandicateQuery": "cat6是什么线",      "Score": 0.25187534, "ModelResolver": null }
  ],
  "Extension": { "trueSize": "4" },
  "ModelResolver": {}
}
```

| フィールド | 型 | 説明 |
|---|---|---|
| `QueryList[].CandicateQuery` | string | 候補クエリ。**フィールド名の綴りは `CandicateQuery`**（サーバー側の原文。`Candidate` ではない）。そのまま使ってください。「訂正」しないでください |
| `QueryList[].Score` | float | 関連度。0–1、降順 |
| `QueryList[].ModelResolver` | null | このサンプルでは常に null |
| `Extension.trueSize` | string | 実件数。**文字列であって数値ではない**（`"4"`） |
| `ModelResolver` | object | このサンプルでは空オブジェクト |

`trueSize` は `len(QueryList)` と一致します。型が一致しないため、`if (d.Extension.trueSize > 0)` のような書きstrongly な型付け言語ではコンパイルが失敗します。

### 7.4 境界挙動

| 場合 | 結果 |
|---|---|
| 英語クエリ（`query=rust+async`） | `200`、`{}` —— **トップレベルが空オブジェクトで `QueryList` キーは無い** |
| 中国語クエリ | 4 件（この例では） |
| 長いクエリ文字列 | 長さの切り詰めは観察されなかったが、件数は不安定（2–6 件） |

英語で `{}` が返るのは実測結果です。このエンドポイントは中国語市場と英語市場で挙動が非対称です。`QueryList` を読む前に必ず空チェックし、`d["QueryList"]` と直接添字アクセスしないでください。

推奨写法：

```python
items = (d.get("QueryList") or []) if isinstance(d, dict) else []
```

### 7.5 他のエンドポイントとの関係

| やりたいこと | 使うもの |
|---|---|
| ユーザーが入力中、補完したい | `/AS/Suggestions` または `/OSJSON.aspx`（§6） |
| クエリが 1 つあり、関連クエリの束に広げたい | **このエンドポイント** |
| 完全な結果リスト | 手段なし：Web は 10 件のみ、画像は `/images/async` でページ送り（§5） |

`/AS/Suggestions` との違い：前者は「このクエリは他はどう聞けるか」、後者は「単語がまだ入力途中なら何 법적 補完するか」。結果は重なりません（この例では `cat` の関連クエリは `catia…`、オートサジェストは `catti` / `cat vs dyj` など）。

### 7.6 落とし穴

1. `Referer` が無いと 403/404。`Accept: application/json` は `Referer` があっても 404。
2. `CandicateQuery` はサーバー側の綴り。`Extension.trueSize` は文字列。
3. 英語クエリは `QueryList` キーの無いトップレベル `{}` を返す。件数は不安定（2–6 件）。

## 8. セッションと簡略化：同じ URL に対して 2 種類のレスポンス

### 8.1 同じ URL に対して 2 種類のレスポンス

同じ URL の集合に対して、サーバーは**別の 2 つのもの**を返します。どちらも `HTTP 200` です。これを見分けられ「パラメーターが無効」とConclusions，就会得出错误的结论。

| | 完全版レスポンス | 簡易版レスポンス |
|---|---|---|
| `GET /search?q=rust…&first=11` | ~306 KB、ページ送りが効く（第 2 ページ） | ~103 KB、常に第 1 ページ |
| `GET /images/search?q=猫` | スクロールで読み込みが継続（実測 35 → 70 → 205 件） | 固定 35 件、ページ高 1701 px |
| ページ送り XHR | 普通に送信。`imgbf`/`dgState`/`SFX` 付き | **まったく送信されない** |
| ページ内スクリプト | 完全 | 一部削除。`dgst` 関連のロジックが存在しない |

簡易版レスポンスは**成功して見える**のです。ステータス 200、`Content-Type` も正しい、HTML 構造も完全で、実結果 10 件も取り出せます。バイト数を比べるか、ページ送りを試さないと気づけません。

### 8.2 判別チェックリスト

以下のシグルのいずれかが現れた場合、現在のセッションは簡略化されています。この状態で出した「パラメーター無効」という結論は信頼できません：

| シグナル | 観測方法 |
|---|---|
| 画像ページの `document.body.scrollHeight ≈ 1701`（1 画面） | `eval "document.body.scrollHeight"` |
| スクロールしても `a.iusc` の個数が変わらない（35/70 で止まる） | スクロール前後のカウント |
| ネットワークパネルに `/images/async` のリクエストが無い | パケットキャプチャ |
| `/search` のレスポンスが ~306 KB でなく ~103 KB | レスポンス長 |
| `vcf.bing.com/bd/verify?IID=BdVerify&…` が出現 | パケットキャプチャ |
| `/web/chlrate?partner=BD&status=bdvexc` が出現 | パケットキャプチャ |

`bdvexc` はサイトの防御判定の結果を示すマーカーです。これが出現した時点で、今回のセッションは人間でない閲覧として識別されています。

### 8.3 対照実験

画像 `/images/async`、同じ `first=36`：

| コンテキスト | `first=36` の結果 |
|---|---|
| ヘッドレスブラウザー（簡略化されたセッション） | `first=1` と完全に同一（35/35 重複） |
| 正規 Cookie を付けた curl | **別バッチ**（重複 0/35） |
| 検出回避ブラウザー（正常セッション） | 別バッチで、読み込みは 205 件まで継続 |

Web `/search`、同じ `first=11`：

| コンテキスト | 結果 |
|---|---|
| curl（Cookie 無し） | 第 1 ページ |
| curl（17 個の Cookie） | 第 1 ページ、103 KB |
| curl（+ `FPIG` + `Referer` + `sec-fetch-*` + `sec-ch-ua` + `br,zstd`） | 第 1 ページ、103 KB |
| ブラウザー**ナビゲーション** | 第 2 ページ、306 KB |
| ブラウザー内 `fetch()`（同一オリジン、同一 Cookie） | 第 2 ページ、306 KB |

外部クライアント 7 通りすべて失敗し、ブラウザー側の 2 コンテキストはともに成功しました。

排除できた要因：

| 仮説 | 実験 | 結論 |
|---|---|---|
| Cookie が不足 | `SRCHHPGUSR`/`BFPRResults`/`USRLOC` を含めて 17 個まで補充 | 排除 |
| `FPIG` が不足 | ブラウザーの現在のページが生成した `FPIG` を付与 | 排除 |
| `Referer` が不一致 | 第 1 ページの URL を正確に指定 | 排除 |
| `sec-fetch-*` が不足 | `dest/mode/site/user` + `upgrade-insecure-requests` を一通り | 排除 |
| `sec-ch-ua` が不足 | UA クライアントヒントを一通り | 排除 |
| 圧縮ネゴシエーションがバックエンド分岐に影響 | `accept-encoding: gzip, deflate, br, zstd` + `--compressed` | 排除 |
| `rdr`/`rdrig` が必要 | クリック時に付く 2 パラメーターを追加 | 排除 |

唯一排除되지 않은層は、**接続そのもののフィンガープリント**（TLS ClientHello / HTTP2 SETTINGS と擬似ヘッダー順序）です。ブラウザー内 `fetch` と curl の差もまさにこの層にあります。JS も Cookie も同じで、違うのは接続の特徴だけです。

curl 8.14.1 にはこの機能がありません（`--impersonate` は公式ビルドに存在しません）。本リポジトリはフィンガープリント偽装ツールを一切インストール・推奨・提供しません。これは `NOTICE.md` 3 節で明確に境界外とした事項です。

### 8.4 セッションには何が入っているか

匿名訪問者（未ログイン）の通常のセッション 1 回で次の Cookie が発行されます（名前のみ、値は含みません）：

```
_SS  _EDGE_V  _EDGE_S  MUID  MUIDB  MMCASM
SRCHUID  SRCHD  SRCHUSR  SRCHHPGUSR
_RwBf  _Rwho  __Host-XY  BFPRResults  USRLOC
.MSA.Auth.Nonce.<長いハッシュ>
```

うち：

- `SRCHHPGUSR` と `SRCHUSR` はページビュー状態（サイズ、DPI、タイムゾーン、言語）を保持し、ブラウザーが初回描画した後に書き込まれます。「まずブラウザーを 1 回開いてから書き出す」ほうが「自分で Cookie を組み立てる」より信頼できるのはこのためです。
- `MUID`/`MUIDB` は匿名ユーザー ID、`_EDGE_S` は `SID` のセッション番号を持ちます。
- `.MSA.Auth.Nonce.*` はログイン関連ですが、匿名セッションにも存在します。ログイン済みという意味ではありません。

**これらはアクセス資格情報ではなく、個人情報を含まず、いかなる認可も得られません。** 取得するのは、サーバーにあなたのリクエストを「さっきページを見た普通の訪問者」として扱わせるためだけです。

### 8.5 2 段階のゲート

同じサイトのエンドポイントでもリスク管理の強度が違います：

| 段階 | エンドポイント | 水準 |
|---|---|---|
| ドキュメントナビゲーション級 | `/search`、`/images/search` | 高：接続フィンガープリント + 完全なセッション |
| コンポーネント/フラグメント級 | `/images/async`、`/AS/Suggestions`、`/OSJSON.aspx` | 低：正規 Cookie があれば十分（エンドポイントによっては Cookie も不要） |

工学的含意：**フラグメント級のエンドポイントで足りるなら、ドキュメント級には手を出さないこと。** 画像のページ送りは `/images/async` で十分です。「人間らしく見える」ためにドキュメント級のリクエストをする必要はありません。

### 8.6 再利用できる判定手順

```
1. 対象エンドポイントをリクエストし、status / バイト数 / キー構造の件数を記録する
2. 1 つのパラメーターの 2 つの値（例 first=1 と first=36）でそれぞれ 1 回ずつリクエストする
3. 2 つの結果セットの識別子集合（cid / md5 / url）を比較する
   - 差がある → パラメーターは効いている。エンドポイントは使える
   - 完全に同一 → 手順 4 へ
4. 実ブラウザー内で同じ URL を fetch し、識別子集合を比較する
   - 差がある → 環境/フィンガープリントの問題であり、パラメーターの問題ではない。調整を止める
   - まだ同一 → パラメーターは確かに無効。結論を受け入れる
```

手順 4 が要です。「パラメーターの問題」と「環境の問題」を切り分け、誤った方向での無限リトライを防ぎます。

### 8.7 やってはいけないこと

簡略化はサーバー側の判断です。これ回避するには接続フィンガープリントを偽装するか防御を潜る必要があります。本リポジトリはどちらも提供せず、issue でも議論しません。正しい対処は「このエンドポイントは私のコンテキストでは使えない」を受け入れること、使えるエンドポイントに切り替えること、あるいは正規の認可された経路を使うことです。

## 9. フィールドと解析の共通落とし穴

1. **`m` と `url` 属性はどちらも HTML エスケープ済み**（`&quot;` `&amp;`）。解除せずに解析すると文字列リテラルの羅列になります。
2. **JSON の `trueSize` は文字列**（`"4"`）であって数値ではありません。
3. **空入力は別の構造を返す**（6.5 参照）。キーが必ず存在するとは仮定しない。
4. **同じクエリの別バッチで結果は揺れる**。「結果が変わった」を「パラメーターが効いていない」と読まない。
5. **`Content-Type` でパーサーを選ばない**：`/AS/Suggestions` は JSON を宣言しているが中身は HTML。

## 10. 落とし穴まとめ

| # | 落とし穴 | 事実 |
|---|---|---|
| 1 | 装飾的参数は外せる | `imgbf` / `dgState` / `IG` / `SFX` / `iid` / `cw` / `ch` はすべて除去可。残るのは `q` + `first` |
| 2 | `count` は無視される | `/images/async` は常にサーバー自身の 35 件バッチを返す（`ac:35`）。`count=10/35/100` いずれも 148,482 バイト |
| 3 | curl でも画像ページ送りはできる | 実ブラウザーから書き出したセッション Cookie があれば `first` でバッチをまたげる（`/images/async`） |
| 4 | p1 ∩ p2 = 0 | `first=1` と `first=36` の重複は 0 件。第 3 バッチは第 2 バッチと 6 件重複 |
| 5 | 範囲外でもデータが返る | `first=1000` → 200 と末尾残件 11 件 |
| 6 | Web の `first` は外部では无效 | 第 2 ページCCE reached できるのはブラウザーナビゲーション/ブラウザー内 `fetch()` のみ |
| 7 | Content-Type は嘘をつく | `/AS/Suggestions` は JSON と宣言しているが中身は HTML |
| 8 | getquerylist の契約 | `Referer` 必須。`Accept: application/json` → 404 |
| 9 | サーバー側の綴り | `CandicateQuery`（`Candidate` ではない）。`trueSize` は文字列 |
| 10 | ハイライトの囲み | `desc` は `U+E000`/`U+E001`（34/35 件）。`t` は別の仕組み。検索候補は `<strong>` |

## 11. 方法論

### 11.1 3 段構え

```
① 手掛かり       →  ページからエンドポイントの形を読む（テンプレート / パラメーター名）
② 実際を捕まえる →  実際のセッションが何を送っているかを見る
③ 除去して検証   →  1 回に 1 パラメーターだけ外し、結果セットを比較
```

3 つすべて-dead 終えて初めて「このパラメーターは必須/任意」と書けます。どれかを省くと誤った結論になります。本リポジトリ自身、かつて「`first` は無効」と書き間違えたことがあります（実際はセッションの簡略化でした）。

### 11.2 手順①：まずページが語っていることを読む

現代の検索結果ページは、フロントエンド JS が使うためページ送りエンドポイントのテンプレートを HTML に埋め込みます。画像検索ページには次があります：

```js
_w["DgConfig"] = {
  "aurl": "/images/async?q=%QUERY%\u0026async=content\u0026first=%FIRST%\u0026count=%COUNT%"
          "\u0026dgst=%DGSTATE%\u0026IID=%IID%\u0026SFX=%SFX%\u0026IG=%IG%"
          "\u0026CW=%CW%\u0026CH=%CH%\u0026CT=%CT%",
  "ac": 35, "ptp": 1, "rth": 500, "ella": true, "ellt": 10000,
  "vn": "images", "appns": "images"
};
```

この一小块の情報量は大きいです：

- エンドポイントのパスと全パラメーター名（推測不要）
- `ac: 35` が「なぜ `count=100` でも 35 件しか返らないのか」を説明
- `%QUERY%` などのプレースホルダーが、これはフロントエンドが値を入れるテンプレートだと示す

探し方：

```bash
curl -sS 'https://cn.bing.com/images/search?q=%E7%8C%AB' -o page.html
grep -o 'DgConfig[^<]*' page.html | head -c 800
# またはプレースホルダーを直接検索
grep -o '%QUERY%' -B1 -A1 page.html
```

同種の手掛かり：`_G.IG`、`IID`、`SFX`、`sfx`、`async`、`aurl`、`%[A-Z]*%`。JS がテンプレートとして使う文字列には必ず `%プレースホルダー%` が付きます。

ページには実際の値（`IG:"<32 hex>"`）も含まれますが、**それらを必須パラメーターとして書き写さないでください**。手順③で外せることが証明されます。

### 11.3 手順②：ブラウザーに実際に送らせる

CDP で `Network.requestWillBeSent` / `responseReceived` を記録し、**操作を発生させます**（スクロール、クリック）。ファーストスクリーンのリクエストにページ送りエンドポイントはありません。

要点：

- スクロールは実際に最下部まで。ページ送りは非同期に追記されるので、新しいリクエストを見る前に 2–3 秒待つ
- **レスポンスボディ**（`Network.getResponseBody`）を記録する。URL だけでなく，很多の手掛かりがレスポンス HTML にある
- `postData` も記録する（一部のエンドポイントは POST）

最も手っ取り早い代替：ページ内で直接 `fetch()` し、後から `performance.getEntriesByType('resource')` で URL 一覧を取り出す。ログの切り詰めの影響を受けません：

```js
performance.getEntriesByType('resource')
  .filter(e => e.name.includes('/images/async'))
  .map(e => e.name)
```

本リポジトリはこれで `imgbf` / `dgState` を含む完全な URL を取得しました。

### 11.4 手順③：1 つの変数だけ動かして検証

「全パラメーター」のリクエストを取得したら、1 つずつ外して結果セットを比較します：

```python
base  = cids(full_url)                  # 全パラメーター
for p in ["imgbf", "dgState", "IG", "SFX", "iid", "cw", "ch"]:
    got = cids(url_without(p))
    print(p, "removable" if got == base else "REQUIRED")
```

3 つの規律：

1. **同一セッション内で行う**。セッションを替えると結果セットが揺れ、差異が「パラメーター必須」と誤読されます。
2. **件数ではなく集合で比較する**。件数は重複排除により 1–2 件変動しうるので、集合だけが同じバッチかどうかを示します。
3. **変数ごとに 1 秒以上あける**。レート制限的影响で判断が歪まないように。

今回の結果：`imgbf/dgState/IG/SFX/iid/cw/ch` はすべて外せ、`q` + `first` だけが残りました。

### 11.5 `first` の意味を検証する：DOM アラインメント

「`first=36` 是什么意思」はレスポンスだけでは分かりません（36 件目か、36 ページか、35 件目の後か）。**ページの DOM 順序**と突き合わせます：

1. 実ブラウザーで画像検索を開き、80 件以上スクロールして読み込む
2. DOM 順に先頭 80 件の `cid` を取り出し `page_order` として保存
3. `first=36` をリクエストし、レスポンスの先頭 `cid` を取得
4. 比較する：`page_order[35]`（0-based）か、`page_order[36]` か

実測結果は `page_order[35]` と一致し、`first` は **1-based の開始位置番号**（36 件目）でした。手法はパラメーターに関する推測に依存しません。ページ自身の描画順序を参照物にするからです。

この手法は「オフセットの意味が不明」なあらゆるページ送りに使えます。

### 11.6 パラメーター無効と環境による簡略化の区別

最も間違えやすい手順です。判定基準：同じコンテキストで、明確に異なる 2 つのパラメーター値（`first=1` と `first=36`）でリクエストします：

- 結果が違う → パラメーターは効いている
- 結果は同じ → **すぐに「パラメーターが無効」と書かない**。まずコンテキストを替える（実ブラウザー内で同じ URL を `fetch`）してもう一度試す

ブラウザーで違い、curl で同じなら環境の問題です。詳細は §8。

今回記録した失敗：初期の curl 7 通りの実験はすべて「`first` は無効」を「証明」しました。通常のセッションで「次へ」を 1 回クリックするまで（先頭が `rust-lang.github.io` から `corrode.dev` に変わった）、結論が逆だと気が付かなかったのです。

### 11.7 記録の基準

| 要件 | 理由 |
|---|---|
| 日付を付ける | これらのエンドポイントにはバージョン番号がなく、四半期単位で変わる |
| 環境を付ける（出口地域、クライアント、ログイン状態） | リダイレクトと簡略化のどちら|result も変える |
| サンプル数を付ける | 「35 件」と「35 件 × 1 回」は同じではない |
| 「観察」と「推測」を区別する | `cid` と `OIP` の関係は観察であり、未検証 |
| 未検証の断定を書かない | 「空の `qry` は空コンテナを返す」と書いた 적이-European 実測では別の推薦コンテナで、修正済み |

推測は必ず推測と明示してください。読者はこれに基づいて技術判断を下すので、両者を混同する責任は読者にあります。

### 11.8 ツール

| 目的 | 最小限の構成 |
|---|---|
| 単発のリクエストと対照 | `curl`（`-o` でファイルに保存。stdout だけを見ない） |
| フラグメントの解析 | Python 標準ライブラリ：`html.unescape` + `json.loads` |
| 実際のリクエストの捕獲 | Chrome CDP：`Network.enable` + `getResponseBody` |
| ページ内での再生 | `fetch()` + `performance.getEntriesByType('resource')` |
| ヘッドレスブラウザー | chrome-headless-shell（`--remote-debugging-port`） |

サードパーティのクローラーフレームワークは不要です。この規模の観測は標準ライブラリ + curl + ヘッドレスブラウザー 1 つで足ります。フレームワークを入れると「実際に誰がこのリクエストを送ったのか」が分からなくなります。

### 11.9 よくある誤判定

1. **簡易版レスポンスを成功とみなす**：200 + 構造が完全 + 実結果がある、しかし第 1 ページだけ。
2. **ページの `IG`/`SFX` を必須パラメーターとして書き写す**：これらはフロントエンドの状態で、外しても結果は変わらない。
3. **パラメーターが効いたか件数で判断する**：件数は重複排除で変動する。
4. **セッションをまたいで比較する**：結果セットの揺れを「パラメーターが効いた」と誤読する。
5. **`Content-Type` でパーサーを選ぶ**：`/AS/Suggestions` は JSON を宣言しているが中身は HTML。

## 12. 免責事項

- Microsoft とは一切関係がなく、認可や推奨设计的 endorsement もありません。
- 本稿は公開可能な HTTP エンドポイント behaviour の事実記録であり、**クロールツールではありません**。収集ツール、フィンガープリント偽装、IP ローテーション、CAPTCHA 回避の方法は一切提供しません。
- `https://www.bing.com/robots.txt`（108 行）は `User-agent: *` に対して本稿が記録した大半のエンドポイントを明確に Disallow しています：

```
User-agent: *
Disallow: /search
Disallow: /Search
Disallow: /images/async?
Disallow: /images/search?
Disallow: /images/searchbyimage
Disallow: /api/
Disallow: /th?
Disallow: /th$
Disallow: /copilotsearch?q=
Disallow: /url
```

- RSS 出力には著作権の声明が埋め込まれています。制限対象はクロール行動だけでなく、**結果内容の利用と再配布**です。原文はリポジトリ直下の [NOTICE.md](../NOTICE.md) 2.2 節。
- すべての数値には実測日と環境（2026-10-25、匿名セッション、中国側の出口）が付いています。出口地域によってエンドポイントのパスと結果は変わります。
- 簡略化はサーバー側の判定です。本リポジトリは回避手段を提供しません（§8.7）。完全な境界はリポジトリ直下の [NOTICE.md](../NOTICE.md)。
