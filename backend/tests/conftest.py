from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dinosoft.api.app import create_app
from dinosoft.cam.defaults import MachiningDefaults, load_machining_defaults
from dinosoft.machine.profile import MachineProfile, profile_from_fluidnc_config
from dinosoft.materials.library import MaterialLibrary, load_builtin_library
from dinosoft.recipe.models import Stock, Tool
from dinosoft.settings import Settings

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fluidnc_yaml() -> str:
    return (FIXTURES / "fluidnc_example.yaml").read_text("utf-8")


@pytest.fixture
def profile(fluidnc_yaml: str) -> MachineProfile:
    return profile_from_fluidnc_config(fluidnc_yaml, profile_id="test-machine")


@pytest.fixture
def library() -> MaterialLibrary:
    return load_builtin_library()


@pytest.fixture
def flat_6mm() -> Tool:
    return Tool(id="flat-6", kind="flat", diameter=6, flutes=2, flute_length=20, stickout=30)


@pytest.fixture
def pine_block() -> Stock:
    return Stock(x=200, y=100, z=20, material_id="wood.pine")


@pytest.fixture
def machining() -> MachiningDefaults:
    return load_machining_defaults()


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.fixture
def client(data_dir: Path) -> TestClient:
    return TestClient(create_app(Settings(data_dir=data_dir)))
