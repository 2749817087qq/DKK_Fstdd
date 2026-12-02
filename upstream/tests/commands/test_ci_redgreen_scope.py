"""(q) 红-绿证据按 scope 收窄 —— TC-RGS-001~006。

改动前：`ci.py` 的 `check_regression_red_green` 直接对 `_iter_changed_files` 的全部
测试文件要求红-绿声明，无 scope 收窄。上一批 4 个 change 共享 baseline，每份 test-plan
都被要求列 7 个测试文件（各自实际只新增 1 个）。

本文件 monkeypatch 的是**依赖** `_iter_changed_files`（git 取数），不是被测函数本身。
"""
from pathlib import Path

import pytest
import yaml

from fstdd.cli.commands import ci
from fstdd.cli.commands.ci import check_regression_red_green, check_scope_creep

# ── 测试夹具 ────────────────────────────────────────────────


def _make_change(tmp_path: Path, scope_paths=None, scope_exempt=None,
                 changed=(), phase: str = "build") -> Path:
    """造一个处于 build 相位的 change 骨架。"""
    cd = tmp_path / "changes" / "2026-12-02-probe"
    cd.mkdir(parents=True, exist_ok=True)
    (cd / ".fstdd.yaml").write_text(
        "change_id: 2026-12-02-probe\ncurrent_phase: %s\n" % phase, encoding="utf-8")

    prop = {"meta": {"change_id": "2026-12-02-probe"}}
    if scope_paths is not None:
        scope = {"paths": list(scope_paths)}
        if scope_exempt is not None:
            scope["exempt"] = list(scope_exempt)
        prop["scope"] = scope
    pdir = cd / "canonical" / "proposals"
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "2026-12-02-probe.yaml").write_text(
        yaml.safe_dump(prop, allow_unicode=True), encoding="utf-8")

    # 红-绿验证证据段（缺失会让 (q) SKIP）
    (cd / "test-plan.md").write_text(
        "# 测试方案\n\n## 七、红-绿验证证据\n\n| 测试文件 | 红 | 绿 |\n|---|---|---|\n"
        "| `upstream/tests/mine/test_a.py` | 回退 X ⇒ 断言失败 | 3/3 passed |\n",
        encoding="utf-8")

    monkeypatched = [("M", p) for p in changed]
    ci._iter_changed_files = lambda _cd, _pr: (monkeypatched, None)  # type: ignore[assignment]
    return cd


@pytest.fixture(autouse=True)
def _restore_iter():
    """每个用例后恢复 `_iter_changed_files`（避免跨用例污染）。

    ⚠️ 必须直接赋值恢复，不能用 `monkeypatch.setattr` —— monkeypatch 的 undo
    发生在本 fixture teardown **之后**，undo 会把「setattr 时保存的被污染值」
    （上一个用例留下的 lambda）恢复回去，恢复动作被自己撤销，lambda 就泄漏到
    后续测试文件（实测污染 test_ci_redgreen_commit 4 例）。
    """
    original = ci._iter_changed_files
    yield
    ci._iter_changed_files = original


# ── TC-RGS-001 ──────────────────────────────────────────────
def test_scope_filters_out_tests_outside_scope(tmp_path: Path):
    """scope 内 1 个 + scope 外 6 个 ⇒ 只要求 scope 内那 1 个。

    TC-RGS-001 / SC-001
    """
    inside = "upstream/tests/mine/test_a.py"
    outside = ["upstream/tests/other/test_%d.py" % i for i in range(1, 7)]
    cd = _make_change(tmp_path, scope_paths=["upstream/tests/mine/"],
                      changed=[inside] + outside)

    status, msg = check_regression_red_green(cd, tmp_path)

    assert status == "PASS", msg
    for p in outside:
        assert Path(p).name not in msg, msg


# ── TC-RGS-002 ──────────────────────────────────────────────
def test_no_scope_declared_keeps_legacy_full_path(tmp_path: Path):
    """未声明 scope ⇒ 走全量路径，行为与改动前一致。

    TC-RGS-002 / SC-002
    """
    changed = ["upstream/tests/a/test_1.py", "upstream/tests/b/test_2.py",
               "upstream/tests/c/test_3.py"]
    cd = _make_change(tmp_path, scope_paths=None, changed=changed)

    status, msg = check_regression_red_green(cd, tmp_path)

    # test-plan 只声明了 test_a.py，其余 3 个都缺 ⇒ 应是 WARN 而非 SKIP/PASS
    assert status in ("WARN", "FAIL"), msg
    assert "test_1.py" in msg and "test_2.py" in msg and "test_3.py" in msg, msg


# ── TC-RGS-003 ──────────────────────────────────────────────
def test_scope_exempt_paths_excluded(tmp_path: Path):
    """scope.exempt 中的测试文件被扣除。

    TC-RGS-003 / SC-003
    """
    cd = _make_change(tmp_path,
                      scope_paths=["upstream/tests/"],
                      scope_exempt=["upstream/tests/legacy/"],
                      changed=["upstream/tests/mine/test_a.py",
                               "upstream/tests/legacy/test_b.py"])

    status, msg = check_regression_red_green(cd, tmp_path)

    assert status == "PASS", msg
    assert "test_b.py" not in msg, msg


# ── TC-RGS-004 ──────────────────────────────────────────────
def test_scope_creep_and_redgreen_are_separate_judgments(tmp_path: Path):
    """(b) 独立拦 scope 外改动；(q) 只管 scope 内 —— 两者结论同时成立。

    TC-RGS-004 / SC-004
    """
    cd = _make_change(tmp_path, scope_paths=["upstream/tests/mine/"],
                      changed=["upstream/tests/mine/test_a.py",
                               "upstream/tests/other/test_x.py"])

    b_status, b_msg = check_scope_creep(cd, tmp_path)
    q_status, q_msg = check_regression_red_green(cd, tmp_path)

    assert b_status in ("WARN", "FAIL"), b_msg
    assert "test_x.py" in b_msg, b_msg
    assert q_status == "PASS", q_msg
    assert "test_x.py" not in q_msg, q_msg


# ── TC-RGS-005 ──────────────────────────────────────────────
@pytest.mark.parametrize("paths,changed,expect_pass", [
    # ① 剔除 ../escape 后仍有合法 pattern ⇒ 按合法 pattern 过滤
    (["../escape", "upstream/tests/mine/"], ["upstream/tests/mine/test_a.py"], True),
    # ② 全部剔除 ⇒ 降级全量（test-plan 只声明 test_a.py，另有 2 个未声明 ⇒ WARN）
    (["../a", "/abs/b"], ["upstream/tests/a/test_1.py",
                          "upstream/tests/b/test_2.py"], False),
])
def test_illegal_scope_patterns_dropped(tmp_path: Path, paths, changed, expect_pass):
    """scope 含 `..` 等非法模式时剔除；全剔除则降级全量。

    TC-RGS-005 / SC-005
    """
    cd = _make_change(tmp_path, scope_paths=paths, changed=changed)

    status, msg = check_regression_red_green(cd, tmp_path)

    if expect_pass:
        assert status == "PASS", msg
    else:
        assert status in ("WARN", "FAIL"), msg


# ── TC-RGS-006 ──────────────────────────────────────────────
def test_scope_dir_prefix_without_trailing_slash(tmp_path: Path):
    """`scope.paths` 写 `upstream/tests`（无尾斜杠）仍能匹配其子目录文件。

    TC-RGS-006 / Review Focus #2
    """
    cd = _make_change(tmp_path, scope_paths=["upstream/tests"],
                      changed=["upstream/tests/sub/test_y.py"])

    status, msg = check_regression_red_green(cd, tmp_path)

    # 匹配成功 ⇒ test_y.py 在要求列表里；test-plan 未声明它 ⇒ WARN 且点名它
    assert status in ("WARN", "FAIL"), msg
    assert "test_y.py" in msg, msg
