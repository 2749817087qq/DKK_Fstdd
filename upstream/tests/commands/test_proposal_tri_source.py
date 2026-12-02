"""proposal 四方对齐（常量 / 渲染器 / 解析器 / md 模板）—— TC-PTS-001~010。

对应 spec: canonical/specs/code/proposal-tri-source-alignment.yaml (SC-001~009)

判据（design.md 决策 5）：以「渲染→解析闭环」为准，不追求三文件逐字一致。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]  # upstream/tests/commands/x.py → stdd-repo
CLI = REPO / "upstream" / "bin" / "fstdd"

if str(REPO / "upstream") not in sys.path:
    sys.path.append(str(REPO / "upstream"))  # append 而非 insert(0)：防同名模块遮蔽

from fstdd.cli.commands.canon import CANONICAL_PROPOSAL_TEMPLATE  # noqa: E402
from fstdd.cli.commands import canon as canon_mod  # noqa: E402
from fstdd.cli.commands._proposal_anchors import (  # noqa: E402
    H2_SCOPE,
    H2_ANTI_GOALS,
    H2_ALTERNATIVES,
    H2_CRITICAL,
    H2_RISK_ASSESSMENT,
    H2_ANCHORING,
)

NEW_KEYS = ("scope", "constraints", "stakeholders", "risk_areas",
            "critical", "anchoring", "impact")

FULL_SECTIONS = ["Why", "What Changes", "Capabilities", "Impact", "Constraints",
                 "Stakeholders", "Risk Areas", "NonGoals", "Critical",
                 "Risk Assessment", "Anchoring", "Scope", "Anti-Goals",
                 "Alternatives", "Success Criteria"]

CHANGE = "2026-12-02-pts-synth"

# 15 段全填的 proposal.yaml（渲染器 / 解析器往返的公共夹具）
_FULL_YAML = """\
meta:
  change_id: "2026-12-02-pts-synth"
  title: "四方对齐合成"
why:
  problem: |
    合成问题陈述。
what_changes:
  - description: "变更项一"
  - description: "变更项二"
capabilities:
  new:
    - name: "cap-new"
      description: "新能力"
  modified:
    - name: "cap-mod"
      description: "改能力"
impact:
  code:
    - "upstream/x.py 改一处"
  config: []
  infrastructure: []
scope:
  paths:
    - "upstream/fstdd/cli/commands/ci.py"
    - "upstream/tests/commands/"
    - "upstream/fstdd/cli/commands/extract_proposal.py"
  exempt:
    - "upstream/tests/legacy/"
constraints:
  - "约束一"
stakeholders:
  - "干系人甲"
risk_areas:
  - capability: "cap-mod"
    risk: "风险一"
non_goals:
  - "不做 A"
critical:
  is_critical: true
  risk_assessment:
    safety_critical: false
    financial: false
    cross_system: true
anchoring:
  level: L3
  reference_changes:
    - "2026-10-07-tool-defect-fixes"
  anchor_implementations: []
anti_goals:
  - "把 WARN 改成静默 PASS"
alternatives_considered:
  - option: "方案B"
    tradeoff: "成本高"
    rejected_because: "收益不足"
success_criteria:
  - "标准一"
"""


def _h2_set(md: str) -> list:
    return re.findall(r"^##\s+(.+?)\s*$", md, re.MULTILINE)


def _mk_change(tmp_path: Path, name: str, yaml_text: str) -> Path:
    cd = tmp_path / ".fstdd" / "changes" / name
    (cd / "canonical" / "proposals").mkdir(parents=True)
    (cd / "canonical" / "proposals" / f"{name}.yaml").write_text(yaml_text,
                                                                 encoding="utf-8")
    (cd / ".fstdd.yaml").write_text(f"change_id: {name}\n", encoding="utf-8")
    return cd


def _run(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CLI), *args],
        cwd=str(project), capture_output=True, encoding="utf-8",
        errors="replace", timeout=120,
    )


# ── TC-PTS-001 / SC-001：常量补 7 键 ─────────────────────────
def test_template_constant_has_seven_new_keys():
    data = yaml.safe_load(CANONICAL_PROPOSAL_TEMPLATE.format(
        change_name="x", created_at="2026-01-01T00:00:00+00:00"))
    for key in NEW_KEYS:
        assert key in data, f"常量缺 {key}"
    assert "finance" not in data, "finance 是领域扩展，本 change 不补"
    assert data["scope"] == {"paths": [], "exempt": []}, data["scope"]


# ── TC-PTS-002 / SC-002：.format() 不抛 ─────────────────────
def test_template_constant_format_safe():
    rendered = CANONICAL_PROPOSAL_TEMPLATE.format(
        change_name="x", created_at="2026-01-01T00:00:00+00:00")
    data = yaml.safe_load(rendered)
    assert isinstance(data, dict) and "why" in data


# ── TC-PTS-003 / SC-003：渲染器输出 15 段 ────────────────────
def test_renderer_emits_fifteen_sections(tmp_path: Path):
    _mk_change(tmp_path, CHANGE, _FULL_YAML)
    assert _run(tmp_path, "canon", "generate", CHANGE).returncode == 0
    md = (tmp_path / ".fstdd" / "changes" / CHANGE / "proposal.md").read_text(encoding="utf-8")
    h2s = _h2_set(md)
    for sec in FULL_SECTIONS:
        assert sec in h2s, f"缺 `## {sec}`；实得 {h2s}"
    assert len(h2s) == 15, h2s


# ── TC-PTS-004 / SC-004：空段不输出 ──────────────────────────
def test_renderer_skips_empty_sections(tmp_path: Path):
    minimal = (
        "meta:\n  change_id: \"c\"\n  title: \"t\"\n"
        "why:\n  problem: |\n    只有 why。\n"
        "success_criteria:\n  - \"标准一\"\n"
    )
    _mk_change(tmp_path, "2026-12-02-pts-min", minimal)
    assert _run(tmp_path, "canon", "generate", "2026-12-02-pts-min").returncode == 0
    md = (tmp_path / ".fstdd" / "changes" / "2026-12-02-pts-min"
          / "proposal.md").read_text(encoding="utf-8")
    h2s = _h2_set(md)
    assert h2s == ["Why", "Success Criteria"], h2s


# ── TC-PTS-005 / SC-005：旧 proposal.md 仍能解析 ─────────────
def test_parser_backward_compatible_with_legacy_md(tmp_path: Path):
    legacy_md = (
        "# 旧形态\n\n## Why\n\n旧问题。\n\n## What Changes\n\n- 旧项一\n\n"
        "## Success Criteria\n\n- [ ] 旧标准\n"
    )
    name = "2026-12-02-pts-legacy"
    _mk_change(tmp_path, name, _FULL_YAML)
    (tmp_path / ".fstdd" / "changes" / name / "proposal.md").write_text(
        legacy_md, encoding="utf-8")

    r = _run(tmp_path, "extract-proposal", name)
    assert r.returncode == 0, r.stderr[:400]
    data = json_loads(r.stdout)
    for key in ("critical", "risk_assessment", "anchoring", "scope",
                "anti_goals", "alternatives_considered"):
        assert data[key] == [], f"旧 md 的 {key} 应回读空列表"


def json_loads(s: str) -> dict:
    import json
    return json.loads(s)


# ── TC-PTS-006 / SC-006：解析器回读 6 新键 ────────────────────
def test_parser_returns_six_new_keys_as_lists(tmp_path: Path):
    _mk_change(tmp_path, CHANGE, _FULL_YAML)
    assert _run(tmp_path, "canon", "generate", CHANGE).returncode == 0

    r = _run(tmp_path, "extract-proposal", CHANGE)
    assert r.returncode == 0, r.stderr[:400]
    data = json_loads(r.stdout)
    for key in ("critical", "risk_assessment", "anchoring", "scope",
                "anti_goals", "alternatives_considered"):
        assert isinstance(data[key], list), f"{key} 须为 list，实得 {type(data[key])}"
    assert data["anti_goals"] == ["把 WARN 改成静默 PASS"]
    assert "ci.py" in " ".join(data["scope"]), "scope 解析应含路径"
    assert any("L3" in x for x in data["anchoring"])
    assert any("cross_system" in x for x in data["risk_assessment"] + data["critical"])


# ── TC-PTS-008 / SC-008：两份 md 模板 15 段且逐字节相同 ───────
def test_md_templates_fifteen_sections_and_identical():
    local = (REPO / ".fstdd" / "templates" / "proposal.md").read_bytes()
    upstream = (REPO / "upstream" / ".fstdd" / "templates" / "proposal.md").read_bytes()
    assert local == upstream, "两份 proposal.md 模板漂移"
    text = local.decode("utf-8")
    h2s = _h2_set(text)
    assert len(h2s) == 15, h2s
    markers = set(re.findall(r"STDD-MARKER:\s*(\S+)", text))
    for m in ("scope", "anti_goals", "alternatives_considered"):
        assert m in markers, f"模板缺 STDD-MARKER: {m}"


# ── TC-PTS-009 / SC-009：三源一致端到端 ──────────────────────
def test_three_sources_end_to_end(tmp_path: Path):
    """fstdd new → 产物含 scope 骨架；canon generate → 15 段；extract 往返。"""
    name = "2026-12-02-pts-e2e"
    (tmp_path / ".fstdd" / "changes").mkdir(parents=True)
    assert _run(tmp_path, "new", name).returncode == 0, "fstdd new 失败"

    prop = tmp_path / ".fstdd" / "changes" / name / "canonical" / "proposals" / f"{name}.yaml"
    assert prop.exists(), "fstdd new 未生成 proposal.yaml"
    data = yaml.safe_load(prop.read_text(encoding="utf-8"))
    assert data.get("scope") == {"paths": [], "exempt": []}, "scaffold 产物缺 scope 骨架"

    assert _run(tmp_path, "canon", "generate", name).returncode == 0
    md = (tmp_path / ".fstdd" / "changes" / name / "proposal.md").read_text(encoding="utf-8")
    assert len(_h2_set(md)) >= 5  # scaffold 全 TODO 值非空 ⇒ why/what_changes/caps/criteria 会出

    r = _run(tmp_path, "extract-proposal", name)
    assert r.returncode == 0
    parsed = json_loads(r.stdout)
    for key in ("critical", "risk_assessment", "anchoring", "scope",
                "anti_goals", "alternatives_considered"):
        assert isinstance(parsed[key], list), key


# ── TC-PTS-010 / SC-003 AND（Review Focus #5）：段顺序固定 + what_changes 不污染 ──
def test_section_order_fixed_and_what_changes_clean(tmp_path: Path):
    _mk_change(tmp_path, CHANGE, _FULL_YAML)
    assert _run(tmp_path, "canon", "generate", CHANGE).returncode == 0
    md = (tmp_path / ".fstdd" / "changes" / CHANGE / "proposal.md").read_text(encoding="utf-8")

    h2s = _h2_set(md)
    present = [h for h in FULL_SECTIONS if h in h2s]
    assert present == sorted(present, key=FULL_SECTIONS.index), "段顺序与模板声明不一致"

    r = _run(tmp_path, "extract-proposal", CHANGE)
    data = json_loads(r.stdout)
    # what_changes 恰好 2 条，SHALL NOT 混入 scope 的 3 条路径或 capability 条目
    assert data["what_changes"] == ["变更项一", "变更项二"], data["what_changes"]
    scope_blob = " ".join(data["scope"])
    for path in ("ci.py", "extract_proposal.py"):
        assert path not in " ".join(data["what_changes"]), "scope 路径泄漏进 what_changes"
        assert path in scope_blob
