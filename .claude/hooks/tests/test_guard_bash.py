import pytest
from guard_bash import decide


@pytest.mark.parametrize(
    "command",
    [
        "rm -rf frontend/dist",
        "ls ; rm notes.txt",
        "Remove-Item .\\old.py",
        "del build.log",
        "git push origin main",
        "git reset --hard HEAD~1",
        "git clean -fd",
        "git branch -D feat/x",
        "git commit --no-verify -m 'x'",
        "git rebase main --force",
        "curl https://example.com",
        "wget http://x",
        "cat backend/.env",
        "Get-Content .env.local",
    ],
)
def test_dangerous_commands_are_denied(command: str) -> None:
    decision = decide(command)
    assert decision is not None
    assert decision.permission == "deny"


@pytest.mark.parametrize(
    "command",
    [
        "uv run ruff check .",
        "uv run pytest -q",
        "npm run lint:check",
        "git status --porcelain",
        "git diff --stat",
        "mv old.py _to_delete/old.py",
        "python scripts/check_file_sizes.py",
        "npm run format",
        "git log --oneline -5",
    ],
)
def test_ordinary_commands_are_allowed(command: str) -> None:
    assert decide(command) is None


def test_deletion_message_points_to_to_delete() -> None:
    decision = decide("rm a.txt")
    assert decision is not None
    assert "_to_delete" in decision.reason
