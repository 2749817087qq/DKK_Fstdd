import argparse
import sys
from pathlib import Path

import yaml


def render_brief(change_dir: Path, state: dict, project_root: Path) -> str:
    """浓缩锚定视图（≤20 行）：当前相位 + 活跃 Gate + 红线摘要 + 下一步提示。

    status --brief 与 gate brief 的同源实现（anti-drift-orchestration, 2026-11-09）。
    供编排层每轮上下文开头注入，不要求模型记忆任何相位状态。
    """
    from .phase_constants import GATE_PHASE_ORDER
    from .ci import run_drift_checks
    from .guard import _load_change_scope

    phase_labels = {
        "understand": "P1 UNDERSTAND", "spec": "P2 SPEC",
        "build": "P3 BUILD", "deliver": "P4 DELIVER",
    }
    current = state.get("current_phase", "unknown")
    phases = state.get("phases") or {}

    lines = [
        f"  [brief] {state.get('change_id', change_dir.name)}",
        f"  当前相位: {current}（{phase_labels.get(current, '?')}）",
    ]
    active = "全部 Gate 已确认"
    for ph in GATE_PHASE_ORDER:
        if not (phases.get(ph) or {}).get("confirmed_at"):
            active = f"{ph} 未确认"
            break
    lines.append(f"  活跃 Gate: {active}")

    # ── 红线摘要（四要素，anti-drift-orchestration 新定义）──
    lines.append("  红线摘要:")
    declared = _load_change_scope(change_dir)
    scope_desc = (f"{len(declared)} 条已声明" if declared
                  else "未声明（闸2 WARN 档）")
    lines.append(f"    scope.paths: {scope_desc}")
    backlog = project_root / ".fstdd" / "backlog.md"
    open_count = 0
    if backlog.exists():
        open_count = sum(
            1 for ln in backlog.read_text(encoding="utf-8").splitlines()
            if ln.strip().startswith("- [ ]"))
    lines.append(f"    backlog 未闭合: {open_count}")
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        _show_guard_status(project_root)
    guard_out = buf.getvalue().strip().splitlines()
    lines.append(f"    guard: {guard_out[0].strip() if guard_out else '未知'}")
    summary = run_drift_checks(change_dir, project_root)
    total = sum(len(items) for _l, _st, items in summary)
    skip = sum(1 for _l, _st, items in summary
               for it in items if it["status"] == "SKIP")
    lines.append(f"    自动化检查覆盖: {total - skip}/{total}")
    lines.append("  下一步: " + {
        "understand": "Gate 1 确认后进 SPEC",
        "spec": "Gate 2 确认后进 BUILD",
        "build": "完成切片证据链 + test-report 后 phase advance",
        "deliver": "fstdd archive 归档交付",
    }.get(current, "检查 status 完整输出"))
    return "\n".join(lines)


def cmd_status(args: argparse.Namespace) -> None:
    from ..finder import find_change_dir

    project_root = Path.cwd()

    change_dir = find_change_dir(args.name, project_root, include_archive=True)

    # anti-drift-orchestration（2026-11-09）：--brief 浓缩锚定视图。
    # 无 change 时退出 0 并明示状态（brief 是只读探针，不沿用默认分支的 exit 1）。
    if getattr(args, "brief", False):
        if change_dir is None or not (change_dir / ".fstdd.yaml").exists():
            print(" 无活跃 change")
            return
        state = yaml.safe_load(
            (change_dir / ".fstdd.yaml").read_text(encoding="utf-8")) or {}
        print(render_brief(change_dir, state, project_root))
        return

    if change_dir is None:
        print(f" 找不到 change: {args.name or '(无)'}")
        sys.exit(1)

    state_file = change_dir / ".fstdd.yaml"
    if not state_file.exists():
        print(" 缺少 .fstdd.yaml 状态文件")
        sys.exit(1)

    with open(state_file, "r", encoding="utf-8") as f:
        state = yaml.safe_load(f) or {}

    print(f"\n  Change: {state.get('change_id', change_dir.name)}")
    print(f"   状态: {state.get('status', 'unknown')}")
    print(f"   当前阶段: {state.get('current_phase', 'unknown')}")
    long_range = state.get("long_range", {})
    mode = long_range.get("mode", None)
    if mode == "full_auto":
        print(f"   执行模式:   全自动长程模式")
    elif mode == "normal" or mode is None:
        print(f"   执行模式:   普通交互模式（默认）")
    else:
        print(f"   执行模式: {mode}")
    print()

    phase_order = ["understand", "spec", "build", "deliver"]
    phase_names = {
        "understand": "Phase 1: UNDERSTAND (需求理解)",
        "spec": "Phase 2: SPEC (规格设计)",
        "build": "Phase 3: BUILD (切片规划+TDD实现+质量验证)",
        "deliver": "Phase 4: DELIVER (交付)",
    }
    status_icons = {
        "pending": "  ",
        "in_progress": "  ",
        "completed": "  ",
    }

    for phase in phase_order:
        phase_info = state.get("phases", {}).get(phase, {})
        phase_status = phase_info.get("status", "pending")
        icon = status_icons.get(phase_status, " ?")
        name = phase_names.get(phase, phase)
        confirmed = phase_info.get("confirmed_at", "")
        confirm_str = f" (确认于 {confirmed})" if confirmed else ""
        print(f"   {icon}  {name}: {phase_status}{confirm_str}")

    print(f"\n  文件状态:")
    expected_files = [
        "proposal.md", "design.md", "test-plan.md",
        "tasks.md", "test-report.md", "design-adjustments.md"
    ]
    for f in expected_files:
        exists = (change_dir / f).exists()
        icon = "  " if exists else "  "
        print(f"   {icon}  {f}")

    specs_dir = change_dir / "specs"
    if specs_dir.exists():
        spec_files = list(specs_dir.rglob("*.md"))
        print(f"     Spec 文件: {len(spec_files)} 个")
        for sf in spec_files:
            print(f"      - {sf.relative_to(change_dir)}")

    # V3.0.1: Guard status
    print()
    _show_guard_status(project_root)
    _show_zombie_changes(project_root, change_dir.name)


def _show_zombie_changes(project_root: Path, current_name: str) -> None:
    """V3.0.1: Show zombie changes in changes/ directory.

    DFX-005 (F-1 修正): 取消活跃豁免 —— 活跃停滞 change 照常上报，名字后加
        「（当前活跃）」标注，提示「当前正在推进却已停滞」。
    DFX-006: 不可解析 last_modified 不再静默跳过 —— stderr 警告 + 进「无法判定」
        提示，避免覆盖缺口被「零僵尸」报告掩盖。
    """
    from datetime import datetime, timezone, timedelta
    changes_dir = project_root / ".fstdd" / "changes"
    if not changes_dir.exists():
        return
    zombies = []
    undetermined = []
    for d in sorted(changes_dir.iterdir()):
        if not d.is_dir() or d.name.startswith("_") or d.name.startswith("."):
            continue
        yf = d / ".fstdd.yaml"
        if not yf.exists():
            continue
        import yaml
        try:
            data = yaml.safe_load(yf.read_text(encoding="utf-8")) or {}
        except Exception as e:
            # 状态文件本身损坏：无法判断，警告但不中断扫描
            print(f"  ⚠️ [警告] 僵尸检测: 无法解析 {d.name} 的状态文件（{e}），已跳过",
                  file=sys.stderr)
            continue
        last_mod = data.get("last_modified", "")
        if not last_mod:
            continue
        try:
            lm = datetime.fromisoformat(last_mod)
            if lm.tzinfo is None:
                lm = lm.replace(tzinfo=timezone.utc)  # D2: naive 按 UTC 归一，零警告
            is_zombie = (datetime.now(timezone.utc) - lm) > timedelta(days=7)
        except Exception:
            # DFX-006: last_modified 不可解析 → 警告 + 无法判定
            print(f"  ⚠️ [警告] 僵尸检测: {d.name} 的 last_modified 不可解析（{last_mod!r}），"
                  f"无法判定是否僵尸", file=sys.stderr)
            undetermined.append(d.name)
            continue
        if is_zombie:
            if d.name == current_name:
                zombies.append(f"{d.name}（当前活跃）")  # D3 / F-1 修正
            else:
                zombies.append(d.name)

    if zombies:
        print(f"  ⚠️ 僵尸 Change ({len(zombies)}): {', '.join(zombies)} — 建议 fstdd abort 清理")
    if undetermined:
        print(f"  ⚠️ 僵尸检测无法判定 ({len(undetermined)}): "
              f"{', '.join(undetermined)} — 请检查其 last_modified 字段")


def _show_guard_status(project_root: Path) -> None:
    """V3.0.1: Display Guard installation status."""
    import json
    settings_file = project_root / ".claude" / "settings.local.json"
    if settings_file.exists():
        try:
            settings = json.loads(settings_file.read_text(encoding="utf-8"))
            hooks = settings.get("hooks", {}).get("PreToolUse", [])
            if any("stdd guard" in str(h) for h in hooks):
                print(f"  Guard: ✅ 已激活 (Claude Code)")
                return
        except Exception:
            pass
    # Check OpenCode
    opencode_file = project_root / ".opencode" / "settings.json"
    if opencode_file.exists():
        try:
            settings = json.loads(opencode_file.read_text(encoding="utf-8"))
            if any("stdd guard" in str(h) for h in settings.get("hooks", {}).get("PreToolUse", [])):
                print(f"  Guard: ✅ 已激活 (OpenCode)")
                return
        except Exception:
            pass
    # Check Codex
    agents_file = project_root / "AGENTS.md"
    if agents_file.exists() and "STDD-GUARD-ENABLED" in agents_file.read_text(encoding="utf-8"):
        print(f"  Guard: ✅ 已激活 (Codex CLI)")
        return
    print(f"  Guard: ⚠️ 未安装 — 执行 fstdd guard init 安装")
