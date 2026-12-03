# Génère docs/client-content-mapping.md à partir de _mapping.json (produit par build_docx.py)
import json, sys, re
M = json.load(open(sys.argv[1])); out = sys.argv[2]
order = ["GEN","HDR","ACC","YOG","COU","FIC","CRS","ASS","ENS","EVT","EVE","ACT","INF","CON","LEG","CNF","FTR","PHO"]
titles = {"GEN":"A. Éléments généraux","HDR":"B. En-tête et menu","ACC":"C. Accueil","YOG":"D. Le yoga","COU":"E. Les cours","FIC":"F. Pages de cours (gabarit)","CRS":"F. Fiches cours","ASS":"G. L’association","ENS":"G. Fiches enseignant·e·s","EVT":"H–I. Événements & actualités (pages)","EVE":"I. Fiches événements","ACT":"I. Fiches actualités","INF":"J. Infos pratiques","CON":"K. Contact","LEG":"L. Mentions légales","CNF":"M. Politique de confidentialité","FTR":"N. Pied de page","PHO":"O. Photos et documents"}
L = []
w = L.append
w("# Correspondance cahier de validation ↔ site (usage interne développeur)\n")
w("> **Document interne — ne pas transmettre au client.** Il relie chaque référence du cahier Word `Yoga-et-Vie-Albertville-Validation-des-contenus.docx` à son emplacement exact dans le site (WordPress + thème `yoga-et-vie` + extension `yoga-et-vie-core`). Généré par `tools/client-validation/` à partir du rendu réel de la branche `claude/tender-mayer-25xspk` @ `f1608d7`.\n")
w("## Comment lire ce document\n")
w("- **Réf.** : identifiant stable utilisé dans le cahier, les captures (`docs/client-validation/screenshots/<RÉF>.jpg`) et les noms de fichiers photo (`<RÉF>-description.jpg`).")
w("- **Contenu stocké en base** : les pages sont créées à partir des *patterns* du thème par `tools/seed-demo-content.php` (`yev_seed_pattern`) : le contenu est **copié dans chaque page**. Modifier un pattern **ne met pas à jour** les pages existantes. Une section présente sur plusieurs pages (ex. `GEN-04`, `YOG-05`, `ACC-04`, `INF-03`) doit être modifiée **à chaque endroit** listé.")
w("- **Titre / sous-titre des bandeaux de page** (`-01`) : titre de la page WordPress + champ **Extrait** de la page (utilisé aussi comme meta description, `inc/seo.php`).")
w("- **Planning, cartes de cours, cartes d’événements** : générés dynamiquement (Boucle de requête + Block Bindings `yoga-et-vie/field`) → on modifie les **fiches** `CRS-xx` / `EVE-xx`, jamais le bloc.")
w("- Les ID WordPress ci-dessous sont ceux de la base de **démonstration locale** (SQLite) ; en production, identifier les contenus par **slug**.")
w("- Les cases cochées / zones du cahier portent des **balises** de contrôle de contenu : `<RÉF>|<champ>` (ex. `ACC-02|texte`, `CRS-03|jour|mardi`). Elles se lisent avec n’importe quelle bibliothèque DOCX (`w:sdt/w:sdtPr/w:tag`).")
w("- Méthode d’implémentation par défaut : éditer le contenu de la page (éditeur de blocs ou `wp post update`), **sans modifier le thème**, sauf mention contraire. Rien ici ne doit être appliqué avant validation du client.\n")
w("## Pages publiques inventoriées\n")
w("| Page | URL | ID démo | Références |\n|---|---|---|---|")
for r in [("Accueil","/","4","ACC-01…08"),("Le yoga","/le-yoga/","5","YOG-01…06"),("Les cours","/les-cours/","6","COU-01…04"),("L’association","/association/","7","ASS-01…06, ENS-01…04"),("Événements & actualités","/evenements/","8","EVT-01…02"),("Infos pratiques","/infos-pratiques/","9","INF-01…08"),("Contact","/contact/","10","CON-01…04"),("Mentions légales","/mentions-legales/","11","LEG-01…05"),("Politique de confidentialité","/politique-de-confidentialite/","12","CNF-01…08"),("Cours (×5)","/cours/yoga-pour-tous/, /cours/yoga-doux/, /cours/yoga-debutants/, /cours/respiration-relaxation/, /cours/yoga-pratique-reguliere/","13–17","FIC-01…03, CRS-01…07"),("Événements/actualités (×4)","/assemblee-generale/, /atelier-decouverte-respiration/, /stage-respirer-sancrer/, /bienvenue-nouveau-site/","24, 22, 20, 18","EVT-03…04, EVE-01…04, ACT-01…02"),("Archives automatiques","/category/evenements/, /category/actualites/","—","(même présentation que EVT-02 ; aucun texte propre)"),("Page 404","toute adresse inexistante","—","GEN-05")]:
    w("| " + " | ".join(r) + " |")
w("\nÉléments transversaux : `GEN-01…07` (toutes pages), `HDR-01…02` (en-tête), `FTR-01…04` (pied de page).\n")
groups = {}
for m in M:
    groups.setdefault(m["ref"][:3], []).append(m)
for g in order:
    if g not in groups: continue
    w(f"## {titles[g]}\n")
    for m in groups[g]:
        w(f"### {m['ref']} — {m['name']}\n")
        w(f"- **Page(s)** : {m['page']}")
        w(f"- **URL publique** : `{m['url']}`" if not m['url'].startswith('`') else f"- **URL publique** : {m['url']}")
        w(f"- **Objet WordPress** : {m['wp']}")
        w(f"- **Pattern / bloc** : {m['pattern']}")
        w(f"- **Source de contenu dynamique** : {m['dyn']}")
        w(f"- **Fichiers thème/extension** : {m['files']}")
        w(f"- **Remplacement d’image** : {m['img']}")
        w(f"- **Méthode** : {m['method']}\n")
w("## Contrôles de contenu du cahier (convention de balises)\n")
w("`<RÉF>|choix|conserver|modifier|supprimer|deplacer` · `<RÉF>|titre` · `<RÉF>|soustitre` · `<RÉF>|texte` · `<RÉF>|image|conserver|remplacer|supprimer` · `<RÉF>|fichierN` · `<RÉF>|alt` · `<RÉF>|boutonN_texte` · `<RÉF>|boutonN_lien` · `<RÉF>|remarques` · `FIN-<CHAP>|supprimer|ajouter|ordre|remarques` (fin de chapitre) · `FIN|…` (demandes générales) · `PHO|…` (inventaire).")
w("\n## Pièges connus\n")
w("1. `ACC-03` (4 cartes) et `ASS-04` (cartes enseignant·e·s) sont **statiques** : indépendantes des fiches cours et du champ « Enseignant·e ».")
w("2. Une fiche cours = un créneau hebdomadaire. Un cours bi-hebdomadaire = deux contenus `yev_cours`.")
w("3. Le libellé de menu « Événements » (`HDR-01`) diffère du titre de la page « Événements & actualités ».")
w("4. `yev_event_date` n’est pas la date affichée en bas des cartes (celle-ci est la date de **publication** de l’article) ; l’ordre des cartes suit la date de publication.")
w("5. Les dates apparaissent en anglais dans l’environnement local (pack de langue `fr_FR` indisponible hors ligne) ; elles seront en français une fois le pack installé.")
w("6. « Dernière mise à jour » (mentions légales/confidentialité) n’affiche rien tant que la page n’a pas été modifiée après sa création (bloc Date de publication, type *modified*).")
w("7. Le bandeau « Site en préparation » (`GEN-06`) et le mode démonstration du formulaire (`CON-02`) se désactivent dans *Réglages › Yoga et Vie*.")
open(out, "w").write("\n".join(L) + "\n")
print("OK", len(M))
