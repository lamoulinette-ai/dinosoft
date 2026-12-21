"""Lance mypy en mode strict sur les hooks Claude Code et les scripts du dépôt."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    """Renvoie le code de sortie de mypy."""
    hooks = ROOT / ".claude" / "hooks"
    targets = [
        *sorted(hooks.glob("*.py")),
        *sorted((hooks / "tests").glob("*.py")),
        *sorted((ROOT / "scripts").glob("*.py")),
    ]
    env = {**os.environ, "MYPYPATH": str(hooks)}
    command = [sys.executable, "-m", "mypy", "--strict", "--python-version", "3.12"]
    return subprocess.run([*command, *map(str, targets)], env=env, check=False).returncode


if __name__ == "__main__":
    sys.exit(main())
