# 最终检查清单

> 本文件是 [`../AGENTS.md`](../AGENTS.md) 的细则页：三档检查清单——每次改动完成时、提交前、按需（改动涉及该区域时）。
> 不在自动注入范围内，需要时用 `read` 打开。

---

## ① 每次改动完成时（写完代码就查）

- [ ] **架构归位**：新代码放在 `core/` / `services/` / `handlers/` 的正确层，依赖方向仍是 `main.py → handlers / services → core`，`core/constants.py` 没有反向 import（细则见 [`structure.md`](structure.md)）
- [ ] **注释**：只写 non-obvious reason（为什么，不是做了什么）；无被注释掉的旧代码、无未完成 TODO、无调试输出（细则见 [`code.md`](code.md)）
- [ ] **类型注解**：新增/修改函数参数与返回类型完整；无 `Any` 作注解、无 `# type: ignore`（细则见 [`code.md`](code.md)）
- [ ] **日志**：来源只有 `astrbot.api` 的 `logger`（无 `import logging` / `logging.getLogger` / 第三方日志库），带二级前缀 `[{PLUGIN_NAME}][{server_name}]`，异常按类型分类记录，无空 `except: pass`（细则见 [`code.md`](code.md)）
- [ ] **事件 / API 名**：走 `core/constants.py` 的常量，业务代码里没有硬编码事件名或 API 名字符串（细则见 [`queqiao.md`](queqiao.md)）
- [ ] **配置三处同步**：新增或修改的配置项已在 `_conf_schema.json`（真实扁平结构）+ `core/models_config.py`（字段与 `from_dict()` 兜底）+ 文档配置表中同步，文档写成「中文名（`key`）」（细则见 [`config.md`](config.md)）
- [ ] **持久化**：用户数据写在插件数据目录（`StarTools.get_data_dir("astrbot_plugin_minecraft_queqiao")`），没有写进插件自身目录（更新 / 重装会覆盖）；写入用 `encoding="utf-8"` + 原子替换（细则见 [`config.md`](config.md)）
- [ ] **README 同步**：涉及用户可见变更时 `README.md` 与 `README_en.md` 均已更新，且面向用户书写（中文版为权威源，先中后英，细则见 [`readme.md`](readme.md)）
- [ ] **本地测试**：`python3 tests_offline.py` 通过（离线自检，桩替代 `astrbot` / `websockets`；只要求全绿，不数组数）

## ② 提交前（只在 commit 前查一次，不提交就不用过）

- [ ] **验证命令**：在最后一次改动之后重跑三条并全部通过——`python3 tests_offline.py`、`ruff check main.py core services handlers`、`python3 -m py_compile main.py core/*.py services/*.py handlers/*.py`（命令口径与原因见 [`commit.md`](commit.md)）
- [ ] **CHANGELOG 同步**：`[Unreleased]` 已更新且**只写相对上一版（上一次发布）的变化**；同一变化的多条已合并为一条；条目面向用户（无内部实现细节、无代码标识符与文件路径、无空话）；**保留了他人的既有记录**，没有整文件覆盖（细则见 [`changelog.md`](changelog.md)）
- [ ] **CHANGELOG 折叠结构**：`[Unreleased]` 与最近 3 个版本段保持展开；第 4 个起**每个版本段各自一个** `<details><summary>版本号 (日期) — 一句话总结</summary>`；首个折叠段之前有 `---` 分隔 + 一行说明；带 `> ⚠️ 破坏性变更`（或含 `### 移除`）的版本默认不折叠、整段完整（确已过时、无需迁移的极老版本可折叠，但保留移除 / 标记记录）；日常提交不动折叠结构（细则见 [`changelog-format.md`](changelog-format.md)）
- [ ] **版本号**：日常任务**未**递增版本号；仅发版任务才改 `metadata.yaml` 的 `version`，且与 CHANGELOG 新版本段号、`git tag vX.Y.Z` 一致（细则见 [`commit.md`](commit.md)）
- [ ] **命令表**：新增 / 修改 / 删除命令时，已同步 [`../README.md`](../README.md) 的 `## 指令` 表与 [`queqiao.md`](queqiao.md) 的命令清单
- [ ] **提交信息**：Conventional Commits 格式 + 内容标准——type 按「使用者得到什么」选（不是按改了哪些文件）、scope 是一个模块词或无、subject ≤ 28 汉字且只讲一件事、正文只在确有 diff 看不出来的内容时才写（无则留空）、footer 按需已补、空话与过程描述已删（细则见 [`commit.md`](commit.md)）
- [ ] **提交粒度**：一个提交只做一件事，文档与对应代码同提交，无半成品 / 中间态 / 被废弃方案
- [ ] **提交前展示与一次性授权**：已给出待提交文件清单、`git diff --stat`、2–3 个候选提交标题（逐条注明侧重并标出推荐项）、三条验证结果，并取得用户**本轮**对**本次改动**的明确确认；没有沿用上一轮 / 上一会话的授权，改动又变过则已重新确认；本轮未取得 push 授权的，commit 后即停手汇报、不顺手推送（细则见 [`commit.md`](commit.md)）

## ③ 按需检查（只在改动涉及该区域时）

- [ ] **改了连接层**（`core/queqiao_client.py`、`server_manager.py`）→ 已考虑反向模式下同端口多服务器共享一个 WS Server（`SharedReverseServer`，按 `x-self-name` 路由）；`call_api()` 发送前已登记 waiter，`echo` 关联时序未被破坏；断开时 `_fail_pending()`；「超时 ≠ 失败」，超时不得换通道重发（细则见 [`queqiao.md`](queqiao.md)）
- [ ] **改了事件编排 / AI 触发** → 游戏内一条消息只命中一条路径（AI 前缀优先且命中即 return），指令事件不进 AI 分支；前缀匹配走 `prefix_matches()` / `strip_prefix()` 而非 `str.startswith`；总开关优先于前缀（细则见 [`queqiao.md`](queqiao.md)）
- [ ] **改了面板**（`views/dashboard/`）→ 需要跨刷新保持的状态走后端落盘（`panel_prefs.json` + `/panel/prefs`），未依赖沙箱 iframe 里的 `localStorage`；接口契约前后端同改（细则见 [`views.md`](views.md)）
- [ ] **改了生图 / 图片渲染** → 中文字体随插件带（不假定系统里有），缺字体时图仍能出、日志能定位是字体问题；字体许可证与来源已随包并写进 README（细则见 [`code.md`](code.md) 的「生图与中文字体」）
- [ ] **改了 `_conf_schema.json`** → 保持扁平结构、无自造外壳；分组与折叠自洽；面板可改字段已进 `SOFT_CONFIG_KEYS` 与 `apply_soft_config`（细则见 [`config.md`](config.md)）
- [ ] **改了 `metadata.yaml`** → 必填四项非空且 `name` 与目录名一致、`repo` 合规、`category` 是推荐分类 ID（单值，不与 `tags` 混用）、`tags` 全量、平台列表格式正确且写在 `support_platforms`（本项目现状仍是 `platform`，改时一并处理）；`astrbot_version` 只在能明确最低支持版本、或用了新版才有的能力时才写（细则见 [`metadata.md`](metadata.md)）
- [ ] **发版** → `metadata.yaml` 的 `version` = CHANGELOG 新版本段号 = `git tag vX.Y.Z` 三者同号；辅助位置（`main.py` 的 `@register`、两个 README 的版本徽章）已同步到同一新号，无残留旧号；tag 推送已取得用户本轮确认（细则见 [`commit.md`](commit.md)）
- [ ] **改了 `AGENTS.md` 或 `docs/`** → 已跑 `python3 tests_offline.py`（其中守着 `AGENTS.md` 入口体积预算、`docs/` 14 页齐全、文档相对链接无悬挂，以及 `metadata.yaml` 平台列表的结构断言）；`docs/` 新增页已进 `AGENTS.md` 的细则索引
- [ ] **改了 `README.md` / `README_en.md`** → 头部首行图标 `<img src="logo.png" alt="插件名" width="160" />` 中英两版都有且 `alt` 已填、版本徽章位置未误删；配置板块 > 4 项已按类别分组、单类 ≥ 4 项用 `<details>` 折叠且 summary 自解释、首次必填的关键配置没藏进折叠；未写分步安装与许可证章节（细则见 [`readme.md`](readme.md)）
- [ ] **新增 / 修改依赖** → 只进 `requirements.txt`；`aio-mc-rcon` / `aiohttp` 保持惰性 import，缺失时降级而非报错（细则见 [`code.md`](code.md)）
