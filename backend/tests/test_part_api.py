from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import dinosoft.api.app as app_module
from dinosoft.api.app import create_app
from dinosoft.api.part_routes import stored_geometry
from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.cache import GeometryCache
from dinosoft.recipe.models import PartSource
from dinosoft.settings import Settings
from dinosoft.storage import PartFileStore
from drawings import INSUNITS_MM, SVG_MM, SVG_WITHOUT_SHAPE, write_dxf

PINE = {"x": 300, "y": 200, "z": 18, "material_id": "wood.pine"}
CENTRED = {"offset_x_mm": 100, "offset_y_mm": 75, "rotation_deg": 0, "margin_mm": None}


def _new_recipe(client: TestClient) -> str:
    response = client.post("/api/recipes", json={"name": "plaque", "machine_profile_id": "example"})
    recipe_id: str = response.json()["id"]
    return recipe_id


def _upload(client: TestClient, recipe_id: str, name: str, content: bytes) -> Any:
    return client.post(f"/api/recipes/{recipe_id}/part", files={"file": (name, content)})


def _put_stock(client: TestClient, recipe_id: str, **changes: float) -> Any:
    return client.put(f"/api/recipes/{recipe_id}/stock", json={"stock": {**PINE, **changes}})


def _put_placement(client: TestClient, recipe_id: str, placement: dict[str, Any] | None) -> Any:
    return client.put(f"/api/recipes/{recipe_id}/part/placement", json={"placement": placement})


def _error(response: Any) -> dict[str, Any]:
    assert response.status_code == 422
    body: dict[str, Any] = response.json()
    return body


def test_part_imported_before_the_stock_is_centred_once_the_stock_is_known(
    client: TestClient, data_dir: Path
) -> None:
    recipe_id = _new_recipe(client)
    assert client.get(f"/api/recipes/{recipe_id}/part").json() is None

    response = _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    assert response.status_code == 200
    view = response.json()
    assert view["file_name"] == "plaque.svg"
    assert view["format"] == "svg"
    assert view["placement"] is None
    assert view["effective_placement"] is None
    box = view["geometry"]["bounding_box"]
    assert box["max_x"] == pytest.approx(100, abs=0.05)
    assert box["max_y"] == pytest.approx(50, abs=0.05)

    part = client.get(f"/api/recipes/{recipe_id}").json()["recipe"]["part"]
    assert part["path"] == f"parts/{recipe_id}.svg"
    assert (data_dir / "parts" / f"{recipe_id}.svg").read_bytes() == SVG_MM.encode()

    assert _put_stock(client, recipe_id).status_code == 200
    view = client.get(f"/api/recipes/{recipe_id}/part").json()
    assert view["placement"] is None
    assert view["effective_placement"]["offset_x_mm"] == pytest.approx(100, abs=0.05)
    assert view["effective_placement"]["offset_y_mm"] == pytest.approx(75, abs=0.05)
    assert view["geometry"] == response.json()["geometry"]


def test_new_drawing_replaces_the_previous_one(client: TestClient, tmp_path: Path) -> None:
    recipe_id = _new_recipe(client)
    _put_stock(client, recipe_id)
    _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    _put_placement(client, recipe_id, {"offset_x_mm": 10, "offset_y_mm": 10})

    dxf = write_dxf(tmp_path, INSUNITS_MM).read_bytes()
    view = _upload(client, recipe_id, "C:\\dessins\\PLAQUE.DXF", dxf).json()
    assert view["file_name"] == "PLAQUE.DXF"
    assert view["format"] == "dxf"
    assert view["placement"] is None
    assert view["effective_placement"] == CENTRED
    parts_dir = tmp_path / "data" / "parts"
    assert sorted(p.name for p in parts_dir.iterdir()) == [f"{recipe_id}.dxf"]


def test_placement_is_saved_then_reset_to_centring(client: TestClient, tmp_path: Path) -> None:
    recipe_id = _new_recipe(client)
    _put_stock(client, recipe_id)
    _upload(client, recipe_id, "plaque.dxf", write_dxf(tmp_path, INSUNITS_MM).read_bytes())
    chosen = {"offset_x_mm": 5, "offset_y_mm": 5, "rotation_deg": 90, "margin_mm": 1}
    view = _put_placement(client, recipe_id, chosen).json()
    assert view["placement"] == chosen
    assert view["effective_placement"] == chosen
    assert view["geometry"]["bounding_box"]["max_x"] == 100
    assert client.get(f"/api/recipes/{recipe_id}/part").json()["placement"] == chosen

    view = _put_placement(client, recipe_id, None).json()
    assert view["placement"] is None
    assert view["effective_placement"] == CENTRED


def test_placement_outside_the_stock_is_refused(client: TestClient, tmp_path: Path) -> None:
    recipe_id = _new_recipe(client)
    _put_stock(client, recipe_id)
    _upload(client, recipe_id, "plaque.dxf", write_dxf(tmp_path, INSUNITS_MM).read_bytes())
    response = _put_placement(client, recipe_id, {"offset_x_mm": 250, "offset_y_mm": 10})
    assert _error(response) == {
        "code": "part.exceeds_stock",
        "params": {"axis": "x", "excess_mm": 52},
    }
    assert client.get(f"/api/recipes/{recipe_id}/part").json()["placement"] is None


def test_placement_without_stock_is_saved_unchecked(client: TestClient, tmp_path: Path) -> None:
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id, "plaque.dxf", write_dxf(tmp_path, INSUNITS_MM).read_bytes())
    view = _put_placement(client, recipe_id, {"offset_x_mm": 900, "offset_y_mm": 0}).json()
    assert view["placement"]["offset_x_mm"] == 900
    assert view["effective_placement"] is None


def test_stock_smaller_than_the_part_is_refused_and_not_saved(
    client: TestClient, tmp_path: Path
) -> None:
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id, "plaque.dxf", write_dxf(tmp_path, INSUNITS_MM).read_bytes())
    assert _error(_put_stock(client, recipe_id, x=100)) == {
        "code": "part.exceeds_stock",
        "params": {"axis": "x", "excess_mm": 2},
    }
    assert _error(_put_stock(client, recipe_id, y=51))["params"] == {"axis": "y", "excess_mm": 1.5}
    assert client.get(f"/api/recipes/{recipe_id}").json()["recipe"]["stock"] is None


def test_chosen_placement_is_checked_again_when_the_stock_changes(
    client: TestClient, tmp_path: Path
) -> None:
    recipe_id = _new_recipe(client)
    _put_stock(client, recipe_id)
    _upload(client, recipe_id, "plaque.dxf", write_dxf(tmp_path, INSUNITS_MM).read_bytes())
    _put_placement(client, recipe_id, {"offset_x_mm": 5, "offset_y_mm": 5, "rotation_deg": 90})
    assert _put_stock(client, recipe_id, x=60, y=120).status_code == 200
    assert _error(_put_stock(client, recipe_id, x=60, y=100))["params"] == {
        "axis": "y",
        "excess_mm": 7,
    }
    assert client.get(f"/api/recipes/{recipe_id}").json()["recipe"]["stock"]["y"] == 120


@pytest.mark.parametrize(
    ("name", "content", "error"),
    [
        (
            "photo.PNG",
            b"\x89PNG",
            {"code": "part.unsupported_format", "params": {"extension": ".png"}},
        ),
        ("vide.svg", SVG_WITHOUT_SHAPE.encode(), {"code": "part.empty", "params": {}}),
        ("abime.svg", SVG_MM.encode()[:60], {"code": "part.unreadable", "params": {}}),
        ("abime.dxf", b"0\nSECTION\n2\nHEADER\n", {"code": "part.unreadable", "params": {}}),
    ],
)
def test_bad_drawings_are_refused_without_leaving_files(
    client: TestClient, data_dir: Path, name: str, content: bytes, error: dict[str, Any]
) -> None:
    recipe_id = _new_recipe(client)
    assert _error(_upload(client, recipe_id, name, content)) == error
    assert client.get(f"/api/recipes/{recipe_id}/part").json() is None
    parts_dir = data_dir / "parts"
    assert not parts_dir.exists() or list(parts_dir.iterdir()) == []


def test_file_over_the_size_limit_is_refused(
    monkeypatch: pytest.MonkeyPatch, machining: MachiningDefaults, data_dir: Path
) -> None:
    small = machining.part_import.model_copy(update={"max_file_mb": 0.001})
    limited = machining.model_copy(update={"part_import": small})
    monkeypatch.setattr(app_module, "load_machining_defaults", lambda: limited)
    client = TestClient(create_app(Settings(data_dir=data_dir)))
    recipe_id = _new_recipe(client)
    response = _upload(client, recipe_id, "gros.svg", SVG_MM.encode() + b" " * 2000)
    assert _error(response) == {"code": "part.too_large", "params": {"max_mb": 0.001}}
    assert list((data_dir / "parts").iterdir()) == []


def test_unknown_recipe_and_missing_part_are_reported(client: TestClient, data_dir: Path) -> None:
    unknown = "0" * 32
    assert _error(_upload(client, unknown, "a.svg", SVG_MM.encode()))["code"] == "recipe.not_found"
    assert _error(client.get(f"/api/recipes/{unknown}/part"))["code"] == "recipe.not_found"
    recipe_id = _new_recipe(client)
    assert _error(_put_placement(client, recipe_id, None))["code"] == "part.not_found"

    _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    (data_dir / "parts" / f"{recipe_id}.svg").unlink()
    assert _error(client.get(f"/api/recipes/{recipe_id}/part"))["code"] == "part.unreadable"


@pytest.mark.parametrize(
    ("source", "code"),
    [
        (PartSource(format="svg", path="../recipes/x.json"), ErrorCode.PART_UNREADABLE),
        (PartSource(format="svg"), ErrorCode.PART_UNREADABLE),
        (PartSource(format="stl", path="parts/x.stl"), ErrorCode.PART_UNSUPPORTED_FORMAT),
    ],
)
def test_stored_geometry_refuses_unusable_sources(
    data_dir: Path, machining: MachiningDefaults, source: PartSource, code: ErrorCode
) -> None:
    with pytest.raises(DinosoftError) as caught:
        stored_geometry(PartFileStore(data_dir), GeometryCache(), source, machining.part_import)
    assert caught.value.code is code


def test_failed_write_leaves_no_staged_file(data_dir: Path) -> None:
    store = PartFileStore(data_dir)

    def failing(_: object) -> None:
        raise OSError("disque plein")

    with pytest.raises(OSError, match="disque plein"):
        store.stage(failing)
    assert list((data_dir / "parts").iterdir()) == []


def test_drawing_too_big_for_the_entered_stock_is_refused_at_import(
    client: TestClient, data_dir: Path
) -> None:
    recipe_id = _new_recipe(client)
    assert _put_stock(client, recipe_id, x=80, y=200).status_code == 200
    response = _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    assert _error(response) == {
        "code": "part.exceeds_stock",
        "params": {"axis": "x", "excess_mm": 12},
    }
    assert client.get(f"/api/recipes/{recipe_id}/part").json() is None
    assert not any((data_dir / "parts").glob("*"))
