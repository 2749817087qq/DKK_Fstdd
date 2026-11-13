# 闸2 收口：porcelain 路径解码 + scope.exempt 显式豁免 + baseline refresh

<!-- source_hash: 0d0226586ac768c5 -->
<!-- generated_at: 2026-11-12T19:55:03+00:00 -->
<!-- canonical: canonical/proposals/2026-11-13-scope-baseline-multichange.yaml -->

## Why

闸2 范围锁在本机「多 change 累积 / 不即时 commit」工作流下对非本 change 改动
恒 FAIL，且有一类是纯解析缺陷造成的误报。三个成分（2026-11-09/10/13 实测）：

① **porcelain 引号误报（解析缺陷）**。`_iter_changed_files`（ci.py:497-516）
用 `git status --porcelain` 补 untracked，按 `line[3:].strip()` 切路径；
core.quotepath 默认 on 时非 ASCII/空格路径被引号包裹 + 八进制转义
（`".fstdd/specs/brief \351\224\232..."`），引号与转义原样进路径
⇒ 豁免前缀匹配失效（`.fstdd/changes/…` 产物被判越界）。

② **缺「显式不属我」的豁免通道**。工作区累积的早前 change 改动
（reits SKILL.md 等）与本 change 交付产物（归档目录、knowledge-graph、
canon-index）全部落入闸2 FAIL 集合；其中一部分确实不属本 change，
但除了把它们塞进 scope.paths（语义错误：等于宣称「我改的」）之外
没有任何正当地道。

③ **baseline 语义 vs commit 治标**。闸2 比对 `git diff <baseline_sha>`
（baseline..工作区），baseline 是 change 起点快照 ⇒ **commit 已入库的
他人改动永远留在 diff 里**（实测：reits SKILL.md 于 5bb5483 commit 后
闸2 仍报蔓延）。没有把 baseline 前移到「已知干净点」的工具，
每个新 change 都要背着全部历史包袱跑闸2。


## What Changes

- ci.py `_iter_changed_files`：git status 改用
`git -c core.quotepath=off status --porcelain=v1 -z --untracked-files=all`
并按 NUL 切分（-z 形态无引号无转义，免解析歧义）；`git diff --name-status`
同样补 `-c core.quotepath=off`（diff 输出对重命名/含空格路径也有引号形态）。

- proposal 新增 `scope.exempt:` 段（路径 pattern 列表，复用 _sanitize_scope_patterns
清洗 + guard._is_in_change_scope 匹配语义）：闸2 对命中 exempt 的越界文件
不计入 FAIL，改在回显中单列「scope.exempt 申报段（N 项，非本 change 改动）」；
`guard` 新增 `_load_change_exempt(change_dir)`（读法对齐 _load_change_scope，
缺段返回空表）；check_scope_creep 的 FAIL/WARN 判定不变（exempt 只是减法）。

- 新增 `fstdd baseline refresh <change> [--to <sha>]`：把 change 的
baseline.base_git_sha 前移到指定 commit（缺省当前 HEAD），写 traceability
（refreshed_at / refreshed_from / actor），拒绝把 baseline 移到早于原值的位置
（只许前移）；归档 change 拒绝（走 require_active_change_dir）。
用途：DELIVER 收口 commit 后，下一个 change 立项前刷新，消历史包袱。

- upstream/tests/：porcelain -z 解码用例（中文+空格路径正反例）、
exempt 判定用例（命中/未命中/缺段/`..` 拒绝）、baseline refresh 用例
（前移成功/回退拒绝/归档拒绝/traceability 字段）。


## Capabilities

### New Capabilities

- **scope.exempt 显式豁免**：proposal 可申报「会出现在 diff 里但不属本 change」的路径；闸2 单列回显不计 FAIL
- **baseline refresh**：fstdd baseline refresh 把 baseline 前移到指定 commit（只许前移、留痕、归档拒绝）

### Modified Capabilities

- **ci check-drift 路径解析**：porcelain 改 -z + quotepath=off，中文/空格路径不再引号误报

## Success Criteria

- [ ] 含中文/空格路径的 untracked 文件在闸2 输出中显示为解码后的真实路径（无引号无 \351 转义），且 .fstdd/changes|archive/ 前缀产物正确命中豁免不再计入 FAIL
- [ ] proposal 声明 scope.exempt 后，命中文件从 FAIL 集合移除并在回显中单列申报段；未声明 exempt 的 change 行为逐字不变
- [ ] baseline refresh 前移成功且 traceability 留痕；尝试回退（早于原值）被拒绝退出非 0；归档 change 上被拒绝
- [ ] 既有 anti_drift_gates / repo_home / except_audit / guard_silent_except 测试全量回归通过（含审计表行号按指纹 remap）
