#!/usr/bin/env python3
"""国家中小学智慧教育平台 · 电子教材检索与直链提取（匿名，无需登录）

数据链路：
  version/data_version.json  ->  urls[]（4 个分片，共 3565 条全量清单）
  清单条目                    ->  本地按 tag_name / 标题筛选（平台无关键词搜索 API）
  details/{id}.json          ->  ti_items[].ti_storages（private 域，替换为公开 r*-ndr 域）

用法：
  python3 smartedu.py index                 # 刷新本地清单缓存
  python3 smartedu.py search 数学 八年级     # 关键词检索
  python3 smartedu.py search 语文 --stage 小学 --limit 30
  python3 smartedu.py link <contentId>      # 取该教材全部文件直链
  python3 smartedu.py link <contentId> --check   # 并实测 HTTP 状态
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/156.0.0.0",
      "Referer": "https://basic.smartedu.cn/"}
VERSION = "https://s-file-1.ykt.cbern.com.cn/zxx/ndrs/resources/tch_material/version/data_version.json"
DETAIL = "https://s-file-1.ykt.cbern.com.cn/zxx/ndrv2/resources/tch_material/details/{}.json"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache_index.json")


def _get(url, timeout=60):
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?&=%,-"), headers=UA)
    return urllib.request.urlopen(req, timeout=timeout).read()


def _json(url, timeout=60):
    return json.loads(_get(url, timeout))


def _zh(v):
    """{'zh-CN': '...'} 或裸字符串 → str"""
    if isinstance(v, dict):
        return v.get("zh-CN") or next(iter(v.values()), "")
    return v or ""


def _slim(row):
    tags = [t.get("tag_name", "") for t in (row.get("tag_list") or [])]
    return {"id": row["id"], "title": _zh(row.get("global_title")),
            "tags": tags, "time": (row.get("update_time") or "")[:10]}


def build_index(force=False):
    if os.path.exists(CACHE) and not force:
        return json.load(open(CACHE, encoding="utf-8"))
    parts = _json(VERSION)["urls"].split(",")
    with ThreadPoolExecutor(len(parts)) as pool:
        rows = [r for chunk in pool.map(_json, parts) for r in chunk]
    index = [_slim(r) for r in rows]
    json.dump(index, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    return index


def cmd_index(args):
    idx = build_index(force=True)
    print(json.dumps({"count": len(idx), "cache": CACHE}, ensure_ascii=False))


def cmd_search(args):
    idx = build_index()
    words = [w for w in args.words if w]
    out = []
    for it in idx:
        blob = it["title"] + " " + " ".join(it["tags"])
        if all(w in blob for w in words) and (not args.stage or args.stage in it["tags"]):
            out.append(it)
    out.sort(key=lambda x: (-len(x["tags"]), x["title"]))
    total = len(out)
    out = out[: args.limit]
    if args.links:
        for it in out:
            it["files"] = _files(it["id"])
    print(json.dumps({"total": total, "shown": len(out), "items": out},
                     ensure_ascii=False, indent=2 if args.pretty else None))


def _files(cid):
    d = _json(DETAIL.format(cid))
    files = []
    for it in d.get("ti_items") or []:
        urls = [u.replace("-ndr-private.", "-ndr.") for u in (it.get("ti_storages") or [])]
        files.append({"format": it.get("ti_format"), "size": it.get("ti_size"),
                      "source": it.get("ti_is_source_file"), "url": urls[0] if urls else "",
                      "mirrors": urls[1:]})
    return {"title": _zh(d.get("global_title")), "files": files}


def cmd_link(args):
    res = _files(args.content_id)
    if args.check:
        for f in res["files"]:
            if not f["url"]:
                f["status"] = 0
                continue
            try:
                req = urllib.request.Request(urllib.parse.quote(f["url"], safe=":/?&=%,-"), headers=UA, method="HEAD")
                r = urllib.request.urlopen(req, timeout=30)
                f["status"] = r.status
                f["content_type"] = r.headers.get("Content-Type")
            except Exception as e:
                f["status"] = getattr(e, "code", -1)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description="国家中小学智慧教育平台 电子教材检索")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("index", help="刷新全量清单缓存")
    s.set_defaults(func=cmd_index)

    s = sub.add_parser("search", help="检索教材（关键词全部命中）")
    s.add_argument("words", nargs="+", help="关键词，可多个（与关系）")
    s.add_argument("--stage", help="学段/年级过滤，如 小学 / 初中 / 高中 / 八年级")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--links", action="store_true", help="同时取每个教材的文件直链")
    s.add_argument("--pretty", action="store_true")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("link", help="取指定教材的文件直链")
    s.add_argument("content_id")
    s.add_argument("--check", action="store_true", help="实测 URL 可用性")
    s.set_defaults(func=cmd_link)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
