# 算力百科 Skills

在豆包、WorkBuddy 里安装后，用一把访问 Key 查已发布加速卡、按需求选型，并上传招标 Word 生成投标稿。显存、算力、价格和公司资质只引用算力百科返回的结果。

## 能做什么

| 能力 | 脚本 | 积分 |
| --- | --- | --- |
| 查卡：型号、显存、算力、功耗、厂商、是否国产 | `scripts/cards.py` | 有结果扣 1 分，同一筛选不重复扣 |
| 选型：按预算、显存、推理或训练推荐 | `scripts/advise.py` | 选出方案扣 1 分，同一需求不重复扣 |
| 招投标：上传可编辑 Word，用企业知识库生成投标稿 | `scripts/bids.py` | 生成成功扣 20 分，同一份文件不重复扣 |

逐段改写仍在 [AI 招投标](https://www.suanlibaike.com/bid) 里完成。公司资料在 [企业知识库](https://www.suanlibaike.com/bid/company) 维护，知识库没有的项保持空白。

## 安装

把下面这段发给豆包或 WorkBuddy：

```text
请根据 https://skillhub.cn/install/skillhub.md，安装 @user_f39e4e3d/suanlibaike。
```

SkillHub 地址：https://skillhub.cn/skills/user_f39e4e3d/suanlibaike

源码仓库：https://github.com/suanlibaike/skills

## 访问 Key

安装后配置环境变量 `SLBK_API_KEY`。这是算力百科的访问 Key，以 `slbk_` 开头，不是对话模型的 Key。

登录 [我的 · 访问 Key](https://www.suanlibaike.com/account?tab=keys) 创建。明文只显示一次，每账号最多 2 把。可选变量 `SLBK_API_BASE`，默认 `https://www.suanlibaike.com/api/v1`。

## 目录

```text
SKILL.md          技能说明：何时调用、如何回答
references/       查卡、选型、招投标和访问 Key 的参数
scripts/          三个脚本，只请求网站接口
packaging/        打包脚本
```

## 打包

保留两套产物，互不替代：

| 命令 | 产物 | 用途 |
| --- | --- | --- |
| `python3 packaging/build.py` | `suanlibaike-workbuddy.zip`、`suanlibaike-doubao.zip` | 现有技能包：脚本 + 环境变量 `SLBK_API_KEY` |
| `python3 packaging/build_mcp.py` | `suanlibaike-workbuddy-connector.zip`、`suanlibaike-doubao-plugin.zip` | OAuth MCP：WorkBuddy 连接器 / 豆包插件，浏览器授权，不填 Key |

MCP 地址：`https://www.suanlibaike.com/api/v1/mcp`。连接器 `auth_mode` 为 `server-side` / `mcp_oauth`。

豆包插件注意：`mcp.json` 的 `type` 为 `streamable-http`；`plugin.json` 用 `displayName` / `displayDescription`（多语言）并为每个 MCP 服务填展示字段；Skill `name` 为 `suanlibaike-mcp`（与 Key 版 `suanlibaike` 区分）。

## 示例

```text
python3 scripts/cards.py --q "H100"
python3 scripts/advise.py --text "80GB 显存，预算 20 万，做推理"
python3 scripts/bids.py companies
python3 scripts/bids.py create --file "招标文件.docx"
```
