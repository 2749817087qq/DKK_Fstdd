# proposal/test-plan 模板增强 - 技术设计

## Context

FSTDD 模板层现状：
- `canonical/proposal.yaml` 模板（`.fstdd/templates/canonical/proposal.yaml` 87 行）仅有 `non_goals: - ""` 空占位，无反目标/替代方案结构
- `test-plan.md` 模板（`.fstdd/templates/test-plan.md` 88 行）无 Review Focus 段
- 历史教训：40+ change 全无 scope 声明的根因是模板没 scope 段（v3.6.0 补）——「模板没这段，AI 就不写这段」是已验证行为规律
- 双份模板约束：`.fstdd/templates/` 与 `upstream/.fstdd/templates/` 必须同步（backlog 2026-10-28 既存项：build.md 21 行内容漂移覆辙）

本 change 是纯模板层改动，无代码逻辑变更。

## Decisions

### 1. proposal 模板：non_goals 扩展为三段结构化字段

**方案**：在 canonical/proposal.yaml 模板的 `non_goals:` 段下方扩展为三个并列段，YAML 平级注释引导：

```yaml
non_goals:
  - ""              # 非目标：明确不做的事
anti_goals:
  - ""              # 反目标：哪怕技术上能做到，做了就算失败的事
alternatives_considered:
  - option: ""      # 替代方案：考虑过的 2-3 种方式
    tradeoff: ""    # 各自取舍
    rejected_because: ""  # 为何弃用
```

**为什么**：YAML 平级扩展不需要改 canon generate 渲染器（渲染器对未知段透传或跳过，proposal.md Human View 的 What/Why 渲染不受影响）；三段职责分离——non_goals 拦「顺手做」，anti_goals 拦「越权做」，alternatives_considered 强制方案对比（防惯性驱动）。

**备选方案及排除原因**：
- 备选 A：把三段塞进现有 non_goals 一个字段里用文字前缀区分（如「【反目标】…」）——排除：解析层无法结构化区分，且 AI 填写时容易糊成一段
- 备选 B：只在 proposal.md 模板（Human View）加段不动 YAML——排除：与 V2.9.2 Canonical-First 方向相反，YAML 才是唯一源头

### 2. test-plan 模板：新增 Review Focus 段

**方案**：在 test-plan.md 模板「二、详细测试案例」之前插入独立章节：

```markdown
## 二、审查重点（Review Focus）

> 规格隐含但未被下方任何 TC 覆盖的失败模式，每条必须关联一个覆盖它的 TC-ID。
> 此段为空时，必须显式写「已检查，未发现」——留空等于没检查。
> 上限 5 条：写最多的 5 个最危险项，不求全。

| # | 输入/条件（规格未明说但会弄坏程序的场景） | 正常人期待的行为 | 覆盖 TC-ID |
|---|---|---|---|
| 1 | 例：TC 引用的 fixture 被并发修改 | 测试结果不受影响，无 flaky | TC-XXX-001 |
```

**为什么**：放在详细测试案例**之前**——Review Focus 的产出（遗漏失败模式）直接变成新增 TC 的输入，位置即工作流；空段须声明「已检查」对齐 writing-plans 的设计（「该节为空意味着你检查过、没发现，而不是你跳过了检查」）；上限 5 条防 AI 填写疲劳。

**备选方案及排除原因**：
- 备选 A：放「测试执行矩阵」之后作为附录——排除：附录位置没人看，Review Focus 的价值在驱动新增 TC，必须在 TC 清单成型前介入
- 备选 B：做成 YAML canonical 段（spec.yaml 加 review_focus 字段）——排除：本 change 限定模板层；canonical 化属后续 change（ci 检查项已在 ci-redgreen-commit-checks 的 non_goals 里声明不碰）

### 3. 双份模板同步策略

**方案**：同一内容写两份（`.fstdd/templates/` 与 `upstream/.fstdd/templates/`），用逐字节 diff 验证零漂移。

**为什么**：本仓既有惯例（双份模板 + backlog 记录的漂移教训），无更好的单源机制；diff 验证是 BUILD 期 success criteria 之一。

**备选方案及排除原因**：
- 备选 A：一份 symlink / junction——排除：junction 不能进 git（既有教训），symlink 在 Windows 仓库不稳定
- 备选 B：只改 upstream 份 + 构建时同步脚本——排除：超范围（构建机制属 CI 域），且 `.fstdd/templates/` 是运行时直接读取的一手路径

## Architecture

改动面（4 个文件，纯模板内容）：

```
.fstdd/templates/canonical/proposal.yaml   ┐
.fstdd/templates/test-plan.md              ├─ 同内容双份（diff=0 验证）
upstream/.fstdd/templates/canonical/proposal.yaml │
upstream/.fstdd/templates/test-plan.md    ┘
```

数据流不变：`fstdd new` → 读模板 → 生成 change 骨架；`canon generate` → 读 proposal.yaml → 渲染 proposal.md。模板新增段对这两条链路零侵入（未知 YAML 段透传/跳过；test-plan.md 是 AI 直接编辑的活文档）。

## Risks / Trade-offs

| 风险 | 缓解措施 |
|------|----------|
| 模板段增多导致 AI 敷衍填空（TODO 复制） | 每段 ≤3 条 + 「宁缺毋滥」指引写在模板注释里；Review Focus 上限 5 条 |
| canon generate 对新增 YAML 段（anti_goals 等）渲染行为未知 | BUILD 期以真实 change 走查 `canon generate` 输出，若渲染异常则确认「透传或跳过」两种可接受行为，渲染增强另立 change（non_goals 已声明） |
| 老模板填充习惯惯性（AI 继续忽略新段） | 模板内注释用「MUST 填写或显式声明跳过」强度措辞；实际效力观察留给 ci 检查项 change（non_goals 已声明不碰） |
| 双份漂移 | success criteria 含 diff=0；BUILD 期逐字节比对 |
