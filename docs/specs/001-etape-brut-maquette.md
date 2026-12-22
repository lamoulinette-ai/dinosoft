# Fiche de remise — Étape Brut (spec 001)

Statut : **maquette validée le 21/12/2026** ; **révision validée le 22/12/2026** : la pièce
passe dans la vue 3D (rangée « Piste 1 » du canevas), le panneau ne défile plus.

## Révision du 22/12/2026 — pièce dans la vue 3D

- Le bloc « Pièce à réaliser » quitte le panneau et devient une barre sous la vue 3D,
  au-dessus du résumé textuel : libellé, icône fichier (ou indicateur de lecture), nom du
  fichier, dimensions « {x} × {y} mm · centrée sur le brut », bouton « Remplacer » (48 px).
- Sans pièce : la barre est un bouton en pointillés « Importer un dessin (SVG ou DXF) »
  suivi de « ou déposez-le sur la vue » ; la vue 3D accepte le glisser-déposer d'un fichier
  (cadre pointillé discret sur la vue tant qu'aucune pièce n'est importée, mis en évidence
  pendant le survol d'un fichier).
- Le panneau garde : titre, consigne, matière, dimensions, point zéro, mode Expert. Il
  doit tenir sans défilement à 1280 × 800, en français et en anglais, erreur affichée.
- Nouvelle clé i18n : `stock.orDrop` = « ou déposez-le sur la vue » / « or drop it on the view ».
- Critère d'acceptation ajouté : 10. À 1280 × 800, le panneau ne défile pas (FR, EN, avec
  et sans erreur) ; déposer un fichier SVG/DXF sur la vue lance l'import.
Maquette : canevas « Dinosoft — maquette de l'étape Brut » (tablette paysage 1280 × 800 :
logo, rempli FR, rempli EN, vide, erreur, import en cours, sombre, sombre en erreur).

## Écran : Brut — étape 1

**Objectif membre formé** : décrire son brut et importer sa pièce en moins d'une minute,
sans aide, et comprendre tout de suite pourquoi l'étape est refusée.

**Parcours**

1. Arrivée sur l'étape : matière « Pin » par défaut, dimensions vides, point zéro « Coin
   avant gauche », zone d'import de la pièce.
2. Saisie longueur, largeur, épaisseur (mm) : le brut apparaît dans la vue 3D sur le plateau.
3. Choix du point zéro (coin avant gauche ou centre, toujours sur le dessus) : le repère
   X/Y/Z se déplace dans la vue.
4. Import du dessin (SVG ou DXF) : carte « fichier » avec indicateur de lecture, puis nom,
   dimensions et « centrée sur le brut » ; contour dessiné sur le dessus du brut.
5. « Valider et continuer » (pied de page, à droite) : active seulement si tout est valide ;
   sinon une phrase à sa gauche dit ce qui manque.

**Changements par rapport à l'interface actuelle**

- Le bouton « Valider l'étape » du panneau disparaît : une seule action principale,
  « Valider et continuer », dans le pied de page (remplace « Étape suivante »).
- Badge « Profil d'exemple » dans l'en-tête tant qu'aucune vraie machine n'est importée.
- Barre de caméra au-dessus de la vue 3D : Dessus, Face, 3/4 (par défaut), Recadrer.
- Résumé textuel sous la vue 3D (accessibilité et relecture rapide).
- En-tête sombre avec le logo (D à plaques dorsales et trou de perçage), sélecteur FR/EN.
- Rail d'étapes relié par des traits ; étapes suivantes verrouillées (cadenas,
  `aria-disabled`, bordure pointillée) tant que l'étape courante n'est pas validée.
- Vue 3D sur fond sombre dans les deux thèmes : plateau en pointillés avec grille,
  brut bois (fil du bois, ombre portée), cotes longueur (avant) et largeur (côté droit).
- Légende des dimensions complétée par la course maximale : « (max 600 × 400 mm) ».
- « Recadrer » séparé du groupe de points de vue ; aides ⓘ en cible de 48 px.
- Pas de message « Tout est prêt » : le bouton actif suffit.

**Composants Quasar**

| Zone | Composant | Points importants |
| --- | --- | --- |
| Matière | `q-select` outlined | options depuis `/api/materials`, libellé `t('materials.<id>')`, hauteur 48 px |
| Dimensions | 3 × `q-input` outlined, `type="number"`, suffixe `mm` | grille 3 colonnes ; `error` + `error-message` sur le champ fautif |
| Point zéro | `q-btn-toggle` 2 options | `aria-pressed` ; hauteur ≥ 48 px |
| Pièce vide | `q-file` stylé en zone de dépôt | `accept=".svg,.dxf"` ; bordure pointillée couleur primaire |
| Pièce chargée | `q-item` + `q-btn` « Remplacer » | `q-spinner` pendant la lecture |
| Expert | `q-expansion-item` replié | contenu : nom, décalage X/Y, rotation, marge |
| Pied de page | `q-btn` primaire `size="lg"` | `disable` + raison affichée à gauche |
| Vue 3D | TresJS | plateau (pointillés), brut (3 faces), contour de la pièce, repère du zéro |

**Nouveaux composants**

- `StockViewport` : vue 3D TresJS + barre de caméra + résumé textuel. États : vide (texte
  d'invite), brut seul, brut + pièce, erreur (arêtes du brut en rouge, dépassement chiffré
  à côté), calcul en cours (pastille « Calcul du contour… »).
- `ExampleProfileBadge` : badge d'en-tête, icône + texte, visible si le profil actif est
  le profil d'exemple.

**États à implémenter** : normal, vide, erreur brut (`stock.exceeds_travel`), erreur pièce
(`part.*`), import en cours, anglais, thème sombre.

**Thème** : clair et sombre, mêmes jetons nommés (valeurs clair / sombre). La vue 3D, les
couleurs des axes et le primaire `#1f6f5c` du bouton principal ne changent pas.

| Jeton | Clair | Sombre |
| --- | --- | --- |
| `bg` | #f4f6f5 | #0e1412 |
| `header` | #16211d | #090d0c |
| `surface` | #ffffff | #18211e |
| `surface-2` | #fafbfa | #1f2a26 |
| `surface-3` | #eef1ef | #24302b |
| `border` | #d5dbd8 | #33413b |
| `divider` | #e3e8e5 | #2a3631 |
| `field-border` | #9aa5a0 | #62726b |
| `text` | #1d2522 | #e6ece9 |
| `text-2` | #3d4642 | #c3ccc8 |
| `muted` | #5b6661 | #9fada7 |
| `disabled` | #8a938f | #6f7c77 |
| `accent-icon` | #1f6f5c | #5cc0a3 |
| `accent-soft` | #e8f3f0 | #173a31 |
| `accent-text` | #174f42 | #8fdcc5 |
| `error-text` | #b71c1c | #ff8a80 |
| `error-border` | #c62828 | #ef5350 |

**Données attendues de l'API** : `Material.id` ; `Recipe.stock` (`x`, `y`, `z`,
`material_id`) ; `Recipe.work_zero` ; `PartGeometry` (`polylines`, `bounding_box`,
`source_unit`) ; `PartSource.file_name` et `placement` ; profil actif (`travel`, `id`,
indicateur d'exemple) ; erreurs `{code, params}`.

**Clés i18n** (nouvelles ; FR / EN)

| Clé | FR | EN |
| --- | --- | --- |
| `machine.exampleProfile` | Profil d'exemple | Example profile |
| `viewport.cameraTop` | Dessus | Top |
| `viewport.cameraFront` | Face | Front |
| `viewport.camera34` | 3/4 | 3/4 |
| `viewport.fit` | Recadrer | Fit |
| `viewport.bed` | Plateau {x} × {y} mm | Bed {x} × {y} mm |
| `viewport.emptyHint` | Saisissez les dimensions du brut pour le voir ici. | Enter the stock dimensions to see it here. |
| `viewport.computing` | Calcul du contour… | Computing the contour… |
| `stock.material` | Matière | Material |
| `stock.dimensions` | Dimensions du brut | Stock dimensions |
| `stock.length` | Longueur (X) | Length (X) |
| `stock.width` | Largeur (Y) | Width (Y) |
| `stock.thickness` | Épaisseur (Z) | Thickness (Z) |
| `stock.zero` | Point zéro (dessus du brut) | Zero point (top of stock) |
| `stock.zeroCorner` | Coin avant gauche | Front-left corner |
| `stock.zeroCenter` | Centre | Centre |
| `stock.part` | Pièce à réaliser | Part to make |
| `stock.importPart` | Importer un dessin (SVG ou DXF) | Import a drawing (SVG or DXF) |
| `stock.replace` | Remplacer | Replace |
| `stock.partCentred` | {x} × {y} mm · centrée sur le brut | {x} × {y} mm · centred on the stock |
| `stock.reading` | Lecture du dessin… | Reading the drawing… |
| `options.expertStockHint` | Nom, position, rotation, marge | Name, position, rotation, margin |
| `workflow.validateContinue` | Valider et continuer | Validate and continue |
| `workflow.reasonDimensions` | Renseignez les dimensions du brut. | Enter the stock dimensions. |
| `workflow.reasonFix` | Corrigez les valeurs signalées pour continuer. | Fix the highlighted values to continue. |
| `workflow.reasonReading` | Lecture du dessin en cours… | Reading the drawing… |
| `stock.max` | (max {x} × {y} mm) | (max {x} × {y} mm) |
| `stock.helpMaterial` | Aide sur la matière | Help on material |
| `stock.helpZero` | Aide sur le point zéro | Help on zero point |
| `viewport.summary` | Brut {x} × {y} × {z} mm en {material}… | {material} stock {x} × {y} × {z} mm… |

**Accessibilité**

- Chaque champ a un `label` ; erreurs en `role="alert"` et `aria-invalid` sur le champ.
- État machine et badge : icône + texte, jamais la couleur seule.
- Repère X/Y/Z : lettres en plus des couleurs ; libellés avec halo sombre (contraste ≥ 4,5:1).
- Étapes verrouillées : cadenas + `aria-disabled`, pas seulement la couleur.
- Contrastes AA vérifiés en clair et en sombre.
- Vue 3D : `role="img"` avec le résumé textuel en `aria-label`, résumé aussi affiché.
- Animations (indicateurs de chargement) coupées si « réduire les animations ».

**Critères d'acceptation**

1. Au plus 4 options visibles ; le mode Expert est replié par défaut.
2. « Valider et continuer » inactif tant qu'une dimension manque, qu'une erreur est
   affichée ou qu'un import est en cours, avec la raison affichée à côté.
3. Une erreur `stock.exceeds_travel` surligne le champ de l'axe concerné et affiche le
   message traduit avec l'excès en mm ; la vue 3D montre le dépassement.
4. Après import, nom du fichier et dimensions de la pièce s'affichent ; le contour est
   dessiné centré sur le brut.
5. En anglais, aucun texte français et aucun libellé tronqué à 1280 × 800.
6. Cibles tactiles ≥ 48 px ; texte courant ≥ 16 px (libellés de champs 14–15 px).
7. Le badge « Profil d'exemple » est visible tant que le profil actif est l'exemple.
8. Les étapes 2 à 5 sont verrouillées (cadenas, `aria-disabled`) tant que le brut n'est pas validé.
9. Le thème sombre suit le réglage du système et peut être forcé ; aucun texte sous 4,5:1.
