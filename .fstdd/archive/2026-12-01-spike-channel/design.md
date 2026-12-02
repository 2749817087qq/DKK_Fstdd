# spike 通道：合法的一次性验证出口 - 技术设计

> change: `2026-12-01-spike-channel`
> 对应 proposal: `canonical/proposals/2026-12-01-spike-channel.yaml`
> 性质：流程改造（D哥 已确认 proposal 内容；TTL 取值见决策 5）

## Context

FSTDD 四阶段三确认门的刚性是设计目标，但副作用是「验证一个想法」也被流程成本主导。
实测证据：本仓多次出现临时脚本（`tmp-refresh-audit2.py` 等）作为黑市出口，说明
「快进快出的一次性验证」是真实需求而非纪律问题。superpowers 的 spike 规则给出
四条锁死边界：不写/最少测试、跳过计划与审查、始终标注一次性、**保留产出 = 新需求重走关卡**。

技术现状（决定实现落点）：

| 事实 | 位置 | 对设计的影响 |
|---|---|---|
| `find_change_dir` 只在 `.fstdd/changes/` **一层** `iterdir` 且要求 `.fstdd.yaml` | `cli/finder.py:49-66` | 下挂 `_spikes/` 子目录**天然不可解析**，读路径零改动 |
| `changes/` 下已有 `_batch` 这类 `_` 前缀非 change 容器 | `.fstdd/changes/_batch/` | `_spikes` 与之并列，语义与清理口径统一 |
| `require_active_change_dir` 是「什么算可写」的**唯一定义点**（EXP-2026-0020） | `cli/finder.py:74` | spike 拒绝分支加在这里 ⇒ gate/phase/baseline/state/work 全覆盖 |
| `archive.py` / `canon.py` 走 `find_change_dir` 而非 require_* | `archive.py:16`、`canon.py:31` | 两处需单独加 spike 提示，否则只报「找不到 change」 |
| `cmd_check_drift` **硬依赖** change 目录（解析不到即 exit 1） | `ci.py:1096-1111` | spike 存活检查不能只挂在 check-drift 上，须有独立入口（见决策 5） |

## Decisions

### 1. 落点：`.fstdd/changes/_spikes/<YYYY-MM-DD>-<name>/`

**方案**：spike 目录挂在 `changes/_spikes/` 下，与正式 change 同树不同层。

**为什么**：`find_change_dir` 只扫 `changes/` 一层且要求 `.fstdd.yaml`，`_spikes/`
自身无该文件 ⇒ 整个子树对既有解析器不可见。**读路径零改动**就把隔离做到了，
不需要在每个读入口加 `if spike: skip`。

**备选方案及排除原因**：
- 备选 A `.fstdd/spikes/`（顶层新目录）：也隔离，但 `changes/_batch` 已确立
  「`_` 前缀 = 非 change 容器」惯例，另起顶层目录会分裂清理/备份口径。
- 备选 B 正式 `changes/` + `spike: true` 标记：`status`、`ci`、`find_change_dir`
  全都会看到它 ⇒ 每个读入口都要加判断，一处漏判就把 spike 当成交付物。

### 2. 拒绝语义单点：`require_active_change_dir` 加 spike 分支

**方案**：新增 `finder.find_spike_dir()` + `SPIKE_REJECT_TEMPLATE`；
`require_active_change_dir` 在「找不到」之前先试 spike 解析，命中即打印专用文案并 exit 1。
`archive.py`、`canon.py` 各自在「找不到」前调用同一 helper。

**为什么**：`require_active_change_dir` 的 docstring 已明确「这是唯一的『什么算可写』
定义点 —— 不要在命令模块里各写一遍」。spike 拒绝属于同一语义面（不可写、不可流转），
加在这里一次覆盖 gate/phase/baseline/state/work 五条命令。

**文案**（三要素：是什么 / 为什么不 / 怎么办）：
`  {name} 是 spike（{path}）：spike 不走门（无 phase/gate/archive 语义）；保留产物请起正式 change 重走关卡`

**备选方案及排除原因**：
- 在 gate/phase/archive 各自 `if spike` 判断：五处重复，且新增命令会漏。
- 让 spike 也能被 `find_change_dir` 解析、由各命令自行判断：等于把隔离责任
  推给每个调用点，与备选 B 同病。

### 3. spike 状态文件：最小化 `.fstdd.yaml`，不铺模板、不建 canonical

**方案**：`.fstdd.yaml` 只写
`{version, change_id, status: "spike", spike: true, created_at, ttl_days}`；
**不写 `phases`**（无相位可言）；不复制 `design.md`/`test-plan.md`；不 scaffold canonical；
改生成单文件 `SPIKE.md`（三行骨架：问题 / 试了什么 / 结论与处置）。

**为什么**：`phases` 一旦存在，`phase advance`、`ci check-failures` 等按相位分支的
逻辑就会把 spike 当成「停在 understand 的落后 change」，制造假信号。少写字段比
多写判断可靠。`SPIKE.md` 是唯一产出物，用来把「学到了什么」带回对话（superpowers 原文要求）。

**备选方案及排除原因**：
- 复制完整模板：spike 的定义就是「跳过计划」，铺模板会诱导人写计划，等于取消 spike。
- 复用正式 change 骨架再删字段：删漏一个字段就留隐患，且 canon init 会建
  `canonical/proposals/` ⇒ 违反「产物不入 canon」。

### 4. `--spike` 与 `--isolate` 互斥

**方案**：`fstdd new --spike ... --isolate worktree|branch` ⇒ 报错退出，不创建任何东西。

**为什么**：worktree 形态会把骨架建到**另一个工作树**里，spike 落点就不再唯一，
而 TTL 扫描（决策 5）只扫主仓 `_spikes/` ⇒ 建在 worktree 里的 spike 会永久隐身。
spike 的生命周期本来就是小时级，隔离收益为零、失效风险非零。

### 5. TTL 检查：独立子命令 `ci check-spikes` + check-drift 聚合

**方案**：
- `fstdd ci check-spikes [--ttl-days N] [--strict] [--json]`：扫
  `.fstdd/changes/_spikes/*/`，按 `.fstdd.yaml` 的 `created_at` 算存活天数，
  `> ttl_days` ⇒ WARN（`--strict` 时 FAIL），逐条列出 `名字（存活 X 天）`。
- TTL 取值优先级：`--ttl-days` > `.fstdd/config.d/project.yaml` 的 `spike.ttl_days` > **默认 3**。
- `cmd_check_drift` 在**解析到 change 之后**追加一个「闸4 spike 存活」条目
  （复用同一函数，不重复实现）。

**为什么**：`cmd_check_drift` 解析不到 change 就 exit 1（`ci.py:1107-1110`），
若把存活检查只挂在它上面，**「有 spike 但没有在办 change」这个最常见场景反而检查不到**。
独立子命令保证任何时刻可查，drift 聚合保证「跑门禁时顺带看见」。

**⚠️ 与 proposal 成功判据的偏离**：proposal 写的是「ci check-drift 对 >N 天存活 spike
输出 WARN」。本设计**保留**该行为（drift 聚合时输出），但**不唯一依赖**它 ——
否则无 change 时检查失效。此为补强，不缩小范围。

**备选方案及排除原因**：
- 只挂 check-drift：无 change 时失效（见上）。
- 挂 `ci check-failures`：同样硬依赖 change 目录，同病。
- 后台定时任务自动清理：**明确不做** —— 自动删除会误删「正准备转正」的 spike，
  且删除属破坏性操作，须人裁（proposal non_goals 已锁）。

### 6. `_spikes/.gitignore` 忽略内容

**方案**：创建 `_spikes/.gitignore`，内容 `*` + `!.gitignore`。

**为什么**：spike 定义是「不留产出」。不忽略的话每次 `git status` 都是脏的，
会持续诱导人提交 spike 代码 —— 一旦提交，「保留产出 = 新需求重走关卡」的规则
就在版本历史里被架空了。忽略是**机制化**保证，比纪律可靠。

**副作用与接受理由**：想保留 spike 代码必须手工复制进正式 change —— 这正是规则要的摩擦。

## Architecture

```
fstdd new --spike demo
        │
        ├─ 校验：--isolate 互斥 ⇒ 报错退出
        ├─ 落点：.fstdd/changes/_spikes/2026-12-01-demo/
        │     ├─ .fstdd.yaml     {status: spike, spike: true, created_at, ttl_days}
        │     └─ SPIKE.md        （问题 / 试了什么 / 结论与处置）
        └─ 不建 canonical/、不铺 design.md/test-plan.md

读路径（零改动）
  find_change_dir ──► 只扫 changes/ 一层 ⇒ _spikes/ 子树不可见 ✅

写路径（新增单点）
  gate / phase / baseline / state / work
        └─► require_active_change_dir
                ├─ changes/<name>      ⇒ 放行
                ├─ archive/<name>      ⇒ 已归档拒绝（既有）
                └─ changes/_spikes/<n> ⇒ spike 拒绝（新增，先于「找不到」）
  archive.py / canon.py ──► find_change_dir 未命中时追加 find_spike_dir 提示

门禁
  ci check-spikes ──► 扫 _spikes/*/，存活 > ttl_days ⇒ WARN（--strict ⇒ FAIL）
  ci check-drift  ──► 解析到 change 后追加「闸4 spike 存活」同源条目
```

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| spike 被滥用为跳过 TDD/门禁的常态通道 | 三条硬边界（不可 phase/gate/archive、不入 canon）+ TTL WARN + gitignore 不落版本史；「保留=重走关卡」写进拒绝文案 |
| TTL 默认 3 天对小团队偏紧 | 默认值可被 `spike.ttl_days` 覆盖；且只 WARN 不阻断（`--strict` 才 FAIL） |
| `_spikes` 目录被误当正式 change 容器（如未来有人扫 `changes/*`） | `_` 前缀 + 无 `.fstdd.yaml` 双重特征；本 change 的测试用例锁住「`_spikes` 不被 find_change_dir 解析」 |
| spike 清理需删文件，撞 `SAFE_DELETE_BULK_GUARD` | 本 change **不做自动清理**（non_goals），只 WARN 提示人工处置；人工走既有 mv 出仓惯例 |
| 老 change 行为变更 | 非 spike 路径逐字不变；测试含「正式 change 全流程回归」用例 |
