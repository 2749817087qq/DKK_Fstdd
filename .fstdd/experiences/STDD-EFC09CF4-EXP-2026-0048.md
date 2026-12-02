---
adoption_count: 0
category: cascading_errors
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: 同一个测试连续第 3 次因不同原因失败；或每次修复都让另一处变红
experience_id: STDD-EFC09CF4-EXP-2026-0048
experience_type: debugging
first_seen: '2026-12-01'
fix_template: 第 3 次失败后强制停手：写下「如果架构是对的，这个失败不可能发生」的假设清单，逐条验证，必要时回退重设计
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 连续 3 次修复失败必须停下来质疑架构，不许第 4 次
project_type: config
provenance: ai-inferred
provenance_weight: 0.6
root_cause: 每次失败都被当成「差一点」，于是继续打补丁；真正的问题往往在上一层抽象（接口/数据模型/调用顺序）
severity: critical
source_change: 2026-12-01-experience-debug-methodology
source_file: ''
tags:
- debugging
- methodology
- architecture
---

规则：同一个问题修 3 次还不好，第 4 次不许再修——必须质疑架构。

为什么狠：补丁的边际收益递减，而每次补丁都在加深错误抽象的债。3 次是经验阈值。

本仓实战对照：change 目录解析曾在 phase/gate/state/work/baseline 各自实现一遍，每处修一次共 5 次；最后统一到 finder.find_change_dir 才收敛（2026-10-07-change-dir-resolution-unify）。
