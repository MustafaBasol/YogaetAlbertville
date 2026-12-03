# Ajoute à docs/client-content-mapping.md la correspondance de l'édition simplifiée
# Usage : python3 mapping_simplified_md.py <_mapping.json original> <_trace_simplified.json> <docs/client-content-mapping.md>
import json, re, sys
orig = [x["ref"] for x in json.load(open(sys.argv[1]))]
by = {t[0]: t for t in json.load(open(sys.argv[2]))}
lab = {"retenue": "retenue (section propre)", "regroupée": "regroupée (ID conservé dans le titre du groupe)",
       "renvoi": "partagée par renvoi (contenu maître ailleurs)", "traitée en interne": "traitée en interne"}
BT = "`"
L = ["<!-- SIMPLIFIED-START -->", "", "## Édition simplifiée du cahier (Yoga-et-Vie-Albertville-Validation-Simplifiee.docx)", "",
     "Deuxième version destinée à l’association (≈ 40 pages), générée par `tools/client-validation/build_simplified.py` à partir des mêmes données que le cahier complet, qui reste inchangé. "
     "**Les références (ACC-02, CRS-03…) sont identiques** : tout ce qui est décrit plus haut (objet WP, pattern, fichiers, méthode) reste valable pour chacune.", "",
     "**Balises des contrôles de contenu Word (nouvelle édition)** : une section = `<RÉF>|choix|conserver|modifier|supprimer|deplacer` (cases) + **`<RÉF>|contenu`** (zone libre « Nouveau contenu souhaité / modifications ») "
     "+ `<RÉF>|photo` (nom du fichier, si applicable). Section regroupée : préfixe = références jointes par `+` (ex. `GEN-01+GEN-02|contenu`). Renvoi : `<RÉF>|choix|different` + `<RÉF>|contenu`. "
     "Fiches : `CRS-02|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info` ; `ENS-01|nom, cours, presentation, photo, info` ; `EVE-01|titre, court, date, horaire, lieu, bouton, texte, photo, info`. "
     "Légal : `LEG|<champ>`. Fin de chapitre : `FIN-<CHAPITRE>|contenu`. Demandes générales : `FIN|contenu`.", "",
     "**Règle d’interprétation** : une zone laissée vide n’est **pas** une validation du contenu provisoire ; seule une case « À conserver » cochée vaut confirmation. Le reste est à revoir avec l’association avant publication.", "",
     "| Réf. d’origine | Statut dans l’édition simplifiée | Où dans le document | Balises |", "|---|---|---|---|"]
for r in orig:
    t = by[r]
    if r in ("GEN-05", "GEN-07"):
        st = "traitée en interne — non applicable à la validation par le client (page introuvable / descriptions pour les moteurs de recherche) ; simple mention dans « Éléments que nous gérons pour vous »"
    elif r == "GEN-06":
        st = "traitée en interne — bandeau de démonstration retiré à la mise en ligne ; mentionné au client"
    elif r == "CRS-07":
        st = "regroupée avec CRS-06 (fiche vierge réutilisable)"
    else:
        st = lab[t[1]]
    L.append(f"| {r} | {st} | {t[2]} | {BT}{t[3]}{BT} |")
L += ["", "Autres éléments : `FIN-GEN/ACC/YOG/COU/ASS/EVT/INF/CON/LEG|contenu` remplacent les 4 zones de fin de chapitre du cahier complet ; `FIN|verif|…` = récapitulatif avant envoi. "
      "Les captures mobiles MOB-01…06 ne sont pas des références (3 sont reprises au chapitre 1). Les plans de page MAP-* du cahier complet ne sont pas repris (illisibles à cette échelle).",
      "", "<!-- SIMPLIFIED-END -->", ""]
s = open(sys.argv[3]).read()
s = re.sub(r"<!-- SIMPLIFIED-START -->.*?<!-- SIMPLIFIED-END -->\n?", "", s, flags=re.S)
open(sys.argv[3], "w").write(s.rstrip("\n") + "\n\n" + "\n".join(L))
print("OK", len(orig))
