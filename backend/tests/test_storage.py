import json
import os
import sys
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

import dinosoft.storage.json_files as json_files
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.machine.profile import MachineProfile
from dinosoft.recipe.models import Recipe, RecipeDraft, Stock
from dinosoft.settings import Settings, default_data_dir
from dinosoft.storage import (
    MachineProfileStore,
    PartFileStore,
    RecipeStore,
    load_example_profile,
)
from dinosoft.storage.json_files import read_model, sync_dir, write_model


@pytest.fixture
def store(data_dir: Path) -> MachineProfileStore:
    return MachineProfileStore(data_dir, load_example_profile())


def test_example_profile_is_active_until_a_profile_is_saved(
    store: MachineProfileStore, profile: MachineProfile
) -> None:
    listing = store.list()
    assert listing.active_is_example
    assert listing.active_id == store.example_id
    assert store.active().travel.x == 600

    store.save(profile)
    listing = store.list()
    assert listing.active_id == profile.id
    assert not listing.active_is_example
    assert [p.id for p in listing.profiles] == [store.example_id, profile.id]


def test_a_second_profile_does_not_steal_the_active_one(
    store: MachineProfileStore, profile: MachineProfile
) -> None:
    store.save(profile)
    store.save(profile.model_copy(update={"id": "autre"}))
    assert store.list().active_id == profile.id


def test_saved_profile_reads_back_identically(
    store: MachineProfileStore, profile: MachineProfile, data_dir: Path
) -> None:
    store.save(profile)
    assert store.get(profile.id) == profile
    raw = (data_dir / "profiles" / f"{profile.id}.json").read_text("utf-8")
    assert MachineProfile.model_validate_json(raw) == profile


@pytest.mark.parametrize("bad_id", ["../evil", "Majuscule", "a.b", "", "example"])
def test_unsafe_or_reserved_profile_ids_are_refused(
    store: MachineProfileStore, profile: MachineProfile, bad_id: str
) -> None:
    with pytest.raises(DinosoftError) as caught:
        store.save(profile.model_copy(update={"id": bad_id}))
    assert caught.value.code is ErrorCode.PROFILE_INVALID


@pytest.mark.parametrize("unknown", ["absent", "../evil"])
def test_unknown_profile_is_not_found(store: MachineProfileStore, unknown: str) -> None:
    with pytest.raises(DinosoftError) as caught:
        store.get(unknown)
    assert caught.value.code is ErrorCode.PROFILE_NOT_FOUND
    with pytest.raises(DinosoftError):
        store.activate(unknown)


def test_activate_switches_back_to_the_example(
    store: MachineProfileStore, profile: MachineProfile
) -> None:
    store.save(profile)
    assert store.activate(store.example_id).active_is_example


def test_damaged_files_are_reported(
    store: MachineProfileStore, profile: MachineProfile, data_dir: Path
) -> None:
    store.save(profile)
    (data_dir / "profiles" / "casse.json").write_text("{", "utf-8")
    assert [p.id for p in store.list().profiles] == [store.example_id, profile.id]
    with pytest.raises(DinosoftError) as caught:
        store.get("casse")
    assert caught.value.code is ErrorCode.PROFILE_INVALID

    (data_dir / "state.json").write_text("[]", "utf-8")
    assert store.list().active_is_example


def test_active_profile_falls_back_when_its_file_is_gone(
    store: MachineProfileStore, profile: MachineProfile, data_dir: Path
) -> None:
    store.save(profile)
    (data_dir / "state.json").write_text(json.dumps({"active_profile_id": "parti"}), "utf-8")
    assert store.list().active_is_example


def test_write_model_leaves_no_temporary_file(tmp_path: Path, pine_block: Stock) -> None:
    target = tmp_path / "sub" / "stock.json"
    write_model(target, pine_block)
    write_model(target, pine_block.model_copy(update={"x": 300}))
    assert read_model(target, Stock).x == 300
    assert [p.name for p in target.parent.iterdir()] == ["stock.json"]


def test_write_model_cleans_up_when_writing_fails(tmp_path: Path) -> None:
    class Broken(Stock):
        def model_dump_json(self, **_: object) -> str:  # type: ignore[override]
            raise RuntimeError("disque plein")

    broken = Broken(x=1, y=1, z=1, material_id="wood.pine")
    with pytest.raises(RuntimeError):
        write_model(tmp_path / "stock.json", broken)
    assert list(tmp_path.iterdir()) == []


class _Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 12, 21, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        self.now += timedelta(minutes=1)
        return self.now


def test_recipe_store_creates_reads_updates_and_lists(data_dir: Path, pine_block: Stock) -> None:
    recipes = RecipeStore(data_dir, clock=_Clock())
    first = recipes.create(RecipeDraft(name="support", machine_profile_id="example"))
    second = recipes.create(RecipeDraft(name="cale", machine_profile_id="example"))
    assert first.recipe.stock is None
    assert recipes.get(first.id) == first

    updated = recipes.update(first.id, first.recipe.model_copy(update={"stock": pine_block}))
    assert updated.updated_at > second.updated_at
    assert recipes.get(first.id).recipe.stock == pine_block
    assert [s.name for s in recipes.list()] == ["support", "cale"]


@pytest.mark.parametrize("unknown", ["0" * 32, "../evil", "abc"])
def test_unknown_recipe_is_not_found(data_dir: Path, unknown: str) -> None:
    recipes = RecipeStore(data_dir)
    with pytest.raises(DinosoftError) as caught:
        recipes.get(unknown)
    assert caught.value.code is ErrorCode.RECIPE_NOT_FOUND
    with pytest.raises(DinosoftError):
        recipes.update(unknown, Recipe(name="x", machine_profile_id="example"))


def test_damaged_recipe_is_unreadable_and_skipped_in_the_list(data_dir: Path) -> None:
    recipes = RecipeStore(data_dir)
    kept = recipes.create(RecipeDraft(name="ok", machine_profile_id="example"))
    damaged = "f" * 32
    (data_dir / "recipes" / f"{damaged}.json").write_text("{", "utf-8")
    with pytest.raises(DinosoftError) as caught:
        recipes.get(damaged)
    assert caught.value.code is ErrorCode.RECIPE_UNREADABLE
    assert [s.id for s in recipes.list()] == [kept.id]


def test_data_dir_comes_from_the_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DINOSOFT_DATA_DIR", str(tmp_path))
    assert Settings.from_env().data_dir == tmp_path
    monkeypatch.delenv("DINOSOFT_DATA_DIR")
    assert Settings.from_env().data_dir == default_data_dir()
    assert default_data_dir().name == "Dinosoft"


def test_concurrent_modifications_are_all_kept(data_dir: Path) -> None:
    recipes = RecipeStore(data_dir)
    recipe_id = recipes.create(RecipeDraft(name="r", machine_profile_id="example")).id

    def append(recipe: Recipe) -> Recipe:
        return recipe.model_copy(update={"name": recipe.name + "x"})

    threads = [threading.Thread(target=recipes.modify, args=(recipe_id, append)) for _ in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert recipes.get(recipe_id).recipe.name == "r" + "x" * 20


def test_failed_modification_leaves_the_recipe_unchanged(data_dir: Path) -> None:
    recipes = RecipeStore(data_dir)
    stored = recipes.create(RecipeDraft(name="r", machine_profile_id="example"))
    written: list[str] = []

    def refuse(_: Recipe) -> Recipe:
        raise DinosoftError(ErrorCode.PART_NOT_FOUND)

    with pytest.raises(DinosoftError):
        recipes.modify(stored.id, refuse, lambda saved: written.append(saved.id))
    assert recipes.get(stored.id) == stored
    assert written == []
    recipes.modify(stored.id, lambda recipe: recipe, lambda saved: written.append(saved.id))
    assert written == [stored.id]


def test_files_are_synced_to_disk_before_being_replaced(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, pine_block: Stock
) -> None:
    synced: list[int] = []
    real_fsync = os.fsync

    def counting_fsync(handle: int) -> None:
        synced.append(handle)
        real_fsync(handle)

    monkeypatch.setattr(os, "fsync", counting_fsync)
    write_model(tmp_path / "stock.json", pine_block)
    assert len(synced) == 2
    parts = PartFileStore(tmp_path)
    staged = parts.stage(lambda stream: stream.write(b"<svg/>"))
    parts.commit(staged, "a" * 32, ".svg")
    assert len(synced) == 4


def test_directory_sync_is_skipped_on_windows(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    opened: list[object] = []
    monkeypatch.setattr(json_files.os, "open", lambda *args: opened.append(args))
    monkeypatch.setattr(sys, "platform", "win32")
    sync_dir(tmp_path)
    assert opened == []


def test_other_drawings_of_the_recipe_are_removed(tmp_path: Path) -> None:
    parts = PartFileStore(tmp_path)
    recipe_id = "b" * 32
    for extension in (".svg", ".dxf"):
        parts.commit(parts.stage(lambda stream: stream.write(b"x")), recipe_id, extension)
    other = parts.commit(parts.stage(lambda stream: stream.write(b"x")), "c" * 32, ".svg")
    removed = parts.remove_others(recipe_id, f"parts/{recipe_id}.dxf")
    assert [path.name for path in removed] == [f"{recipe_id}.svg"]
    assert sorted(p.name for p in (tmp_path / "parts").iterdir()) == [
        f"{recipe_id}.dxf",
        other.removeprefix("parts/"),
    ]
