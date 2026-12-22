"""Routes de la pièce d'une recette : import du dessin, placement et retrait."""

import os
import re

from fastapi import APIRouter, UploadFile
from pydantic import BaseModel, ConfigDict

from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.part.cache import GeometryCache
from dinosoft.part.importer import copy_limited, part_format, read_part
from dinosoft.part.placement import check_part_fits, effective_placement
from dinosoft.recipe.models import (
    PartFileFormat,
    PartGeometry,
    PartPlacement,
    PartSource,
    PartView,
    Recipe,
)
from dinosoft.storage import PartFileStore, RecipeStore, StoredRecipe
from dinosoft.text import strip_invisible

_PATH_SEPARATORS = re.compile(r"[\\/]")


class PlacementUpdate(BaseModel):
    """Placement choisi ; ``None`` : revenir au centrage automatique."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    placement: PartPlacement | None


def clean_file_name(raw: str) -> str:
    """Dernier élément du chemin envoyé, sans caractères de contrôle ni de mise en forme
    (catégories Unicode Cc et Cf) et sans espaces en bord.
    """
    return strip_invisible(_PATH_SEPARATORS.split(raw)[-1])


def _file_format(source: PartSource) -> PartFileFormat:
    if source.format == "svg" or source.format == "dxf":
        return source.format
    raise DinosoftError(ErrorCode.PART_UNSUPPORTED_FORMAT, extension=f".{source.format}")


def stored_geometry(
    parts: PartFileStore,
    cache: GeometryCache,
    source: PartSource,
    defaults: PartImportDefaults,
) -> PartGeometry:
    """Géométrie du dessin enregistré pour la recette, lue par le cache."""
    if source.path is None:
        raise DinosoftError(ErrorCode.PART_UNREADABLE)
    return cache.read(parts.resolve(source.path), _file_format(source), defaults)


def part_router(
    recipes: RecipeStore,
    parts: PartFileStore,
    cache: GeometryCache,
    defaults: PartImportDefaults,
) -> APIRouter:
    """Routes ``/api/recipes/{recipe_id}/part``."""
    router = APIRouter(prefix="/api/recipes/{recipe_id}/part")

    def part_view(recipe: Recipe) -> PartView:
        if recipe.part is None:
            raise DinosoftError(ErrorCode.PART_NOT_FOUND)
        geometry = stored_geometry(parts, cache, recipe.part, defaults)
        return PartView(
            file_name=recipe.part.file_name or "",
            format=_file_format(recipe.part),
            geometry=geometry,
            placement=recipe.part.placement,
            effective_placement=effective_placement(geometry, recipe.part.placement, recipe.stock),
        )

    @router.post("")
    def upload_part(recipe_id: str, file: UploadFile) -> PartView:
        recipes.get(recipe_id)
        file_name = clean_file_name(file.filename or "")
        if len(file_name) > defaults.max_file_name_chars:
            raise DinosoftError(
                ErrorCode.PART_FILE_NAME_TOO_LONG, max_chars=defaults.max_file_name_chars
            )
        file_format = part_format(file_name)
        extension = os.path.splitext(file_name)[1].lower()
        staged = parts.stage(lambda target: copy_limited(file.file, target, defaults))
        committed: list[str] = []

        def attach(recipe: Recipe) -> Recipe:
            if recipe.stock is not None:
                check_part_fits(geometry, None, recipe.stock, defaults)
            committed.append(parts.commit(staged, recipe_id, extension))
            source = PartSource(format=file_format, path=committed[0], file_name=file_name)
            return recipe.model_copy(update={"part": source})

        def remove_previous(_: StoredRecipe) -> None:
            for removed in parts.remove_others(recipe_id, committed[0]):
                cache.forget(removed)
            cache.store(parts.resolve(committed[0]), geometry)

        try:
            geometry = read_part(staged, file_format, defaults)
            stored = recipes.modify(recipe_id, attach, remove_previous)
        finally:
            parts.discard(staged)
        return part_view(stored.recipe)

    @router.get("")
    def get_part(recipe_id: str) -> PartView | None:
        recipe = recipes.get(recipe_id).recipe
        return None if recipe.part is None else part_view(recipe)

    @router.delete("")
    def remove_part(recipe_id: str) -> StoredRecipe:
        def detach(recipe: Recipe) -> Recipe:
            if recipe.part is None:
                raise DinosoftError(ErrorCode.PART_NOT_FOUND)
            return recipe.model_copy(update={"part": None})

        def remove_files(_: StoredRecipe) -> None:
            for removed in parts.remove_all(recipe_id):
                cache.forget(removed)

        return recipes.modify(recipe_id, detach, remove_files)

    @router.put("/placement")
    def update_placement(recipe_id: str, body: PlacementUpdate) -> PartView:
        def place(recipe: Recipe) -> Recipe:
            if recipe.part is None:
                raise DinosoftError(ErrorCode.PART_NOT_FOUND)
            if recipe.stock is not None:
                geometry = stored_geometry(parts, cache, recipe.part, defaults)
                check_part_fits(geometry, body.placement, recipe.stock, defaults)
            source = recipe.part.model_copy(update={"placement": body.placement})
            return recipe.model_copy(update={"part": source})

        return part_view(recipes.modify(recipe_id, place).recipe)

    return router
