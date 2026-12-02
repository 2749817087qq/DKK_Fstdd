"""模板增强（proposal 三段 + test-plan 审查重点）回归测试。

对应 TC
-------
- TC-PTE-001  proposal 模板含 non_goals / anti_goals / alternatives_considered 三段
- TC-PTE-002  模板注释语义完整（反目标强度 + 替代方案数量建议 + MUST 措辞）
- TC-PTE-003  test-plan 模板含「审查重点（Review Focus）」段，位置早于详细测试案例
- TC-PTE-004  `canon init` scaffold（内嵌常量）产出含三段的 proposal.yaml 且可解析
- TC-PTE-005  `canon generate` 对含新段的 proposal.yaml 不崩溃，正常产出 proposal.md
- TC-PTE-006  双份模板文件逐字节零漂移

模板三源（EXP-20260915-B2）：
- `canon.py` 内嵌 CANONICAL_PROPOSAL_TEMPLATE（`fstdd new` 的 scaffold 源，**真正生效的**）
- `.fstdd/templates/canonical/proposal.yaml`（本仓副本）
- `upstream/.fstdd/templates/canonical/proposal.yaml`（安装源）
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
TMPL_LOCAL = REPO / ".fstdd" / "templates"
TMPL_UPSTREAM = REPO / "upstream" / ".fstdd" / "templates"

THREE_KEYS = ("non_goals", "anti_goals", "alternatives_considered")


# ---------------------------------------------------------------------------
# TC-PTE-001 / TC-PTE-006：模板文件结构 + 双份零漂移
# ---------------------------------------------------------------------------

def test_proposal_template_has_three_sections():
    """TC-PTE-001：模板 YAML 含三段且 alternatives_considered 有子键示例。"""
    data = yaml.safe_load((TMPL_LOCAL / "canonical" / "proposal.yaml").read_text(encoding="utf-8"))
    for key in THREE_KEYS:
        assert key in data, f"proposal 模板缺 {key} 段"

    alt = data["alternatives_considered"]
    assert isinstance(alt, list) and alt, "alternatives_considered 须为非空列表示例"
    assert set(alt[0]) == {"option", "tradeoff", "rejected_because"}


def test_template_copies_are_byte_identical():
    """TC-PTE-006：双份模板文件逐字节一致（防历史漂移覆辙）。"""
    for rel in ("canonical/proposal.yaml", "test-plan.md"):
        local = (TMPL_LOCAL / rel).read_bytes()
        upstream = (TMPL_UPSTREAM / rel).read_bytes()
        assert local == upstream, f"模板双份漂移: {rel}"


# ---------------------------------------------------------------------------
# TC-PTE-002：注释语义强度
# ---------------------------------------------------------------------------

def test_proposal_template_guidance_wording():
    """TC-PTE-002：反目标强度、替代方案数量建议、MUST 措辞都在。"""
    text = (TMPL_LOCAL / "canonical" / "proposal.yaml").read_text(encoding="utf-8")
    assert "哪怕技术上能做到" in text
    assert "做了就算本 change 失败" in text
    assert "2-3 个方向" in text
    assert "MUST 填写或显式声明跳过" in text
    # 非目标要能被用来拒绝追加请求 —— 这是它与「备注」的区别
    assert "拒绝" in text


# ---------------------------------------------------------------------------
# TC-PTE-003：test-plan 模板 Review Focus 段
# ---------------------------------------------------------------------------

def test_test_plan_template_review_focus_section():
    """TC-PTE-003：Review Focus 段存在、位置正确、四列且含三条指引。"""
    text = (TMPL_LOCAL / "test-plan.md").read_text(encoding="utf-8")

    assert "## 二、审查重点（Review Focus）" in text
    # 位置：必须早于详细测试案例
    assert text.index("## 二、审查重点（Review Focus）") < text.index("## 三、详细测试案例")

    # 三条指引：TC-ID 关联 / 空段声明 / 上限 5 条
    assert "空段规则" in text
    assert "上限 5 条" in text
    assert "TC-ID" in text

    # 表格首列必须是序号，不能是 TC-ID（否则会被 ci 的 (d) 当成定义点）
    assert "| # | 输入 / 条件" in text


# ---------------------------------------------------------------------------
# TC-PTE-004：canon init scaffold（内嵌常量）含三段
# ---------------------------------------------------------------------------

def test_embedded_template_scaffold_has_three_sections(tmp_path: Path):
    """TC-PTE-004：`fstdd new` 真正的 scaffold 源（内嵌常量）产出三段。"""
    from fstdd.cli.commands.canon import cmd_canon_init

    change_name = "2026-12-01-smoke"
    (tmp_path / ".fstdd" / "changes" / change_name).mkdir(parents=True)

    args = argparse.Namespace(
        subcommand="init", change=change_name, project_level=False, project_root=tmp_path,
    )
    try:
        cmd_canon_init(args)
    except SystemExit as exc:  # 允许非零退出，但骨架必须已落盘
        assert exc.code in (0, None), f"canon init 异常退出: {exc.code}"

    proposal = (tmp_path / ".fstdd" / "changes" / change_name
                / "canonical" / "proposals" / f"{change_name}.yaml")
    assert proposal.exists(), "canon init 未生成 proposal.yaml"

    data = yaml.safe_load(proposal.read_text(encoding="utf-8"))
    for key in THREE_KEYS:
        assert key in data, f"scaffold 产出的 proposal.yaml 缺 {key}（内嵌常量未同步？）"


# ---------------------------------------------------------------------------
# TC-PTE-005：canon generate 对含新段的 YAML 不崩溃
# ---------------------------------------------------------------------------

def test_canon_generate_tolerates_new_sections(tmp_path: Path):
    """TC-PTE-005：含 anti_goals/alternatives_considered 的 proposal 能正常渲染。"""
    from fstdd.cli.commands.canon import _generate_one

    change_id = "2026-12-01-gen-smoke"
    change_dir = tmp_path / ".fstdd" / "changes" / change_id
    canon_dir = change_dir / "canonical"
    (canon_dir / "proposals").mkdir(parents=True)

    (canon_dir / "proposals" / f"{change_id}.yaml").write_text(
        yaml.safe_dump({
            "meta": {"change_id": change_id, "title": "t", "created": "2026-12-01T00:00:00+00:00"},
            "why": {"problem": "p"},
            "what_changes": [{"description": "d", "type": "new"}],
            "non_goals": ["不做 A"],
            "anti_goals": ["把 WARN 改成静默 PASS"],
            "alternatives_considered": [
                {"option": "B", "tradeoff": "贵", "rejected_because": "收益不足"},
            ],
            "success_criteria": ["s"],
        }, allow_unicode=True),
        encoding="utf-8",
    )

    _generate_one(tmp_path, change_id, "proposal", canon_dir=canon_dir, output_dir=change_dir)

    md = (change_dir / "proposal.md").read_text(encoding="utf-8")
    assert "p" in md and "d" in md, "proposal.md 未正常渲染 why/what_changes"
