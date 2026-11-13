# 反漂移编排层接入：Gate 存活强制消费 + 相位判据 brief 锚定 - 技术设计

> change_id: 2026-11-09-anti-drift-orchestration ｜ task_type: code ｜ Gate 1: confirmed (2026-11-09)

## Context

- 三道闸（v3.6.0）的检查逻辑全部在 `upstream/fstdd/cli/commands/ci.py`，入口 `cmd_check_drift`（:968），
  聚合段内联在 :989-1025；四态 `PASS/FAIL/WARN/SKIP`（:12），`--json` 已有（:1027-1043）。
- 4 个检查函数签名统一 `(change_dir: Path, project_root: Path) -> tuple[str, str]`：
  `check_claims`(:763)、`check_scope_creep`(:565)、`check_deliver_freeze`(:649)、`check_backlog_open`(:841)。
- `gate.py`：`cmd_gate`(:243)，子命令 approve(:247-268)/amend-audit；写路径 `_confirm_gate`(:72)；
  顺序校验 `_check_gate_order`(:33)；amend-audit 与 file_token 分支先 return(:248-265, :290-308)。
- `phase.py`：`cmd_phase`(:74)，advance 分支(:143)，gate 相位未 confirmed_at 拒绝(:160-170)。
- `status.py`：`cmd_status`(:8)，纯只读打印 60+ 行。
- 兼容约束：未声明 scope.paths 的老 change 闸2 出 WARN(:571-581)；非 deliver 相位闸3 整闸 SKIP；
  无 change 时 check-drift 报「找不到 change」退出 1。
- check-drift 单次实测 ~10s（含解释器启动 ~0.9s）；Gate 频率低（每相位一次）。
- 测试基建：`upstream/tests/commands/test_gate.py`（monkeypatch.chdir + argparse.Namespace 直调 + capsys）、
  `test_anti_drift_gates.py`（tmp_path + git init 造最小仓库，:39-53 `_make_change`）、conftest 有
  `temp_project` / `sample_change` fixtures；`test_status.py` / `test_phase.py` 同布局。

## Decisions

### 1. 进程内函数复用，而非 subprocess 调 CLI

**方案**：从 `cmd_check_drift` 抽出公共聚合函数
`run_drift_checks(change_dir: Path, project_root: Path) -> list[tuple[str, str]]`
（三闸聚合 + backlog 检查，返回 `(status, message)` 列表），`cmd_check_drift` 改为薄封装，
CLI 输出与退出码语义不变。gate.py / phase.py 直接 import 复用。

**为什么**：省 ~0.9s 解释器启动与 subprocess 解析开销；错误处理统一在函数层；
`check_*` 函数签名本就统一，聚合段是唯一需要抽取的部分，侵入面最小。

**备选方案及排除原因**：
- 备选 A：subprocess 调 `fstdd ci check-drift --json` 再解析 —— 每次多 ~0.9s 启动；
  stdout 解析脆弱；且 `--json` 输出结构与内部元组结构不完全对齐。
- 备选 B：gate/phase 各自内联一份聚合逻辑 —— 三处重复，后续改闸判据要同步三处，必然漂移。

### 2. 挂点：approve 主路径 + advance 的 gate 检查前

**方案**：`gate approve` 在 `_check_gate_order` 调用前插入聚合回显段；
`phase advance` 在 gate 相位检查（phase.py:157 前）插入同一段。

**为什么**：approve 主路径才是「Gate 即将通过」的时刻，自动检查的产出在该时刻回显最有意义；
amend-audit 与 file_token 分支先 return，天然不经过插入点，豁免语义零破坏（验收项显式覆盖）。

**备选方案及排除原因**：
- 备选 A：挂在 `_confirm_gate` 写路径之后 —— 检查结果在确认落盘后才显示，失去「通过前提示」意义。
- 备选 B：挂在 CLI 分发层（cmd_gate 入口）—— 会污染 amend-audit 豁免分支，破坏语义。

### 3. 默认强制回显不拦截 + `--strict-drift` 硬拦

**方案**：approve / advance 新增 `--strict-drift` 开关；默认仅回显（退出码语义不变）；
`--strict-drift` 时聚合并按 check-drift 既有约定判定（FAIL ⇒ 非零退出；strict 下 WARN 亦拦），
透传 `ci check-drift --strict` 的同一语义，不发明新规则。

**为什么**：`ci.py:571-581` 未声明 scope.paths 的老 change 闸2 出 WARN、非 deliver 相位闸3 整闸 SKIP；
默认硬拦会让存量 change 的 approve/advance 大面积失败，破坏向后兼容（Gate 1 已拍板）。

**备选方案及排除原因**：
- 备选 A：默认硬拦 —— 兼容性破坏，Gate 1 已排除。
- 备选 B：只做回显不提供 strict —— 闸产出永远无强制消费路径，gate-survival 只完成一半。

### 4. brief 双挂点同源实现

**方案**：新增共享渲染函数（放 `status.py`，gate.py import），`status --brief` 与新子命令
`gate brief` 均输出 ≤20 行：当前相位、活跃 Gate（`phase_constants.py:23-30`
`GATE_PHASES`/`GATE_PHASE_ORDER` 判 confirmed_at 缺失）、红线摘要、下一步动作提示。

**为什么**：编排层两种场景（轮询式 status 注入 / gate 交互就地取用）都需锚定；
双份维护是漂移源，同源实现一次消除。

**红线摘要定义**（全库无现成概念，本 change 新定义，四要素）：
1. scope.paths 声明条数（未声明显示「未声明（闸2 WARN 档）」）
2. backlog 未闭合条数（读 `.fstdd/backlog.md` 的 `- [ ]` 计数）
3. guard 状态（复用 status 既有 guard 输出的判定）
4. automated 计数（`run_drift_checks` 非 SKIP 项数 / 总项数）

**备选方案及排除原因**：
- 备选 A：只挂 status —— gate 交互场景要多打一次命令，编排层遗漏概率高。
- 备选 B：挂 gate 不挂 status —— 轮询场景无入口。

### 5. 无 change 分支静默跳过

**方案**：`run_drift_checks` 对「无活跃 change」返回空列表；调用方对空列表不输出检查段。

**为什么**：无 change 时 check-drift 报「找不到 change」退出 1（实测）；
approve/advance 在无 change 时本就有各自的错误路径，自动检查段不得改变或遮挡既有语义。

## Architecture

```
gate approve <change> --gate N            phase advance <change>
        │（主路径）                                │（advance 分支）
        ├──────────────┬───────────────────────────┘
        ▼              ▼
  run_drift_checks(change_dir, project_root)      [ci.py 新公共函数]
        ├─ check_claims(:763)          （闸1 断言证据）
        ├─ check_scope_creep(:565)     （闸2 范围锁）
        ├─ check_deliver_freeze(:649)  （闸3 收尾冻结）
        └─ check_backlog_open(:841)    （backlog 提示）
        → [(status, message), ...]
        │
        ├─ 回显：FAIL/WARN/SKIP 明细 + automated=N/M 计数（人读文本）
        └─ --strict-drift：按 FAIL(及 strict-WARN) ⇒ 非零退出

status --brief ─┐
                ├─ render_brief()  [status.py，≤20 行]
gate brief ─────┘    相位 ｜ 活跃 Gate ｜ 红线摘要×4 ｜ 下一步提示
```

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| 自动检查段拉长 approve/advance 输出，既有测试断言受扰 | 新段落带固定标题行（如「反漂移检查（自动）」）便于锚定断言；适配 test_gate/test_phase/test_status |
| `--strict-drift` 语义与 `ci check-drift --strict` 漂移 | 不新写判定逻辑，聚合并复用同一退出码约定；测试断言两命令同 change 同结果 |
| brief 行数随 change 复杂度膨胀超 20 行 | 行数是硬断言（TC-BRF-001）；四要素摘要固定行数布局，可变部分截断至单行 |
| run_drift_checks 抽取动到 cmd_check_drift 引入回归 | test_anti_drift_gates.py 24 用例全量回归是 P0 项；抽取为纯搬移，不改判据 |
| 自动检查在归档 change 上误执行 | approve/advance 写路径本就 require_active_change_dir 拒绝归档（phase.py:82-84）；TC-GDE-004 显式覆盖 amend-audit 豁免 |
