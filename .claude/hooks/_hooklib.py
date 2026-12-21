"""Outils communs aux hooks Claude Code de Dinosoft (bibliothèque standard uniquement)."""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

type Event = dict[str, Any]
type PermissionDecision = Literal["allow", "deny", "ask"]


@dataclass(frozen=True)
class Decision:
    """Décision d'un hook de garde sur un appel d'outil."""

    permission: PermissionDecision
    reason: str


@dataclass(frozen=True)
class CommandResult:
    """Résultat d'une commande de vérification."""

    label: str
    returncode: int
    output: str

    @property
    def ok(self) -> bool:
        """Vrai si la commande a réussi."""
        return self.returncode == 0


def read_event() -> Event:
    """Lit l'événement JSON transmis par Claude Code sur l'entrée standard."""
    raw = sys.stdin.read()
    data = json.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        return {}
    return data


def emit(payload: dict[str, Any]) -> None:
    """Écrit la réponse JSON du hook sur la sortie standard."""
    sys.stdout.write(json.dumps(payload, ensure_ascii=False))


def project_dir(event: Event | None = None) -> Path:
    """Racine du dépôt."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env).resolve()
    cwd = (event or {}).get("cwd")
    return Path(cwd).resolve() if isinstance(cwd, str) else Path.cwd().resolve()


def relative_path(path_value: str, root: Path) -> str:
    """Chemin relatif à la racine, en séparateurs « / »."""
    path = Path(path_value)
    if not path.is_absolute():
        path = root / path
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def pre_tool_output(decision: Decision) -> dict[str, Any]:
    """Réponse d'un hook PreToolUse."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision.permission,
            "permissionDecisionReason": decision.reason,
        }
    }


def run(label: str, args: list[str], cwd: Path, timeout_s: int = 600) -> CommandResult:
    """Lance une commande et capture sa sortie."""
    try:
        completed = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
            check=False,
            shell=os.name == "nt",
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return CommandResult(label, 1, str(exc))
    return CommandResult(label, completed.returncode, completed.stdout + completed.stderr)


def tail(text: str, lines: int = 40) -> str:
    """Dernières lignes d'un texte."""
    return "\n".join(text.strip().splitlines()[-lines:])


def audit(event: Event, outcome: str, detail: str = "") -> None:
    """Ajoute une ligne au journal d'audit local des agents."""
    root = project_dir(event)
    log_dir = root / ".claude" / "logs"
    tool_input = event.get("tool_input")
    target = ""
    if isinstance(tool_input, dict):
        target = str(tool_input.get("command") or tool_input.get("file_path") or "")[:200]
    record = {
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "session": event.get("session_id"),
        "agent": event.get("agent_type") or "main",
        "event": event.get("hook_event_name"),
        "tool": event.get("tool_name"),
        "target": target,
        "outcome": outcome,
        "detail": detail[:300],
    }
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        with (log_dir / "audit.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        return
