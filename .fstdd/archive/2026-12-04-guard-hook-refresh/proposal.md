# 修复 Guard hook 假升级：幂等 upsert 化 + 升版显式重配 + 安装源单一化

<!-- source_hash: b0a1825ea7527ba6 -->
<!-- generated_at: 2026-12-03T18:36:34+00:00 -->
<!-- canonical: canonical/proposals/2026-12-04-guard-hook-refresh.yaml -->

## Why

现版 CLI 重装后 hook 依旧指向旧版：guard.py:1143-1149 的幂等判定只查子串
`"guard check"` 是否存在，旧裸命令 `stdd guard check` 天然命中 ⇒ 新绝对路径
命令永不写入；安装器 install_workbuddy_skills.py:99 用 sys.executable 动态求值后
烘焙进 SKILL.md 快照，但升级流程不重配 hook，导致版本戳 3.6.2 而 hook 实执
3.4.0 期的旧逻辑（反漂移闸/安全策略失效，静默错判）。
实测：`.claude/settings.local.json:62` 存量裸命令，mtime 早于 3.6.2 安装；
两源 skill 解释器分叉（envs/default vs envs/fstdd）。


## What Changes

- 把 _write_guard_settings 的「子串存在即跳过」改为按 matcher 的 upsert：
命中 Edit|Write PreToolUse guard 项时，若 command 不等于当前 _guard_cmd 则替换；
兼容旧裸 `stdd guard check` 与裸 python 前缀的迁移。

- upgrade.py 升版流程显式调用 guard 重配（带 --force 语义），不再依赖 init 的幂等跳过。

- 安装器尊重 FSTDD_PY 显式解释器并写入两源 SKILL.md；补文档说明「重装后须验证 hook
command 指向当前 venv + bin/fstdd」，防止两源解释器分叉造成假升级。


## Capabilities

### New Capabilities


### Modified Capabilities

- **guard-hook-input-robustness**：既有 Guard hook 注册能力增强：从「存在即跳过」升级为「值不一致即刷新」，
覆盖历史裸命令迁移场景（stdd → fstdd、裸 python → 绝对路径）。

- **install-source-single**：既有安装源单一化能力增强：显式 FSTDD_PY 覆盖 sys.executable，两源
（~/.workbuddy-ai/skills 与 ~/.workbuddy/skills）写一致解释器；升版流程显式重配 hook。


## Constraints

- 不删活跃 skill 目录 or 影子备份（~/.workbuddy/ 是程序自有目录，按约定不清理）
- hook 配置仍写 .claude/ + .codebuddy/ 两处，行为不变；只改幂等语义
- FSTDD_PY 未设时回落 sys.executable，保持既有调用方兼容
- 旧裸 `stdd guard check` 必须能被迁移，不能只认新格式
- 全程只读审计已结束；本 change 的 BUILD 才可写 guard.py / upgrade.py / 安装器

## Stakeholders

- FSTDD 用户（假升级会导致安全策略静默失效）
- FSTDD CLI owner（guard/upgrade/install 维护方）
- D哥（本机两源安装与存量 hook 清理执行方）

## Risk Areas

- capability: guard-hook-input-robustness — upsert 误伤用户自定义的同 matcher hook 项（缓解：只替换 command 含 'guard check' 且 matcher=Edit|Write 的项，其余原样保留；写前读后比对）
- capability: install-source-single — FSTDD_PY 指向不存在解释器导致两源写坏（缓解：写入前校验解释器可执行；失败即报错退出，不静默回落）

## NonGoals

- 不自动改动用户 ~/.workbuddy/ 市场插件目录（程序自有，会自行重建）
- 不清理影子备份 _fstdd-shadow-backup/（已移出扫描路径，属历史证据）
- 不修改用户存量 .claude/settings.local.json（需 D哥 手动执行 guard init 刷新）
- 不修 5739/吴高冬那 8 项的归属争议（已单独出报告）

## Anchoring

- **level**：L1

## Scope

**允许改动（paths）**：
- upstream/fstdd/cli/commands/guard.py
- upstream/fstdd/cli/commands/upgrade.py
- upstream/fstdd/cli/utils.py
- tools/install_workbuddy_skills.py
- upstream/tests/commands/test_guard*.py
- upstream/tests/commands/test_upgrade*.py
- upstream/tests/commands/test_guard_hook_refresh.py
- tests/test_subprocess_encoding_policy.py
- docs/WORKBUDDY_INSTALL_NOTES.md

**豁免申报（exempt）**：
- canonical/
- .fstdd/changes/
- .fstdd/knowledge/
- .fstdd/archive/2026-12-03-community-graph-hub-sync/
- .fstdd/experiences/WBCC-0803ADF7-EXP-2026-0032-community-config-section-name-collision.md
- specs/community-graph-scp-fetch/
- .fstdd/code-structure/deltas/2026-12-03-community-graph-hub-sync.md

## Anti-Goals

- 不得为过门禁而放宽既有 guard 断言或把 WARN 改静默 PASS
- 不得把 hook 命令写成裸名（必须绝对路径 + 双引号，避免 PATH 解析到旧版）
- 不得在 upgrade 里吞掉 guard 重配失败（失败须显式报错，不能假升级）

## Alternatives

- 仅在 init 里强制覆盖 hook（--force）（权衡：改动最小，但 upgrade 路径仍不刷新，假升级仍在） —— 排除原因：根因是升版不重配；只改 init 会在 upgrade 场景复发
- 把 hook 配置纳入 git 版本控制（权衡：可随 pull 更新，但 settings.local.json 是用户本地配置，纳入版本控制会污染用户态） —— 排除原因：违背本地配置不入库的约定；且无法解决首次烘焙旧值问题
- 装新版时检测并提示用户手动重配（权衡：零代码风险，但依赖用户行动，无法保证修复） —— 排除原因：假升级是静默失效，提示不足以闭环；需在流程内自动重配

## Success Criteria

- [ ] SC-1: 存量裸 `stdd guard check` 的 settings.local.json 跑 guard init 后，command 变为当前 venv python.exe + 当前 repo 的 bin/fstdd 绝对路径（upsert 命中替换）
- [ ] SC-2: 已是新命令的 settings.local.json 再跑 guard init，文件内容不变（幂等保持）
- [ ] SC-3: 用户自定义的非 guard PreToolUse hook 项在 upsert 后原样保留
- [ ] SC-4: upgrade 流程调用 guard 重配；guard 重配失败时 upgrade 非 0 退出且不吞错
- [ ] SC-5: 设 FSTDD_PY=<显式解释器> 后两源 SKILL.md 的 py 路径一致且等于该值
- [ ] SC-6: 相关 pytest 全绿（guard/upgrade/install 测试 + 仓库根守卫）
- [ ] SC-7: 端到端——guard init 后 grep 'guard check' 的 command 以新 venv python.exe + bin/fstdd 绝对路径开头，无 stdd/anaconda/tmp-fstdd-gh
