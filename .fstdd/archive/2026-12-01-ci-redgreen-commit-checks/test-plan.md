# ci 双检查项 测试方案与详细案例

> 版本：2026-12-01-ci-redgreen-commit-checks
> 创建日期：2026-12-01
> 对应 Phase 2 Spec：canonical/specs/code/ci-red-green-check.yaml + ci-commit-format-check.yaml + canonical/specs/agent/

## 一、测试策略

### 1.1 测试金字塔

单元测试为主（两个检查函数的分支覆盖：PASS/WARN/FAIL/SKIP × 触发条件组合），集成测试为辅（check-failures 输出含新检查项、check-drift --json schema 兼容）。无 E2E——检查项本身是 CLI 内部件，pytest 直接调用函数级 + CLI 级双层验证。

### 1.2 测试原则

- 四态全覆盖：每个新检查项的 PASS/WARN/FAIL/SKIP 四条路径各有至少 1 个用例（老 change 兼容 SKIP 路径是本 change 的核心承诺，必须最先测）
- 红灯先行：TDD——先写用例看失败（检查函数未实现时 ImportError/KeyError），再实现转绿
- 全量门禁基线不劣化：957 用例零新增 FAIL

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| upstream/tests/test_ci_*.py（既有 ci 检查用例） | 待 BUILD 期盘点 | 单元+集成 | (a)–(p) 既有检查项（新用例挂同文件或新文件，遵循既有 fixture 模式） |
| 全量门禁 | 957 | 全量 | 回归基线 |

## 二、审查重点（Review Focus）

> 规格隐含但未被下方任何 TC 覆盖的失败模式，每条必须关联一个覆盖它的 TC-ID。
> 此段为空时，必须显式写「已检查，未发现」——留空等于没检查。
> 上限 5 条：写最多的 5 个最危险项，不求全。

| # | 输入/条件（规格未明说但会弄坏程序的场景） | 正常人期待的行为 | 覆盖 TC-ID |
|---|---|---|---|
| 1 | 测试文件路径含中文/空格（quotepath 引号包裹）导致 (q) 的 diff 文件识别漏文件 | 复用 (b) 修复后的 quotepath=off + NUL 切分管线，中文路径测试文件被正确识别 | TC-CRC-009 |
| 2 | check-drift --json 的消费方（gate/phase 自动回显，v3.6.1 反漂移编排层）对新检查项 (q)/(r) 的四态 schema 解析异常 | --json 输出 schema 不变（新检查项作为普通条目复用既有 schema），编排层零感知 | TC-CRC-010 |
| 3 | `--strict` 语义不一致：(q)/(r) 的 strict 升 FAIL 与 check-drift --strict 口径不同（如 FAIL/WARN 阈值错位） | --strict 时缺证据/不合规 subject 均 FAIL；不带时均 WARN；与 (n)(o) 的 strict 行为逐字一致 | TC-CRC-004/007 |
| 4 | change 处于 build 相位但 test-plan.md 完全不存在（非老模板而是根本没写） | (q) SKIP 并提示原因，不因缺文件崩溃（FileNotFoundError 防御） | TC-CRC-011 |
| 5 | baseline 后 commit 数为 0（刚进 build 未 commit） | (r) PASS 并回显「0 个 commit」，不 WARN 不 SKIP | TC-CRC-012 |

## 三、详细测试案例

> **TC → 测试函数映射约定**：每个 TC 的实现落在同名测试文件里，测试函数的 docstring 首行标注 `TC-XXX-NNN`；`grep -n 'TC-XXX-NNN' tests/` 可直接定位。
> 本表「当前状态」列在 BUILD 末尾按实测回填（SPEC 期一律写「测试缺」，实现后须订正，
> 否则交付的 test-plan 会声称所有测试都不存在）。


### 功能 1：(q) check_regression_red_green（REQ-001 / SC-001–003）

#### 案例 1.1 — WARN 路径：缺红绿证据声明

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-001 |
| **对应 Spec** | ci-red-green-check/spec.md → SC-001 AND 条款 |
| **优先级** | P0 |
| **预置条件** | fixture change 处于 build 相位，diff 含 2 个测试文件，test-plan 有红绿段但只声明 1 个 |
| **输入** | 调用 check_regression_red_green(change_dir, project_root) |
| **预期结果** | 返回 ("WARN", ...)，消息含「1 声明/2 文件」语义；--strict 下返回 FAIL |
| **当前状态** | ✅ 已覆盖（TDD 红灯先行） |

#### 案例 1.2 — PASS 路径：证据齐全

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-002 |
| **对应 Spec** | ci-red-green-check/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | 同上但 2 个文件均有声明（声明含文件名+回退验证语义） |
| **输入** | 同上 |
| **预期结果** | 返回 ("PASS", ...)，消息回显声明数 2 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 1.3 — SKIP 路径：老模板无段

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-003 |
| **对应 Spec** | ci-red-green-check/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | build 相位 + 测试文件变更 + test-plan 无「红-绿验证证据」段 |
| **输入** | 同上 |
| **预期结果** | 返回 ("SKIP", ...)，老 change 不爆 WARN |
| **当前状态** | ✅ 已覆盖 |

#### 案例 1.4 — SKIP 路径：相位门控 + diff 失败

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-004 |
| **对应 Spec** | ci-red-green-check/spec.md → SC-001/SC-003 |
| **优先级** | P1 |
| **预置条件** | ① spec 相位的 change；② baseline 不可达的 build change |
| **输入** | 同上（两场景） |
| **预期结果** | ① 相位不符 SKIP；② diff 管道失败 SKIP（不 WARN 不 FAIL） |
| **当前状态** | ✅ 已覆盖 |

### 功能 2：(r) check_commit_format（REQ-001 / SC-001–003）

#### 案例 2.1 — WARN 路径：不合规 subject 逐条列出

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-005 |
| **对应 Spec** | ci-commit-format-check/spec.md → SC-001 AND 条款 |
| **优先级** | P0 |
| **预置条件** | fixture build change，baseline 后 2 个 commit：「fix 支付 bug」（无 type 冒号）+「feat(支付): 修复回调」（合规） |
| **输入** | 调用 check_commit_format(change_dir, project_root) |
| **预期结果** | WARN，消息含「fix 支付 bug」原文、不含合规项；--strict 下 FAIL |
| **当前状态** | ✅ 已覆盖 |

#### 案例 2.2 — PASS 路径：全部合规（含名词短语 subject）

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-006 |
| **对应 Spec** | ci-commit-format-check/spec.md → SC-003 |
| **优先级** | P0 |
| **预置条件** | baseline 后 commit「feat(ci): 反漂移编排层两连交付入库」（本仓真实惯例形态，名词短语） |
| **输入** | 同上 |
| **预期结果** | PASS（正则只查 type 枚举+冒号空格+非空描述，不查动宾短语） |
| **当前状态** | ✅ 已覆盖 |

#### 案例 2.3 — 降级路径：baseline 不可达 + 零 commit

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-007 |
| **对应 Spec** | ci-commit-format-check/spec.md → SC-002 |
| **优先级** | P1 |
| **预置条件** | ① 缺 baseline 的 build change；② baseline 后 0 commit |
| **输入** | 同上（两场景） |
| **预期结果** | ① WARN 并说明 baseline 不可达原因；② PASS 回显「0 个 commit」 |
| **当前状态** | ✅ 已覆盖 |

### 功能 3：注册与集成（Review Focus #2 驱动）

#### 案例 3.1 — 检查项注册与 --json schema

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-010 |
| **对应 Spec** | 双 spec 集成语义（CHECKS 注册机制） |
| **优先级** | P0 |
| **预置条件** | 两函数已 @register_check |
| **输入** | `ci check-failures <change>` + `ci check-drift <change> --json` |
| **预期结果** | 输出含 (q)(r) 条目各≥1；--json 输出复用既有四态 schema（无新字段），json.loads 可解析 |
| **当前状态** | ✅ 已覆盖（`test_both_checks_registered`） |

### 功能 4：Review Focus 边界（上表 #1 / #4 / #5 驱动）

> 原先是「Review Focus 边界 TC-CRC-009/011/012」一句话挂在矩阵里，没有案例块 ⇒
> (d) 检查只认 `| **ID** | TC-XXX-NNN |` 单值定义点，这 3 条会被算成「引用了但没定义」。
> 现按条拆成独立案例（测试早已存在，缺的是文档定义）。

#### 案例 4.1 — 中文/空格路径的测试文件被正确识别

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-009 |
| **对应 Spec** | ci-redgreen-commit-checks/spec.md → SC-001（文件识别不因编码失效） |
| **优先级** | P1 |
| **预置条件** | diff 中含中文名测试文件（如 `测试 用例.py`），test-plan 已声明其 basename |
| **输入** | `check_regression_red_green(change_dir, root)` |
| **预期结果** | 该文件被计入 changed_tests 且被识别为已声明 ⇒ PASS（不因 quotepath 引号包裹漏判成「缺证据」） |
| **当前状态** | ✅ 已覆盖（`test_red_green_chinese_path_test_file`） |

#### 案例 4.2 — build 相位但 test-plan.md 完全不存在

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-011 |
| **对应 Spec** | ci-redgreen-commit-checks/spec.md → SC-001（缺文件不等于通过） |
| **优先级** | P1 |
| **预置条件** | change 处于 build，目录内**没有** test-plan.md（不是老模板，是压根没写） |
| **输入** | `check_regression_red_green(change_dir, root)` |
| **预期结果** | 返回 SKIP 并给出原因文案；不抛 FileNotFoundError、不误判 PASS |
| **当前状态** | ✅ 已覆盖（`test_red_green_missing_test_plan_skips`） |

#### 案例 4.3 — baseline 后 0 个 commit

| 字段 | 内容 |
|------|------|
| **ID** | TC-CRC-012 |
| **对应 Spec** | ci-redgreen-commit-checks/spec.md → SC-002（空区间不是违规） |
| **优先级** | P1 |
| **预置条件** | baseline == HEAD（刚进 build 还没 commit） |
| **输入** | `check_commit_format(change_dir, root)` |
| **预期结果** | PASS 且文案含「0 个 commit」；不 WARN、不 SKIP（避免「没检查」被当成「检查过」） |
| **当前状态** | ✅ 已覆盖（`test_commit_format_no_baseline_and_zero_commits`） |

## 四、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| (q) 四态分支 | TC-CRC-001~004 | TC-CRC-010 | — | 🟢 |
| (r) 四态分支 | TC-CRC-005~007 | TC-CRC-010 | — | 🟢 |
| Review Focus 边界 | TC-CRC-009/011/012 | — | — | 🟢 |
| 全量回归 | — | CP-6（957 基线） | — | 🟡 |

## 五、回归风险矩阵

| 风险区域 | 本 change 改动 | 已有回归保护 | 风险等级 |
|----------|-------------|-------------|---------|
| ci.py CHECKS 注册表 | 新增 2 函数（零改动既有函数） | 既有 (a)–(p) 用例 | 🟢 |
| check-drift --json 编排 | 自动纳入新检查项（无改动） | 编排层用例（v3.6.1） | 🟡 |
| gate/phase 自动回显消费方 | 输出条目 +2，schema 不变 | 回显用例 | 🟡 |
| 全量门禁 | 新检查项对存量 fixture change 的行为 | 957 基线 | 🟡 |

## 六、建议补充顺序

1. **第一优先**（TDD 红灯先行）：TC-CRC-001 / TC-CRC-003 / TC-CRC-005 / TC-CRC-006
2. **第二优先**：TC-CRC-002 / TC-CRC-004 / TC-CRC-007 / TC-CRC-010
3. **第三优先**：TC-CRC-009 / TC-CRC-011 / TC-CRC-012（Review Focus 边界，BUILD 末尾补）

## 七、红-绿验证证据

> 门禁与 TC 覆盖检查只验证测试**通过**，从不验证测试**能不能失败**。永真的测试
> （断言写歪 / mock 了自己 / 断言写在 `try` 里）在本仓是全绿的 —— 检查的是形状，不是效力。
> 判据（`ci check-failures` 的 (q)）：本 change 的**每一个**改动测试文件都须在本段点名。
>
> 「红」不接受「理论上会失败」：下表全部是**实跑观测**——把被测源码/模板用
> `git checkout --` 回退到 baseline、保留测试文件，跑一遍，再还原。回退范围写明便于复核。
>
> ⚠️ 本批 4 个并行 change 共用同一 baseline，故 (q) 取到的改动测试文件是**全批 7 个**
> 而非本 change 专属的 1 个。(q) 目前不做 scope 过滤（与 (b) 的口径不同），
> 这是已知限制，已入 backlog。

| 测试文件 | 红（回退修复后实际观测） | 绿（修复后） |
|---|---|---|
| `upstream/tests/commands/test_ci_redgreen_commit.py` | 回退 `upstream/fstdd/cli/commands/ci.py` ⇒ `ImportError: cannot import name 'check_commit_format'`，10 例全部无法收集 | 10/10 passed |
| `upstream/tests/commands/test_spike_channel.py` | 回退 `ci.py` + `finder.py` + `new.py` ⇒ `ImportError: cannot import name '_spike_ttl_days'`，14 例无法收集 | 14/14 passed |
| `upstream/tests/commands/test_experience_global_storage.py` | 回退 `experience.py` ⇒ 11 failed / 2 passed（`test_add_defaults_to_global_and_project_local_flag`、`test_migrate_global_copies_and_is_idempotent`、`test_global_wins_on_duplicate_id` 等全红） | 13/13 passed |
| `upstream/tests/test_template_enhance.py` | 回退两份 `proposal.yaml` + 两份 `test-plan.md` + `canon.py` 的 `CANONICAL_PROPOSAL_TEMPLATE` ⇒ 4 failed（`test_proposal_template_has_three_sections` / `test_proposal_template_guidance_wording` / `test_test_plan_template_review_focus_section` / `test_embedded_template_scaffold_has_three_sections`） | 6/6 passed |
| `upstream/tests/commands/test_experience.py` | 回退 fixture 的 `global_dir` 补丁（源码不回退）⇒ `add` 落真实 HOME 库，`list` 的 `len(data) == 0` 断言失败。实测首轮全量因此 19 例红 | 与下一行合计 48 passed |
| `upstream/tests/commands/test_coverage_boost.py` | 同上：`_setup_exp_dir` 缺 `global_dir` ⇒ 条目写进 HOME，断言读不到 fixture 内容 | 同上 48 passed |
| `upstream/tests/commands/test_patch1_coverage.py` | 回退 `_pin_global_experiences(...)` 调用 ⇒ `add` 落 HOME，撞残留 `.experience-index.lock`，等锁 20s 后 `SystemExit(1)` | 11/11 passed |

- 回退/还原全程在仓库外备份（`E:/FSTDD/.redgreen-bak`），还原后 `git status` 与回退前一致（29 项）。
- 只对「本 change 引入或改动过的测试」要求红证据；既有测试被改动时写清改动前后的断言差异。

## 八、证据记录

> 每条引用实测数据的证据必须可定位**观测时刻**与**代码版本**（TC-EPR-002）。

| 证据 | observed_at（带时区） | observed_base_git_sha | 来源 |
|---|---|---|---|
| ci.py 检查项注册机制（@_register_check :16-17）与 WARN 级参照实现（check_backlog_open :871，含「只 WARN 不阻断」设计注释） | 2026-11-30T16:55:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | upstream/fstdd/cli/commands/ci.py 实读 |
| 本仓 commit subject 实际惯例（feat(ci)/chore(skills)/fix(skills) + 名词短语描述） | 2026-11-30T16:02:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | git log -3 实测 |
| superpowers-zh v1.9.1 红绿验证硬规则 + Conventional Commits 中文化规范 | 2026-11-30T16:02:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | E:/FSTDD/_tmp2/spz-pkg/package/skills/ 留档 |

- `observed_at` 是**信息采集时刻**，不是文档生成时刻。
- 缺 `observed_at` 的证据时效判为「无法判定」。

## 九、金融 10 维测试覆盖

> 由 understand.md Step 0.5 判定。非金融项目跳过本章节。（本 change 未命中金融关键词白名单，FINANCIAL_PROJECT=NO）
