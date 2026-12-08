#!/usr/bin/env python3
"""查询算力百科已发布加速卡。只请求 /api/v1/cards，不读取 Key 以外的本地数据。"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_BASE = "https://www.suanlibaike.com/api/v1"


def api_base():
    return (os.environ.get("SLBK_API_BASE") or DEFAULT_BASE).rstrip("/")


def api_key():
    return (os.environ.get("SLBK_API_KEY") or "").strip()


def build_url(options):
    pairs = []
    for name, value in (
        ("q", options.q),
        ("domestic", options.domestic),
        ("memory_gb_min", options.memory_gb_min),
        ("fp16_tflops_min", options.fp16_min),
        ("fp8_tflops_min", options.fp8_min),
        ("vendor", options.vendor),
        ("limit", options.limit),
    ):
        if value is None or value == "":
            continue
        pairs.append((name, str(value)))
    if not any(name != "limit" for name, _value in pairs):
        raise ValueError("请至少提供型号或一项筛选")
    return api_base() + "/cards?" + urllib.parse.urlencode(pairs)


def fetch(url, key, opener=urllib.request.urlopen):
    request = urllib.request.Request(
        url,
        headers={"Authorization": "Bearer " + key, "Accept": "application/json"},
    )
    try:
        with opener(request, timeout=60) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def parse_args(argv):
    parser = argparse.ArgumentParser(description="查询算力百科已发布加速卡")
    parser.add_argument("--q", default="", help="型号或关键词")
    parser.add_argument("--domestic", choices=("1", "0", "true", "false"), default=None)
    parser.add_argument("--memory-gb-min", dest="memory_gb_min", default=None)
    parser.add_argument("--fp16-min", dest="fp16_min", default=None)
    parser.add_argument("--fp8-min", dest="fp8_min", default=None)
    parser.add_argument("--vendor", default="")
    parser.add_argument("--limit", default=None)
    return parser.parse_args(argv)


def main(argv=None, opener=urllib.request.urlopen):
    options = parse_args(sys.argv[1:] if argv is None else argv)
    key = api_key()
    if not key:
        print("未配置 SLBK_API_KEY", file=sys.stderr)
        return 2
    try:
        url = build_url(options)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    status, body = fetch(url, key, opener=opener)
    stream = sys.stdout if status < 400 else sys.stderr
    print(body, file=stream)
    return 0 if status < 400 else 1


if __name__ == "__main__":
    raise SystemExit(main())
