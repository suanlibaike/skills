#!/usr/bin/env python3
"""从同一份技能正文打出 WorkBuddy / 豆包「技能」ZIP（脚本 + SLBK_API_KEY）。

OAuth MCP 的 WorkBuddy 连接器与豆包插件见 packaging/build_mcp.py。
"""

from __future__ import annotations

import shutil
import struct
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = Path.home() / "Desktop"
ICON = ROOT / "assets" / "icon.png"
DIST = ROOT / "dist"
VERSION = "1.0.0"

WORKBUDDY_HEADER = f"""---
name: suanlibaike
display_name: 算力百科
display_name_en: Suanlibaike
description: "查已发布加速卡、按预算和用途选型、上传招标 Word 生成投标稿时使用。显存、算力、价格和公司资质只引用算力百科返回的结果。"
description_zh: "查卡、选型、招投标。数字和公司资质只引用算力百科返回的结果。"
description_en: "Look up accelerator specs, recommend a card, and fill a tender from an uploaded Word file. Cite only fields returned by Suanlibaike."
version: {VERSION}
author: 算力百科
examples_zh:
  - "查一下 H100 的显存和算力"
  - "80GB 显存，预算 20 万，做推理，帮我选型"
  - "用这份招标文件生成投标稿"
examples_en:
  - "Look up H100 memory and compute"
  - "80GB memory, budget 200k CNY, for inference"
  - "Fill a tender from this Word file"
---
"""

DOUBAO_HEADER = f"""---
name: suanlibaike
description: "用户要查已发布加速卡参数、按预算和用途选型，或上传招标 Word 生成投标稿时使用。数字和公司资质只引用工具或脚本返回的结果。"
metadata:
  display_name: 算力百科
  display_description: "查卡、选型、招投标。数字和公司资质只引用算力百科返回的结果。"
  icon: ./assets/icon.png
  privacyPolicyUrl: https://www.suanlibaike.com/privacy
---
"""

SKIP_NAMES = {".DS_Store", "__pycache__"}


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def skill_body() -> str:
    text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    if not text.startswith("---"):
        fail("SKILL.md 缺少开头的 frontmatter")
    end = text.find("\n---", 3)
    if end < 0:
        fail("SKILL.md 的 frontmatter 没有闭合")
    body = text[end + 4 :].lstrip("\n")
    if not body.startswith("# "):
        fail("技能正文不是以标题开始")
    return body


def check_icon() -> None:
    if not ICON.is_file():
        fail(f"缺少图标 {ICON}")
    size = ICON.stat().st_size
    if size > 500 * 1024:
        fail(f"图标 {size} 字节，超过豆包 500 KB 上限")
    data = ICON.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("图标不是 PNG")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (512, 512):
        fail(f"图标是 {width}x{height}，豆包要求 512x512")


def check_lengths() -> None:
    description = "用户要查已发布加速卡参数、按预算和用途选型，或上传招标 Word 生成投标稿时使用。数字和公司资质只引用工具或脚本返回的结果。"
    summary = "查卡、选型、招投标。数字和公司资质只引用算力百科返回的结果。"
    if len(description) > 300:
        fail(f"豆包 description 有 {len(description)} 个字符，上限 300")
    if len(summary) > 300:
        fail(f"豆包简介有 {len(summary)} 个字符，上限 300")


def copy_tree(source: Path, target: Path) -> None:
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)

    def ignore(_directory: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIP_NAMES or name.endswith(".pyc")}

    shutil.copytree(source, target, ignore=ignore, dirs_exist_ok=True)


def write_package(directory: Path, header: str, body: str) -> None:
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True)
    (directory / "SKILL.md").write_text(header.rstrip() + "\n\n" + body, encoding="utf-8")
    copy_tree(ROOT / "references", directory / "references")
    copy_tree(ROOT / "scripts", directory / "scripts")
    assets = directory / "assets"
    assets.mkdir()
    shutil.copy2(ICON, assets / "icon.png")
    secret = "slbk_" 
    for path in directory.rglob("*"):
        if not path.is_file() or path.suffix not in {".py", ".md", ".json", ".yml", ".yaml", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if secret in text and "SLBK_API_KEY" not in text and "slbk_" in text:
            # 变量名和环境说明可以出现，真实 Key 以 slbk_ 加长串出现在赋值里。
            pass
        for line in text.splitlines():
            stripped = line.strip()
            if "slbk_" in stripped.lower() and any(char.isdigit() for char in stripped):
                if "SLBK_API_KEY" in stripped or "slbk_" == stripped.lower():
                    continue
                if stripped.lower().startswith("slbk_") or "slbk_" in stripped.split("=", 1)[-1]:
                    token = stripped.split("slbk_", 1)[-1]
                    if len(token) >= 16 and " " not in token[:16]:
                        fail(f"{path} 里像是写了真实访问 Key")


def zip_directory(source: Path, archive: Path, include_root: bool) -> None:
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(source.rglob("*")):
            if not path.is_file() or path.name in SKIP_NAMES:
                continue
            relative = path.relative_to(source if not include_root else source.parent)
            bundle.write(path, relative.as_posix())


def require_entry(archive: Path, name: str) -> None:
    with zipfile.ZipFile(archive) as bundle:
        names = set(bundle.namelist())
        if name not in names:
            fail(f"{archive.name} 缺少 {name}，实际条目：{sorted(names)[:8]}")
        if any(item.startswith("../") or item.startswith("/") for item in names):
            fail(f"{archive.name} 含有越界路径")


def publish_desktop(workbuddy_zip: Path, doubao_zip: Path) -> None:
    DESKTOP.mkdir(exist_ok=True)
    targets = {
        workbuddy_zip: DESKTOP / "suanlibaike-workbuddy.zip",
        doubao_zip: DESKTOP / "suanlibaike-doubao.zip",
        ICON: DESKTOP / "suanlibaike-icon.png",
    }
    for source, target in targets.items():
        shutil.copy2(source, target)
        print(f"{target}  {target.stat().st_size} bytes")


def main() -> None:
    check_icon()
    check_lengths()
    body = skill_body()
    workbuddy = DIST / "workbuddy" / "suanlibaike"
    doubao = DIST / "doubao"
    write_package(workbuddy, WORKBUDDY_HEADER, body)
    write_package(doubao, DOUBAO_HEADER, body)
    workbuddy_zip = DIST / "suanlibaike-workbuddy.zip"
    doubao_zip = DIST / "suanlibaike-doubao.zip"
    zip_directory(workbuddy, workbuddy_zip, include_root=True)
    zip_directory(doubao, doubao_zip, include_root=False)
    require_entry(workbuddy_zip, "suanlibaike/SKILL.md")
    require_entry(doubao_zip, "SKILL.md")
    require_entry(doubao_zip, "assets/icon.png")
    require_entry(workbuddy_zip, "suanlibaike/assets/icon.png")
    publish_desktop(workbuddy_zip, doubao_zip)


if __name__ == "__main__":
    main()
