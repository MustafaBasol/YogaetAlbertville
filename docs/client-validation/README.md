# Cahier de validation des contenus (client)

- `Yoga-et-Vie-Albertville-Validation-des-contenus.docx` — document Word éditable à remettre à l'association.
- `screenshots/` — captures réelles du site local (WordPress, 1280 px de large), nommées par référence (`ACC-01.jpg`…).
- `../client-content-mapping.md` — table de correspondance **interne** (référence → emplacement dans le site).
- `../../tools/client-validation/` — scripts de génération (aucun accès au site en écriture). Chaîne : `extract`/`export` (rendu et contenus du site local) → `build_docx.py` → `run_build.sh` (PDF + sommaire) → `mapping_md.py`.

Document de travail : ne contient aucun mot de passe ni dump de base de données.

## Édition simplifiée

- `Yoga-et-Vie-Albertville-Validation-Simplifiee.docx` — version courte (≈ 40 pages) : une zone de réponse libre par section, mêmes références que le cahier complet (qui reste inchangé). C'est celle à privilégier pour l'association.
- Génération : `tools/client-validation/run_build_simplified.sh <pages.json> <data.json> <sortie>` (utilise `build_simplified.py` et les mêmes captures ; les grandes captures sont recadrées en haut, hors dépôt). Correspondance : section « Édition simplifiée » de `../client-content-mapping.md` (`mapping_simplified_md.py`).
