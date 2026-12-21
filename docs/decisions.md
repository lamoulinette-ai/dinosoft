# Décisions de cadrage

Le document de conception complet vit dans un doc partagé (Claude Docs) ; ce fichier
résume les décisions qui contraignent le code.

| Sujet | Décision |
| --- | --- |
| Machine | Module agnostique (`MachineDriver`). Premier pilote : famille grbl / FluidNC. |
| Machine du fablab | Machine maison dérivée de l'Open Maker Machine +, carte PiBot V4.96 Pro (ESP32, FluidNC). |
| Liaison | USB série pour piloter ; carte SD du contrôleur pour les longs usinages ; Wi-Fi pour le diagnostic seulement. |
| Matériaux | Fichiers de données (`backend/src/dinosoft/materials/data`), bois d'abord. |
| Usinage | 2,5D en phase 0, 3D (OpenCAMLib) en phase 1. |
| Dessin | Gabarits paramétriques + assistance IA dans Dinosoft ; import STEP/STL/OBJ/3MF/SVG/DXF, export STEP/STL. |
| Langues | Français par défaut, anglais fourni ; aucun texte en dur ; le serveur renvoie des codes d'erreur. |
| Licence | GPL-3.0-only. Briques non commerciales (CAD-Recode) en extensions facultatives. |
| Stockage | Fichiers JSON dans le dossier de données (`DINOSOFT_DATA_DIR`, sinon dossier utilisateur du système) : `profiles/`, `recipes/`, `state.json`. Une recette brouillon n'a pas encore de brut (`Recipe.stock` facultatif). |

## À relever lors de la première journée de tests

- [ ] `config.yaml` actuel de la carte (interface web FluidNC)
- [ ] Dimensions utiles du plateau
- [ ] Type de broche (défonceuse ou broche pilotée)
- [ ] Sonde câblée ? Sur quelle entrée ?
