import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from starlette.exceptions import HTTPException

import dinosoft.part.cache as cache_module
from dinosoft.api.multipart_errors import part_upload_http_error
from drawings import SVG_MM

PINE = {"x": 300, "y": 200, "z": 18, "material_id": "wood.pine"}


def _new_recipe(client: TestClient) -> str:
    response = client.post("/api/recipes", json={"name": "plaque", "machine_profile_id": "example"})
    recipe_id: str = response.json()["id"]
    return recipe_id


def _upload(client: TestClient, recipe_id: str, name: str = "piece.svg") -> Any:
    return client.post(
        f"/api/recipes/{recipe_id}/part", files={"file": (name, SVG_MM.encode("utf-8"))}
    )


def _part_files(data_dir: Path) -> list[Path]:
    return sorted((data_dir / "parts").glob("*"))


def test_removing_the_part_deletes_its_file_and_frees_the_stock(
    client: TestClient, data_dir: Path
) -> None:
    recipe_id = _new_recipe(client)
    assert _upload(client, recipe_id).status_code == 200
    assert _part_files(data_dir) == [data_dir / "parts" / f"{recipe_id}.svg"]

    response = client.delete(f"/api/recipes/{recipe_id}/part")

    assert response.status_code == 200
    assert response.json()["id"] == recipe_id
    assert response.json()["recipe"]["part"] is None
    assert _part_files(data_dir) == []
    assert client.get(f"/api/recipes/{recipe_id}/part").json() is None
    summary = client.get("/api/recipes").json()[0]
    assert (summary["has_stock"], summary["has_part"]) == (False, False)
    tiny = {**PINE, "x": 10, "y": 10}
    assert client.put(f"/api/recipes/{recipe_id}/stock", json={"stock": tiny}).status_code == 200


def test_removed_part_is_forgotten_by_the_geometry_cache(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id)
    client.delete(f"/api/recipes/{recipe_id}/part")
    reads: list[Path] = []
    real_read = cache_module.read_part

    def counting_read(path: Path, *args: Any) -> Any:
        reads.append(path)
        return real_read(path, *args)

    monkeypatch.setattr(cache_module, "read_part", counting_read)
    _upload(client, recipe_id)

    assert client.get(f"/api/recipes/{recipe_id}/part").status_code == 200
    assert reads == []


def test_part_with_a_missing_file_can_still_be_removed(client: TestClient, data_dir: Path) -> None:
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id)
    (data_dir / "parts" / f"{recipe_id}.svg").unlink()
    assert client.get(f"/api/recipes/{recipe_id}/part").json()["code"] == "part.unreadable"

    response = client.delete(f"/api/recipes/{recipe_id}/part")

    assert response.status_code == 200
    assert response.json()["recipe"]["part"] is None


def test_part_with_an_unreadable_file_can_still_be_removed(
    client: TestClient, data_dir: Path
) -> None:
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id)
    (data_dir / "parts" / f"{recipe_id}.svg").write_text("<svg", "utf-8")

    response = client.delete(f"/api/recipes/{recipe_id}/part")

    assert response.status_code == 200
    assert _part_files(data_dir) == []


def test_removing_a_missing_part_or_recipe_is_refused(client: TestClient) -> None:
    recipe_id = _new_recipe(client)
    response = client.delete(f"/api/recipes/{recipe_id}/part")
    assert response.status_code == 422
    assert response.json() == {"code": "part.not_found", "params": {}}

    unknown = client.delete(f"/api/recipes/{'0' * 32}/part")
    assert unknown.json() == {"code": "recipe.not_found", "params": {"recipe_id": "0" * 32}}


def test_unreadable_multipart_body_is_reported_as_unreadable(client: TestClient) -> None:
    recipe_id = _new_recipe(client)

    response = client.post(
        f"/api/recipes/{recipe_id}/part",
        content=b"garbage",
        headers={"content-type": "multipart/form-data; boundary=x"},
    )

    assert response.status_code == 422
    assert response.json() == {"code": "part.unreadable", "params": {}}


def _request(method: str, path: str) -> Request:
    return Request({"type": "http", "method": method, "path": path, "headers": []})


@pytest.mark.parametrize(
    ("method", "path"),
    [("POST", "/api/recipes/" + "0" * 32), ("PUT", f"/api/recipes/{'0' * 32}/part")],
)
def test_bad_requests_outside_the_part_upload_keep_the_standard_response(
    method: str, path: str
) -> None:
    error = HTTPException(status_code=400, detail="Invalid multipart data.")

    response = asyncio.run(part_upload_http_error(_request(method, path), error))

    assert response.status_code == 400
    assert json.loads(bytes(response.body)) == {"detail": "Invalid multipart data."}


def test_other_errors_on_the_part_upload_keep_the_standard_response(client: TestClient) -> None:
    missing = client.get("/api/absent")
    assert (missing.status_code, missing.json()) == (404, {"detail": "Not Found"})
    assert client.patch(f"/api/recipes/{_new_recipe(client)}/part").status_code == 405
    with pytest.raises(ValueError, match="hors HTTP"):
        asyncio.run(part_upload_http_error(_request("POST", "/x"), ValueError("hors HTTP")))
