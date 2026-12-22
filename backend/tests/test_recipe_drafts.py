from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from dinosoft.api.app import create_app
from dinosoft.recipe.models import PartSource, Recipe, Stock
from dinosoft.settings import Settings
from dinosoft.storage import RecipeStore, StoredRecipe, load_storage_config
from dinosoft.storage.json_files import write_model

NOW = datetime(2026, 12, 22, 12, 0, tzinfo=UTC)
RETENTION = timedelta(days=30)
PINE = Stock(x=300, y=200, z=18, material_id="wood.pine")
PART = PartSource(format="svg", path="parts/x.svg", file_name="x.svg")


def _write(data_dir: Path, recipe_id: str, age: timedelta, **content: object) -> Path:
    recipe = Recipe(name=recipe_id, machine_profile_id="example", **content)  # type: ignore[arg-type]
    path = data_dir / "recipes" / f"{recipe_id}.json"
    write_model(path, StoredRecipe(id=recipe_id, updated_at=NOW - age, recipe=recipe))
    return path


def _ids(data_dir: Path) -> set[str]:
    return {path.stem for path in (data_dir / "recipes").glob("*.json")}


def test_only_old_empty_drafts_are_removed(data_dir: Path) -> None:
    old = RETENTION + timedelta(seconds=1)
    _write(data_dir, "a" * 32, old)
    _write(data_dir, "b" * 32, RETENTION - timedelta(seconds=1))
    _write(data_dir, "c" * 32, old, stock=PINE)
    _write(data_dir, "d" * 32, old, part=PART)

    removed = RecipeStore(data_dir, clock=lambda: NOW).remove_empty_drafts(RETENTION)

    assert removed == ("a" * 32,)
    assert _ids(data_dir) == {"b" * 32, "c" * 32, "d" * 32}


def test_unreadable_recipe_files_are_kept_and_logged(
    data_dir: Path, caplog: pytest.LogCaptureFixture
) -> None:
    recipes_dir = data_dir / "recipes"
    recipes_dir.mkdir(parents=True)
    (recipes_dir / ("e" * 32 + ".json")).write_text("{ illisible", "utf-8")
    (recipes_dir / ("f" * 32 + ".json")).mkdir()

    removed = RecipeStore(data_dir, clock=lambda: NOW).remove_empty_drafts(RETENTION)

    assert removed == ()
    assert _ids(data_dir) == {"e" * 32, "f" * 32}
    assert caplog.text.count("Recette illisible gardée") == 2


def test_missing_recipes_folder_removes_nothing(data_dir: Path) -> None:
    assert RecipeStore(data_dir).remove_empty_drafts(RETENTION) == ()


def test_application_start_removes_old_empty_drafts(data_dir: Path) -> None:
    days = load_storage_config().recipes.empty_draft_retention_days
    assert days == 30
    now = datetime.now(UTC) - NOW
    _write(data_dir, "a" * 32, now + timedelta(days=days + 1))
    _write(data_dir, "b" * 32, now + timedelta(days=days - 1))
    _write(data_dir, "c" * 32, now + timedelta(days=days + 1), stock=PINE)

    client = TestClient(create_app(Settings(data_dir=data_dir)))

    assert {summary["id"] for summary in client.get("/api/recipes").json()} == {
        "b" * 32,
        "c" * 32,
    }


def test_recipe_list_tells_whether_stock_and_part_are_set(data_dir: Path) -> None:
    _write(data_dir, "a" * 32, timedelta(hours=3))
    _write(data_dir, "b" * 32, timedelta(hours=2), stock=PINE)
    _write(data_dir, "c" * 32, timedelta(hours=1), part=PART)

    summaries = RecipeStore(data_dir).list()

    assert [(s.id[0], s.has_stock, s.has_part) for s in summaries] == [
        ("c", False, True),
        ("b", True, False),
        ("a", False, False),
    ]
