"""Paramètres d'usinage par défaut, chargés depuis une configuration unique."""

from functools import cache
from importlib import resources
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, PositiveFloat

Ratio = Annotated[float, Field(gt=0.0, le=1.0)]


class _Defaults(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class SpindleDefaults(_Defaults):
    """Plage de vitesse supposée quand le profil de machine n'en donne pas."""

    min_rpm: PositiveFloat
    max_rpm: PositiveFloat
    warmup_s: Annotated[float, Field(ge=0.0)]


class FeedDefaults(_Defaults):
    """Rapports entre les avances."""

    plunge_ratio: Ratio


class FacingDefaults(_Defaults):
    """Réglages par défaut du surfaçage."""

    stepover_ratio: Ratio
    overhang_ratio: Annotated[float, Field(ge=0.0, le=1.0)]
    safe_z_mm: PositiveFloat


class MachiningDefaults(_Defaults):
    """Ensemble des paramètres d'usinage par défaut."""

    spindle: SpindleDefaults
    feeds: FeedDefaults
    facing: FacingDefaults


@cache
def load_machining_defaults() -> MachiningDefaults:
    """Charge les paramètres livrés avec Dinosoft."""
    text = resources.files("dinosoft.cam").joinpath("data/machining.yaml").read_text("utf-8")
    return MachiningDefaults.model_validate(yaml.safe_load(text))
