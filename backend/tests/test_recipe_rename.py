from typing import Any

import pytest
from fastapi.testclient import TestClient


def _new_recipe(client: TestClient) -> str:
    response = client.post(
        "/api/recipes", json={"name": "support", "machine_profile_id": "example"}
    )
    recipe_id: str = response.json()["id"]
    return recipe_id


def _rename(client: TestClient, recipe_id: str, name: Any) -> Any:
    return client.put(f"/api/recipes/{recipe_id}/name", json={"name": name})


def test_rename_saves_the_cleaned_name(client: TestClient) -> None:
    recipe_id = _new_recipe(client)

    response = _rename(client, recipe_id, "  Boîte\u202e à\u0007 outils \t")

    assert response.status_code == 200
    assert response.json()["recipe"]["name"] == "Boîte à outils"
    assert client.get(f"/api/recipes/{recipe_id}").json()["recipe"]["name"] == "Boîte à outils"
    assert client.get("/api/recipes").json()[0]["name"] == "Boîte à outils"


def test_name_of_120_characters_is_accepted(client: TestClient) -> None:
    response = _rename(client, _new_recipe(client), "x" * 120 + "  ")
    assert response.json()["recipe"]["name"] == "x" * 120


@pytest.mark.parametrize(
    ("name", "error_type"),
    [
        ("", "string_too_short"),
        (" \u200b\u202e\n ", "string_too_short"),
        ("x" * 121, "string_too_long"),
        (12, "string_type"),
    ],
)
def test_invalid_names_are_refused_and_the_name_kept(
    client: TestClient, name: Any, error_type: str
) -> None:
    recipe_id = _new_recipe(client)

    response = _rename(client, recipe_id, name)

    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == error_type
    assert client.get(f"/api/recipes/{recipe_id}").json()["recipe"]["name"] == "support"


def test_renaming_an_unknown_recipe_is_refused(client: TestClient) -> None:
    response = _rename(client, "0" * 32, "plaque")
    assert response.status_code == 422
    assert response.json() == {"code": "recipe.not_found", "params": {"recipe_id": "0" * 32}}
