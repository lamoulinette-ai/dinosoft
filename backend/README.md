# Dinosoft — serveur local

Serveur Python de Dinosoft : recette, pilote machine, calculs d'usinage, API et IA.

```bash
uv sync
uv run dinosoft          # API sur http://localhost:8000 (documentation : /docs)
uv run pytest            # tests (aucune machine requise : faux contrôleur FluidNC)
```

Variables d'environnement facultatives :

| Variable | Rôle |
| --- | --- |
| `DINOSOFT_LLM_BASE_URL` | serveur de modèle local compatible OpenAI (llama.cpp, Ollama…) |
| `DINOSOFT_LLM_MODEL` | nom du modèle |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | collecteur OpenTelemetry ; sans lui, aucune trace n'est envoyée |
