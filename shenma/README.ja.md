# 神馬検索（Shenma、m.sm.cn）

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · **日本語**

**結論：匿名で使える入口があり、しかも公式のライト版（极速版）経路です —— UI を解析するのではなく、同社自身のライト版ページです。**
通常の `GET /s?q=` はアリババの `bixi` 不正検知（風控）で即 `deny` されます（判定文字列に `cloud_ip_bl`、つまりクラウド IP 帯ブラックリストが含まれます）。ただし同一サイトの **`/s/lite` ライト版は別系統のバックエンドで、WAF による遮断がありません**。また `api.m.sm.cn/rest` は JSON ゲートウェイで、`method=` で API を選ぶことができ、急上昇ランキングは構造化データとして直接取得できます。

| パス | 実測 | 説明 |
|---|---|---|
| `GET /s/lite?q=<kw>&page=1..5` | 200、約 500 KB | **使用可**。ライト版検索結果ページ。サーバーサイドレンダリング、WAF なし |
| `GET /s?q=<kw>` | 200、1073 B | アリババの punish ページ。`action=deny`、`cloud_ip_bl` |
| `GET /s?q=<kw>&tomode=center` | 200、1073 B | 同上、遮断される |
| `GET /s/lite?q=<kw>&pn=20` | 200 | パラメータは**無効**。1 ページ目と同じ結果 |
| `GET /s/lite?q=<kw>&page=6` | 200、320 KB | 空ページ（App ダウンロードリンクのみ）。上限は 5 ページ |
| `GET api.m.sm.cn/rest?method=sc.news_top_list&format=json` | 200、23 KB JSON | **使用可**。急上昇ランキング |
| `GET api.m.sm.cn/rest?method=tools.nav&format=json` | 200、977 B JSON | **使用可**。ナビゲーション設定 |
| `GET sugs.m.sm.cn/s?q=` | 200、1077 B | punish ページ。サジェストのサブドメインは遮断 |

---

## 1 · ライト版検索 `GET /s/lite`

### リクエスト方法

```http
GET https://m.sm.cn/s/lite?q=<キーワード>&page=<1..5>
User-Agent: Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36
Referer: https://m.sm.cn/
```

**Cookie も署名も一切不要です。** 初回レスポンスで `sm_sid` / `sm_uuid` / `XSRF-TOKEN` がセットされますが、以降のリクエストで送らなくても通常どおり結果が返ります。

### リクエスト例

```bash
curl -sS 'https://m.sm.cn/s/lite?q=%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97&page=1' \
  -H 'User-Agent: Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36' \
  -o q.html
```

```python
import requests, re
UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/156.0.0.0 Mobile Safari/537.36")
def shenma(kw, page=1):
    h = requests.get("https://m.sm.cn/s/lite",
                     params={"q": kw, "page": page},
                     headers={"User-Agent": UA, "Referer": "https://m.sm.cn/"},
                     timeout=15).text
    total = int((re.search(r'data-total="(\d+)"', h) or [0, 0])[1])
    return total, h
```

### パラメータ

| パラメータ | 必須 | 実測の挙動 |
|---|---|---|
| `q` | はい | キーワード。UTF-8 URL エンコード |
| `page` | いいえ | **唯一有効なページ送りパラメータ**。1–5。`page=6` からは 320 KB の空ページ |
| `pn` / `start` / `p` / `from+size` | — | すべて無効。1 ページ目が返る |

### レスポンス構造

サーバーサイドレンダリングの HTML で、結果コンテナに総数が入ります：

```html
<div id="results" class="c-theme-olympic" data-total="42">
```

`data-total` は**マッチした結果の総数**です（実測では 42、50 の両方を確認）。5 ページ上限の制約を受けます。

1 件分の結果（Quark UI コンポーネント、`qk-` プレフィックス）の実データ：

```html
<div class="qk-title qk-title-size-xl qk-title-clamp-2 ...">
  <div class="qk-title-content">
    <a href="https://baike.baidu.com/item/%E9%87%8F%E5%AD%90%E8%AE%A1%E7%AE%97/11035661"
       class="qk-link-wrapper">
      <div class="qk-title-text-wrapper">
        <div class="qk-title-text qk-font-bold"><em>量子计算</em>-百度百科</div>
      </div>
    </a>
  </div>
</div>
<div class="qk-paragraph qk-color-dark ...">
  <div class="qk-paragraph-content qk-clamp-2">
    <div class="qk-paragraph-value">
      <a href="https://baike.baidu.com/item/..."><div class="qk-paragraph-text">遵循量子力学规律的计算模式</div></a>
    </div>
  </div>
</div>
<span class="qk-tag qk-tag-size-s qk-tag-color-primary ...">百科</span>
```

### フィールド表

| フィールド | 位置 | 説明 |
|---|---|---|
| `title` | `.qk-title-text.qk-font-bold` | タイトル。マッチ語が `<em>` で囲まれるため、タグを剥がす必要あり |
| `url` | 同一ノード内の `<a href>` | リンク先ページ。多くは http(s) の外部サイト |
| `snippet` | `.qk-paragraph-text` | 概要。こちらも `<em>` ハイライト付き |
| `source_type` | `.qk-tag` | 結果タイプのタグ（`百科` など） |
| `site` | `.qk-source-item` | サイト名 |
| `data-total` | `#results` | マッチ総数 |
| `is_ad` | `class` に `cpc-card` / `cpc_img` を含む | 広告スロット。リンクは `m.sm.cn/adclick?disguise_click_url=…`。**必ず除外** |

### 抽出コード

```python
import re, html
TITLE = re.compile(r'<div class="qk-title-text qk-font-bold">(.*?)</div>', re.S)
LINK  = re.compile(r'<a href="(https?://[^"]+)" class="qk-link-wrapper"')
SNIP  = re.compile(r'<div class="qk-paragraph-text">(.*?)</div>', re.S)

def strip(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()

def parse(h):
    ads = h.count('cpc-card')                      # 広告カードが結果コンテナ内にあるため、ブロック単位で除外する
    titles = [strip(x) for x in TITLE.findall(h)]
    links  = [u for u in LINK.findall(h) if 'm.sm.cn/adclick' not in u]
    return titles, links, ads
```

### 罠（注意点）

1. **広告カードが結果に混ざる**：`class="cpc-card cpc_img c-container"`。リンクは `m.sm.cn/adclick?disguise_click_url=<長い暗号文>` を指します。フィルタしないと結果セットが汚染されます。
2. **ハイライトタグ**：タイトルと概要のマッチ語は `<em>` で囲まれます（Bing／Bilibili と同種）。そのままテキストを取るとタグまで取り込みます。
3. **`page` 以外のページ送りパラメータはすべて幻**：`pn`/`start`/`p` を送ってもページは進まず、エラーも出ないため「ページ送り対応」と誤判定しやすいです。
4. **5 ページで頭打ち**：`page≥6` は 320 KB の空ページ（App ダウンロードの導線のみ）を返します。404 ではないので、`qk-title-text` の件数で判断してください。
5. **通常の `/s?q=` は WAF でブロックされる**：判定文字列の `cloud_ip_bl` はクラウドベンダー IP 帯での拒否を意味します。UA を変えても、ブラウザ実装を変えても、`sec-ch-ua` を一式付けても無効で、判定は IP レイヤーで行われます。

---

## 2 · 急上昇ランキング `GET api.m.sm.cn/rest`

神馬には JSON ゲートウェイがあり、`method` パラメータで API を選びます。**サイト全体で最も使いやすい構造化 API です**。

### リクエスト方法

```http
GET https://api.m.sm.cn/rest?method=sc.news_top_list&request_sc=news_top_list&format=json&_chain=default_chain&request_app=news_top_list&q=%E7%A5%9E%E9%A9%AC%E6%96%B0%E9%97%BB&channel_name=sm_hp&start=0&hit=10
```

パラメータのうち結果に影響するのは `method` / `format=json` / `start` / `hit` のみで、残りはフロントエンドが自分で使う計測タグなので**省略できます**：

```bash
curl -sS 'https://api.m.sm.cn/rest?method=sc.news_top_list&format=json&start=0&hit=10'
```

### レスポンス例（実データ、1 件目）

```json
{
  "0": {
    "is_orion": "0",
    "event_type": "general",
    "weight": "1000.0",
    "query": "日本访华代表团鞠躬谢罪",
    "id": "new_85943",
    "index": 1,
    "title": "日本访华代表团鞠躬谢罪",
    "news_title": "我国首次载人登月任务乘组计划公布！…",
    "news_image": "https://cdn.sm.cn/temp/20261031081115-47dpg29qg8nm1yv96t1p7bnpzueo1ob5.png",
    "order_lock": "1",
    "hot_trend": "0"
  },
  "1": { "…": "…" }
}
```

### フィールド表

| フィールド | 型 | 説明 |
|---|---|---|
| key | string | **数値文字列**。配列ではない —— 必ず `list(d.values())` |
| `index` | int | 順位。1 起点 |
| `query` | string | 検索語（そのまま `/s/lite?q=` に連結可） |
| `title` | string | ランキング表示用タイトル |
| `news_title` | string | 関連ニュースのタイトル。`title` より長い場合あり |
| `news_image` | string | 画像。`cdn.sm.cn` の直リンク |
| `weight` | string | ホット値の重み。"1000.0" のような文字列化した浮動小数点 |
| `id` | string | 項目 id。`new_85943` |
| `event_type` | string | `general` などの分類 |
| `hot_trend` | string | 上昇幅マーク。`"0"` はなし |
| `order_lock` | string | 順位固定かどうか。`"1"` で固定 |

> 注意：レスポンス全体は **list ではなく dict** で、キーは "0"、"1"、"2"…。`json.loads()` の後に走査するとキー名を拾ってしまいます。

### その他の使える method

| method | レスポンス | 用途 |
|---|---|---|
| `sc.news_top_list` | 23 KB JSON | 急上昇ランキング |
| `tools.nav` | 977 B JSON | ナビゲーション設定（ニュース／小説などのサブチャンネル `surl` を含む） |
| `policy.index` | 68 B JSON | サービス声明のメタ情報 |
| `search.web` / `web.search` | 0 B | 存在しない。試す価値なし |

---

## 3 · 通常の検索ページが使えない理由

`GET https://m.sm.cn/s?q=天气` は 1073 B の HTML を返し、本文には遷移ボタンが 1 つあるだけです：

```html
<a id="a-link"
   href="https://bixi.alicdn.com/punish/punish:resource:template:baba:fcvsxmqtca_35282882.html
         ?qrcode=SRCrwtzaUrYFsSWCXDEPsQ|auWXtA|vK…
         &action=deny&origin=https%3A%2F%2Fm.sm.cn%3A443%2Fs"></a>
```

`qrcode` 内の `cloud_ip_bl` が判定理由です：**クラウドベンダー IP 帯のブラックリスト**。したがって：

- UA を変える → 無効（判定は UA より前）
- ブラウザ実装を変える → 無効（headless Chrome も同様に拒否）
- `sec-ch-ua` を一式付ける → 無効

この種の遮断は「偽装の抜け穴」ではなく、出口 IP 自体がマークされているものです。ライト版経路が通るのは、別系統のバックエンド（`Userver`）が直接レンダリングし、WAF ルールが掛かっていないためです。

---

## 免責事項

本書は公開アクセス可能な HTTP エンドポイントと実際のレスポンスを記録したもので、相互運用とアクセス可能性の研究を目的とし、クロールツールは含みません。すべてのリクエストは認証を迂回しておらず、アカウントデータにも触れていません。リクエスト頻度は人間の閲覧よりはるかに低く抑え、対象サイトの利用規約と robots の規約を守ってください。API はいつでも変更される可能性があり、本書は可用性を保証するものではありません。
