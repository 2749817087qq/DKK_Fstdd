# proposal/test-plan 模板增强：非目标/反目标/替代方案段 + Review Focus 段

<!-- source_hash: 52132aef5ec5bfb0 -->
<!-- generated_at: 2026-12-02T04:48:56+00:00 -->
<!-- canonical: canonical/proposals/2026-12-01-proposal-testplan-template-enhance.yaml -->

## Why

FSTDD 两大模板存在结构性缺口：
① proposal 模板缺「非目标/反目标/替代方案」段。历史先例：40+ change 全无
scope 声明的根因就是模板没 scope 段（v3.6.0 补）——「模板没这段，AI 就不写这段」
是已验证的行为规律。proposal 只写「要做什么」，不写「明确不做什么、哪怕技术上
能做也算失败的边界、考虑过但放弃的替代方案」，导致范围蔓延在 UNDERSTAND 阶段
无处拦截，只能靠闸2 范围锁在 DELIVER 阶段事后补救。
② test-plan 模板缺「Review Focus（审查重点）」段。test-plan 只管「计划内的 TC」，
无人系统性追问「规格没提的输入会不会弄坏程序」。已知缺陷同根：TC 覆盖检查把
test-plan 里引用的他人 TC-ID 也算计划 TC（门禁数形状不数效力）——规格隐含的
失败模式（如空输入、并发、超时边界）没有任何机制保证被测试覆盖。


## What Changes

- proposal 模板（.fstdd/templates/canonical/proposal.yaml + upstream 双份模板）non_goals 段扩展为三个结构化子段：non_goals（非目标）/ anti_goals（反目标：哪怕技术上能做到，做了就算失败）/ alternatives_considered（替代方案：考虑过的 2-3 种方式 + 各自取舍 + 为何弃用），均带填写示例
- test-plan 模板（.fstdd/templates/test-plan.md + upstream 双份模板）新增「审查重点（Review Focus）」段：≤5 条规格隐含但未被任何 TC 覆盖的失败模式，每条 = 输入/条件 + 期待行为；每条须关联覆盖它的 TC-ID；段为空时须显式声明「已检查，未发现」而非留空

## Capabilities

### New Capabilities

- ****：

### Modified Capabilities

- **proposal-template**：proposal 模板新增非目标/反目标/替代方案结构化段，UNDERSTAND 阶段即可拦截范围蔓延
- **test-plan-template**：test-plan 模板新增 Review Focus 段，规格隐含失败模式获得机制化测试覆盖保障

## Success Criteria

- [ ] 新起的 change 用增强后模板起草 proposal 时，YAML 中出现非空 non_goals/anti_goals/alternatives_considered 三段（可用 dry-run 或人工模板走查验证）
- [ ] test-plan 模板含 Review Focus 段定义且带 TC-ID 关联要求与「空段须声明已检查」规则
- [ ] .fstdd/templates/ 与 upstream/.fstdd/templates/ 两份模板 diff 为零漂移
