"""Profils de machine enregistrés dans le dossier de données, avec un profil actif."""

import logging
import re
import threading
from importlib import resources
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from dinosoft.errors import DinosoftError, ErrorCode
from dinosoft.machine.profile import MachineProfile
from dinosoft.storage.json_files import read_model, write_model

logger = logging.getLogger(__name__)

PROFILE_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
"""Identifiant de profil accepté : minuscules, chiffres et tirets, 64 caractères au plus."""


class ProfileList(BaseModel):
    """Profils disponibles, le profil d'exemple en premier."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    active_id: str
    active_is_example: bool
    profiles: list[MachineProfile]


class _State(BaseModel):
    model_config = ConfigDict(extra="forbid")

    active_profile_id: str | None = None


def load_example_profile() -> MachineProfile:
    """Charge le profil d'exemple livré avec Dinosoft."""
    text = (
        resources.files("dinosoft.storage").joinpath("data/example_profile.yaml").read_text("utf-8")
    )
    return MachineProfile.model_validate(yaml.safe_load(text))


class MachineProfileStore:
    """Profils en ``profiles/<id>.json`` ; profil actif dans ``state.json``.

    Le profil d'exemple n'est jamais écrit sur le disque. Il est actif tant qu'aucun
    autre profil n'a été choisi ; le premier profil enregistré le remplace.
    """

    def __init__(self, data_dir: Path, example: MachineProfile) -> None:
        self._profiles_dir = data_dir / "profiles"
        self._state_path = data_dir / "state.json"
        self._example = example
        self._lock = threading.Lock()

    @property
    def example_id(self) -> str:
        """Identifiant du profil d'exemple."""
        return self._example.id

    def save(self, profile: MachineProfile) -> MachineProfile:
        """Enregistre un profil ; il devient actif si le profil actif est l'exemple."""
        if profile.id == self._example.id or not PROFILE_ID_PATTERN.fullmatch(profile.id):
            raise DinosoftError(ErrorCode.PROFILE_INVALID, field="id")
        with self._lock:
            write_model(self._path(profile.id), profile)
            if self._active_id() == self._example.id:
                write_model(self._state_path, _State(active_profile_id=profile.id))
        return profile

    def get(self, profile_id: str) -> MachineProfile:
        """Retourne un profil ou lève ``profile.not_found``."""
        if profile_id == self._example.id:
            return self._example
        if not PROFILE_ID_PATTERN.fullmatch(profile_id):
            raise DinosoftError(ErrorCode.PROFILE_NOT_FOUND, profile_id=profile_id)
        try:
            return read_model(self._path(profile_id), MachineProfile)
        except FileNotFoundError as exc:
            raise DinosoftError(ErrorCode.PROFILE_NOT_FOUND, profile_id=profile_id) from exc
        except ValidationError as exc:
            raise DinosoftError(ErrorCode.PROFILE_INVALID, field="file") from exc

    def active(self) -> MachineProfile:
        """Profil actif."""
        with self._lock:
            return self.get(self._active_id())

    def activate(self, profile_id: str) -> ProfileList:
        """Change le profil actif ; lève ``profile.not_found`` s'il n'existe pas."""
        self.get(profile_id)
        with self._lock:
            write_model(self._state_path, _State(active_profile_id=profile_id))
        return self.list()

    def list(self) -> ProfileList:
        """Profils disponibles ; un fichier illisible est écarté et signalé au journal."""
        profiles = [self._example]
        for path in sorted(self._profiles_dir.glob("*.json")):
            try:
                profiles.append(read_model(path, MachineProfile))
            except ValidationError:
                logger.warning("Profil illisible écarté : %s", path)
        with self._lock:
            active_id = self._active_id()
        return ProfileList(
            active_id=active_id,
            active_is_example=active_id == self._example.id,
            profiles=profiles,
        )

    def _path(self, profile_id: str) -> Path:
        return self._profiles_dir / f"{profile_id}.json"

    def _active_id(self) -> str:
        try:
            state = read_model(self._state_path, _State)
        except FileNotFoundError:
            return self._example.id
        except ValidationError:
            logger.warning("État illisible, retour au profil d'exemple : %s", self._state_path)
            return self._example.id
        active = state.active_profile_id
        if active is None or not self._path(active).is_file():
            return self._example.id
        return active
