"""Réglages de l'enregistrement local, chargés depuis une configuration unique."""

from functools import cache
from importlib import resources

import yaml
from pydantic import BaseModel, ConfigDict, PositiveInt


class _Config(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class RecipeRetention(_Config):
    """Conservation des recettes brouillons."""

    empty_draft_retention_days: PositiveInt
    """Âge, en jours, au-delà duquel un brouillon sans brut ni pièce est supprimé."""


class StorageConfig(_Config):
    """Ensemble des réglages de l'enregistrement local."""

    recipes: RecipeRetention


@cache
def load_storage_config() -> StorageConfig:
    """Charge les réglages livrés avec Dinosoft."""
    text = resources.files("dinosoft.storage").joinpath("data/storage.yaml").read_text("utf-8")
    return StorageConfig.model_validate(yaml.safe_load(text))
