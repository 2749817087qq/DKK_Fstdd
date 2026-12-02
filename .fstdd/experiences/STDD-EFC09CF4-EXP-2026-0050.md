---
adoption_count: 0
category: pipeline_break
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: 修了报错文件仍然报同样的错；或错误信息来自另一个模块
experience_id: STDD-EFC09CF4-EXP-2026-0050
experience_type: debugging
first_seen: '2026-12-01'
fix_template: 从入口脚本起逐层 grep 同类模式（如 emoji/编码/路径拼接），一次修完；防御层加在模块顶部统一兜底
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 根因追踪要顺入口链向上查，不能只改崩掉的那个文件
project_type: config
provenance: ai-inferred
provenance_weight: 0.6
root_cause: 症状点常是最后一环；上游同类缺陷会先崩，导致「改了却没效果」
severity: medium
source_change: 2026-12-01-experience-debug-methodology
source_file: ''
tags:
- debugging
- methodology
- defense-in-depth
---

root-cause-tracing + defense-in-depth：症状点 ≠ 根因点。

本仓实战对照：Windows 控制台 GBK 崩溃——入口 wx_capture.py 有 27 处 emoji、插件 wx_plugin.py 有 20 处；只改崩掉的那个文件不够，启动链上更靠前的脚本会先崩。三层修法（print 换 ASCII + 模块顶部 reconfigure + 启动脚本 PYTHONIOENCODING）必须全做。

推论：修复要按「入口语义」做，而非按调用点散补（EXP-2026-0020）。
