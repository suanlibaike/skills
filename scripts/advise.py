#!/usr/bin/env python3
"""提交选型需求并等待网站返回推荐。只请求 /api/v1/advise。"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

DEFAULT_BASE = "https://www.suanlibaike.com/api/v1"


def api_base():
    return (os.environ.get("SLBK_API_BASE") or DEFAULT_BASE).rstrip("/")


def api_key():
    return (os.environ.get("SLBK_API_KEY") or "").strip()


def call(method, url, key, payload=None, opener=urllib.request.urlopen):
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Authorization": "Bearer " + key, "Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with opener(request, timeout=60) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="算力百科选型")
    parser.add_argument("--text", default="", help="选型需求")
    parser.add_argument("--id", default="", help="已有任务编号，只查询不新建")
    parser.add_argument("--regenerate", action="store_true")
    parser.add_argument("--wait", type=int, default=None, help="等待秒数。新建默认 90，仅查询默认 0")
    return parser.parse_args(argv)


def main(argv=None, opener=urllib.request.urlopen, sleep=time.sleep):
    options = parse_args(sys.argv[1:] if argv is None else argv)
    key = api_key()
    if not key:
        print("未配置 SLBK_API_KEY", file=sys.stderr)
        return 2
    creating = not options.id
    if creating and len(options.text.strip()) < 2:
        print("请写下选型需求", file=sys.stderr)
        return 2
    wait = 90 if options.wait is None and creating else (options.wait or 0)
    if creating:
        status, body = call(
            "POST",
            api_base() + "/advise",
            key,
            {"text": options.text.strip(), "regenerate": bool(options.regenerate)},
            opener=opener,
        )
    else:
        status, body = call("GET", api_base() + "/advise/" + options.id, key, opener=opener)
    if status >= 400:
        print(body, file=sys.stderr)
        return 1
    deadline = time.monotonic() + max(wait, 0)
    while wait:
        try:
            current = json.loads(body)
        except json.JSONDecodeError:
            break
        if current.get("status") in ("done", "failed") or not current.get("id"):
            break
        if time.monotonic() >= deadline:
            break
        sleep(2)
        status, body = call("GET", api_base() + "/advise/" + str(current["id"]), key, opener=opener)
        if status >= 400:
            print(body, file=sys.stderr)
            return 1
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
