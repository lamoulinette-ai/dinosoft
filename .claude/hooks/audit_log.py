"""Hook PostToolUse : consigne chaque appel d'outil dans le journal d'audit local."""

import sys

from _hooklib import audit, read_event


def main() -> int:
    """Point d'entrée du hook."""
    audit(read_event(), "done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
