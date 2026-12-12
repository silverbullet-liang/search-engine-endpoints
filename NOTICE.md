# NOTICE

**English** · [简体中文](NOTICE.zh-CN.md) · [繁體中文](NOTICE.zh-TW.md) · [日本語](NOTICE.ja.md)

This is not legal advice. It is the line this repository draws for itself, plus the primary evidence for where that line sits. Assess your own jurisdiction and the target sites' terms before using anything here.

---

## 1. What this is

What this repository records are **facts about publicly observable HTTP endpoints**: paths, parameter names, parameter semantics, response shapes. That kind of record is descriptive research into publicly reachable interfaces — the stuff of interoperability work, accessibility tooling, search-visibility research, and attack-surface mapping in security reviews.

It is **not**: an official SDK, a substitute for any vendor's API, a data supplier, a crawler framework, or a collection tool.

Scope of the licence: the **prose and example code** here are MIT (see [LICENSE](LICENSE)). The search results those endpoints return are **not** in this repository — rights belong to the source sites and the search companies. Nothing here resells or redistributes that content.

## 2. What the sites themselves say

### 2.1 `robots.txt` — the four original engines

**All four answer `User-agent: *` with a prohibition or a restriction on their search endpoints.** That is the starting condition for everything else in this repository.

| Site | `User-agent: *` block | Relation to endpoints recorded here |
|---|---|---|
| `www.bing.com` | `Disallow: /search`, `/images/async?`, `/images/search?`, `/th?`, `/api/` … | Covers every search endpoint |
| `www.baidu.com` | `Disallow: /` | Whole site |
| `image.baidu.com` | `Disallow: /` | Whole site (named crawlers get `Allow: /`) |
| `www.so.com` | `Disallow: /s`, `/link`, `/brw` | Covers web search |
| `image.so.com` | `Disallow: /j?`, `/i?`, `/z?`, `/zv?`, `/zj?` | Covers the image endpoint |
| `www.sogou.com` | `Disallow: /` | Whole site |
| `pic.sogou.com` | Allowlist: six directories open, everything else `Disallow` (including `/napi`) | Covers the image endpoint |

Original text as served:

```
# www.bing.com
User-agent: *
Disallow: /search
Disallow: /images/async?
Disallow: /images/search?
Disallow: /th?
Disallow: /api/

# www.baidu.com / image.baidu.com
User-agent: *
Disallow: /

# www.so.com
User-agent: *
Disallow: /s
Disallow: /link
Disallow: /brw

# image.so.com
User-agent: *
Disallow: /j?
Disallow: /i?
Disallow: /z?
Disallow: /zv?
Disallow: /zj?

# www.sogou.com
User-agent: *
Disallow: /
```

#### 2.1.1 A counter-intuitive fact

360's `image.so.com/j` is the one endpoint among the four that returns structured image data directly (124 KB per call, 38 fields) — and it is precisely the one named in `Disallow: /j?`.

**Technical reachability and permission are different things.** This repository records the former; it does not claim the latter as a justification.

### 2.2 The three platforms added in 2026-11

All three checked on 2026-11-13.

**AnySearch — explicitly permissive.**

```
# https://www.anysearch.com/robots.txt  (200)
User-Agent: *
Allow: /
Allow: /docs
Allow: /pricing
Disallow: /console$
Disallow: /console?
Disallow: /console/
```

`Allow: /` for wildcard agents; only the console is closed. The vendor also ships its own open-source client (`github.com/anysearch-ai/anysearch-skill`, Apache-2.0) that documents anonymous access and the same endpoints recorded here. This page therefore documents a contract the vendor publishes, verified against live responses.

**Bocha AI — mixed, and both halves are consistent with this repository's line.**

```
# https://open.bochaai.com/robots.txt  (200)
User-agent: *
Allow: /
Disallow: /dashboard
Disallow: /login
Disallow: /api-keys
…                                    # console paths only
```

The documentation host allows crawling and closes only its account console. `bocha.cn/robots.txt` and `api.bochaai.com/robots.txt` both return 404 — no robots file exists. Nothing here circumvents the key: the recorded facts are refusal shapes and a contract shape, and the repository does not offer a way around `401`.

**QingSearch — nothing was fetched.** The host never completed a TCP handshake, so no page, bundle or `robots.txt` was retrieved. There is no terms question to answer for that page, and no interface is documented there.

### 2.3 The copyright notice in RSS output

`/search?format=rss` carries this text (verbatim, unmodified):

> 版权所有 © 2026 Microsoft。保留所有权利。不得以任何方式或出于任何目的使用、复制或传输这些 XML 结果，除非出于个人的非商业用途在 RSS 聚合器中呈现必应结果。对这些结果的任何其他使用都需要获得 Microsoft Corporation 的明确书面许可。一经访问此网页或以任何方式使用这些结果，即表示您同意受上述限制的约束。

That is stricter than `robots.txt`: it restricts **use, copying and transmission of the content itself**, not only crawling. Consequently:

- This repository **does not distribute search result content**. Samples under `samples/` are trimmed structural examples with field values replaced by `example.com` / placeholders.
- Storing RSS results, redistributing them, feeding them to third parties, or shipping them inside a commercial product requires Microsoft's written permission — this repository does not support such use.

### 2.4 Terms of service

Each service is governed by its own terms: the Microsoft Services Agreement, Baidu's user agreement, 360's service agreement, Sogou's service agreement, and the equivalent terms of the platforms added later. Such terms commonly prohibit automated access, circumvention of technical measures, and unreasonable load.

This repository **does not quote those terms clause by clause** — terms get rewritten, and a quotation ages into misinformation. Use the current version published by each vendor.

## 3. What this repository does not do

The following are **out of scope**, and no document here explains how to do them:

1. **Bulk or continuous** harvesting of search results.
2. **Bypassing** any human-verification challenge, risk-control check or access restriction. Every refusal shape observed in these documents falls under this heading: `vcf.bing.com/bd/verify`, `status=bdvexc`, `wappass` CAPTCHA, `qcaptcha`, `/antispider/`, `antiFlag`, `info:"forbid"`, Bocha's `401`.
3. **Forging client fingerprints** (TLS/HTTP2, browser) to change how the server treats the request.
4. **Rotating IPs / proxy pools** to evade per-origin quotas or blocks.
5. **Redistributing** result content, images, or the third-party link sets inside them.
6. Using the endpoints as a **substitute for a commercial licence** in production.

Items 2–4 matter most: statements such as "web search paging does not work for outside clients" or "the image endpoint returns forbid" are **conclusions**, not obstacles awaiting a solution. This repository offers no method to defeat them and does not discuss one in issues.

## 4. Realistic risks a reader should know

- Endpoints have no version and no SLA. Every number in these documents carries a test date; past a few weeks it may be stale.
- Servers can return a degraded page or an empty body without warning, and those refusals **look like success** (HTTP 200): see the refusal-shape tables per engine.
- Risk-control verdicts depend on egress IP. The same code can give opposite results from different networks — Sogou's block page prints the IP it saw.
- Building a product on these endpoints means betting availability on a third party that explicitly does not welcome automated access. That is a liability, not an architecture.

## 5. Trademarks

"Bing" and "Microsoft" are trademarks of Microsoft Corporation; "百度" of Beijing Baidu Netcom Science Technology; "360" of Qihoo 360; "搜狗" of Beijing Sogou Technology; "Bocha" of its respective owner; "AnySearch" and "QingSearch" likewise.

These names are used **referentially** — to say what is being recorded. No logos are used, and no affiliation, sponsorship or endorsement is implied.

## 6. Takedown

If a rights holder believes content here infringes, open an issue naming the file and the reason. The maintainer will remove the material after verification.

## 7. robots policy of UAPI Pro Search

`https://uapis.cn/robots.txt` declares `Disallow: /api/` for `User-agent: *` while allowing documentation pages. This repository documents `/api/v1/search/*` as **explicitly called APIs**, not as a site crawl. Integrators must respect fair use and guest credit limits. Key excerpt:

```
User-agent: *
Allow: /
Allow: /api/llms.txt
Disallow: /api/
Disallow: /dashboard/
Disallow: /editor/
Disallow: /console/
```
