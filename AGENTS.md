# AGENTS.md — astrbot_plugin_minecraft_queqiao（Minecraft 鹊桥互通）

> 本文件是任何 AI 编码代理（agent）进入本项目的**必读入口**：身份、必须遵守的硬规则、细则索引。规范正文按主题外置在 `docs/`，**动手前按索引读对应页**（不在自动注入范围内，`read` 打开）。
> 项目：`astrbot_plugin_minecraft_queqiao`（Minecraft 鹊桥互通，AstrBot 插件，Python）
>
> **模板版本**：v0.3.2（2026-12-03） —— 本行标记本文件对应的 `astrbot-plugin` 模板版本。回填项目内容时**不要改动本行**；只有从上游合并到新版本时才把它更新为合并到的版本。
> **来源**：本文件是 [agent-templates](https://github.com/XTsat/agent-templates) 的 `templates/astrbot-plugin/AGENTS.md` 副本，最新版见该仓库 `main` 分支；已回填本项目的插件名、命令前缀、目录结构与特有约定。
> 用户说「更新 AGENTS」时：拉取来源模板最新版 → 跑上游 `tools/sync-check.sh <本项目路径>` 拿缺失清单（版本号一致 ≠ 正文齐全，核对同目录 `check-anchors.txt`）→ 与本地逐节比对（**含 `docs/` 各细则页**）→ 合并（保留本项目已回填的插件名、命令前缀、目录结构与项目特有约定）→ 展示 diff 与改动清单，等用户确认后落盘，并把头部「模板版本」改为合并到的版本。**`docs/` 必须整个带走**——缺页 = 那一类规则静默失效。**禁止整文件覆盖**。
>
> 与模板的已回填差异：采用分层多文件架构（`core/` + `services/` + `handlers/`，非单文件）；日志使用二级前缀 `[{PLUGIN_NAME}][{server_name}]`；WebUI 页面在 `pages/dashboard/`（原生 JS，未迁 `views/`）；Python 3.12+（AstrBot ≥ 4.26.0）；维护双 README（中文为权威源）；README 头部保留版本徽章；另含模板未覆盖的项目专题页 [`docs/queqiao.md`](docs/queqiao.md)——鹊桥协议与连接层、指令通道超时语义、AI 触发与三前缀、游戏内 AI 会话。

---

## 1. 项目概览

`astrbot_plugin_minecraft_queqiao` 是 AstrBot 插件（要求 AstrBot ≥ 4.26.0）：通过[鹊桥（QueQiao）](https://github.com/17TheWord/QueQiao) 模组连接 Minecraft 服务器，实现群服消息互通、图片互通、服务器管理与 AI 聊天。

- 核心能力：**消息互通**（游戏 ↔ 外部会话双向转发、回环抑制、富文本剥离）、**图片互通**（ChatImage / 内置 HTTP / 第三方图床）、**服务器管理**（多服务器、状态与在线玩家、远程指令、直连 SLP / RCON 兜底）、**AI 聊天**（游戏内聊天前缀触发 LLM）、**WebUI 仪表盘**（服务器配置、互通终端、性能监控、图床与面板偏好）
- 配置结构**参照** [astrbot_plugin_minecraft_adapter](https://github.com/railgun19457/astrbot_plugin_minecraft_adapter)，连接方式**替换**为鹊桥 V2 协议（WebSocket + `echo` 请求响应关联）；协议文档见 <https://github.com/17TheWord/queqiao-docs>
- 与 adapter 的逐项差异、鹊桥版本门槛、服务端差异容忍见 [`docs/queqiao.md`](docs/queqiao.md)

## 2. 目录结构与架构

目录树、核心文件清单、各服务边界见 [`docs/structure.md`](docs/structure.md)。硬约束：**分层多文件**，依赖方向单向 `main.py → handlers / services → core`，`core/constants.py` 最底层、零内部依赖；新常量与事件名一律落 `core/constants.py`。

## 3. 技术栈与依赖

Python **3.12+**（AstrBot ≥ 4.26.0 的运行要求），现代联合类型写法（`dict | None`）。依赖只进 `requirements.txt`：`websockets` 为鹊桥连接必需；`aio-mc-rcon`（直连 RCON 兜底）与 `aiohttp`（内置图片 HTTP 服务）**一律惰性 import**，缺失仅降级相关功能。细则见 [`docs/code.md`](docs/code.md)。

## 4. 核心代码规范

硬规则（不可让步，细则见 [`docs/code.md`](docs/code.md)）：

- **日志唯一来源** `from astrbot.api import logger`：禁止 `import logging` / `logging.getLogger(...)`（含「SDK 缺失时退回标准库」这类降级分支），禁止 `loguru` 等第三方日志库；日志必须带二级前缀 `[{PLUGIN_NAME}][{server_name}]`。
- **类型**：函数签名全量注解；禁止 `Any`；禁止 `# type: ignore`。
- **并发**：禁止阻塞事件循环；`asyncio.create_task` 保留任务句柄并在 `terminate()` 统一取消。
- **导入路径**：`Context`/`Star`/`StarTools`/`register` 来自 `astrbot.api.star`（`astrbot.api` 没有 `Context`），完整对照表见 [`docs/code.md`](docs/code.md)——写错会直接导致插件加载失败。
- **错误**：外部 IO（文件、WS、HTTP、LLM）必须 try/except 并记录日志；禁止静默吞异常、禁止空 `except: pass`。
- **协议语义**：指令/消息通道「**超时 ≠ 失败**」，超时禁止换通道重发；前缀匹配走 `prefix_matches()` / `strip_prefix()`，不用 `str.startswith`——细则见 [`docs/queqiao.md`](docs/queqiao.md)。

命名、注释、错误处理与降级、并发写法、回复消息、权限、指令注册示例、配置读取模式见 [`docs/code.md`](docs/code.md)；PR 描述另见 [`docs/notes.md`](docs/notes.md)。

## 5. 配置与数据文件

- `metadata.yaml` 的字段口径、`category` 市场分类、改动后的同步动作：见 [`docs/metadata.md`](docs/metadata.md)。
- `_conf_schema.json` 的字段格式、分组与折叠、默认值：见 [`docs/config.md`](docs/config.md)。
- **schema 是扁平字典**：顶层 key 即配置项 key，禁止 `fields`/`schemaVersion` 之类自造外壳——套错外壳 = 一个配置项都不生成，也不报错。
- **用户数据只能落插件数据目录** `StarTools.get_data_dir("astrbot_plugin_minecraft_queqiao")`；**禁止写进插件自身目录**——更新/重装会覆盖插件目录，数据直接丢。
- 新增或修改配置项必须**三处同步**：`_conf_schema.json` + `core/models_config.py`（含 `from_dict()` 兜底）+ README 配置表；面板可改字段还要进 `SOFT_CONFIG_KEYS` 与 `apply_soft_config`，否则保存后要热重载才生效。
- 前端需要跨刷新保持的状态一律走后端落盘（`panel_prefs.json`），沙箱 iframe 里没有本地存储——见 [`docs/views.md`](docs/views.md)。

## 6. 指令注册与命令清单

指令组 / 子命令 / 事件监听的注册写法见 [`docs/code.md`](docs/code.md)，命令清单与协议细节见 [`docs/queqiao.md`](docs/queqiao.md)。硬约束：命令前缀 `/mc`；**管理类命令必须加** `@filter.permission_type(filter.PermissionType.ADMIN)`；命令新增/删除要同步 README 命令表与 [`docs/queqiao.md`](docs/queqiao.md) 的命令表。

### 事件与消息链路（本项目补充）

- 外部消息统一由 `@filter.event_message_type(filter.EventMessageType.ALL)` 处理，**不用 `is_at_or_wake_command` 短路**（QQ 回复 Bot 消息自带 @Bot，短路后永远无法转发）。
- 游戏内一条消息/指令**只命中一条路径**：先判 AI 前缀，命中即交给 LLM 并 return；指令事件放行进互通流程，不进入 AI 分支。
- 连接层与超时语义改动前必读 [`docs/queqiao.md`](docs/queqiao.md)：反向模式共享 WS Server、`call_api()` 先登记 waiter、断连静默期、超时不得重发。

## 7. 文档维护规范（强制）

**未同步 `README.md` / `README_en.md` 与 `CHANGELOG.md` = 任务未完成。** 细则按主题外置，动手前读对应页：

| 你要做的事 | 先读 |
|---|---|
| 写 / 改 `CHANGELOG.md`（流程、写作视角、版本号时机、并行协议） | [`docs/changelog.md`](docs/changelog.md) |
| CHANGELOG 分组格式、加粗、破坏性标记、老版本折叠 | [`docs/changelog-format.md`](docs/changelog-format.md) |
| 写 / 改 `README.md` / `README_en.md`（写作视角、表头与四大板块、双语） | [`docs/readme.md`](docs/readme.md) |
| 写 / 改 `metadata.yaml`（`category` 分类等） | [`docs/metadata.md`](docs/metadata.md) |
| 写 / 改 `_conf_schema.json`（字段、分组折叠） | [`docs/config.md`](docs/config.md) |
| 写 / 改 `pages/dashboard/`（bridge、沙箱、持久化、配色） | [`docs/views.md`](docs/views.md) |
| 写代码（命名、日志、并发、指令、配置读取） | [`docs/code.md`](docs/code.md) |
| 定目录结构、分层、新文件放哪 | [`docs/structure.md`](docs/structure.md) |
| 改鹊桥协议、连接层、AI 触发、命令清单 | [`docs/queqiao.md`](docs/queqiao.md) |
| 写 PR 描述 | [`docs/notes.md`](docs/notes.md) |
| 提交信息（type / scope / subject / 正文 / 粒度）、版本号与验证 | [`docs/commit.md`](docs/commit.md) |
| 收尾自查（每次改动 / 提交前 / 按需） | [`docs/checklist.md`](docs/checklist.md) |

**多会话并行**：改 `CHANGELOG.md` / `README.md` 这类共享文件前必须先读取当前内容，只做定位式追加，**严禁整文件覆盖**（会盖掉他人条目）。完整协议见 [`docs/changelog.md`](docs/changelog.md) 的「多会话并行开发」节——**该文件缺失时本句只是残缺提醒，协议本身失效**（上表任一文件缺失同理，`docs/` 须整个带走）。

## 8. 提交与发布流程

- **提交前必须先向用户展示**：待提交文件清单 + `git diff --stat` + **2–3 个候选提交标题**（注明侧重并标出推荐项），用户选定后才 commit。
- **只有用户明确要求时才 commit**；**禁止自动推送**：commit 后停手汇报，不得顺势 push；推送须复述用户本轮原话、展示待推提交（hash + 标题）与目标分支/tag，取得本轮确认后才推；授权一次性，不延续（确认 commit ≠ 授权 push）。
- **版本号只在准备发布时递增**：日常提交不碰 `metadata.yaml` 的 `version`；一次发版汇总多个提交后才确认版本号（唯一版本源 `metadata.yaml` 的 `version`），并把 `@register`、两个 README 的版本徽章与正文版本字样同步到同一新号。
- 验证命令：`python3 tests_offline.py`、`ruff check main.py core services handlers`、`python3 -m py_compile main.py core/*.py services/*.py handlers/*.py`。
- 提交信息的内容标准（各 type 用法、scope、subject 长度、正文与 footer、提交粒度、正反例）、SemVer 档位与完整验证要求见 [`docs/commit.md`](docs/commit.md)。

## 9. 最终检查清单

三档清单（每次改动完成时 / 提交前 / 按需）见 [`docs/checklist.md`](docs/checklist.md)。每次收尾至少自查三条：日志来源只有 `astrbot.api`、README 与 CHANGELOG 已同步、`python3 -m py_compile` 无语法错误。
