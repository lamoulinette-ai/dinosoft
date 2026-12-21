"""Routes de la pièce d'une recette : import du dessin et placement."""

import os
import re

from fastapi import APIRouter, UploadFile
from pydantic import BaseModel, ConfigDict

from dinosoft.cam.defaults import PartImportDefaults
from dinosoft.errors import DinosoftError, ErrorCode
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
from dinosoft.storage import PartFileStore, RecipeStore

_PATH_SEPARATORS = re.compile(r"[\\/]")


class PlacementUpdate(BaseModel):
    """Placement choisi ; ``None`` : revenir au centrage automatique."""

    model_config = ConfigDict(extra="forbid")

    placement: PartPlacement | None


def _file_format(source: PartSource) -> PartFileFormat:
    if source.format == "svg" or source.format == "dxf":
        return source.format
    raise DinosoftError(ErrorCode.PART_UNSUPPORTED_FORMAT, extension=f".{source.format}")


def stored_geometry(
    parts: PartFileStore, source: PartSource, defaults: PartImportDefaults
) -> PartGeometry:
    """Relit la géométrie du dessin enregistré pour la recette."""
    if source.path is None:
        raise DinosoftError(ErrorCode.PART_UNREADABLE)
    return read_part(parts.resolve(source.path), _file_format(source), defaults)


def _view(recipe: Recipe, source: PartSource, geometry: PartGeometry) -> PartView:
    return PartView(
        file_name=source.file_name or "",
        format=_file_format(source),
        geometry=geometry,
        placement=source.placement,
        effective_placement=effective_placement(geometry, source.placement, recipe.stock),
    )


def part_router(
    recipes: RecipeStore, parts: PartFileStore, defaults: PartImportDefaults
) -> APIRouter:
    """Routes ``/api/recipes/{recipe_id}/part``."""
    router = APIRouter(prefix="/api/recipes/{recipe_id}/part")

    @router.post("")
    def upload_part(recipe_id: str, file: UploadFile) -> PartView:
        stored = recipes.get(recipe_id)
        file_name = _PATH_SEPARATORS.split(file.filename or "")[-1]
        file_format = part_format(file_name)
        staged = parts.stage(lambda target: copy_limited(file.file, target, defaults))
        try:
            geometry = read_part(staged, file_format, defaults)
            if stored.recipe.stock is not None:
                check_part_fits(geometry, None, stored.recipe.stock, defaults)
        except DinosoftError:
            parts.discard(staged)
            raise
        extension = os.path.splitext(file_name)[1].lower()
        source = PartSource(
            format=file_format,
            path=parts.commit(staged, recipe_id, extension),
            file_name=file_name,
        )
        recipe = stored.recipe.model_copy(update={"part": source})
        recipes.update(recipe_id, recipe)
        return _view(recipe, source, geometry)

    @router.get("")
    def get_part(recipe_id: str) -> PartView | None:
        recipe = recipes.get(recipe_id).recipe
        if recipe.part is None:
            return None
        return _view(recipe, recipe.part, stored_geometry(parts, recipe.part, defaults))

    @router.put("/placement")
    def update_placement(recipe_id: str, body: PlacementUpdate) -> PartView:
        recipe = recipes.get(recipe_id).recipe
        if recipe.part is None:
            raise DinosoftError(ErrorCode.PART_EMPTY)
        geometry = stored_geometry(parts, recipe.part, defaults)
        if recipe.stock is not None:
            check_part_fits(geometry, body.placement, recipe.stock, defaults)
        source = recipe.part.model_copy(update={"placement": body.placement})
        recipe = recipe.model_copy(update={"part": source})
        recipes.update(recipe_id, recipe)
        return _view(recipe, source, geometry)

    return router
