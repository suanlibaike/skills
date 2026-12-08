#!/usr/bin/env python3
"""上传招标文件并查看填报进度。生成在网站完成，公司资料只用企业知识库。"""

from __future__ import annotations

import argparse
import os
import sys
import uuid
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_BASE = "https://www.suanlibaike.com/api/v1"


def api_base():
    return (os.environ.get("SLBK_API_BASE") or DEFAULT_BASE).rstrip("/")


def api_key():
    return (os.environ.get("SLBK_API_KEY") or "").strip()


def call(method, url, key, data=None, content_type=None, opener=urllib.request.urlopen):
    headers = {"Authorization": "Bearer " + key, "Accept": "application/json"}
    if content_type:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with opener(request, timeout=120) as response:
            raw = response.read()
            disposition = response.headers.get("Content-Disposition", "") if response.headers else ""
            return response.status, raw, disposition
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), ""


def encode_form(fields, files):
    boundary = "slbk" + uuid.uuid4().hex
    chunks = []
    for name, value in fields:
        chunks.append(
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode("utf-8")
        )
    for name, filename, blob in files:
        chunks.append(
            (
                f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{filename}\"\r\n"
                "Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n"
            ).encode("utf-8")
            + blob
            + b"\r\n"
        )
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), "multipart/form-data; boundary=" + boundary


def filename_from(disposition, fallback):
    marker = "filename*=UTF-8''"
    if marker in disposition:
        return urllib.parse.unquote(disposition.split(marker, 1)[1].split(";", 1)[0].strip())
    return fallback


def parse_args(argv):
    parser = argparse.ArgumentParser(description="算力百科招投标")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("companies")
    sub.add_parser("list")
    create = sub.add_parser("create")
    create.add_argument("--file", action="append", required=True)
    create.add_argument("--company-id", default="")
    create.add_argument("--template-id", default="")
    get = sub.add_parser("get")
    get.add_argument("--id", required=True)
    section = sub.add_parser("section")
    section.add_argument("--id", required=True)
    section.add_argument("--section", required=True)
    export = sub.add_parser("export")
    export.add_argument("--id", required=True)
    export.add_argument("--out", default="")
    return parser.parse_args(argv)


def main(argv=None, opener=urllib.request.urlopen):
    options = parse_args(sys.argv[1:] if argv is None else argv)
    key = api_key()
    if not key:
        print("未配置 SLBK_API_KEY", file=sys.stderr)
        return 2
    base = api_base()
    if options.cmd == "companies":
        status, raw, _disp = call("GET", base + "/bids/companies", key, opener=opener)
    elif options.cmd == "list":
        status, raw, _disp = call("GET", base + "/bids", key, opener=opener)
    elif options.cmd == "get":
        status, raw, _disp = call("GET", base + "/bids/" + options.id, key, opener=opener)
    elif options.cmd == "section":
        sid = urllib.parse.quote(options.section, safe="")
        status, raw, _disp = call("GET", base + f"/bids/{options.id}/sections/{sid}", key, opener=opener)
    elif options.cmd == "export":
        status, raw, disposition = call("GET", base + f"/bids/{options.id}/export.docx", key, opener=opener)
        if status >= 400:
            print(raw.decode("utf-8", "replace"), file=sys.stderr)
            return 1
        name = filename_from(disposition, f"bid-{options.id}.docx")
        target = Path(options.out) if options.out else Path(name)
        target.write_bytes(raw)
        print('{"saved": ' + json_string(str(target)) + ', "bytes": ' + str(len(raw)) + "}")
        return 0
    else:
        fields = []
        if options.company_id:
            fields.append(("company_id", options.company_id))
        if options.template_id:
            fields.append(("template_id", options.template_id))
        files = []
        for item in options.file:
            path = Path(item)
            if not path.is_file():
                print(f"找不到文件：{item}", file=sys.stderr)
                return 2
            files.append(("file", path.name.replace('"', ""), path.read_bytes()))
        body, content_type = encode_form(fields, files)
        status, raw, _disp = call("POST", base + "/bids", key, data=body, content_type=content_type, opener=opener)
    text = raw.decode("utf-8", "replace")
    print(text, file=sys.stderr if status >= 400 else sys.stdout)
    return 0 if status < 400 else 1


def json_string(value):
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


if __name__ == "__main__":
    raise SystemExit(main())
