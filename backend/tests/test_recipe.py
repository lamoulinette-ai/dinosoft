import pytest
from pydantic import ValidationError

from dinosoft.recipe.models import Recipe, RoughingStep, Stock, Tool


def test_recipe_round_trips_through_json(pine_block: Stock, flat_6mm: Tool) -> None:
    recipe = Recipe(
        name="support-etagere",
        machine_profile_id="fablab-omm",
        stock=pine_block,
        tools=[flat_6mm],
        roughing=RoughingStep(tool_id="flat-6"),
    )
    again = Recipe.model_validate_json(recipe.model_dump_json())
    assert again == recipe
    assert again.schema_version == 1


def test_recipe_rejects_unknown_fields(pine_block: Stock) -> None:
    with pytest.raises(ValidationError):
        Recipe.model_validate(
            {"name": "x", "machine_profile_id": "m", "stock": pine_block, "colour": "red"}
        )
