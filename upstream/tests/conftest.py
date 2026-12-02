"""pytest fixtures — 提供临时文件系统和示例 change 目录。"""
import importlib.util
from pathlib import Path

import pytest
import yaml
from datetime import date


# ---------------------------------------------------------------------------
# 出站守卫（2026-10-18 审计 F2）
# ---------------------------------------------------------------------------
# `upstream/` 有自己的 pyproject.toml ⇒ 单跑 `pytest upstream/tests/` 时 rootdir 就是
# `upstream/`，conftest 链从它起算，**仓库根的 tests/conftest.py 根本不被加载**。
# 于是 tests/ 里那套 ssh/scp 生产守卫对这里完全失效 —— 而本目录的
# `test_silent_share.py` 恰恰要靠 fixture 手动禁用 scp 才不出站。
# 规则实现只有一份（tools/pytest_egress_guard.py），两侧 conftest 各自 install()。
def _install_egress_guard() -> None:
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location(
        "fstdd_pytest_egress_guard", root / "tools" / "pytest_egress_guard.py")
    if spec is None or spec.loader is None:
        return
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.install()


_install_egress_guard()


_GUARD_MOD = None


def _guard_module():
    """返回已加载的守卫模块（供 sessionfinish 取汇总）。"""
    global _GUARD_MOD
    if _GUARD_MOD is None:
        root = Path(__file__).resolve().parents[2]
        spec = importlib.util.spec_from_file_location(
            "fstdd_pytest_egress_guard_upstream_flush",
            root / "tools" / "pytest_egress_guard.py")
        if spec is not None and spec.loader is not None:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _GUARD_MOD = mod
    return _GUARD_MOD


def pytest_sessionfinish(session, exitstatus):
    """打印出站守卫汇总（审计 F-D1-6）。

    本子树原来只 `install()` 没注册 `pytest_sessionfinish` ⇒ 单跑
    `pytest upstream/tests/` 时「会话共拦截 N 次」永不打印；拦截虽仍生效，
    但丢了可见性，与模块 docstring 的 flush 设计不对称。
    """
    mod = _guard_module()
    if mod is not None:
        mod.flush(session)


# ---------------------------------------------------------------------------
# 全局经验库测试隔离（TC-EGE-005，2026-12-02-check-tooling-accuracy）
# ---------------------------------------------------------------------------
# `experience add` 默认写全局库。不隔离时若某用例漏钉 config，就会写进开发机
# 真实 HOME（实测曾污染 96 条 + 留陈旧锁）。改为 env `FSTDD_GLOBAL_EXPERIENCES_DIR`
# 统一隔离（一次设置覆盖全部用例，subprocess 也能拿到）；每个用例各用各的
# 临时目录，互不串写。monkeypatch 每用例结束自动恢复 —— 显式测 env/config
# 分支的用例（test_experience_global_dir_env.py）在 fixture 之后自己 setenv/delenv
# 覆盖即可。
@pytest.fixture(autouse=True)
def _isolate_global_experiences_dir(monkeypatch, tmp_path_factory):
    import os
    if os.environ.get("FSTDD_GLOBAL_EXPERIENCES_DIR", "").strip():
        return  # 外部已显式设置 ⇒ 尊重，不覆盖（调试场景）
    target = tmp_path_factory.mktemp("global-exp")
    monkeypatch.setenv("FSTDD_GLOBAL_EXPERIENCES_DIR", str(target))


@pytest.fixture
def temp_project(tmp_path: Path) -> Path:
    """创建最小 STDD 项目骨架。"""
    (tmp_path / ".fstdd").mkdir(parents=True)
    (tmp_path / ".fstdd" / "changes").mkdir(parents=True)
    (tmp_path / ".fstdd" / "specs").mkdir(parents=True)
    (tmp_path / ".fstdd" / "archive").mkdir(parents=True)
    (tmp_path / ".fstdd" / "templates").mkdir()
    (tmp_path / ".fstdd" / "skills").mkdir()
    return tmp_path


@pytest.fixture
def sample_change(temp_project: Path) -> Path:
    """创建带 .fstdd.yaml 和基本文件的示例 change 目录。"""
    today = date.today().isoformat()
    change_dir = temp_project / ".fstdd" / "changes" / f"{today}-test-feature"
    change_dir.mkdir(parents=True)
    (change_dir / "specs").mkdir()

    state = {
        "version": "2.0",
        "change_id": f"{today}-test-feature",
        "status": "active",
        "current_phase": "understand",
        "phases": {
            "understand": {"status": "pending"},
            "spec": {"status": "pending"},
            "build": {"status": "pending"},
            "deliver": {"status": "pending"},
        },
    }
    with open(change_dir / ".fstdd.yaml", "w", encoding="utf-8") as f:
        yaml.dump(state, f, allow_unicode=True, default_flow_style=False)

    (change_dir / "proposal.md").write_text("# Proposal\n\nTest proposal", encoding="utf-8")
    (change_dir / "design.md").write_text("# Design\n\nTest design", encoding="utf-8")
    (change_dir / "test-plan.md").write_text("# Test Plan\n\nTest plan content", encoding="utf-8")

    return change_dir


@pytest.fixture
def sample_change_with_specs(sample_change: Path) -> Path:
    """在示例 change 中添加 spec 文件。"""
    spec_content = """# Capability: TEST

## NEW Requirements

### Requirement: 示例需求

#### Scenario: 正常场景

- **GIVEN** 用户输入有效
- **WHEN** 系统处理
- **THEN** 系统 SHALL 返回正确结果
- **AND** 结果格式为 JSON
"""
    (sample_change / "specs" / "test.md").write_text(spec_content, encoding="utf-8")
    # 更新 test-plan 包含匹配的 TC-ID（validate 检查 TC 数 >= Scenario 数）
    tp = """# Test Plan
#### 案例 1 — 正常场景
| **ID** | TC-TEST-001 |
| **预期结果** | 系统返回正确结果 |
"""
    (sample_change / "test-plan.md").write_text(tp, encoding="utf-8")
    return sample_change


@pytest.fixture
def archived_change(temp_project: Path) -> Path:
    """在 archive 中创建已归档的 change。"""
    today = date.today().isoformat()
    archive_dir = temp_project / ".fstdd" / "archive" / f"{today}-archived-feature"
    archive_dir.mkdir(parents=True)
    state = {
        "version": "2.0",
        "change_id": f"{today}-archived-feature",
        "status": "archived",
        "current_phase": "deliver",
        "phases": {
            "understand": {"status": "completed"},
            "spec": {"status": "completed"},
            "build": {"status": "completed"},
            "deliver": {"status": "completed"},
        },
    }
    with open(archive_dir / ".fstdd.yaml", "w", encoding="utf-8") as f:
        yaml.dump(state, f, allow_unicode=True, default_flow_style=False)
    return archive_dir
