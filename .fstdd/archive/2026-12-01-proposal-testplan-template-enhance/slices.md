# 切片执行计划 — proposal-testplan-template-enhance

> 依赖图：无（纯模板/常量文件，零代码依赖）
> 风险评分：2（中低）—— 模板被 new/canon init 消费，改错会波及所有新 change 骨架

## Slice 1 — proposal 模板三段（TC-PTE-001 / 002 / 004）
- 产出：`.fstdd/templates/canonical/proposal.yaml`、`upstream/.fstdd/templates/canonical/proposal.yaml`、`canon.py::CANONICAL_PROPOSAL_TEMPLATE`
- 验收：三段可被 safe_load；scaffold 产物含三段；注释含 MUST/反目标强度措辞
- 状态：done（tc_coverage 3/3，new_tests 3）

## Slice 2 — test-plan 模板 Review Focus（TC-PTE-003）
- 产出：`.fstdd/templates/test-plan.md` + upstream 副本
- 验收：段在「详细测试案例」之前；四列表格首列为 `#`（避免被 (d) 当 TC 定义点）；三条指引齐
- 状态：done（tc_coverage 1/1，new_tests 1）

## Slice 3 — 双份零漂移 + 渲染兼容（TC-PTE-005 / 006）
- 产出：`upstream/tests/test_template_enhance.py`
- 验收：cmp 双份一致；含新段的 YAML 经 `_generate_one` 正常渲染
- 状态：done（tc_coverage 2/2，new_tests 2）

## 并行化
Slice 1 与 Slice 2 无依赖（不同文件），可并行；Slice 3 依赖前两者产物。
