# Cahier de validation des contenus (client)

- `Yoga-et-Vie-Albertville-Validation-des-contenus.docx` — document Word éditable à remettre à l'association.
- `screenshots/` — captures réelles du site local (WordPress, 1280 px de large), nommées par référence (`ACC-01.jpg`…).
- `../client-content-mapping.md` — table de correspondance **interne** (référence → emplacement dans le site).
- `../../tools/client-validation/` — scripts de génération (aucun accès au site en écriture). Chaîne : `extract`/`export` (rendu et contenus du site local) → `build_docx.py` → `run_build.sh` (PDF + sommaire) → `mapping_md.py`.

Document de travail : ne contient aucun mot de passe ni dump de base de données.
