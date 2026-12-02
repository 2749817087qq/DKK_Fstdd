# Spec: spike-channel

> Change: 2026-12-01-spike-channel | Auto-generated Human View

## Requirements

### Requirement: `fstdd new --spike <name>`：创建隔离的一次性验证目录，不铺模板、不建 canonical、不写 phases

#### Scenario: SC-001

- **GIVEN** 工作区无同名 spike 目录
- **WHEN** 执行 fstdd new demo --spike
- **THEN** SHALL 创建 .fstdd/changes/_spikes/<YYYY-MM-DD>-demo/，其中 .fstdd.yaml SHALL 含 status=spike、spike=true、created_at（ISO8601 带时区）、ttl_days=3
- **AND** SHALL NOT 创建 canonical/ 目录、SHALL NOT 复制 design.md / test-plan.md
- **AND** SHALL 创建 SPIKE.md（问题 / 试了什么 / 结论与处置 三段骨架）
- **AND** SHALL 创建 _spikes/.gitignore（内容 `*` + `!.gitignore`），使 spike 产物不进入 git 版本史

#### Scenario: SC-002

- **GIVEN** `.fstdd/changes/_spikes/<YYYY-MM-DD>-demo/` 已存在
- **WHEN** 再次执行 fstdd new demo --spike
- **THEN** SHALL 报「spike 目录已存在」并非零退出，SHALL NOT 覆盖既有 spike

### Requirement: spike 目录对既有 change 解析器不可见：`find_change_dir` / `status` 不得把 spike 当成交付 change

#### Scenario: SC-001

- **GIVEN** `.fstdd/changes/_spikes/2026-12-01-demo/.fstdd.yaml` 存在
- **WHEN** 执行 fstdd status（不带 change 名）或 find_change_dir('2026-12-01-demo')
- **THEN** SHALL NOT 把该 spike 解析为当前 change；`find_change_dir` 对 spike 名 SHALL 返回 None
- **AND** `find_spike_dir('demo')` / `find_spike_dir('2026-12-01-demo')` SHALL 返回该 spike 目录（专用入口）

### Requirement: spike 不走门：phase / gate / baseline / state / work / archive / canon 对 spike 一律拒绝并给出可操作文案

#### Scenario: SC-001

- **GIVEN** spike 目录 `.fstdd/changes/_spikes/2026-12-01-demo/` 存在
- **WHEN** 执行 fstdd phase advance 2026-12-01-demo spec
- **THEN** SHALL 非零退出，SHALL 打印文案含三要素：①「是 spike」②spike 实际路径 ③出口指引「保留产物请起正式 change 重走关卡」；SHALL NOT 修改该 spike 的任何文件
- **AND** `gate approve` / `baseline set` / `state` / `work` 对 spike SHALL 走同一拒绝分支（经 require_active_change_dir 单点）
- **AND** `archive` / `canon generate` / `canon verify` 对 spike SHALL 打印同一文案（经 find_spike_dir 追加提示），SHALL NOT 仅报「找不到 change」

### Requirement: `--spike` 与 `--isolate` 互斥

#### Scenario: SC-001

- **GIVEN** 用户同时指定 --spike 与 --isolate worktree（或 branch）
- **WHEN** 执行 fstdd new demo --spike --isolate worktree
- **THEN** SHALL 非零退出并说明互斥原因；SHALL NOT 创建 worktree、分支或任何 spike 目录

### Requirement: TTL 存活检查：`ci check-spikes` 独立可查，`ci check-drift` 聚合展示

#### Scenario: SC-001

- **GIVEN** `.fstdd/changes/_spikes/2026-11-28-old/` 存在且 created_at 距今 3 天以上，工作区无任何在办 change
- **WHEN** 执行 fstdd ci check-spikes
- **THEN** SHALL 输出 WARN 并逐条列出 `名字（存活 X 天）`，退出码 SHALL 为 0（默认仅回显不拦截）
- **AND** `--strict` 时 SHALL 非零退出（WARN ⇒ FAIL 语义）
- **AND** `--ttl-days N` 优先于 config.d/project.yaml 的 spike.ttl_days，后者优先于默认 3
- **AND** 无 spike 目录 SHALL 返回 PASS「无存活 spike」

#### Scenario: SC-002

- **GIVEN** 存在超期 spike，且工作区存在可解析的在办 change
- **WHEN** 执行 fstdd ci check-drift <change>
- **THEN** 报告 SHALL 追加「闸4 spike 存活」条目并含同一 WARN 明细；该条目 SHALL 与 `ci check-spikes` 同源（同一函数，不重复实现）

### Requirement: 非 spike 路径行为零变更

#### Scenario: SC-001

- **GIVEN** 既有正式 change（无 spike 字段）
- **WHEN** 执行 phase advance / gate approve / archive / canon generate / ci check-failures
- **THEN** 输出与退出码 SHALL 与本 change 前逐字一致；新增的 spike 分支 SHALL NOT 被触发
