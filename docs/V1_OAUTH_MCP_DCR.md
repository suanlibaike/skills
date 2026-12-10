# `/api/v1` 标准 OAuth（DCR / mcp_oauth）+ MCP 开发说明

> 实现规格书。用户在 WorkBuddy / 豆包点「授权」→ 浏览器登录算力百科 → 调用查卡/选型/招投标，**不再填 `SLBK_API_KEY`**。
>
> **实现项目**：`/Users/wangxiao/Documents/document/uiSpace/slbk/website`（backend 为主，web 做授权页）。
> **不要**在本 `skills` 仓库起授权服务；skills 只改连接器/插件包，指向本站 MCP。

本文副本路径：`skills/docs/V1_OAUTH_MCP_DCR.md`（因跨仓写入曾失败，先落在本仓）。实现时请同步拷到 `website/docs/V1_OAUTH_MCP_DCR.md`。

---

## 0. 决策摘要

| 项 | 决定 |
| --- | --- |
| 鉴权 | OAuth 2.1 + PKCE S256 + DCR（RFC 7591） |
| WorkBuddy | 连接器 `auth_mode: "server-side"`，`server_auth.auth_type: "mcp_oauth"` |
| 豆包公开 | 同一套 MCP + DCR；商店禁止环境变量/脚本带 Key |
| 代码落点 | **`/api/v1` 下**；`users` 不加账号列 |
| 业务 | MCP 复用 `domains/v1`，按 `user_id` 扣积分 |
| 旧 Key | 保留 `Bearer slbk_*`；MCP 优先 OAuth access_token |

参考：`website/docs/USER_IDENTITY.md`。本文只做 MCP 用的 Authorization Server，不是全站通用 OIDC。

---

## 1. 原始开发文档（必须按此实现）

### 1.1 WorkBuddy

- 文档：https://open.workbuddy.cn/docs/connector
- 章节：选择认证方式 → OAuth（`server-side`）→ 动态注册（`mcp_oauth`）→ `server_auth`

| 方式 | auth_mode | 说明 |
| --- | --- | --- |
| 无认证 | 省略 | 直连 |
| 自填 Key | `token` | `token-schema.json` |
| **OAuth 推荐** | **`server-side`** | 浏览器授权；token 云端托管并注入 MCP |

#### 必须实现的端点（原文）

| 端点 | 方法 | 说明 |
| --- | --- | --- |
| `/.well-known/oauth-protected-resource` | GET | resource + authorization_servers |
| `/.well-known/oauth-authorization-server` | GET | AS 元数据 |
| `/oauth/register` | POST | DCR RFC 7591 |
| `/oauth/authorize` | GET | 授权，PKCE S256 |
| `/oauth/token` | POST | access + refresh |

约束：未认证 → 401 + `WWW-Authenticate` 含 `resource_metadata`；全 HTTPS；流程 = 发现 → DCR → 浏览器授权 → 换票。

#### 加白（原文）

| 项 | 值 |
| --- | --- |
| client_name | `WorkBuddy Connector`、`CodeBuddy` |
| redirect host | `*.workbuddy.cn`、`*.codebuddy.cn`、`*.workbuddy.ai`、`copilot.tencent.com`、`staging-codebuddy.tencent.com` |

通配须支持多级子域名。

#### 连接器 `server_auth` 示例

```json
{
  "auth_mode": "server-side",
  "minWorkbuddyVersion": "4.24.0",
  "server_auth": {
    "auth_type": "mcp_oauth",
    "data": {
      "mcp_oauth": {
        "server_url": "https://www.suanlibaike.com/api/v1/mcp",
        "scopes": "slbk.cards slbk.advise slbk.bids"
      }
    }
  }
}
```

`client_id` / `client_secret` / `redirect_uri` 由 DCR 回写，包内勿填。OAuth 模式 `mcp.json` 不要写 `Bearer ${API_KEY}`。

#### 原文摘录

> OAuth 由 WorkBuddy 云端发起，`auth_mode` 为 `server-side`。动态注册 `mcp_oauth`：云端向你的授权服务 DCR。需 well-known ×2 + register + authorize(S256) + token。401 带 resource_metadata；HTTPS。加白见上。`server_url` 一般等于 MCP URL。

### 1.2 豆包

- https://open.doubao.com/document/overview/doubao-open-platform-overview
- https://open.doubao.com/document/overview/choose-integration-method
- ISV/商店：鉴权 = **已实现 DCR 的 OAuth**
- 商店包禁止用环境变量/脚本/Skill 带 API Key

RFC：9728（resource）、8414（AS）、7591（DCR）、6749/7636（code+PKCE）。

**非目标**：豆包应用插件 FetchTokenURL / 插件内登录页（另一套协议）。

---

## 2. 现有 website 代码

| 位置 | 作用 |
| --- | --- |
| `backend/domains/identity/models.py` User | 唯一用户表 |
| `backend/domains/identity/routes.py` | `/api/identity/login` 等 |
| `backend/domains/identity/auth.py` | 网站会话 Bearer |
| `backend/domains/v1/*` | 技能 REST + `slbk_*` |

### User 字段取舍

| 字段 | 用不用 |
| --- | --- |
| `id` | **要**（token/扣费归属） |
| `email` | **要**（授权页）；勿打进对外 token 明文 |
| `password_hash` | 仅登录校验；**禁止**进 oauth 表 |
| `status` | **要**（仅 active） |
| `phone` / `wechat_openid` / `invite_code` | 本阶段不要 |

**不给 users 加列。** MCP 复用：`/api/v1/cards|pricing|advise|bids*`。

---

## 3. 路径（权威在 `/api/v1`）

| 方法 | 路径 |
| --- | --- |
| GET | `/api/v1/oauth/protected-resource` |
| GET | `/api/v1/oauth/authorization-server` |
| POST | `/api/v1/oauth/register` |
| GET/POST | `/api/v1/oauth/authorize` |
| POST | `/api/v1/oauth/token` |
| POST | `/api/v1/oauth/revoke`（建议） |
| ALL | `/api/v1/mcp` |

别名（转发，勿双实现）：

- `/.well-known/oauth-protected-resource`
- `/.well-known/oauth-protected-resource/api/v1/mcp`
- `/.well-known/oauth-authorization-server`
- 若平台写死 `/oauth/*` → forward 到 `/api/v1/oauth/*`

```text
issuer   = https://www.suanlibaike.com/api/v1/oauth
resource = https://www.suanlibaike.com/api/v1/mcp
```

授权页：未登录 → identity login + return_to；已登录 → 同意/拒绝。

---

## 4. 要保存什么

### 4.1 用户：只引用 `users.id`

授权页会话用：`user_id`、`email`、`status`。

### 4.2 新表

**oauth_clients**：`client_id`、`client_secret_hash`（可空）、`client_name`、`redirect_uris`(JSON)、`grant_types`、`response_types`、`token_endpoint_auth_method`、`scope`、`created_at`、`revoked_at`；注册时校验 client_name + redirect host 白名单。

**oauth_auth_codes**：`code_hash`、`client_id`、`user_id`、`redirect_uri`、`scope`、`code_challenge`、method=S256、`expires_at`(5–10min)、`used_at`。

**oauth_tokens**：`token_hash`、`token_type`(access|refresh)、`client_id`、`user_id`、`scope`、`expires_at`(access 7200 / refresh 30d)、`revoked_at`、`parent_id`(旋转)。

**oauth_consents**（建议）：`user_id`+`client_id`、`scope`、`granted_at`、`revoked_at`。

### 4.3 不要存

密码、网站 session、豆包 open_id、为 OAuth 自动发 `slbk_` Key。

### 4.4 MCP 上下文

`user_id`、`scopes`、`client_id`、`token_id`。

---

## 5. Scope 与工具

```text
slbk.cards slbk.advise slbk.bids
```

| scope | tools |
| --- | --- |
| slbk.cards | search_cards, get_pricing |
| slbk.advise | advise_card, get_advise_job, list_advise_jobs |
| slbk.bids | list_bid_companies, list_bids, create_bid, get_bid, get_bid_section, export_bid_docx |

---

## 6. 元数据示例

```json
{
  "resource": "https://www.suanlibaike.com/api/v1/mcp",
  "authorization_servers": ["https://www.suanlibaike.com/api/v1/oauth"],
  "bearer_methods_supported": ["header"],
  "scopes_supported": ["slbk.cards", "slbk.advise", "slbk.bids"]
}
```

```json
{
  "issuer": "https://www.suanlibaike.com/api/v1/oauth",
  "authorization_endpoint": "https://www.suanlibaike.com/api/v1/oauth/authorize",
  "token_endpoint": "https://www.suanlibaike.com/api/v1/oauth/token",
  "registration_endpoint": "https://www.suanlibaike.com/api/v1/oauth/register",
  "revocation_endpoint": "https://www.suanlibaike.com/api/v1/oauth/revoke",
  "code_challenge_methods_supported": ["S256"],
  "grant_types_supported": ["authorization_code", "refresh_token"],
  "response_types_supported": ["code"],
  "token_endpoint_auth_methods_supported": ["none", "client_secret_post"],
  "scopes_supported": ["slbk.cards", "slbk.advise", "slbk.bids"]
}
```

无票 MCP：

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer FAKESECRET_g3h4i5j6k7l8m9n0o1p2="https://www.suanlibaike.com/.well-known/oauth-protected-resource/api/v1/mcp"
```

---

## 7. 行为要点

- DCR：RFC 7591 + 白名单
- authorize：仅 S256；同意 302 code；拒绝 access_denied
- token：code+verifier；refresh 建议旋转
- MCP：Streamable HTTP；Bearer access_token；可过渡兼容 `slbk_`；长任务返回 job id；不编造价格/资质

---

## 8. 代码落点（website）

```text
backend/domains/v1/oauth/   # models migrate whitelist metadata register authorize token
backend/domains/v1/mcp/     # server + tools_*
backend/domains/v1/keys.py  # resolve Authorization → User
backend/domains/v1/routes.py
web/                        # 同意页
```

配置：`OAUTH_ISSUER`、`OAUTH_RESOURCE`、`OAUTH_*_TTL`、`OAUTH_ALLOWED_CLIENT_NAMES`、`OAUTH_ALLOWED_REDIRECT_HOST_SUFFIXES`。

---

## 9. skills 包（后做）

```json
{
  "source": "suanlibaike",
  "type": "mcp",
  "auth_mode": "server-side",
  "minWorkbuddyVersion": "4.24.0",
  "server_auth": {
    "auth_type": "mcp_oauth",
    "data": {
      "mcp_oauth": {
        "server_url": "https://www.suanlibaike.com/api/v1/mcp",
        "scopes": "slbk.cards slbk.advise slbk.bids"
      }
    }
  }
}
```

```json
{
  "mcpServers": {
    "suanlibaike": {
      "type": "streamableHttp",
      "url": "https://www.suanlibaike.com/api/v1/mcp",
      "timeout": 30000
    }
  }
}
```

---

## 10. 验收

- [ ] well-known 与 `/api/v1/oauth` 一致（HTTPS）
- [ ] DCR 拒非白名单；仅 S256；code 一次性；refresh 可旋转
- [ ] 无票 401 + resource_metadata；search_cards 扣费同 REST
- [ ] WorkBuddy 真机授权可用；包内无 Key；日志不打 token

## 11. 顺序

建表 → metadata/别名 → DCR → authorize/token → MCP+cards → advise/bids → 账户撤销 → skills OAuth 包

## 12. 非目标

Skill 环境变量 OAuth；豆包 FetchToken 全链路；替换 itsdangerous；废弃 slbk_ Key；在 skills 仓起授权服务。
