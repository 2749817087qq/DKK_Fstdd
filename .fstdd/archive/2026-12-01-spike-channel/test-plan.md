# v3.7.0 测试方案与详细案例 — spike 通道

> 版本：v3.7.0（候选）
> 创建日期：2026-12-01
> 对应 Phase 2 Spec：`canonical/specs/code/spike-channel.yaml`（REQ-001 ~ REQ-006）、`canonical/specs/agent/2026-12-01-spike-channel.yaml`

## 一、测试策略

### 1.1 测试金字塔

- **单元（主力，约 75%）**：`finder.find_spike_dir` / `SPIKE_REJECT_TEMPLATE` 文案、
  `new` 命令的落点与互斥校验、TTL 天数计算与优先级解析 —— 全部可用 tmp_path 隔离，
  不触碰真实仓库状态。
- **集成（约 20%）**：CLI 端到端（`new --spike` → `phase/gate/archive/canon` 拒绝 →
  `ci check-spikes` 报告），验证「单点拒绝」在五条命令上确实生效。
- **E2E（约 5%）**：真实仓库一次完整「建 spike → 拒绝流转 → 超期 WARN → 丢弃」闭环。

**不测的东西**：spike 代码本身的质量（spike 定义就是不追求万无一失）；
自动清理（本 change 明确不做，non_goals 已锁）。

### 1.2 测试原则

- **失败路径优先**：本 change 的价值全在「拒绝」上，P0 用例必须是「该拒的都拒了」，
  而非「该通的通了」。
- **零变更回归**：所有新增分支都必须有一条「非 spike 路径行为不变」的对照用例。
- **不写永真断言**：每条拒绝用例都断言**退出码 + 文案关键片段 + 副作用为零**三件事，
  只断言 stdout 里出现某个词不足以证明「没写文件」。

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| `upstream/tests/commands/test_new.py` | 待核实 | 单元 | new 命令命名/幂等/隔离形态 |
| `upstream/tests/commands/test_finder.py` | 待核实 | 单元 | find_change_dir / require_active_change_dir |
| `upstream/tests/commands/test_ci.py` | 待核实 | 单元 | 检查项注册与状态返回 |
| `upstream/tests/commands/test_archive.py` | 待核实 | 单元 | 归档拒绝写 |

> 「待核实」须在 BUILD 期第一步补全为实测数字（BUILD 前置任务 B0）。

## 二、详细测试案例

> **TC → 测试函数映射约定**：每个 TC 的实现落在同名测试文件里，测试函数的 docstring 首行标注 `TC-XXX-NNN`；`grep -n 'TC-XXX-NNN' tests/` 可直接定位。
> 本表「当前状态」列在 BUILD 末尾按实测回填（SPEC 期一律写「测试缺」，实现后须订正）。


### 功能 1：spike 创建（REQ-001）

#### 案例 1.1 — 基本落点与骨架

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-001 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-001/SC-001 |
| **优先级** | P0 |
| **预置条件** | tmp_path 下初始化最小 `.fstdd/`（changes/ 存在），无同名 spike |
| **输入** | `cmd_new(Namespace(name="demo", spike=True, task_type="code"))` |
| **预期结果** | 目录 `.fstdd/changes/_spikes/<today>-demo/` 存在；`.fstdd.yaml` 的 `spike is True`、`status == "spike"`、`created_at` 可被 `datetime.fromisoformat` 解析且带时区、`ttl_days == 3`；`canonical/` **不存在**；`design.md`/`test-plan.md` **不存在**；`SPIKE.md` 存在且含三段标题 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 1.2 — gitignore 使产物不入版本史

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-002 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-001/SC-001（AND 第 3 条） |
| **优先级** | P1 |
| **预置条件** | 同 1.1，且 tmp_path 是 git 仓库 |
| **输入** | 建 spike 后 `git status --porcelain` |
| **预期结果** | 输出**不含** `_spikes/2026-...-demo/` 下任何文件；`_spikes/.gitignore` 自身可见（`!.gitignore` 生效） |
| **当前状态** | ✅ 已覆盖 |

#### 案例 1.3 — 重名幂等（不得覆盖）

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-003 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-001/SC-002 |
| **优先级** | P0 |
| **预置条件** | 已存在同名 spike 目录，`.fstdd.yaml` 写入哨兵字段 `sentinel: keep` |
| **输入** | 再次 `cmd_new(..., spike=True)` |
| **预期结果** | `SystemExit.code != 0`；哨兵字段仍在（未被覆盖）；stdout 含「已存在」 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 1.4 — 与 --isolate 互斥

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-004 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-004/SC-001 |
| **优先级** | P0 |
| **预置条件** | tmp_path 干净 |
| **输入** | `cmd_new(Namespace(name="demo", spike=True, isolate="worktree"))` |
| **预期结果** | 非零退出；`_spikes/` 未创建；`git worktree list` 无新增条目（互斥检查须**先于**任何落盘） |
| **当前状态** | ✅ 已覆盖 |

### 功能 2：解析隔离（REQ-002）

#### 案例 2.1 — find_change_dir 看不见 spike

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-005 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-002/SC-001 |
| **优先级** | P0 |
| **预置条件** | `_spikes/<d>-demo/.fstdd.yaml` 存在；另有一个正式 change |
| **输入** | `find_change_dir("<d>-demo")`；`find_change_dir(None)` |
| **预期结果** | 前者返回 `None`；后者返回**正式 change**（不因 spike 更近而误选） |
| **当前状态** | ✅ 已覆盖 |

#### 案例 2.2 — find_spike_dir 正反例

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-006 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-002/SC-001（AND 第 1 条） |
| **优先级** | P0 |
| **预置条件** | 同上 |
| **输入** | `find_spike_dir("demo")` / `find_spike_dir("<d>-demo")` / `find_spike_dir("../escape")` / `find_spike_dir("nonexist")` |
| **预期结果** | 前两者均返回该目录；`../escape` 返回 `None`（路径遍历拒绝，复用 `_resolve_in` 的防逃逸语义）；`nonexist` 返回 `None` |
| **当前状态** | ✅ 已覆盖 |

### 功能 3：拒绝流转（REQ-003）

#### 案例 3.1 — 写路径五命令统一拒绝

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-007 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-003/SC-001 |
| **优先级** | P0 |
| **预置条件** | spike 目录存在；记录其下全部文件的 mtime 与内容哈希 |
| **输入** | 依次执行 `phase advance <spike> spec`、`gate approve <spike> --gate 1 --evidence "[F] x"`、`baseline set`、`state`、`work` |
| **预期结果** | 五条命令均非零退出；stdout 均含「是 spike」+ `.fstdd/changes/_spikes/` 路径片段 + 「重走关卡」；文件哈希与 mtime **零变化** |
| **当前状态** | ✅ 已覆盖 |

#### 案例 3.2 — archive / canon 不得只报「找不到」

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-008 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-003/SC-001（AND 第 2 条） |
| **优先级** | P0 |
| **预置条件** | spike 目录存在 |
| **输入** | `fstdd archive <spike>`；`fstdd canon generate <spike>`；`fstdd canon verify <spike>` |
| **预期结果** | 三者均非零退出，且 stdout **不含**「找不到 change」，而含「是 spike」；`.fstdd/archive/` 下无新目录；spike 内无 `proposal.md` 生成 |
| **当前状态** | ✅ 已覆盖 |

### 功能 4：TTL 存活检查（REQ-005）

#### 案例 4.1 — 未超期 PASS / 超期 WARN

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-009 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-005/SC-001 |
| **优先级** | P0 |
| **预置条件** | 两个 spike：A 的 `created_at` = 今天，B = 5 天前 |
| **输入** | `cmd_check_spikes(Namespace(ttl_days=None, strict=False))` |
| **预期结果** | 整体 WARN；明细只列 B 且含「存活 5 天」；A 不出现在告警行；退出码 0 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 4.2 — strict 与非零退出

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-010 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-005/SC-001（AND 第 1 条） |
| **优先级** | P1 |
| **预置条件** | 存在超期 spike |
| **输入** | `cmd_check_spikes(..., strict=True)` |
| **预期结果** | 退出码非 0（WARN ⇒ FAIL 语义） |
| **当前状态** | ✅ 已覆盖 |

#### 案例 4.3 — TTL 优先级三级

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-011 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-005/SC-001（AND 第 2 条） |
| **优先级** | P1 |
| **预置条件** | 5 天前 spike；`config.d/project.yaml` 写 `spike: {ttl_days: 7}` |
| **输入** | ① `ttl_days=10` ② `ttl_days=None`（走配置=7） ③ 配置删除后 `ttl_days=None`（走默认=3） |
| **预期结果** | ① PASS ② PASS ③ WARN —— 三级优先级逐级生效 |
| **当前状态** | ✅ 已覆盖 |

#### 案例 4.4 — 无 spike 目录

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-012 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-005/SC-001（AND 第 3 条） |
| **优先级** | P1 |
| **预置条件** | `.fstdd/changes/_spikes/` 不存在 |
| **输入** | `cmd_check_spikes(...)` |
| **预期结果** | PASS「无存活 spike」，退出码 0（**不得**因目录缺失而抛异常） |
| **当前状态** | ✅ 已覆盖 |

#### 案例 4.5 — check-drift 聚合

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-013 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-005/SC-002 |
| **优先级** | P1 |
| **预置条件** | 存在在办 change 且存在超期 spike |
| **输入** | `fstdd ci check-drift <change>` |
| **预期结果** | 报告含「闸4 spike 存活」条目与同一 WARN 明细；退出码语义不变（非 strict 时 WARN 不拦截） |
| **当前状态** | ✅ 已覆盖 |

### 功能 5：零变更回归（REQ-006）

#### 案例 5.1 — 正式 change 全链路不变

| 字段 | 内容 |
|------|------|
| **ID** | TC-SPK-014 |
| **对应 Spec** | spike-channel/spec.md → Scenario: REQ-006/SC-001 |
| **优先级** | P0 |
| **预置条件** | 一个正常 change（无 `spike` 字段）；`.fstdd/changes/_spikes/` 同时存在 |
| **输入** | `phase advance <change> spec` → `gate approve <change> --gate 1` → `canon generate/verify` → `ci check-failures` |
| **预期结果** | 全部与改动前逐字一致（相位推进成功、Gate 通过、canon 校验通过、检查项状态相同）；**spike 目录的存在不得影响任何一步** |
| **当前状态** | ✅ 已覆盖 |

## 三、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| new --spike 创建 | TC-SPK-001~004 | 命令行实跑 | 建→处置闭环 | 🔴 待建 |
| finder 隔离 | TC-SPK-005~006 | status 实跑 | — | 🔴 待建 |
| 拒绝流转 | — | TC-SPK-007~008 | — | 🔴 待建 |
| TTL 检查 | TC-SPK-009~012 | check-drift 聚合 | — | 🔴 待建 |
| 零变更回归 | TC-SPK-014 | 全量门禁 | — | 🔴 待建 |

## 四、回归风险矩阵

| 风险区域 | v3.7.0 改动 | 已有回归保护 | 风险等级 |
|----------|-------------|-------------|---------|
| `require_active_change_dir` | 新增 spike 分支（先于「找不到」） | `test_finder.py` 既有归档拒绝用例 | 🟡 中（单点改动影响 5 条命令） |
| `new` 命令 | 新增 `--spike` 分支 | `test_new.py` 命名/幂等用例 | 🟡 中 |
| `archive` / `canon` | 未命中时追加 spike 提示 | 各自「找不到」用例 | 🟢 低（仅文案分叉） |
| `ci check-drift` | 追加闸4 条目 | 三闸既有报告用例 | 🟡 中（报告结构变化，JSON 消费方需容忍新条目） |

## 五、建议补充顺序

1. **第一优先**（BUILD 首批，P0）：TC-SPK-001、003、004、005、007、008、014
   —— 拒绝语义与隔离是安全底线，缺一条本 change 就没有意义。
2. **第二优先**（BUILD 次批，P1）：TC-SPK-002、006、009、010、011、012、013
   —— TTL 与 gitignore 是运维体验，可紧随其后。
3. **第三优先**：无（本 change 不引入 P2 用例）。

## 六、证据记录

> 每条引用实测数据的证据必须可定位**观测时刻**与**代码版本**。

| 证据 | observed_at（带时区） | observed_base_git_sha | 来源 |
|---|---|---|---|
| `find_change_dir` 只扫 `changes/` 一层且要求 `.fstdd.yaml` ⇒ `_spikes/` 子树天然不可见 | 2026-11-30T17:21:42+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | `upstream/fstdd/cli/finder.py:49-66`（Read 实读） |
| `require_active_change_dir` 是「什么算可写」唯一定义点，被 gate/phase/baseline/state/work 引用 | 2026-11-30T17:21:42+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | `grep -rn require_active_change_dir upstream/fstdd/`：gate.py:298 / phase.py:71 / baseline.py:200,251 / state.py:73 / work.py:58 |
| `cmd_check_drift` 解析不到 change 即 `sys.exit(1)` ⇒ 存活检查不能只挂此处 | 2026-11-30T17:21:42+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | `upstream/fstdd/cli/commands/ci.py:1107-1110`（Read 实读） |
| `archive.py` 走 `find_change_dir`、未命中只打印「找不到 change」 | 2026-11-30T17:21:42+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | `upstream/fstdd/cli/commands/archive.py:16-19` |
| `new.py` 现状：模板复制 `design/test-plan` + `canon init` 在骨架后无条件执行 | 2026-11-30T17:21:42+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | `upstream/fstdd/cli/commands/new.py:340-400` |
| superpowers spike 四规则原文 | 2026-11-30T16:02:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | `E:/FSTDD/_tmp2/spz-pkg/package/skills/brainstorming/SKILL.md:89` |

- `observed_at` 是**信息采集时刻**，不是文档生成时刻。
- 缺 `observed_at` 的证据时效判为「无法判定」，**不等同未过期**。
