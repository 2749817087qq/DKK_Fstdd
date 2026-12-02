---
adoption_count: 0
category: runtime_deviation
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: 测试/脚本里出现 sleep 后紧跟断言；或 CI 上偶发失败本地不复现
experience_id: STDD-EFC09CF4-EXP-2026-0049
experience_type: debugging
first_seen: '2026-12-01'
fix_template: 轮询条件（含超时上限 + 轮询间隔），条件满足立即继续；超时才失败并打印最后一次观测值
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 条件轮询替代硬编码等待：等「状态满足」而不是等「时间够了」
project_type: config
provenance: ai-inferred
provenance_weight: 0.6
root_cause: sleep N 秒在快机器上浪费、在慢机器上不够；固定等待把不确定性变成了偶发失败
severity: medium
source_change: 2026-12-01-experience-debug-methodology
source_file: ''
tags:
- debugging
- methodology
- flaky
---

condition-based-waiting：用条件轮询替代硬编码等待时间。

本仓实战对照：自动化错峰判据「先查 running，两轮均 0 才比 next_run_at」就是这个模式的手工版——不看「过了多久」，只看「状态对不对」。

反例：先 sleep 60 再查库，机器慢一点就误判为空闲。
