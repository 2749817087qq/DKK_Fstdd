# 闸2 收口：porcelain 路径解码 + scope.exempt 显式豁免 + baseline refresh - 技术设计

> change_id: 2026-11-13-scope-baseline-multichange ｜ task_type: code ｜ Gate 1: confirmed (2026-11-13)

## Context

- `_iter_changed_files`（ci.py:453）：`git diff --name-status <sha>`（baseline..工作区）+
  `git status --porcelain --untracked-files=all` 补 untracked；解析为 `line[3:].strip()`
  ⇒ core.quotepath=on 下非 ASCII/空格路径带引号与 `\351` 八进制转义。
- `check_scope_creep`（ci.py:565）：越界 = diff 文件 − scope.paths 命中 − SCOPE_EXEMPT_PREFIXES；
  未声明 scope ⇒ WARN 档。
- `guard.py`：`_load_change_scope`(:1372)（读 canonical proposal 的 `scope.paths`，缺段返回 None）、
  `_is_in_change_scope`(:1399)（词法前缀 + fnmatch 匹配）；`_sanitize_scope_patterns`（ci.py:527）
  拒绝 `..`。
- `baseline.py`：`cmd_baseline` 子命令 `establish/show/check`（__init__.py:500-512 注册）；
  写路径走 require_active_change_dir（3.3.7 契约：含写操作必须处理 dry_run）。
- 实测形态（2026-11-09/13）：reits 已 commit（5bb5483）后闸2 仍报 18 文件蔓延；
  中文 capability 目录在 porcelain 输出中为引号八进制串。

## Decisions

### 1. porcelain 改 `-z` + 全局 `core.quotepath=off`

**方案**：`git -c core.quotepath=off status --porcelain=v1 -z --untracked-files=all`
按 NUL 切分（-z 形态不转义不加引号）；`git diff --name-status` 同补
`-c core.quotepath=off`。路径解析从「行切」改「NUL 切」。

**为什么**：`-z` 是 git 机器解析的唯一无歧义形态（引号/转义/换行全部免疫）；
quotepath=off 对 diff 侧的重命名含非 ASCII 路径同样必要。两处同改避免半修。

**备选方案及排除原因**：
- 备选 A：仅对输出做去引号 + `\ooo` unicode_escape 解码 —— 要自己实现 git 的转义规则，
  转义边界（反斜杠本身）易错；且 `core.quotepath=off` 一行配置即可免除整类问题。
- 备选 B：只改 status 不改 diff —— 半修，重命名中文路径仍误报。

### 2. scope.exempt：proposal 显式申报段（减法豁免）

**方案**：proposal 的 `scope` 段新增可选 `exempt:` 列表；`guard.py` 新增
`_load_change_exempt(change_dir)`（读法对齐 `_load_change_scope`，缺段返回 **空表**——
与 scope 的 None（未声明 → WARN 档）语义区分：exempt 缺失不是异常状态，无需告警）。
`check_scope_creep` 中越界集合先减去 exempt 命中项，剩余才判 FAIL/WARN；
命中项并入 message 尾部单列（「另 N 项命中 scope.exempt 申报段（不计 FAIL）: …」）。

**为什么**：对齐闸3 `ALLOW_LATE_CHANGE` 的「显式申报 + 留痕」先例——exempt 项在
回显与审计中可见，不是静默放水；「确实不属本 change」的文件终于有正当地道，
不必伪造 scope.paths。判定是减法：FAIL/WARN 阈值与 scope.paths 语义零改动。

**备选方案及排除原因**：
- 备选 A：把累积文件塞进 scope.paths —— 语义错误（等于宣称「我改的」），且闸3 冻结会跟着误判。
- 备选 B：闸2 自动归属（扫其它 change 的 scope 反推）—— 无 scope 的旧 change 无法归属，
  引入猜测性判定，违反「判据不含猜测」红线。

### 3. baseline refresh：只许前移的显式工具

**方案**：`baseline.py` 子命令加 `refresh`：`fstdd baseline refresh <change> [--to <sha>]`
（缺省 HEAD）。校验链：change 活跃（require_active_change_dir）→ 新 sha 存在 →
**前移校验** `git merge-base --is-ancestor <old> <new>`（old 必须是 new 的祖先，
否则 exit 1「只许前移」）→ 写回 `baseline.base_git_sha` + traceability
（`refreshed_at` / `refreshed_from` / `refreshed_by`）→ `dry_run_preview` 接入
（3.3.7 契约：写操作必须处理 dry_run）。

**为什么**：治本工具——DELIVER 收口 commit 后刷新，下个 change 立项即干净。
「只许前移」防误操作把 baseline 拉回更早点（那会让闸2 报得更少而非更多，
同样是漂移）。归档 change 由 require_active_change_dir 统一拒绝。

**备选方案及排除原因**：
- 备选 A：归档时自动 commit + 自动前移 —— commit 政策由 D哥 把控（Gate 1 non_goals 已排除）。
- 备选 B：允许任意重设 —— 回退会让闸2 报更少，属静默放水，拒绝。

### 4. exempt 的清洗与匹配复用既有入口

**方案**：`_load_change_exempt` 读完列表后经 `_sanitize_scope_patterns` 清洗（`..` 拒绝），
匹配复用 `_is_in_change_scope` 同一函数。

**为什么**：EXP-2026-0027（路径穿越）教训——新读入口必须走同一清洗/匹配事实源，
不允许各写一遍。

## Architecture

```
check_scope_creep(change_dir, project_root)          [ci.py:565]
  ├─ _load_change_scope  → scope.paths（未声明 ⇒ WARN 档，语义不变）
  ├─ _load_change_exempt → scope.exempt（缺段 ⇒ 空表，无告警）   [guard.py 新增]
  ├─ _iter_changed_files                                            [引号修复]
  │    ├─ git -c core.quotepath=off diff --name-status <sha>
  │    └─ git -c core.quotepath=off status --porcelain=v1 -z --untracked-files=all
  │         （NUL 切分，免疫引号/转义）
  ├─ 越界 = diff 文件 − scope 命中 − SCOPE_EXEMPT_PREFIXES − exempt 命中
  ├─ 回显：FAIL/WARN 明细 + 「另 N 项命中 scope.exempt 申报段」单列
  └─ 判定阈值与既有语义完全一致（exempt 只做减法）

fstdd baseline refresh <change> [--to <sha>]         [baseline.py 新子命令]
  require_active_change_dir → 前移校验(merge-base --is-ancestor)
  → dry_run_preview → 写回 base_git_sha + traceability{refreshed_at/from/by}
```

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| exempt 被滥用为「万能放水」 | 申报段在回显强制单列留痕；justification 语义靠 Gate 评审把关（proposal 层面） |
| `-z` 切分改动破坏既有 status 解析调用方 | 解析逻辑局部于 `_iter_changed_files`，无外部消费；regression 覆盖 anti_drift_gates 24 用例 |
| baseline refresh 误用在办 change 中期（前移后闸2 报更少） | 只许前移 + refreshed_from 留痕；前移属于显式人工动作，Gate 评审可见 |
| 审计表行号漂移（改 ci.py/guard.py 头部插入） | 沿用指纹 remap 先例，BUILD 期刷新活表 |
| dry-run 契约扫描对 refresh 新写点 | dry_run_preview 接入 + 契约测试自带双向自检（3.3.7 先例） |
