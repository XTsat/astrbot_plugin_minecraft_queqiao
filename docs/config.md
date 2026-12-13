# 配置 Schema（_conf_schema.json）

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：`_conf_schema.json` 的字段格式与分组折叠、本项目真实的 schema 结构、新增/修改配置项流程、配置读取与默认值、运行时数据文件的持久化要求，以及面板「保存即生效」的落点。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 字段格式

- 新增配置项 → **先在 `_conf_schema.json` 补 schema**（`type` / `description` / `hint` / `default` / `options` …），再在代码中实现读写；schema 里有的项必须在 README 配置表中出现（漏写 = 文档不全）
- **格式是扁平字典**：顶层 key 就是配置项 key，值是该配置项的 schema 节点。**没有 `fields` 数组、没有 `schemaVersion` 之类的自造外壳**——AstrBot 直接把整个 JSON 当「key → 节点」解析，套错外壳等于一个配置项都不生成，也不报错（本项目已确认是真实扁平结构，见下方「本项目的真实结构」）
- 常用节点字段：

| 字段 | 说明 |
|---|---|
| `type` | 必填：`string` / `text` / `int` / `float` / `bool` / `object` / `list` / `dict` / `template_list` |
| `description` | WebUI 显示的配置名（文档里的「中文名」取它） |
| `hint` | 右侧问号里的补充说明，**不能当配置名** |
| `default` | 默认值 |
| `options` + `labels` + `subtitles` | 下拉 / 多选的取值与显示名 |
| `render_type` | 渲染方式：`"checkbox"` 把 `list` 渲染成多选框（本项目 `prefix.enabled_directions`、`quiet_hours.items` 用它） |
| `slider` | `{"min","max","step"}`，仅 int / float |
| `secret` | 密钥类字符串遮罩显示（本项目当前未使用：`access_token`、RCON 密码仍是普通 `string`；新增密钥类字段建议加） |
| `invisible` | 彻底隐藏（本项目只用在三个旧版迁移键上，见下） |
| `items` | `object` 的子 schema；`list` 的元素 schema |
| `templates` | `template_list` 的条目模板，每个模板有自己的 `name` / `hint` / `items`，可选 `display_item` / `hide_hint_in_list` |
| `_special` | 特殊控件，如本项目 `ai.persona_id` 用 `"select_persona"` 调人格选择器 |

- 配置分组用 `object` 嵌套表达（子 schema 放 `items`），WebUI 按层级展示；**不要在 schema 里发明分组字段**。什么时候分组、怎么折叠见「分组与折叠」
- **`hint` 只写用户必须知道的事**：填这一项前非知道不可的就写全（占位符与变量表、格式示例、取值后果都放这里，用户不用去翻 README）；不是非知道不可的原理、实现依据、变更历史、上游行为推演、内部提示词全文一律删掉。长度跟着必要性走——一句话够就一句，确实需要列 10 个占位符就列 10 个，**不以字数论好坏**。判据：假设用户只点开这一条问号，能不能把值填对？能就是够用，多的都是噪音。
- 让用户选模型用 `_special: "select_provider"`，**留空 = 当前会话的对话模型**（回落当前会话模型，必须留空可用）；解析与失败处理见 [`llm.md`](llm.md)。
- 配置项在文档（README 配置表、CHANGELOG）中引用时，**中文名在前、英文 key 在后**：统一写成「中文名（`key`）」，例如「图床上传超时（`image_upload.timeout`）」「AI 触发前缀（`prefix.game_to_ai`）」；中文名取自 `_conf_schema.json` 的 **`description`** 字段（`hint` 是问号提示，不要用它当配置名），`key` 用反引号包裹
- 配置持久化：`self.config[...]` 读写 → `self.config.save_config()` 保存；面板链路由 `config.save_config_async(new_conf)` 原子落盘（见「面板『保存即生效』路径」）
- 数据文件存于插件数据目录（`StarTools.get_data_dir("astrbot_plugin_minecraft_queqiao")`，即 `core/constants.py` 的 `PLUGIN_DATA_DIR`）。**不要写进插件自身目录**：插件目录在更新/重装时会被整体覆盖，用户数据会直接丢失
- 写操作持锁（`asyncio.Lock` 或线程锁），读写用 `encoding="utf-8"` + `ensure_ascii=False`
- 原子写入：先写 `.tmp` 再 `replace`

### 本项目的真实结构（不是示例）

`_conf_schema.json` 是**真实扁平结构**：顶层 key 即配置项 key。顶层共 6 个键：

| 顶层 key | type | 说明 |
|---|---|---|
| `enabled` | bool | 启用 Minecraft 鹊桥互通（插件总开关） |
| `mc_servers` | `template_list` | MC服务器列表，每一行是一台服务器条目 |
| `image_upload` | `object` | 图片转存服务分组：`enabled`（总开关）/ `timeout`（上传超时）/ `services`（图床条目 `template_list`） |
| `enable_image_upload` | bool | **旧版**根级开关，`invisible: true`，仅作迁移来源 |
| `image_upload_timeout` | int | **旧版**根级上传超时，`invisible: true`，仅作迁移来源 |
| `image_upload_services` | list | **旧版**根级图床条目，`invisible: true`，仅作迁移来源 |

- **旧键只作迁移来源，不再新写**：`core/models_config.migrate_image_upload_config()` 在启动时把旧值搬进 `image_upload` 分组并复位旧键（整组仍是默认值时才让旧键接管，避免覆盖用户在新结构里的修改）。读取一律走 `core.models_config.image_upload_settings()`（新分组优先、旧键兜底），业务代码**不得**直接读 `self.config["enable_image_upload"]` 之类的旧键
- `image_upload.services` 的 `template_list` 模板：`builtin_http`（内置图片HTTP服务）、`custom`（自定义图床），以及预填好的 `imglink` / `img402` / `pngurl` / `anyapi` / `see` / `imgbb`
- `mc_servers` 的条目模板 `templates.server`（`name: "MC服务器"`、`display_item: "server.display_name"`）下设 14 项——10 个 `object` 分组 + 4 个叶子项：

| 条目内的 key | type | 说明 |
|---|---|---|
| `enabled` | bool | 启用此服务器 |
| `target_sessions` | list | 目标会话（消息互通的目标会话 UMO 列表） |
| `server` | object（10 项） | 鹊桥连接信息：`server_name` / `display_name` / `display_name_default` / `ws_mode` / `ws_url` / `reverse_host` / `reverse_port` / `reverse_path` / `access_token` / `client_origin` |
| `ai` | object（5 项） | AI 对话：`persona_id` / `session_mode` / `history_turns` / `new_command` / `reset_command` |
| `prefix` | object（4 项） | 触发前缀：`enabled_directions`（多选框）+ `group_to_game` / `game_to_group` / `game_to_ai` |
| `format` | object（6 项） | 消息格式：`broadcast_format` / `platform_names` / `forward_chat_format` / `broadcast_color` / `mark_option` / `mark_emoji_id` |
| `forward` | object（6 项） | 转发内容：`forward_chat_to_astrbot` / `forward_join_leave_to_astrbot` / `forward_death_to_astrbot` / `forward_achievement_to_astrbot` / `enable_local_translation` / `forward_bot_self_messages` |
| `image` | object（6 项） | 图片转发：`forward_image_to_mc` / `chatimage_name` / `forward_image_from_mc` / `mc_image_mode` / `e33chat_media_dir` / `e33chat_image_max_edge` |
| `notify` | object（6 项） | 连接通知：`on_connect` / `on_connect_format` / `on_connect_fail` / `on_connect_fail_format` / `fail_delay` / `slp_address` |
| `quiet_hours` | object（4 项） | 免打扰时段：`enabled` / `start` / `end` / `items`（多选框） |
| `terminal_days` | int | 互通终端加载最近几天的日志分片 |
| `text2image` | bool | 将服务器信息渲染为图片输出 |
| `cmd` | object（9 项） | 远程指令配置：`enabled` / `cmd_white_black_list` / `cmd_list` / `bind_enable` / `custom_cmd_list` / `rcon_enabled` / `rcon_host` / `rcon_port` / `rcon_password` |
| `reconnect` | object（4 项） | 重连配置：`reconnect_interval` / `max_reconnect` / `low_frequency_threshold` / `low_frequency_interval` |

- **多服务器配置一律落在 `mc_servers` 条目内**，不要新增平级「服务器名」字段——同一能力要按服区分时，加在条目模板里，而不是加到根级
- 条目模板上还有 `display_item`（列表里显示哪个字段）与 `hide_hint_in_list`（列表行不重复显示 hint），新增条目类型时一并考虑

## 最小可用示例

上游通用示例（只示意节点形状）。本项目**没有** `timeout` / `api_key` / `notify_admin` 这几个顶层键，也不要照抄 `forward_image` 之类字段——本项目真实的顶层键是上表的 6 个：

```json
{
  "timeout": {
    "type": "int",
    "description": "请求超时时间（秒）",
    "hint": "超过该时长未响应即判定失败并重试",
    "default": 30,
    "slider": {"min": 1, "max": 300, "step": 1}
  },
  "api_key": {
    "type": "string",
    "description": "API Key",
    "secret": true,
    "default": ""
  },
  "rules": {
    "type": "template_list",
    "description": "规则列表",
    "default": []
  },
  "notify_admin": {
    "type": "bool",
    "description": "失败时通知管理员",
    "default": true
  }
}
```

本项目真实节选（结构照抄、字段有删减）：

```json
{
  "enabled": {
    "type": "bool",
    "description": "启用 Minecraft 鹊桥互通",
    "default": true
  },
  "mc_servers": {
    "type": "template_list",
    "description": "MC服务器列表",
    "default": [],
    "templates": {
      "server": {
        "name": "MC服务器",
        "hint": "通过鹊桥连接的 MC 服务器配置",
        "display_item": "server.display_name",
        "hide_hint_in_list": true,
        "items": {
          "enabled": {"type": "bool", "description": "启用此服务器", "default": true},
          "prefix": {
            "type": "object",
            "description": "触发前缀",
            "items": {
              "enabled_directions": {
                "type": "list",
                "description": "转发渠道",
                "options": ["group_to_game", "game_to_group", "game_to_ai"],
                "labels": ["群 → 游戏", "游戏 → 群", "游戏 → AI"],
                "render_type": "checkbox",
                "default": ["group_to_game", "game_to_group", "game_to_ai"]
              },
              "game_to_ai": {
                "type": "string",
                "description": "游戏 → AI 触发前缀",
                "hint": "游戏内聊天以此开头才触发 AI，不再转发到群；留空 = 全部触发",
                "default": "#"
              }
            }
          }
        }
      }
    }
  },
  "image_upload": {
    "type": "object",
    "description": "图片转存服务",
    "items": {
      "enabled": {"type": "bool", "description": "启用图片转存服务", "default": false},
      "timeout": {"type": "int", "description": "图床上传超时（秒）", "default": 30},
      "services": {"type": "template_list", "description": "图片转存服务列表", "default": []}
    }
  }
}
```

## 分组与折叠

**每个类别单独成一个 `object` 组**——组是分类的载体，不是布局技巧：

- **组名与 README 配置表的分类标题同名、一一对应**，不同名即 bug。词表收敛在 `基础` / `触发` / `输出` / `数据` / `高级` / `调试`，别每个插件自创：每个组都要多一份 `config.<组名>.description` 的 i18n。
- **单组 ≥2 项才成组**：1 项的类别并入相邻组；≤4 项且单一用途的插件直接平铺，不必为了分组而分组。
- **嵌套最多 2 层**（类别 → 子类别）：插件配置对话框宽 900px，每层嵌套吃掉约 40px（`padding-left` + 卡片内外边距），第 3 层起右侧放不下「配置名 + 控件」。
- **默认全部展开**。只有组内全是调数值 / 无副作用项的组才写 `"collapsed": true`，且折叠组 ≤3 个——折叠状态只在当前页面实例内记住，重开对话框回到 schema 默认，「默认折叠」是**每次打开都要重新点一次**，收得越多成本越高。
- 折叠组里每一项取默认值时插件都必须能正常工作：凭据（`api_key` / `token`）、目标对象选择器（群 / 会话 / 模型）、功能开关属于「必须为非空 / 为真 / 选中」才可用，落进折叠组说明**分类错了**——先把该类别独立成展开组，其次让整组保持展开，不要为了折叠去挪项。
- 加 `enabled` 之类的总开关前，先确认平台级插件启停（插件卡片上的开关）是否够用；够用就别加——没有这个配置项，才没有「开关放哪」的问题。
- 组标题取 `description`、副标题取 `hint`（`obvious_hint: true` 让 hint 前置 ‼️）；`invisible: true` 是彻底隐藏，**不能代替折叠**。

**`collapsed` 的生效范围（写错静默失效）**：

| 位置 | 可折叠 |
|---|---|
| `type: "object"` 的组（第二层及以下） | ✅ `collapsed: true` 默认收起，点标题展开 |
| 最外层 / 根对象 | ❌ 不可 |
| 叶子项（`string` / `int` / `float` / `bool` / `text` / `secret`） | ❌ 写了无效 |
| `template_list` / `dict` / `list` | ❌ 不可 |

> AstrBot 自己的 `astrbot/core/config/default.py` 里有大量写在**叶子项**上的 `collapsed: true`，那是核心设置页「更多配置」折叠区的机制（搜索时还会自动展开），**对插件配置不适用**——照抄会静默无效。

示例（基础展开、高级默认收起、高级下再嵌一层网络）：

```json
{
  "basic": {
    "type": "object",
    "description": "基础",
    "items": {
      "api_key": {"type": "string", "description": "API Key", "secret": true, "default": ""},
      "timeout": {"type": "int", "description": "超时时间（秒）", "default": 30}
    }
  },
  "advanced": {
    "type": "object",
    "description": "高级设置",
    "hint": "通常无需修改",
    "collapsed": true,
    "items": {
      "max_concurrency": {"type": "int", "description": "并发上限", "default": 3},
      "network": {
        "type": "object",
        "description": "网络",
        "collapsed": true,
        "items": {
          "proxy": {"type": "string", "description": "代理地址", "default": ""},
          "verify_ssl": {"type": "bool", "description": "校验 SSL 证书", "default": true}
        }
      }
    }
  }
}
```

验收：只看组标题能说出插件有哪些能力 / 每个折叠组里没有决策项 / README 分类名与 schema 组名一致 / 叶子项上没有 `collapsed`。

### 本项目现状（与上面的规则逐条对照）

- **组名沿用本项目既有的 `description`**（`鹊桥连接信息` / `AI 对话` / `触发前缀` / `消息格式` / `转发内容` / `图片转发` / `连接通知` / `免打扰时段` / `远程指令配置` / `重连配置` / `图片转存服务`），**没有**套用上游词表（`基础` / `触发` / …）。本项目 schema 已成型且被 README 与代码引用，改名会让已保存配置、文档与截图集体对不上——保持「组名 ↔ README 小节标题」一一对应即可，不为了对齐词表做无意义重命名。新增组名时优先复用上表已有的词。
- **`image_upload` 是根级 `object` 组**：它同时承载 `enabled`（总开关）+ `timeout` + `services`，三项各司其职，满足「≥2 项才成组」。但它位于**最外层**，按上表**不可折叠**——所以它和 `mc_servers` 一样常驻展开。这是本项目现状，不为了能折叠去拆结构或下移层级。
- **层级深度**：`mc_servers` 条目内是「组 → 叶子」两层（如 `prefix` → `game_to_ai`），`image_upload` 是「根级组 → 叶子」一层；`image_upload.services`、`mc_servers` 本身是 `template_list` 容器，**不算分组层**，也**不可折叠**（写 `collapsed` 无效）。
- **当前 schema 里没有任何 `collapsed: true`**：全部组默认展开，符合「默认全部展开、折叠组 ≤3」。要新增折叠组时按上面的规则判断，别把 `prefix` / `AI 对话` / 图片转发这类带功能开关的组藏起来。
- **`invisible: true` 只用在三个旧版迁移键上**（`enable_image_upload` / `image_upload_timeout` / `image_upload_services`），它们的存在理由是「迁移来源 + 不让用户误改」，不是「折叠替代品」；不能拿 `invisible` 隐藏用户仍需要改的项。
- **三个方向开关只保留一处**：`prefix.enabled_directions` 一个多选框（`type: "list"` + `render_type: "checkbox"` + `options`/`labels`）就是群→游戏 / 游戏→群 / 游戏→AI 三个总闸，运行时仍读三个扁平布尔，由 `PREFIX_DIRECTION_FLAGS` 双向翻译。**同一开关不得在配置里出现两处**——再加一个布尔就等于制造两份互相覆盖的真相。
- **总开关的层级是三层，各有作用域**：插件级 `enabled`（整个插件）、服务器条目级 `enabled`（单台服务器）、`image_upload.enabled`（图片转存子系统）。新增开关前先确认现有层级能不能表达；能表达就别加第四层。

## 新增 / 修改配置项（5 步，缺一即未完成）

1. 改 `_conf_schema.json`（**真实扁平结构**；服务器字段放进 `mc_servers` 条目模板，按现有分组归位，不新增平级「服务器名」字段）
2. 改 `core/models_config.py`：加 `ServerConfig` 字段 + 补 `from_dict()` 的兜底解析（缺字段回落 `_conf_schema.json` 的默认值）
3. 业务代码读取保持**防御式**：WebUI 传来的值可能是字符串，用 `_to_bool` / `_to_int`（范围项用 `_to_int_clamped`）转换，非法输入回落默认值
4. 更新 `README.md` 与 `README_en.md` 的配置表（中文为权威源，先改中文再同步英文）
5. 面板可改的字段**同时**处理「保存即生效」路径（`SOFT_CONFIG_KEYS` 软更新 + `/config/server/update`），避免要求用户重启或重载

- **新增 AI 相关配置项必须同时进 `SOFT_CONFIG_KEYS` 与 `apply_soft_config` 的解析分支**，否则面板保存后要热重载才生效（配置读取与运行时属性名对齐的原则见「配置读取与默认值」）
- 只改默认值 / 文案 / hint 时也走同一张表核对：schema 改了默认值 → `ServerConfig` 的兜底默认值同步改，否则运行时与 WebUI 显示不一致

## 配置读取与默认值

- 配置持久化：`self.config[...]` 读写 → `self.config.save_config()` 保存（面板链路用 `save_config_async()`，见下节）
- 服务器字段解析**集中在** `ServerConfig.from_dict()`，缺字段回落到 `_conf_schema.json` 的默认值；条目按 `self.config.get("mc_servers", [])` 逐条解析，`server_name` 为空或重复的条目会被跳过并告警
- 读取时防御式转换：布尔 / 整数用 `_to_bool` / `_to_int`，带范围的项用 `_to_int_clamped(value, default, lo, hi)`（如 `ai_history_turns`、`terminal_days`、`e33chat_image_max_edge`），非法输入回落默认值
- 图片转存配置的读取**一律**走 `core.models_config.image_upload_settings(self.config)`，不要在业务代码里分别取新分组 / 旧根级键
- **前缀（只管配置侧的落点，语义细节见 [`queqiao.md`](queqiao.md)）**：
  - schema 上成对落在 `prefix` 分组：一个多选框 `prefix.enabled_directions`（三个方向的总闸）+ 三个前缀字符串 `prefix.group_to_game` / `prefix.game_to_group` / `prefix.game_to_ai`
  - 运行时映射到**扁平属性**（`enable_relay_to_mc` / `forward_chat_to_astrbot` / `enable_ai_chat`），由 `core/models_config.PREFIX_DIRECTION_FLAGS` 双向翻译：`normalize_entry()` 读成扁平视图，`fold_entry()` 由布尔推导列表写回 `enabled_directions`
  - **同一开关不得在配置里出现两处**（schema 只有 `enabled_directions`，不再有独立布尔叶子）
  - **面板保存必须写回 `payload.prefix`**：`update_config_server` 会读 `payload.prefix` 的三个前缀与 `enabled_directions`，并同步扁平布尔与列表——漏读表现为「保存后又被旧值覆盖」，改这段时不可回归
  - `forward_chat_prefix` 与 `ai_chat_prefix` 互相包含时 `ServerConfig.prefixes_conflict` 为真，**启动时告警**：两者竞争同一条游戏内聊天
- 逐项语义（留空 = 全部命中、词边界匹配走 `prefix_matches()`、指令事件不进 AI 分支等）见 [`queqiao.md`](queqiao.md) 的「AI 触发与三个前缀」节，本页不重复

## 运行时数据文件与持久化

数据目录：`StarTools.get_data_dir("astrbot_plugin_minecraft_queqiao")`。**禁止把用户数据写进插件自身目录**——更新 / 重装会整体覆盖插件目录，数据直接丢失。

| 路径 | 内容 |
|---|---|
| `bindings.json` | 外部账号 ↔ 游戏 ID 绑定 |
| `panel_prefs.json` | 面板偏好（`active_tab` / `auto_refresh` / `auto_refresh_interval` / `settings_collapsed`）；权威性与沙箱约束见 [`views.md`](views.md) |
| `terminal_logs/YYYY-MM-DD.json` | 互通终端日志（按天分片，默认保留 30 天，每服环形 300 条） |
| `monitor/<server>/YYYY-MM-DD.jsonl` | TPS / 延迟采样（按天分片） |
| `monitor/settings.json` | 监控设置（采集间隔、保留期等） |
| `conf_backups/YYYYMMDD-HHMMSS.json` | 面板保存前的配置备份（自动生成，备份失败不阻断保存） |

写入要求（新增任何落盘代码都必须满足）：

- `encoding="utf-8"` + `ensure_ascii=False`
- **原子写入**：先写 `.tmp` 再 `replace`
- **写操作持锁**：`asyncio.Lock` 或线程锁
- 旧版单文件（如 `terminal_logs.json`）在**启动时迁移**并备份 `.bak`（实现见 `services/terminal_log.py`）
- 运行期统计（`metrics`）与跨会话持久化（`terminal_log`）不要混用：前者重启清零，后者才是落盘真相

## 面板「保存即生效」路径

路由集中在 `services/web_api.py::WebApiController.register_routes()`，改字段时必须同时看前端（`views/dashboard/`）与这里的落盘分支：

| 路由 | 用途 |
|---|---|
| `/config/server/update` | 改一台已配置服务器的字段 / 启用状态（面板与配置视图共用） |
| `/config/server/create` / `/config/server/delete` | 新建 / 删除服务器条目 |
| `/config/save` | 保存整份插件配置（`save_config_full`：配置视图的「保存并重载」） |
| `/config/image_bed/*`、`/image_bed/switch` | 图床条目增删改、总开关与上传超时 |
| `/panel/prefs` | 面板偏好（白名单字段 + 钳制校验 + 合并原子落盘） |

- **定位与合并**：`/config/server/update` 用 `index` 或 `server_name` 定位条目，**只有显式出现在请求体里的字段才覆盖**（避免前端漏传把已有配置清空；`access_token` 传空串表示清空、不传表示保持原值）；改完先 `fold_entry()` 折回分组结构再落盘
- **免重载判定**：请求体里变动的键（摊平后）**全部**落在 `main.py` 的 `SOFT_CONFIG_KEYS` 内 → 走 `_write_config()` + `apply_soft_config()` 就地生效，**不断开连接**；只要有一个非软键 → 退回 `_persist_config()`（配置备份 + `save_config_async()` + `reload_config()` 热重载）
- `apply_soft_config()` 未命中运行时实例（该服务器未启用 / 无实例）时返回 `False`，调用方补一次 `reload_config()`，保证磁盘配置与运行态一致
- 图床保存只重建图片转存子系统（`apply_image_bed_config()`：先停内置 HTTP 监听再重建），**不重连任何 MC 服务器**——保存图床不该引发全服抖动
- **`payload.prefix` 写回**是硬约束：面板把三个前缀与 `enabled_directions` 放在 `prefix` 分组提交，后端按「显式出现」合并并同步三个扁平布尔；漏读表现为「保存后又被旧值覆盖」
- 新增「面板可改」字段的接入清单：① `SOFT_CONFIG_KEYS` 加键（确认确属不影响连接的开关）② `apply_soft_config()` 加解析分支（类型转换 + 范围钳制）③ `update_config_server` 从请求体（可能带分组）取出并写回条目 ④ 前端按当前服务器读写该字段 ⑤ `tests_offline.py` 的 conf↔代码一致性断言同步

## README 配置板块怎么写

- **配置表是备查资料，不是配置入口**：用户在 WebUI 插件详情页的设置里直接改配置、改完即时生效，很少专门翻 README 找配置项——所以阈值放低（能折叠就折叠），说明列写短，只讲「这一项控制什么」。
- 配置少就不分类：**≤ 4 项**直接一张表，不为了对称硬拆小节。
- 更多就按类别分组：每类一个 `###` 子标题 + 该类一张表，顺序按用户上手顺序（基础/常用在前，进阶/排障在后）；**分类要与 `_conf_schema.json` 的真实结构对得上**（顶层 key 与 `object` 分组），不要写出 WebUI 里根本不存在的分组。本项目 README「配置」板块的现有小节（服务器连接信息 / 消息转发配置 / 服务器连通通知 / 免打扰 / 图片转发 / AI 聊天配置 / 指令配置 / 插件配置 / 重连配置）就对应 `mc_servers` 条目内的各个 `object` 组与顶层键——**改 schema 分组名或新增分组时，README 小节标题与 `_conf_schema.json` 的 `description` 要一起改**。
- **单类 ≥ 4 项就折叠**（不必等到单类 > 10 行），或属于纯参考内容（逐字段明细、平台对照表、模板变量）时，把该类整表包进 `<details>` 折叠，`<summary>` 自解释（类别名 + 项数）：

```markdown
<details>
<summary>服务器连通通知（6 项）</summary>

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| 断连静默期（`notify.fail_delay`） | int | `60` | 断线超过该时长仍未恢复才发失败通知，期间连回则完全不通知 |

</details>
```

- **关键配置不进折叠**：首次使用必须填的（功能总开关、必填地址、Token）留在外面；折叠只装「不读也能用」的参考内容。
- **折叠在 WebUI 会降级**：AstrBot 插件详情页内嵌的 README 会过滤 `details` / `summary` 标签（README 弹窗与 GitHub 正常折叠），折叠块在那里变成普通文字、表格照常显示——因此折叠内容必须自洽可读，不能靠折叠藏必要信息。
- 表格列固定「配置项 / 类型 / 默认值 / 说明」；配置项写「中文名（`key`）」（规则见本文「字段格式」节），类型全篇统一（写 schema 的 `type`，或写 WebUI 里的中文类型），不要一张表里混用两种写法。
- 图床条目这类 `template_list` / 多模板结构，README 按「通用字段 + 各模板差异」组织，通用字段一张表、模板差异一张表并折叠（现有 README 的「预配置图床模板」小节即此写法）；模板新增 / 删除时同步该表
- 双语：中文 `README.md` 是权威源，改完配置表再同步到 `README_en.md`，章节结构保持一致（细则见 [`readme.md`](readme.md)）
