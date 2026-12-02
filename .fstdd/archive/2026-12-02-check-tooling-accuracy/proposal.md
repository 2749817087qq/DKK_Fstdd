# 检查工具精度修正：四项判据失真 + proposal 三方段数对齐

<!-- source_hash: b07e335d3136d226 -->
<!-- generated_at: 2026-12-02T09:52:45+00:00 -->
<!-- canonical: canonical/proposals/2026-12-02-check-tooling-accuracy.yaml -->

## Why

上一批 superpowers 整合（commit 97c686c）在 BUILD/DELIVER 期实测出 4 项工具失真，
全部已入 `.fstdd/backlog.md` 但未修。它们的共同特征是：**判据与声明不符** ——
docstring / 命名说一件事，实现做另一件事，导致检查项要么恒误报、要么恒漏报。

1. **`(g)` AND 计数是文件级不是 scenario 级**：`check_and_count` 的 docstring 写
   「Check AND count per scenario」，实现是 `re.findall(r"\*\*AND\*\*", content)` 对整份
   spec 文件计数（阈值 5）。实测 `2026-12-01-spike-channel` 的 9 个 AND 分散在 7 个
   scenario（每个 ≤3），却被报「spec.md: AND 数量 9」⇒ 多 scenario 的正常 spec 必然 WARN。
2. **`(q)` 红-绿证据不做 scope 收窄**：`check_regression_red_green` 直接消费
   `_iter_changed_files` 的全量结果，不按 `scope.paths` 过滤。实测上一批 4 个 change
   共享同一 baseline ⇒ 每份 test-plan 都被要求为**全批 7 个测试文件**写红-绿证据，
   其中 6 个属于别的 change。等于逼 change 为不属于自己的改动背书。
3. **`tools/audit_silent_except.py` 的正则要求行尾干净**：`_SWALLOW` 是
   `^\s*except\s*(?:Exception|BaseException)\s*:?\s*$`，`except Exception:  # noqa: BLE001`
   这种形态**完全不匹配**。实测本仓已有 16 处该形态（含上一批 ci.py 新增 2 处）⇒
   「加个注释就能绕过吞异常审计」。当前扫出 25 处，放宽后实测为 36 处（新增 11）。
4. **`experience add` 的全局落点只有 config 一个入口**：`_get_global_experiences_dir`
   只认 `config.d` 的 `experience.global_dir`，没有环境变量入口 ⇒ 测试无法一处隔离。
   实测上一批 BUILD 期因 fixture 未隔离，直接写进开发机 `~/.fstdd/experiences`
   （污染 96 条 + 留下陈旧 `.experience-index.lock`，之后所有 `add` 卡锁 20s 后
   `SystemExit(1)`，症状表现为「测试莫名全红」，极难归因）。
5. **（BUILD 前新发现）proposal 的模板 / 渲染器 / 解析器三方段数不一致**：
   - `canon.py` 的内嵌常量 `CANONICAL_PROPOSAL_TEMPLATE` **只有 8 个顶层键**，
     而两个 `templates/canonical/proposal.yaml` 有 **15 个**，差 7 键
     （`scope` / `constraints` / `stakeholders` / `risk_areas` / `critical` /
     `anchoring` / `finance`）。`fstdd new` 真正 scaffold 用的就是那个常量
     ⇒ 新 change 骨架**至今没有 scope 段**，
     「40+ change 全无 scope 声明」的根因**从未被真正修掉**。
   - 渲染器（`canon.py` 的 `_generate_proposal`）只输出 5 段
     （Why / What Changes / Capabilities / Impact / Success Criteria），
     而 `templates/proposal.md` 有 **12 段**（2026-12-02 实测，起草时误记为 14）
     ⇒ **`non_goals` 以及 6 个既有段虽然模板有、yaml 写了，但在 `proposal.md`
     里完全不可见**。上一批（`2026-12-01-proposal-template-enhance`）刚加的
     `non_goals` / `anti_goals` / `alternatives_considered` 三段，
     人打开 proposal.md 一个字都看不到 —— 「模板有段人才会写」的逻辑断在最后一环。
   - **第四类断层（起草时完全没发现）**：`impact` 键在常量与两份 yaml 模板里
     **都不存在**，而渲染器读它 ⇒ `## Impact` 段永远不输出。本 change 的
     `proposal.md` 实测只有 4 个 h2，缺的正是 Impact。
   - 解析器（`extract_proposal.py`）能读 9 段，比渲染器多 4 段，但没有
     `scope` / `anti_goals` / `alternatives_considered` / `critical` /
     `risk_assessment` / `anchoring` ⇒ 渲染→解析往返丢字段。
   实证：本 change 由 `fstdd new` 生成的 proposal.yaml 无 scope 段；
   `canon generate` 后的 proposal.md 只有 4 个 h2（Why / What Changes /
   Capabilities / Success Criteria），`grep "非目标\|反目标\|替代方案"` = **0 命中**。


## What Changes

- `(g) check_and_count` 改为按 scenario 标题分块逐块计数（阈值 5 保持不变），
任一 scenario 超限才 WARN；无 scenario 标题的 spec 降级为整份计数（不爆红）。
报错文案改为点名 scenario（`spec.md:SC-003 AND 数量 6`）。

- `(q) check_regression_red_green` 在 `_iter_changed_files` 之后、`_is_test_file` 之前
按 `scope.paths` 收窄，再扣 `scope.exempt`。未声明 scope 的 change 不过滤
（降级为全量，与现状一致 ⇒ 老 change 不爆红）。

- `tools/audit_silent_except.py` 的 `_SWALLOW` 正则容忍行尾注释
（`# noqa` / `# noqa: BLE001` / 任意 `# ...`）；同步刷新活审计表
`audit/except-points.yaml` 至 36 处（25 既有 + 11 新增），逐条分类。

- `_get_global_experiences_dir` 增加环境变量 `FSTDD_GLOBAL_EXPERIENCES_DIR`（优先级最高：
环境变量 > config `experience.global_dir` > `~/.fstdd/experiences`）；
`upstream/tests/conftest.py` 加 autouse fixture 指向临时目录，
令新测试默认隔离（既有 4 个 fixture 补丁保留作双保险）。

- proposal 的**模板 / 渲染器 / 解析器三方对齐**（实测：YAML 常量 8 键 vs 文件 15 键；
markdown 模板 12 段、渲染器只写 5 段、解析器能读 9 段）：
① `canon.py` 的 `CANONICAL_PROPOSAL_TEMPLATE` 常量补 7 键：`scope` / `constraints` /
   `stakeholders` / `risk_areas` / `critical` / `anchoring` / `impact`
   （前 6 个与两份 `templates/canonical/proposal.yaml` 对齐，`impact` 补空骨架
   因为渲染器读它但任何模板都不生成；`finance` 属领域扩展，不补）；
② 渲染器补 10 段输出：Constraints / Stakeholders / Risk Areas / NonGoals /
   Critical / Risk Assessment / Anchoring / Scope / Anti-Goals / Alternatives；
③ 解析器补 6 段：Critical / Risk Assessment / Anchoring / Scope / Anti-Goals / Alternatives；
④ `_proposal_anchors.py` 增 6 个锚点（渲染器与解析器共用的单一事实源）；
⑤ 两份 `templates/proposal.md` 补 3 段（Scope / Anti-Goals / Alternatives），12 → 15 段。
判据是**闭环**：`fstdd new` 产物含 7 个新键 → `canon generate` 的 md 含 15 段 →
`extract_proposal` 从该 md 回读到 15 段且与 yaml 逐字段一致。


## Capabilities

### New Capabilities

- **ci-and-count-per-scenario**：`(g)` 的判据粒度从「整份 spec 文件」收敛到「单个 scenario」：
每个 scenario 块内 `**AND**` 数 ≤5；无 scenario 标题时降级整份计数。
输出点名到 scenario，而非只报文件总数。

- **ci-redgreen-scope-narrowing**：`(q)` 的检查对象从「baseline 以来全部改动的测试文件」收窄到
「本 change 声明 scope 内的测试文件」（再扣 `scope.exempt`）。
未声明 scope ⇒ 不过滤（兼容老 change）。

- **silent-except-audit-coverage**：吞异常审计器的 `_SWALLOW` 判据覆盖行尾带注释的 `except` 子句
（`except Exception:  # noqa` 等），使「加注释绕过审计」失效；
活审计表与真实扫描结果零漂移。

- **experience-global-dir-env**：全局经验库目录支持环境变量覆盖（`FSTDD_GLOBAL_EXPERIENCES_DIR`），
优先级高于 config；测试通过 `conftest.py` 一处隔离，杜绝写开发机 HOME。

- **proposal-tri-source-alignment**：proposal 的 YAML 常量（原 8 键）/ markdown 模板（原 12 段）/ 渲染器（原 5 段）/
解析器（原 9 段）四方对齐到同一段集（15 段 / 15 键）：
常量补 7 键、md 模板补 3 段、渲染器补 10 段、解析器补 6 段。
判据以「真实 scaffold 产物 + 渲染→解析闭环」为准，而非比对模板文件。


### Modified Capabilities

- **ci-check-accuracy**：上一批（2026-11-13）建立的「检查项判据精度」能力，本 change 继续修正
其中 (g)/(q) 两项的粒度错配。


## Constraints

- 阈值不变：(g) 的 5 个 AND 上限、(q) 的三级降级、审计器的 15 条脱敏规则均保持原值
- 老 change 不爆红：(g) 无 scenario 标题 ⇒ 降级整份计数；(q) 未声明 scope ⇒ 不过滤
- 审计表刷新后必须与 `python tools/audit_silent_except.py` 的实际输出零漂移（36 处逐条对齐）
- C5 的四源必须一致（canon.py 常量 / .fstdd/templates/canonical/proposal.yaml / upstream 同名文件 / 两份 proposal.md 模板）

## Stakeholders

- D哥（Gate 1/2/3 确认人）
- 后续所有走 FSTDD 流程的 change（(g)/(q) 的判定对象、proposal 骨架的消费方）

## Risk Areas

- capability: ci-and-count-per-scenario — 按 scenario 标题分块依赖标题格式；若某 spec 用纯文本编号或非标准标题，分块会失败（缓解：分块正则同时容忍 2-4 级标题 + `Scenario`/`场景` 两种写法；匹配不到任何 scenario 时降级整份计数并回显降级原因）
- capability: ci-redgreen-scope-narrowing — scope 收窄后可能漏检「确实改了但未声明 scope」的测试文件，让红-绿验证被绕过（缓解：未声明 scope ⇒ 不过滤（保持全量）；声明了 scope 但改动了 scope 外测试文件 ⇒ 由 (b) 范围锁独立拦（两条判据分工，不互相替代））
- capability: silent-except-audit-coverage — 改正则后新增 11 处待分类点，审计表若不同步刷新会让 `test_except_audit.py` 红（缓解：同一 change 内刷新审计表并跑哨兵校验；新增点逐条分类（不是批量标 ignored））
- capability: experience-global-dir-env — 环境变量优先级最高 ⇒ 若用户环境残留该变量，生产行为会被静默改写（缓解：只在显式设置时生效（未设置 = 走原 config 链路）；`experience list` 增加目录来源回显，让「当前用的是哪个库」可见）
- capability: proposal-tri-source-alignment — ① 改 `canon.py` 的字符串常量容易破坏 `.format()` 占位符（该常量含 `{change_name}` / `{created_at}`）；
② 渲染器补 10 段会改变 `proposal.md` 的既有版面，可能让比对 `source_hash` 的既有测试或
   `test_proposal_extraction_fidelity.py` 的段数断言失效；
③ 解析器补 6 段若锚点命名与渲染器不一致，会出现「渲染了但解析不到」的假闭环。（缓解：① 补段内容不含花括号；补完跑 `fstdd new <tmp>` 真实新建一次，确认产物含 scope 段且占位符正常替换；
② 先跑既有 `test_proposal_extraction_fidelity.py` / `test_canon*.py` 取基线，补段后逐项对齐；
   `source_hash` 会变（内容变了必然变），须重新 `canon generate` 让 md 与新 yaml 匹配；
③ 锚点全部从 `_proposal_anchors.py` 取（渲染器与解析器共用），并用「渲染→解析」往返测试断言逐字段一致。）

## NonGoals

- 不重排既有 TC 编号、不改任何 spec 的行为断言（只改检查工具的判据实现与模板常量）
- 不新增检查项（(g)/(q) 之外不加 (s)/(t)）；不调整任何阈值
- 不改 `tools/audit_silent_except.py` 的 15 条脱敏规则与 `_TRIVIAL` 判据
- 不给 `experience` 增加新的 CLI 子命令（只用环境变量 + 既有 config 链路）
- 不把审计器改成 AST 解析（属独立重构，留 backlog）
- 不重写渲染器/解析器的架构（只补段 + 补锚点常量，不改函数拆分与调用链）
- 不改 `proposal.md` 的既有 5 段文字内容与顺序（新段只做追加）

## Anchoring

- **level**：L1
- **reference_changes**：2026-11-13-scope-baseline-multichange、2026-12-01-ci-redgreen-commit-checks、2026-12-01-proposal-testplan-template-enhance

## Scope

**允许改动（paths）**：
- upstream/fstdd/cli/commands/ci.py
- upstream/fstdd/cli/commands/experience.py
- upstream/fstdd/cli/commands/canon.py
- upstream/fstdd/cli/commands/_proposal_anchors.py
- upstream/fstdd/cli/commands/extract_proposal.py
- tools/audit_silent_except.py
- upstream/tests/
- tests/test_proposal_extraction_fidelity.py
- tools/tests/
- .fstdd/templates/proposal.md
- upstream/.fstdd/templates/proposal.md
- .fstdd/backlog.md

**豁免申报（exempt）**：
- canonical/
- .fstdd/changes/
- .fstdd/knowledge/

## Anti-Goals

- 为让 (g) 不再 WARN 而提高阈值 —— 那是掩盖误报，不是修误报
- 为让 (q) 通过而把 `_is_test_file` 判宽/判窄，或直接跳过 scope 外文件的红-绿要求
- 把 11 处新增审计点批量标成 `ignored` / `accepted` 而不逐条分类
- 把 `FSTDD_GLOBAL_EXPERIENCES_DIR` 做成「设了就静默改变生产落点」而无回显
- 只改两个 `templates/*.yaml` 就宣称修好 C5（上一批 ADJ-001 已犯过一次同类错误）

## Alternatives

- (g) 改为按 `### Requirement:` 分块（更粗的粒度）（权衡：改动更小（Requirement 层级本来就少），但一个 Requirement 常含 2-3 个 scenario，粒度仍偏粗） —— 排除原因：docstring 的承诺是 per scenario；按 Requirement 分块等于把承诺改成「per requirement」，是降低标准而非修正
- (q) 用 `git diff --name-only <baseline> -- <scope.paths>` 直接取交集（权衡：更简洁，但会绕开既有 `_iter_changed_files`（它已处理 `core.quotepath=off` 与 untracked 补充）） —— 排除原因：重复造轮子且会引入 porcelain 引号/未跟踪文件两类已修过的坑；改为在既有结果上做集合过滤
- 审计器改成 AST 解析（ast.ExceptHandler）而非正则（权衡：判据最准（能识别嵌套、装饰器、行尾注释全形态），但要重写整个扫描器 + 处理 encoding/语法错误） —— 排除原因：本 change 的目标是补漏不是重构；AST 化属独立能力（且 `_TRIVIAL` 的「块内首条语句」判据用 AST 更自然），留 backlog 另立
- C5 拆成独立 change（权衡：C5 与其余四项无技术耦合，独立更干净） —— 排除原因：C5 是「同一类失败（模板漏源）」的第五例，且本 change 的 proposal 本身就是实证样本（脚手架产物缺 scope 段）；同批修可让 SC 直接以本 change 的产物为判据

## Success Criteria

- [ ] SC-1: `ci check-failures 2026-12-01-spike-channel`（归档 change）的 (g) 不再报「AND 超限」，因为该 spec 每个 scenario 的 AND 数 ≤5
- [ ] SC-2: 构造一个 scenario 内含 6 个 AND 的 spec，(g) 必须 WARN 且点名到该 scenario（`SC-00X`）
- [ ] SC-3: 声明 scope.paths 的 change，(q) 只对本 scope 内的测试文件要求红-绿证据；scope 外的测试文件不进入要求列表
- [ ] SC-4: 未声明 scope 的 change，(q) 行为与改动前一致（全量，不因缺少 scope 而 SKIP 或 FAIL）
- [ ] SC-5: `python tools/audit_silent_except.py` 扫出的点数从 25 变为 36（新增 11 处，实测值），且 `except Exception:  # noqa: BLE001` 形态被计入
- [ ] SC-6: 活审计表 `audit/except-points.yaml` 与实际扫描结果零漂移（逐条 file:line 对齐），`test_except_audit.py` 全绿
- [ ] SC-7: 设置 `FSTDD_GLOBAL_EXPERIENCES_DIR=/tmp/x` 后，`experience add` 落点在 `/tmp/x`；未设置时落点与改动前一致
- [ ] SC-8: 用 `fstdd new` 真实新建一个临时 change，其 `canonical/proposals/*.yaml` 含 `scope:` / `constraints` / `stakeholders` / `risk_areas` / `critical` / `anchoring` / `impact` 七个键（三源逐字一致）
- [ ] SC-9: `pytest upstream/tests` 全量零新增 FAIL（除 test_a6 结构性红外）
- [ ] SC-10: `canon generate` 产出的 `proposal.md` 含全部 15 段（改动前只有 5 段）—— 新增 10 段：Scope / Constraints / Stakeholders / Risk Areas / NonGoals / Critical / Risk Assessment / Anchoring / Anti-Goals / Alternatives
- [ ] SC-11: 渲染→解析闭环：`extract_proposal` 从 SC-10 生成的 md 回读到 6 个新段（scope / anti_goals / alternatives_considered / critical / risk_assessment / anchoring），且与 yaml 逐字段一致（改动前这 6 段读不到）
