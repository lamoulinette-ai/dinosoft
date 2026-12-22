import asyncio
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from starlette.types import Message, Scope

import dinosoft.api.app as app_module
import dinosoft.api.part_routes as part_routes
import dinosoft.part.cache as cache_module
import dinosoft.storage.recipes as recipes_module
from dinosoft.api.app import create_app
from dinosoft.api.part_routes import clean_file_name
from dinosoft.api.upload_limit import UploadLimitMiddleware, max_upload_bytes
from dinosoft.api.validation import finite_json
from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.settings import Settings
from drawings import INSUNITS_MM, SVG_MM, write_dxf, write_svg

PINE = {"x": 300, "y": 200, "z": 18, "material_id": "wood.pine"}
JSON = {"content-type": "application/json"}


def _new_recipe(client: TestClient) -> str:
    response = client.post("/api/recipes", json={"name": "plaque", "machine_profile_id": "example"})
    recipe_id: str = response.json()["id"]
    return recipe_id


def _upload(client: TestClient, recipe_id: str, name: str, content: bytes) -> Any:
    return client.post(f"/api/recipes/{recipe_id}/part", files={"file": (name, content)})


def _limited_client(
    monkeypatch: pytest.MonkeyPatch, machining: MachiningDefaults, data_dir: Path
) -> TestClient:
    small = machining.part_import.model_copy(update={"max_file_mb": 0.01, "upload_overhead_kb": 1})
    limited = machining.model_copy(update={"part_import": small})
    monkeypatch.setattr(app_module, "load_machining_defaults", lambda: limited)
    return TestClient(create_app(Settings(data_dir=data_dir)))


def test_non_finite_numbers_are_refused_and_the_recipe_stays_readable(
    client: TestClient,
) -> None:
    recipe_id = _new_recipe(client)
    response = client.put(
        f"/api/recipes/{recipe_id}/stock",
        content='{"stock": {"x": Infinity, "y": 10, "z": 10, "material_id": "wood.pine"}}',
        headers=JSON,
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["type"] == "finite_number"
    assert response.json()["detail"][0]["input"] == "inf"

    client.put(f"/api/recipes/{recipe_id}/stock", json={"stock": PINE})
    _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    response = client.put(
        f"/api/recipes/{recipe_id}/part/placement",
        content='{"placement": {"offset_x_mm": NaN, "offset_y_mm": 10}}',
        headers=JSON,
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "placement", "offset_x_mm"]
    stored = client.get(f"/api/recipes/{recipe_id}")
    assert stored.status_code == 200
    assert stored.json()["recipe"]["part"]["placement"] is None


def test_finite_json_replaces_only_non_finite_numbers() -> None:
    value = {"a": [float("nan"), 1.5, (float("-inf"),)], "b": "x"}
    assert finite_json(value) == {"a": ["nan", 1.5, ["-inf"]], "b": "x"}


def test_drawing_is_parsed_again_only_when_its_file_changes(
    monkeypatch: pytest.MonkeyPatch, client: TestClient, data_dir: Path
) -> None:
    calls: list[Path] = []
    real_read = cache_module.read_part

    def counting_read(*args: Any) -> Any:
        calls.append(args[0])
        return real_read(*args)

    monkeypatch.setattr(cache_module, "read_part", counting_read)
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    part_url = f"/api/recipes/{recipe_id}/part"
    assert client.get(part_url).status_code == 200
    assert client.get(part_url).status_code == 200
    client.put(f"/api/recipes/{recipe_id}/stock", json={"stock": PINE})
    client.put(f"{part_url}/placement", json={"placement": {"offset_x_mm": 9, "offset_y_mm": 9}})
    assert calls == []

    smaller = SVG_MM.replace('width="100"', 'width="80"')
    write_svg(data_dir / "parts", smaller, name=f"{recipe_id}.svg")
    first = client.get(part_url).json()
    second = client.get(part_url).json()
    assert len(calls) == 1
    assert first == second
    assert first["geometry"]["bounding_box"]["max_x"] == pytest.approx(80, abs=0.05)


def test_cache_forgets_the_least_recently_used_drawing(
    tmp_path: Path, machining: MachiningDefaults, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[Path] = []
    real_read = cache_module.read_part

    def counting_read(*args: Any) -> Any:
        calls.append(args[0])
        return real_read(*args)

    monkeypatch.setattr(cache_module, "read_part", counting_read)
    cache = cache_module.GeometryCache(max_entries=1)
    first = write_svg(tmp_path, SVG_MM, name="a.svg")
    second = write_svg(tmp_path, SVG_MM, name="b.svg")
    defaults = machining.part_import
    for path in (first, first, second, first):
        cache.read(path, "svg", defaults)
    assert calls == [first, second, first]
    cache.forget(first)
    cache.read(first, "svg", defaults)
    assert calls == [first, second, first, first]


def test_declared_size_over_the_limit_is_refused_before_reading_the_body(
    monkeypatch: pytest.MonkeyPatch, machining: MachiningDefaults, data_dir: Path
) -> None:
    client = _limited_client(monkeypatch, machining, data_dir)
    recipe_id = _new_recipe(client)
    response = client.post(
        f"/api/recipes/{recipe_id}/part",
        content=b"x",
        headers={"content-type": "multipart/form-data; boundary=b", "content-length": "99999999"},
    )
    assert response.status_code == 422
    assert response.json() == {"code": "part.too_large", "params": {"max_mb": 0.01}}

    defaults = machining.part_import
    scope: Scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/recipes/abc/part",
        "headers": [(b"content-length", str(max_upload_bytes(defaults) + 1).encode())],
    }
    sent: list[Message] = []

    async def unreachable(*_: Any) -> Any:
        raise AssertionError

    async def send(message: Message) -> None:
        sent.append(message)

    asyncio.run(UploadLimitMiddleware(unreachable, defaults)(scope, unreachable, send))
    assert sent[0]["status"] == 422


def test_streamed_body_over_the_limit_is_cut_off(
    monkeypatch: pytest.MonkeyPatch, machining: MachiningDefaults, data_dir: Path
) -> None:
    client = _limited_client(monkeypatch, machining, data_dir)
    recipe_id = _new_recipe(client)
    boundary = "b0undary"
    head = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="a.svg"\r\n'
        "Content-Type: image/svg+xml\r\n\r\n"
    ).encode()

    def never_copied(*_: Any) -> None:
        raise AssertionError

    monkeypatch.setattr(part_routes, "copy_limited", never_copied)

    def body() -> Iterator[bytes]:
        yield head
        for _ in range(100):
            yield b" " * 4096
        yield f"\r\n--{boundary}--\r\n".encode()

    response = client.post(
        f"/api/recipes/{recipe_id}/part",
        content=body(),
        headers={"content-type": f"multipart/form-data; boundary={boundary}"},
    )
    assert response.status_code == 422
    assert response.json() == {"code": "part.too_large", "params": {"max_mb": 0.01}}
    assert client.get(f"/api/recipes/{recipe_id}/part").json() is None
    assert not (data_dir / "parts").exists() or list((data_dir / "parts").iterdir()) == []


def _run_middleware(
    defaults: Any, path: str, headers: list[tuple[bytes, bytes]], chunks: list[bytes]
) -> tuple[list[Message], int]:
    """Passe un envoi en morceaux au middleware ; renvoie les messages émis et les morceaux lus."""
    scope: Scope = {"type": "http", "method": "POST", "path": path, "headers": headers}
    pending = list(chunks)
    sent: list[Message] = []

    async def receive() -> Message:
        chunk = pending.pop(0)
        return {"type": "http.request", "body": chunk, "more_body": bool(pending)}

    async def send(message: Message) -> None:
        sent.append(message)

    async def app(_: Scope, app_receive: Any, app_send: Any) -> None:
        while (await app_receive())["type"] == "http.request" and pending:
            pass
        await app_send({"type": "http.response.start", "status": 200, "headers": []})
        await app_send({"type": "http.response.body", "body": b"ok"})

    asyncio.run(UploadLimitMiddleware(app, defaults)(scope, receive, send))
    return sent, len(chunks) - len(pending)


def test_middleware_stops_reading_once_the_limit_is_passed(machining: MachiningDefaults) -> None:
    defaults = machining.part_import.model_copy(
        update={"max_file_mb": 0.001, "upload_overhead_kb": 0}
    )
    chunk = b"x" * 600
    sent, read = _run_middleware(
        defaults, "/api/recipes/abc/part", [(b"content-length", b"oops")], [chunk] * 10
    )
    assert read == 2
    assert [message["type"] for message in sent] == ["http.response.start", "http.response.body"]
    assert sent[0]["status"] == 422

    sent, read = _run_middleware(defaults, "/api/recipes/abc/part", [], [chunk])
    assert sent[0]["status"] == 200
    sent, read = _run_middleware(defaults, "/api/recipes", [], [chunk] * 10)
    assert (sent[0]["status"], read) == (200, 10)


def test_placement_during_an_import_leaves_a_consistent_recipe(
    monkeypatch: pytest.MonkeyPatch, client: TestClient, data_dir: Path, tmp_path: Path
) -> None:
    recipe_id = _new_recipe(client)
    client.put(f"/api/recipes/{recipe_id}/stock", json={"stock": PINE})
    _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())
    placement_checking = threading.Event()
    real_check = part_routes.check_part_fits

    def slow_check(*args: Any) -> None:
        if args[1] is not None:
            placement_checking.set()
            time.sleep(0.3)
        real_check(*args)

    monkeypatch.setattr(part_routes, "check_part_fits", slow_check)
    placing = threading.Thread(
        target=client.put,
        args=(f"/api/recipes/{recipe_id}/part/placement",),
        kwargs={"json": {"placement": {"offset_x_mm": 10, "offset_y_mm": 10}}},
    )
    placing.start()
    assert placement_checking.wait(5)
    dxf = write_dxf(tmp_path, INSUNITS_MM).read_bytes()
    assert _upload(client, recipe_id, "plaque.dxf", dxf).status_code == 200
    placing.join()

    view = client.get(f"/api/recipes/{recipe_id}/part")
    assert view.status_code == 200
    assert view.json()["format"] == "dxf"
    assert sorted(p.name for p in (data_dir / "parts").iterdir()) == [f"{recipe_id}.dxf"]


def test_failed_recipe_write_keeps_the_previous_drawing(
    monkeypatch: pytest.MonkeyPatch, data_dir: Path, tmp_path: Path
) -> None:
    client = TestClient(create_app(Settings(data_dir=data_dir)), raise_server_exceptions=False)
    recipe_id = _new_recipe(client)
    _upload(client, recipe_id, "plaque.svg", SVG_MM.encode())

    def failing_write(*_: Any) -> None:
        raise OSError("disque plein")

    monkeypatch.setattr(recipes_module, "write_model", failing_write)
    dxf = write_dxf(tmp_path, INSUNITS_MM).read_bytes()
    assert _upload(client, recipe_id, "plaque.dxf", dxf).status_code == 500
    monkeypatch.undo()
    view = client.get(f"/api/recipes/{recipe_id}/part")
    assert view.status_code == 200
    assert view.json()["format"] == "svg"
    assert (data_dir / "parts" / f"{recipe_id}.svg").is_file()
    assert not any((data_dir / "parts").glob(".upload.*"))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("C:\\dessins\\plaque.svg", "plaque.svg"),
        ("\u202egvs.exe.svg", "gvs.exe.svg"),
        ("  pla\x00\u200bque.dxf \t", "plaque.dxf"),
        (" \u202e\u2066 ", ""),
    ],
)
def test_file_name_is_cleaned(raw: str, expected: str) -> None:
    assert clean_file_name(raw) == expected


def test_file_name_empty_after_cleaning_is_an_unsupported_format(client: TestClient) -> None:
    recipe_id = _new_recipe(client)
    view = _upload(client, recipe_id, "\u202eplaque.svg", SVG_MM.encode()).json()
    assert view["file_name"] == "plaque.svg"
    response = _upload(client, recipe_id, " \u202e\u2066 ", SVG_MM.encode())
    assert response.status_code == 422
    assert response.json() == {"code": "part.unsupported_format", "params": {"extension": ""}}
