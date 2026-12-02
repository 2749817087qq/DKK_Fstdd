---
adoption_count: 0
category: runtime_deviation
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: 改动后无法说明「怎么证明它原来坏了、现在好了」
experience_id: STDD-EFC09CF4-EXP-2026-0046
experience_type: debugging
first_seen: '2026-12-01'
fix_template: 四阶段：①复现（最小可重复步骤）②定位（读栈/日志/二分）③修复（最小改动）④验证（原复现步骤 + 回归）
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 调试必须先复现再定位：跳过复现直接改代码，等于在猜
project_type: config
provenance: ai-inferred
provenance_weight: 0.6
root_cause: 急于给出修复方案，把「看起来像」当成「就是」；无复现步骤则无法验证修复是否真的生效
severity: high
source_change: 2026-12-01-experience-debug-methodology
source_file: ''
tags:
- debugging
- methodology
- reproduce
---

四阶段调试法：复现 → 定位 → 修复 → 验证。

铁律：没有复现步骤，就没有修复，只有猜测。

本仓实战对照：反漂移闸2 曾用 git diff <baseline>..HEAD 导致 BUILD 期恒报「0 个改动文件」——若不复现（在 BUILD 期实跑一次），这个缺陷会一直藏在「看起来对」的代码里。改成 git diff <baseline>（对比工作区）后才真正修好。
