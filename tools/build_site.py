#!/usr/bin/env python3
"""Regenerate index.html from the four-language READMEs.

The site is a single self-contained file: DATA holds every page in every
language, the renderer is 200 lines of plain JS. Nothing is fetched at runtime,
so the file works from disk, from GitHub Pages, and from a file:// URL.

    python3 tools/build_site.py            # writes index.html
    python3 tools/build_site.py --check    # verify only, non-zero on drift

Content rules, so this stays maintainable:

* One source of truth. A page body is the engine's README for that language —
  edit the README, rerun, done. No second copy of the prose.
* Everything the READMEs contain is represented: headings, paragraphs, bullet
  lists, tables, fenced code, block quotes. No silent drops.
* Inline markup handled: `code`, **bold**, [text](href). HTML in the source is
  escaped, not trusted.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LANGS = ["en", "zh-CN", "zh-TW", "ja"]
SUFFIX = {"en": "README.md", "zh-CN": "README.zh-CN.md",
          "zh-TW": "README.zh-TW.md", "ja": "README.ja.md"}

# group key -> ordered engine directories
GROUPS = [
    ("general", ["bing", "baidu", "360", "sogou"]),
    ("vertical", ["shenma", "bilibili", "douyin"]),
    ("ai", ["metaso", "yuanbao", "anysearch", "uapis"]),
    ("keyed", ["bocha", "qingsearch"]),
    ("edu", ["smartedu"]),
]

UI = {
    "en": {
        "sub": "13 platforms · 42 endpoints · verified 2026-10/11",
        "groups": {"general": "General search", "vertical": "Vertical",
                   "ai": "AI search", "keyed": "Keyed & unreachable", "edu": "Education",
                   "meta": "Reference"},
        "toc": "On this page",
        "prev": "Previous", "next": "Next",
        "foot": "Unofficial project · documentation only · no scraping tooling · verified 2026-11-13",
        "theme": "Theme", "repo": "Repository", "menu": "Menu",
        "p_url": "URL", "p_stat": "Status",
        "meta": {"overview": "Overview", "ai": "For LLM use"},
    },
    "zh-CN": {
        "sub": "13 家平台 · 42 个端点 · 2026-10/11 实测",
        "groups": {"general": "通用搜索", "vertical": "垂直站",
                   "ai": "AI 搜索", "keyed": "需密钥与不可达", "edu": "教育",
                   "meta": "参考"},
        "toc": "本页目录",
        "prev": "上一篇", "next": "下一篇",
        "foot": "非官方项目 · 仅记录文档 · 不提供采集工具 · 2026-11-13 实测",
        "theme": "主题", "repo": "仓库", "menu": "菜单",
        "p_url": "地址", "p_stat": "状态",
        "meta": {"overview": "概览", "ai": "给 AI 用"},
    },
    "zh-TW": {
        "sub": "13 家平台 · 42 個端點 · 2026-10/11 實測",
        "groups": {"general": "通用搜尋", "vertical": "垂直站",
                   "ai": "AI 搜尋", "keyed": "需金鑰與不可達", "edu": "教育",
                   "meta": "參考"},
        "toc": "本頁目錄",
        "prev": "上一篇", "next": "下一篇",
        "foot": "非官方專案 · 僅記錄文件 · 不提供擷取工具 · 2026-11-13 實測",
        "theme": "主題", "repo": "倉庫", "menu": "選單",
        "p_url": "位址", "p_stat": "狀態",
        "meta": {"overview": "概覽", "ai": "給 AI 用"},
    },
    "ja": {
        "sub": "13 プラットフォーム · 42 エンドポイント · 2026-10/11 実測",
        "groups": {"general": "汎用検索", "vertical": "垂直系",
                   "ai": "AI 検索", "keyed": "キー必須・到達不可", "edu": "教育",
                   "meta": "リファレンス"},
        "toc": "このページの目次",
        "prev": "前へ", "next": "次へ",
        "foot": "非公式プロジェクト · ドキュメントのみ · 収集ツールは提供しません · 2026-11-13 実測",
        "theme": "テーマ", "repo": "リポジトリ", "menu": "メニュー",
        "p_url": "URL", "p_stat": "状態",
        "meta": {"overview": "概要", "ai": "AI 向け"},
    },
}

TITLE = {
    "bing": "Bing", "baidu": "Baidu", "360": "360 Search", "sogou": "Sogou",
    "shenma": "Shenma", "bilibili": "Bilibili", "douyin": "Douyin",
    "metaso": "Metaso AI", "yuanbao": "Yuanbao", "anysearch": "AnySearch", "uapis": "UAPI Pro",
    "bocha": "Bocha AI", "qingsearch": "QingSearch", "smartedu": "SmartEdu",
}

# Hand-written reference pages. Kept short on purpose: the engines carry the detail.
OVERVIEW = {
    "en": [
        ("p", "Field-tested records of public HTTP endpoints across thirteen platforms. Each engine document states whether it works anonymously, how to call it correctly, and what the field values actually are — including the ones that lie."),
        ("h", "What actually works anonymously"),
        ("ul", [
            "**Web search** — Shenma lite (`/s/lite`, 5 pages), Yuanbao SSR (`/isearch`, 6 pages), AnySearch (`/v1/search`, 10 results, **English queries only**)",
            "**Images** — Bing paging, 360 JSON (85–234 per call), AnySearch `resource.image`",
            "**Suggestions** — Baidu, 360, Bilibili, Douyin, Yuanbao (JSONP + GBK)",
            "**Rankings** — Bilibili 10, Douyin 49, Shenma trending JSON",
            "**Video** — Bilibili search + stream/subtitle via a second script",
            "**AI answers** — Metaso SSE, Yuanbao (question-form queries)",
            "**Page text** — AnySearch `/v1/extract`",
            "**Textbooks** — SmartEdu catalogue shards + public PDF CDN",
        ]),
        ("h", "What does not work — and why it matters"),
        ("ul", [
            "Baidu / 360 / Sogou web result pages are CAPTCHA-walled. Same 200-looking responses, six different refusal shapes — see the per-engine tables.",
            "Bocha answers **401 on both surfaces** (login token on the consumer site, paid key on the open API).",
            "QingSearch never completed a TCP handshake; the page records the probe table and documents **nothing** else.",
        ]),
        ("h", "Three rules learned the hard way"),
        ("ul", [
            "Check `status == 200` and you will misread five of these engines as success — several refusals ship inside a 200 body.",
            "A site's blocking and non-blocking paths are often separate backends: enumerate before concluding \"no endpoint\".",
            "Anonymity belongs to the index, not the endpoint. AnySearch is keyless yet returns court judgments for Chinese queries and IBM for English ones.",
        ]),
        ("note", "No collection tooling, no captcha bypass, no fingerprint spoofing. Read NOTICE.md before use."),
    ],
    "zh-CN": [
        ("p", "十三家平台公开 HTTP 端点的实测记录。每份文档都写清三件事：匿名能不能用、怎么调才对、字段真值是什么——包括那些会骗人的字段。"),
        ("h", "匿名真正能拿到的"),
        ("ul", [
            "**网页搜索**——神马极速版（`/s/lite`，5 页）、元宝 SSR（`/isearch`，6 页）、AnySearch（`/v1/search`，10 条，**仅英文查询**）",
            "**图片**——Bing 分页、360 JSON（单次 85–234 条）、AnySearch 的 `resource.image`",
            "**联想**——百度、360、B站、抖音、元宝（JSONP + GBK）",
            "**榜单**——B站 10 条、抖音 49 条、神马热搜 JSON",
            "**视频**——B站搜索，直链与字幕由二次脚本现取",
            "**AI 答案**——秘塔 SSE、元宝（问句式查询）",
            "**正文**——AnySearch `/v1/extract`",
            "**教材**——智慧教育清单分片 + 公开 PDF CDN",
        ]),
        ("h", "不能用的，以及为什么这件事重要"),
        ("ul", [
            "百度 / 360 / 搜狗的 Web 结果页都有验证码。看起来都是 200 的响应里，藏着六种完全不同的拒绝形态——见各家表格。",
            "博查**两个面都回 401**（消费站要登录 token，开放 API 要付费 key）。",
            "轻搜连 TCP 握手都没完成；那一页只记录探测表，**别的什么都不记**。",
        ]),
        ("h", "踩出来的三条规则"),
        ("ul", [
            "只看 `status == 200` 会把这里五家引擎误判成成功——好几种拒绝就藏在 200 的 body 里。",
            "同一站点的拦与不拦常常是两套后端：下「没接口」的结论之前，先把同站路径枚举一遍。",
            "匿名属于索引而不属于端点。AnySearch 不要密钥，但中文查询返回裁判文书、英文查询返回 IBM。",
        ]),
        ("note", "不提供采集工具、不绕过验证码、不伪造指纹。使用前请读 NOTICE.md。"),
    ],
    "zh-TW": [
        ("p", "十三家平台公開 HTTP 端點的實測紀錄。每份文件都寫清三件事：匿名能不能用、怎麼呼叫才對、欄位真值是什麼——包括那些會騙人的欄位。"),
        ("h", "匿名真正能取得的"),
        ("ul", [
            "**網頁搜尋**——神馬極速版（`/s/lite`，5 頁）、元寶 SSR（`/isearch`，6 頁）、AnySearch（`/v1/search`，10 筆，**僅英文查詢**）",
            "**圖片**——Bing 分頁、360 JSON（單次 85–234 筆）、AnySearch 的 `resource.image`",
            "**聯想**——百度、360、B 站、抖音、元寶（JSONP + GBK）",
            "**榜單**——B 站 10 筆、抖音 49 筆、神馬熱搜 JSON",
            "**影片**——B 站搜尋，直連與字幕由二次腳本現取",
            "**AI 答案**——秘塔 SSE、元寶（問句式查詢）",
            "**正文**——AnySearch `/v1/extract`",
            "**教材**——智慧教育清單分片 + 公開 PDF CDN",
        ]),
        ("h", "不能用的，以及為什麼這件事重要"),
        ("ul", [
            "百度 / 360 / 搜狗的 Web 結果頁都有驗證碼。看起來都是 200 的回應裡，藏著六種完全不同的拒絕形態——見各家表格。",
            "博查**兩個面都回 401**（消費站要登入 token，開放 API 要付費金鑰）。",
            "輕搜連 TCP 握手都没完成；那一頁只記錄探測表，**別的什麼都不記**。",
        ]),
        ("h", "踩出來的三條規則"),
        ("ul", [
            "只看 `status == 200` 會把這裡五家引擎誤判成成功——好幾種拒絕就藏在 200 的 body 裡。",
            "同一站點的攔與不攔常常是兩套後端：下「沒介面」的結論之前，先把同站路徑列舉一遍。",
            "匿名屬於索引而不屬於端點。AnySearch 不要金鑰，但中文查詢回傳裁判文書、英文查詢回傳 IBM。",
        ]),
        ("note", "不提供擷取工具、不繞過驗證碼、不偽造指紋。使用前請讀 NOTICE.md。"),
    ],
    "ja": [
        ("p", "13 プラットフォームの公開 HTTP エンドポイントを実測した記録です。各ドキュメントは 3 点を明示します。匿名で使えるか、正しく呼ぶにはどうするか、フィールドの実際の値は何か——嘘をつくフィールドも含めて。"),
        ("h", "匿名で実際に取れるもの"),
        ("ul", [
            "**Web 検索**——Shenma ライト版（`/s/lite`、5 ページ）、Yuanbao SSR（`/isearch`、6 ページ）、AnySearch（`/v1/search`、10 件、**英語クエリのみ**）",
            "**画像**——Bing のページング、360 JSON（1 回 85〜234 件）、AnySearch の `resource.image`",
            "**サジェスト**——Baidu、360、Bilibili、Douyin、Yuanbao（JSONP + GBK）",
            "**ランキング**——Bilibili 10 件、Douyin 49 件、Shenma トレンド JSON",
            "**動画**——Bilibili 検索。直リンクと字幕は 2 段目のスクリプトで取得",
            "**AI 回答**——Metaso SSE、Yuanbao（疑問文形式のクエリ）",
            "**本文**——AnySearch `/v1/extract`",
            "**教材**——SmartEdu のカタログ分割 + 公開 PDF CDN",
        ]),
        ("h", "使えないもの、そしてそれが重要な理由"),
        ("ul", [
            "Baidu / 360 / Sogou の Web 結果ページは CAPTCHA の内側です。200 に見えるレスポンスの中に 6 種類の拒否形態が隠れています。各エンジンの表を参照してください。",
            "Bocha は**両面とも 401** を返します（消費者向けサイトはログイン token、開放 API は有料キー）。",
            "QingSearch は TCP ハンドシェイクすら完了しませんでした。あのページは探査表だけを記録し、**それ以外は何も記録していません**。",
        ]),
        ("h", "実際に踏んだ 3 つのルール"),
        ("ul", [
            "`status == 200` だけを見ると、ここに収録した 5 つのエンジンを成功と誤認します。拒否のいくつかは 200 の body の中にあります。",
            "同じサイトでも遮断されるパスとされないパスは別のバックエンドであることが多いです。「エンドポイントがない」と結論する前に列挙してください。",
            "匿名性はエンドポイントではなくインデックスの性質です。AnySearch はキー不要ですが、中国語クエリでは裁判文書、英語クエリでは IBM を返します。",
        ]),
        ("note", "収集ツール、captcha 回避、指紋偽装は提供しません。使用前に NOTICE.md をお読みください。"),
    ],
}

AI_PAGE = {
    "en": [
        ("p", "Two machine-readable artifacts exist for models: `api.json` (12 engines / 42 endpoints, with `available`, parameter semantics, field types, paging style and traps) and `llms.txt` (a fifty-line index of what works and where fields lie). Prefer those over scraping this page."),
        ("h", "Calling conventions that matter"),
        ("ul", [
            "**Branch on `code`, not on HTTP status.** AnySearch returns HTTP 200 with `code:-1` for every business error; only `/v1/extract` uses 422.",
            "**Bilibili needs one cookie first.** `GET https://www.bilibili.com/` for `buvid3`, otherwise `/x/web-interface/search/type` answers 412.",
            "**Metaso needs a Cookie it does not check.** `Cookie: tid=<any UUID>`; over-quota arrives as `code:429` inside a 200 SSE stream.",
            "**Shenma: use `/s/lite`.** `/s?q=` is blocked by `cloud_ip_bl`; `page` is the only paging parameter that works.",
            "**Yuanbao data is not in the DOM.** Concatenate `self.__next_f.push([1,\"…\"])` frames, unescape, then brace-match from `{\"base_info\"`.",
            "**Bocha is not usable without a key.** Both surfaces answer 401; do not retry blind.",
            "**QingSearch does not answer.** Do not build a fallback that assumes it will.",
        ]),
        ("h", "Suggested system-prompt fragment"),
        ("code", "When you need web results, prefer anonymously reachable endpoints: Shenma lite for Chinese\nweb search, Yuanbao for AI answers with cited sources, AnySearch for English web results and\nfull-page text. Treat a 200 status as insufficient evidence of success: several engines put\ntheir refusal inside the body. Never fabricate field values; if a field is documented as\nunverified here, say so."),
    ],
    "zh-CN": [
        ("p", "给模型用的机器可读产物有两个：`api.json`（12 引擎 / 42 端点，含 `available`、参数语义、字段类型、翻页方式与坑）和 `llms.txt`（五十行内说清哪些能用、字段哪里会错）。优先读它们，而不是抓这一页。"),
        ("h", "真正影响调用的约定"),
        ("ul", [
            "**按 `code` 分支，不要按 HTTP 状态。** AnySearch 的业务错误一律 HTTP 200 + `code:-1`，只有 `/v1/extract` 用 422。",
            "**B站先取一次 Cookie。** `GET https://www.bilibili.com/` 拿 `buvid3`，否则 `/x/web-interface/search/type` 回 412。",
            "**秘塔需要一个它其实不校验的 Cookie。** `Cookie: tid=<任意 UUID>`；超配额时是 200 的 SSE 流里带 `code:429`。",
            "**神马用 `/s/lite`。** `/s?q=` 被 `cloud_ip_bl` 拦；`page` 是唯一有效的翻页参数。",
            "**元宝的数据不在 DOM 里。** 拼接 `self.__next_f.push([1,\"…\"])` 各帧、反转义，再从 `{\"base_info\"` 做括号配对。",
            "**博查没有密钥就用不了。** 两个面都回 401，不要反复重试。",
            "**轻搜没有应答。** 不要写一个假定它会回应的兜底分支。",
        ]),
        ("h", "可直接粘进 system prompt 的片段"),
        ("code", "需要网页结果时，优先使用匿名可达的端点：中文搜索用神马极速版，要带来源的 AI 答案用元宝，\n英文结果与整页正文用 AnySearch。200 状态不足以证明成功：多家引擎把拒绝写在 body 里。\n不要编造字段值；本仓库标注为「未验证」的字段，就按未验证处理。"),
    ],
    "zh-TW": [
        ("p", "給模型用的機器可讀產物有兩個：`api.json`（12 引擎 / 42 端點，含 `available`、參數語義、欄位型別、翻頁方式與坑）和 `llms.txt`（五十行內說清哪些能用、欄位哪裡會錯）。優先讀它們，而不是抓這一頁。"),
        ("h", "真正影響呼叫的約定"),
        ("ul", [
            "**按 `code` 分支，不要按 HTTP 狀態。** AnySearch 的業務錯誤一律 HTTP 200 + `code:-1`，只有 `/v1/extract` 用 422。",
            "**B 站先取一次 Cookie。** `GET https://www.bilibili.com/` 拿 `buvid3`，否則 `/x/web-interface/search/type` 回 412。",
            "**秘塔需要一個它其實不驗證的 Cookie。** `Cookie: tid=<任意 UUID>`；超配額時是 200 的 SSE 流裡帶 `code:429`。",
            "**神馬用 `/s/lite`。** `/s?q=` 被 `cloud_ip_bl` 攔；`page` 是唯一有效的翻頁參數。",
            "**元寶的資料不在 DOM 裡。** 拼接 `self.__next_f.push([1,\"…\"])` 各幀、反轉義，再從 `{\"base_info\"` 做括號配對。",
            "**博查沒有金鑰就用不了。** 兩個面都回 401，不要反覆重試。",
            "**輕搜沒有回應。** 不要寫一個假定它會回應的備援分支。",
        ]),
        ("h", "可直接貼進 system prompt 的片段"),
        ("code", "需要網頁結果時，優先使用匿名可達的端點：中文搜尋用神馬極速版，要帶來源的 AI 答案用元寶，\n英文結果與整頁正文用 AnySearch。200 狀態不足以證明成功：多家引擎把拒絕寫在 body 裡。\n不要編造欄位值；本倉庫標註為「未驗證」的欄位，就按未驗證處理。"),
    ],
    "ja": [
        ("p", "モデル向けの機械可読な成果物は 2 つあります。`api.json`（12 エンジン / 42 エンドポイント、`available`、パラメータの意味、フィールド型、ページング方式、落とし穴）と `llms.txt`（50 行以内で、何が使えてどこでフィールドが嘘をつくか）です。このページを scraping するより、そちらを読んでください。"),
        ("h", "呼び出しで実際に効く約束"),
        ("ul", [
            "**HTTP ステータスではなく `code` で分岐する。** AnySearch の業務エラーはすべて HTTP 200 + `code:-1` で、4xx を使うのは `/v1/extract` だけです。",
            "**Bilibili は先に Cookie を 1 つ取る。** `GET https://www.bilibili.com/` で `buvid3` を取得しないと、`/x/web-interface/search/type` は 412 を返します。",
            "**Metaso は検証されない Cookie を要求する。** `Cookie: tid=<任意の UUID>`。上限超過は 200 の SSE ストリーム内の `code:429` として届きます。",
            "**Shenma は `/s/lite` を使う。** `/s?q=` は `cloud_ip_bl` で遮断されます。有効なページングは `page` だけです。",
            "**Yuanbao のデータは DOM にない。** `self.__next_f.push([1,\"…\"])` の各フレームを連結して unescape し、`{\"base_info\"` から括弧対応を取ります。",
            "**Bocha はキーなしでは使えない。** 両面とも 401 です。盲目的に再試行しないでください。",
            "**QingSearch は応答しない。** 応答を前提にしたフォールバックを書かないでください。",
        ]),
        ("h", "system prompt に貼れる断片"),
        ("code", "Web の結果が必要なときは、匿名で到達できるエンドポイントを優先してください。中国語検索は Shenma ライト版、\n出典付きの AI 回答は Yuanbao、英語の結果とページ全文は AnySearch です。200 というステータスは成功の証拠に\nなりません。複数のエンジンが拒否を body の中に返します。フィールド値を捏造しないでください。\n本リポジトリで未検証と記されたフィールドは、未検証として扱ってください。"),
    ],
}


# ---------------------------------------------------------------- markdown

def esc_html(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def parse_md(text):
    """Markdown subset -> block list. Tolerant: anything unrecognised becomes a paragraph."""
    text = text.replace("\r\n", "\n")
    lines = text.split("\n")
    out, i = [], 0
    # drop the title line and the language switcher line
    if lines and lines[0].startswith("# "):
        i = 1
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].strip().startswith("**English**") or (
            i < len(lines) and lines[i].strip().startswith("[English]")):
        i += 1
    while i < len(lines) and not lines[i].strip():
        i += 1

    def inline(s):
        s = esc_html(s)
        s = re.sub(r"`([^`]+)`", r"<code class=\"inl\">\1</code>", s)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2" rel="noopener">\1</a>', s)
        return s

    while i < len(lines):
        ln = lines[i]
        st = ln.strip()
        if not st:
            i += 1
            continue

        if st.startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            out.append({"t": "code", "v": "\n".join(buf)})
            continue

        if st == "---":
            i += 1
            continue

        if st.startswith("#"):
            m = re.match(r"(#{2,4})\s+(.*)", st)
            if m:
                level = len(m.group(1))
                out.append({"t": "h" if level <= 2 else "h3", "v": m.group(2).strip()})
            i += 1
            continue

        if st.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?\s*$", lines[i + 1].strip()):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                raw = lines[i].strip()
                if re.match(r"^\|[\s:|-]+\|?\s*$", raw):
                    i += 1
                    continue
                cells = [c.strip() for c in raw.strip("|").split("|")]
                rows.append(cells)
                i += 1
            if rows:
                out.append({"t": "table", "head": rows[0], "rows": rows[1:]})
            continue

        if re.match(r"^[-*]\s+", st):
            items = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                items.append(lines[i].strip()[2:].strip())
                i += 1
            out.append({"t": "ul", "v": items})
            continue

        if st.startswith(">"):
            buf = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                buf.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append({"t": "note", "v": " ".join(buf)})
            continue

        buf = []
        while i < len(lines) and lines[i].strip() and not re.match(
                r"^(#{2,4}\s|\||```|[-*]\s|>)", lines[i].strip()):
            buf.append(lines[i].strip())
            i += 1
        if buf:
            out.append({"t": "p", "v": " ".join(buf)})
        else:
            i += 1
    return out


def extra_blocks(spec):
    out = []
    for item in spec:
        if item[0] == "ul":
            out.append({"t": "ul", "v": item[1]})
        elif item[0] == "code":
            out.append({"t": "code", "v": item[1]})
        else:
            out.append({"t": item[0], "v": item[1]})
    return out


def build_pages():
    pages = {}
    warnings = []
    for lang in LANGS:
        plist = []
        plist.append({"id": "overview", "group": "meta", "title": "Overview",
                      "blocks": extra_blocks(OVERVIEW[lang])})
        plist.append({"id": "ai-usage", "group": "meta", "title": "For LLM use",
                      "blocks": extra_blocks(AI_PAGE[lang])})
        for gkey, dirs in GROUPS:
            for d in dirs:
                f = ROOT / d / SUFFIX[lang]
                if not f.exists():
                    warnings.append(f"missing {f.relative_to(ROOT)}")
                    continue
                blocks = parse_md(f.read_text(encoding="utf-8"))
                if not blocks:
                    warnings.append(f"empty parse {f.relative_to(ROOT)}")
                plist.append({"id": d, "group": gkey, "title": TITLE.get(d, d), "blocks": blocks})
        pages[lang] = plist
    return pages, warnings


# ---------------------------------------------------------------- template

CSS = r"""
:root{
  --bg:#0b0b0c; --panel:#101013; --panel2:#15151a; --line:#24242a; --line2:#31313a;
  --fg:#e8e8e4; --dim:#8b8b95; --dim2:#6b6b74;
  --accent:#e3b341; --ok:#3fb950; --warn:#d29922; --err:#f85149; --info:#58a6ff;
  --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,"Liberation Mono",monospace;
  --sans:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",system-ui,-apple-system,sans-serif;
  --r:3px; --side:264px;
}
html[data-theme="light"]{
  --bg:#f6f6f3; --panel:#fffefb; --panel2:#f0efe9; --line:#dcdad2; --line2:#c6c3b8;
  --fg:#1a1a19; --dim:#5f5f66; --dim2:#86868d;
  --accent:#8a5f00; --ok:#1a7f37; --warn:#8a6100; --err:#c0262b; --info:#0a5fc0;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
html{-webkit-text-size-adjust:100%}
body{
  background:var(--bg); color:var(--fg);
  font:400 14px/1.72 var(--mono);
  -webkit-font-smoothing:antialiased; font-variant-numeric:tabular-nums;
  overflow-x:hidden;
}
::selection{background:var(--accent); color:#000}
a{color:var(--fg); text-decoration:none; border-bottom:1px solid var(--line2)}
a:hover{border-bottom-color:var(--accent); color:var(--accent)}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px}
button{font:inherit; color:inherit; background:none; border:0; cursor:pointer}
code,kbd,pre{font-family:var(--mono)}

/* the document scrolls; the sidebar sticks. no fixed heights anywhere. */
.stage{display:grid; grid-template-columns:var(--side) minmax(0,1fr); align-items:start}
aside#side{
  position:sticky; top:0; height:100vh; display:flex; flex-direction:column;
  border-right:1px solid var(--line); background:var(--panel); z-index:10;
}
.brand{padding:18px 16px 12px; border-bottom:1px solid var(--line); flex:0 0 auto}
.brand b{display:block; font-size:12.5px; letter-spacing:.02em}
.brand span{display:block; font-size:11px; color:var(--dim2); margin-top:4px; line-height:1.5}
nav.side{flex:1 1 auto; overflow-y:auto; overscroll-behavior:contain; padding:8px 8px 20px}
.grp{margin:14px 8px 6px; font-size:10.5px; letter-spacing:.09em; text-transform:uppercase; color:var(--dim2)}
.side a{
  display:flex; gap:8px; align-items:center; padding:6px 10px; border:0; border-radius:var(--r);
  font-size:12.5px; color:var(--dim); line-height:1.5;
}
.side a:hover{background:var(--panel2); color:var(--fg)}
.side a.on{background:var(--panel2); color:var(--fg); box-shadow:inset 2px 0 0 var(--accent)}
.side a .idx{color:var(--dim2); font-size:11px; min-width:16px}
.sidefoot{border-top:1px solid var(--line); padding:10px 12px; display:flex; gap:6px; flex-wrap:wrap; align-items:center; flex:0 0 auto}
.lang{display:flex; border:1px solid var(--line); border-radius:var(--r); overflow:hidden}
.lang button{padding:3px 7px; font-size:11px; color:var(--dim); border-right:1px solid var(--line)}
.lang button:last-child{border-right:0}
.lang button[aria-pressed="true"]{background:var(--accent); color:#000; font-weight:600}
.tool{padding:4px 8px; font-size:11px; color:var(--dim); border:1px solid var(--line); border-radius:var(--r)}
.tool:hover{color:var(--fg); border-color:var(--line2)}

main{min-width:0; display:block}
.wrap{max-width:860px; margin:0 auto; padding:34px 30px 96px}
@media (max-width:640px){.wrap{padding:22px 18px 72px}}

.eyebrow{font-size:11px; color:var(--dim2); letter-spacing:.08em; text-transform:uppercase}
h1{font-size:23px; line-height:1.32; margin:6px 0 10px; letter-spacing:-.01em; font-weight:600}
h2{font-size:15.5px; margin:36px 0 12px; padding-top:14px; border-top:1px solid var(--line); font-weight:600; scroll-margin-top:16px}
h2:first-of-type{border-top:0; padding-top:0; margin-top:26px}
h3{font-size:13.5px; margin:22px 0 8px; color:var(--fg); font-weight:600}
p{margin:0 0 12px; color:#cfcfc9}
html[data-theme="light"] p{color:#33322f}
ul.ul{margin:0 0 14px; padding-left:18px}
ul.ul li{margin:0 0 7px; color:#c9c9c3}
html[data-theme="light"] ul.ul li{color:#33322f}
ul.ul li::marker{color:var(--dim2)}
code.inl{background:var(--panel2); border:1px solid var(--line); border-radius:2px; padding:1px 5px; font-size:12.5px; color:#e8d9a8}
html[data-theme="light"] code.inl{color:#6d4c00}
.note{border-left:2px solid var(--warn); background:var(--panel); padding:10px 13px; margin:0 0 16px; font-size:12.5px; color:var(--dim)}
.code{border:1px solid var(--line); border-radius:var(--r); background:var(--panel); margin:0 0 16px}
.code pre{margin:0; padding:12px 13px; overflow-x:auto; font-size:12.5px; line-height:1.66; tab-size:2; color:#dcdcd6}
html[data-theme="light"] .code pre{color:#2a2a26}
.tw{overflow-x:auto; border:1px solid var(--line); border-radius:var(--r); margin:0 0 16px; background:var(--panel)}
table{border-collapse:collapse; width:100%; font-size:12.5px; min-width:520px}
th,td{text-align:left; vertical-align:top; padding:8px 11px; border-bottom:1px solid var(--line)}
th{color:var(--dim); font-weight:600; font-size:11.5px; letter-spacing:.02em; background:var(--panel2); white-space:nowrap}
tr:last-child td{border-bottom:0}
td code{font-size:12px; color:#e8d9a8}
html[data-theme="light"] td code{color:#6d4c00}

.toc{display:flex; flex-wrap:wrap; gap:6px; margin:0 0 26px}
.toc a{font-size:11.5px; color:var(--dim); border:1px solid var(--line); border-radius:var(--r); padding:3px 8px; max-width:100%}
.toc a:hover{color:var(--accent); border-color:var(--line2)}
.toc b{font-size:11px; color:var(--dim2); letter-spacing:.06em; text-transform:uppercase; align-self:center; margin-right:2px}

.pager{display:flex; gap:10px; align-items:center; margin-top:40px; padding-top:16px; border-top:1px solid var(--line)}
.pager a{font-size:12.5px; color:var(--dim); border:1px solid var(--line); border-radius:var(--r); padding:6px 10px; max-width:46%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap}
.pager a:hover{color:var(--accent); border-color:var(--line2)}
.pager .sp{flex:1 1 auto}
.foot{margin-top:34px; font-size:11px; color:var(--dim2); line-height:1.8}

.mobilebar{display:none; position:sticky; top:0; z-index:12; background:var(--panel);
  border-bottom:1px solid var(--line); padding:8px 12px; gap:8px; align-items:center}
.mobilebar b{font-size:11.5px; flex:1 1 auto; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:var(--dim)}
.scrim{display:none; position:fixed; inset:0; background:rgba(0,0,0,.55); z-index:13}
@media (max-width:900px){
  .stage{grid-template-columns:minmax(0,1fr)}
  aside#side{position:fixed; top:0; left:0; width:min(300px,84vw); height:100vh; transform:translateX(-102%);
    transition:transform .18s ease; box-shadow:14px 0 40px rgba(0,0,0,.4)}
  body.nav-open aside#side{transform:translateX(0)}
  body.nav-open .scrim{display:block}
  .mobilebar{display:flex}
  .wrap{padding-top:20px}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important; animation:none !important}}
"""

JS = r"""
const LANG_KEY='see.lang', THEME_KEY='see.theme', PAGE_KEY='see.page';
const LANGS=['en','zh-CN','zh-TW','ja'];
const STATE={
  lang: localStorage.getItem(LANG_KEY)||'en',
  theme: localStorage.getItem(THEME_KEY)||'dark'
};
if(!DATA[STATE.lang]) STATE.lang='en';

const esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
function inline(s){
  // source blocks are plain text; escape first, then re-apply the three markup forms
  let t=esc(s);
  t=t.replace(/`([^`]+)`/g,'<code class="inl">$1</code>');
  t=t.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');
  t=t.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g,'<a href="$2" rel="noopener">$1</a>');
  return t;
}
const slug=s=>s.toLowerCase().replace(/[^\w\u4e00-\u9fff]+/g,'-').replace(/^-|-$/g,'').slice(0,48);

function blocks(list){
  let seen={};
  const toc=[];
  const html=list.map(b=>{
    if(b.t==='h'){
      let id=slug(b.v)||('s'+toc.length);
      if(seen[id]) id=id+'-'+(++seen[id]); else seen[id]=1;
      toc.push({id,text:b.v});
      return `<h2 id="${id}">${inline(b.v)}</h2>`;
    }
    if(b.t==='h3') return `<h3>${inline(b.v)}</h3>`;
    if(b.t==='p')  return `<p>${inline(b.v)}</p>`;
    if(b.t==='note') return `<div class="note">${inline(b.v)}</div>`;
    if(b.t==='code') return `<div class="code"><pre>${esc(b.v)}</pre></div>`;
    if(b.t==='ul') return `<ul class="ul">${b.v.map(x=>`<li>${inline(x)}</li>`).join('')}</ul>`;
    if(b.t==='table'){
      const head=`<tr>${b.head.map(h=>`<th>${inline(h)}</th>`).join('')}</tr>`;
      const body=b.rows.map(r=>`<tr>${r.map(c=>`<td>${inline(c)}</td>`).join('')}</tr>`).join('');
      return `<div class="tw"><table>${head}${body}</table></div>`;
    }
    return '';
  }).join('\n');
  return {html,toc};
}

const ui=()=>DATA[STATE.lang].ui;
const pages=()=>DATA[STATE.lang].pages;
const findPage=id=>pages().find(p=>p.id===id);
const pageTitle=p=>{
  const m=ui().meta||{};
  if(p.id==='overview') return m.overview||p.title;
  if(p.id==='ai-usage') return m.ai||p.title;
  return p.title;
};

function renderNav(cur){
  const u=ui(), out=[];
  const groups={};
  pages().forEach(p=>{ (groups[p.group]=groups[p.group]||[]).push(p); });
  let n=0;
  for(const g of ['meta','general','vertical','ai','keyed','edu']){
    if(!groups[g]) continue;
    out.push(`<div class="grp">${esc(u.groups[g]||g)}</div>`);
    for(const p of groups[g]){
      n++;
      out.push(`<a href="#/${p.id}" class="${p.id===cur?'on':''}"><span class="idx">${String(n).padStart(2,'0')}</span><span>${esc(pageTitle(p))}</span></a>`);
    }
  }
  document.getElementById('nav').innerHTML=out.join('');
  document.getElementById('brandSub').textContent=u.sub;
}

function render(){
  const id=(location.hash.replace(/^#\/?/,'').split('?')[0]||'overview');
  const page=findPage(id)||findPage('overview');
  const u=ui();
  const {html,toc}=blocks(page.blocks);
  const tocHtml=toc.length>1
    ? `<div class="toc"><b>${esc(u.toc)}</b>${toc.map(t=>`<a href="#${page.id}::${t.id}">${inline(t.text)}</a>`).join('')}</div>`
    : '';
  const list=pages();
  const i=list.findIndex(p=>p.id===page.id);
  const prev=i>0?list[i-1]:null, next=i<list.length-1?list[i+1]:null;
  const pager=`<div class="pager">
    ${prev?`<a href="#/${prev.id}">← ${esc(u.prev)} · ${esc(pageTitle(prev))}</a>`:'<span></span>'}
    <span class="sp"></span>
    ${next?`<a href="#/${next.id}">${esc(u.next)} · ${esc(pageTitle(next))} →</a>`:''}
  </div>`;

  document.getElementById('view').innerHTML=
    `<div class="eyebrow">${esc(u.groups[page.group]||'')} · ${esc(pageTitle(page))}</div>
     <h1>${esc(pageTitle(page))}</h1>
     ${tocHtml}
     ${html}
     ${pager}
     <div class="foot">${esc(u.foot)}</div>`;

  renderNav(page.id);
  document.title = `${pageTitle(page)} · search-engine-endpoints`;
  document.documentElement.lang = STATE.lang;
  localStorage.setItem(PAGE_KEY, page.id);
  localStorage.setItem(LANG_KEY, STATE.lang);
  const mb=document.getElementById('mbTitle'); if(mb) mb.textContent=pageTitle(page);
}

function setLang(l){
  if(!DATA[l]) return;
  STATE.lang=l;
  localStorage.setItem(LANG_KEY,l);
  document.documentElement.lang=l;
  document.querySelectorAll('#lang button').forEach(b=>b.setAttribute('aria-pressed', b.dataset.lang===l));
  render();
  window.scrollTo({top:0,behavior:'auto'});
}

function setTheme(t){
  STATE.theme=t;
  document.documentElement.setAttribute('data-theme',t);
  localStorage.setItem(THEME_KEY,t);
}

/* in-page anchors use #page::heading so the router is not confused */
document.addEventListener('click',e=>{
  const a=e.target.closest('a[href*="::"]');
  if(!a) return;
  e.preventDefault();
  const [,anchor]=a.getAttribute('href').split('::');
  const el=document.getElementById(anchor);
  if(el){ el.scrollIntoView({behavior:'smooth',block:'start'}); history.replaceState(null,'','#/'+a.getAttribute('href').split('#')[1].split('::')[0]); }
});

document.getElementById('lang').addEventListener('click',e=>{
  const b=e.target.closest('button[data-lang]'); if(b) setLang(b.dataset.lang);
});
const toggleTheme=()=>setTheme(document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark');
document.getElementById('themeBtn').addEventListener('click',toggleTheme);
document.getElementById('themeBtn2').addEventListener('click',toggleTheme);

const closeNav=()=>document.body.classList.remove('nav-open');
document.getElementById('navBtn').addEventListener('click',()=>document.body.classList.toggle('nav-open'));
document.getElementById('scrim').addEventListener('click',closeNav);
document.getElementById('nav').addEventListener('click',e=>{ if(e.target.closest('a')) closeNav(); });

window.addEventListener('hashchange',()=>{ render(); window.scrollTo({top:0,behavior:'auto'}); });
setTheme(STATE.theme);
document.querySelectorAll('#lang button').forEach(b=>b.setAttribute('aria-pressed', b.dataset.lang===STATE.lang));
render();
"""

HTML = """<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>search-engine-endpoints · verified search endpoints</title>
<meta name="description" content="Field-tested public HTTP endpoints for thirteen search platforms: Bing, Baidu, 360, Sogou, Shenma, Bilibili, Douyin, Metaso AI, Yuanbao, AnySearch, Bocha AI, QingSearch and the SmartEdu textbook platform. Request shapes, header requirements, real field values and the six shapes of refusal. Four languages: English, Simplified Chinese, Traditional Chinese, Japanese.">
<meta name="color-scheme" content="dark light">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%230b0b0c'/%3E%3Crect x='6' y='9' width='7' height='3' fill='%23e3b341'/%3E%3Crect x='6' y='15' width='14' height='3' fill='%23e6e6e3'/%3E%3Crect x='6' y='21' width='10' height='3' fill='%238f8f97'/%3E%3C/svg%3E">
<style>__CSS__</style>
</head>
<body>
<div class="mobilebar">
  <button class="tool" id="navBtn" aria-label="menu">
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><rect y="2" width="14" height="1.6" fill="currentColor"/><rect y="6.2" width="14" height="1.6" fill="currentColor"/><rect y="10.4" width="14" height="1.6" fill="currentColor"/></svg>
  </button>
  <b id="mbTitle">search-engine-endpoints</b>
  <button class="tool" id="themeBtn2" aria-label="theme">
    <svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="5.2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7 1.8a5.2 5.2 0 0 0 0 10.4z" fill="currentColor"/></svg>
  </button>
</div>
<div class="stage">
  <aside id="side">
    <div class="brand">
      <b>search-engine-endpoints</b>
      <span id="brandSub"></span>
    </div>
    <nav class="side" id="nav" aria-label="documentation"></nav>
    <div class="sidefoot">
      <div class="lang" id="lang" role="group" aria-label="language">
        <button data-lang="en" aria-pressed="true">EN</button>
        <button data-lang="zh-CN" aria-pressed="false">简中</button>
        <button data-lang="zh-TW" aria-pressed="false">繁中</button>
        <button data-lang="ja" aria-pressed="false">日本語</button>
      </div>
      <button class="tool" id="themeBtn" aria-label="theme">
        <svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="5.2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7 1.8a5.2 5.2 0 0 0 0 10.4z" fill="currentColor"/></svg>
      </button>
      <a class="tool" href="https://github.com/silverbullet-liang/search-engine-endpoints" target="_blank" rel="noopener">repo</a>
    </div>
  </aside>
  <main>
    <div class="wrap" id="view"></div>
  </main>
</div>
<div class="scrim" id="scrim"></div>
<script>const DATA=__DATA__;</script>
<script>__JS__</script>
</body>
</html>
"""


def main():
    pages, warnings = build_pages()
    for w in warnings:
        print("warn:", w)
    data = {lang: {"ui": UI[lang], "pages": pages[lang]} for lang in LANGS}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # never let a literal </script> inside the data close the tag early
    blob = blob.replace("</", "<\\/")
    html = (HTML.replace("__CSS__", CSS)
                .replace("__JS__", JS)
                .replace("__DATA__", blob))
    out = ROOT / "index.html"
    if "--check" in sys.argv:
        cur = out.read_text(encoding="utf-8") if out.exists() else ""
        if cur != html:
            print("drift: index.html is not up to date")
            return 1
        print("ok: index.html up to date")
        return 0
    out.write_text(html, encoding="utf-8")
    counts = {lang: (len(pages[lang]), sum(len(p["blocks"]) for p in pages[lang])) for lang in LANGS}
    print("pages/blocks per language:", counts)
    print("index.html", len(html), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
