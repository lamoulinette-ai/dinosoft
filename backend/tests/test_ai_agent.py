import pytest
from pydantic import ValidationError
from pydantic_ai.models.test import TestModel

from dinosoft.ai.agent import build_part_agent, describe_part
from dinosoft.ai.templates import Hole, PlateTemplate, SpacerTemplate


@pytest.mark.anyio
async def test_agent_returns_a_validated_template() -> None:
    model = TestModel(
        custom_output_args={
            "kind": "plate",
            "length": 120,
            "width": 80,
            "thickness": 10,
            "holes": [{"x": 10, "y": 10, "diameter": 6}],
        }
    )
    agent = build_part_agent(model)
    part = await describe_part(agent, "plaque 120 x 80 x 10, un trou de 6 à 10 mm du coin")
    assert isinstance(part, PlateTemplate)
    assert part.holes[0].diameter == 6


def test_plate_rejects_hole_outside() -> None:
    with pytest.raises(ValidationError):
        PlateTemplate(length=50, width=50, thickness=5, holes=[Hole(x=49, y=25, diameter=6)])


def test_spacer_rejects_bore_larger_than_outside() -> None:
    with pytest.raises(ValidationError):
        SpacerTemplate(outer_diameter=10, inner_diameter=12, height=5)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
