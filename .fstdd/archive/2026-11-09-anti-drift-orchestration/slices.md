# anti-drift-orchestration 切片执行计划

## Dependency Graph Summary

```
S1 run_drift_checks 抽取（ci.py 公共函数）
        ├──→ S2 gate approve 自动段（gate.py）
        ├──→ S3 phase advance 自动段（phase.py）
        └──→ S4 brief 双挂点（status.py + gate.py）
```

**并行化说明**：
- 并行组 1：S1（零依赖，基础设施先行）
- 并行组 2：S2 / S3 / S4（均只依赖 S1；分属不同文件，理论可并行，本执行为单实现者串行 S2→S3→S4）

## Slice Execution Plan

| # | 优先级 | 风险 | 预估工时 | 并行组 | TC 覆盖 | 实现目标 | 依赖 |
|---|--------|------|---------|--------|---------|---------|------|
| 1 | P0 | 🟢 Low | S | 组1 | 回归：test_anti_drift_gates 24 用例全绿 + 新增 run_drift_checks 直调一致性测试 | ci.py 抽公共函数 `run_drift_checks(change_dir, project_root)`，`cmd_check_drift` 薄封装 | 无 |
| 2 | P0 | 🟡 Med | M | 组2 | TC-GDE-001..005 | gate.py：approve 主路径自动段 + `--strict-drift`；无 change 静默跳过；amend-audit 不涉及 | 1 |
| 3 | P0 | 🟢 Low | M | 组2 | TC-PDE-001..004 | phase.py：advance 自动段 + `--strict-drift`；既有拒绝语义不变 | 1 |
| 4 | P1 | 🟢 Low | M | 组2 | TC-BRF-001..005 | status.py `render_brief()` + `--brief`；gate.py `brief` 子命令（同源） | 1 |

## Rationale

### Slice 1: run_drift_checks 抽取（P0，先行）
- **依赖关系**：S2/S3/S4 全部消费该函数，必须最先落位；纯搬移不改判据。
- **风险分析**：经验库加载按已知坑跳过（experience list 会重写被跟踪的 .experience-index.yaml，而该文件有 BUILD 前预存改动，git checkout 回退会抹掉 D哥 的预存内容——不可接受）。会话内活体经验（中文编码、导入根、stat 缓存）已在 design.md 风险表固化。复杂度：单文件搬移、判据不动，低风险。
- **工作量估算**：S——聚合段(:989-1025)整体搬移，cmd_check_drift 改薄封装。

### Slice 2: gate approve 自动段（P0）
- **依赖关系**：依赖 S1 的函数与回显格式。
- **风险分析**：SC 5 个 + 跨模块（gate.py/ci.py）+1、Scenario>5 推迟一项 +1 = 中风险 🟡；豁免分支（amend-audit/file_token 先 return）是 Gate 1 关注点，TC-GDE-004 显式守卫。
- **工作量估算**：M——5 个 TC，2 文件（gate.py + 新测试文件）。

### Slice 3: phase advance 自动段（P0）
- **依赖关系**：与 S2 同构，共享回显函数。
- **风险分析**：SC 4 个、单模块 + 复用 S2 回显 = 低风险 🟢；既有拒绝语义（:160-170/:174-193）由 TC-PDE-004 守卫。
- **工作量估算**：M——4 个 TC，2 文件。

### Slice 4: brief 双挂点（P1）
- **依赖关系**：依赖 S1（automated 计数）。
- **风险分析**：SC 5 个但纯新增只读命令，不动既有输出 = 低风险 🟢；红线摘要是新定义概念（SC-004/005 置信度 medium，D哥 Gate 2 已确认口径）。
- **工作量估算**：M——5 个 TC，3 文件（status.py/gate.py/新测试）。
