#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把本地文件作为“存储附件”挂到 Zotero 条目（Zotero 本地 API）。

用法：
  uvx --from cnki-mcp python zotero_attach.py --parent <条目key> --file ./paper.pdf --title "Full Text PDF"
"""
import argparse
import hashlib
import json
import mimetypes
import os
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:23119/api/users/0"
AUTH = "http://127.0.0.1:23119/api/local/authorize"
CONF = Path.home() / ".cnki-cdu" / "zotero.json"


def server_id():
    req = urllib.request.Request(BASE + "/items?limit=1&format=json")
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.headers.get("Zotero-Server-ID")


def api_key(sid):
    if CONF.exists():
        d = json.loads(CONF.read_text())
        if d.get("server_id") == sid and d.get("api_key"):
            return d["api_key"]
    body = json.dumps({"appName": "cnki-cdu"}).encode()
    req = urllib.request.Request(
        AUTH, data=body,
        headers={"Content-Type": "application/json", "Zotero-Server-ID": sid},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        key = json.loads(r.read())["key"]
    CONF.parent.mkdir(parents=True, exist_ok=True)
    CONF.write_text(json.dumps({"server_id": sid, "api_key": key}))
    return key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parent", required=True, help="父条目 key")
    ap.add_argument("--file", required=True)
    ap.add_argument("--title", default="Full Text PDF")
    a = ap.parse_args()

    path = Path(a.file).expanduser()
    if not path.exists():
        raise SystemExit("文件不存在: %s" % path)
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    sid = server_id()
    key = api_key(sid)
    H = {"Zotero-API-Key": key, "Zotero-Server-ID": sid}

    def post_json(url, data):
        req = urllib.request.Request(
            url, data=json.dumps(data, ensure_ascii=False).encode(),
            headers={**H, "Content-Type": "application/json"}, method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return json.loads(raw) if raw else None

    def post_form(url, params, extra=None):
        h = {**H, "Content-Type": "application/x-www-form-urlencoded"}
        if extra:
            h.update(extra)
        req = urllib.request.Request(
            url, data=urllib.parse.urlencode(params).encode(), headers=h, method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read()
            return json.loads(raw) if raw else None

    res = post_json(BASE + "/items", [{
        "itemType": "attachment", "linkMode": "imported_file",
        "parentItem": a.parent, "title": a.title,
        "filename": path.name, "contentType": ctype, "collections": [],
    }])
    att = list(res["successful"].values())[0]["key"]
    md5 = hashlib.md5(path.read_bytes()).hexdigest()
    auth = post_form(
        BASE + "/items/%s/file" % att,
        {
            "md5": md5, "filename": path.name,
            "filesize": str(path.stat().st_size),
            "mtime": str(int(path.stat().st_mtime * 1000)),
            "contentType": ctype,
        },
        {"If-None-Match": "*"},
    )
    if not auth.get("exists"):
        req = urllib.request.Request(
            auth["url"], data=path.read_bytes(),
            headers={**H, "Content-Type": ctype}, method="POST",
        )
        urllib.request.urlopen(req, timeout=120).read()
        post_form(BASE + "/items/%s/file" % att, {"upload": auth["uploadKey"]},
                  {"If-None-Match": "*"})
    print("OK", att)


if __name__ == "__main__":
    main()
