# 代码规范

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：技术栈与依赖、插件骨架、命名、类型、注释、日志、错误处理、并发、回复与权限、AstrBot API 导入路径，以及指令注册与配置读取的写法。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 技术栈与依赖

- **Python 3.12+**（AstrBot ≥ 4.29.0 的运行要求：`astrbot.api.web` 自 v4.26.0 才有、`views/` 页面目录自 v4.29.0 才有），现代联合类型写法（`dict | None`、`list[dict]`、`tuple[str, str]`）
- **AstrBot API**：`astrbot.api.star`（Context, Star, StarTools, register）、`astrbot.api.event`（filter, AstrMessageEvent, MessageChain）、`astrbot.api`（logger, AstrBotConfig）、`astrbot.api.message_components`（Plain / Image / Reply）、`astrbot.api.web`（Web API 响应工具）、`astrbot.core.star.filter.command`（GreedyStr）。各符号的准确来源见下文「AstrBot API 导入路径」——**不要凭记忆猜导入路径**
- **依赖管理**：`requirements.txt` 中声明。`websockets>=12.0` 为鹊桥连接**必需**；`aio-mc-rcon>=3.2.0`（直连 RCON 兜底）与 `aiohttp>=3.11.18`（内置图片 HTTP 服务）**一律惰性 import**（在方法内 import），缺失时仅相关功能降级，不影响其余功能
- AstrBot 运行时已自带的依赖（如 `aiohttp`、`certifi`）可在惰性 import 中引用，import 失败时优雅降级
- **禁止引入**：不引入与原功能无关的依赖；非必要不新增 `requirements.txt` 声明

## 插件骨架

本项目骨架（分层多文件架构见 [`structure.md`](structure.md)）：

```python
import asyncio
from collections.abc import AsyncGenerator
from pathlib import Path

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, filter
from astrbot.api.star import Context, Star, StarTools, register

from .core.constants import PLUGIN_DATA_DIR, PLUGIN_NAME
from .core.server_manager import ServerManager

DEFAULT_TIMEOUT = 30

@register(PLUGIN_NAME, "XTsat", "插件描述", "vX.Y.Z", "https://github.com/XTsat/astrbot_plugin_minecraft_queqiao")
class MinecraftQueQiaoPlugin(Star):
    def __init__(self, context: Context, config: AstrBotConfig) -> None:
        super().__init__(context)
        self.config = config
        data_dir = Path(StarTools.get_data_dir(PLUGIN_DATA_DIR))
        data_dir.mkdir(parents=True, exist_ok=True)
        # 初始化各服务（server_manager / binding / bridge / web_api ...）

    @filter.command_group("mc")
    def mc_group(self) -> None:
        """Minecraft 服务器管理命令"""
        pass

    @mc_group.command("status")
    async def cmd_status(self, event: AstrMessageEvent, target: str = ""):
        """查看服务器状态（可指定数字编号或 host:port 地址直连查询）"""
        yield event.plain_result("结果")
```

要点：

- 入口是 `Star` 子类，用 `@register(PLUGIN_NAME, 作者, 描述, 版本)` 注册；`__init__` 收 `Context` 与 `AstrBotConfig`。
- **分层多文件**：`main.py`（编排层，持有服务实例、注册命令与事件）→ `handlers/`、`services/` → `core/`，依赖方向严格单向；`core/constants.py` 位于最底层、零内部依赖，**不得 import 本插件其它模块**。
- `main.py` 只做编排：持有各服务实例（server_manager / binding / message_bridge / web_api …）并注册命令组与事件监听，具体业务下沉到 `handlers/commands.py`（命令业务与多服务器选择）与 `services/`（转发、绑定、图床、渲染、翻译、日志、监控、指标、Web API）；各层职责表见 [`structure.md`](structure.md)。
- 命令用 `@filter.command_group` / `@xxx_group.command` 注册（本插件为 `@filter.command_group("mc")`，前缀 `/mc`）；管理类命令加 `@filter.permission_type(filter.PermissionType.ADMIN)`。
- `@register` 的版本参数**不是版本源**——插件版本以 `metadata.yaml` 的 `version` 为准（见 [`changelog.md`](changelog.md)）。

## 命名约定

| 元素 | 约定 |
|------|------|
| 模块级常量 | `UPPER_SNAKE`（`DEFAULT_TIMEOUT`、`PLUGIN_DATA_DIR`） |
| 私有方法 | `_` 前缀 + `snake_case`（`_resolve_ai_question`、`_on_queqiao_event`） |
| 业务处理方法 | `handle_` 前缀（`handle_status`、`handle_bind`） |
| Web API 方法 | `api_` 前缀 |
| 命令方法 | `cmd_` 前缀（`cmd_status`、`cmd_bind`） |
| 类名 | `PascalCase`（`MinecraftQueQiaoPlugin`、`ServerManager`） |
| 文件名 | `snake_case`（`queqiao_client.py`、`models_config.py`） |

## 类型与语法

- Python 3.12+ 现代联合类型写法（`dict | None`、`list[dict]`、`tuple[str, str]`）
- 函数签名**必须完整类型注解**（参数 + 返回类型）；用 `yield` 返回结果的命令/事件处理方法标注为 `AsyncGenerator[MessageEventResult, None]`
- 禁止 `Any` 作为类型注解（除非调用方签名强制要求）。已知合理用法：JSON / 外部数据边界（`dict[str, Any]`、Web API handler 的返回值）、`astrbot.api` 运行时对象——这些是签名强制，不要为了「净化」去重构
- 禁止 `# type: ignore`（无理由的类型作弊）。已知合理用法：`tests_offline.py` 里对桩对象做 monkeypatch（`method-assign`）、`services/web_api.py` 中离线桩替换 `request`（`assignment`），两处都带原因注释；新增 `type: ignore` 必须写明理由

## 注释规范

- **注释只写 non-obvious reason**：解释「为什么这么做」，而不是「做了什么」（代码本身应自文档化）
  - 坏：`# 设置超时时间为30秒`（代码已写 `timeout = 30`）
  - 好：`# 30秒超时，因为上游API的SLA承诺P99为25秒`
- **禁止残留 intermediate attempts**：不保留被注释掉的旧代码、TODO 但未完成的方案、调试输出
- 方法级 docstring 用中文说明用途/参数/返回（仅对 `_` 开头私有方法可省略，如果用途足够明显）
- 代码分区用 `# ---- 分区名 ----` 分隔条（如 `# ---- 生命周期 ----`、`# ---- 命令组 ----`）

## 日志

- **日志来源唯一**：`from astrbot.api import logger`。**禁止** `import logging` / `logging.getLogger(...)`，**禁止** `loguru` 等第三方日志库——`astrbot.api` 的 logger 会按调用方模块自动路由到插件专属 logger（`astrbot.plugin.<插件名>`），自建 logger 会让插件详情页的独立日志等级与筛选失效。
- **存量同样受检**：老代码、fork 带进来的代码没有豁免。`tools/sync-check.sh <项目路径>` 会扫全仓 `.py`，要求至少一处 `from astrbot.api import logger`，且全仓没有 `import logging` / `logging.getLogger(` / `loguru`；输出「代码」栏为 `❗日志存量` 即不合格，与版本落后无关。改到哪一段就迁哪一段，直到该栏变 ✅。
- 统一 `logger.info/warning/error`，**必须带二级前缀** `[{PLUGIN_NAME}][{server_name}]`，如 `[astrbot_plugin_minecraft_queqiao][生存服] 连接成功`（`server_name` 即鹊桥 `server_name`）
- 错误信息带 emoji 前缀（`❌`、`⚠️`）
- 精确捕获异常类型（`asyncio.TimeoutError`、`OSError`），禁止空 `except: pass`（除非注释说明理由）
- 异常分类记录：ValueError = 非法参数，OSError = 文件/IO 错误；单条失败不影响其它服务器/规则

## 错误处理与防御性编程

- 面对不规范的输入必须优雅 fallback（配置值可能是字符串、事件字段可能缺失——参考 `ServerConfig.from_dict()` 的防御式解析）
- 外部 IO（文件、WS、HTTP、LLM）必须 try/except 并记录日志，**不允许静默吞异常**
- 配置值防御式校验：`max(1, _to_int(...))`、`(TypeError, ValueError)` → 默认值（`core/models_config.py` 的 `_to_bool` / `_to_int` / `_to_str`）
- 降级链路清晰：鹊桥 → 直连 RCON → 可操作提示；渲染 → 文本；翻译未命中 → 原文

## 并发

- 异步方法使用 `async/await`，**禁止阻塞事件循环**
- 后台/周期任务用 `asyncio.create_task` 并**保留任务句柄**（存到 `self._tasks[...]` 之类属性），`terminate()` 中统一取消；不留句柄的任务会变成无法管理的僵尸任务
- 采样、清理等周期任务用 `asyncio.sleep` 循环，退出时取消（如 `services/monitor.py` 的 `_loop` / `_realtime_loop` 采样循环、`core/queqiao_client.py` 的重连等待）
- 图片处理与文件落盘等重活用 `asyncio.to_thread` 避免阻塞事件循环（如 E33Chat 图片缩放、媒体文件写入）

## 生图与中文字体

插件自己画图（Pillow / matplotlib / 本地渲染成图片再发送）时：

- **不得假定系统里有中文字体**：官方镜像与精简容器常常没有中文字体，缺字体时 Pillow 会把汉字画成方块且**不报错**，只在用户那边看到豆腐块。字体文件必须**随插件走**（如 `assets/fonts/`），用 `ImageFont.truetype(<插件内绝对路径>)` 加载；不要写死 `/usr/share/fonts/...` 这类宿主机路径（容器里通常不存在），也不要靠 `fc-list` 能查到某款字体。
- **加载失败要可诊断**：`truetype` 用 try/except 包住，记 `logger.warning` 后回落 `ImageFont.load_default()`——图能出、日志能看出是字体问题，不因缺字体直接抛异常。
- **优先推荐精简中文字体，不强制**：体积敏感时优先用 [TTF-Min](https://github.com/XTsat/TTF-Min)，它把思源黑体 / 思源宋体 / 更纱黑体 / 阿里巴巴普惠体按《通用规范汉字表》（8105 字 + 常用英文与标点）子集化，体积为原字体的 15%~25%（思源黑体 19 MB → 4.7 MB，最小的阿里巴巴普惠体 Regular OTF 约 1.9 MB）。**已有可用中文字体的项目不必替换**，只要不出现豆腐块即可。
- **知道精简字体的边界**：不含 8105 字表外的生僻字（部分人名、地名用字）、繁体、日文假名与 emoji。用户内容可能出现这些字符时改用完整字体，或在 README 写明不支持范围。
- **许可证随字体一起带走**：分发字体时把原字体 LICENSE 放到同一目录（思源黑体 / 思源宋体 / 更纱黑体为 SIL OFL 1.1），README 注明字体名称、来源与许可证；阿里巴巴普惠体体积最小，但再分发条款须按官方授权页核对后再打包。
- **字体路径可配置**：提供「字体文件路径」配置项，默认指向内置字体（留空 = 用内置），用户想换字体不必改代码；路径不存在时按上面的方式记日志并回落。

## 回复消息

- 统一 `yield event.plain_result(...)`
- 用户可读输出用中文 + emoji 图标风格（`❌` 错误、`✅` 成功）
- 多服务器场景的提示必须带编号列表，便于用户选择目标（如「⚠️ 当前有多台服务器，请在指令前加数字编号选择目标：…」）

## 权限控制

- 管理类命令加 `@filter.permission_type(filter.PermissionType.ADMIN)`（本插件：`/mc cmd`、`/mc say`）
- 其余查询/绑定类命令不加权限装饰器，全部用户可用

## AstrBot API 导入路径（写错会导致插件加载失败）

**不要凭记忆猜导入路径**，以下均已对照真实 AstrBot 源码核实：

| 符号 | 正确来源 | 备注 |
|---|---|---|
| `AstrBotConfig` | `astrbot.api` | |
| `logger` | `astrbot.api` | 会按调用方模块自动路由到插件专属 logger |
| `AstrMessageEvent` | `astrbot.api.event` | |
| `filter` | `astrbot.api.event` | 是**子包**，不是 `__init__` 里的名字，但可导入 |
| `MessageChain` | `astrbot.api.event` | |
| `Context` | **`astrbot.api.star`** | ⚠️ **`astrbot.api` 没有它** |
| `Star` / `StarTools` / `register` | `astrbot.api.star` | |
| `GreedyStr` | `astrbot.core.star.filter.command` | 剩余参数（如 `/mc cmd`、`/mc say` 的内容） |
| `Plain` / `Image` / `Reply` | `astrbot.api.message_components` | |
| `error_response` / `json_response` / `stream_response` | `astrbot.api.web` | Web API 响应工具 |

> 已知踩坑：曾写成 `from astrbot.api import Context` → `cannot import name 'Context'`
> 插件加载失败。`tests_offline.py` 的桩**必须忠实反映真实 API**（`astrbot.api` 不得
> 提供 `Context`），否则会掩盖此类错误——第 16 组断言专门守卫（静态核对 `main.py`
> 的导入来源与桩的契约）。
>
> 另注：`LLMResponse.completion_text` 已标记「过时，推荐 `result_chain`」，目前可用；
> 移除时需改 `_ask_llm()`（`main.py`）。

## 指令注册

```python
@filter.command_group("mc")            # 指令前缀 /mc
def mc_group(self) -> None:
    pass

@mc_group.command("sub")               # 子命令 /mc sub
@filter.permission_type(filter.PermissionType.ADMIN)
async def cmd_sub(
    self, event: AstrMessageEvent
) -> AsyncGenerator[MessageEventResult, None]:
    yield event.plain_result("结果")
```

- 命令方法名统一 `cmd_` 前缀（`cmd_status`、`cmd_bind`）；带剩余内容参数的子命令用 `GreedyStr` 接收（如 `/mc cmd`、`/mc say`、`/mc player`）
- 多服务器选择：子命令可接收可选数字编号（如 `/mc status 2`），编号解析与多服提示集中在 `handlers/commands.py`

## 事件监听

```python
@filter.event_message_type(filter.EventMessageType.ALL)
async def on_message(
    self, event: AstrMessageEvent
) -> AsyncGenerator[MessageEventResult, None]:
    # 处理全部消息（若不 yield，则标注 -> None）
    pass
```

- **不要用 `is_at_or_wake_command` 短路**：QQ 回复/转发 Bot 消息时客户端会自动附带 @Bot（AstrBot 唤醒判定会因此标记唤醒命令），若在此 return，这类回复内容将永远无法转发到游戏
- 空消息（无文本无图片）由方法内统一过滤；监听侧不停止原事件，让 AstrBot 仍可处理唤醒消息
- 匹配与转发顺序、图片转发、回环抑制等链路语义见 [`queqiao.md`](queqiao.md)

## 命令表格式（README 中呈现）

| 命令 | 权限 | 说明 |
|------|------|------|
| `/mc help` | 全部 | 显示帮助信息与自定义指令列表 |
| `/mc status [编号\|地址]` | 全部 | 查看服务器状态（在线人数、延迟等） |
| `/mc cmd [编号] <指令>` | 管理员 | 远程执行服务器指令，受黑白名单约束 |
| `/mc bind <游戏ID>` | 全部 | 绑定你的游戏ID |

- 列固定「命令 / 权限 / 说明」三列，权限写「全部」或「管理员」；命令带可选编号时用 `[编号]`，必填参数用 `<参数>`
- 完整命令清单（含 `/mc list`、`/mc player`、`/mc say`、`/mc unbind`、`/mc servers`）与编号、直连地址语义见 [`queqiao.md`](queqiao.md)；命令表新增/删除时同步更新 `README.md` 命令表与该页

## 配置读取模式

```python
# 服务器字段解析集中在 ServerConfig.from_dict()：缺字段回落
# _conf_schema.json 的默认值，WebUI 值可能是字符串，一律防御式转换
enabled = _to_bool(data.get("enabled"), True)
server_name = _to_str(server.get("server_name"), "Server").strip()
timeout = max(1, _to_int(data.get("timeout"), 30))
```

- 配置持久化：`self.config[...]` 读写 → `self.config.save_config()`（或 `save_config_async()`）保存
- 服务器字段解析集中在 `core/models_config.py` 的 `ServerConfig.from_dict()`，缺字段回落 `_conf_schema.json` 默认值；读取时防御式转换：布尔/整数用 `_to_bool` / `_to_int`，非法输入回落默认值
- 新增配置项 → **先在 `_conf_schema.json` 补 schema 再写代码**（字段口径见 [`config.md`](config.md)）；面板可改的字段还要进 `SOFT_CONFIG_KEYS` 与 `apply_soft_config`，否则保存后要热重载才生效
