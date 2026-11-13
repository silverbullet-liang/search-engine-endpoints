# QingSearch 轻搜 (qingsearch.com)

**English** · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**Conclusion: the host is unreachable from this vantage point. No endpoint was obtained, and none is recorded here.** Every probe failed at the TCP layer, so there is nothing to reverse-engineer — no HTML, no bundle, no XHR. This page exists to record the negative result precisely, so the next person does not repeat the same eleven probes, and to state the one thing that *is* established: the domain is real, it has a full set of subdomains, and its DNS answers.

**No interface is documented on this page.** Anything invented here would be worse than a blank page.

---

## 1 · Probe results (2026-11-13, China-mainland egress)

### DNS: one address for every host

| Host | A record |
|---|---|
| `qingsearch.com` | `207.56.162.56` |
| `www.qingsearch.com` | `207.56.162.56` |
| `app.qingsearch.com` | `207.56.162.56` |
| `apps.qingsearch.com` | `207.56.162.56` |
| `api.qingsearch.com` | `207.56.162.56` |
| `fanyi.qingsearch.com` | `207.56.162.56` |
| `image.qingsearch.com` | `207.56.162.56` |
| `movie.qingsearch.com` | `207.56.162.56` |
| `news.qingsearch.com` | `207.56.162.56` |
| `video.qingsearch.com` | `207.56.162.56` |
| `emoji.qingsearch.com` | `207.56.162.56` |

The subdomain list itself comes from Certificate Transparency: `https://crt.sh/?q=%25.qingsearch.com&output=json` returned **58 certificates** covering those 11 names. So the product surface implied by the hostnames is: main site, app, translation, image, movie, news, video, emoji — an unusual, clearly consumer-oriented footprint, and evidence the service did exist in a deployable form.

The address block is **`207.56.162.0/24`, announced by AS54801 (Zillion Network Inc., Hong Kong)**; the same address is also visible under AS2914 (NTT) and AS18186 (Nebula Global). Shared hosting IP, not a CDN edge.

### Transport: every port times out, no RST

```bash
$ curl -sS -m 20 -o /dev/null -w '%{http_code} %{size_download}\n' https://www.qingsearch.com/
curl: (28) Connection timed out after 20002 milliseconds
000 0
```

| Probe | Result |
|---|---|
| `https://www.qingsearch.com/` | connect timeout, 0 bytes |
| `https://qingsearch.com/` | connect timeout |
| `http://www.qingsearch.com/` | connect timeout |
| `--resolve :443:207.56.162.56` | timeout (rules out DNS poisoning) |
| `--resolve :80:207.56.162.56` | timeout |
| `curl --http3` | timeout (rules out HTTP/3-only) |
| `openssl s_client -connect 207.56.162.56:443 -servername www.qingsearch.com` | no handshake output, no alert |
| TCP 80 / 443 / 8080 / 8443 / 3000 | all timeout |
| headless Chrome `--dump-dom` (15 s budget) | empty document |

A **timeout** rather than a reset or a refused connection is the diagnostic detail that matters: packets are dropped, not rejected by a listener. Refusal at the TLS layer produced no TLS alert either. Combined, this is either a host-level firewall rule (source-address filtering) or a downed backend whose IP still answers ARP/routing — a `403`/`captcha` would have meant "reachable but guarded", which is what most of the other engines in this repository look like.

### Third-party vantage point: also fails

To rule out a purely local network problem, the URL was submitted to another service's server-side fetcher:

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/extract' \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://www.qingsearch.com/"}'
# HTTP 422
# {"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

Same result for `https://qingsearch.com/`. That fetcher reaches ordinary public sites without trouble (it returned `example.com` in the same session), so the failure is specific to this host.

### Index visibility: not indexed

A web-index query for `qingsearch.com` returned no page belonging to the site — only unrelated dictionary matches (`wingsearch`, `wingsearch2020`). Consistent with a young or de-indexed domain.

---

## 2 · What is *not* claimed

- No endpoint, parameter, header or response field is recorded for QingSearch.
- No claim is made that the service is discontinued. It may be geo-fenced to networks outside this sandbox; the drop-not-reject pattern is consistent with both "down" and "filtered".
- The subdomain names are **not** confirmed to be live routes. A wildcard certificate or a pre-provisioned zone produces exactly this DNS picture with nothing listening.

---

## 3 · If you can reach it, here is the checklist

Run these in order; each one answers a question this page could not.

```bash
# 1. Is it reachable at all from your network? A 200/403 here changes everything.
curl -sS -m 15 -o /dev/null -w '%{http_code} %{size_download} %{content_type}\n' https://www.qingsearch.com/

# 2. What may a generic agent fetch? Read this before writing any client.
curl -sS -m 15 https://www.qingsearch.com/robots.txt

# 3. Is the shell server-rendered or client-rendered?
#    Search the HTML for __NEXT_DATA__ / window.__NUXT__ / self.__next_f.
curl -sS -m 20 https://www.qingsearch.com/ | grep -oE '__NEXT_DATA__|__NUXT__|self\.__next_f|data-server-rendered' | sort -u

# 4. Which bundle owns the search path? List them, then grep for fetch/axios call sites.
curl -sS -m 20 https://www.qingsearch.com/ | grep -oE 'src="[^"]+\.js"' | sort -u
```

Then open the search page with devtools recording, submit a query, and note (a) the XHR URL, (b) whether the response is SSE or JSON, (c) whether any header carries a signature, timestamp or nonce. If an unauthenticated JSON endpoint appears, it belongs in this repository — add it under `qingsearch/` with the same layout as the other engines: conclusion, endpoint table, one section per interface, refusal shapes.

Two conventions used elsewhere in this repo that will save time:

- **Check `robots.txt` before building anything.** Five of the engines here disallow the exact path their own front end uses; that fact goes in `NOTICE.md` regardless of what the endpoint does.
- **Distinguish "guarded" from "broken" in the first probe.** A `403` with a challenge body means reverse the challenge next; a timeout means stop.

---

## 4 · Compliance

Nothing was fetched from this host — no page, no bundle, no robots.txt — so there is no terms-of-service question to answer for this page. When it does become reachable, read `robots.txt` first and record its text verbatim in `NOTICE.md` alongside the other vendors.

---

Unofficial notes, verified 2026-11-13 from a China-mainland egress. Negative result: no interface documented.
