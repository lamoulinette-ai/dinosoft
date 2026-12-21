---
name: dinosoft-architecture
description: Découper une fonctionnalité de Dinosoft en tâches et figer ses contrats (modèles Pydantic, API, critères d'acceptation) avant le code.
---

# Dinosoft — architecture

## Principes du projet

- Cinq étapes fixes : `stock`, `preparation`, `milling`, `finishing`, `final`.
- Tout ce qui décrit une pièce vit dans la **recette** (`backend/src/dinosoft/recipe/models.py`),
  sérialisée en JSON, sans texte localisé, versionnée par `schema_version`.
- Tout ce qui décrit une machine vit dans un **profil** (`machine/profile.py`), généré
  depuis le `config.yaml` FluidNC et complété par l'encadrant.
- L'interface ne parle au serveur que par l'API FastAPI ; le schéma OpenAPI est le contrat.
- Le serveur renvoie des `ErrorCode` + paramètres, jamais de phrase.

## Démarche pour une fonctionnalité

0. Vérifier le **glossaire** (CLAUDE.md §3) : tout nouveau concept y est ajouté, avec son
   libellé anglais, avant d'apparaître dans la spec.
1. Écrire le **but** en une phrase, du point de vue du membre formé.
2. Situer la fonctionnalité : étape(s), phase de la feuille de route, modules touchés.
3. Écrire ou modifier les **modèles Pydantic** (champs, unités en mm, bornes).
   Un changement incompatible de la recette incrémente `schema_version` et prévoit la migration.
4. Définir les **routes d'API** (méthode, chemin, corps, réponse, codes d'erreur).
5. Écrire les **critères d'acceptation** sous forme de tests (pytest côté serveur,
   vitest côté interface) avant l'implémentation.
6. Découper en **tâches** indépendantes, chacune assignée à un agent :
   `designer-ux-ui` (si un écran change), `backend-python`, `frontend`. Une tâche frontend
   dépend toujours de la maquette validée.
7. Lister les **risques** : sécurité machine, licences, performance sur mini-PC (N150, 16 Go).
8. Soumettre la spec à l'utilisateur : elle tient lieu de plan et **rien ne s'écrit avant
   sa validation**. Les questions ouvertes sont posées, jamais tranchées en silence.
9. Toute nouvelle valeur d'usinage est prévue dans la configuration (`machining.yaml`,
   `materials.yaml` ou profil de machine), jamais dans le code.

## Format de la spec

```markdown
# <Fonctionnalité>
But : <une phrase>
Étapes / phase : <…>
Modèles : <diff des modèles Pydantic>
API : <routes>
Erreurs : <codes ErrorCode, à ajouter aussi dans fr-FR.json et en-US.json>
Critères d'acceptation : <tests>
Tâches : <liste, agent, dépendances>
Risques : <…>
```

## Garde-fous

- Pas de nouvelle dépendance sans vérifier sa licence (compatible GPL-3.0) et sa
  disponibilité en Python 3.12+ sur x86-64.
- Pas de dépendance à internet pendant l'usinage.
- Toute fonctionnalité qui envoie du G-code à la machine prévoit un essai à vide.
