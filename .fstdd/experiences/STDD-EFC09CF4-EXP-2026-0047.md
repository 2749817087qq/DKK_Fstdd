---
adoption_count: 0
category: hallucination
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: 修复后错误信息原样出现，或报错位置与改动位置毫无关系
experience_id: STDD-EFC09CF4-EXP-2026-0047
experience_type: debugging
first_seen: '2026-12-01'
fix_template: 第一步永远是把完整错误信息/栈顶三帧读出来并复述；断言根因时必须引用错误信息里的具体行
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 先读错误信息，再动手：凭印象断言根因是幻觉的高发形态
project_type: config
provenance: ai-inferred
provenance_weight: 0.6
root_cause: 错误信息里已有答案，但读起来费劲；模型倾向用先验知识补空白，于是修了另一个问题
severity: high
source_change: 2026-12-01-experience-debug-methodology
source_file: ''
tags:
- debugging
- methodology
- evidence
---

铁律：先读错误信息，不猜。

本仓实战对照：MEMORY 里记着「经验库坑②未修」，实际 d67c9b1 早已修复且带回归测试——凭记忆断言事实，等于用幻觉填补空白。正确做法是 grep + 读代码 + 跑测试，用 [F] 事实标签说话。

对应反漂移硬规则：断言必须分级 [F]/[D]/[G]，[G] 只能进「待核实」。
