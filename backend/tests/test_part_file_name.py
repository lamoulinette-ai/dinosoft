import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from starlette.types import Message, Scope

from dinosoft.api.multipart_head import file_part_names, multipart_boundary
from dinosoft.api.upload_limit import HEADER_SCAN_BYTES, UploadLimitMiddleware
from dinosoft.cam.defaults import MachiningDefaults
from drawings import SVG_MM

BOUNDARY = "b0undary"
CONTENT_TYPE = f"multipart/form-data; boundary={BOUNDARY}"
TOO_LONG = {"code": "part.file_name_too_long", "params": {"max_chars": 255}}


def _new_recipe(client: TestClient) -> str:
    response = client.post("/api/recipes", json={"name": "plaque", "machine_profile_id": "example"})
    recipe_id: str = response.json()["id"]
    return recipe_id


def _upload(client: TestClient, name: str) -> Any:
    recipe_id = _new_recipe(client)
    content = SVG_MM.encode("utf-8")
    return client.post(f"/api/recipes/{recipe_id}/part", files={"file": (name, content)})


def _body(disposition: str, prefix: bytes = b"") -> bytes:
    return (
        prefix
        + f"--{BOUNDARY}\r\nContent-Disposition: form-data; {disposition}\r\n".encode()
        + b"Content-Type: image/svg+xml\r\n\r\n"
        + SVG_MM.encode("utf-8")
        + f"\r\n--{BOUNDARY}--\r\n".encode()
    )


def _post_chunks(client: TestClient, chunks: list[bytes]) -> Any:
    recipe_id = _new_recipe(client)

    def stream() -> Iterator[bytes]:
        yield from chunks

    return client.post(
        f"/api/recipes/{recipe_id}/part",
        content=stream(),
        headers={"content-type": CONTENT_TYPE},
    )


def test_name_of_255_characters_is_accepted(client: TestClient) -> None:
    name = "a" * 251 + ".svg"
    response = _upload(client, name)
    assert response.status_code == 200
    assert response.json()["file_name"] == name


@pytest.mark.parametrize("length", [256, 5000])
def test_name_over_255_characters_is_refused(client: TestClient, length: int) -> None:
    response = _upload(client, "a" * (length - 4) + ".svg")
    assert response.status_code == 422
    assert response.json() == TOO_LONG


@pytest.mark.parametrize("name", ["é" * 150 + "€" * 46 + ".svg", "é" * 251 + ".svg"])
def test_accented_name_is_counted_in_characters(client: TestClient, name: str) -> None:
    assert len(name) <= 255
    assert len(name.encode("utf-8")) > 400
    response = _upload(client, name)
    assert response.status_code == 200
    assert response.json()["file_name"] == name


def test_header_split_between_chunks_is_read_and_replayed(client: TestClient) -> None:
    accepted = _body('name="file"; filename="piece.svg"')
    cut = accepted.index(b"filename") + 4
    response = _post_chunks(client, [accepted[:cut], accepted[cut:]])
    assert response.status_code == 200
    assert response.json()["geometry"]["bounding_box"]["max_x"] == pytest.approx(100)

    refused = _body(f'name="file"; filename="{"a" * 300}.svg"')
    cut = refused.index(b"filename") + 100
    assert _post_chunks(client, [refused[:cut], refused[cut:]]).json() == TOO_LONG


def test_extended_file_name_is_decoded_and_checked(client: TestClient) -> None:
    encoded = quote("é" * 256, encoding="utf-8")
    body = _body(f'name="file"; filename="piece.svg"; filename*=UTF-8\'\'{encoded}')
    assert _post_chunks(client, [body]).json() == TOO_LONG

    short = quote("é" * 100, encoding="utf-8")
    body = _body(f'name="file"; filename="piece.svg"; filename*=UTF-8\'\'{short}')
    assert _post_chunks(client, [body]).status_code == 200


def test_name_beyond_the_scanned_head_is_refused_by_the_route(client: TestClient) -> None:
    filler = (
        f'--{BOUNDARY}\r\nContent-Disposition: form-data; name="note"\r\n\r\n'.encode()
        + b"x" * HEADER_SCAN_BYTES
        + b"\r\n"
    )
    body = _body(f'name="file"; filename="{"a" * 300}.svg"', prefix=filler)
    assert _post_chunks(client, [body]).json() == TOO_LONG


def test_middleware_replays_the_head_byte_for_byte(machining: MachiningDefaults) -> None:
    body = _body('name="file"; filename="piece.svg"')
    chunks = [body[i : i + 7] for i in range(0, len(body), 7)]
    scope: Scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/recipes/" + "0" * 32 + "/part",
        "headers": [(b"content-type", CONTENT_TYPE.encode())],
    }
    pending = list(chunks)
    seen: list[bytes] = []

    async def receive() -> Message:
        chunk = pending.pop(0)
        return {"type": "http.request", "body": chunk, "more_body": bool(pending)}

    async def app(_: Scope, app_receive: Any, __: Any) -> None:
        while True:
            message = await app_receive()
            seen.append(message["body"])
            if not message["more_body"]:
                return

    async def send(_: Message) -> None:
        raise AssertionError

    asyncio.run(UploadLimitMiddleware(app, machining.part_import)(scope, receive, send))
    assert seen == chunks


@pytest.mark.parametrize(
    ("head", "names"),
    [
        (b'--b\r\nContent-Disposition: form-data; name="file"', None),
        (b"--b--\r\n", None),
        (b'--b\r\nContent-Disposition: form-data; name="file"\r\n\r\n', []),
        (b"--b\r\nContent-Type: text/plain\r\n\r\nx\r\n", None),
        (
            b'--b\r\nContent-Disposition: form-data; name="file"; filename="\xe9.svg"\r\n\r\n',
            ["é.svg"],
        ),
        (
            b'--b\r\nContent-Disposition: form-data; name="file"; '
            b"filename*=x-unknown''%E9\r\n\r\n",
            ["é"],
        ),
    ],
)
def test_file_part_names(head: bytes, names: list[str] | None) -> None:
    assert file_part_names(head, b"b") == names


def test_boundary_is_read_only_from_multipart_form_data() -> None:
    assert multipart_boundary(CONTENT_TYPE.encode()) == BOUNDARY.encode()
    assert multipart_boundary(b"application/json") is None
    assert multipart_boundary(b"multipart/form-data") is None


def test_parts_folder_stays_clean_after_a_refused_name(client: TestClient, data_dir: Path) -> None:
    _upload(client, "a" * 300 + ".svg")
    assert not (data_dir / "parts").exists() or list((data_dir / "parts").iterdir()) == []


def test_long_path_with_short_file_name_is_accepted_by_the_upload_check(
    client: TestClient,
) -> None:
    recipe_id = client.post(
        "/api/recipes", json={"name": "chemin", "machine_profile_id": "example"}
    ).json()["id"]
    name = "C:\\" + "dossier\\" * 40 + "plaque.svg"
    response = client.post(
        f"/api/recipes/{recipe_id}/part", files={"file": (name, SVG_MM.encode())}
    )
    assert response.status_code == 200
    assert response.json()["file_name"] == "plaque.svg"


def test_draft_name_is_cleaned_like_a_rename(client: TestClient) -> None:
    response = client.post(
        "/api/recipes", json={"name": "  Plaque\u202e  ", "machine_profile_id": "example"}
    )
    assert response.json()["recipe"]["name"] == "Plaque"
