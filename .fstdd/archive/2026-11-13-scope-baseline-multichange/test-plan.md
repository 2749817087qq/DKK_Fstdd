# v3.6.1+scope-baseline-multichange 测试方案与详细案例

> 版本：基于 stdd-repo@3.6.1 + 5bb5483 的增量
> 创建日期：2026-11-13
> 对应 Phase 2 Spec：canonical/specs/code/{porcelain-path-decode, scope-exempt-declare, baseline-refresh}.yaml

## 一、测试策略

### 1.1 测试金字塔

沿用仓库既有模式：`tmp_path + git init` 最小仓库 + `monkeypatch.chdir` + `argparse.Namespace`
直调 `cmd_*` + `capsys` + `pytest.raises(SystemExit)`（test_anti_drift_gates.py / test_gate.py 先例）。
新增 `upstream/tests/test_scope_baseline_multichange.py` 承载全部新用例。

### 1.2 测试原则

- 中文路径用例必须真实含中文（解码正确性不可用 ASCII 伪造）。
- baseline 前移/回退用多 commit 链构造（`_commit_all` 返回 sha 记账）。
- 回滚一律 `git show HEAD:<path>` 强制重写（stat 缓存坑）。
- exempt「行为不变」判据用对照断言：改前（HEAD）与改后输出 diff 仅含新增申报段。

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| upstream/tests/test_anti_drift_gates.py | 27 | 单元/集成 | 闸2 判据主体回归面 |
| upstream/tests/test_repo_home.py::test_a6 | 1 | 完整性 | untracked 完整性（依赖本 change 收口转绿） |
| upstream/tests/commands/（无 baseline 专测文件） | — | 命令层 | establish/show/check 经 commands/ 全目录回归覆盖 |

## 二、详细测试案例

### 功能 1：porcelain 路径解码（porcelain-path-decode）

#### 案例 1.1 — 中文目录 untracked 解码

| 字段 | 内容 |
|------|------|
| **ID** | TC-PDEC-001 |
| **对应 Spec** | porcelain-path-decode → SC-001 |
| **优先级** | P0 |
| **预置条件** | untracked 文件位于 `.fstdd/archive/…/specs/brief 锚定视图/` 中文路径 |
| **输入** | `check_scope_creep(change_dir, repo)` |
| **预期结果** | 路径解码无引号无转义；`.fstdd/archive/` 前缀命中豁免不计越界 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 1.2 — diff 侧中文文件名可匹配

| 字段 | 内容 |
|------|------|
| **ID** | TC-PDEC-002 |
| **对应 Spec** | porcelain-path-decode → SC-002 |
| **优先级** | P1 |
| **预置条件** | scope.paths 声明中文路径文件，修改该文件并 commit |
| **输入** | `check_scope_creep(change_dir, repo)` |
| **预期结果** | 解码后路径命中 scope，PASS 不误报 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

### 功能 2：scope.exempt 显式豁免（scope-exempt-declare）

#### 案例 2.1 — exempt 命中不计 FAIL 且单列

| 字段 | 内容 |
|------|------|
| **ID** | TC-EXMP-001 |
| **对应 Spec** | scope-exempt-declare → SC-001 |
| **优先级** | P0 |
| **预置条件** | scope.paths=[A]、scope.exempt=[B]，A 与 B 均被改动 |
| **输入** | `check_scope_creep(change_dir, repo)` |
| **预期结果** | 退出判定仅由 A 决定；message 含「scope.exempt 申报段」+ B 路径 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 2.2 — 未命中 exempt 的越界照常 FAIL

| 字段 | 内容 |
|------|------|
| **ID** | TC-EXMP-002 |
| **对应 Spec** | scope-exempt-declare → SC-002 |
| **优先级** | P0 |
| **预置条件** | 同 2.1 再改 scope/exempt 之外的 C |
| **输入** | `check_scope_creep(change_dir, repo)` |
| **预期结果** | FAIL，C 在明细中，B 仍单列 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 2.3 — 缺 exempt 段行为不变

| 字段 | 内容 |
|------|------|
| **ID** | TC-EXMP-003 |
| **对应 Spec** | scope-exempt-declare → SC-003 |
| **优先级** | P0 |
| **预置条件** | 只声明 scope.paths 的 change + 越界文件；对照 HEAD 版本输出 |
| **输入** | `check_scope_creep(change_dir, repo)` |
| **预期结果** | 判定与 message 形态与改动前一致（无申报段、无新增告警） |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 2.4 — exempt 含 `..` 被清洗

| 字段 | 内容 |
|------|------|
| **ID** | TC-EXMP-004 |
| **对应 Spec** | scope-exempt-declare → SC-004 |
| **优先级** | P1 |
| **预置条件** | scope.exempt=[../escape, 合法路径]，工作区改 `../escape` 指向外的文件与合法路径文件 |
| **输入** | `check_scope_creep(change_dir, repo)` |
| **预期结果** | `..` 条目不豁免（改 `../escape` 文件若出现在 diff 中仍计越界），合法条目豁免 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

### 功能 3：baseline refresh（baseline-refresh）

#### 案例 3.1 — 前移成功 + 留痕

| 字段 | 内容 |
|------|------|
| **ID** | TC-BSRF-001 |
| **对应 Spec** | baseline-refresh → SC-001 |
| **优先级** | P0 |
| **预置条件** | 多 commit 链（baseline=old 为 HEAD 祖先）的活跃 change |
| **输入** | `baseline refresh <change>`（缺省 HEAD） |
| **预期结果** | base_git_sha=HEAD；traceability 含 refreshed_at/refreshed_from/refreshed_by；退出 0 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 3.2 — 回退拒绝

| 字段 | 内容 |
|------|------|
| **ID** | TC-BSRF-002 |
| **对应 Spec** | baseline-refresh → SC-002 |
| **优先级** | P0 |
| **预置条件** | --to 指向不含 old 的更早 commit |
| **输入** | `baseline refresh <change> --to <early>` |
| **预期结果** | 非 0 退出、输出含「前移」、baseline 不变 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 3.3 — 归档 change 拒绝

| 字段 | 内容 |
|------|------|
| **ID** | TC-BSRF-003 |
| **对应 Spec** | baseline-refresh → SC-003 |
| **优先级** | P0 |
| **预置条件** | change 移入 .fstdd/archive/ |
| **输入** | `baseline refresh <archived>` |
| **预期结果** | 非 0 退出、输出含「已归档」三要素文案 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

#### 案例 3.4 — dry-run 不写

| 字段 | 内容 |
|------|------|
| **ID** | TC-BSRF-004 |
| **对应 Spec** | baseline-refresh → SC-004 |
| **优先级** | P1 |
| **预置条件** | 活跃 change |
| **输入** | `baseline refresh <change> --dry-run` |
| **预期结果** | 退出 0、预览信息、base_git_sha 原值不变 |
| **当前状态** | ✅ 已覆盖（test_scope_baseline_multichange.py）|

## 三、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| porcelain 解码 | TC-PDEC-001/002 | 同左（真实 git 仓库） | — | 🟡 |
| scope.exempt | TC-EXMP-001..004 | 同左 | — | 🟡 |
| baseline refresh | TC-BSRF-001..004 | 同左 | — | 🟡 |
| 既有回归 | test_anti_drift_gates 27 + commands/ 全目录 + 审计表三件 | — | — | 🟡 |

## 四、回归风险矩阵

| 风险区域 | 本次改动 | 已有回归保护 | 风险等级 |
|----------|---------|-------------|---------|
| ci.py `_iter_changed_files` | porcelain -z 重写解析 | test_anti_drift_gates 27 用例（闸2 判据主体） | 🟡 中 |
| guard.py | 新增 _load_change_exempt（纯新增） | 无既有断言 → TC-EXMP 全组 | 🟢 低 |
| check_scope_creep | 减法（exempt 集合） | TC-EXMP-003 对照判据 | 🟡 中 |
| baseline.py | 新子命令 refresh | TC-BSRF 全组（commands/ 无 baseline 专测文件） | 🟢 低 |
| 审计表 | ci/guard 头部插入致行号位移 | 指纹 remap 先例（BUILD 期刷新） | 🟡 中 |

## 五、建议补充顺序

1. **第一优先**（BUILD 内必须全绿）：P0 全部 6 个 = TC-PDEC-001 / TC-EXMP-001 / TC-EXMP-002 / TC-EXMP-003 / TC-BSRF-001 / TC-BSRF-002 / TC-BSRF-003 + anti_drift_gates 27 回归
2. **第二优先**：P1 全部 4 个 = TC-PDEC-002 / TC-EXMP-004 / TC-BSRF-004
3. **第三优先**：无

## 六、证据记录

- BUILD 阶段每 TC 执行后在此追加：命令、退出码、stdout 关键行、执行时间。
- 环境注意：pytest summary 可能被环境守卫吞掉（以进度点 F 数为准）；Bash 超时须 ≥600s。
