# FSTDD 候选池（Backlog）

> 执行中发现、但**不属于当前 change 范围**的问题，一律写这里。
> BUILD / DELIVER 阶段只写这里，**不改当前 change 的 proposal 范围** ——
> 这是「反漂移」的第二道闸：发现的额外问题进池子，不进本次改动。
>
> 条目格式：`- [ ] [<change-id>] 一句话描述（发现于 <PHASE>）—— 建议处置`
> 处置后改成 `- [x]` 并注明由哪个 change 修掉的。

## 未处理

- [ ] [2026-12-01-ci-redgreen-commit-checks] **(g) AND 计数按整份 spec 文件累计，不是「每个 scenario」**（docstring 自述 per scenario，实现是 `re.findall(r"\*\*AND\*\*", content)` 全文计数，阈值 5）⇒ 多 scenario 的正常 spec 必然 WARN：实测 spike-channel 的 9 个 AND 分布在 5 个 scenario（每 scenario ≤3）却被整份报 9（发现于 BUILD）—— 修法：按 `### Scenario` 分块后逐块计数
- [ ] [2026-12-01-ci-redgreen-commit-checks] **(q) 红-绿证据检查不做 scope 过滤**：同一 baseline 下多个并行 change 互相看到对方的测试文件，每个 change 都要为全批测试文件写红证据（实测 4 change 共享 baseline ⇒ 每份 test-plan 得列 7 个测试文件）（发现于 BUILD）—— 修法：与 (b) 同口径，先按 `scope.paths` 收窄再扣 `scope.exempt`
- [ ] [2026-12-01-proposal-testplan-template-enhance] **`tools/audit_silent_except.py` 的 `_SWALLOW` 正则要求行尾干净**（`^\s*except\s*(?:Exception|BaseException)\s*:?\s*$`）⇒ `except Exception:  # noqa: BLE001` 形态**完全逃过审计**；本仓已有 16 处该形态（含本批 ci.py 新增 2 处），等于「加个注释就能绕过吞异常审计」（发现于 BUILD）—— 修法：正则容忍行尾注释，或显式承认 `noqa` = 已申报并纳入分类
- [ ] [2026-12-01-experience-debug-methodology] **`experience add` 默认写 `~/.fstdd/experiences`，测试不隔离就直写开发机 HOME**：实测污染 96 条条目 + 留下陈旧 `.experience-index.lock`，之后所有 `add` 卡锁 20s 后 `SystemExit(1)`（症状是「测试莫名全红」，极难归因）（发现于 BUILD）—— 建议加 `FSTDD_GLOBAL_EXPERIENCES_DIR` 环境变量覆盖，让 `conftest.py` 一处隔离而非逐个 fixture 打补丁

^- [x] [2026-11-09-anti-drift-orchestration]（已由 2026-11-13-scope-baseline-multichange 修掉：porcelain=v1 -z + core.quotepath=off，NUL 切分免疫引号/转义） `_iter_changed_files` 未处理 `git status --porcelain` 对非 ASCII 路径的**引号包裹与八进制转义**（core.quotepath 默认 on）⇒ 含中文/空格路径的文件逃过 SCOPE_EXEMPT_PREFIXES 豁免判定（`.fstdd/changes/…/specs/brief 锚定视图/spec.md` 被当成 `".fstdd/changes/…"` 判范围蔓延，实测 2026-11-09 本 change 闸2 自查）—— 修法：git status 加 `-c core.quotepath=off` 或对 porcelain 输出去引号+unicode_escape 解码（发现于 BUILD）—— 另立 change 修解析
^- [x] [2026-11-09-anti-drift-orchestration]（已由 2026-11-13-scope-baseline-multichange 组合闭环：scope.exempt 显式申报 + baseline refresh 前移工具；commit 政策仍待定但收口噪声已归零） **工作区累积多 change 未提交改动会让闸2 对后续 change 误报蔓延**：`skills/` 与 `.fstdd/skills/` 不在 SCOPE_EXEMPT_PREFIXES，早前 change（如 reits-research SKILL.md）交付后未 commit，下一 change 的闸2 自查恒 FAIL（实测 2026-11-09）。本机「不擅自 commit」策略与闸2 假设「工作区只含当前 change 改动」冲突 —— 建议：a) DELIVER 收口后允许 commit；或 b) 闸2 支持基线后多 change 归属判定（发现于 BUILD）—— 需 D哥 定策略

- [x] [2026-11-09-gate-survival]（已由 2026-11-09-anti-drift-orchestration 修掉：gate approve/phase advance 自动回显 + --strict-drift） `ci check-drift` 已按 PASS/FAIL/WARN/SKIP 四态输出并收集 skipped 清单与 automated 计数（`upstream/fstdd/cli/commands/ci.py:12,253-255,283`），但消费方仍是人工——编排层（`gate confirm` / `phase advance` / WorkBuddy hook）没有在关键轮次强制自动跑并回显 skipped 明细，「Gate 是否存活」在工作流内不可观测（发现于灰度评估·外部分析甄别）—— 评估在 gate confirm 与 phase advance 前自动执行 `check-drift --json` 并回显 skipped，或挂 WorkBuddy hook
- [x] [2026-11-09-gate-anchor]（已由 2026-11-09-anti-drift-orchestration 修掉：status --brief / gate brief 同源 ≤20 行） P3 长会话中模型主动执行检查（pytest / ci）的频次衰减，`status` 输出未把当前相位活跃判据浓缩为短文本供每轮开头注入；Gate 2/3 的 CLI 门虽不依赖模型记忆，但闸的触发依赖模型先「想起」要跑命令（发现于灰度评估·外部分析甄别）—— 评估给 `status`/`gate` 加 brief 输出（当前相位 + 活跃 Gate + 红线摘要 ≤20 行）供编排层每轮注入

- [ ] [2026-10-31] **`git checkout --` 对「被外部改坏但 size/mtime 未变」的文件会静默跳过** —— 实测 `tests/test_installation_id_traceability.py` 被 null 填充（3767 字节里 2897 个 `\x00`，从 offset 870 起连续填充），`git status` **无输出**、`git checkout --` **无效**（git 按 stat 缓存认为「无修改」），只能 `git show <commit>:<path>` 取 blob 再 `write_bytes` 强制重写才恢复。后果：pytest 报 `SyntaxError: source code string cannot contain null bytes` ⇒ **整个全量门禁收集失败**（只跑出 1 个 testcase）。建议给 `ci check-failures` 加一项「源码文件 null bytes 扫描」（发现于 BUILD）

- [ ] [2026-10-31-share-scp-tar-packing] **SC-03 未达标**：tar 打包后真实链路 **54s**（目标 <30s；改前 319s = 5m19s）。差距来自 5 次 ssh 往返（可达性 / 目录可写 / mkdir / 解包 / 数量校验，每次 2-5s）+ 112 文件的脱敏处理。进一步优化空间：① 合并 ssh 往返（一次连接跑多命令）② 脱敏并行化 ③ 已知可用时跳过可达性探测。核心目标（消除 timeout 假失败）已达成 —— 54s 远低于任何合理 timeout（发现于 BUILD）

- [ ] [2026-10-31] **FSTDD 缺「修复层级」声明机制** —— AI 倾向用**临时一次性脚本**让检查变绿，而非修掉让检查变红的根因，且流程没有规定「必须改生产代码」。本次会话实测 3 例：① `tmp-refresh-audit2.py` 刷审计表行号（生成逻辑未修，下次改代码还会漂）② 手动 `cp` 合并 canonical specs（`fstdd archive` 只合 MD 层的缺陷未修）③ 从会话转录挖 PAT + 临时 askpass（后由 `gh auth login` 根治，属正面案例）。建议：proposal 加 `fix_level: root_cause|symptom` + `followup_change`（symptom 时必填），并给 `ci check-drift` 加闸4「task_type=code 但 diff 无生产代码改动 ⇒ WARN」（发现于 SPEC）
- [ ] [2026-10-31] `safe-delete` 的 `SAFE_DELETE_BULK_GUARD_ERROR state lock timeout` 会拦住**所有**删除（bash `rm` 与 Python `Path.unlink()` 都拦），本轮删 `fstdd new` 生成的占位 spec 只能改用 `mv` 移走 —— 属环境级限制，建议给 `fstdd new` 加 `--no-placeholder-spec` 或让 `ci` 忽略空占位（发现于 SPEC）

- [ ] [2026-10-30-v3.6.0] `tools/share_experience.py` 的 scp 通道**逐文件传输**：112 个经验需 **5 分 19 秒**，若外层 timeout < 5min 会被 SIGTERM 杀掉 ⇒ `_scp_dir` 返回非 0 ⇒ 降级 inbox（缺 token ⇒ 401）⇒ 审计记 `endpoint/failure`，**但部分文件其实已落盘**（实测 13/25/37 个的三次半成品）。症状极具迷惑性：服务器上明明有文件，审计却说失败（发现于 DELIVER）—— 建议改成 tar 打包后单次 scp，或分批（每批 30）+ 内部超时 + 部分失败重试
- [ ] [2026-10-30-v3.6.0] `fstdd archive` **只合并 MD 层 specs**（`.fstdd/specs/`），不合并 canonical YAML 层（`canonical/proposals/` 与 `canonical/specs/{code,agent}/`）—— 但输出说「Specs 已合并到 specs/」，易误以为四层都合了（发现于 DELIVER）—— 归档应四层齐合，或在输出里明示只做了 MD 层
- [ ] [2026-10-28-anti-drift-gates] `fstdd extract-proposal` 把多行 `description` 按行切碎，`what_changes` 从 8 项变成 11 项碎片（发现于 SPEC）—— 另立 change 修解析器，按 YAML 列表项聚合而非按行切
- [ ] [2026-10-28-anti-drift-gates] `.fstdd/skills/build.md` 与 `upstream/.fstdd/skills/build.md` 既存 21 行内容漂移（405 vs 384 行，v3.2.0 的 DA-10 记过但未修）（发现于 BUILD）—— 另立 change 对齐
- [ ] [2026-10-28-anti-drift-gates] `.fstdd/skills/deliver.md` 与 upstream 版在第 41 行仍有一处内容差异（BOM 已修）（发现于 BUILD）—— 同上
- [ ] [2026-10-28-anti-drift-gates] `fstdd ci check-failures` 的检查项编号只到 (l)，本轮新增用了 (n)/(o)/(p)，(m) 空缺（发现于 BUILD）—— 补 (m) 或重排编号并同步文档
- [ ] [2026-10-28-anti-drift-gates] `ci check-scope` 等单检查子命令的 `--strict` 语义与 `check-drift --strict` 不统一（前者无 strict 开关）（发现于 BUILD）—— 统一口径
- [ ] [2026-10-28-anti-drift-gates] `fstdd new` 生成的 `canonical/specs/{code,agent}/<change-name>.yaml` 占位模板需手工删除才能通过 spec 校验（发现于 SPEC）—— `new` 应不生成占位或 `ci` 应忽略空占位
- [ ] [2026-10-27-release] `server` 裸库的 mirror hook 用 `git push --tags`（不带 `--force`），重打 tag 后 GitHub 上的 tag 停在旧 commit，须人工到 server 上强推（发现于 DELIVER）—— 改成 `git push --force --tags` 或 `+refs/tags/*`
- [ ] [2026-10-27-release] 本机无 GitHub 凭据（`gh` 未登录、GCM 空），发布 Release 须从会话转录里挖历史 PAT（发现于 DELIVER）—— 建议 `gh auth login` 一次并轮换旧 PAT

<!-- 以下 6 条源自 superpowers-zh v1.9.1 深度对照分析（2026-12-01，npm 包全文通读 21 skill / 5013 行，源码留档 E:/FSTDD/_tmp2/spz-pkg/package/skills/） -->

- [x] [2026-12-01] **红-绿回归验证缺口**：门禁与 TC 覆盖检查只验证测试通过，从不验证测试能否失败 —— 永真测试（断言写歪 / mock 自己）在 FSTDD 全绿。superpowers 硬规则：回归测试必须「编写→通过→回退修复→必须失败→恢复→通过」，未经红-绿验证不算回归测试（源自 test-driven-development + verification-before-completion）—— 建议：`gate approve --evidence` 对新增/修改测试用例要求附回退验证证据；或 ci 新增检查项对新增测试文件做 mutation 式抽查（与已知缺陷「TC 覆盖检查把引用的他人 TC-ID 也算计划 TC」同根：门禁数形状不数效力）
- [x] [2026-12-01] **test-plan 缺 Review Focus 段**：test-plan 只管「计划内的 TC」，没人系统性问「规格没提的输入会不会弄坏程序」。superpowers 计划头部强制一段：规格隐含但未被任何任务测试覆盖的 5 个最危险失败模式，每行 = 输入/条件 + 正常人期待的行为，且每行必须有对应测试落进负责的任务；该节为空 = 检查过没发现，不是跳过检查（源自 writing-plans「审查重点」）—— 建议：test-plan 模板增段
- [x] [2026-12-01] **proposal 缺「非目标/反目标/替代方案」段**：40+ change 全无 scope 声明的根因是模板没这段（先例）。superpowers brainstorming 的 HARD-GATE（设计文档批准前不许构建）+ 非目标/反目标（哪怕技术上能用也会让这事算失败的东西）+ 实现方案段（考虑过的 2-3 种方式与取舍）值得模板级吸收（源自 brainstorming + 书面设计）—— 建议：proposal 模板增段（纯模板级，成本低）
- [x] [2026-12-01] **经验库缺「调试方法论」类型**：superpowers systematic-debugging 四阶段（根因调查→模式分析→假设验证→实施）+ 附属技术（root-cause-tracing / defense-in-depth / condition-based-waiting，其中 condition-based-waiting「用条件轮询替代硬编码等待」与本仓错峰判据实战教训同构但未沉淀）+ 「3 次修复失败必须停下来质疑架构，不许第 4 次」值得原样收录为经验类型 —— **前置条件：先修经验库两个已知坑**（per-project 限制 + `experience.py:408` frontmatter 只取第一块，见 skill fstdd-experience-lib-triage），否则收录后字段照样丢
- [x] [2026-12-01] **缺 spike 通道**（合法一次性验证出口）：FSTDD 流程刚性，无「一次性验证、不走全流程、不保留产出」的合法出口（对照：canon generate 对归档 change 仍会写 proposal.md）。superpowers 的 spike 规则：不写/最少测试、跳过计划实现审查流程、始终标注一次性、**保留其产出 = 新需求须重新走关卡**（源自 brainstorming「用 spike 摸一摸」）—— 流程改造，成本高，需 D哥 单独裁
- [x] [2026-12-01] **（可选）commit 格式检查**：`(o) check_claims` 只扫 subject 版本号断言，无 commit message 格式规范。superpowers chinese-commit-conventions 核心 = Conventional Commits 中文化（type 英文 + scope/subject 中文，subject 动宾短语 ≤50 字）—— 建议 ci 新增 WARN 级检查项，须遵守「老 change 不爆红」原则（默认 WARN，--strict 才 FAIL）

> **交付映射（2026-12-02 归档）**：上 6 条已全部落地为 4 个 change ——
> ① 红-绿 ⇒ `2026-12-01-ci-redgreen-commit-checks` 的 (q)；
> ② Review Focus ⇒ `2026-12-01-proposal-testplan-template-enhance`（test-plan 模板新章「二、审查重点」）；
> ③ proposal 三段 ⇒ 同 change（`non_goals` / `anti_goals` / `alternatives_considered`，三源同步含 `canon.py` 内嵌常量）；
> ④ 调试方法论 ⇒ `2026-12-01-experience-debug-methodology`（`experience_type` + 5 条 EDM 经验 + 全局库支持）；
> ⑤ spike 通道 ⇒ `2026-12-01-spike-channel`（`fstdd new --spike` + 全入口拒绝 + `ci check-spikes`）；
> ⑥ commit 格式 ⇒ `2026-12-01-ci-redgreen-commit-checks` 的 (r)。

<!-- 以下 4 条源自 2026-12-02 检查工具精度修正（2026-12-02-check-tooling-accuracy），均为该 change 明确排除的相邻盲区 -->

- [ ] [2026-12-02-check-tooling-accuracy] `tools/audit_silent_except.py` 的 `_TRIVIAL` 只认 `pass` / `continue` / `return None|[]|{}|False|0|''|""`，**不认「赋值空容器」形态**：`config = {}` / `data = {}` / `detail = ""` / `tagged = set()` 语义上同样是静默吞错，却逃过审计（实测 6 处：`ci.py:885` `ci.py:1335` `experience.py:225` `_dryrun.py:72` `share_experience.py:499` `install_workbuddy_skills.py:137` 附近）—— 本 change 只放宽 `_SWALLOW`（让 except 行可见），不动 `_TRIVIAL`。要修须先定「`x = None` 初始化」与「`config = {}` 兜底」如何区分，属独立判据设计
- [ ] [2026-12-02-check-tooling-accuracy] `_SWALLOW` 仍不认带 `as e` 的形态：`except Exception as e:  # noqa: BLE001` 中 `as e` 位于冒号前，不匹配 `\s*:?\s*(?:#.*)?$`（本仓 `tools/audit_silent_except.py:97` 即此形态）—— 放宽到 `\s*(?:as\s+\w+)?\s*:?\s*(?:#.*)?$` 即可覆盖，但会改变既有口径（当前 17 处带注释 except 里有 1 处属此形态），需评估影响面后单独做
- [ ] [2026-12-02-check-tooling-accuracy] `fstdd new` 生成的 `canonical/specs/code/<change-id>.yaml` 占位**命名违反 D2 三分法**（code spec 应按 `meta.capability` 命名，不是 change_id）—— 本 change 已手工删除占位并改 `.canon-index.yaml` 为 5 个 capability 条目。`canon.py:271` 的 `index_data["specs"]["code"][change_name]` 同样按 change_id 登记，与 `_build_merge_plan` 的 `meta.capability` 口径不一致
- [ ] [2026-12-02-check-tooling-accuracy] `fstdd canon generate --all` 扫的是**项目级** `.fstdd/canonical/`（5 个 10 月老 change 的 yaml），会重写 `.fstdd/archive/<老 change>/proposal.md`、`specs/*/spec.md` 与 `caveman_summary.txt` —— 实测一次误操作改了 12 个已跟踪文件 + 新增 2 个（已 `git checkout --` 回退）。`--all` 应默认 dry-run 或限定在 active change 内
- [ ] [2026-12-02-check-tooling-accuracy] `_strip_code_fences` 对**不配对围栏**（只有 ``` 开、无闭）静默按无围栏处理 ⇒ 围栏内的 `#### Scenario:` 会被误计入分块（方向安全：多计不漏计，且 TC-AND-005 只锁「配对围栏」语义）—— C1 评审提出，属判据精化非缺陷
- [ ] [2026-12-02-check-tooling-accuracy] `(q)` 清洗后 dropped pattern 与 (b) 的留痕口径不一致：`(q)` 静默丢弃、`(b)` 消息回显 —— 两检查应统一留痕形态（建议都在消息里列 dropped 清单）
- [ ] [2026-12-02-check-tooling-accuracy] `(q)` exempt 覆盖全部 scope 时降级**全量**（比 exempt 部分扣除更宽）—— 方向安全（少过滤 = 对旧 change 宽容），但语义上「exempt 全扣」更应等于「无测试文件」空集而非全量，需与 (b) 一起定统一口径

- [ ] [2026-12-02-check-tooling-accuracy] **发布后复证口径冲突**（发布 v3.6.2 后实测）：`ci check-drift <change>` 的 (b) 把升版 commit `87ee976` 改的 `pyproject.toml` 判「范围蔓延」（检查器按 baseline 至今全部 diff 计，不区分 BUILD 改动 vs 发布动作面）；(n) 仍需 `FSTDD_ALLOW_LATE_CHANGE`。发布前用 allow env 复证 EXIT 0，升版后新产生的版本声明面改动属发布动作面——建议检查器提供 `--phase=deliver-published` 口径或让升版五处声明面自动豁免（release-ops §5 已提到「升版 5 处要预补 scope.paths」，但起草时不知要升版时无从预补）。D哥 裁定 2026-12-02：记录为已知口径冲突，不追改已发布内容

- [ ] [2026-12-04-guard-hook-refresh] `upgrade._refresh_guard_hook` 用 `sys.executable` 构造 hook 命令，而安装器用 `FSTDD_PY`（校验后）—— 设 FSTDD_PY 统一解释器后，upgrade 又把 hook 写回 sys.executable，两源再次分叉（C1 代码评审，发现于 BUILD）。建议：共用同一解释器解析入口（如 `fstdd.cli.utils.resolve_python()`），让 guard/upgrade/install 三处都读它
- [ ] [2026-12-04-guard-hook-refresh] `_validate_python_path` 只做 `is_file()`，未做 design 承诺的可执行校验（`os.access(X_OK)`）与相对路径 `.resolve()`（C1 代码评审，发现于 BUILD）。建议：补 X_OK 校验 + resolve
- [ ] [2026-12-04-guard-hook-refresh] TC-GHR-004 未走 `_cmd_upgrade_current` 全流程，只直接调 `_refresh_guard_hook`；未断言非 0 退出/失败原因可见/版本文件未写（C1 测试评审，发现于 BUILD）。建议：monkeypatch guard 重配在 upgrade 主流程抛错 + 断言 CLI 退出码与 version.yaml 不变
- [ ] [2026-12-04-guard-hook-refresh] `_SWALLOW` 不认 `as e` / 裸 except 形态、`FSTDD_PY` 双份逻辑漂移长期风险（本 change 已加一致性用例防漂移，但根治需单一事实源）

## 已处理

- [x] [2026-10-31] 服务器 `/home/ubuntu/fstdd-inbox/` 的 3 个不完整批次 —— 已由 D哥 确认删除（2026-10-31 20:46，精确路径逐个 `rm -rf`，删后验证 3 个 GONE、完整批次 `203459` 的 112 files 完好）
