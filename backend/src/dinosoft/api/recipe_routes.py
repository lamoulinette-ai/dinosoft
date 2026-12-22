"""Routes des recettes."""

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from dinosoft.api.part_routes import stored_geometry
from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.materials.library import MaterialLibrary
from dinosoft.part.cache import GeometryCache
from dinosoft.part.placement import check_part_fits
from dinosoft.recipe.checks import check_stock
from dinosoft.recipe.models import (
    Recipe,
    RecipeDraft,
    RecipeRename,
    RecipeSummary,
    Stock,
    WorkZero,
)
from dinosoft.storage import MachineProfileStore, PartFileStore, RecipeStore, StoredRecipe


class StockUpdate(BaseModel):
    """Brut et point zéro saisis à l'étape Brut."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    stock: Stock
    work_zero: WorkZero = WorkZero()


def recipe_router(
    recipes: RecipeStore,
    profiles: MachineProfileStore,
    parts: PartFileStore,
    cache: GeometryCache,
    materials: MaterialLibrary,
    machining: MachiningDefaults,
) -> APIRouter:
    """Routes ``/api/recipes``."""
    router = APIRouter(prefix="/api/recipes")

    @router.post("")
    def create_recipe(body: RecipeDraft) -> StoredRecipe:
        profiles.get(body.machine_profile_id)
        return recipes.create(body)

    @router.get("")
    def list_recipes() -> list[RecipeSummary]:
        return recipes.list()

    @router.get("/{recipe_id}")
    def get_recipe(recipe_id: str) -> StoredRecipe:
        return recipes.get(recipe_id)

    @router.put("/{recipe_id}/name")
    def rename_recipe(recipe_id: str, body: RecipeRename) -> StoredRecipe:
        return recipes.modify(
            recipe_id, lambda recipe: recipe.model_copy(update={"name": body.name})
        )

    @router.put("/{recipe_id}/stock")
    def update_stock(recipe_id: str, body: StockUpdate) -> StoredRecipe:
        def apply_stock(recipe: Recipe) -> Recipe:
            materials.get(body.stock.material_id)
            profile = profiles.get(recipe.machine_profile_id)
            check_stock(body.stock, profile.travel, machining.stock_limits)
            part = recipe.part
            if part is not None:
                geometry = stored_geometry(parts, cache, part, machining.part_import)
                check_part_fits(geometry, part.placement, body.stock, machining.part_import)
            return recipe.model_copy(update={"stock": body.stock, "work_zero": body.work_zero})

        return recipes.modify(recipe_id, apply_stock)

    return router
