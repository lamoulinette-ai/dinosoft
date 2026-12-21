from typing import Any

import pytest
from fastapi.testclient import TestClient

from dinosoft.cam.defaults import StockLimits
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.geometry import Axes
from dinosoft.recipe.checks import check_stock
from dinosoft.recipe.models import Stock

PINE = {"x": 300, "y": 200, "z": 18, "material_id": "wood.pine"}


def _new_recipe(client: TestClient) -> str:
    response = client.post(
        "/api/recipes", json={"name": "support", "machine_profile_id": "example"}
    )
    assert response.status_code == 200
    recipe_id: str = response.json()["id"]
    return recipe_id


def _put_stock(client: TestClient, recipe_id: str, stock: dict[str, Any]) -> Any:
    return client.put(f"/api/recipes/{recipe_id}/stock", json={"stock": stock})


def test_stock_within_travel_is_saved_and_read_back(client: TestClient) -> None:
    recipe_id = _new_recipe(client)
    response = client.put(
        f"/api/recipes/{recipe_id}/stock",
        json={"stock": PINE, "work_zero": {"x": "center", "y": "center", "z": "top"}},
    )
    assert response.status_code == 200
    recipe = client.get(f"/api/recipes/{recipe_id}").json()["recipe"]
    assert recipe["stock"] == {"kind": "block", **PINE}
    assert recipe["work_zero"] == {"x": "center", "y": "center", "z": "top"}
    assert [s["id"] for s in client.get("/api/recipes").json()] == [recipe_id]


def test_stock_too_long_in_y_reports_axis_and_exact_excess(client: TestClient) -> None:
    recipe_id = _new_recipe(client)
    response = _put_stock(client, recipe_id, {**PINE, "y": 435})
    assert response.status_code == 422
    assert response.json() == {
        "code": "stock.exceeds_travel",
        "params": {"axis": "y", "excess_mm": 35},
    }
    assert client.get(f"/api/recipes/{recipe_id}").json()["recipe"]["stock"] is None


def test_unknown_material_is_refused(client: TestClient) -> None:
    response = _put_stock(client, _new_recipe(client), {**PINE, "material_id": "wood.balsa"})
    assert response.json()["code"] == "material.unknown"


def test_unknown_recipe_and_profile_are_refused(client: TestClient) -> None:
    assert _put_stock(client, "0" * 32, PINE).json()["code"] == "recipe.not_found"
    response = client.post("/api/recipes", json={"name": "x", "machine_profile_id": "absent"})
    assert response.json()["code"] == "profile.not_found"


def test_imported_profile_is_listed_and_active(client: TestClient, fluidnc_yaml: str) -> None:
    assert client.get("/api/machine/profiles").json()["active_is_example"] is True
    response = client.post(
        "/api/machine/profiles/fluidnc",
        json={"profile_id": "fablab", "config_yaml": fluidnc_yaml},
    )
    assert response.status_code == 200
    listing = client.get("/api/machine/profiles").json()
    assert listing["active_id"] == "fablab"
    assert [p["id"] for p in listing["profiles"]] == ["example", "fablab"]

    back = client.put("/api/machine/profiles/active", json={"profile_id": "example"})
    assert back.json()["active_is_example"] is True
    missing = client.put("/api/machine/profiles/active", json={"profile_id": "absent"})
    assert missing.json()["code"] == "profile.not_found"


LIMITS = StockLimits(min_dimension_mm=1.0)
TRAVEL = Axes(x=600, y=400, z=100)


@pytest.mark.parametrize(
    ("stock", "code", "params"),
    [
        (
            Stock(x=600.25, y=10, z=10, material_id="m"),
            ErrorCode.STOCK_EXCEEDS_TRAVEL,
            {"axis": "x", "excess_mm": 0.25},
        ),
        (
            Stock(x=10, y=10, z=120, material_id="m"),
            ErrorCode.STOCK_EXCEEDS_TRAVEL,
            {"axis": "z", "excess_mm": 20},
        ),
        (
            Stock(x=10, y=0.5, z=10, material_id="m"),
            ErrorCode.STOCK_BELOW_MINIMUM,
            {"axis": "y", "min_mm": 1.0},
        ),
    ],
)
def test_check_stock(stock: Stock, code: ErrorCode, params: dict[str, object]) -> None:
    with pytest.raises(DinosoftError) as caught:
        check_stock(stock, TRAVEL, LIMITS)
    assert caught.value.code is code
    assert caught.value.params == params


def test_check_stock_accepts_a_stock_exactly_at_travel() -> None:
    check_stock(Stock(x=600, y=400, z=100, material_id="m"), TRAVEL, LIMITS)
