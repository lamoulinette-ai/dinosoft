# Dinosoft — serveur local

Serveur Python de Dinosoft : recette, pilote machine, calculs d'usinage, API et IA.

```powershell
uv sync ; uv run dinosoft
```

L'API répond sur http://localhost:8000 (documentation interactive : `/docs`).
Les tests (`uv run pytest`) n'exigent aucune machine : ils utilisent un faux contrôleur
FluidNC. Les paramètres d'usinage par défaut sont dans `src/dinosoft/cam/data/machining.yaml`,
les matériaux dans `src/dinosoft/materials/data/materials.yaml` (valeurs de départ, à
valider sur la machine). La durée de conservation des brouillons vides est dans
`src/dinosoft/storage/data/storage.yaml`.

Variables d'environnement facultatives :

| Variable | Rôle |
| --- | --- |
| `DINOSOFT_LLM_BASE_URL` | serveur de modèle local compatible OpenAI (llama.cpp, Ollama…) |
| `DINOSOFT_LLM_MODEL` | nom du modèle |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | collecteur OpenTelemetry ; sans lui, aucune trace n'est envoyée |
