"""Recettes enregistrées dans le dossier de données."""

import logging
import re
import threading
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.recipe.models import Recipe, RecipeDraft, RecipeSummary
from dinosoft.storage.json_files import read_model, write_model

logger = logging.getLogger(__name__)

RECIPE_ID_PATTERN = re.compile(r"[0-9a-f]{32}")
"""Identifiant de recette accepté : uuid4 en 32 chiffres hexadécimaux."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


class StoredRecipe(BaseModel):
    """Recette enregistrée, avec son identifiant et sa date de mise à jour."""

    model_config = ConfigDict(extra="forbid")

    id: str
    updated_at: datetime
    recipe: Recipe


class RecipeStore:
    """Recettes en ``recipes/<id>.json``."""

    def __init__(self, data_dir: Path, clock: Callable[[], datetime] = _utc_now) -> None:
        self._dir = data_dir / "recipes"
        self._clock = clock
        self._lock = threading.Lock()

    def create(self, draft: RecipeDraft) -> StoredRecipe:
        """Crée une recette brouillon, sans brut ni pièce."""
        recipe = Recipe(name=draft.name, machine_profile_id=draft.machine_profile_id)
        stored = StoredRecipe(id=uuid.uuid4().hex, updated_at=self._clock(), recipe=recipe)
        with self._lock:
            write_model(self._path(stored.id), stored)
        return stored

    def get(self, recipe_id: str) -> StoredRecipe:
        """Retourne une recette ; lève ``recipe.not_found`` ou ``recipe.unreadable``."""
        if not RECIPE_ID_PATTERN.fullmatch(recipe_id):
            raise DinosoftError(ErrorCode.RECIPE_NOT_FOUND, recipe_id=recipe_id)
        try:
            return read_model(self._path(recipe_id), StoredRecipe)
        except FileNotFoundError as exc:
            raise DinosoftError(ErrorCode.RECIPE_NOT_FOUND, recipe_id=recipe_id) from exc
        except ValidationError as exc:
            raise DinosoftError(ErrorCode.RECIPE_UNREADABLE, recipe_id=recipe_id) from exc

    def update(self, recipe_id: str, recipe: Recipe) -> StoredRecipe:
        """Remplace le contenu d'une recette existante et met à jour sa date."""
        return self.modify(recipe_id, lambda _: recipe)

    def modify(
        self,
        recipe_id: str,
        change: Callable[[Recipe], Recipe],
        after_write: Callable[[StoredRecipe], None] | None = None,
    ) -> StoredRecipe:
        """Lit la recette, la passe à ``change``, écrit le résultat puis appelle
        ``after_write``, le tout sous le verrou du dépôt.

        Une exception levée par ``change`` laisse la recette inchangée.
        """
        with self._lock:
            current = self.get(recipe_id)
            stored = StoredRecipe(
                id=recipe_id, updated_at=self._clock(), recipe=change(current.recipe)
            )
            write_model(self._path(recipe_id), stored)
            if after_write is not None:
                after_write(stored)
        return stored

    def list(self) -> list[RecipeSummary]:
        """Recettes, la plus récente d'abord ; un fichier illisible est signalé au journal."""
        summaries: list[RecipeSummary] = []
        for path in self._dir.glob("*.json"):
            try:
                stored = read_model(path, StoredRecipe)
            except ValidationError:
                logger.warning("Recette illisible écartée : %s", path)
                continue
            summaries.append(
                RecipeSummary(
                    id=stored.id,
                    name=stored.recipe.name,
                    updated_at=stored.updated_at,
                    has_stock=stored.recipe.stock is not None,
                    has_part=stored.recipe.part is not None,
                )
            )
        return sorted(summaries, key=lambda summary: summary.updated_at, reverse=True)

    def remove_empty_drafts(self, retention: timedelta) -> tuple[str, ...]:
        """Supprime les recettes sans brut ni pièce mises à jour il y a plus de ``retention``
        et renvoie leurs identifiants ; un fichier illisible est gardé et signalé au journal.
        """
        oldest_kept = self._clock() - retention
        removed: tuple[str, ...] = ()
        with self._lock:
            for path in self._dir.glob("*.json"):
                try:
                    stored = read_model(path, StoredRecipe)
                except (OSError, ValidationError):
                    logger.warning("Recette illisible gardée : %s", path)
                    continue
                recipe = stored.recipe
                if recipe.stock is None and recipe.part is None and stored.updated_at < oldest_kept:
                    path.unlink(missing_ok=True)
                    removed = (*removed, path.stem)
        return removed

    def _path(self, recipe_id: str) -> Path:
        return self._dir / f"{recipe_id}.json"
