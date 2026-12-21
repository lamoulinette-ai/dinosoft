from fastapi.testclient import TestClient

from dinosoft.api.app import create_app
from dinosoft.machine.profile import MachineProfile
from dinosoft.settings import Settings

client = TestClient(create_app(Settings()))


def test_health() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_materials_are_listed() -> None:
    ids = [m["id"] for m in client.get("/api/materials").json()]
    assert "wood.pine" in ids


def test_import_fluidnc_profile(fluidnc_yaml: str) -> None:
    response = client.post(
        "/api/machine/profiles/fluidnc",
        json={"profile_id": "fablab", "config_yaml": fluidnc_yaml},
    )
    assert response.status_code == 200
    assert response.json()["travel"] == {"x": 600, "y": 400, "z": 100}


def test_business_errors_return_a_code_not_a_sentence() -> None:
    response = client.post(
        "/api/machine/profiles/fluidnc", json={"profile_id": "x", "config_yaml": "name: x"}
    )
    assert response.status_code == 422
    assert response.json() == {"code": "profile.invalid", "params": {"field": "axes"}}


def test_plan_facing(profile: MachineProfile) -> None:
    response = client.post(
        "/api/cam/facing",
        json={
            "stock": {"x": 200, "y": 100, "z": 20, "material_id": "wood.pine"},
            "tool": {
                "id": "flat-6",
                "kind": "flat",
                "diameter": 6,
                "flutes": 2,
                "flute_length": 20,
                "stickout": 30,
            },
            "profile": profile.model_dump(),
            "facing": {"depth_mm": 0.5},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["gcode"][-1] == "M30"
    assert body["params"]["feed_mm_per_min"] > 0
