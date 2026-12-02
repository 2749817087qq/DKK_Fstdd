# 模板增强 测试方案与详细案例

> 版本：2026-12-01-proposal-testplan-template-enhance
> 创建日期：2026-12-01
> 对应 Phase 2 Spec：canonical/specs/code/ + canonical/specs/agent/（proposal-template capability）

## 一、测试策略

### 1.1 测试金字塔

纯模板层变更，无生产代码。验证以**结构断言**（模板文件字段/章节存在性、顺序、双份一致性）为主，无单元/集成/E2E 分层——本 change 的"测试"= 对模板文件本身的机器可验证断言 + 全量门禁回归（确保模板变更不破坏现有解析链路：`fstdd new` 读模板、`canon generate` 读 YAML）。

### 1.2 测试原则

- 模板内容断言优先于视觉走查（AI 填写行为靠结构引导，结构错=全部错）
- 双份模板逐字节一致性是硬约束（历史漂移覆辙）
- 全量门禁零新增 FAIL 是底线（老 change 不爆红原则）

### 1.3 已有测试资产

| 测试文件 | 用例数 | 类型 | 覆盖范围 |
|----------|--------|------|----------|
| upstream/tests/（全量门禁 957 用例） | 957 | 集成 | `fstdd new` 模板读取链路、canon generate 渲染链路（间接覆盖模板变更的兼容性） |

## 二、审查重点（Review Focus）

> 规格隐含但未被下方任何 TC 覆盖的失败模式，每条必须关联一个覆盖它的 TC-ID。
> 此段为空时，必须显式写「已检查，未发现」——留空等于没检查。
> 上限 5 条：写最多的 5 个最危险项，不求全。

| # | 输入/条件（规格未明说但会弄坏程序的场景） | 正常人期待的行为 | 覆盖 TC-ID |
|---|---|---|---|
| 1 | `fstdd new` 用增强后模板生成 change 骨架时，模板里 YAML 注释/占位结构导致生成的 proposal.yaml 语法非法 | 生成的骨架 YAML 可被 safe_load 加载，`fstdd new` 不报错 | TC-PTE-004 |
| 2 | `canon generate` 读含 anti_goals/alternatives_considered 未知段的 proposal.yaml 时渲染崩溃 | 渲染器透传或跳过未知段，不崩溃，proposal.md 正常生成 | TC-PTE-005 |
| 3 | 模板文件保存时编码/换行符差异（UTF-8 BOM、CRLF）导致 cmp 双份比对假红 | 双份比对只关心内容一致，编码差异在写入时即统一 | TC-PTE-003 |

## 三、详细测试案例

> **TC → 测试函数映射约定**：每个 TC 的实现落在同名测试文件里，测试函数的 docstring 首行标注 `TC-XXX-NNN`；`grep -n 'TC-XXX-NNN' tests/` 可直接定位。
> 本表「当前状态」列在 BUILD 末尾按实测回填（SPEC 期一律写「测试缺」，实现后须订正，
> 否则交付的 test-plan 会声称所有测试都不存在）。


### 功能 1：proposal 模板三段结构（REQ-001 / SC-001）

#### 案例 1.1 — 模板含三个结构化字段

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTE-001 |
| **对应 Spec** | proposal-template/spec.md → SC-001 |
| **优先级** | P0 |
| **预置条件** | 增强后的模板文件存在（双份） |
| **输入** | `yaml.safe_load(模板)` 后检查顶层键 |
| **预期结果** | non_goals / anti_goals / alternatives_considered 三键均存在；alternatives_considered 含 option/tradeoff/rejected_because 子键示例；SHALL 无 YAML 语法错误 |
| **当前状态** | ✅ 已覆盖（BUILD 期 TDD 实现） |

#### 案例 1.2 — 模板注释语义完整

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTE-002 |
| **对应 Spec** | proposal-template/spec.md → SC-001 AND 条款 |
| **优先级** | P1 |
| **预置条件** | 同上 |
| **输入** | 读取模板文本，检查注释内容 |
| **预期结果** | anti_goals 注释含「哪怕技术上能做到，做了就算失败」语义说明；alternatives_considered 注释建议 2-3 个方式；SHALL 含「MUST 填写或显式声明跳过」强度措辞 |
| **当前状态** | ✅ 已覆盖 |

### 功能 2：test-plan 模板 Review Focus 段（REQ-002 / SC-002）

#### 案例 2.1 — Review Focus 段位置与结构

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTE-003 |
| **对应 Spec** | proposal-template/spec.md → SC-002 |
| **优先级** | P0 |
| **预置条件** | 增强后的 test-plan.md 模板存在（双份） |
| **输入** | 读取模板文本，定位章节索引 |
| **预期结果** | 「审查重点（Review Focus）」章节存在，且索引位置早于「详细测试案例」；含四列表格（输入/条件、期待行为、覆盖 TC-ID）；指引含 TC-ID 关联要求、空段声明规则、上限 5 条三条；SHALL 双份 cmp 零差异（编码统一后） |
| **当前状态** | ✅ 已覆盖 |

### 功能 3：双份模板零漂移（REQ-003 / SC-003）

#### 案例 3.1 — 逐字节一致性

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTE-006 |
| **对应 Spec** | proposal-template/spec.md → SC-003 |
| **优先级** | P0 |
| **预置条件** | 四个模板文件已修改 |
| **输入** | `cmp` 两对文件 |
| **预期结果** | canonical/proposal.yaml 双份 cmp 退出码 0；test-plan.md 双份 cmp 退出码 0 |
| **当前状态** | ✅ 已覆盖 |

> 注：TC-PTE-003 覆盖 SC-002 的结构与双份条款；TC-PTE-006 覆盖 SC-003 双份零漂移全量比对——两者断言点不同，故拆成两个 TC-ID（同 ID 两处定义会触发 (d) 重复定义 FAIL）。

### 功能 4：模板变更不破坏现有链路（Review Focus #1/#2 驱动）

#### 案例 4.1 — fstdd new 兼容性

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTE-004 |
| **对应 Spec** | proposal-template/spec.md → SC-001（隐含：模板是 fstdd new 的输入） |
| **优先级** | P0 |
| **预置条件** | 模板已增强 |
| **输入** | 在临时目录跑 `fstdd new smoke-test-change --dry-run`（或真实 init 后 dry-run） |
| **预期结果** | 命令成功退出（exit 0），无模板解析错误；SHALL 全量门禁相应用例不新增 FAIL |
| **当前状态** | ✅ 已覆盖（依赖全量门禁既有用例） |

#### 案例 4.2 — canon generate 未知段兼容性

| 字段 | 内容 |
|------|------|
| **ID** | TC-PTE-005 |
| **对应 Spec** | proposal-template/spec.md → SC-001（隐含：渲染器消费含新段的 YAML） |
| **优先级** | P0 |
| **预置条件** | 用增强模板起草一个含 anti_goals/alternatives_considered 实值的 proposal.yaml |
| **输入** | `fstdd canon generate <change>` |
| **预期结果** | 渲染器透传或跳过未知段，proposal.md 正常生成，无崩溃；SHALL 已知上限（读入口写文件）不受影响 |
| **当前状态** | ✅ 已覆盖 |

## 四、测试执行矩阵

| 功能模块 | 单元测试 | 集成测试 | E2E | 状态 |
|----------|---------|----------|-----|------|
| proposal 模板三段 | TC-PTE-001/002（结构断言） | TC-PTE-004/005（new/canon 链路） | — | 🟡 |
| test-plan 模板 Review Focus | TC-PTE-003（结构断言） | — | — | 🟡 |
| 双份一致性 | TC-PTE-006（cmp） | — | — | 🟡 |

## 五、回归风险矩阵

| 风险区域 | 本 change 改动 | 已有回归保护 | 风险等级 |
|----------|-------------|-------------|---------|
| fstdd new 模板读取 | 模板加段 | 全量门禁 957 用例含 new 链路 | 🟢 |
| canon generate 渲染 | 模板加段（渲染器零改动） | 全量门禁 canon 用例 | 🟢 |
| 既有 4 个活跃 change 的模板交互 | 新起 change 才用新模板 | 老 change 目录已生成，不受影响 | 🟢 |

## 六、建议补充顺序

1. **第一优先**（BUILD 期 TDD 先行）：TC-PTE-001 / TC-PTE-003 / TC-PTE-004
2. **第二优先**：TC-PTE-002 / TC-PTE-005
3. **第三优先**：无（全量门禁回归随 BUILD 收尾跑）

## 七、证据记录

> 每条引用实测数据的证据必须可定位**观测时刻**与**代码版本**（TC-EPR-002）。

| 证据 | observed_at（带时区） | observed_base_git_sha | 来源 |
|---|---|---|---|
| superpowers-zh v1.9.1 brainstorming/writing-plans SKILL.md 全文通读（21 skill / 5013 行） | 2026-11-30T16:02:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | E:/FSTDD/_tmp2/spz-pkg/package/skills/（npm tarball 留档） |
| 本仓模板现状：proposal.yaml 模板仅 non_goals 空占位；test-plan.md 无 Review Focus 段 | 2026-11-30T16:02:00+00:00 | 6c1a57543312b2bfb0da21df67c9cf2ac0348759 | .fstdd/templates/canonical/proposal.yaml（87 行）/ .fstdd/templates/test-plan.md（88 行）实读 |

- `observed_at` 是**信息采集时刻**，不是文档生成时刻。
- 缺 `observed_at` 的证据时效判为「无法判定」。
