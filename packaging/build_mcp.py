#!/usr/bin/env python3
"""打包 WorkBuddy 连接器与豆包插件（OAuth MCP）。

与 packaging/build.py 互不替代：
- build.py      → 现有 Skill ZIP（脚本 + SLBK_API_KEY）
- build_mcp.py  → 连接器 / 插件（远程 MCP + OAuth DCR）
"""

from __future__ import annotations

import json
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
MCP_URL = "https://www.suanlibaike.com/api/v1/mcp"
SCOPES = "slbk.cards slbk.advise slbk.bids"
PRIVACY = "https://www.suanlibaike.com/privacy"
# 豆包商店里 name=suanlibaike 已被 Key 版技能占用；MCP 插件 Skill 用新 id
DOUBAO_SKILL_NAME = "suanlibaike-mcp"
MCP_SERVER_KEY = "suanlibaike"
SKIP_NAMES = {".DS_Store", "__pycache__"}


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def check_icon() -> None:
    if not ICON.is_file():
        fail(f"缺少图标 {ICON}")
    size = ICON.stat().st_size
    if size > 500 * 1024:
        fail(f"图标 {size} 字节，超过 500 KB 上限")
    data = ICON.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        fail("图标不是 PNG")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (512, 512):
        fail(f"图标是 {width}x{height}，需要 512x512")


MCP_SKILL_BODY = """
# 算力百科

通过 MCP 工具查已发布加速卡、按需求选型、上传招标 Word 生成投标稿。显存、算力、价格和公司资质只引用工具返回的结果，不要编造。

服务地址：`https://www.suanlibaike.com/api/v1/mcp`
授权：浏览器登录算力百科完成 OAuth（不要让用户配置 `SLBK_API_KEY` 环境变量）。

## 何时使用

| 用户意图 | 工具 |
| --- | --- |
| 查型号、显存、算力、功耗、厂商、是否国产 | `search_cards`；价格问到时再看返回里的 `prices` |
| 查积分单价 | `get_pricing` |
| 按预算、显存、推理或训练选型 | `advise_card`；未完成用 `get_advise_job` |
| 列出最近选型 | `list_advise_jobs` |
| 招投标：公司列表、上传 Word、进度、章节、导出 | `list_bid_companies`、`create_bid`、`list_bids`、`get_bid`、`get_bid_section`、`export_bid_docx` |
| 改某一段投标正文 | 请用户到 https://www.suanlibaike.com/bid ，不要在对话里改写后当成已保存 |

只问概念、不需要库内数字时，直接回答，不必调工具。

## 授权与错误

- 未连接或令牌失效：提示用户在客户端重新连接算力百科，完成浏览器授权。
- 积分不足、权限不足或业务错误：把工具返回的 `error` 原样告诉用户。
- 不要读取、打印或复述任何访问令牌。

## 回答约定

查卡时列出名称、厂商、显存、FP16、FP8、功耗。选型引用 `primary`、`alternatives`、`reason`、`gap`。招投标先确认公司；导出成功后说明文件名（内容为 base64 时提示用户保存为 `.docx`）。
""".strip()


def skill_markdown(*, skill_name: str, for_doubao: bool) -> str:
    body = MCP_SKILL_BODY
    if for_doubao:
        header = f"""---
name: {skill_name}
description: 查已发布加速卡、按需求选型、上传招标 Word 生成投标稿。数字和公司资质只引用 MCP 工具返回的结果。
version: {VERSION}
author: 算力百科
metadata:
  display_name: 算力百科
  display_description: 查卡、选型、招投标。浏览器授权后通过 MCP 调用，无需填写访问 Key。
  icon: ./assets/icon.png
---
"""
    else:
        header = f"""---
name: {skill_name}
description: 查已发布加速卡、按需求选型、上传招标 Word 生成投标稿。数字和公司资质只引用 MCP 工具返回的结果。
version: {VERSION}
author: 算力百科
---
"""
    return header.rstrip() + "\n\n" + body + "\n"


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def assert_no_secrets(directory: Path) -> None:
    for path in directory.rglob("*"):
        if not path.is_file() or path.suffix not in {".py", ".md", ".json", ".yml", ".yaml", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            stripped = line.strip()
            if "slbk_" not in stripped.lower():
                continue
            if "SLBK_API_KEY" in stripped or "slbk_cli_" in stripped:
                continue
            if "slbk_" in stripped.split("=", 1)[-1]:
                token = stripped.split("slbk_", 1)[-1]
                if len(token) >= 16 and " " not in token[:16] and any(ch.isdigit() for ch in token[:16]):
                    fail(f"{path} 里像是写了真实访问 Key")


def zip_directory(source: Path, archive: Path) -> None:
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for path in sorted(source.rglob("*")):
            if not path.is_file() or path.name in SKIP_NAMES:
                continue
            bundle.write(path, path.relative_to(source).as_posix())


def require_entries(archive: Path, names: list[str]) -> None:
    with zipfile.ZipFile(archive) as bundle:
        have = set(bundle.namelist())
        for name in names:
            if name not in have:
                fail(f"{archive.name} 缺少 {name}")
        if any(item.startswith("../") or item.startswith("/") for item in have):
            fail(f"{archive.name} 含有越界路径")


def build_workbuddy_connector() -> Path:
    root = DIST / "workbuddy-connector"
    if root.exists():
        shutil.rmtree(root)
    skill_dir = root / "skills" / "suanlibaike"
    skill_dir.mkdir(parents=True)

    write_json(
        root / "connector-meta.json",
        {
            "name": "算力百科",
            "name_zh": "算力百科",
            "name_en": "Suanlibaike",
            "description": "Look up accelerator cards, recommend by budget, and draft bids from tender Word files via OAuth MCP.",
            "description_zh": "查已发布加速卡、按预算选型、上传招标 Word 生成投标稿。浏览器授权后使用，无需填写访问 Key。",
            "description_en": "Look up accelerators, recommend a card, and draft bids. Sign in with OAuth; no API key form.",
            "source": "suanlibaike",
            "type": "mcp",
            "version": VERSION,
            "auth_mode": "server-side",
            "minWorkbuddyVersion": "4.24.0",
            "examples_zh": [
                "查一下 H100 的显存和算力",
                "80GB 显存，预算 20 万，做推理，帮我选型",
                "用这份招标文件生成投标稿",
            ],
            "examples_en": [
                "Look up H100 memory and compute",
                "80GB memory, budget 200k CNY, for inference",
                "Draft a bid from this tender Word file",
            ],
            "server_auth": {
                "auth_type": "mcp_oauth",
                "data": {
                    "mcp_oauth": {
                        "server_url": MCP_URL,
                        "scopes": SCOPES,
                    }
                },
            },
        },
    )
    write_json(
        root / "mcp.json",
        {
            "mcpServers": {
                "suanlibaike": {
                    "type": "streamableHttp",
                    "url": MCP_URL,
                    "timeout": 30000,
                }
            }
        },
    )
    shutil.copy2(ICON, root / "icon.png")
    (skill_dir / "SKILL.md").write_text(
        skill_markdown(skill_name="suanlibaike", for_doubao=False), encoding="utf-8"
    )
    assert_no_secrets(root)

    archive = DIST / "suanlibaike-workbuddy-connector.zip"
    zip_directory(root, archive)
    require_entries(
        archive,
        [
            "connector-meta.json",
            "mcp.json",
            "icon.png",
            "skills/suanlibaike/SKILL.md",
        ],
    )
    return archive


def build_doubao_plugin() -> Path:
    root = DIST / "doubao-plugin"
    if root.exists():
        shutil.rmtree(root)
    skill_dir = root / "skills" / DOUBAO_SKILL_NAME
    skill_assets = skill_dir / "assets"
    assets = root / "com.doubao" / "assets"
    skill_dir.mkdir(parents=True)
    skill_assets.mkdir(parents=True)
    assets.mkdir(parents=True)

    # 豆包：displayName/displayDescription 为多语言对象；MCP 展示键须与 mcp.json 一致
    write_json(
        root / "plugin.json",
        {
            "name": "suanlibaike-mcp",
            "version": VERSION,
            "description": "查已发布加速卡、按需求选型、上传招标 Word 生成投标稿。数字和公司资质只引用算力百科返回的结果。",
            "extensions": {
                "com.doubao": {
                    "displayName": {"zh": "算力百科", "en": "Suanlibaike"},
                    "displayDescription": {
                        "zh": "查卡、选型、招投标。浏览器授权后使用，无需填写访问 Key。",
                        "en": "Look up accelerators, recommend a card, and draft bids via OAuth MCP.",
                    },
                    "privacyPolicyUrl": PRIVACY,
                    "icon": "./com.doubao/assets/plugin-icon.png",
                    "mcpServers": {
                        MCP_SERVER_KEY: {
                            "displayName": {"zh": "算力百科", "en": "Suanlibaike"},
                            "displayDescription": {
                                "zh": "查询加速卡参数与计价、按场景选型、上传招标文件生成投标稿。",
                                "en": "Card lookup, pricing, card advise, and bid drafting tools.",
                            },
                            "icon": "./com.doubao/assets/plugin-icon.png",
                        }
                    },
                }
            },
        },
    )
    # Agent Plugins / 豆包：type 必须是 streamable-http（不是 streamableHttp）；勿加未知字段
    write_json(
        root / "mcp.json",
        {
            "$schema": "https://agent-plugins.org/schemas/1.1.0/mcp.schema.json",
            "mcpServers": {
                MCP_SERVER_KEY: {
                    "type": "streamable-http",
                    "url": MCP_URL,
                }
            },
        },
    )
    shutil.copy2(ICON, assets / "plugin-icon.png")
    shutil.copy2(ICON, skill_assets / "icon.png")
    (skill_dir / "SKILL.md").write_text(
        skill_markdown(skill_name=DOUBAO_SKILL_NAME, for_doubao=True), encoding="utf-8"
    )
    assert_no_secrets(root)

    archive = DIST / "suanlibaike-doubao-plugin.zip"
    zip_directory(root, archive)
    require_entries(
        archive,
        [
            "plugin.json",
            "mcp.json",
            f"skills/{DOUBAO_SKILL_NAME}/SKILL.md",
            f"skills/{DOUBAO_SKILL_NAME}/assets/icon.png",
            "com.doubao/assets/plugin-icon.png",
        ],
    )
    return archive


def publish_desktop(paths: list[Path]) -> None:
    try:
        DESKTOP.mkdir(exist_ok=True)
    except OSError as exc:
        print(f"跳过桌面复制：无法创建 {DESKTOP}（{exc}）", file=sys.stderr)
        return
    for source in paths:
        target = DESKTOP / source.name
        try:
            shutil.copy2(source, target)
            print(f"{target}  {target.stat().st_size} bytes")
        except OSError as exc:
            print(f"跳过桌面复制 {target.name}：{exc}", file=sys.stderr)


def main() -> None:
    check_icon()
    DIST.mkdir(parents=True, exist_ok=True)
    connector = build_workbuddy_connector()
    plugin = build_doubao_plugin()
    print(f"{connector}  {connector.stat().st_size} bytes")
    print(f"{plugin}  {plugin.stat().st_size} bytes")
    publish_desktop([connector, plugin, ICON])


if __name__ == "__main__":
    main()
