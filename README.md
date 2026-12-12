# search-engine-endpoints

New: **UAPI Pro Search** ([uapis/](uapis/README.md)) — server-side multi-source aggregation with dedupe and reranking, anonymous and key-free. Chinese queries return normal Chinese web results; `limit` is echoed but ignored (25 items in practice).


**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

Field-tested records of public HTTP endpoints across fourteen platforms: **Bing / Baidu / 360 / Sogou** (general web search) + **Bilibili / Douyin / Shenma** (vertical) + **Metaso AI / Yuanbao / AnySearch** (AI search) + **Bocha AI** (keyed API, no anonymous path) + **QingSearch** (host unreachable — recorded as a negative result) + **SmartEdu** (China's national K-12 textbook platform). For each one: whether it works, how to call it correctly, and what the field values actually are.

**Browse online: https://silverbullet-liang.github.io/search-engine-endpoints/** — everything is also a single-file documentation site with parameter tables, headers, request examples and response samples.

All conclusions come from reproducible experiments between 2026-10-25 and 2026-11-13. Method: [bing/method.md](bing/method.md).

> **Unofficial project.** Not affiliated with, authorized by, or endorsed by Microsoft, Baidu, 360, Sogou, Bilibili, ByteDance, Alibaba, Metaso, Tencent, Bocha, AnySearch, QingSearch, or the SmartEdu platform.
> This repository **provides no collection tooling** and no method for bypassing CAPTCHAs, forging fingerprints, or rotating IPs.
> Read [NOTICE.md](NOTICE.md) before use.

---

## Thirteen platforms at a glance

**General search**

| | Bing | Baidu | 360 | Sogou |
|---|---|---|---|---|
| **Web result page** | 200, but page 1 only | 302 CAPTCHA¹ | 302 CAPTCHA | 302 antispider |
| **Image endpoint** | fragment, **pageable** | 200 + `antiFlag` | **200 usable** (cumulative set) | 200 + `forbid` |
| **Suggestions** | usable (HTML/JSON) | **usable** (JSON/JSONP) | **usable** (JSON) | 200 + 0 bytes |
| **Response format** | almost all HTML | JSON | JSON | — |
| **Docs** | [bing/](bing/README.md) | [baidu/](baidu/README.md) | [360/](360/README.md) | [sogou/](sogou/README.md) |

**Vertical, AI and education**

| | Bilibili | Douyin | Shenma | Metaso AI | Yuanbao | SmartEdu |
|---|---|---|---|---|---|---|
| **Content search** | **video search works** (needs buvid3) | 200 + `2483` login required | **lite path works** (`/s/lite`, 5 pages) | **anonymous SSE works** (no key) | **SSR works** (`/isearch`, 6 pages) | **catalogue shards + local filter** (3565 textbooks) |
| **AI answer** | — | — | — | **works** (SSE streaming) | **works** (question-form queries) | — |
| **Suggestions** | **works** (with highlight ranges) | **works** (no signature) | punish script (`sugs` subdomain blocked) | — | **works** (JSONP + GBK) | — |
| **Rankings** | **works** (10 items) | **works** (49 items + heat) | **works** (`api.m.sm.cn/rest` JSON) | — | — | — |
| **Citations** | — | — | — | **works** (30 fields) | **works** (footnoted via `sup_num`) | — |
| **Download links** | — | — | — | — | — | **works** (PDF, public CDN) |
| **Response format** | JSON | JSON | HTML + JSON | SSE + JSON | HTML (RSC flight) | JSON |
| **Docs** | [bilibili/](bilibili/README.md) | [douyin/](douyin/README.md) | [shenma/](shenma/README.md) | [metaso/](metaso/README.md) | [yuanbao/](yuanbao/README.md) | [smartedu/](smartedu/README.md) |

**AI aggregators and the one that would not answer**

| | AnySearch | Bocha AI | QingSearch |
|---|---|---|---|
| **Anonymous** | **yes** — every endpoint | **no** — 401 on both surfaces | **no answer** — TCP timeout |
| **Web search** | **works** (≤10 results) | 401 `Invalid token` / `Invalid API KEY` | — |
| **Image search** | **works** via `tag: resource.image` | behind login | — |
| **Page extract** | **works** (`/v1/extract`) | — | — |
| **Vertical** | 16 domains, tags enumerated by API | — | — |
| **Response format** | JSON (`code` envelope) | SSE (consumer) / Bing-shaped JSON (open API) | none |
| **Docs** | [anysearch/](anysearch/README.md) | [bocha/](bocha/README.md) | [qingsearch/](qingsearch/README.md) |

¹ Baidu's web result page returns 200 with real results in a **real browser**, while curl gets a 302 to a CAPTCHA — same IP, same URL, only the client differs.

What can be reliably obtained anonymously as structured data: images (Bing, 360, AnySearch), suggestions (Baidu, 360, Bilibili, Douyin, Yuanbao), rankings (Bilibili 10, Douyin 49, Shenma trending), video (Bilibili), **web search (Shenma lite 5 pages, Yuanbao 6 pages, AnySearch 10 results — English queries only)**, **page text (AnySearch `/v1/extract`)**, **AI search (Metaso SSE, Yuanbao SSR)**, and **textbook catalogues with direct download links (SmartEdu)**. Baidu / 360 / Sogou web result pages are still CAPTCHA-walled; Bocha answers 401 on both of its surfaces.

---

## Five hard conclusions

**1. Only Bing turns image paging into a "fragment-level endpoint", and only Bing can be reproduced by an external client.**
`/images/async` returns an embeddable HTML fragment; `first` is a 1-based start index. With a session cookie, `first=1 / 36 / 71` yields three non-overlapping batches that align exactly with items 1/36/71 on the page. `imgbf`, `dgState`, `IG`, `SFX` and friends can all be dropped.

**2. Among responses that all "look like 200", there are six completely different kinds of refusal.**

| Shape | Where | Detector |
|---|---|---|
| `302` → CAPTCHA | Baidu `/s`, 360 `/s` | `Location` contains `wappass` / `qcaptcha` |
| `302` → antispider | Sogou `/web` | `Location` contains `/antispider/`, with `antip=` |
| `200` + `antiFlag:1` | Baidu `acjson` | `body["antiFlag"] == 1` |
| `200` + `info:"forbid"` | Sogou `napi` | `body["status"] == 1`, `data` is `null` |
| `200` + punish shell | Shenma `/s?q=` | 1 KB redirect page, `qrcode` carries `cloud_ip_bl` |
| `200` + SSE `code:429` | Metaso `/api/search/chat` | **HTTP 200**, stream contains `{"code":429,"type":"error"}` |

A client that only checks `status == 200` treats every one of these as success.

**3. Within one site, blocking and non-blocking are often two different backends.**
Shenma's `GET /s?q=` is WAF-blocklisted by cloud IP range (`cloud_ip_bl`), while `GET /s/lite?q=` on the same host bypasses the WAF and returns a 500 KB result page; Metaso's web endpoints are anonymous, while its official `/api/v1/search` demands a key. **Whenever you conclude "there is no endpoint", enumerate the site's other paths first.**

**4. None of these endpoints has a version or an SLA.**
Risk-control verdicts shift with egress IP, client fingerprint, and time of day. What works today may 302 tomorrow. Every number here carries a date and an environment — re-test in your own environment before trusting it.

**5. "Works anonymously" is a property of the index, not of the endpoint — and so is "does not work".**

Three new platforms produced three different kinds of "not simply usable":

- **AnySearch** answers every call without a key, yet the answer depends on the language of the query. `quantum computing` returns IBM, Wikipedia and NIST; `量子计算` returns Chinese court judgments, and `zone: cn` vs `zone: intl` makes no difference. The endpoint is fine; the Chinese corpus available to anonymous callers is not.
- **Bocha** has two surfaces and both refuse at the same boundary — `401 Invalid token` on the consumer site, `401 Invalid API KEY` on the open API. There is no unauthenticated path to enumerate.
- **QingSearch** never completed a TCP handshake. Nothing was recorded, because nothing was observable.

So a verdict has to state its corpus and its vantage point, not just a status code. "Anonymous: yes" without "for which queries" is the same mistake as checking `status == 200` and calling it success.


---

## Skill: one call, one JSON

[skill/aggregate-search/](skill/aggregate-search/) wraps eleven of these endpoints into an aggregated search skill. Its difference from typical search wrappers is not "can it search" but **how failures are handled and how results are normalized**:

| Dimension | Typical search wrapper | This skill |
|---|---|---|
| Auth | needs an API key (Serper / Tavily / Bing API), billed per call | all eleven are anonymous web endpoints — **zero key, zero account, zero cost** (Bocha is wired in as an optional keyed engine) |
| Coverage | usually one engine | 11 engines / 6 modalities, concurrent in one call |
| Failure | one source failing fails everything, or an empty array and good luck | **fail-soft**: errors land in `engines[].error`, other engines still return |
| Shape | per-source fields, downstream branches per source | **unified schema**, `rank / score / engine / engines / type` always present |
| Dedup | usually concatenating arrays | URL normalization (drop utm/spm/trailing slash/anchor) + **RRF fusion**, multi-engine hits float up |
| Heterogeneous sources | JSON only, HTML left to you | Shenma's SSR HTML is parsed into the same JSON inside the adapter — `<em>` highlights stripped, ad cards dropped |
| Video | title and link only | cover / description / duration / views in the main result; **direct stream URL and subtitles fetched by a second script**, so the JSON stays small |
| AI search | one blob of text | Metaso returns `answer + thinking + citations[]`, 30 citation fields including `refer_id` (matching footnotes in the body) |
| Dependencies | requests + bs4 + lxml | **standard library only**, runs on Python 3.9+ |
| Debugging | one traceback line | `--fresh` for raw per-engine results, `--debug` with stack traces, `engines[]` reports per-engine timing and errors |

```bash
python3 scripts/search.py "quantum computing"                 # web: shenma + bing
python3 scripts/search.py "cat" --kind image --limit 40        # image: bing + 360
python3 scripts/search.py "quantum computing" --kind bundle    # web + image + video + hot
```

Details: [SKILL.md](skill/aggregate-search/SKILL.md).

## For LLM use

Two machine-readable artifacts, built for models and agents:

| File | Purpose |
|---|---|
| [`api.json`](api.json) | Structured list of 12 engines / 42 endpoints: `available`, parameters, field types, paging style, traps. Readable directly as a tool catalogue |
| [`llms.txt`](llms.txt) | Plain-text index — within fifty lines: what works, what does not, where fields lie |

Online:

- https://silverbullet-liang.github.io/search-engine-endpoints/api.json
- https://silverbullet-liang.github.io/search-engine-endpoints/llms.txt

The site also has an [AI usage page](https://silverbullet-liang.github.io/search-engine-endpoints/#/ai-usage) with instructions you can paste into a system prompt.

## Engine index

### [bing/](bing/README.md) · Bing

The most complete set. The core is [image.md](bing/image.md) (paging contract and stripping experiment) and [session.md](bing/session.md) (detecting two different responses from one URL).

- Microsoft retired the Bing Search APIs on 2025-08-11 ([announcement](https://learn.microsoft.com/lifecycle/announcements/bing-search-api-retirement)), so the endpoints can only be reconstructed from browser behaviour.
- The only paging endpoint with proven `first` semantics, and the only one with a full field dictionary ([fields.md](bing/fields.md)).

### [baidu/](baidu/README.md) · Baidu

`/s` (web), `/search/acjson` (images), `sugrec` + `su` (suggestions).
Highlights: `acjson`'s full parameter set was copied from real browser requests; the hex relationship between `gsm` and `pn` is verifiable; `antiFlag` is the refusal shape most easily mistaken for success.

### [360/](360/README.md) · 360 Search

`/s` (web, CAPTCHA), `image.so.com/j` (images, usable), `sug.so.360.cn/suggest` (suggestions, usable).
Highlights: `list` is a **cumulative set**, not a per-page increment; `pn` is not a page number; `rn` is ignored; many fields are stringified booleans (`"False"`).

### [sogou/](sogou/README.md) · Sogou

All three endpoints are blocked; the document focuses on refusal-shape detection.
Highlight: `/napi` returns 200 + valid JSON + `{"status":1,"info":"forbid","data":null}` — the most well-formed response, and the easiest to mistake for success.

### [bilibili/](bilibili/README.md) · Bilibili

Video search, suggestions and trending — all anonymous.
Highlights: `search/type` plus `main/suggest` / `main/hotword` need no login; video search needs one `buvid3` fetch first; `page_size` caps at 50; `order=pubdate|click` verified. Three field traps (`ketang` mixed in, `<em>` highlighting, `duration` as "minutes:seconds" with unpadded seconds) are documented.

### [douyin/](douyin/README.md) · Douyin

Suggestions and trending work without a signature; content search returns `2483` "please log in first".
Highlights: `word_list` is **49 items** in testing (not a round 50), `position` is 1-based, `hot_value` is an integer heat score.

### [shenma/](shenma/README.md) · Shenma

**Lite search `GET /s/lite?q=&page=1..5` works anonymously** — no cookie, no signature; the ordinary `/s?q=` on the same host is refused with `cloud_ip_bl`. There is also a JSON gateway `api.m.sm.cn/rest`; `method=sc.news_top_list` returns the trending list.
Highlights: `page` is the only working paging parameter (`pn`/`start`/`p` fail silently); hard 5-page cap; `cpc-card` ad cards are mixed into results and must be filtered; the trending response's top level is a dict `{"0":{…}}`, not an array.

### [metaso/](metaso/README.md) · Metaso AI

**Web endpoints work anonymously, no key**: `POST /api/search/chat` returns SSE (reasoning + body), `POST /api/search-result` returns 30-field citations, `GET /api/knowledge/detail/<id>` returns full text.
The only gate is `Cookie: tid=<any UUID>` (generate it yourself). Anonymous calls are rate-limited per IP; when exceeded, HTTP is still 200 and the stream carries `code:429`. The official `/api/v1/search` needs a key — a different thing entirely.

### [yuanbao/](yuanbao/README.md) · Yuanbao Search

`GET /isearch?query=&quick=1` is pure SSR: the data hides in a Next.js **RSC flight** stream (`self.__next_f.push([1,"…"])`) rather than the DOM. Suggestions are JSONP + **GBK** on `sor.html5.qq.com/api/getsug`.
Highlights: AI answers are generated only for question-form queries; `T<hex_len>` lengths are hex byte counts; matched terms are wrapped in private-use characters U+E40A/U+E40B; real paging up to ~6 pages.

### [smartedu/](smartedu/README.md) · SmartEdu (national K-12 textbooks)

**There is no keyword-search API** — the platform ships a static public catalogue and filters in the browser. `version/data_version.json` points at 4 shards (3565 textbooks, ~10 MB each); item details live at `ndrv2/resources/tch_material/details/{id}.json`; download URLs point at `r{n}-ndr-private` which 401s anonymously — **strip `-private` and the same path is public**.
Highlights: `ti_items` is always empty in the catalogue; `global_title` is an i18n dict, `global_keywords` a JSON string; URLs contain Chinese characters and must be percent-encoded; `folder` items are directory prefixes that 403.

### [anysearch/](anysearch/README.md) · AnySearch

Four endpoints, all anonymous: `POST /v1/search`, `POST /v1/extract`, `GET /v1/sub-domains`, `POST /v1/auth/email/register`. A key only raises limits.
Highlights: the corpus follows the **query language**, not `zone` (`quantum computing` → IBM/Wikipedia/NIST; `量子计算` → court judgments); `max_results` is silently clamped to 10; business errors are HTTP 200 with `code:-1`, only `/v1/extract` failures use 422; 16 vertical domains with API-enumerated tags, `resource.image` returns the direct image URL in `content`.

### [bocha/](bocha/README.md) · Bocha AI Search

**No anonymous path.** Consumer site `POST /api/v1/question/msearch?rid=` → `401 Invalid token`; open API `POST https://api.bochaai.com/v1/web-search` → `401 Invalid API KEY`.
Highlights: the consumer SSE stream is documented by `card_type` (`search_question` / `search_tags` / `search_sources` / `search_images` / `search_videos` / `search_answer` / `search_follow` / `search_error`), read statically from the bundle; the open API envelope mirrors Bing's `SearchResponse` (`webPages.value[]`, `totalEstimatedMatches`), so an existing Bing parser nearly drops in; `/v1/rerank` validates `model` **before** the key.

### [qingsearch/](qingsearch/README.md) · QingSearch

**Unreachable.** `207.56.162.56` (AS54801 Zillion Network, Hong Kong), TCP 80/443/8080/8443/3000 all time out, no TLS alert, headless Chrome gets an empty document, and a third-party server-side fetcher fails too.
Highlights: the negative result is recorded with the full probe table and a checklist for whoever can reach it; no interface is documented, deliberately. Certificate Transparency shows 11 subdomains (app / apps / api / fanyi / image / movie / news / video / emoji) behind 58 certificates.


---

## Quick start (offline, no network)

The repo ships sanitized samples and parsers to validate parsing logic:

```bash
python3 examples/parse_images.py samples/async-fragment.html --limit 3
python3 test/test_parse.py
```

`parse_images.py` does exactly two things: send **one** request (or none) and parse. No paging loop, no concurrency, no cookie generation, no fingerprint spoofing.

For real responses, request each endpoint by hand following its document, at a pace you can account for — see [NOTICE.md](NOTICE.md).

---

## Repository layout

```
.
├── index.html      online documentation site (single file, zero deps, GitHub Pages)
├── bing/           Bing: 7 docs (web / image / suggest / related-queries / fields / session / method)
├── baidu/          Baidu: README + web / image / suggest
├── 360/            360: README + web / image / suggest
├── sogou/          Sogou: README + web / image / suggest
├── bilibili/       Bilibili: README (search / suggest / hotword)
├── douyin/         Douyin: README (suggest / hot list)
├── shenma/         Shenma: README (lite search / trending)
├── metaso/         Metaso AI: README (chat SSE / citations / knowledge)
├── yuanbao/        Yuanbao: README (isearch SSR / suggest)
├── smartedu/       SmartEdu: README + scripts/smartedu.py (catalogue search / link extraction)
├── anysearch/      AnySearch: README (search / extract / sub-domains / register)
├── bocha/          Bocha AI: README (consumer SSE / open API, both keyed)
├── qingsearch/     QingSearch: README (unreachable — negative result + probe table)
├── skill/          aggregated search skill (aggregate-search: search.py / bili_detail.py / engines.py / normalize.py / yuanbao.py / anysearch.py)
├── tools/          build_site.py (regenerates index.html from the four-language READMEs)
├── api.json        machine-readable endpoint list (12 engines / 42 endpoints)
├── llms.txt        LLM index
├── examples/       parse_images.py (zero-dependency parser)
├── samples/        sanitized fragment samples
├── test/           offline self-check
├── NOTICE.md       original robots.txt text and copyright statements
└── README.md       this file
```

Every engine document follows the same structure: **request → headers → example → response → fields → limits / traps**.

Each document is available in four languages: `README.md` (English), `README.zh-CN.md`, `README.zh-TW.md`, `README.ja.md`.

---

## Test environment

| Item | Value |
|---|---|
| Period | 2026-10-25 ~ 2026-11-13 |
| Egress | mainland China |
| Client | curl 8.14.1 + Chrome for Testing 156 headless |
| Session | all anonymous (no login, no key) |
| Reproducibility | every number is annotated with its trigger conditions and failure shape |
