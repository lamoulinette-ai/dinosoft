"""Réglages lus dans l'environnement (aucune valeur secrète dans le code)."""

import os

from pydantic import BaseModel


class Settings(BaseModel):
    """Configuration du serveur local Dinosoft."""

    llm_base_url: str = "http://localhost:8080/v1"
    llm_model: str = "qwen2.5-1.5b-instruct"
    llm_api_key: str = "local"
    otlp_endpoint: str | None = None
    service_name: str = "dinosoft"

    @classmethod
    def from_env(cls) -> "Settings":
        """Construit les réglages à partir des variables d'environnement."""
        defaults = cls()
        return cls(
            llm_base_url=os.environ.get("DINOSOFT_LLM_BASE_URL", defaults.llm_base_url),
            llm_model=os.environ.get("DINOSOFT_LLM_MODEL", defaults.llm_model),
            llm_api_key=os.environ.get("DINOSOFT_LLM_API_KEY", defaults.llm_api_key),
            otlp_endpoint=os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT") or None,
            service_name=os.environ.get("OTEL_SERVICE_NAME", defaults.service_name),
        )
