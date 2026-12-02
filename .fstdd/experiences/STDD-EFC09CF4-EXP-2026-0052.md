---
adoption_count: 0
category: runtime_deviation
community_votes_unuseful: 0
community_votes_useful: 0
confidence: 0.5
detection_trigger: git status 出现意外的 ?? 临时文件；或 ci check-failures 报 (b) 范围蔓延指向自己的脚本
experience_id: STDD-EFC09CF4-EXP-2026-0052
experience_type: debugging
first_seen: '2026-12-01'
fix_template: ① 临时脚本一律放仓库外（如 E:/FSTDD/_tmp/），不进工作区 ② 必须在仓库内跑时用 try/finally 或 shell
  的 trap 包住清理 ③ 收尾固定跑一次 git status --porcelain 自查
language: python
last_seen: '2026-12-01'
lifecycle_state: discovered
occurrences: 1
pattern: 一次性脚本把自我删除写在末尾，断言/异常中断时必然留下垃圾文件
project_type: docs
provenance: ai-inferred
provenance_weight: 0.6
root_cause: os.remove(__file__) 之类的自清理依赖脚本「跑到底」。中途 assert 失败或 sys.exit ⇒ 清理语句永不执行
  ⇒ 仓库里留下 .tmp-*.py，被范围锁 (b) 与 test_a6 判成遗留垃圾
severity: medium
source_change: 2026-12-01-proposal-testplan-template-enhance
source_file: ''
tags:
- temp-script
- cleanup
- scope-lock
---

实测：本轮 3 个 .tmp-*.py 因断言中断未删，其中 .tmp-flip-status.py 被 (b) 当场判范围蔓延。修法不是「记得删」，是「不要写进仓库」。
