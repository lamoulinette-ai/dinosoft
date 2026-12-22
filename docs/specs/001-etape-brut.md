# Spec 001 — Étape Brut

Statut : **validée le 21/12/2026**. Tâches 1, 2 (maquette validée) et 3 faites ; 4 et 5 faites ; tâche 6 (relecture) à venir. Rendu 3D à vérifier sur tablette.

## But

Le membre formé décrit son brut (matière, dimensions, point zéro), importe le dessin 2D
de sa pièce (SVG ou DXF) et la place sur le brut, voit l'ensemble en 3D, et Dinosoft
refuse tout de suite un brut qui ne tient pas sur la machine ou une pièce qui ne tient pas
dans le brut.

## Étape et phase

Étape 1 (`stock`), phase 0. Hors périmètre : brut par photo (phase 4), pièces 3D
(STEP, STL… : phase 1), profondeurs d'usinage de la pièce (étape Fraisage).

## Parcours du membre formé

1. Ouvrir Dinosoft : une recette brouillon est créée, l'étape Brut est affichée.
2. Choisir la matière dans la liste (bois d'abord).
3. Saisir longueur, largeur et épaisseur en millimètres.
4. Garder le point zéro proposé (coin avant gauche, dessus du brut) ou en choisir un autre.
5. Importer le dessin de la pièce (SVG ou DXF) : il est centré sur le brut par défaut.
6. Voir le brut en 3D, avec le contour de la pièce sur le dessus, le repère du point zéro,
   à l'échelle du plateau de la machine.
7. Valider l'étape. Elle est refusée avec un message concret si le brut dépasse les
   courses de la machine (« Le brut dépasse la course Y de 35 mm ») ou si la pièce sort
   du brut (« La pièce dépasse du brut de 12 mm en X »).

Options visibles : matière, dimensions, point zéro, pièce (4 sur 4 autorisées). Mode
Expert : nom de la recette, position de la pièce (décalage X/Y), rotation (0, 90, 180,
270°), marge minimale autour de la pièce.

## Modèles (serveur)

- `Recipe` : inchangée ; `part` reste facultative.
- Nouveau `RecipeDraft` (création) : `name`, `machine_profile_id`.
- Nouveau `RecipeSummary` (liste) : `id`, `name`, `updated_at`, `has_stock`, `has_part`
  (ajout lot bis).
- `Stock` : bornes ajoutées par la configuration (`stock_limits` dans `machining.yaml` :
  dimension minimale, par défaut 1 mm), jamais en dur.
- Nouveau `MachineProfileStore` : profils enregistrés en JSON dans le dossier de données,
  un profil actif. Tant qu'aucune vraie machine n'est importée, un **profil d'exemple**
  (courses 600 × 400 × 100 mm) est actif et signalé comme tel dans l'interface.
- Nouveau `RecipeStore` : recettes enregistrées en JSON dans le dossier de données.
- Dossier de données : variable `DINOSOFT_DATA_DIR`, par défaut le dossier de données
  utilisateur du système.
- Nouveau `PartGeometry` : contours de la pièce en polylignes (mm), boîte englobante,
  unité détectée. Courbes (arcs, Bézier) converties en segments selon une tolérance de
  configuration (`part_import.curve_tolerance_mm` dans `machining.yaml`, 0,05 mm).
- Nouveau `PartPlacement` : décalage X/Y (mm) du coin avant gauche de la pièce par rapport
  à celui du brut, rotation (0, 90, 180 ou 270°). Par défaut : pièce centrée.
- `Recipe.part` : `PartSource` (format, fichier copié dans le dossier de données) +
  `PartPlacement`.
- Unités : SVG en mm, cm, in ou px (96 px = 1 pouce) ; DXF selon `$INSUNITS`, mm si absent.
- Marge minimale entre pièce et bord du brut : configuration (`part_import.min_margin_mm`,
  2 mm par défaut), modifiable en mode Expert.
- Bibliothèques (licences à confirmer en tâche 1) : `ezdxf` (MIT) pour le DXF,
  `svgelements` (MIT) pour le SVG, `python-multipart` (Apache 2.0) pour l'envoi de fichier.

## API

| Méthode | Chemin | Rôle |
| --- | --- | --- |
| `GET` | `/api/machine/profiles` | liste des profils, avec l'identifiant du profil actif |
| `POST` | `/api/machine/profiles/fluidnc` | existant ; enregistre en plus le profil |
| `PUT` | `/api/machine/profiles/active` | change le profil actif |
| `POST` | `/api/recipes` | crée une recette brouillon (`RecipeDraft`) |
| `GET` | `/api/recipes/{id}` | lit une recette |
| `PUT` | `/api/recipes/{id}/stock` | enregistre brut et point zéro, après contrôle des courses |
| `POST` | `/api/recipes/{id}/part` | envoie un fichier SVG ou DXF ; renvoie `PartGeometry` et le placement centré |
| `PUT` | `/api/recipes/{id}/part/placement` | modifie position et rotation, après contrôle des marges |
| `GET` | `/api/recipes/{id}/part` | relit la géométrie et le placement de la pièce (ajout tâche 4) |
| `GET` | `/api/recipes` | liste des recettes (`RecipeSummary`), la plus récente d'abord (ajout tâche 3) |
| `PUT` | `/api/recipes/{id}/name` | renomme la recette (ajout lot bis) |
| `DELETE` | `/api/recipes/{id}/part` | retire la pièce et son fichier (ajout lot bis) |

## Précisions validées le 21/12/2026 (tâches 4 et 5)

- `PartSource.placement` absent = pièce **centrée automatiquement** : elle peut être
  importée avant la saisie du brut et se recentre quand le brut change. Un placement
  choisi est revérifié (marges) à chaque changement du brut.
- La géométrie est ramenée à l'origine (coin avant gauche de la boîte englobante en 0, 0).
  L'axe Y du SVG (vers le bas) est retourné pour suivre celui de la machine (vers l'arrière).
- Le fichier importé est copié dans `parts/` du dossier de données et relu à la demande.
- Le serveur et l'interface sont développés en parallèle ; l'interface suit le contrat
  ci-dessus pour les routes de la pièce, puis est branchée sur les vraies routes.

## Corrections de la relecture (validées le 22/12/2026)

- Les nombres non finis (NaN, infini) sont refusés par tous les modèles.
- Le brut est enregistré automatiquement dès qu'il est valide (court délai après la
  saisie) ; le placement est donc réglable sans quitter l'étape. « Valider et continuer »
  valide l'étape et passe à la suivante. Le centrage n'est calculé que par le serveur.
- Unités DXF : toutes les valeurs de `$INSUNITS` sont converties ; blocs (`INSERT`) lus.
- Taille d'envoi contrôlée avant la réception du fichier ; nombre de points borné
  (`part_import.max_points`).
- Chaque modification de recette est faite sous un même verrou (lecture, modification,
  écriture) ; écritures sur disque avec `fsync`.
- Précisions de contrat (serveur, 22/12/2026) :
  - `PartGeometry.source_unit` vaut `mm`, `cm`, `in`, `px` ou une unité DXF : `ft`, `mi`,
    `m`, `km`, `uin`, `mil`, `yd`, `angstrom`, `nm`, `um`, `dm`, `dam`, `hm`, `gm`, `au`,
    `ly`, `pc`, `us_ft`, `us_in`, `us_yd`, `us_mi`. Un `$INSUNITS` inconnu donne
    `part.unreadable`.
  - Un corps refusé par la validation garde le format FastAPI `{detail: [...]}` ; une
    valeur non finie y apparaît en texte (`"inf"`, `"nan"`).
  - `PUT /part/placement` sans pièce renvoie `part.not_found`.
  - L'envoi complet est borné à `max_file_mb` + `part_import.upload_overhead_kb` ;
    au-delà : `part.too_large` (`max_mb`).
  - Le nom de fichier perd ses caractères Unicode Cc et Cf et ses espaces en bord ; un nom
    vide ou sans point donne `part.unsupported_format` avec `extension = ""`.

## Lot bis (validé le 22/12/2026, après intégration des corrections)

- Renommer une recette : `PUT /api/recipes/{id}/name` (`{name}`, 1 à 120 caractères,
  espaces de bord et caractères de contrôle retirés) ; champ « Nom » modifiable dans le
  mode Expert (enregistré à la sortie du champ ou sur Entrée).
- Brouillons : à l'ouverture, l'interface reprend la recette la plus récente si elle est
  vide (ni brut ni pièce) ; au démarrage, le serveur supprime les brouillons vides plus
  vieux que `recipes.empty_draft_retention_days` (30 jours, configuration). Une recette
  avec brut ou pièce n'est jamais supprimée.
- Retirer la pièce : `DELETE /api/recipes/{id}/part` (retire la pièce et son fichier) ;
  bouton « Retirer » dans la barre de la pièce ; si le fichier est illisible ou absent,
  la barre l'indique et propose « Retirer » et « Remplacer ».
- Précisions de contrat (serveur, 22/12/2026) :
  - `PUT /api/recipes/{id}/name` : corps `{"name": str}`, réponse `StoredRecipe`. Le nom
    perd ses caractères Unicode Cc et Cf puis ses espaces de bord ; s'il fait alors moins
    de 1 ou plus de 120 caractères, réponse 422 de validation FastAPI `{detail: [...]}`
    (`string_too_short`, `string_too_long`). Recette inconnue : `recipe.not_found`.
  - `DELETE /api/recipes/{id}/part` : réponse `StoredRecipe` (recette sans pièce). Le
    fichier de la pièce est supprimé après l'écriture de la recette ; fonctionne aussi si
    le fichier est absent ou illisible. Sans pièce : `part.not_found` ; recette inconnue :
    `recipe.not_found`.
  - `RecipeSummary` porte `has_stock` et `has_part` (booléens) : l'interface sait si la
    recette la plus récente est vide sans la relire.
  - Nettoyage au démarrage du serveur : une recette dont `stock` et `part` sont absents
    et dont `updated_at` est plus vieux que `recipes.empty_draft_retention_days` jours
    (`storage/data/storage.yaml`, 30) est supprimée ; un fichier de recette illisible est
    gardé et signalé au journal.
  - Nom du fichier envoyé limité à `part_import.max_file_name_chars` caractères Unicode
    (`machining.yaml`, 255) : au-delà, 422 `part.file_name_too_long` (`max_chars`). Le
    nom (`filename`, et `filename*` décodé s'il est présent) est contrôlé avant la lecture
    du formulaire, dans les 64 premiers Ko du corps, puis de nouveau après nettoyage.
  - `POST /api/recipes/{id}/part` dont le formulaire multipart est illisible : 422
    `part.unreadable` au lieu du 400 de Starlette.

## Erreurs (à ajouter dans `errors.py`, `fr-FR.json`, `en-US.json`)

| Code | Paramètres | Cas |
| --- | --- | --- |
| `stock.exceeds_travel` | `axis`, `excess_mm` | le brut dépasse une course de la machine |
| `recipe.not_found` | `recipe_id` | recette inconnue |
| `profile.not_found` | `profile_id` | profil inconnu |
| `part.unsupported_format` | `extension` | fichier ni SVG ni DXF |
| `part.unreadable` | — | fichier illisible ou corrompu |
| `part.empty` | — | aucun contour exploitable |
| `part.exceeds_stock` | `axis`, `excess_mm` | la pièce (avec la marge) sort du brut |
| `recipe.unreadable` | `recipe_id` | fichier de recette abîmé (ajout tâche 3) |
| `part.too_large` | `max_mb` | fichier plus gros que `part_import.max_file_mb` (ajout tâche 4) |
| `part.not_found` | — | réglage du placement ou retrait de la pièce alors que la recette n'en a pas (ajout relecture, lot bis) |
| `part.too_complex` | `max_points` | dessin au-delà de `part_import.max_points` points (ajout relecture) |
| `stock.below_minimum` | `axis`, `min_mm` | dimension sous `stock_limits.min_dimension_mm` (ajout tâche 3) |
| `part.file_name_too_long` | `max_chars` | nom de fichier au-delà de `part_import.max_file_name_chars` caractères (ajout lot bis) |

## Glossaire (à ajouter au CLAUDE.md avant le code)

| Français | Code | English |
| --- | --- | --- |
| Recette brouillon | `recipe_draft` | Draft recipe |
| Profil actif | `active_profile` | Active profile |
| Profil d'exemple | `example_profile` | Example profile |
| Dossier de données | `data_dir` | Data folder |
| Géométrie de la pièce | `part_geometry` | Part geometry |
| Placement de la pièce | `part_placement` | Part placement |
| Marge | `margin` | Margin |
| Contour | `contour` | Contour |

## Critères d'acceptation

Serveur (pytest) :

- un brut dans les courses est enregistré et relu à l'identique ;
- un brut trop long en Y renvoie `stock.exceeds_travel` avec `axis = y` et l'excès exact ;
- une matière inconnue renvoie `material.unknown` ;
- une recette inconnue renvoie `recipe.not_found` ;
- le profil d'exemple est actif tant qu'aucun profil n'a été importé ;
- l'import FluidNC enregistre le profil, qui apparaît dans la liste ;
- les fichiers JSON écrits relisent en `Recipe` et `MachineProfile` valides ;
- un SVG de test (rectangle 100 × 50 mm avec un trou rond) donne une boîte englobante
  exacte à 0,05 mm près, en mm comme en px ;
- un DXF de test (même pièce, unités mm puis pouces) donne la même géométrie ;
- un fichier `.png` renvoie `part.unsupported_format`, un SVG vide `part.empty`,
  un fichier tronqué `part.unreadable` ;
- une pièce plus grande que le brut (marge comprise) renvoie `part.exceeds_stock` ;
- une rotation de 90° échange largeur et longueur de la boîte englobante.

Interface (vitest) :

- les trois options visibles sont présentes, la matière s'affiche traduite ;
- « Valider l'étape » est inactif tant qu'une dimension manque ;
- une erreur `stock.exceeds_travel` s'affiche traduite, avec l'axe et l'excès ;
- après import, le nom du fichier et les dimensions de la pièce s'affichent ;
- les erreurs `part.*` s'affichent traduites ;
- le passage en anglais ne laisse aucun texte français.

Revue humaine : maquette validée avant le code ; rendu 3D vérifié sur tablette.

## Tâches

| # | Agent | Tâche | Dépend de |
| --- | --- | --- | --- |
| 1 | architecte | glossaire et codes d'erreur ajoutés, modèles et API figés | validation de cette spec |
| 2 | designer-ux-ui | maquette de l'étape Brut (normal, vide, erreur, chargement, anglais) + fiche de remise | 1 |
| 3 | backend-python | `MachineProfileStore`, `RecipeStore`, routes brut, tests | 1 |
| 4 | backend-python | import SVG/DXF (adaptateurs typés), placement, contrôle des marges, routes pièce, tests | 1 |
| 5 | frontend | formulaire, import de fichier, appels API, erreurs traduites, vue 3D du brut et du contour (TresJS), tests | 2 validée, 3, 4 |
| 6 | relecteur | relecture de 3, 4 et 5 | 3, 4, 5 |

## Risques

- **TresJS** (rendu 3D) : nouvelle dépendance ; licence à vérifier (MIT attendue) et poids
  du rendu sur le mini-PC N150.
- **Dossier de données sous Windows** : chemins et droits d'écriture à tester.
- **Fichiers SVG et DXF hétérogènes** : chaque logiciel (Inkscape, LibreCAD, FreeCAD…)
  écrit différemment ; constituer un jeu de fichiers de test réels du fablab.
- **Fichiers envoyés** : taille maximale en configuration, contenu jamais exécuté,
  noms de fichiers assainis.
- **Profil d'exemple** : ne doit jamais servir à piloter la vraie machine ; il est
  marqué et l'étape Final le refusera (spec à venir).

## Décisions

- Import et placement de la pièce (SVG/DXF) : inclus dans cette spec.
- Enregistrement : fichiers JSON dans le dossier de données.
- Vue 3D (TresJS) : incluse dès cette spec.
