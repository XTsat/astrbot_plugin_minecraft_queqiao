# 插件可视化页面（views/dashboard/）

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：WebUI 仪表盘的目录与启用方式、bridge 通信、后端 Web API 写法、iframe 沙箱限制、样式与文案、前端持久化与自检。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 什么时候做页面

表单复杂、需要状态面板 / 日志终端 / 图床管理 / 图表 / 实时状态刷新时做页面（本项目 `views/dashboard/`）；只是让用户填几个配置项，就用 `_conf_schema.json`，不要为了好看写页面。

本项目的仪表盘承载：多服务器状态与在线玩家、互通终端、性能监控曲线、图床条目管理、服务器条目增删改、面板偏好——都属于「几个输入框装不下」的量级。

## 目录与启用

- 本项目页面目录是 **`views/dashboard/`**，原生 HTML/CSS/JS、**零构建**（没有打包器、没有 npm 依赖、不引入第三方 UI 框架）：
  - `index.html`：唯一入口，页面骨架 + 全部静态文案
  - `app.js`：仪表盘主逻辑（轮询、渲染、图床面板、功能设置面板）
  - `config-view.js`：配置管理视图（表单由 `_conf_schema.json` 驱动 + JSON 模式）
  - `style.css`：设计 token 与全部样式
  - `logo.png` / `default-server-icon.png`：页头图标与默认服务器头像
  - `index.html` 末尾用 `<script type="module" src="./app.js"></script>` 与 `./config-view.js` 加载逻辑；`<head>` 里显式引入 `<script src="/api/plugin/page/bridge-sdk.js"></script>`（见下节「bridge 何时就绪」）
- **本项目页面目录已迁到 `views/dashboard/`**：AstrBot 的插件页面根目录只认 `views/`（首选）与 `pages/`（兼容别名），两者同时存在时**只认 `views/`**。本项目已把页面从 `pages/dashboard/` 整目录搬到 `views/dashboard/`，代码里不再引用 `pages/`；新代码一律写 `views/dashboard/`，**不要**再建 `pages/dashboard/`（同时存在会出现「改的那份没生效」「页面静默换成另一份」的双份维护坑）。迁移 / 新增 / 改名页面后要**重载插件**验证。
- **页面被发现不需要声明**：`views/dashboard/index.html` 存在即被发现为**独立插件页面**，`views:` 不是「让页面生效」的开关。
- **本项目声明了 `views`（只为一个原因：页面显示名）**：`metadata.yaml` 里有一条

  ```yaml
  views:
    - name: dashboard
      title: Minecraft 鹊桥互通
      description: 多服务器状态监控与互通管理面板
  ```

  `name` 必须与页面目录名一致（`dashboard`），否则声明落空。
- **为什么必须写**：AstrBot 的 WebUI 侧边栏条目名、悬停卡片标题、插件详情页的页面标题都取「视图 title」；**没声明时回落到目录名**，用户看到的入口就叫 `dashboard`（上游 `plugin_page_service.py::serialize_plugin_page` 与 `usePluginSidebarItems.ts` 均如此）。`title` / `description` 只能这样给，改 `index.html` 的 `<title>` 是**浏览器标签页**标题，不影响侧边栏。
- **只在用到默认之外的能力时才补其余字段**：漏写的后果是**静默不生效**（不报错）——
  - 要把页面挂到 ChatUI 消息卡片或右侧工作台：`target: chat_message` / `chat_workbench` / `chat_workbench_with_launcher`（不声明就只会是独立页面，永远进不了聊天消息）；
  - 要允许页面提交交互动作：`actions: [...]` 动作白名单（**独立页面不要声明**，声明了加载直接报错）；
  - 要显式指定契约版本：`version`。
- **版本门槛**：`views/` 页面目录自 AstrBot **4.29.0** 起被识别（更早只认 `pages/`）；`views[].title` 作页面标题显示自 **4.30.0** 起，4.29.x 上页面正常、显示名回落成 `dashboard`。本项目已用 `views/` 目录，故 `astrbot_version` 定为 `>=4.29.0`（不为标题显示硬抬到 4.30.0，也不接 i18n）。
- 新增/删除页面目录后要**重载插件**；只改静态资源刷新页面即可。
- 页面新增/改名/删除时，同步 README 功能板块与 CHANGELOG（规则见 [`readme.md`](readme.md) 的「何时必须更新 README」）。

## 通信只走 bridge

- 本项目从 **`window.AstrBotPluginPage`** 取 bridge（`app.js` 与 `config-view.js` 顶部：`window.AstrBotPluginPage || null`）。上游 SDK 同时提供 `AstrBotPluginView`（别名），本项目只读 `AstrBotPluginPage`——写新代码沿用同一个 key，别两个 key 混着取，否则会出现「同一个页面上 bridge 时而为 null」的诡异现象。
- 已用到的 bridge 能力：`ready()`、`onContext(handler)`、`getContext()`（读 `isDark`）、`apiGet(endpoint, params)`、`apiPost(endpoint, body)`。其余能力（`getLocale` / `getI18n` / `t` / `upload` / `download` / `subscribeSSE` / `unsubscribeSSE`）**本项目尚未使用**，需要时按上游 SDK 契约接入，不要假设已经接好。
- **初始化顺序**：`await bridge.ready()` → 套用宿主暗色状态 → 注册 `onContext()` 以便宿主切主题/切语言时重渲染 → 再拉数据首屏。`ready()` 失败只记 `console.warn`，不阻断渲染。
- **bridge 何时就绪（机制）**：AstrBot 把 SDK 的 `<script>` 注在 `</body>` 之前，也就是**晚于页面里所有内联/同步脚本、早于外部 `type="module"` 脚本**（module 默认 defer）。本项目已经在 `<head>` 显式写了 `<script src="/api/plugin/page/bridge-sdk.js"></script>`（首屏就要用 bridge），逻辑放在 body 末尾的 module 脚本里。**不要在内联脚本里同步读 bridge**，那一刻它还不存在。
- **`apiGet` / `apiPost` 的实际行为（本项目现状，别写成「禁止裸 fetch」）**：先走 bridge（`bridge.apiGet` / `bridge.apiPost`），**bridge 不存在时回退到直接 `fetch`** `/api/v1/plugins/extensions/astrbot_plugin_minecraft_queqiao/<endpoint>`。这个回退分支是刻意保留的，用于脱离 Dashboard 直接调试页面；它不是正常使用路径——页面在插件详情页里被沙箱 iframe 加载时拿不到 Dashboard 会话与 token，多数插件路由会 401。新代码一律通过 `this.apiGet('panel/prefs')` 这类封装调用，不要新增独立的后端调用方式。
- **实时流必须走 bridge 的 SSE**：页面跑在沙箱 iframe 里，拿不到 Dashboard 会话与 token，`EventSource` 也带不了鉴权头（必然 401）。后端已注册 `/events/stream`（`services/web_api.py::stream_events`），要接实时事件时用 `bridge.subscribeSSE(ep, handlers, params)` / `unsubscribeSSE(id)`，**不要 `new EventSource(...)`**。
  - 现状补充：前端目前**没有**用 SSE，靠定时轮询（`auto_refresh` 自动刷新、终端 4 秒增量拉取、监控实时链）拿数据。说「实时流走 bridge」是机制约束，不等于本项目已经接好 SSE；接入时还要在页面生命周期结束处补 `unsubscribeSSE`。
- endpoint 一律**不带插件名前缀**、不带前导 `/`：`this.apiGet('servers')`、`this.apiPost('panel/prefs', {...})`。

## 后端接口

- 路由在 `services/web_api.py::WebApiController.register_routes()` 里以一张 `routes` 表声明（`(路径, handler, methods, 描述)`），循环注册：

  ```python
  full_path = f"/{PLUGIN_NAME}{path}"
  self.context.register_web_api(full_path, handler, methods, desc)
  ```

  **路由必须带插件名前缀**（`/astrbot_plugin_minecraft_queqiao/stats`），页面侧 endpoint 不带；单条注册失败只记 `logger.warning`，不影响其余路由。
- 当前规模：未注入监控时 **32 条**路由，注入 `MonitorCollector` 后 **38 条**（多出 `/monitor/*`、`/personas`）。这个数字被 `tests_offline.py` 断言守着，**增删路由必须同步改断言**。
- handler 命名沿用现有风格：`get_*` / `set_*` / `update_*` / `create_*` / `delete_*` / `clear_*` / `stream_events`；动态段用 `<server_name>`、`<item_id>`，以关键字参数传给 handler（`async def get_server_status(self, server_name: str) -> Any`）。
- 响应工具一律用 `astrbot.api.web` 的 `json_response` / `error_response` / `stream_response`，不向业务代码暴露 FastAPI/Quart 原生对象。入参用 `request.query.get(...)`、`await request.json({})`。报错用 `error_response(msg, status_code=400)`（bridge 会 reject）；`{status:"ok",data}` 的自动解包只是兼容行为，别依赖。
  - `web_api.py` 对 `astrbot.api.web` 的导入有 `ImportError` 降级桩（离线自检用）；那只是为了测试能跑，**不是真实 API**。
- SSE 写法参考 `stream_events`：`stream_response(_event_generator(), content_type="text/event-stream")`，每帧以 `\n\n` 结尾；20 秒无事件发 `: ping` 注释行保活；生成器取消时在 `finally` 里 `unsubscribe(queue)`，别让订阅泄漏。
- **改接口契约要同时改前端与后端**，并同步 `tests_offline.py` 里对应的路由/契约断言。前端调用点有两处，都要看：`app.js`（实例方法 `this.apiGet/apiPost`）与 `config-view.js`（模块级 `apiGet/apiPost`）。
- 后端仍要校验页面传来的类型、数值范围与路径（页面数据一律不可信）。`set_panel_prefs` 是范例：白名单字段 + 类型检查 + 钳制 + 合并原子落盘。
- 依赖注入：`main.py` 构造 `WebApiController` 时传入 `server_manager` / `binding_service` / `image_bed` / `metrics` / `_configs` / `terminal_logs` / `monitor` / `panel_prefs` / 插件自身实例；`monitor` 为 `None` 时（旧测试桩）不注册监控与 `/personas` 路由。
- 面板改配置有**两条生效通道**，别混用：只改 `SOFT_CONFIG_KEYS` 里的「不影响连接」的开关时，`/config/server/update` 走落盘 + `apply_soft_config()` **就地生效**（不重连）；含其它键则触发 `reload_config()` 热重载（会断开全部连接、重启监控与内置图床）。
- **上传大小自己限（上游能力，本项目当前无上传路由）**：Dashboard 只对自家聊天上传路由限制体积（512MB），插件扩展路由没有统一上限。本项目图床测试用的是后端内置探针图，不经浏览器上传；日后若要 `bridge.upload()`，字段名固定 `file`，且必须在后端按 `upload.content_length` 或 `save_upload_stream(..., max_bytes=...)` 自己卡一道再决定报错文案。

## 沙箱限制（写页面之前先认清，别事后返工）

页面由 Dashboard 以 `<iframe sandbox="allow-scripts allow-forms allow-downloads">` 加载，响应头带 `X-Frame-Options: SAMEORIGIN`、`Content-Security-Policy: object-src 'none'; base-uri 'self'`、`Cache-Control: no-store`、`Referrer-Policy: no-referrer`。由此：

- **没有 `allow-same-origin`** → 页面是不透明源：`localStorage` / `sessionStorage` / `indexedDB` / `document.cookie` 一律不可用，**访问会直接抛 SecurityError**，不是返回空——「try/catch 包一下就能用」的假设无效（实测：tab 记忆写不进也读不出，静默回退默认值）。页面状态只能放内存或后端，刷新即丢。
- **没有 `allow-popups`** → `window.open()`、`<a target="_blank">` 一律被拦。别设计「新标签页打开」：要在别处使用的链接就复制文本、要走下载就用 `bridge.download()`。
  - 现状提醒：`app.js` 渲染图床测试结果的 URL 时用了 `<a href=... target="_blank" rel="noopener">`，在沙箱下点了不会有反应；要复制链接就给可选中文本。
- **不要拿嵌套 `<iframe>` 当主界面**：外层已是受限沙箱，内嵌页面继承同样限制，目标站还可能用 `X-Frame-Options: DENY` / `frame-ancestors` 直接拒载；需要外部页面时让用户自己开浏览器，或把那个能力做成插件后端接口。
- **不能访问父窗口 DOM / Dashboard 存储**（跨源，`window.parent.*` 会直接抛错，父页面只能经 bridge 与你通信）；`object-src 'none'` 表示别用 `<object>`/`<embed>`，`base-uri 'self'` 表示别用 `<base>` 指外部。
- 页面内容 URL 由 Dashboard 下发（带一次性路径令牌），**不要手动拼内容 URL、不要自己加 `asset_token`、不要用 `..` 跳目录**；页面内用 hash routing，别用需要真实文件的 history 路由。
- 无 cookie 意味着后端**不能**靠会话 cookie 认身份，鉴权只能靠 Dashboard 传下来的 bridge 通道。

### 前端持久化：权威值一律走后端（本项目最关键的一条）

因为上面的沙箱，**任何需要「跨刷新 / 跨设备保持」的状态，权威值都必须走后端落盘**：

- 落盘位置：`data_dir/panel_prefs.json`（`services/panel_prefs.py::PanelPrefsStore`，线程锁 + `.tmp` 重命名原子写入），读写 API 是 `/panel/prefs`（`GET` 取全量、`POST` 合并写）。
- 后端写入规则（`services/web_api.py::set_panel_prefs`）：**白名单字段**、逐字段类型与范围校验、越界钳制、只合并显式出现的字段。已支持字段：

  | 字段 | 语义 | 校验/钳制 |
  |---|---|---|
  | `active_tab` | 当前打开的视图（`all` / `image_bed` / 服务器名） | 字符串，≤64 字符，空串不写入 |
  | `auto_refresh` | 顶部自动刷新开关 | 布尔或 `"true"/"false"` |
  | `auto_refresh_interval` | 自动刷新间隔（秒） | 整数钳制到 10~3600，与前端 `setupAutoRefresh` 口径一致 |
  | `settings_collapsed` | 「功能设置」面板折叠 | 布尔或 `"true"/"false"` |
  | `terminal_days` | **仅旧客户端兼容** | 整数钳制到 0~30；前端已不再写入 |

- **例外：`terminal_days`（互通终端加载天数）已迁为「每台服务器独立配置」**——落在 `mc_servers` 条目顶层，走 `_conf_schema.json` + `ServerConfig` + `SOFT_CONFIG_KEYS` 软更新与 `/config/server/update`；前端按当前服务器读取（`terminalDaysFor()` 从 `configServers` 取，缺省 2、钳制 0~30）。`set_panel_prefs` 仍保留该字段只为兼容旧客户端缓存，**新代码不要往里写**。
- 浏览器存储最多作「**启动缓存**」：访问必须 `try/catch`，且加载后必须用异步拉回的后端值覆盖。现有做法：
  - 首屏先读 `localStorage`（`queqiao_active_tab`、`queqiao_auto_refresh`）加速恢复；
  - `init()` 里 `loadPanelPrefs()` 异步拉 `/panel/prefs`（5 秒超时保护），用后端值覆盖并重建定时器；`active_tab` 只切视图不回写，避免「读取即覆盖」；
  - 写入侧 `persistActiveTab()` 防抖 800ms 且值未变不发请求，`saveAutoRefreshPref()` 先吞掉 localStorage 异常再 `apiPost`，失败只 `console.warn`；
  - **不得**把用户可见状态只存在浏览器里。
- 新增需持久化的前端状态时：① 先在 `set_panel_prefs` 加白名单字段（含类型/长度校验与钳制）；② 前端异步写（`apiPost('panel/prefs', {...})`）+ 启动时异步恢复（`loadPanelPrefs` 分支）；③ 需要「保存即生效」而不想重连的服务器级开关，走 `SOFT_CONFIG_KEYS` + `/config/server/update`，别塞进 panel_prefs。

## 样式与文案

- **本项目自带一套设计 token**（`style.css` 顶部 `:root, [data-theme="light"]` / `[data-theme="dark"]` / `@media (prefers-color-scheme: dark)` 兜底）：`--bg-*`、`--text-*`、`--border-*`、`--accent*`、`--mc-*`（Minecraft 状态语义色）、`--terminal-*`（内嵌终端）。
- **本项目目前没有使用宿主注入的 `--astrbot-color-*`**，所以上游那句「结构色跟宿主」在本项目**尚未实现**——现状是自己给亮/暗两套值。新增页面沿用现有 token；如果希望跟随宿主主题配色，再逐步把结构色（背景、正文、次要文字、边框）换到 `--astrbot-color-*`，功能色（状态色、数据系列色、终端底色）继续写死。
- 主题同步三条路径（都在 `app.js`）：`?theme=dark|light` URL 参数预设；`prefers-color-scheme` 变化时在未显式设 `data-theme` 下跟随；`bridge.getContext().isDark` 决定首屏、`onContext()` 在宿主切换主题时重新套用。纯 CSS 能覆盖就不要监听。
- 颜色/间距一律走 CSS 变量，类名 kebab-case；不 import 外部 UI 框架，也不把颜色散落写进组件规则。亮暗两套都必须给：只写亮色那套在暗色主题下会发白/撞色。
- **文案现状：中文硬编码**。本项目没有 `.astrbot-plugin/i18n/<locale>.json`，也没有调用 `bridge.t()` / `getLocale()` / `getI18n()`，页面文案直接写在 `index.html` 与 `app.js` 里。
  - 上游能力（本项目如需多语言再接入）：视图标题/描述写 `.astrbot-plugin/i18n/<locale>.json` 的 `views.<name>.title` / `.description`，页面内文案用 `bridge.t("views.<name>.<key>", fallback)`；改 locale 文件后要重载插件。不要假设这套已经接好。
- **插入 DOM 的外部文本必须先转义**：`app.js` 顶部已有 `escapeHtml()`，服务器名、玩家名、终端内容、错误信息、URL 都在用。新代码在拼 `innerHTML` 前同样必须转义，不要把后端字符串直接塞进去。

## 自检

- **页面没出现** → 检查 `views/dashboard/index.html` 是否存在、插件是否启用、插件详情页是否刷新；是不是又建了 `pages/` 目录（同时存在时只认 `views/`，改动会静默失效）。
- **bridge 未定义** → 是否在 `<head>` 显式引了 `/api/plugin/page/bridge-sdk.js`、是否在外部 module 脚本里读取（别在内联脚本里同步读）；控制台出现 `window.AstrBotPluginPage not found; falling back to direct HTTP mode` 说明走了回退分支。
- **接口 404 / 401** → 后端路由是否带插件名前缀、前端 endpoint 是否多写了前缀或 `/`、是否多写了 query；401 通常是走到了 `fetch` 回退路径（沙箱内无会话/token）。
- **偏好刷新后丢失** → `set_panel_prefs` 是否加了该字段的白名单与钳制、前端字段名是否拼错、是否被 `loadPanelPrefs` 的后端值覆盖；不要试图靠 `localStorage` 解决（沙箱下会抛 SecurityError）。
- **终端加载天数不对** → 它是**每服 conf 字段**（`/config/server/update`），不是 `panel/prefs`。
- **面板改开关后要求重启才生效** → 该字段是否漏进 `SOFT_CONFIG_KEYS` 与 `apply_soft_config` 的解析分支。
- **上传为空** → 字段名必须是 `file`（本项目当前无上传路由）。
- **实时流 401 / 无数据** → 是否绕过了 `bridge.subscribeSSE`；前端当前用轮询，别以为 `/events/stream` 已生效。
- **本地回归** → `python3 tests_offline.py`（含路由条数、`/panel/prefs`、软更新键等断言）、`ruff check main.py core services handlers`、`python3 -m py_compile main.py core/*.py services/*.py handlers/*.py`。
