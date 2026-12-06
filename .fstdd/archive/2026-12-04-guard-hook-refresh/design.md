# Guard hook 假升级修复 - 技术设计

## Context

FSTDD 的 Guard 通过 `_write_guard_settings` 在 `fstdd init` 时把一条 `PreToolUse` hook 写入
`.claude/settings.local.json` 与 `.codebuddy/settings.local.json`，命令形如
`"<sys.executable>" "<get_stdd_source()>/bin/fstdd" guard check --platform claude-code --hook-stdin`。

现状缺陷（三路审计取证，见 `deliverables/gstack/debug-init-template-stale-interpreter-2026-12-04.md`）：
1. **幂等只认存在**：`guard.py:1143-1149` 用 `not any("guard check" in str(h.get("hooks", [])) ...)` 判重，
   存量裸命令 `stdd guard check` 天然命中子串 ⇒ 新命令永不写入，旧值自锁。
2. **升版不重配**：`upgrade.py` 无 guard 重配调用，依赖 init 的幂等 ⇒ 假升级（版本戳 3.6.2 / hook 实执旧逻辑）。
3. **安装源分叉**：`install_workbuddy_skills.py:99` 用 `FSTDD_PY|sys.executable` 烘焙 SKILL.md，
   两源（`~/.workbuddy-ai/skills` 与 `~/.workbuddy/skills`）解释器可能不一致（envs/default vs envs/fstdd）。

约束：hook 仍写 `.claude/` + `.codebuddy/` 两处；不清理用户 `~/.workbuddy/` 市场插件目录与影子备份；
不直接改用户存量 `settings.local.json`（由用户跑 guard init 触发刷新）；FSTDD_PY 未设时回落 sys.executable。

## Decisions

### 1. 幂等语义：存在即跳过 → 值不一致即替换（upsert）

**方案**：遍历 `PreToolUse` 数组，识别「guard 项」（matcher 含 `Edit|Write` 且任一 hook.command 含 `guard check`）；
若存在且 `command != _guard_cmd`，替换为新命令；不存在则 append；存在且相同则不动（保持幂等）。
其余非 guard hook 项原样保留。

**为什么**：根因是「判重条件只看子串、不看值」。upsert 直接修复根因，且兼容历史裸命令迁移
（`stdd guard check` / 裸 python 前缀都含 `guard check` 子串，会被识别并替换）。

**备选方案及排除原因**：
- 备选 A：只加 `--force` 参数强制 append —— 会产生重复 guard 项，每次 init 叠一条；排除。
- 备选 B：把判重子串从 `"guard check"` 改为完整 `_guard_cmd` —— 旧裸命令不再命中，会 append 第二项而非替换，旧项仍执行；排除。

### 2. 升版显式重配：upgrade 调用 guard init

**方案**：`upgrade.py` 在执行完版本文件/模板升级后，调用 guard 重配函数（复用 `cmd_guard_init` 的逻辑入口），
失败时非 0 退出且不吞错（anti-goal：不得假升级）。

**为什么**：只改 init 幂等在 upgrade 场景不生效；显式重配闭环「升版 → hook 刷新」。

**备选方案及排除原因**：
- 备选 A：在 install 脚本里调 guard —— install 与 upgrade 是两个入口，遗漏 upgrade 仍假升级；排除。
- 备选 B：提示用户手动跑 guard init —— 假升级是静默失效，提示不足以闭环；排除。

### 3. 安装源一致：FSTDD_PY 显式解释器 + 写前校验

**方案**：`install_workbuddy_skills.py` 已有 `PY = os.environ.get("FSTDD_PY", sys.executable)`；
补一处写前校验——FSTDD_PY 若指向不存在的可执行文件则报错退出（不静默回落），并在文档
`docs/WORKBUDDY_INSTALL_NOTES.md` 补「重装后验证 hook command 指向当前 venv」的操作段。

**为什么**：两源分叉根因是各自 sys.executable 不同；显式 FSTDD_PY + 校验让用户可强制统一，文档让验证可操作。

**备选方案及排除原因**：
- 备选 A：安装器硬编码一个固定解释器路径 —— 与「单一事实源」原则冲突，换 venv 就坏；排除。
- 备选 B：自动探测「最新 venv」—— 启发式不可靠，多项目并存时误判；排除。

## Architecture

```
upgrade.py ──(升版完成后)──> cmd_guard_init()
                                  │
                                  ├─ _guard_cmd = f'"{sys.executable}" "{_cli}" guard check ...'
                                  │
                                  └─ _write_guard_settings(settings.local.json, _guard_cmd)
                                         │
                                         ├─ 读现有 hooks.PreToolUse[]
                                         ├─ 识别 guard 项 (matcher Edit|Write + command 含 guard check)
                                         ├─ 存在且值不同 → 替换 (upsert)
                                         ├─ 不存在 → append
                                         └─ 存在且相同 → 不动 (幂等)
                                                │
                                                ├─> .claude/settings.local.json
                                                └─> .codebuddy/settings.local.json

install_workbuddy_skills.py
   PY = FSTDD_PY | sys.executable ──校验可执行──> PY_CMD ──> 两源 SKILL.md
```

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| upsert 误伤用户自定义同 matcher hook | 仅替换 command 含 `guard check` 的项；其余原样保留；SC-3 覆盖 |
| upgrade 重配失败被吞 | 失败非 0 退出 + 显式错误输出，SC-4 覆盖 |
| FSTDD_PY 指向坏解释器 | 写前 `Path(py).is_file()` + 可执行校验，失败退出而非回落 |
| 旧裸 `stdd guard check` 不被识别 | 判据用 `guard check` 子串（与旧实现一致），保证迁移命中 |
