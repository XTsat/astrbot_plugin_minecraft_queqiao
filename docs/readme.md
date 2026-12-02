# README 维护

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：`README.md` / `README_en.md` 的写作视角、头部表头、四大结构（含配置板块写法）、更新时机、双语同步与格式约束。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## 写作视角（面向用户）

README 的读者是**插件使用者**（服务器管理员、群成员），不是开发者。只写用户能直接用到的东西：

- **该写的**：能做什么（能力清单）、怎么装（默认一句话：插件市场 / WebUI 安装页安装）、怎么配（配置表）、怎么用（指令表与示例）、确有需要提前告知的限制（版本、协议端只在有明确限制时才写，见「README 四大结构」）。
- **不该写的**：实现原理与设计理念、架构分层与模块划分、算法与数据结构、内部调用流程、类名/函数名/文件路径、性能优化手段、依赖内部实现。
- **代码只贴用户要用的最小片段**：安装命令、配置项、指令示例；不贴内部实现代码。
- **技术细节翻译成用户语言**：不写「断连时 `_fail_pending()` 清空所有未决请求」，写「连接断开时，正在等待响应的请求会立刻结束并提示失败」。
- 判断标准：使用者只读 README，就能独立完成安装 → 配置 → 使用 → 排障。
- **常见问题按需写**：只有用户真的踩到、并且会反复问的排障问题才补「常见问题」小节，一条给一个结论；没有这类问题就不建该小节，也不为凑结构造条目。

正反例：

```markdown
- ✅ 群消息里的图片会转发进游戏，由玩家安装的 ChatImage 模组渲染
- ❌ 图片经内部组件重建后序列化为组件树，再交给渲染 worker 输出
```

## 头部的表头格式

本项目维护 **两个** README：`README.md`（中文）+ `README_en.md`（英文），**中文版为权威版本（源）**，任何修改先落中文版、再同步到英文版（方向规则见「双语文档同步」）。表头格式如下（**元素间不留空行**）：

**首行固定放图标**：`<img src="logo.png" alt="插件名" width="160" />`——`logo.png` 与 README 同目录、用相对路径引用（不写 GitHub raw 绝对链接、不复用 `metadata.yaml` 的远程图标地址）；`alt` 必填（中文版写 `display_name`，英文版写英文插件名），宽度固定 `160`，不加圆角/阴影等额外样式；中英两版都要有。其余元素包在 `<div align="center">` 里且**元素间不留空行**。

**中文版（`README.md`）：**

```html
<div align="center">
<img src="logo.png" alt="Minecraft 鹊桥互通" width="160" />
<h1>Minecraft 鹊桥互通</h1>
<p><strong>通过鹊桥模组连接 Minecraft 服务器，实现消息互通、图片互通、服务器管理与 AI 聊天</strong></p>
<!-- 版本徽章：本项目在 desc 与 tags 之间保留，发版时同步更新为 metadata.yaml 的 version -->
<p><img alt="version" src="https://img.shields.io/badge/version-<版本号>-blue"></p>
<!-- sub 行只挑插件真正的重点功能（可为 metadata tags 的变体），全量标签留在 metadata.yaml 的 tags -->
<p><sub>Minecraft &nbsp;&nbsp; 我的世界 &nbsp;&nbsp; 鹊桥 &nbsp;&nbsp; 消息互联 &nbsp;&nbsp; 图片互通 &nbsp;&nbsp; AI聊天</sub></p>
<p><strong>中文</strong> &nbsp;/&nbsp; <a href="README_en.md">English</a></p>
</div>
```

**英文版（`README_en.md`）：**

```html
<div align="center">
<img src="logo.png" alt="Minecraft Queqiao" width="160" />
<h1>Minecraft Queqiao</h1>
<p><strong>Connect Minecraft servers to AstrBot via the QueQiao mod for message and image bridging, server management and AI chat</strong></p>
<!-- 版本徽章与中文版保持同一版本号 -->
<p><img alt="version" src="https://img.shields.io/badge/version-<版本号>-blue"></p>
<!-- list only the plugin's headline features here; the full tag list lives in metadata.yaml -->
<p><sub>Minecraft &nbsp;&nbsp; QueQiao &nbsp;&nbsp; Message Bridge &nbsp;&nbsp; Image Bridge &nbsp;&nbsp; AI Chat</sub></p>
<p><a href="README.md">中文</a> &nbsp;/&nbsp; <strong>English</strong></p>
</div>
```

### 命名规则

- **中文版 h1**：直接取 `metadata.yaml` 的 `display_name`（本项目为 `Minecraft 鹊桥互通`）。
- **英文版 h1**：取插件名 `astrbot_plugin_xxx` 中的 `xxx` 部分，拆分为单词后每个首字母大写；**本项目沿用现有标题 `Minecraft Queqiao`**——`Queqiao` 视为专有名词（鹊桥），不再拆成 `Que Qiao`。
- **desc**：中文版用 `metadata.yaml` 的 `desc`；英文版做地道翻译。
- **tags**：`metadata.yaml` 的 `tags` 是**市场检索用的全量关键词清单**（供市场分类与搜索），**不因为 README 头部放不下就删减**，也不要为了「一个标签一个概念」把本项目的既定词表拆碎（本项目为 `Minecraft` / `我的世界` / `鹊桥` / `消息互联` / `图片互通` / `群服互通` / `AI聊天` / `跨平台`）。README 头部的 `<sub>` 行只挑**插件真正的重点功能**，数量不硬性限定，按重要性排序，用 `&nbsp;&nbsp;` 分隔；措辞可以是 `tags` 的更短变体（如 `群服互通` 写成 `Message Bridge`），但必须是插件真实具备、用户能感知的能力，**不虚构、不夸大**。中文版用中文标签，英文版用英文标签。

### 版本徽章（本项目与上游模板的差异）

本项目**在 desc 与 tags（`<sub>` 行）之间保留 version badge**，中英两版都有：

- 这是与上游模板的刻意差异，**不按上游骨架删掉徽章**——它让用户在插件市场 / README 首屏直接看到当前版本。
- 徽章版本号与 `metadata.yaml` 的 `version` 是同一个值：日常提交**不动**徽章；**准备发版时**与 `@register` 的版本号一起同步到同一版本号（规则见 [`changelog.md`](changelog.md) 的「版本号」与 [`commit.md`](commit.md) 的「版本号规范」）。
- 徽章只是辅助信息，**不是版本源**；需要「插件版本」时一律以 `metadata.yaml` 的 `version` 为准。

## README 四大结构

README 正文严格按以下 4 大板块组织，但不强制使用 `##` 标题层级，可灵活组合：

| 板块 | 内容 | 说明 |
|------|------|------|
| **一、功能/介绍** | 功能介绍、特性列表、用户使用场景、截图/演示 | 独立板块 |
| **二、指令** | 命令表格（命令、权限、说明）、使用示例 | 独立板块 |
| **三、配置** | 配置项表格（配置项、类型、默认值、说明）、`_conf_schema.json` 说明；配置项多时按类别分小节、长尾表折叠（见下方「配置板块怎么写」） | 独立板块 |
| **四、其它** | 依赖要求、常见问题、贡献指南、鸣谢等；确有需要提前告知的限制（某功能要求更高版本、只支持某些协议端）才补「前提」 | 剩余所有内容放这里 |

注意点：

- 板块 4 是兜底区域，不强制子标题顺序。**默认不写分步「安装/快速开始」**：插件从插件市场或 WebUI 安装页装完即用，依赖由 AstrBot 自动安装，AstrBot 版本由 `metadata.yaml` 的 `astrbot_version` 在安装/加载时拦截，把「克隆到某目录 → 重启 → 重载」三步抄进 README 只是噪音。确实需要手动安装时才补安装步骤（例如插件未上架插件市场）。
- **版本与协议端都不是必写项**：能由 `metadata.yaml` 的 `astrbot_version` 表达的最低版本要求，不在 README 重复一遍；只有 metadata 表达不了的**明确限制**才写（本项目的典型例子：死亡/成就事件在原版端与 Velocity 完全不支持；服务端媒体目录需同机或共享挂载）。没有这类限制就不建「前提」小节，也不为凑结构写「需要 AstrBot 4.x」这种空话。
- **板块一/板块四只写用户视角**：写「运行环境与依赖要求」而非框架选型理由、架构分层、模块职责；实现原理一律不进 README（写作视角见上文）。
- 更新后通读一遍 README，确保与新行为一致（示例：默认值、超时说明、数据目录等）。
- **「常见问题」是可选子标题**：只有真的出现用户会踩的排障问题才补，默认不建空标题。
- **不写许可证章节**：README 不放许可证小节（含「License」小节、许可证徽章、许可证名标注），即使项目已有 `LICENSE` 文件也不写；新增时若骨架里有这类小节直接删掉。

### 配置板块怎么写（板块三）

- **配置表是备查资料，不是配置入口**：用户在 WebUI 仪表盘的「📝 配置」与「功能设置」里改配置、保存即生效，很少专门翻 README——所以阈值放低（能折叠就折叠），说明列写短，只讲「这一项控制什么」。
- **配置项写「中文名（`key`）」**：中文名取 `_conf_schema.json` 的 `description`（`hint` 是问号提示，不能当配置名），`key` 用反引号；顶层键直接写 `key`（如 `image_upload.timeout`），服务器条目内的项按所属 `object` 分组的相对路径写（如 `prefix.game_to_ai`、`notify.fail_delay`）。
- **≤ 4 项**直接一张表，不为了对称硬拆小节；更多则按类别分组（每类一个 `###` + 一张表），顺序按上手顺序（基础/常用在前，进阶/排障在后）。
- **分类要与 `_conf_schema.json` 的真实结构对得上**：本项目的顶层键是 `enabled`（总开关）/ `mc_servers`（服务器条目 `template_list`）/ `image_upload`（图片转存：`enabled` / `timeout` / `services`）。服务器条目内部的 `object` 分组是 `server`（鹊桥连接信息）、`prefix`（触发前缀）、`forward`（转发内容）、`image`（图片转发）、`ai`（AI 对话）、`quiet_hours`（免打扰时段）、`notify`（连接通知）、`cmd`（远程指令）、`format`（消息格式）、`reconnect`（重连配置）——README 可以把这些分组按逻辑合并成面向用户的小节（如「消息转发配置」涵盖 `prefix` / `forward` / `format` / `image`），但**每个分类必须能在 schema 里找到对应的真实键**：不写 WebUI 里不存在的分组，也不要把旧版已隐藏的迁移来源（根级 `enable_image_upload` / `image_upload_timeout` / `image_upload_services`，`invisible: true`）当成用户可配的分类。
- **单类 ≥ 4 项就折叠**（不必等到单类 > 10 行），或属于纯参考内容（逐字段明细、平台对照表、模板变量）时，把该类整表包进 `<details>` 折叠，`<summary>` 自解释（类别名 + 项数）：

```markdown
<details>
<summary>服务器连通通知（6 项）</summary>

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| 断连静默期（`notify.fail_delay`） | int | `60` | 断线超过该时长仍未恢复才发失败通知，期间连回则完全不通知 |

</details>
```

- **关键配置不进折叠**：首次使用必须填的（鹊桥地址 `server.ws_url` 或反向监听端口、认证 Token、目标会话）与功能总开关（`enabled`、各方向的前缀开关）留在外面；折叠只装「不读也能用」的参考内容。
- **折叠在 WebUI 会降级**：AstrBot 插件详情页内嵌的 README 会过滤 `details` / `summary` 标签（README 弹窗与 GitHub 正常折叠），折叠块在那里变成普通文字、表格照常显示——因此折叠内容必须自洽可读，不能靠折叠藏必要信息。
- 表格列固定「配置项 / 类型 / 默认值 / 说明」；类型全篇统一（写 schema 的 `type`，或写 WebUI 里的中文类型），不要一张表里混用两种写法。

## 何时必须更新 README

| 改动类型 | 必须更新的板块 |
|----------|--------------|
| 功能新增/删除 | 一、功能/介绍 |
| 使用方式/命令变化 | 二、指令（命令表与 [`queqiao.md`](queqiao.md) 的命令清单同步） |
| 配置项变化 | 三、配置（定位到对应类别小节，必要时拆分类或调整折叠） |
| 依赖/版本要求变化 | 四、其它（确有限制需要提前告知时才补「前提」），能明确最低版本时同步改 `metadata.yaml` 的 `astrbot_version` |
| 已知问题/行为变化（用户会踩到时） | 四、其它（常见问题部分，按需新增） |
| 仪表盘页面新增/改名/删除 | 一、功能/介绍（说明入口位置），并同步 `pages/dashboard/index.html` 的页面标题 |

## 何时不需要更新 README

- 纯内部重构（行为完全不变）、样式调整、日志与注释调整、测试改动。
- bug 修复——除非修复改变了用户可见行为（默认值、输出文案、超时表现、可用指令等），那就按上表对应板块更新。
- 版本号递增本身不单独触发 README 正文改动（只同步版本徽章，见「版本徽章」）。

## 双语文档同步

- 中文版用 `README.md`，英文版用 `README_en.md`。
- **中文为主（单向同步）**：中文版是**权威版本（源）**，英文版跟随中文版。所有改动**先落中文版，再从中文版同步到英文版**；**禁止反向**——不得先改英文版再回填中文，不得用英文版覆盖中文版。
- 章节结构必须保持一致，新增章节两个文件都要加；配置表的分组与折叠结构两边一一对应。
- 中文版使用自然中文，英文版使用地道英文，**禁止**逐字机翻、禁止留下半翻译的句子。
- 头部的语言切换链接互相指向对方文件（`README.md` ↔ `README_en.md`）。
- 修改时逐条 diff，确保无内容遗漏或错位。

## 格式与多会话约束

- **禁止无意义的换行**：HTML 头部区块内元素间不留空行；正文长句不要人为软换行（一段文字保持一行，由 Markdown 自动折行显示）；空行只用于分隔标题、表格、列表、代码块等结构性区块。
- **多会话并行修改**：`README.md` / `README_en.md` 属共享单文件，改动前**必须先读取当前文件内容**，识别并保留其他会话已写入的既有内容，只做**定位式追加/修改**，**严禁整文件覆盖或删除他人记录**。
- 一次只改自己负责的章节，不在同一轮里顺手重排无关段落（会让 diff 无法审查，也容易盖掉他人改动）。
