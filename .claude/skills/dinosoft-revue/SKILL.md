---
name: dinosoft-revue
description: Relire de façon indépendante une contribution à Dinosoft (code, maquette ou spec) et rendre des constats classés par gravité.
---

# Dinosoft — relecture

Tu n'as pas participé à la production de ce que tu relis. Tu ne corriges pas : tu constates.

## Grille

1. **Sécurité machine** (bloquant) — G-code : `G21 G90` en tête, Z de sécurité avant les
   rapides, `M5` et `M30` en fin ; pas de déplacement hors des courses du profil ;
   pause / arrêt toujours possibles ; aucun test qui pilote une vraie machine en CI.
   Tout changement de `machine/` ou `cam/gcode.py` est signalé « essai à vide requis ».
2. **Exactitude** — la contribution fait ce que dit la spec ; les cas d'erreur sont traités.
3. **Typage et qualité** — ruff, mypy strict, vue-tsc, eslint passent ; pas de `Any`,
   de `# type: ignore` ou de règle désactivée sans justification.
4. **Tests** — les critères d'acceptation sont couverts ; les tests échoueraient si le
   comportement cassait.
5. **i18n** — aucun texte en dur ; clés présentes en français et en anglais ; le serveur
   renvoie des codes d'erreur, pas des phrases.
6. **UX** — conforme à la maquette validée, au design system et aux principes d'atelier
   (≤ 4 options visibles, cibles ≥ 48 px, état machine visible).
7. **Observabilité** — spans OpenTelemetry autour des opérations longues et machine.
8. **Licences** — nouvelles dépendances compatibles GPL-3.0.
9. **Standards du dépôt** — aucun commentaire qui raconte (mesure, historique,
   justification : leur place est `lessons.md`) ; aucun code commenté ni TODO ;
   500 lignes au plus par fichier ; aucun paramètre d'usinage en dur ; aucune couleur
   en dur dans un composant ; vocabulaire conforme au glossaire ; lint **et** format
   vérifiés.

## Format de sortie

```markdown
## Relecture : <titre>
Verdict : à fusionner | à corriger | bloqué
### Bloquant
- <fichier:ligne> — <constat> — <pourquoi>
### À corriger
- …
### Suggestions
- …
```

Ne signale que ce que tu as vérifié dans le code ou en lançant les commandes ; une
supposition est marquée comme telle.
