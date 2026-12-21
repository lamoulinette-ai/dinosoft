import json
from pathlib import Path

import pytest

from dinosoft.errors import ErrorCode

I18N = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n"


@pytest.mark.parametrize("locale", ["fr-FR", "en-US"])
def test_every_error_code_is_translated(locale: str) -> None:
    messages = json.loads((I18N / f"{locale}.json").read_text("utf-8"))["errors"]
    for code in ErrorCode:
        node: object = messages
        for part in code.value.split("."):
            assert isinstance(node, dict), code
            node = node.get(part)
        assert isinstance(node, str), f"{locale}: errors.{code.value}"
