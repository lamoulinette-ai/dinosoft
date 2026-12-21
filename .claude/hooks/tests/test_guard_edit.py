import pytest
from guard_edit import decide

FAKE_PRIVATE_KEY = "-----BEGIN RSA " + "PRIVATE KEY-----"
FAKE_AWS_KEY = "AKIA" + "ABCDEFGHIJKLMNOP"
FAKE_API_KEY = "abcdefghij" + "klmnopqrstuv"
FAKE_GITHUB_TOKEN = "ghp_" + "a" * 36


def test_env_files_are_denied() -> None:
    decision = decide("Write", {"content": "X=1"}, "backend/.env")
    assert decision is not None
    assert decision.permission == "deny"


@pytest.mark.parametrize(
    "content",
    [
        FAKE_PRIVATE_KEY,
        f"key = '{FAKE_AWS_KEY}'",
        f'API_KEY = "{FAKE_API_KEY}"',
        f"token: '{FAKE_GITHUB_TOKEN}'",
    ],
)
def test_secrets_are_denied(content: str) -> None:
    decision = decide("Write", {"content": content}, "backend/src/dinosoft/settings.py")
    assert decision is not None
    assert decision.permission == "deny"


def test_coverage_threshold_cannot_go_down() -> None:
    edit = {"old_string": "fail_under = 90", "new_string": "fail_under = 80"}
    decision = decide("Edit", edit, "backend/pyproject.toml")
    assert decision is not None
    assert decision.permission == "deny"


def test_coverage_threshold_can_go_up() -> None:
    edit = {"old_string": "fail_under = 90", "new_string": "fail_under = 95"}
    assert decide("Edit", edit, "backend/pyproject.toml") is None


@pytest.mark.parametrize(
    "path",
    [
        "backend/src/dinosoft/machine/grbl.py",
        "backend/src/dinosoft/cam/gcode.py",
    ],
)
def test_machine_safety_zone_requires_approval(path: str) -> None:
    decision = decide("Edit", {"new_string": "x = 1"}, path)
    assert decision is not None
    assert decision.permission == "ask"
    assert "essai à vide" in decision.reason


@pytest.mark.parametrize(
    "path", [".claude/settings.json", ".claude/hooks/guard_bash.py", ".github/workflows/ci.yml"]
)
def test_harness_files_require_approval(path: str) -> None:
    decision = decide("Edit", {"new_string": "x"}, path)
    assert decision is not None
    assert decision.permission == "ask"


def test_multi_edit_content_is_scanned() -> None:
    edits = {"edits": [{"new_string": "ok"}, {"new_string": "-----BEGIN " + "PRIVATE KEY-----"}]}
    decision = decide("MultiEdit", edits, "frontend/src/App.vue")
    assert decision is not None
    assert decision.permission == "deny"


@pytest.mark.parametrize(
    "path", ["backend/src/dinosoft/cam/facing.py", "frontend/src/pages/StepPage.vue", "lessons.md"]
)
def test_ordinary_files_are_allowed(path: str) -> None:
    assert decide("Edit", {"new_string": "x = 1"}, path) is None
