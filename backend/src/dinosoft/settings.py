"""Réglages lus dans les variables d'environnement."""

import os
from pathlib import Path

import platformdirs
from pydantic import BaseModel, Field

APP_NAME = "Dinosoft"


def default_data_dir() -> Path:
    """Dossier de données utilisateur du système pour Dinosoft."""
    return Path(platformdirs.user_data_dir(APP_NAME, appauthor=False))


class Settings(BaseModel):
    """Configuration du serveur local Dinosoft."""

    llm_base_url: str = "http://localhost:8080/v1"
    llm_model: str = "qwen2.5-1.5b-instruct"
    llm_api_key: str = "local"
    otlp_endpoint: str | None = None
    service_name: str = "dinosoft"
    data_dir: Path = Field(default_factory=default_data_dir)

    @classmethod
    def from_env(cls) -> "Settings":
        """Construit les réglages à partir des variables d'environnement."""
        defaults = cls()
        data_dir = os.environ.get("DINOSOFT_DATA_DIR")
        return cls(
            llm_base_url=os.environ.get("DINOSOFT_LLM_BASE_URL", defaults.llm_base_url),
            llm_model=os.environ.get("DINOSOFT_LLM_MODEL", defaults.llm_model),
            llm_api_key=os.environ.get("DINOSOFT_LLM_API_KEY", defaults.llm_api_key),
            otlp_endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT") or None,
            service_name=os.environ.get("OTEL_SERVICE_NAME", defaults.service_name),
            data_dir=Path(data_dir) if data_dir else defaults.data_dir,
        )
