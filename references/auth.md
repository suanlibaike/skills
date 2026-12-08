# 访问 Key

查卡、选型和招投标脚本都读取环境变量，不接收命令行里的 Key。

| 变量 | 含义 |
| --- | --- |
| `SLBK_API_KEY` | 必填。以 `slbk_` 开头。这是算力百科的访问 Key，不是对话模型的 Key |
| `SLBK_API_BASE` | 可选。默认 `https://www.suanlibaike.com/api/v1` |

没有 Key 时停止查卡，请用户在运行技能的环境里配置 `SLBK_API_KEY`。不要把 Key 写进对话、命令参数或文件。

Key 由已登录的网站账号创建：

- `POST /api/v1/keys`：请求头带网站登录令牌。正文可写 `{"name":"豆包"}`。响应里的 `key` 只出现这一次
- `GET /api/v1/keys`：查看前缀，不返回明文
- `DELETE /api/v1/keys/{id}`：吊销

每账号最多 2 把有效 Key。登录网站后到「我的 → 访问 Key」创建。
