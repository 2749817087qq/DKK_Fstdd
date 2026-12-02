# spike 通道：合法的一次性验证出口（不走全流程、不保留产出）

<!-- source_hash: d425eed2ed4db46d -->
<!-- generated_at: 2026-12-02T04:48:58+00:00 -->
<!-- canonical: canonical/proposals/2026-12-01-spike-channel.yaml -->

## Why

FSTDD 流程刚性：任何验证性构建都必须走 UNDERSTAND→SPEC→BUILD→DELIVER
四阶段三确认门，没有「快速一次性验证、不留产出、不污染流程」的合法出口。
实际后果：① 验证一个想法的成本被流程成本主导（一个 spike 的价值判断要
走完 Gate 1/2/3）；② 流程外验证（临时脚本、跳步）成了违规行为但需求真实
存在——本仓实测多次临时脚本（tmp-refresh-audit2.py 等）正是 spike 需求
无合法通道的黑市出口（backlog 2026-10-31「修复层级」项同根源）。
superpowers 的 spike 规则：不写/最少测试、跳过计划实现审查流程、始终标注
一次性、**保留其产出 = 新需求，须重新走关卡**——四条规则把「快」和「不算
交付」同时锁死，正是 FSTDD 缺的形态。


## What Changes

- fstdd new 新增 --spike 标志：生成的 change 直接落 .fstdd/changes/_spikes/<date>-<name>/（与正式 change 隔离），.fstdd.yaml 标记 spike: true，跳过 phase/gate 流转（gate/phase 子命令对 spike change 拒绝服务并提示「spike 不走门」）
- spike 收束规则机制化：① spike 目录产物不入 canon（canonical 生成器对 _spikes/ 路径拒绝）② archive/rollback 对 spike 拒绝（无交付语义）③ 新增清理提示：ci check-drift 对存活 >N 天的 spike 输出 WARN「须处置：丢弃或转正式 change 重走关卡」④ 保留 spike 产物 = 起新正式 change（spike 目录不迁移、不合并）

## Capabilities

### New Capabilities

- **spike-channel**：合法的一次性验证出口：快进快出、产物隔离、不污染正式流程

### Modified Capabilities

- ****：

## Success Criteria

- [ ] fstdd new --spike 创建的目录落 _spikes/ 且 .fstdd.yaml 含 spike: true
- [ ] gate/phase/archive 子命令对 spike change 拒绝并给出明确提示
- [ ] canon generate 对 _spikes/ 路径拒绝
- [ ] ci check-drift 对 >N 天存活 spike 输出 WARN
- [ ] 全量门禁零新增 FAIL（非 spike 行为零变更）
