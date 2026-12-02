---
adoption_count: 0
category: contract_gap
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: 改完模板后新生成的产物里看不到新内容，或 grep 到同名常量/字符串另有出处
experience_id: STDD-EFC09CF4-EXP-2026-0051
experience_type: debugging
first_seen: '2026-12-01'
fix_template: ① grep -rn '<模板标志性字符串>' upstream/ 找出所有出处 ② 确认哪个是 scaffold/运行时真正消费的 ③
  三源同步改 ④ 用 fstdd new --dry-run 或真建一个 change 验证骨架带新内容
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 模板/配置文件改动前必须 grep 出真正的消费方，不能靠目录直觉推断改动面
project_type: docs
provenance: ai-inferred
provenance_weight: 0.6
root_cause: 把「仓库里有这个文件」当成「运行时读这个文件」。实测：proposal 模板有三源，fstdd new 消费的是 canon.py 内嵌常量
  CANONICAL_PROPOSAL_TEMPLATE，两个 templates/*.yaml 只是副本/安装源 —— 只改 yaml 等于没改，且新 change
  骨架永远拿不到新段
severity: high
source_change: 2026-12-01-proposal-testplan-template-enhance
source_file: ''
tags:
- template
- consumer
- three-sources
- contract
---

判据：改完模板，**新生成**的产物里能看到新内容。看不到就是改错了源。
