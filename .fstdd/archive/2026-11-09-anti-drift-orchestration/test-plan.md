# v3.6.1+anti-drift-orchestration 测试方案与详细案例

> 版本：基于 stdd-repo@3.6.1（bd6dfe1）的增量
> 创建日期：2026-11-09
> 对应 Phase 2 Spec：canonical/specs/code/{gate-drift-echo, phase-drift-echo, brief-view}.yaml

## 一、测试策略

### 1.1 测试金字塔

- **单元/命令层为主**（沿用仓库既有模式）：`monkeypatch.chdir(tmp_path)` + 构造 `argparse.Namespace` 直调 `cmd_*` + `capsys` 断言 stdout + `pytest.raises(SystemExit)` 断退出码（模板：`upstream/tests/commands/test_gate.py:87-101`）。
- **drift 类集成**：`tmp_path + git init` 造最小仓库与 change（模板：`upstream/tests/test_anti_drift_gates.py:39-53` 的 `_make_change`），直调 `run_drift_checks` 与 cmd 层。
- 无 E2E 需求：CLI 层即最终交付面，命令层直调等价覆盖。

### 1.2 测试原则

- 每个 spec Scenario 至少 1 个 TC；THEN 中的 SHALL 必须有对应断言。
- 涉及中文 stdout 的断言统一在测试环境层设 `PYTHONUTF8=1 PYTHONIOENCODING=utf-8`（本机编码政策）。
- 回滚相关断言不依赖 `git checkout --`（本机 stat 缓存坑），一律 `git show HEAD:<path>` 重写。
- brief 行数断言用「stdout 行数 ≤20」硬断言，防止未来膨胀。

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| upstream/tests/test_anti_drift_gates.py | 24 | 单元/集成 | 三道闸判据与 check-drift CLI 全路径（本 change 抽取 run_drift_checks 的主回归面） |
| upstream/tests/commands/test_gate.py | 若干 | 命令层 | approve/amend-audit 行为与退出码 |
| upstream/tests/commands/test_phase.py | 若干 | 命令层 | advance 拒绝/推进语义 |
| upstream/tests/commands/test_status.py | 若干 | 命令层 | status 只读输出 |
| upstream/tests/conftest.py | — | fixture | temp_project / sample_change |

## 二、详细测试案例

### 功能 1：gate 自动反漂移回显（gate-drift-echo）

#### 案例 1.1 — 正常 change 默认回显

| 字段 | 内容 |
|------|------|
| **ID** | TC-GDE-001 |
| **对应 Spec** | gate-drift-echo → SC-001 |
| **优先级** | P1 |
| **预置条件** | tmp_path 最小仓库 + 活跃 change（满足 approve 前置） |
| **输入** | `gate approve --gate N`（默认参数） |
| **预期结果** | 退出码 0；stdout 含「反漂移检查（自动）」段与「自动化检查覆盖」计数行 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 1.2 — FAIL 漂移默认不拦

| 字段 | 内容 |
|------|------|
| **ID** | TC-GDE-002 |
| **对应 Spec** | gate-drift-echo → SC-002 |
| **优先级** | P0 |
| **预置条件** | 闸2 蔓延构造（实际实现）：scope.paths 只声明 ci.py，提交 guard.py 越界改动 ⇒ 闸2 FAIL。原设想的 deliver 冻结构造因已确认 Gate 幂等短路不可达，见 design-adjustments DA-01 |
| **输入** | `gate approve --gate N`（默认） |
| **预期结果** | 退出码 0；stdout 含 FAIL 明细与 skipped 明细；FAIL 措辞与 `ci check-drift` 同 change 一致 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 1.3 — --strict-drift 硬拦且不落确认

| 字段 | 内容 |
|------|------|
| **ID** | TC-GDE-003 |
| **对应 Spec** | gate-drift-echo → SC-003 |
| **优先级** | P0 |
| **预置条件** | 同 TC-GDE-002（闸2 蔓延构造） |
| **输入** | `gate approve --gate N --strict-drift` |
| **预期结果** | 退出码非 0；`.fstdd.yaml` 的 confirmed_at 未写入；stdout 仍含完整回显段 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 1.4 — amend-audit 豁免不触发

| 字段 | 内容 |
|------|------|
| **ID** | TC-GDE-004 |
| **对应 Spec** | gate-drift-echo → SC-004 |
| **优先级** | P0 |
| **预置条件** | 一个已归档 change |
| **输入** | `gate amend-audit` 追加审计 |
| **预期结果** | 退出码 0；stdout 不含「反漂移检查（自动）」段；追认行为不变 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 1.5 — 无 change 静默跳过

| 字段 | 内容 |
|------|------|
| **ID** | TC-GDE-005 |
| **对应 Spec** | gate-drift-echo → SC-005 |
| **优先级** | P1 |
| **预置条件** | 空仓库（无任何 change） |
| **输入** | `gate approve` |
| **预期结果** | 既有「找不到 change」错误路径（退出码与信息不变）；无自动检查段 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

### 功能 2：phase advance 自动反漂移回显（phase-drift-echo）

#### 案例 2.1 — 正常推进默认回显

| 字段 | 内容 |
|------|------|
| **ID** | TC-PDE-001 |
| **对应 Spec** | phase-drift-echo → SC-001 |
| **优先级** | P1 |
| **预置条件** | 可推进相位的活跃 change |
| **输入** | `phase advance`（默认） |
| **预期结果** | 退出码 0；stdout 含自动检查段与计数行 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 2.2 — FAIL 漂移默认不拦

| 字段 | 内容 |
|------|------|
| **ID** | TC-PDE-002 |
| **对应 Spec** | phase-drift-echo → SC-002 |
| **优先级** | P1 |
| **预置条件** | FAIL 漂移 change |
| **输入** | `phase advance`（默认） |
| **预期结果** | 退出码 0；stdout 含 FAIL 明细 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 2.3 — --strict-drift 硬拦且相位不推进

| 字段 | 内容 |
|------|------|
| **ID** | TC-PDE-003 |
| **对应 Spec** | phase-drift-echo → SC-003 |
| **优先级** | P0 |
| **预置条件** | 同 TC-PDE-002 |
| **输入** | `phase advance --strict-drift` |
| **预期结果** | 退出码非 0；`current_phase` 不变 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 2.4 — 既有拒绝语义不变

| 字段 | 内容 |
|------|------|
| **ID** | TC-PDE-004 |
| **对应 Spec** | phase-drift-echo → SC-004 |
| **优先级** | P0 |
| **预置条件** | gate 相位未 confirmed_at 的 change |
| **输入** | `phase advance` 及 `--strict-drift` 变体 |
| **预期结果** | 既有拒绝信息与退出码（非 0）不变；自动段不得改变退出判定 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

### 功能 3：brief 锚定视图（brief-view）

#### 案例 3.1 — status --brief 形态硬断言

| 字段 | 内容 |
|------|------|
| **ID** | TC-BRF-001 |
| **对应 Spec** | brief-view → SC-001 |
| **优先级** | P0 |
| **预置条件** | 活跃 change |
| **输入** | `status --brief` |
| **预期结果** | 退出码 0；stdout 行数 ≤20；同时含当前相位、活跃 Gate、automated 计数、下一步提示 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 3.2 — 无 change 退出 0

| 字段 | 内容 |
|------|------|
| **ID** | TC-BRF-002 |
| **对应 Spec** | brief-view → SC-002 |
| **优先级** | P1 |
| **预置条件** | 空仓库 |
| **输入** | `status --brief` |
| **预期结果** | 退出码 0；输出明示「无活跃 change」 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 3.3 — 双挂点关键行一致

| 字段 | 内容 |
|------|------|
| **ID** | TC-BRF-003 |
| **对应 Spec** | brief-view → SC-003 |
| **优先级** | P1 |
| **预置条件** | 同一活跃 change |
| **输入** | 分别执行 `gate brief` 与 `status --brief` |
| **预期结果** | 相位行、活跃 Gate 行、automated 计数行逐字一致 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 3.4 — scope 未声明标注

| 字段 | 内容 |
|------|------|
| **ID** | TC-BRF-004 |
| **对应 Spec** | brief-view → SC-004 |
| **优先级** | P1 |
| **预置条件** | proposal 未声明 scope.paths 的 change |
| **输入** | `status --brief` |
| **预期结果** | 红线摘要显示未声明 + 闸2 WARN 档标注；退出码 0 |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

#### 案例 3.5 — backlog 计数口径

| 字段 | 内容 |
|------|------|
| **ID** | TC-BRF-005 |
| **对应 Spec** | brief-view → SC-005 |
| **优先级** | P1 |
| **预置条件** | backlog 含混合 `- [ ]` / `- [x]` 条目 |
| **输入** | `status --brief` |
| **预期结果** | 未闭合数仅统计 `- [ ]` |
| **当前状态** | ✅ 已覆盖（test_anti_drift_orchestration.py）|

## 三、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| run_drift_checks 抽取回归 | test_anti_drift_gates.py 全部 24 用例全绿 | 同左（drift 类本身即集成） | — | 🟡 待 BUILD 验证 |
| gate approve 自动段 | TC-GDE-001/002/003/005 | TC-GDE-004（归档 change） | — | 🟡 |
| phase advance 自动段 | TC-PDE-001/002/003/004 | 同左 | — | 🟡 |
| brief 双挂点 | TC-BRF-001/002/004/005 | TC-BRF-003（跨命令一致性） | — | 🟡 |

## 四、回归风险矩阵

| 风险区域 | 本次改动 | 已有回归保护 | 风险等级 |
|----------|---------|-------------|---------|
| ci.py cmd_check_drift | 聚合段抽为 run_drift_checks（纯搬移） | test_anti_drift_gates.py 24 用例 | 🟡 中（搬移引入回归则全红，易发现） |
| gate.py approve 主路径 | 插入自动段 + --strict-drift | commands/test_gate.py + 新增 TC-GDE-* | 🟡 中 |
| gate.py amend-audit / file_token 分支 | 不改（分支先 return） | TC-GDE-004 显式守卫 | 🟢 低 |
| phase.py advance | 插入自动段 + --strict-drift | commands/test_phase.py + TC-PDE-004 守卫既有拒绝 | 🟡 中 |
| status.py | 新增 --brief（不动默认输出） | commands/test_status.py | 🟢 低 |
| 三道闸判据 | 非目标（不动） | test_anti_drift_gates.py | 🟢 低 |

## 五、建议补充顺序

1. **第一优先**（BUILD 内必须全绿）：TC-GDE-002 / TC-GDE-003 / TC-GDE-004 / TC-PDE-003 / TC-PDE-004 / TC-BRF-001（全部 P0）+ test_anti_drift_gates.py 回归
2. **第二优先**：TC-GDE-001 / TC-GDE-005 / TC-PDE-001 / TC-PDE-002 / TC-BRF-002 / TC-BRF-003 / TC-BRF-004 / TC-BRF-005（P1）
3. **第三优先**：无（范围已收敛，无 P2）

## 六、证据记录

- BUILD 阶段每 TC 执行后在此追加：命令、退出码、stdout 关键行、执行时间。
- 回归基线：test_anti_drift_gates.py 24 用例 + commands/ 三文件在改动前全绿（Gate 2 前提，2026-11-09 会话内核查）。
