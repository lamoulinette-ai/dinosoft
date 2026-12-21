"""Routes des recettes."""

from fastapi import APIRouter
from pydantic import BaseModel

from dinosoft.api.part_routes import stored_geometry
from dinosoft.cam.defaults import MachiningDefaults
from dinosoft.materials.library import MaterialLibrary
from dinosoft.part.placement import check_part_fits
from dinosoft.recipe.checks import check_stock
from dinosoft.recipe.models import RecipeDraft, RecipeSummary, Stock, WorkZero
from dinosoft.storage import MachineProfileStore, PartFileStore, RecipeStore, StoredRecipe


class StockUpdate(BaseModel):
    """Brut et point zéro saisis à l'étape Brut."""

    stock: Stock
    work_zero: WorkZero = WorkZero()


def recipe_router(
    recipes: RecipeStore,
    profiles: MachineProfileStore,
    parts: PartFileStore,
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

    @router.put("/{recipe_id}/stock")
    def update_stock(recipe_id: str, body: StockUpdate) -> StoredRecipe:
        stored = recipes.get(recipe_id)
        materials.get(body.stock.material_id)
        profile = profiles.get(stored.recipe.machine_profile_id)
        check_stock(body.stock, profile.travel, machining.stock_limits)
        part = stored.recipe.part
        if part is not None:
            geometry = stored_geometry(parts, part, machining.part_import)
            check_part_fits(geometry, part.placement, body.stock, machining.part_import)
        recipe = stored.recipe.model_copy(update={"stock": body.stock, "work_zero": body.work_zero})
        return recipes.update(recipe_id, recipe)

    return router
