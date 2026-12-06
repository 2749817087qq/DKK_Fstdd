# 2026-12-04-guard-hook-refresh 测试方案与详细案例

> 版本：2026-12-04-guard-hook-refresh
> 创建日期：2026-12-04
> 对应 Phase 2 Spec：`guard-hook-input-robustness` / `install-source-single` 两个 capability 的 spec.yaml

## 一、测试策略

### 1.1 测试金字塔
- **单元层（主）**：`_write_guard_settings` 的 upsert 判定、install 的 FSTDD_PY 校验 —— 用 tmp_path 隔离，不碰真实 hook
- **集成层**：upgrade → guard 重配失败可见、两源 SKILL.md 写入一致性
- **E2E（人工/半自动）**：在分发仓库工作副本跑 guard init 后 grep 命令（SC-7），由 D哥 手动验证

### 1.2 测试原则
- 隔离：所有 settings.local.json 用 tmp_path，禁止写用户 `~/.claude/` / `~/.workbuddy/`
- 双测试面：新增测试过 `upstream/tests/` 与仓库根 `tests/` 两层守卫（文本 I/O 用 `encoding=` 关键字）
- 判据按值不按存在：upsert 测试须断言 command 精确等于新值，不只用 `in`

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| `upstream/tests/commands/test_guard.py` | 既有 | 单元/集成 | guard check/init 基础行为 |
| `upstream/tests/commands/test_guard_error_messages.py` | 既有 | 单元 | guard 错误文案 |
| `upstream/tests/commands/test_upgrade.py` | 既有 | 单元/集成 | upgrade 流程 |
| `upstream/tests/commands/test_install.py` | 既有 | 单元 | 安装器入口 |
| `tools/tests/` | 既有 | 集成 | 安装脚本相关 |

## 二、审查重点（Review Focus）

> 上限 5 条最危险输入/条件：
1. 存量 hook 是**旧裸命令**或**裸 python 前缀**时，upsert 识别是否命中（否则假升级继续）
2. 同 matcher 的**用户自定义 hook**是否被误替换（误伤风险）
3. upgrade 重配失败是否**非 0 退出且不吞错**（否则假升级）
4. FSTDD_PY 指向**不存在文件**时是否原子失败、不写任何 SKILL.md
5. 端到端路径是否落在**分发仓库工作副本**而非随机 worktree（路径嵌套误判）

## 三、详细测试案例

| TC-ID | Scenario | 预置条件 | 输入/动作 | 预期结果 | 优先级 |
|---|---|---|---|---|---|
| TC-GHR-001 | SC-GHR-001 | tmp settings.local.json 含旧裸 `stdd guard check` | `_write_guard_settings(path, new_cmd)` | command 精确 = new_cmd；数组长度不变；matcher/type 原样 | P0 |
| TC-GHR-002 | SC-GHR-002 | tmp 文件 command 已 = new_cmd | 再次调用同函数 | 文件逐字节不变；无重复项 | P0 |
| TC-GHR-003 | SC-GHR-003 | tmp 文件含 guard 项 + 用户自定义项 | 调用 upsert | 自定义项原样保留、顺序稳定 | P0 |
| TC-GHR-004 | SC-GHR-004 | mock guard 重配失败（路径不可写） | 运行 upgrade | 非 0 退出；失败原因可见；不报成功 | P0 |
| TC-GHR-005 | SC-GHR-005 | upgrade 正常、guard 重配成功 | 运行 upgrade | 两处 settings.local.json guard cmd 均为当前 venv + bin/fstdd 绝对路径 | P1 |
| TC-ISS-001 | SC-ISS-001 | FSTDD_PY=存在的临时解释器 | 运行安装器 | 两源 SKILL.md py 路径均 = FSTDD_PY；不回落 | P0 |
| TC-ISS-002 | SC-ISS-002 | FSTDD_PY=不存在路径 | 运行安装器 | 非 0 退出 + 错误输出；零 SKILL.md 写入 | P0 |
| TC-ISS-003 | SC-ISS-003 | FSTDD_PY 未设 | 运行安装器 | py 路径 = sys.executable（兼容既有） | P1 |
| TC-GHR-006 | SC-GHR-006 | 三切片实现完成 | 跑 upstream/tests 全量 + 仓库根 tests | 全部通过；flaky 单跑复证并标注 | P1 |
| TC-GHR-007 | SC-GHR-007 | 分发仓库工作副本执行 guard init | grep settings.local.json 的 guard check | command 以新 venv python.exe + bin/fstdd 绝对路径开头，无旧字面（D哥 手动） | P2 |

## 四、测试执行矩阵

| 功能 | 单元 | 集成 | E2E |
|---|---|---|---|
| guard 幂等 upsert | TC-GHR-001/002/003 | — | SC-7（D哥 手动） |
| upgrade 重配 | — | TC-GHR-004/005 | — |
| FSTDD_PY 一致 | TC-ISS-001/002/003 | 两源写入验证 | — |

## 五、回归风险矩阵

| 改动区域 | 风险 | 理由 | 缓解 |
|---|---|---|---|
| `guard.py:1143` | 高 | 幂等语义变化影响所有平台 hook 注册 | 双测试面回归 + 旧/新命令双向用例 |
| `upgrade.py` | 中 | 新增 guard 重配调用可能影响升级时序 | 失败路径单独用例 + 既有 upgrade 测试回归 |
| `install_workbuddy_skills.py` | 中 | FSTDD_PY 校验影响安装入口 | 三态（设值/坏值/未设）用例 + verify_workbuddy_skills |

## 六、建议补充顺序

- **P0**：TC-GHR-001/002/003（upsert 核心）+ TC-GHR-004（失败可见）+ TC-ISS-001/002（FSTDD_PY 双态）
- **P1**：TC-GHR-005 + TC-ISS-003
- **P2**：SC-7 端到端（D哥 手动，需真实分发仓库工作副本）

## 七、红-绿验证证据

> 本段由 BUILD 阶段回填：每个切片记录 RED（新测试失败）→ GREEN（实现后通过）的命令输出摘要。
> 待 BUILD 期填写。
