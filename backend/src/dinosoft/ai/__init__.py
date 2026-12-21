"""Dessin assisté par IA : une description devient un gabarit de pièce paramétrique."""

from dinosoft.ai.agent import build_part_agent, describe_part
from dinosoft.ai.templates import Hole, PartTemplate, PlateTemplate, SpacerTemplate

__all__ = [
    "Hole",
    "PartTemplate",
    "PlateTemplate",
    "SpacerTemplate",
    "build_part_agent",
    "describe_part",
]
