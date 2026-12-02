# 鹊桥协议与消息链路

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：本项目特有的鹊桥 V2 协议层、连接约束、指令通道超时语义、AI 触发与三前缀、游戏内 AI 会话、自定义指令与命令清单。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 与 astrbot_plugin_minecraft_adapter 的关键差异（改动前必须理解）

配置结构参照 [astrbot_plugin_minecraft_adapter](https://github.com/railgun19457/astrbot_plugin_minecraft_adapter)，但连接方式整体换成鹊桥 V2：

| 维度 | adapter | 本项目 |
|---|---|---|
| 传输协议 | 自家 MC 插件私有协议（`CONNECTION_ACK`/`CHAT_REQUEST` 等） | 鹊桥 V2（`{api,data,echo}` + 事件 `post_type`） |
| 连接寻址 | `host` + `port` + URL 上的 `token` | `server_name` ≡ 鹊桥 `server_name`，走 `x-self-name` Header |
| 鉴权 | URL query token | `Authorization: Bearer <access_token>` Header |
| 连接方向 | 仅正向 | 正向 + 反向（`ws_mode`） |
| AI 聊天触发 | 私有 `CHAT_REQUEST` 事件 | 聊天前缀触发（`ai_chat_prefix`，无斜杠指令） |
| 玩家详情 | REST 接口 | **无对应接口**，降级为 RCON `data get` |
| 状态查询 | REST | `get_status`（需鹊桥 ≥ v0.5.0） |

## 鹊桥版本门槛（写进文档时必须如实标注）

| 能力 | 最低鹊桥版本 |
|---|---|
| API V2（broadcast / 私聊 / title / actionbar / rcon） | v0.2.11 |
| 事件 V2 | v0.3.0 |
| `Translate` 模型（死亡/成就文本） | v0.4.1 |
| `get_status` | v0.5.0 |

服务端差异（解析必须容忍）：

- 原版端 `Player` 仅 `nickname`；Velocity 仅 `nickname`/`uuid`/`is_op`
- Spigot/Paper/Folia 无 `max_health`；Folia 可能缺 `address`
- **死亡 / 成就 / 命令事件在原版端与 Velocity 完全不支持**
- `raw_message` 在非原版端可能是 JSON 文本组件 → 转发前必须 `component_to_text()` 剥离

## 命令清单

| 命令 | 权限 | 说明 |
|------|------|------|
| `/mc help` | 全部 | 显示帮助信息与自定义指令列表 |
| `/mc status [编号\|地址]` | 全部 | 查看服务器状态（在线人数、延迟等） |
| `/mc list [编号\|地址]` | 全部 | 查看在线玩家列表 |
| `/mc player [编号] <玩家ID>` | 全部 | 查看玩家信息（依赖 RCON） |
| `/mc cmd [编号] <指令>` | 管理员 | 远程执行服务器指令，受黑白名单约束 |
| `/mc say [编号] <内容>` | 管理员 | 向游戏内广播消息 |
| `/mc bind <游戏ID>` | 全部 | 绑定你的游戏ID |
| `/mc unbind` | 全部 | 解除绑定 |
| `/mc servers` | 全部 | 查看已配置服务器与连接状态 |

- 多服务器时命令可带数字编号（`/mc status 2`）；仅一台时可省略，多台未指定时返回带编号列表的提示
- `/mc status`、`/mc list` 支持直接传 `host:port` 走 SLP 直连查询（不依赖鹊桥）
- 命令表新增/删除时同步更新 `README.md` 命令表、本表与 [`checklist.md`](checklist.md)

## 事件监听与消息转发

- 外部消息统一由 `@filter.event_message_type(filter.EventMessageType.ALL)` 的 `on_message` 处理：
  - **不要用 `is_at_or_wake_command` 短路**：QQ 回复/转发 Bot 消息时客户端会自动附带 @Bot，若在此 return，这类回复永远无法转发到游戏；空消息（无文本无图片）由方法内统一过滤
  - 先匹配自定义指令；未命中则转发到该会话绑定的 `target_sessions`
  - 图片随消息一起转发：外部图片转 ChatImage 代码（需玩家安装 [ChatImage](https://github.com/kitUIN/ChatImage) 模组），无公开 URL 的图片走内置 HTTP / 图床条目
- 回复 Bot 转发的游戏消息时，转发进游戏的内容自动反解原玩家名并前置 `@`：
  - 按 `forward_chat_format` 正向反解（默认 `[{display_name}]{player}: {message}`），优先匹配服务器 `display_name`
  - 非游戏消息、非法玩家名、空引用文本一律不加 `@`
- 免打扰时段（`quiet_hours_*`）是**发送侧门禁**：`MessageBridge.forward_event()` 与 `main._notify_server_online` / `_notify_server_fail` 只在「发出去」这一步拦截，事件本身照常写 metrics 与 terminal_logs（静音 ≠ 丢事件）。判断统一走 `ServerConfig.quiet_suppresses(item)`（`core/models_config.py`），项目 key 用 `core/constants.py` 的 `QUIET_ITEM_*`，禁止在业务代码里硬编码字符串
- 鹊桥事件由 `QueQiaoClient` 分发到 `main._on_queqiao_event`，再按 `post_type` / 事件名分流（见下）

## 鹊桥协议与连接层（改动连接层前必读）

### 握手 Header

| Header | 必填 | 说明 |
|---|---|---|
| `x-self-name` | ✅ | 取 `server_name`，**必须与鹊桥 config.yml 的 `server_name` 一致** |
| `Authorization` | 选填 | `Bearer <access_token>`，token 为空时不发送 |
| `x-client-origin` | 建议 | 取 `client_origin`（默认 `astrbot`），用于防重复连接与自环 |

### 请求 / 响应

```json
// 请求
{"api": "broadcast", "data": {"message": [{"text": "hi", "color": "white"}]}, "echo": "<uuid>"}
// 响应
{"code": 200, "api": "broadcast", "post_type": "response", "status": "SUCCESS", "echo": "<uuid>"}
```

- **`call_api()` 必须在发送前登记 waiter**，否则鹊桥的快响应会因找不到 `echo` 被丢弃
- 消息内容一律是 **Minecraft 文本组件**（V2 不再手动解析 JSON）
- `post_type` 为 `message` 或 `notice` 时按事件处理；`response` 走 `echo` 关联
- 事件名 / API 名常量集中在 `core/constants.py`，**禁止在业务代码里硬编码字符串**

### 连接层约束

- 反向模式下**同端口多服务器共享一个 WS Server**（`SharedReverseServer`），按 `x-self-name` 路由；不要每台服务器各起一个 listener
- 致命错误不重试：关闭码 `{1003,1008,1010}`、HTTP `{401,403,404}`
- 重连等待 `min(reconnect_interval × retries, 60)`；连续失败超过阈值后进入低频静默重试（默认 300 秒，阈值 0 表示关闭低频）
- 连接断开时必须 `_fail_pending()`，否则调用方永久挂起
- 「连接结束」必须在**所有路径**上被识别：正向模式对端发 close frame 时 `async for` 是正常结束、不抛异常，也要走 `_on_lost`（否则 `_connected` 假活、未决请求挂到超时、下一次握手失败还会被记成误导性的断开原因）；反向模式收尾统一走 `_finish_reverse_connection()`，被新连接替换掉的旧连接直接返回，既不误报断开也不清掉新连接的未决请求
- 断线通知**必须**经「断连静默期」（`connect_fail_notify_delay`）过滤：`_on_lost` 只调 `_schedule_fail_notice()`，期间连回由 `_on_established()` 取消计时。禁止在重连循环里直接 `await` 失败回调（慢的会话发送会推迟重连），也**不得**在静默期内或连回时补发「已恢复」消息（连回即完全静默）

## 指令通道与「超时 ≠ 失败」

`ServerInstance.execute_command()` 的优先级：**鹊桥 `send_rcon_command` → 直连 RCON 兜底**。两条通道都不可用时返回 `None`（调用方据此给出可操作的提示，而非静默失败）。

**超时 ≠ 失败**（改回执/兜底逻辑前必读）：鹊桥 WS 发送成功但 `API_TIMEOUT` 内无响应时抛 `QueQiaoTimeout`——请求大概率已投递执行，只是响应慢/丢失。此时**禁止**换通道重发（消息/指令会重复两遍，实测发生过 AI 回复发两遍）：

- 私聊回复（`send_private_message`）与 RCON（`send_rcon_command`）超时向上抛，由调用方放弃本次发送，不得自动兜底重发
- 展示类（broadcast / title / actionbar）超时在封装层按已投递处理返回 True
- 仅「确定失败」（未连接 / 鹊桥明确报错）才允许走兜底通道

## AI 触发与三个前缀（不可混淆）

游戏内 AI **仅由聊天前缀触发**（`PlayerChatEvent` + `ai_chat_prefix`，默认 `#`），全端可用。

> **明确不做斜杠触发**：斜杠在游戏内是**指令**而非聊天（Fabric `onChatMessage` 直接 `if (message.startsWith("/")) return;`，Spigot 走 `PlayerCommandPreprocessEvent`），`/ai 你好` 既不会触发 AI 也不会转发到群，玩家只看到 `Unknown command`。不要再引入 `ai_command_*` 配置或 `PlayerCommandEvent` 触发路径；需要原生指令应由服务端插件提供。

前缀语义：**三个方向各有一个开关 + 一个前缀**，开关是总闸（关闭即整条链路静音、不看前缀），前缀只负责筛消息。

配置页只保留**一个**多选框 `prefix.enabled_directions`（`type: "list"` + `render_type: "checkbox"`），勾选值即启用的方向；运行时仍读三个独立布尔，由 `PREFIX_DIRECTION_FLAGS` 双向翻译。**同一开关不得在配置里出现两处**（配置侧落点见 [`config.md`](config.md)）。

| 多选框选项 | 运行时属性 | 方向 | 默认 |
|---|---|---|---|
| `group_to_game` | `enable_relay_to_mc` | 群 → MC | 勾选 |
| `game_to_group` | `forward_chat_to_astrbot` | 游戏内 → 群 | 勾选 |
| `game_to_ai` | `enable_ai_chat` | 游戏内 → AI | 勾选 |

| 配置项 | 方向 | 默认值 | 语义 |
|---|---|---|---|
| `auto_forward_prefix` | 群 → MC | 留空 | 群消息以此开头才转发到游戏；留空 = 全部转发（仅对已绑定 `target_sessions` 的群生效）；已开启的图片转发不受此前缀限制 |
| `forward_chat_prefix` | 游戏内 → 群 | 留空 | 游戏聊天以此开头才转发到群，转发时去掉前缀；留空 = 全部转发；图片转发不受此前缀限制 |
| `ai_chat_prefix` | 游戏内 → AI | `#` | 游戏内聊天以此开头才触发 AI；留空 = 全部触发（所有聊天都交给 AI，不再转发到群） |

**三个前缀统一遵循「留空 = 全部命中」**：`prefix_matches("", text)` 恒为真，各调用方不得再自行维护空值分支（`should_relay` 曾单独写 `if not prefix: return True`，已收敛到 `prefix_matches`）。默认 AI 前缀是 `#`：符号结尾无需空格，`#你好` 直接命中。

不变式（改事件编排时必须保持）：

- 游戏内一条消息**只命中一条路径**：先调 `_resolve_ai_question()`，返回非 None 即交给 LLM 并 return，不再转发
- `ai_chat_prefix` 留空 = 全部触发，此时**不告警**「前缀冲突」以外的歧义（转发方向被 AI 吞掉是用户显式选择）；`prefixes_conflict` 在 AI 前缀留空时为真，启动告警提示群消息会变少
- **总开关优先于前缀**：`enable_relay_to_mc` / `forward_chat_to_astrbot` / `enable_ai_chat` 任一为假即整条链路静音，前缀配置一律不再参与判断（此前 `forward_chat_to_astrbot` 曾是「全量转发」开关、会绕过前缀，统一成总闸后不再绕过）
- **面板保存必须写回 `payload.prefix`**：面板把三个前缀放在 `prefix` 分组提交，后端漏读会表现为「保存后又被旧值覆盖」，改动 `update_config_server` 时不可回归
- 两个前缀互相包含时 `ServerConfig.prefixes_conflict` 为真，启动时告警
- 指令事件（`PlayerCommandEvent`）**不得**进入 AI 分支，应放行给互通流程
- 触发后内容为空（`ai`）不得向 LLM 发请求
- 前缀匹配一律走 `core/constants.py` 的 `prefix_matches()` / `strip_prefix()`，**禁止直接用 `str.startswith`**：短前缀（`ai`）必须做词边界判断，否则 `aim`、`airport` 会被误判；纯字母前缀忽略大小写

## 游戏内 AI 的会话与上下文（改动 AI 链路前必读）

游戏内聊天走鹊桥 WS，**不经过 AstrBot 的事件管道**，所以 `conversation_manager` 既不会自动读也不会自动写上下文；AstrBot 的 `/new`、`/reset` 是内建指令，匹配前要求 `event.is_at_or_wake_command`（`core/star/filter/command.py`），游戏内聊天永远到不了那里。这段能力由插件自己补（`services/ai_session.py`）：

- **UMO 三档归属**（`ai_session_mode`，默认 `server`）：
  - `server`：每台服务器一个合成 UMO（`{PLUGIN_NAME}:GroupMessage:server_<name>`）
  - `group`：复用该服务器 `target_sessions[0]`；未配目标会话时退回 `server`
  - `player`：每个玩家一个合成 UMO，key 优先 uuid（改名不丢历史）、缺省用昵称
- **读写流程**：`ensure_conversation()` 取/建对话 → `load_history()` 读历史 → 调 `text_chat(contexts=..., system_prompt=...)` → `append_turn()` 写回并按 `ai_history_turns` 裁剪。历史裁剪必须保证首条是 `user`，与 AstrBot 的截断器一致
- **人格优先级**：`ai_persona_id` → 对话绑定人格 → `resolve_selected_persona()`（会话强制人格 / 会话默认人格）。人格的 `_begin_dialogs_processed` 要一起带上，否则情景预设对话丢失
- **重置指令**（`ai_new_command` / `ai_reset_command`，两个独立字符串，默认 `new` / `reset`；留空 = 关闭该入口，可填任意词；面板不提供，只在配置页出现）在 `_match_ai_reset` 里做**整句**匹配（忽略大小写与首尾空白）：`#new` 是重置，`#new 帮我写首诗` 是正常提问。`new` 调 `new_conversation`（旧对话仍留在 AstrBot 可查），`reset` 调 `update_conversation(history=[])`
- **降级**：AstrBot 没有 `conversation_manager`（旧版）时退化为单轮对话且不写库，不得因此让游戏内 AI 完全不可用
- **`unique_session` 注意**：AstrBot 平台设置开启「隔离会话」后，群消息 UMO 变成 `{sender}_{group}`，与 `target_sessions` 里配置的群 UMO 不再相同。`group` 模式按配置的 UMO 读写，不会随成员分裂；要按人隔离应使用 `player` 模式
- 新增配置项必须同时进 `SOFT_CONFIG_KEYS` 与 `apply_soft_config` 的解析分支，否则面板保存后要热重载才生效

## 自定义指令

- 自定义指令来自每台服务器配置的 `custom_cmd_list`（schema 的「自定义指令映射」），在 `on_message` 中先于转发匹配
- 指令执行走本文「指令通道与「超时 ≠ 失败」」的语义（超时不得重发）
- 新增/修改自定义指令相关配置时同步更新 README 的「指令配置」章节
