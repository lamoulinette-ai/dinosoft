import pytest
from pydantic import ValidationError

from dinosoft.recipe.models import (
    BoundingBox,
    PartGeometry,
    PartPlacement,
    Point,
    Polyline,
    Recipe,
    RecipeDraft,
    RoughingStep,
    Stock,
    Tool,
)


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


def test_part_placement_accepts_only_quarter_turns() -> None:
    assert PartPlacement(offset_x_mm=10, offset_y_mm=5, rotation_deg=90).rotation_deg == 90
    with pytest.raises(ValidationError):
        PartPlacement.model_validate({"offset_x_mm": 0, "offset_y_mm": 0, "rotation_deg": 45})


def test_recipe_draft_needs_a_name() -> None:
    with pytest.raises(ValidationError):
        RecipeDraft(name="", machine_profile_id="exemple")


def test_part_geometry_needs_a_contour() -> None:
    box = BoundingBox(min_x=0, min_y=0, max_x=1, max_y=1)
    with pytest.raises(ValidationError):
        PartGeometry(polylines=[], bounding_box=box, source_unit="mm")
    line = Polyline(points=[Point(x=0, y=0), Point(x=1, y=1)], closed=False)
    assert PartGeometry(polylines=[line], bounding_box=box, source_unit="mm").source_unit == "mm"
