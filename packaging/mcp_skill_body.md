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
