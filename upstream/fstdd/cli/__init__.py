"""STDD CLI — Spec+Test Driven Development 命令行工具"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _init_parent_parser() -> argparse.ArgumentParser:
    """创建父解析器，包含 --dry-run 和 --verbose 全局选项。"""
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--dry-run", action="store_true", help="预览操作，不实际修改文件系统")
    parent.add_argument("-v", "--verbose", action="count", default=0, help="详细输出（-v INFO, -vv DEBUG）")
    return parent


# V3.0.5: CLI 命令按场景分组（流程/管控/工具/维护/批量）
COMMAND_GROUPS = [
    ("流程", ["new", "validate", "status", "phase", "gate", "work", "state",
              "trace", "diff", "archive", "rollback", "abort"]),
    ("管控", ["guard", "ci", "bootcamp", "upgrade", "install"]),
    ("工具", ["canon", "proposal", "extract-proposal", "dependency-graph",
              "structure", "index", "agent", "hooks", "skill", "caveman"]),
    ("维护", ["experience", "knowledge", "kg", "fix", "init", "installation-id", "baseline"]),
    ("批量", ["batch"]),
]

_CMD_HELP = {
    "init": "初始化 STDD 到当前项目",
    "installation-id": "确保 .fstdd/version.yaml 含 installation_id（零副作用回填）",
    "new": "创建新的 change 目录骨架",
    "validate": "验证 change 结构",
    "status": "显示 artifact 完成状态",
    "archive": "归档已完成的 change",
    "rollback": "从 archive 恢复已归档的 change",
    "abort": "放弃变更并归档到 aborted/",
    "trace": "查看 spec<->test<->code 追溯链",
    "diff": "显示 spec<->test<->code 覆盖差异",
    "extract-proposal": "从 proposal 提取结构化数据",
    "dependency-graph": "构建 spec 依赖图",
    "ci": "CI/CD 集成管理",
    "experience": "管理项目级 AI 经验库",
    "state": "查看/恢复跨 Session 状态",
    "gate": "Gate 确认管理 (1/2/3)",
    "proposal": "管理 Canonical proposal",
    "canon": "双轨制文档管理 (YAML-first)",
    "index": "项目索引管理",
    "agent": "Agent 行为验证",
    "hooks": "生命周期 Hooks 管理",
    "structure": "代码结构摘要管理",
    "skill": "Skill 管理",
    "fix": "多级自动修复",
    "upgrade": "升级 STDD 版本",
    "batch": "变更批次 + 批级管线",
    "guard": "项目级智能门禁",
    "phase": "变更阶段管理 (4-phase)",
    "work": "关联工作记录",
    "knowledge": "跨项目知识图谱",
    "kg": "知识图谱自动同步器 (sync)",
    "caveman": "跨节点传讯语体压缩器",
    "bootcamp": "AI 训练营 (5 关卡)",
    "install": "安装 STDD 到指定平台",
    "baseline": "时间基线管理 (establish/show/check)",
}


class _STDDParser(argparse.ArgumentParser):
    """V3.0.5: format_help 按场景分组渲染命令列表（流程/管控/工具/维护/批量）。"""

    def format_help(self) -> str:
        # 仅顶层解析器分组渲染；子命令（prog 含空格，如 "__main__.py batch"）回退默认格式
        if " " in self.prog:
            return super().format_help()
        lines = [self.format_usage().rstrip(), ""]
        if self.description:
            lines.append(self.description)
            lines.append("")
        lines.append("命令分组（V3.0.5）：")
        lines.append("")
        for group_name, cmds in COMMAND_GROUPS:
            lines.append(f"  [{group_name}]")
            for c in cmds:
                lines.append(f"    fstdd {c:<22} {_CMD_HELP.get(c, '')}")
            lines.append("")
        lines.append("全局选项：")
        for a in self._actions:
            if a.dest == "help":
                lines.append("  -h, --help         显示帮助")
            elif a.dest == "dry_run":
                lines.append("  --dry-run          预览操作，不实际修改文件系统")
            elif a.dest == "verbose":
                lines.append("  -v, --verbose      详细输出（-v INFO, -vv DEBUG）")
        lines.append("")
        lines.append("示例：")
        lines.append("  fstdd new fix-login-bug      创建新 change")
        lines.append("  fstdd gate approve --gate 1  确认 Gate 1（自动生成 proposal.md）")
        lines.append("  fstdd batch open \"修复\"     打开批次 / 批级管线")
        lines.append("  fstdd install claude-code    安装到 Claude Code")
        return "\n".join(lines) + "\n"


def main() -> None:
    from .utils import setup_logging, fix_windows_encoding

    fix_windows_encoding()

    # 初始化 STDD_SOURCE（bin/stdd 所在的项目根目录）
    from .utils import STDD_SOURCE as _src
    if _src is None:
        bin_path = Path(sys.argv[0]).resolve()
        if bin_path.parent.name == "bin" and (bin_path.parent.parent / "STDD.md").exists():
            from . import utils
            utils.STDD_SOURCE = bin_path.parent.parent

    parent = _init_parent_parser()

    parser = _STDDParser(
        description="STDD CLI — Spec+Test Driven Development",
        parents=[parent],
    )
    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # init
    p_init = subparsers.add_parser("init", help="初始化 STDD 到当前项目", parents=[parent])
    p_init.add_argument("--force", "-f", action="store_true", help="覆盖已存在的文件")
    p_init.add_argument("--prefix", dest="prefix", default=None,
                        help="installation_id 前缀（A-Z0-9，2-8 位；默认取项目名中"
                             "合法字符的前 4 位，纯中文项目名回落 FSTDD）")

    # new
    p_new = subparsers.add_parser("new", help="创建新的 change 目录骨架", parents=[parent])
    p_new.add_argument("name", help="change 名称（如 fix-login-bug）")
    # 2026-12-01-spike-channel：一次性验证出口（落 changes/_spikes/，不走门）
    p_new.add_argument("--spike", action="store_true",
                       help="创建 spike（一次性验证，不铺模板/不建 canonical/不走门）")
    p_new.add_argument("--task-type", dest="task_type", default="code",
                       choices=["code", "documentation", "configuration", "data-migration", "dependency-upgrade"],
                       help="任务类型 (默认: code)")
    # V3.0.7: 隔离形态（2026-09-25-new-isolate-flag）。
    # default=None 而非 "none"：让「未显式指定」与「显式指定 none」可区分 ——
    # 前者要读 project.yaml 的 isolation.default，后者必须无视配置。
    p_new.add_argument("--isolate", dest="isolate", default=None,
                       choices=["none", "worktree", "branch"],
                       help="隔离形态: none=与主工作区共享(默认) / worktree=独立工作树 / branch=独立分支")

    # validate
    p_validate = subparsers.add_parser("validate", help="验证 change 结构", parents=[parent])
    p_validate.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")

    # status
    p_status = subparsers.add_parser("status", help="显示 artifact 完成状态", parents=[parent])
    p_status.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    # anti-drift-orchestration（2026-11-09）：浓缩锚定视图（与 gate brief 同源）
    p_status.add_argument("--brief", action="store_true",
                          help="≤20 行浓缩视图：当前相位 + 活跃 Gate + 红线摘要 + 下一步")

    # archive
    p_archive = subparsers.add_parser("archive", help="归档已完成的 change", parents=[parent])
    p_archive.add_argument("name", help="change 目录名")
    p_archive.add_argument("--yes", "-y", action="store_true", help="跳过确认")
    p_archive.add_argument("--skip-specs", action="store_true", help="不合并 specs")

    # trace
    p_trace = subparsers.add_parser("trace", help="查看 spec<->test<->code 追溯链", parents=[parent])
    p_trace.add_argument("tc_id", help="TC-ID（如 TC-CASUAL-001）")

    # install
    p_install = subparsers.add_parser("install", help="安装 STDD 到指定平台", parents=[parent])
    p_install.add_argument("platform", help="目标平台 (claude-code, workbuddy, trae, cursor)")

    # rollback (V2.0 新增)
    p_rollback = subparsers.add_parser("rollback", help="从 archive 恢复已归档的 change", parents=[parent])
    p_rollback.add_argument("name", help="change 名称（支持模糊匹配）")

    # diff (V2.0 新增)
    p_diff = subparsers.add_parser("diff", help="显示 spec<->test<->code 覆盖差异", parents=[parent])
    p_diff.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")

    # abort (V2.0 新增)
    p_abort = subparsers.add_parser("abort", help="放弃变更并归档到 archive/aborted/", parents=[parent])
    p_abort.add_argument("name", help="change 名称")
    p_abort.add_argument("--yes", "-y", action="store_true", help="跳过确认")

    # extract-proposal (V2.4 新增)
    p_extract = subparsers.add_parser("extract-proposal", help="从 proposal.md 提取结构化数据", parents=[parent])
    p_extract.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_extract.add_argument("--format", choices=["json", "yaml"], default="json", help="输出格式")

    # dependency-graph (V2.4 新增)
    p_dep = subparsers.add_parser("dependency-graph", help="构建 spec 依赖图", parents=[parent])
    p_dep.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_dep.add_argument("--format", choices=["json", "dot", "text"], default="text", help="输出格式")

    # ci (V2.4 新增)
    p_ci = subparsers.add_parser("ci", help="CI/CD 集成管理", parents=[parent])
    ci_subs = p_ci.add_subparsers(dest="subcommand", help="子命令")
    ci_subs.add_parser("init", help="生成所有 CI 配置文件", parents=[parent])
    p_ci_gen = ci_subs.add_parser("generate", help="生成单个 CI 配置文件", parents=[parent])
    p_ci_gen.add_argument("target", choices=["workflow", "pre-commit", "pr-template"], help="生成目标")
    p_ci_check = ci_subs.add_parser("check-failures", help="确定性失败模式检查（全量聚合）", parents=[parent])
    p_ci_check.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    # 2026-12-01-ci-redgreen-commit-checks：--strict 使 WARN 级检查项（(q)/(r)）升格 FAIL
    p_ci_check.add_argument("--strict", action="store_true",
                            help="WARN 升格为 FAIL（同 check-drift --strict 口径）")
    p_ci_scope = ci_subs.add_parser("check-scope", help="范围蔓延检查 (b)", parents=[parent])
    p_ci_scope.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_ci_cov = ci_subs.add_parser("check-coverage", help="覆盖真空检查 (j)", parents=[parent])
    p_ci_cov.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_ci_ctr = ci_subs.add_parser("check-contracts", help="契约断层检查 (k)", parents=[parent])
    p_ci_ctr.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    # anti-drift-gates（2026-10-28）：三闸聚合报告
    p_ci_drift = ci_subs.add_parser(
        "check-drift", help="反漂移三闸报告（断言证据 / 范围锁 / 收尾冻结）", parents=[parent]
    )
    p_ci_drift.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_ci_drift.add_argument(
        "--strict", action="store_true", help="任一闸 WARN 也返回非 0（收尾自查口径）"
    )
    p_ci_drift.add_argument("--json", action="store_true", help="JSON 输出")
    # 2026-12-01-spike-channel：spike 存活检查（**不需要**在办 change）
    p_ci_spikes = ci_subs.add_parser(
        "check-spikes", help="spike 存活检查（超期 WARN；无需在办 change）", parents=[parent]
    )
    p_ci_spikes.add_argument("--ttl-days", dest="ttl_days", type=int, default=None,
                             help="存活阈值天数（默认取 config.d 的 spike.ttl_days，否则 3）")
    p_ci_spikes.add_argument("--strict", action="store_true", help="超期即非 0 退出")
    p_ci_spikes.add_argument("--json", action="store_true", help="JSON 输出")

    # state (V2.5 新增)
    p_state = subparsers.add_parser("state", help="查看/恢复跨 Session 状态", parents=[parent])
    p_state.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_state.add_argument("--resume", action="store_true", help="显示恢复上下文")
    p_state.add_argument("--compact", "-c", action="store_true", help="紧凑单行输出（跨平台，省 token）")
    p_state.add_argument("--set", help="设置恢复字段（格式：KEY=VALUE）")

    # gate (V2.5 新增)
    p_gate = subparsers.add_parser("gate", help="Gate 确认管理", parents=[parent])
    gate_subs = p_gate.add_subparsers(dest="subcommand", help="子命令")
    p_gate_brief = gate_subs.add_parser("brief", help="浓缩锚定视图（≤20 行，与 status --brief 同源）",
                                        parents=[parent])
    p_gate_brief.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_gate_approve = gate_subs.add_parser("approve", help="确认 Gate", parents=[parent])
    p_gate_approve.add_argument("name", nargs="?", help="change 目录名（默认使用最近的）")
    p_gate_approve.add_argument("--gate", type=int, required=True, choices=[1, 2, 3], help="Gate 编号 (1/2/3)")
    # V3.0.5 硬防线：--confirmed-by 必填，无默认值
    p_gate_approve.add_argument("--confirmed-by", required=True, choices=["dialog", "file_token", "cli"],
                                help="确认通道 (必填): dialog=用户口头确认 / file_token=GATE<N>_APPROVED / cli=直接命令")
    p_gate_approve.add_argument("--evidence", default="", help="确认证据（如用户确认原文）")
    # anti-drift-orchestration（2026-11-09）：approve 前自动跑三闸聚合检查；
    # 默认仅回显不拦截，--strict-drift 时 FAIL/WARN ⇒ 非零退出（同 ci check-drift --strict 语义）
    p_gate_approve.add_argument("--strict-drift", action="store_true", dest="strict_drift",
                                help="反漂移检查存在 FAIL/WARN 时拦截本次确认（默认仅回显）")
    p_gate_amend = gate_subs.add_parser("amend-audit", help="追加历史 Gate 的用户追认审计", parents=[parent])
    p_gate_amend.add_argument("name", help="change 目录名")
    p_gate_amend.add_argument("--gate", type=int, required=True, choices=[1, 2, 3], help="Gate 编号 (1/2/3)")
    p_gate_amend.add_argument("--confirmed-by", required=True, choices=["dialog", "file_token", "cli"],
                              help="追认通道 (必填)")
    p_gate_amend.add_argument("--evidence", required=True, help="用户追认原文（不能为空）")

    # experience (V2.4 新增)
    p_exp = subparsers.add_parser("experience", help="管理项目级 AI 经验库", parents=[parent])
    exp_subs = p_exp.add_subparsers(dest="subcommand", help="子命令")
    p_exp_list = exp_subs.add_parser("list", help="列出经验", parents=[parent])
    p_exp_list.add_argument("--category", help="按失败模式过滤")
    p_exp_list.add_argument("--language", help="按语言过滤")
    p_exp_list.add_argument("--lifecycle", help="按生命周期过滤")
    p_exp_list.add_argument("--severity", help="按严重程度过滤")
    p_exp_list.add_argument("--format", choices=["table", "json", "yaml"], default="table", help="输出格式")
    p_exp_list.add_argument("--all", action="store_true", help="显示所有经验（含 retired）")
    p_exp_list.add_argument("--experience-type", help="按经验类型过滤（如 debugging）")
    p_exp_add = exp_subs.add_parser("add", help="添加经验条目", parents=[parent])
    p_exp_add.add_argument("--category", required=True, help="失败模式类别")
    p_exp_add.add_argument("--pattern", required=True, help="错误模式描述")
    p_exp_add.add_argument("--root-cause", help="根本原因")
    p_exp_add.add_argument("--detection-trigger", help="检测信号")
    p_exp_add.add_argument("--fix-template", help="修复模板")
    p_exp_add.add_argument("--language", help="编程语言")
    p_exp_add.add_argument("--severity", choices=["critical", "high", "medium", "low"], default="medium")
    p_exp_add.add_argument("--tags", help="逗号分隔的标签")
    p_exp_add.add_argument("--source-change", help="来源 change")
    p_exp_add.add_argument("--body", help="Markdown body 内容")
    p_exp_add.add_argument("--project-type", help="项目类型（python/go/static_site/docs/config 等）")
    # 2026-12-01-experience-debug-methodology：默认写全局库（跨项目可见）
    p_exp_add.add_argument("--project-local", action="store_true",
                           help="写入项目库而非全局库（默认写全局库）")
    p_exp_add.add_argument("--experience-type", help="经验类型（如 debugging = 调试方法论）")
    exp_subs.add_parser("migrate-global", help="把项目经验库条目复制到全局库（幂等）",
                        parents=[parent])
    p_exp_stats = exp_subs.add_parser("stats", help="经验库统计", parents=[parent])
    p_exp_stats.add_argument("--format", choices=["table", "json"], default="table", help="输出格式")
    p_exp_export = exp_subs.add_parser("export", help="导出经验", parents=[parent])
    p_exp_export.add_argument("--output", "-o", help="输出文件路径")
    p_exp_export.add_argument("--format", choices=["json", "yaml"], default="json", help="导出格式")
    p_exp_export.add_argument("--no-sanitize", action="store_true", help="不脱敏")
    p_exp_export.add_argument("--publish", action="store_true", help="发布到社区（脱敏 + 打包 tar.gz + lifecycle→shared）")
    p_exp_pull = exp_subs.add_parser("pull", help="从社区拉取经验包", parents=[parent])
    p_exp_pull.add_argument("pack_name", help="经验包名称")
    p_exp_pull.add_argument("--source", help="社区源 URL")
    p_exp_verify = exp_subs.add_parser("verify", help="验证经验（discovered → verified）", parents=[parent])
    p_exp_verify.add_argument("experience_id", help="经验 ID（如 EXP-2026-0001）")
    p_exp_deposit = exp_subs.add_parser("deposit", help="沉淀经验（verified → deposited）", parents=[parent])
    p_exp_deposit.add_argument("experience_id", help="经验 ID（如 EXP-2026-0001）")
    p_exp_retire = exp_subs.add_parser("retire", help="废弃经验（任意状态 → retired）", parents=[parent])
    p_exp_retire.add_argument("experience_id", help="经验 ID（如 EXP-2026-0001）")
    p_exp_retire.add_argument("--reason", help="废弃原因")
    # V2.9: extract/review/share/search
    p_exp_extract = exp_subs.add_parser("extract", help="从 change 留痕源自动提取经验草稿", parents=[parent])
    p_exp_extract.add_argument("--source", choices=["test-report", "design-adjustments", "adjudication"],
                               help="抽取源（默认 test-report）")
    p_exp_extract.add_argument("--all", action="store_true", help="抽取全部三类源并去重合并")
    exp_subs.add_parser("auto-deposit", help="DELIVER 期非交互自动沉淀（honor FSTDD_NO_SHARE）", parents=[parent])
    p_exp_sync = exp_subs.add_parser("sync", help="与第一方 fstdd-hub 同步经验（push/pull）", parents=[parent])
    _sync_grp = p_exp_sync.add_mutually_exclusive_group()
    _sync_grp.add_argument("--push", action="store_true", help="推送本地经验到 hub")
    _sync_grp.add_argument("--pull", action="store_true", help="从 hub 拉取并增量合并回本地")
    p_exp_sync.add_argument("--secure", action="store_true", help="安全档：先脱敏再混合加密后出站")
    p_exp_sync.add_argument("--hub-dir", dest="hub_dir",
                            help="本地目录适配器（离线 / 测试 / 手工中转）；缺省走第一方传输")
    p_exp_review = exp_subs.add_parser("review", help="交互式审核经验草稿", parents=[parent])
    p_exp_share = exp_subs.add_parser("share", help="一键共享经验到社区", parents=[parent])
    p_exp_share.add_argument("experience_id", help="经验 ID")
    p_exp_search = exp_subs.add_parser("search", help="全文搜索经验库", parents=[parent])
    p_exp_search.add_argument("keyword", help="搜索关键词")
    p_exp_search.add_argument("--category", help="按分类过滤")
    p_exp_search.add_argument("--language", help="按语言过滤")
    p_exp_search.add_argument("--severity", help="按严重程度过滤")
    p_exp_search.add_argument("--format", choices=["table", "json"], default="table", help="输出格式")

    # curate subcommand under experience
    p_curate = exp_subs.add_parser("curate", help="官方维护者整理工具", parents=[parent])
    curate_subs = p_curate.add_subparsers(dest="curate_subcommand", help="子命令")
    curate_subs.add_parser("pull", help="拉取全量经验包到 inbox", parents=[parent])
    curate_subs.add_parser("deduplicate", help="自动去重合并", parents=[parent])
    curate_subs.add_parser("review", help="逐条审核经验", parents=[parent])
    p_curate_pack = curate_subs.add_parser("pack", help="打包官方经验包", parents=[parent])
    p_curate_pack.add_argument("language", help="目标语言（如 python）")

    # V2.7: proposal — Canonical proposal management
    p_proposal = subparsers.add_parser("proposal", help="管理 Canonical proposal (V2.7)", parents=[parent])
    p_proposal.add_argument("action", choices=["init", "validate", "show"], help="操作")
    p_proposal.add_argument("change_name", nargs="?", help="change 名称")

    # V2.7: canon — Dual-track document management
    p_canon = subparsers.add_parser("canon", help="双轨制文档管理 (V2.7)", parents=[parent])
    canon_subs = p_canon.add_subparsers(dest="subcommand", help="子命令")
    p_canon_init = canon_subs.add_parser("init", help="初始化 canonical/ 目录", parents=[parent])
    p_canon_init.add_argument("--change", help="change 名称 (默认: 最近的 change)")
    p_canon_init.add_argument("--project-level", action="store_true", help="在项目根目录创建 (默认: changes/<change>/canonical/)")
    p_canon_gen = canon_subs.add_parser("generate", help="从 Canonical 生成 Human View", parents=[parent])
    p_canon_gen.add_argument("change_name", nargs="?", help="change 名称")
    p_canon_gen.add_argument("--type", choices=["proposal", "design", "spec"], default="proposal")
    p_canon_gen.add_argument("--all", action="store_true", help="生成所有 change 的 Human View")
    p_canon_verify = canon_subs.add_parser("verify", help="验证双轨一致性", parents=[parent])
    p_canon_verify.add_argument("change_name", help="change 名称")
    p_canon_merge = canon_subs.add_parser("merge", help="合并 change 的 canonical 到根 canonical/", parents=[parent])
    p_canon_merge.add_argument("change_name", nargs="?", help="change 名称（默认: 最近的 change）")

    # V2.7: index — Project-level index management
    p_index = subparsers.add_parser("index", help="项目索引管理 (V2.7)", parents=[parent])
    p_index.add_argument("action", choices=["update", "show", "trace"], help="操作")
    p_index.add_argument("target", nargs="?", help="capability 名称 (show) 或 file 路径 (trace)")

    # V2.7: agent — Agent verification pipeline
    p_agent = subparsers.add_parser("agent", help="Agent 行为验证 (V2.7)", parents=[parent])
    p_agent.add_argument("action", choices=["verify"], help="操作")
    p_agent.add_argument("task", nargs="?", help="任务 ID (对应 agent_spec.yaml)")
    p_agent.add_argument("--cp", help="仅执行指定检查点")
    # --dry-run 由父解析器提供，agent 直接使用 args.dry_run

    # V2.7: hooks — Lifecycle hooks management
    p_hooks = subparsers.add_parser("hooks", help="生命周期 Hooks 管理 (V2.7)", parents=[parent])
    p_hooks.add_argument("action", choices=["install", "status", "uninstall"], help="操作")
    p_hooks.add_argument("--force", action="store_true", help="覆盖已有配置")

    # V2.7: structure — Code structure summary management
    p_structure = subparsers.add_parser("structure", help="代码结构摘要管理 (V2.7)", parents=[parent])
    p_structure.add_argument("action", choices=["delta", "merge", "rebuild", "show", "graph"], help="操作")
    p_structure.add_argument("target", nargs="?", help="change 名称 (delta/merge) / module 名称 (show)")

    # V2.7: skill — Skill management
    p_skill = subparsers.add_parser("skill", help="Skill 管理 (V2.7)", parents=[parent])
    p_skill.add_argument("action", choices=["create"], help="操作")
    p_skill.add_argument("name", nargs="?", help="Skill 名称")
    p_skill.add_argument("--type", choices=["language", "workflow", "tools"], default="language")

    # V2.8: fix — Plankton multi-level auto-fix
    p_fix = subparsers.add_parser("fix", help="多级自动修复 (V2.8)", parents=[parent])
    p_fix.add_argument("--level", type=int, choices=[1, 2, 3], default=1, help="修复级别 (1=静默 2=建议 3=报告)")
    # --dry-run inherited from parent parser

    # V2.9: upgrade — version upgrade management
    p_upgrade = subparsers.add_parser("upgrade", help="升级 STDD 版本 (V2.9)", parents=[parent])
    p_upgrade.add_argument("--check", action="store_true", help="仅检查版本差异，不执行升级")
    p_upgrade.add_argument("--all", action="store_true", help="对所有已注册项目执行操作")
    p_upgrade.add_argument("--lock", action="store_true", help="锁定当前项目在当前版本")
    p_upgrade.add_argument("--unlock", action="store_true", help="解锁当前项目")
    p_upgrade.add_argument("--yes", "-y", action="store_true", help="跳过确认提示")
    p_upgrade.add_argument("--force", "-f", action="store_true", help="强制重新同步所有文件（无视版本号）")

    # V2.9/V3.0.5: batch — lightweight change batch + batch pipeline (mini-STDD)
    p_batch = subparsers.add_parser("batch", help="轻量变更批次管理 + 批级管线 (V2.9/V3.0.5)", parents=[parent])
    batch_subs = p_batch.add_subparsers(dest="action")
    p_b_open = batch_subs.add_parser("open", help="打开批次", parents=[parent])
    p_b_open.add_argument("description", nargs="?", default="", help="批次描述")
    p_b_open.add_argument("--strategy", choices=["monthly", "weekly", "count_based"],
                          default="monthly", help="批次策略 (默认: monthly)")
    p_b_add = batch_subs.add_parser("add", help="添加项到当前批次", parents=[parent])
    p_b_add.add_argument("description", help="修复描述")
    p_b_close = batch_subs.add_parser("close", help="闭合批次", parents=[parent])
    p_b_close.add_argument("--force", action="store_true", help="强制闭合 (跳过近空批次保护)")
    batch_subs.add_parser("archive", help="归档批次", parents=[parent])
    batch_subs.add_parser("list", help="列出批次", parents=[parent])
    batch_subs.add_parser("status", help="批次状态", parents=[parent])
    # V3.0.5: batch pipeline (mini-STDD)
    p_b_proposal = batch_subs.add_parser("proposal", help="写批级 proposal + design (管线)", parents=[parent])
    p_b_proposal.add_argument("description", nargs="?", default="", help="批级描述/标题")
    p_b_gate = batch_subs.add_parser("gate", help="批级 Gate 确认 (管线)", parents=[parent])
    p_b_gate.add_argument("--gate", type=int, choices=[1, 2], required=True, help="Gate 编号 (1=理解 2=规格)")
    # V3.0.5: 批级 Gate 同样强制 confirmed_by 通道声明
    p_b_gate.add_argument("--confirmed-by", required=True, choices=["dialog", "file_token", "cli"],
                          help="确认通道 (必填): dialog=用户口头确认 / file_token=批级 token / cli=直接命令")
    p_b_gate.add_argument("--evidence", default="", help="确认证据（如用户确认原文）")
    p_b_child = batch_subs.add_parser("child", help="批级子 change 管理 (管线)", parents=[parent])
    child_subs = p_b_child.add_subparsers(dest="child_action")
    p_b_child_add = child_subs.add_parser("add", help="创建子 change", parents=[parent])
    p_b_child_add.add_argument("name", help="子 change 名称")
    p_b_child_add.add_argument("description", nargs="?", default="", help="子 change 描述")
    child_subs.add_parser("list", help="列出子 change", parents=[parent])
    p_b_deliver = batch_subs.add_parser("deliver", help="批级交付聚合 (管线)", parents=[parent])
    # V3.0.5: 批级 deliver 的 Gate 3 强制 confirmed_by 通道声明（不再静默自动确认）
    p_b_deliver.add_argument("--confirmed-by", required=True, choices=["dialog", "file_token", "cli"],
                             help="Gate 3 确认通道 (必填): dialog=用户口头确认 / file_token=批级 token / cli=直接命令")
    p_b_deliver.add_argument("--evidence", default="", help="确认证据（如用户确认原文）")

    # V2.9.3: guard — intelligent enforcement gate
    p_guard = subparsers.add_parser("guard", help="项目级智能门禁 (V2.9.3)", parents=[parent])
    p_guard.add_argument("action", nargs="?", choices=["check", "status", "init", "disable", "enable"],
                         default="check", help="操作 (默认: check)")
    p_guard.add_argument("--check", dest="action", action="store_const", const="check",
                         help="等价于 'check' 位置参数 — 兼容 hook 命令")
    p_guard.add_argument("--platform", default="claude-code",
                         help="目标平台 (默认: claude-code)")
    p_guard.add_argument("--strict", action="store_true",
                         help="严格模式：allow_bypass 也阻止")
    p_guard.add_argument("--quiet", "-q", action="store_true",
                         help="静默模式")
    # V3.0.5: --hook-stdin — hook 模式从 stdin 读 PreToolUse JSON 拿目标路径（路径感知）
    p_guard.add_argument("--hook-stdin", action="store_true",
                         help="从 stdin 读 PreToolUse hook JSON 解析目标文件路径 (路径感知)")

    # V2.9.4: phase — advance and check change phase
    p_phase = subparsers.add_parser("phase", help="变更阶段管理 (V2.9.4)", parents=[parent])
    p_phase.add_argument("phase_action", nargs="?", choices=["status", "advance", "set", "record-slice"],
                         default="status", help="操作 (默认: status)")
    p_phase.add_argument("name", nargs="?", help="change 目录名（默认: 最近的）")
    p_phase.add_argument("target_phase", nargs="?", help="目标阶段 (set 时使用) 或 Slice ID (record-slice 时使用)")
    p_phase.add_argument("--tc-coverage", dest="tc_coverage", help="Slice 覆盖的 TC 列表")
    p_phase.add_argument("--new-tests", dest="new_tests", type=int, help="Slice 新增测试数")
    p_phase.add_argument("--verified-at", dest="verified_at", help="Slice 验证时间（ISO 8601）")
    # anti-drift-orchestration（2026-11-09）：advance 前自动跑三闸聚合检查；
    # 默认仅回显不拦截，--strict-drift 时 FAIL/WARN ⇒ 非零退出（同 ci check-drift --strict 语义）
    p_phase.add_argument("--strict-drift", action="store_true", dest="strict_drift",
                         help="advance 时反漂移检查存在 FAIL/WARN 则拦截推进（默认仅回显）")

    # V2.7: experience list — add provenance filter
    p_exp_list.add_argument("--provenance", help="按来源过滤 (ci-detected / ai-inferred / human-reported / community-imported)")

    # V2.9.4: work — track related work during a change
    p_work = subparsers.add_parser("work", help="关联工作记录 (V2.9.4)", parents=[parent])
    p_work.add_argument("work_action", nargs="?", choices=["add", "list"],
                        default="list", help="操作 (默认: list)")
    p_work.add_argument("name", nargs="?", help="change 目录名（默认: 最近的）")
    p_work.add_argument("--type", dest="work_type", default="other",
                        choices=["bugfix", "test", "experience", "doc", "other"],
                        help="工作类型")
    p_work.add_argument("description", nargs="?", default="", help="描述")
    p_work.add_argument("--commit", dest="commit_hash", default="", help="关联 commit hash")

    # V3.0: knowledge — cross-project knowledge graph
    p_knowledge = subparsers.add_parser("knowledge", help="跨项目知识图谱 (V3.0)", parents=[parent])
    p_knowledge.add_argument("subcommand", nargs="?", choices=["merge", "query", "predict", "fix"],
                             default="query", help="子命令 (默认: query)")
    p_knowledge.add_argument("keyword_or_id", nargs="?", default="",
                             help="query: 关键词 / predict: change名称 / fix: EXP-ID")
    p_knowledge.add_argument("--change-name", dest="change_name", default="",
                             help="predict: change 名称")
    p_knowledge.add_argument("--experience-id", dest="experience_id", default="",
                             help="fix: 经验 ID")
    p_knowledge.add_argument("--related", action="store_true",
                             help="query: 同时显示关联节点")
    p_knowledge.add_argument("--format", choices=["table", "json"], default="table",
                             help="输出格式 (默认: table)")

    # V3.0.x: bootcamp — AI training camp
    p_bootcamp = subparsers.add_parser("bootcamp", help="AI训练营 (V3.0.x)", parents=[parent])
    p_bootcamp.add_argument("subcommand", nargs="?", choices=["start", "status", "retry", "skip", "grade"],
                            default="status", help="子命令 (默认: status)")
    p_bootcamp.add_argument("level", nargs="?", type=int, default=None,
                            help="retry/skip/grade: 关卡编号 (1-5)")
    p_bootcamp.add_argument("--auto", action="store_true", default=False, help="自动完成所有关卡训练")
    p_bootcamp.add_argument("--module", dest="module", default=None,
                            help="start: 指定关卡编号")

    # V3.1.1: caveman — 跨节点传讯语体压缩器（2026-10-03-caveman-kg-sync）
    p_caveman = subparsers.add_parser("caveman", help="跨节点传讯语体压缩器 (V3.1.1)", parents=[parent])
    p_caveman.add_argument("source", help="源文件路径（- 表示 stdin）")
    p_caveman.add_argument("--max", type=int, default=200, help="最大字符数 (默认 200)")
    p_caveman.add_argument("--out", default="", help="输出文件路径 (默认 stdout)")

    # V3.1.1: kg — 知识图谱自动同步器（2026-10-03-caveman-kg-sync）
    p_kg = subparsers.add_parser("kg", help="知识图谱自动同步器 (V3.1.1)", parents=[parent])
    kg_subs = p_kg.add_subparsers(dest="subcommand", help="子命令")
    p_kg_sync = kg_subs.add_parser("sync", help="扫描源码变更 → re-index 知识图谱", parents=[parent])
    p_kg_sync.add_argument("--deep", action="store_true", help="递归扫描子目录 (默认只扫一层)")
    p_kg_sync.add_argument("--edge-threshold", dest="edge_threshold", type=int, default=2,
                           help="同文档共现建 edge 的阈值 (默认 2)")
    p_kg_sync.add_argument("--full", action="store_true", help="强制全量扫描 (默认首次后走增量)")

    # V3.1: baseline — 时间基线管理（2026-09-17-time-baseline / Slice 1）
    p_baseline = subparsers.add_parser("baseline", help="时间基线管理 (V3.1)", parents=[parent])
    p_baseline.add_argument("subcommand", nargs="?",
                            choices=["establish", "refresh", "show", "check"],
                            help="动作 (establish/refresh/show/check)")
    p_baseline.add_argument("change", nargs="?", default="",
                            help="establish/show: change 名（默认最近的）")
    p_baseline.add_argument("--to", dest="to", default="",
                            help="refresh: 目标 commit（缺省 HEAD；只许前移）")
    p_baseline.add_argument("--by", dest="by", default="",
                            choices=["cli", "backfill"],
                            help="establish: 建立者途径（回填会自动判 backfill）")
    p_baseline.add_argument("--clock-source", dest="clock_source", default="",
                            choices=["system", "hub", "manual"],
                            help="establish: 时钟源声明（默认 system）")
    p_baseline.add_argument("--force", action="store_true", help="establish: 覆盖已有基线")
    p_baseline.add_argument("--check", action="store_true", help="show: 机器可判的基线完整性检查")
    p_baseline.add_argument("--format", choices=["text", "json"], default="text",
                            help="show/check: 输出格式")

    # V3.1.1: installation-id — 零副作用回填 installation_id（2026-10-22-installation-id-backfill）
    p_iid = subparsers.add_parser("installation-id", help="确保项目含 installation_id（零副作用回填）", parents=[parent])
    p_iid.add_argument("--prefix", dest="prefix", default=None,
                       help="installation_id 前缀（A-Z0-9，2-8 位；默认取项目名派生，"
                            "纯中文项目名回落 FSTDD）")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    setup_logging(args.verbose)

    # V2.9: Startup version check (non-blocking, skip for upgrade command itself)
    if args.command != "upgrade":
        from .utils import try_version_check
        try_version_check(Path.cwd())

    # 将 dry_run 附加到 args 供各命令使用
    commands = {
        "init": "fstdd.cli.commands.init.cmd_init",
        "new": "fstdd.cli.commands.new.cmd_new",
        "validate": "fstdd.cli.commands.validate.cmd_validate",
        "status": "fstdd.cli.commands.status.cmd_status",
        "archive": "fstdd.cli.commands.archive.cmd_archive",
        "trace": "fstdd.cli.commands.trace.cmd_trace",
        "install": "fstdd.cli.commands.install.cmd_install",
        "rollback": "fstdd.cli.commands.rollback.cmd_rollback",
        "diff": "fstdd.cli.commands.diff.cmd_diff",
        "abort": "fstdd.cli.commands.abort.cmd_abort",
        "extract-proposal": "fstdd.cli.commands.extract_proposal.cmd_extract_proposal",
        "dependency-graph": "fstdd.cli.commands.dependency_graph.cmd_dependency_graph",
        "ci": "fstdd.cli.commands.ci.cmd_ci",
        "experience": "fstdd.cli.commands.experience.cmd_experience",
        "state": "fstdd.cli.commands.state.cmd_state",
        "gate": "fstdd.cli.commands.gate.cmd_gate",
        # V2.7 new commands
        "proposal": "fstdd.cli.commands.proposal._dispatch",
        "canon": "fstdd.cli.commands.canon._dispatch",
        "index": "fstdd.cli.commands.index._dispatch",
        "agent": "fstdd.cli.commands.agent._dispatch",
        "hooks": "fstdd.cli.commands.hooks._dispatch",
        "structure": "fstdd.cli.commands.structure._dispatch",
        "skill": "fstdd.cli.commands.skill._dispatch",
        # V2.8 new commands
        "fix": "fstdd.cli.commands.fix._dispatch",
        # V2.9 new commands
        "upgrade": "fstdd.cli.commands.upgrade.cmd_upgrade",
        "batch": "fstdd.cli.commands.batch.cmd_batch",
        # V2.9.3+ new commands
        "guard": "fstdd.cli.commands.guard.cmd_guard",
        "phase": "fstdd.cli.commands.phase.cmd_phase",
        "work": "fstdd.cli.commands.work.cmd_work",
        # V3.0 new commands
        "knowledge": "fstdd.cli.commands.knowledge.cmd_knowledge",
        # V3.1.1 new commands (2026-10-03-caveman-kg-sync)
        "caveman": "fstdd.cli.commands.caveman._dispatch",
        "kg": "fstdd.cli.commands.kg._dispatch",
        # V3.0.x new commands
        "bootcamp": "fstdd.cli.commands.bootcamp.cmd_bootcamp",
        # V3.1: baseline — 时间基线管理
        "baseline": "fstdd.cli.commands.baseline._dispatch",
        "installation-id": "fstdd.cli.commands.init.cmd_installation_id",
    }

    if args.command in commands:
        import importlib
        mod_path, func_name = commands[args.command].rsplit(".", 1)
        mod = importlib.import_module(mod_path)
        func = getattr(mod, func_name)
    else:
        print(f" 未知命令: {args.command}")
        sys.exit(1)

    try:
        func(args)
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
