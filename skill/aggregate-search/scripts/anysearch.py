#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AnySearch（api.anysearch.com）—— 匿名可用，四个端点。

唯一必须记住的一条：**索引跟着查询语言走，不跟 `zone` 走。**

2026-11-13 实测：英文查询返回通用网页索引（IBM / Wikipedia / NIST）；
中文查询落进中文语料库，匿名档下几乎全是裁判文书与 zenodo DOI 记录。
`zone=cn` 与 `zone=intl` 对中文查询没有差别。所以 `web()` 对含中日韩
字符的查询直接返回空 —— 让它进聚合结果只会把裁判文书顶到前面。

图片走 `tag: resource.image`，此时 `content` 字段是图片直链（不是正文摘录）。
正文提取走 `/v1/extract`，失败是 HTTP 422，是这套接口里唯一的 4xx。
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.anysearch.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36")

_CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\u3040-\u30ff\uac00-\ud7af]")


def has_cjk(s):
    return bool(_CJK.search(s or ""))


def _post(path, payload, timeout=15):
    req = urllib.request.Request(
        BASE + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": UA},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"code": -1, "message": body[:200]}


def search(query, max_results=10, tag=None, params=None, zone="intl",
           language=None, timeout=15):
    """原始信封。业务错误一律 HTTP 200 + code:-1，只有 extract 用 4xx。"""
    payload = {"query": query, "zone": zone,
               "max_results": max(1, min(int(max_results or 10), 10))}
    if tag:
        payload["tag"] = tag
    if params:
        payload["params"] = params
    if language:
        payload["language"] = language
    status, data = _post("/v1/search", payload, timeout)
    if data.get("code") != 0:
        raise RuntimeError(f"anysearch {status}: {data.get('message')}")
    return data


def web(query, limit=10, timeout=15, **kw):
    """网页结果。中文查询直接返回空：匿名档的中文语料不可用。"""
    if has_cjk(query):
        return []
    data = search(query, max_results=limit or 10, timeout=timeout)
    out = []
    for r in (data.get("data") or {}).get("results") or []:
        url = (r.get("url") or "").strip()
        if not url:
            continue
        out.append({
            "title": r.get("title") or "",
            "url": url,
            "snippet": r.get("snippet") or "",
            "site": urllib.parse.urlparse(url).netloc,
            "label": "anysearch",
        })
    return out[:limit] if limit else out


def images(query, limit=20, timeout=15, **kw):
    """图片结果。content 是直链；相关性偏松，调用方应自行复核。"""
    data = search(query, max_results=limit or 10, tag="resource.image", timeout=timeout)
    out = []
    for r in (data.get("data") or {}).get("results") or []:
        img = (r.get("content") or "").strip()
        if not img.startswith("http"):
            continue
        page = (r.get("url") or "").strip()
        out.append({
            "title": r.get("title") or "",
            "image": img,
            "thumb": img,
            "url": page,
            "snippet": r.get("snippet") or "",
            "site": urllib.parse.urlparse(page or img).netloc,
        })
    return out[:limit] if limit else out


def extract(url, timeout=30):
    """整页正文。失败抛 RuntimeError（含 extract_failed）。"""
    status, data = _post("/v1/extract", {"url": url}, timeout)
    if data.get("code") != 0:
        raise RuntimeError(f"anysearch extract {status}: "
                           f"{data.get('error_code') or data.get('message')}")
    return data.get("data") or {}
