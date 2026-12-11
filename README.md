# 算力百科 Skills

## About

算力百科（Suanlibaike）面向加速卡选型与招投标场景：在豆包、WorkBuddy 等客户端里查已发布卡参数、按预算与用途推荐方案，并上传招标 Word 生成投标稿。显存、算力、价格和公司资质只引用算力百科返回的结果，不编造。

源码：https://github.com/suanlibaike/skills  
服务：https://www.suanlibaike.com  
隐私：https://www.suanlibaike.com/privacy

## 能做什么

| 能力 | 积分 |
| --- | --- |
| 查卡：型号、显存、算力、功耗、厂商、是否国产 | 有结果扣 1 分，同一筛选不重复扣 |
| 选型：按预算、显存、推理或训练推荐 | 选出方案扣 1 分，同一需求不重复扣 |
| 招投标：上传可编辑 Word，用企业知识库生成投标稿 | 生成成功扣 20 分，同一份文件不重复扣 |

逐段改写仍在 [AI 招投标](https://www.suanlibaike.com/bid) 完成。公司资料在 [企业知识库](https://www.suanlibaike.com/bid/company) 维护。

## 两种交付形态

| 形态 | 平台产物 | 鉴权 | 适用 |
| --- | --- | --- | --- |
| **技能包** | WorkBuddy / 豆包技能 ZIP | 本机环境变量 `SLBK_API_KEY`（`Bearer slbk_*`）→ REST `/api/v1` | 现有上架与脚本调试 |
| **连接器 / 插件** | WorkBuddy 连接器、豆包插件 ZIP | 浏览器 OAuth（DCR）→ MCP `/api/v1/mcp`（`Bearer atk_*`） | 无需用户填 Key |

两套产物互不替代，可同时维护。

## 技能包：安装与访问 Key

SkillHub：

```text
请根据 https://skillhub.cn/install/skillhub.md，安装 @user_f39e4e3d/suanlibaike。
```

https://skillhub.cn/skills/user_f39e4e3d/suanlibaike

安装后配置环境变量 `SLBK_API_KEY`（以 `slbk_` 开头，不是对话模型的 Key）。在 [我的 · 访问 Key](https://www.suanlibaike.com/account?tab=keys) 创建；明文只显示一次，每账号最多 2 把。可选 `SLBK_API_BASE`，默认 `https://www.suanlibaike.com/api/v1`。

本地脚本示例：

```text
python3 scripts/cards.py --q "H100"
python3 scripts/advise.py --text "80GB 显存，预算 20 万，做推理"
python3 scripts/bids.py companies
python3 scripts/bids.py create --file "招标文件.docx"
```

## 连接器 / 插件：OAuth MCP

| 项 | 值 |
| --- | --- |
| MCP | `https://www.suanlibaike.com/api/v1/mcp`（Streamable HTTP） |
| OAuth | `/api/v1/oauth` + 站点 `/.well-known/*` 别名；同意页 `/oauth/consent` |
| WorkBuddy | `auth_mode: server-side`，`server_auth.auth_type: mcp_oauth`，`minWorkbuddyVersion: 4.24.0` |
| 豆包插件 | `plugin.json` + `mcp.json`（`type: streamable-http`）；Skill 名 `suanlibaike-mcp`（与 Key 版技能 `suanlibaike` 区分） |
| Scope | `slbk.cards` `slbk.advise` `slbk.bids` |

用户在客户端连接后走浏览器登录授权，**不要**再配 `SLBK_API_KEY`。

## 仓库结构

```text
SKILL.md                 技能正文（Key 版）
references/              查卡、选型、招投标、鉴权说明
scripts/                 cards / advise / bids，只请求网站接口
assets/icon.png          512×512 图标
packaging/
  build.py               打技能 ZIP
  build_mcp.py           打 WorkBuddy 连接器 + 豆包插件 ZIP
  mcp_skill_body.md      MCP 版 Skill 正文
  doubao-evaluation-report.md   自主评测报告（技能 + 插件）
docs/V1_OAUTH_MCP_DCR.md 网站 OAuth + MCP 实现规格（供对照）
dist/                    构建产物
```

## 打包

```text
python3 packaging/build.py       # 技能包
python3 packaging/build_mcp.py   # 连接器 + 插件
```

| 命令 | 产物 |
| --- | --- |
| `build.py` | `dist/suanlibaike-workbuddy.zip`、`dist/suanlibaike-doubao.zip` |
| `build_mcp.py` | `dist/suanlibaike-workbuddy-connector.zip`、`dist/suanlibaike-doubao-plugin.zip` |

成功后会尽量复制到桌面；无权限时只保留 `dist/`。

## 相关链接

| 说明 | 链接 |
| --- | --- |
| 访问 Key | https://www.suanlibaike.com/account?tab=keys |
| AI 招投标 | https://www.suanlibaike.com/bid |
| 企业知识库 | https://www.suanlibaike.com/bid/company |
| WorkBuddy 连接器文档 | https://open.workbuddy.cn/docs/connector |
| 豆包「什么是插件」 | https://open.doubao.com/document/plugin-docs-center/getting-started/what-is-plugin |
