# Spec: ci-redgreen-scope-narrowing

> Change: 2026-12-02-check-tooling-accuracy | Auto-generated Human View

## Requirements

### Requirement: `(q) check_regression_red_green` 的检查对象从「baseline 以来全部改动的测试文件」
收窄到「本 change 声明 scope 内的测试文件」（再扣 `scope.exempt`）。


#### Scenario: SC-001

- **GIVEN** change 已声明 `scope.paths`（含 `upstream/tests/`），baseline 以来改动了本 scope 内 1 个测试文件与 scope 外 6 个测试文件
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (q) SHALL 只对本 scope 内的那 1 个测试文件要求红-绿证据声明
- **AND** SHALL NOT 把 scope 外的 6 个测试文件计入要求列表

#### Scenario: SC-002

- **GIVEN** change 的 proposal.yaml 中不存在 `scope:` 段（或 `scope.paths` 为空）
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (q) SHALL 走全量路径（与改动前行为完全一致）
- **AND** SHALL NOT 因缺少 scope 而返回 SKIP 或 FAIL（40+ 个老 change 会全部失效）

#### Scenario: SC-003

- **GIVEN** change 声明了 `scope.paths`，且 `scope.exempt` 中列了某个测试文件路径；baseline 以来该 exempt 路径下的测试文件也被改动
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 该 exempt 路径下的测试文件 SHALL NOT 进入 (q) 的要求列表
- **AND** exempt 的扣除 SHALL 与 (b) 范围锁使用同一实现（`_is_in_change_scope`）

### Requirement: scope 收窄不得削弱「改动了 scope 外文件」的检出 —— 该职责由 (b) 范围锁独立承担，
两条判据分工明确、不互相替代。


#### Scenario: SC-004

- **GIVEN** change 声明了 `scope.paths`（不含 `upstream/tests/other/`），但实际改动了 `upstream/tests/other/test_x.py`
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 检查项 (b) SHALL 返回 FAIL（指出 `test_x.py` 越界）
- **AND** 检查项 (q) SHALL 不把 `test_x.py` 计入要求列表（(q) 只管本 scope 内）
- **AND** 两者结论 SHALL 同时出现在输出中，SHALL NOT 因 (q) 不报而掩盖 (b) 的 FAIL

#### Scenario: SC-005

- **GIVEN** change 的 `scope.paths` 含 `..` 等非法模式（`_load_change_scope` 会剔除）
- **WHEN** 执行 `fstdd ci check-failures <change>`
- **THEN** 剔除非法模式后若仍有合法 pattern，(q) SHALL 按合法 pattern 过滤
- **AND** 若剔除后 pattern 列表为空，(q) SHALL 降级为全量路径（与 SC-002 同）
