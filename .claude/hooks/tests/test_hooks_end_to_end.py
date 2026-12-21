import json
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent


def run_hook(
    name: str, event: Mapping[str, object], root: Path
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(HOOKS / name)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=False,
        env={"CLAUDE_PROJECT_DIR": str(root), "PATH": ""},
    )


def test_guard_bash_emits_a_deny_decision(tmp_path: Path) -> None:
    event = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": "rm x"},
    }
    result = run_hook("guard_bash.py", event, tmp_path)
    output = json.loads(result.stdout)["hookSpecificOutput"]
    assert output["permissionDecision"] == "deny"
    log = (tmp_path / ".claude" / "logs" / "audit.jsonl").read_text("utf-8")
    assert '"outcome": "deny"' in log


def test_guard_bash_is_silent_when_allowed(tmp_path: Path) -> None:
    event = {"tool_name": "Bash", "tool_input": {"command": "uv run pytest"}}
    assert run_hook("guard_bash.py", event, tmp_path).stdout == ""


def test_guard_edit_uses_paths_relative_to_project(tmp_path: Path) -> None:
    target = tmp_path / "backend" / "src" / "dinosoft" / "machine" / "grbl.py"
    event = {"tool_name": "Edit", "tool_input": {"file_path": str(target), "new_string": "x"}}
    output = json.loads(run_hook("guard_edit.py", event, tmp_path).stdout)
    assert output["hookSpecificOutput"]["permissionDecision"] == "ask"


def test_session_context_lists_open_items(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "decisions.md").write_text("- [ ] Relever le config.yaml\n", "utf-8")
    output = json.loads(run_hook("session_context.py", {}, tmp_path).stdout)
    context = output["hookSpecificOutput"]["additionalContext"]
    assert "Relever le config.yaml" in context
    assert "_to_delete" in context


def test_quality_gate_does_not_loop(tmp_path: Path) -> None:
    result = run_hook("quality_gate.py", {"stop_hook_active": True}, tmp_path)
    assert result.stdout == ""


def test_after_edit_reports_oversized_files(tmp_path: Path) -> None:
    big = tmp_path / "docs" / "big.css"
    big.parent.mkdir()
    big.write_text("a{}\n" * 501, "utf-8")
    event = {"tool_name": "Write", "tool_input": {"file_path": str(big)}}
    output = json.loads(run_hook("after_edit.py", event, tmp_path).stdout)
    assert output["decision"] == "block"
    assert "501 lignes" in output["reason"]
