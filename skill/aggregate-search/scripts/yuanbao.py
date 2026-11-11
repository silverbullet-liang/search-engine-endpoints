#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""元宝搜索（so.qq.com）解析：RSC flight → 结构化结果。

这个站的搜索是纯服务端渲染：GET /isearch 返回 HTML，数据以 Next.js
RSC flight 的形式塞在 self.__next_f.push([1,"..."]) 里。DOM 里看到的是
Suspense 占位，真实内容全在那串 flight 文本中。
"""
import json
import re

FLIGHT = re.compile(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)')

# 命中词的高亮：私用区 U+E40A / U+E40B（与 Bing 的 U+E000 同类）
HL = re.compile(r"[\ue40a\ue40b\ue000\ue001]")


def flight_text(html):
    """把分散的 flight chunk 拼回一条文本。"""
    raw = "".join(FLIGHT.findall(html))
    try:
        return json.loads('"' + raw + '"')
    except Exception:
        return raw


def _object_at(text, i, max_len=3_000_000):
    """从 text[i]=='{' 起做括号配对（考虑字符串与转义），返回完整 JSON 文本。"""
    if i >= len(text) or text[i] != "{":
        return None
    depth, inq, esc = 0, False, False
    for k in range(i, min(len(text), i + max_len)):
        c = text[k]
        if inq:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                inq = False
            continue
        if c == '"':
            inq = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[i:k + 1]
    return None


def answer_block(html):
    """AI 答案型结果：{'base_info': {...}, 'data': {...}}，没有则 None。"""
    t = flight_text(html)
    i = t.find('{"base_info"')
    if i < 0:
        return None
    blob = _object_at(t, i)
    if not blob:
        return None
    try:
        return json.loads(blob)
    except Exception:
        return None


def clean(s):
    return HL.sub("", s or "").strip()


def _top_blocks(t):
    """flight 文本里按深度 0 切出每个顶层 JSON 块（行首可能是 2a:T1f2, 这类前缀）。"""
    depth, inq, esc, start = 0, False, False, None
    for k, c in enumerate(t):
        if inq:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                inq = False
            continue
        if c == '"':
            inq = True
        elif c in "{[":
            if depth == 0:
                start = k
            depth += 1
        elif c in "}]":
            if depth > 0:
                depth -= 1
                if depth == 0 and start is not None:
                    yield t[start:k + 1]
                    start = None


def _walk_docs(node, out, seen, limit):
    """递归收集含 title+url 的 dict（搜狗的搜索结果对象层级不固定）。"""
    if len(out) >= limit:
        return
    if isinstance(node, dict):
        url = node.get("url") or node.get("h5_url") or node.get("baikeUrl") or ""
        title = node.get("title") or node.get("content") or ""
        if isinstance(url, str) and url.startswith("http") and isinstance(title, str) and title:
            if url not in seen:
                seen.add(url)
                out.append({
                    "title": clean(title),
                    "url": url,
                    "snippet": clean(node.get("dynAbstract") or node.get("content")
                                     or node.get("abstract") or "")[:300],
                    "source": (node.get("publisher") or node.get("source") or "") if isinstance(
                        node.get("publisher") or node.get("source"), str) else "",
                    "date": node.get("datetime") or None,
                    "image": "",
                })
        for v in node.values():
            _walk_docs(v, out, seen, limit)
    elif isinstance(node, list):
        for v in node:
            _walk_docs(v, out, seen, limit)


def _docs_from_text(t, limit=200):
    out, seen = [], set()
    for blob in _top_blocks(t):
        if '"title"' not in blob or '"url"' not in blob:
            continue
        try:
            node = json.loads(blob)
        except Exception:
            continue
        _walk_docs(node, out, seen, limit)
        if len(out) >= limit:
            break
    return out


def parse(html):
    """统一解析：返回 {answer, title, sources, docs, related, meta}。"""
    blk = answer_block(html)
    if blk:
        b = blk.get("base_info") or {}
        d = blk.get("data") or {}
        sources = []
        for s in d.get("sup_list") or []:
            url = s.get("sup_url") or ""
            if not url.startswith("http"):
                continue
            sources.append({
                "num": s.get("sup_num"),
                "title": clean(s.get("sup_title")),
                "url": url,
                "source": s.get("sup_source", ""),
                "passage": clean(s.get("sup_passage"))[:400],
                "date": s.get("sup_date") or None,
            })
        docs = []
        for x in ((d.get("extend_docs") or {}).get("doc_list") or []):
            url = x.get("h5_url") or x.get("url") or ""
            if not url.startswith("http"):
                url = "https://so.qq.com/" + url if url.startswith("/") else url
            if not url.startswith("http"):
                continue
            docs.append({
                "title": clean(x.get("content") or x.get("title") or ""),
                "url": url,
                "snippet": clean(x.get("content") or "")[:300],
                "source": ((x.get("source") or {}).get("name")
                           if isinstance(x.get("source"), dict) else ""),
                "date": x.get("datetime") or None,
                "image": x.get("image") or "",
            })
        related = [(q.get("query") or "").strip()
                   for q in ((d.get("extend_queries") or {}).get("query_list") or [])]
        steps = []
        for st in ((d.get("steps") or {}).get("step") or []):
            if st.get("answer_summary_exp"):
                steps.append(clean(re.sub(r"<[^>]+>", "", st["answer_summary_exp"])))
        return {
            "answer": b.get("longanswer") or b.get("shortanswer") or "",
            "title": clean(b.get("title") or ""),
            "sources": sources,
            "docs": docs,
            "related": [r for r in related if r],
            "thinking": "\n".join(steps),
            "meta": {
                "session_id": d.get("session_id"),
                "answer_id": d.get("answer_id"),
                "doc_count": d.get("fake_search_doccnt"),
                "model": d.get("model_type") or (d.get("extra_data") or {}).get("model_name"),
                "elapsed": d.get("gen_time"),
            },
        }
    # 没有 AI 答案：只取网页结果
    t = flight_text(html)
    docs = _docs_from_text(t)
    return {"answer": "", "title": "", "sources": [], "docs": docs,
            "related": [], "thinking": "", "meta": {}}
