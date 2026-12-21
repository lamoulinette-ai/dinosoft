---
name: dinosoft-frontend
description: Écrire ou modifier l'interface de Dinosoft (Vue 3, Quasar, Pinia, vue-i18n, TypeScript, vitest) à partir d'une maquette validée.
---

# Dinosoft — interface Vue 3 + Quasar

## Commandes (dans `frontend/`)

```bash
npm install
npm run dev          # interface, avec proxy /api vers le serveur Python (port 8000)
npm run lint:check && npm run typecheck && npm test && npm run build
```

## Avant de coder

Une tâche frontend part toujours d'une **maquette validée** et de sa **fiche de remise**
(skill `dinosoft-ux-ui`). Applique-les fidèlement ; ne réinterprète pas le design. Si la
maquette est incomplète, signale-le au lieu d'inventer.

## Conventions

- `<script setup lang="ts">`, Composition API, TypeScript strict.
- Composants Quasar plutôt que composants maison ; jetons de couleur de la marque
  (`quasar.config.ts` → `framework.config.brand`), jamais de couleur en dur.
- État partagé dans Pinia (`src/stores/`), stores au format « setup ».
  `workflow` gère les cinq étapes, `machine` l'état de la machine et son apparence.
- Les états machine utilisent toujours `STATUS_LOOK` (couleur **et** icône **et** libellé).
- Appels au serveur : chemins `/api/...` ; types alignés sur les modèles Pydantic
  (génération depuis l'OpenAPI dès qu'elle sera en place).

## i18n (bloquant en CI)

- Aucun texte en dur : la règle `@intlify/vue-i18n/no-raw-text` est en erreur.
- Toute clé ajoutée l'est dans `src/i18n/fr-FR.json` **et** `src/i18n/en-US.json`
  (le test `tests/unit/i18n.spec.ts` vérifie l'égalité des clés).
- Erreurs du serveur : afficher `t(\`errors.${code}\`, params)`.
- Prévoir des libellés jusqu'à 30 % plus longs en anglais.

## Atelier et accessibilité

- Cibles tactiles ≥ 48 px, texte ≥ 16 px, focus visible, tout faisable au clavier.
- Une seule action principale par écran ; 4 options visibles au maximum, le reste dans
  le mode Expert.
- `aria-label` traduit sur les boutons-icônes ; jamais d'information par la couleur seule.

## Tests

- vitest (`tests/unit/**/*.spec.ts`) pour les stores, utilitaires et règles d'i18n.
- Chaque critère d'acceptation de la fiche de remise devient un test quand c'est possible.
