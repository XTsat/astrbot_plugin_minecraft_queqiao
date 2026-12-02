# 目录结构与架构

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：核心文件清单、目录树、分层职责、新增代码归位、事件数据流与各服务的边界。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 核心文件清单

| 文件 | 必选 | 职责 |
|------|------|------|
| `main.py` | ✅ | 插件入口：`Star` 子类注册、命令组、生命周期、事件编排（`_on_queqiao_event`） |
| `core/constants.py` | ✅ | 协议标识、API/事件名、默认值、重连参数（依赖链最底层） |
| `core/models.py` | ✅ | 鹊桥事件与实体模型（防御式 `from_dict`） |
| `core/models_config.py` | ✅ | `ServerConfig`（对齐 `_conf_schema.json` 的服务器字段） |
| `core/queqiao_client.py` | ✅ | WS 客户端：正向/反向、握手、`echo` 关联、重连 |
| `core/rcon_client.py` | ✅ | 直连 RCON 兜底（惰性 import `aiomcrcon`） |
| `core/server_manager.py` | ✅ | 多服务器实例与指令执行（鹊桥优先 / RCON 兜底） |
| `handlers/commands.py` | ✅ | 命令业务逻辑、自定义指令、多服务器选择 |
| `services/` | ✅ | 绑定、转发、图床、渲染、翻译、日志、监控、指标、Web API 等服务 |
| `pages/dashboard/` | ✅ | WebUI 仪表盘（原生 HTML/CSS/JS，无框架，见 [`views.md`](views.md)） |
| `translations/` | ✅ | 本地翻译数据（死亡/成就/实体，随插件分发） |
| `_conf_schema.json` | ✅ | WebUI 配置 Schema（**真实扁平结构**，见 [`config.md`](config.md)） |
| `metadata.yaml` | ✅ | 插件元数据（字段口径见 [`metadata.md`](metadata.md)） |
| `README.md` / `README_en.md` | ✅ | 中文/英文文档（中文为权威源，见 [`readme.md`](readme.md)） |
| `CHANGELOG.md` | ✅ | 变更日志（分组式，见 [`changelog.md`](changelog.md)） |
| `tests_offline.py` | ✅ | 离线逻辑自检（桩替代 astrbot/websockets） |
| `LICENSE` | ✅ | 许可证 |
| `logo.png` | ✅ | 插件图标 |
| `requirements.txt` | 可选 | 运行时依赖（当前仅 websockets / aio-mc-rcon / aiohttp） |

## 项目结构

插件以目录形式存放于 AstrBot 的 `data/plugins/` 目录下，目录名即插件名。

```
astrbot_plugin_minecraft_queqiao/
├── main.py                 # 插件入口：注册、命令组、生命周期、事件编排
├── core/                   # 常量 / 协议模型 / 配置模型 / 连接层（最底层，零内部依赖）
├── services/               # AI 会话、绑定、转发、图床、渲染、翻译、日志、监控、指标、Web API
├── handlers/commands.py    # 命令业务逻辑 + 自定义指令 + 多服务器选择
├── pages/dashboard/        # WebUI 仪表盘（原生 JS/CSS，无构建）
├── translations/           # 本地翻译数据
└── tests_offline.py        # 离线逻辑自检（桩替代 astrbot/websockets）
```

## 架构风格：分层多文件

本项目**固定采用分层多文件风格**，依赖方向严格单向：

```
main.py → handlers / services → core
core/constants.py 位于最底层，零内部依赖，不得 import 本插件其它模块
```

| 层 | 职责 | 可依赖 |
|---|---|---|
| `core/` | 协议、配置模型、连接与服务器实例；不接触 WebUI 与命令展示 | 仅标准库与 `core` 内部 |
| `services/` | 可复用的服务（AI 会话、绑定、转发、图床、渲染、翻译、日志、监控、指标、Web API） | `core`（`main` 仅限 `if TYPE_CHECKING:` 的类型引用，见下） |
| `handlers/` | 命令业务逻辑与多服务器选择 | `core` / `services` |
| `main.py` | 编排层：持有各服务实例、注册命令与事件，不实现具体业务细节 | 全部 |

新增代码归位：

- 新常量 / 协议名 / 事件名 → `core/constants.py`，**禁止在业务代码里硬编码事件名或 API 名字符串**
- 新配置项 → `_conf_schema.json` + `core/models_config.py`（流程见 [`config.md`](config.md)）
- 新工具 / 服务 → `services/`；新命令业务 → `handlers/commands.py` 或 `main.py` 的命令组
- `services/` 反向引用 `main` 的唯一例外是**类型注解**：`services/web_api.py` 在 `if TYPE_CHECKING:` 里 `from ..main import MinecraftQueQiaoPlugin`，运行期不导入、不构成循环依赖。除此之外不得在 `services/` / `handlers/` 里 import `main`（需要插件实例能力时由 `main.py` 注入）

## services 清单与边界

| 模块 | 职责 | 注意 |
|---|---|---|
| `ai_session.py` | 游戏内 AI 的会话与上下文读写 | 细节见 [`queqiao.md`](queqiao.md) |
| `binding.py` | 外部账号 ↔ 游戏 ID 绑定（`bindings.json`） | |
| `connect_watch.py` | 连接状态跟踪与断连通知节流 | 静默期语义见 [`queqiao.md`](queqiao.md) |
| `message_bridge.py` | 外部会话 ↔ 游戏的消息转发、回环抑制、免打扰门禁 | |
| `image_bed.py` / `image_host.py` | 图床条目（第三方 / 内置 HTTP）与图片转存 | 两类条目共用 `upload(data) -> (url, 失败原因)` |
| `renderer.py` | 消息渲染（失败降级为纯文本） | |
| `translator.py` | 死亡/成就翻译 | 优先级见下 |
| `terminal_log.py` | 互通终端日志（按天分片、跨会话持久化） | |
| `metrics.py` | 运行期统计（重启清零） | 与 `terminal_log.py` 分工见下 |
| `monitor.py` | TPS / 延迟采样与面板数据源 | 数据源默认 `auto` |
| `slp_ping.py` | 直连服务器状态协议握手测 RTT | 不经鹊桥 |
| `host_mem.py` | 宿主内存口径修正 | 同机部署才修正 |
| `panel_prefs.py` | 面板偏好落盘 | 权威源，见 [`views.md`](views.md) |
| `web_api.py` | Web API 路由与 SSE | 接口契约见 [`views.md`](views.md) |

## 数据流

```
鹊桥 WS 事件 → QueQiaoClient 分发 → main._on_queqiao_event
  → 聊天（PlayerChatEvent）：_resolve_ai_question 命中 ai_chat_prefix → 交给 LLM → 私聊回复
                             否则 MessageBridge 转发到已绑定的 target_sessions
  → 进出 / 死亡 / 成就（notice）：翻译与格式渲染 → 转发 + 终端记录
  → 指令事件（PlayerCommandEvent）：放行进互通流程，不进入 AI 分支

外部消息（@filter.event_message_type(ALL) → on_message）
  → 自定义指令匹配 → 已绑定群转发到游戏（图片转 ChatImage 代码）
  → 回环抑制窗口内不重复转发
```

各分支的硬约束（前缀语义、超时语义、回环抑制）见 [`queqiao.md`](queqiao.md)。

## 已知设计细节

- 翻译优先级：原始翻译键 → 原版英文精确表（`en_zh.json`）→ 死亡英文模板匹配（`death_en_templates.json`）→ 原文兜底；全部未命中不报错
- 本地翻译开关关闭时保持鹊桥原文；开启时死亡/成就消息同样经本地翻译
- 终端日志按天分片（`terminal_logs/YYYY-MM-DD.json`），默认保留 30 天；旧版单文件启动时迁移并备份 `.bak`；仅仪表盘「清屏」删除对应服务器记录
- `metrics.py` 是运行期统计（重启清零），`terminal_log.py` 才负责跨会话持久化——两者不要混用
- 面板偏好（`panel_prefs.json`）是权威源；`terminal_days` 已迁为每服独立配置，前端不再写入
- 图床两类条目共用 `upload(data) -> (url, 失败原因)`：`builtin_http` 需玩家客户端可达 `base_url`；第三方图床需 AstrBot 能出网
- `host_mem.py`：同机部署（MemTotal 匹配 ±5%）用 `/proc/meminfo` 的 MemAvailable 修正鹊桥口径；跨机部署物理内存字段清零，只保留 JVM 堆内存
- `slp_ping.py`：直连服务器做状态协议握手测 RTT，与玩家客户端口径一致，不经鹊桥
- `monitor.py`：TPS 数据源默认 `auto`，按 SLP 识别服务端品牌选择 `tps` / `spark tps` / `forge tps`；延迟走 SLP 直连
- 回环抑制：外部 → MC 转发的内容在抑制窗口内从 MC 回传时不再转发，避免回声刷屏
