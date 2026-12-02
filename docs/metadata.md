# metadata.yaml 字段细则

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：`metadata.yaml` 的字段口径、`category` 市场分类取值、平台列表与 `views` 的声明边界，以及改完元数据之后要同步哪些文件。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 字段清单

| 字段 | 级别 | 规则 |
|---|---|---|
| `name` | 必填 | 与目录名一致的插件标识符，`astrbot_plugin_` 前缀，全局唯一。市场身份是 `author/name` |
| `desc` | 必填 | 详细描述，支持 Markdown。市场卡片与 WebUI 详情页的默认描述 |
| `version` | 必填 | **唯一版本源**：日常改动不递增，发版时才确认（流程见 [`changelog.md`](changelog.md)） |
| `author` | 必填 | 市场按 `author/name` 构造 `plugin_id`。**改 author 等于换插件身份**，老用户的更新会断掉 |
| `display_name` | 推荐 | 插件市场 / WebUI 展示名；README 中文 `h1` 取这个字段 |
| `repo` | 推荐 | 必须是 `https://github.com/<owner>/<repo>`（HTTPS GitHub 仓库；不许 http / SSH / 子目录 / release / issue URL）。市场据此做来源归属、安装与更新检查 |
| `short_desc` | 可选 | 紧凑 UI（卡片一行摘要）用的短描述 |
| `support_platforms` | 可选 | 列表，元素是 `ADAPTER_NAME_2_TYPE` 的 key（`aiocqhttp`、`telegram`、`discord`…）。**写 key，不写平台中文名或类名** |
| `tags` | 可选 | 搜索与筛选关键词。**全量口径、一个标签一个概念**（「消息转发」拆成「消息」「转发」），不因 README 头部只显示重点而删减 |
| `category` | 可选 | 市场分类归属，见下节 |
| `astrbot_version` | 可选 | PEP 440 版本范围（`>=4.16,<5`），不加 `v` 前缀。满足不了时插件被拦在加载前 |
| `views` | 可选 | 可视化视图的宿主与动作白名单声明。**默认不用写**：`views/<name>/` 放好即自动成为独立插件页面；只有要挂到 ChatUI 消息卡片/工作台、或要开 `actions` 时才声明，详见 [`views.md`](views.md) |

### 本项目现值

| 字段 | 本项目现值 | 说明 |
|---|---|---|
| `name` | `astrbot_plugin_minecraft_queqiao` | 与目录名一致 |
| `display_name` | `Minecraft 鹊桥互通` | README 中文版 `h1` 取这个值 |
| `desc` | `通过鹊桥模组连接 Minecraft 服务器，实现消息互通、图片互通、服务器管理与 AI 聊天` | 市场卡片与 WebUI 详情页沿用 |
| `version` | `v0.9.2` | **唯一版本源**；`main.py` 的 `@register` 版本号与两份 README 徽章只是辅助位置，不决定版本号 |
| `author` | `XTsat` | 市场身份为 `XTsat/astrbot_plugin_minecraft_queqiao` |
| `repo` | `https://github.com/XTsat/astrbot_plugin_minecraft_queqiao` | HTTPS GitHub 仓库根地址 |
| `tags` | `Minecraft`、`我的世界`、`鹊桥`、`消息互联`、`图片互通`、`群服互通`、`AI聊天`、`跨平台` | 全量检索关键词 |
| `astrbot_version` | `">=4.26.0"` | 按实际依赖定：`services/web_api.py` 依赖 `astrbot.api.web`，该模块自 v4.26.0 起才有 |
| `support_platforms` | **未生效** | 文件里当前写的是 `platform:`，加载器不读该字段，见下节注意 |
| `category` | 未填（可选字段） | 未填的影响见「市场侧行为」：不影响浏览与安装，只是不进任何分类标签 |
| `short_desc` | 未填（可选字段） | 不填时市场卡片回落到 `desc` |
| `views` | 未声明 | 本项目页面在 `pages/dashboard/`，走目录约定，见下节注意 |

> `tags` 口径差异（刻意保留）：上游模板的字段口径是「一个标签一个概念」，本项目按项目习惯保留复合词（`消息互联`、`群服互通`、`AI聊天`），细则见 [`readme.md`](readme.md) 的 tags 一节——不要为了对齐上游把既有标签拆散，那是检索口径变更，不是格式修整。

## 字段注意（本项目）

以下口径对照 AstrBot 源码核实（`astrbot/core/star/star_manager.py` 里构造 `StarMetadata` 的分支），与上面表格的「级别」列互补：表格说的是市场侧推荐强度，这里说的是**加载器实际读什么**。

- **必读**：`name`、`author`、`desc`、`version`
- **可选**：`repo`、`display_name`、`short_desc`、`astrbot_version`
- **列表字段**：加载器只读 `support_platforms`
- **视图**：`views` 缺省读 `metadata.get("views", metadata.get("pages", []))`
- **其它字段**：不认识的字段被**静默忽略**（不报错，也不生效）

### 注意：`platform` 不生效，平台列表要写 `support_platforms`

- 本项目 `metadata.yaml` 目前写的是 `platform:`（`aiocqhttp` / `wechatpadpro` / `telegram` / `discord`）。加载器**没有读取 `platform` 字段的分支**，所以它属于上面说的「不认识的字段」——这份平台列表**当前被静默忽略，不生效**。
- 改元数据时按 `support_platforms` 写，元素取 `ADAPTER_NAME_2_TYPE` 的 key（`aiocqhttp`、`telegram`、`discord`…），不写平台中文名或类名。
- 换字段名时顺手复核每个 key：**只保留真正跑通过的平台**。别按 README 宣传口径或「理论上能接」填——`support_platforms` 一旦生效，市场会据此判断该插件支持哪些消息平台，填错的代价是用户装上才发现不通。
- 这份列表与 README 里提到的平台不是同一件事：README 讲「支持哪些部署方式」，`support_platforms` 讲「实测接通过哪些适配器」。同步口径见下节「改动后要同步」。

### 注意：`views` 默认不写

- 本项目**没有**在 `metadata.yaml` 里声明 `views`。WebUI 页面位于 `pages/dashboard/`（`pages/` 是旧目录名，新版 AstrBot 仍作兼容别名；`views` 缺省时按 `pages` 列表兜底，所以不声明也能被当成独立插件页面）。
- 因此本项目的默认路径是**什么都不写**：页面靠目录约定被发现。只在真的越出默认范围时才补 `views` 声明——
  - 要把视图挂到 ChatUI 消息卡片 / 右侧工作台（`target: chat_message` / `chat_workbench` / `chat_workbench_with_launcher`）；
  - 要允许视图提交交互动作（`actions` 白名单；**独立页面不要声明**，声明后加载直接报错）；
  - 要显式指定 `title` / `description` / `version`。
- 独立插件页面**不需要**、也**不应该**为了「看起来规范」补 `views`：多一个声明就多一处静默失效的可能（漏字段不报错）。
- 声明形态、`views/` 与 `pages/` 的迁移规则、bridge 通信与错误兜底，见 [`views.md`](views.md)。新增/改名/删除页面目录后要**重载插件**，只改静态资源刷新即可。

## category：市场分类

`category` 是插件的**单一归属**，决定它出现在市场哪个分类标签下。

**填法**：单个字符串 ID，匹配 `[a-z0-9][a-z0-9_]*`（小写字母、数字、下划线）。不是列表，不写中文名。

**推荐的分类 ID**（按插件主要用途选一个）：

| ID | 中文名称 | 适用插件 |
|---|---|---|
| `utility` | 实用工具 | 通用小工具、生活信息查询 |
| `ai_context` | AI 对话 | 修改模型上下文或对话的插件：知识库、长期记忆、主动回复等 |
| `entertainment` | 娱乐 | 泛娱乐、群内小游戏 |
| `game` | 游戏 | 连接外部游戏 |
| `media` | 媒体 | 图片、音频、视频的处理与生成 |
| `productivity` | 效率 | 待办、日程、笔记、个人工作流 |
| `integration` | 外部集成 | 第三方平台或服务集成 |
| `platform_adapter` | 平台适配器 | 接入消息平台或协议 |
| `provider_adapter` | 提供商适配器 | 接入模型、语音或向量服务 |
| `other` | 其他 | 确实无法归类 |

选择原则：

- **按主要用途选一个**，不是按用到的技术。既是「媒体」又是「游戏」时，选用户找它时会点进去的那类。
- **选不出就不要硬塞 `utility`**——那是最容易被滥用的兜底项；真的跨类、都是次要用途时才用 `other`。
- **`tags` ≠ `category`**：`tags` 是可多值的搜索关键词（全量、单概念），`category` 是单值归属。不要把分类 ID 塞进 `tags` 当代替，也不要指望 `tags` 影响分类标签。
- 本项目如何定：`category` 当前未填，属于「还没选」而不是「已定但没写」。真要用，先按上面的口径想清楚用户会在哪个分类下找这个插件（它是连接外部 Minecraft 服务器的插件，对应表里的 `game` 一类），别为了让字段不空随手填 `utility`。

市场侧行为（决定这条要不要认真填）：

- 市场源维护者**在收录/更新索引时读取** `metadata.yaml` 声明的 `category`，填进插件记录的 `category` 字段。
- 记录的 `category` 引用的 ID **必须在同一个市场源的分类表里存在**。引用了未知 ID 的插件**不会报错**：仍可被浏览和安装，只是不出现在任何分类标签下——即「静默未分类」，这是最容易白填的一种失败。
- 插件安装时市场会把分类快照写进本地安装记录。**改了 `metadata.yaml` 的 `category` 不会立刻改变已安装用户看到的分类**，要等市场源重新收录。

**兼容性**：AstrBot 加载插件时只校验必填字段的类型与非空，**未知字段静默忽略**。所以新增 `category` 这类字段不会让旧版本报错，但反过来意味着「填了不生效也没人提醒你」——凡依赖新版才有的字段或行为（如 `views` 的 ChatUI target、`support_platforms` 的平台过滤），必须在 `astrbot_version` 里写下限，否则旧版本上会静默失效。

**不要自造字段**：`links`、`contributors` 等字段的取值形状以官方开发文档为准，本地拿不到结构就先不写——写错的字段会在所有派生项目里被复制传播，而且不会有任何报错。

## 改动后要同步

- **发版（本项目口径，三者必须是同一个号）**：
  - `metadata.yaml` 的 `version`（唯一版本源）
  - `CHANGELOG.md` 新版本段号 `## vX.Y.Z (YYYY-MM-DD)`（格式见 [`changelog.md`](changelog.md)）
  - `git tag vX.Y.Z`（推送同样先经用户确认）

  辅助位置**不是**版本源，日常提交不动，发版时一次性同步到同一版本号，不得残留旧号或自相矛盾的版本字样：`main.py` 的 `@register(...)` 版本号参数、`README.md` 与 `README_en.md` 的版本徽章（`img.shields.io/badge/version-vX.Y.Z`）。也不要新增别的重复版本号——需要展示版本时读 `metadata.yaml`。
- **改了 `display_name` / `desc` / `short_desc`**：README 头部标题（中文版 `h1` 取 `display_name`）、`README_en.md` 对应标题与描述、`.astrbot-plugin/i18n` 的 `metadata.*`（本项目当前没有该目录，此项暂不适用；引入 i18n 后必须一并同步）、README 徽章区。
- **改了 `category` / `tags` / `desc`**：市场展示要等市场源重新收录，发布说明里提一句；`desc` 同时要同步到两份 README 的描述行。
- **新增或修改 `support_platforms`**：只写真正跑通过的平台 key，别按 README 宣传口径填；同时确认 README 里没有把未实测的平台说成「支持」。
- **`astrbot_version` 变了下限**：`README.md` / `README_en.md` 里凡有「需 AstrBot 4.x 及以上」的硬限制说明都要同步；能由该字段表达的要求不在 README 重复一遍。

## 自检

- [ ] 必填四项非空，`name` 与目录名一致（本项目目录名 `astrbot_plugin_minecraft_queqiao`）
- [ ] `repo` 是合规的 GitHub HTTPS 仓库地址（`https://github.com/<owner>/<repo>`，无子目录、无 release/issue 路径）
- [ ] `category` 是上表之一的字符串 ID（单值），没和 `tags` 混用；未填时是「还没选」，不是随手填 `utility` 凑数
- [ ] `tags` 全量、无遗漏，没有把分类 ID 塞进 `tags`；本项目按 [`readme.md`](readme.md) 的 tags 口径保留复合词
- [ ] 用了新版才有的字段/能力 → `astrbot_version` 已写下限
- [ ] 没有出现官方文档里不存在的自造字段
- [ ] 平台列表写在 `support_platforms` 而不是 `platform`（本项目现状仍是 `platform`，改的时候一并处理），且每个 key 都实测跑通过
- [ ] 没有为独立页面补 `views` 声明；真要声明（ChatUI target / `actions`）已对照 [`views.md`](views.md) 的形态与限制
- [ ] 发版一致性：`metadata.yaml` 的 `version` = CHANGELOG 新版本段号 = `git tag vX.Y.Z`，`@register` 版本号与两份 README 徽章已同步
