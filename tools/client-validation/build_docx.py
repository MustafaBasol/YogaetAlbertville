# -*- coding: utf-8 -*-
"""Génère le cahier de validation des contenus (DOCX) et la table de correspondance interne.

Usage :
  python3 build_docx.py <pages.json> <data.json> <dossier_captures> <dossier_sortie> [pages_toc.json]

- pages.json : extraction du rendu réel du site (voir extract.js)
- data.json  : export WordPress des cours et articles (voir export.php)
Aucune donnée du site n'est modifiée.
"""
import json
import os
import sys
import re

from docx_lib import *  # noqa
from docx.shared import Pt, Cm

PAGES_JSON, DATA_JSON, SHOTS, OUT = sys.argv[1:5]
TOC_PAGES = json.load(open(sys.argv[5])) if len(sys.argv) > 5 and os.path.exists(sys.argv[5]) else {}
LOGO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo-yoga-et-vie.png")
FILENAME = "Yoga-et-Vie-Albertville-Validation-des-contenus.docx"

PAGES = json.load(open(PAGES_JSON))
DATA = {d["slug"]: d for d in json.load(open(DATA_JSON))}

THEME = "wordpress/wp-content/themes/yoga-et-vie"
PLUG = "wordpress/wp-content/plugins/yoga-et-vie-core"

B = Builder()
MAPPING = []  # lignes pour docs/client-content-mapping.md
INV_IMAGES = []  # images à remplacer, pour l'inventaire final

HREF_NAMES = {
    "/les-cours/": "page « Les cours »", "/contact/": "page « Contact »", "/association/": "page « L’association »",
    "/infos-pratiques/": "page « Infos pratiques »", "/evenements/": "page « Événements & actualités »",
    "/": "page « Accueil »", "/le-yoga/": "page « Le yoga »",
}

# ---------------------------------------------------------------------------
# Extraction du texte réel affiché (depuis le rendu du site)
# ---------------------------------------------------------------------------

def current(url, idxs, auto=False, band=False, skip_eyebrow=False):
    """Retourne (eyebrow, title, subtitle, lignes, boutons, images) pour les sections idxs de la page url."""
    secs = PAGES[url]["sections"]
    eyebrow, title, subtitle = None, None, None
    lines, buttons, images = [], [], []
    seen_auto = False
    prev_bq = None
    for i in idxs:
        for it in secs[i]["items"]:
            t = it["t"]
            if t == "li" and "\n" in it["text"] and auto:
                seen_auto = True
                continue
            if seen_auto and t != "btn":
                continue
            if t == "btn":
                buttons.append((it["text"], it.get("href") or ""))
            elif t == "img":
                images.append((os.path.basename(it["src"]), it.get("alt") or ""))
            elif t in ("field", "label", "button", "div", "time"):
                continue
            elif t == "p" and "eyebrow" in it.get("cls", ""):
                eyebrow = it["text"]
            elif t in ("h1",) or (t == "h2" and title is None):
                if title is None:
                    title = it["text"]
                else:
                    lines.append(("h", it["text"]))
            elif t == "h2":
                lines.append(("h", it["text"]))
            elif t == "h3":
                lines.append(("h", it["text"]))
            elif t == "summary":
                lines.append(("h", it["text"]))
            elif t == "blockquote":
                prev_bq = it["text"].split("\n")[0].strip()
                lines.append(("p", it["text"].replace("\n\n", " — ").replace("\n", " ")))
            elif t == "p":
                if re.fullmatch(r"\d", it["text"].strip()):
                    continue
                if prev_bq and it["text"].strip() == prev_bq:
                    continue
                if band and subtitle is None and title is not None and not lines:
                    subtitle = it["text"]
                else:
                    lines.append(("p", it["text"].replace("\n", " / ")))
            elif t == "li":
                lines.append(("li", it["text"]))
    return eyebrow, title, subtitle, lines, buttons, images


def cur_rows(url, idxs, auto=False, band=False, img_desc=None, extra=None, hide_title=False):
    eb, title, sub, lines, buttons, images = current(url, idxs, auto, band)
    rows = []
    if eb:
        rows.append(("Petit titre (au-dessus du titre)", eb))
    if title and not hide_title:
        rows.append(("Titre actuel", title))
    if sub:
        rows.append(("Sous-titre actuel", sub))
    if lines:
        rows.append(("Texte actuel", lines))
    if extra:
        rows.extend(extra)
    for n, (lab, href) in enumerate(buttons, 1):
        dest = HREF_NAMES.get(href, href)
        rows.append((f"Bouton {n}" if len(buttons) > 1 else "Bouton", f"« {lab} » → mène à la {dest}" if dest.startswith("page") else f"« {lab} » → {dest}"))
    if img_desc:
        for n, d in enumerate(img_desc, 1):
            rows.append((f"Image {n}" if len(img_desc) > 1 else "Image", d))
    return rows, {"buttons": len(buttons), "images": len(img_desc or [])}


# ---------------------------------------------------------------------------
# Gabarits de sections
# ---------------------------------------------------------------------------

def shot(ref):
    return os.path.join(SHOTS, ref + ".jpg")


def register(ref, name, page, url, **mp):
    MAPPING.append(dict(ref=ref, name=name, page=page, url=url, **mp))


def meta_line(page, url, pos=None):
    txt = f"Page du site : **{page}**   ·   Adresse : {url}"
    if pos:
        txt += f"   ·   {pos}"
    B.para(txt, size=8.5, color=TAUPE, after=3, keep_next=True)


def section(ref, name, page, url, rows, *, pos=None, title=False, sub=False, text=True, nimg=0, nbtn=0,
            move=True, remove=True, note=None, max_h=7.4, extra_fields=None, text_h=2.2, mp=None, text_label="Nouveau texte souhaité",
            title_label="Nouveau titre souhaité", sub_label="Nouveau sous-titre souhaité", hint_text=None):
    hp = B.heading(f"{ref} — {name}", 2)
    if not ref.endswith("-01"):
        hp.paragraph_format.page_break_before = True
    meta_line(page, url, pos)
    if note:
        B.para(note, size=9, color=TAUPE, italic=True, after=3, keep_next=True)
    B.picture(shot(ref), max_w=17.0, max_h=max_h, caption=f"Capture réelle du site — {ref}")
    B.para("Ce qui est affiché actuellement", style=None, bold=True, size=10, color=SAGE_DARK, after=2, keep_next=True)
    B.label_table(rows)
    opts = [("conserver", "Conserver cette section telle quelle"), ("modifier", "Modifier cette section")]
    if remove:
        opts.append(("supprimer", "Supprimer cette section"))
    if move:
        opts.append(("deplacer", "Déplacer cette section"))
    B.choice_table(ref, "choix", "Votre choix :", opts)
    f = []
    if title:
        f.append(("titre", title_label, 0.9, None))
    if sub:
        f.append(("soustitre", sub_label, 0.9, None))
    if text:
        f.append(("texte", text_label, text_h, hint_text))
    if extra_fields:
        f.extend(extra_fields)
    if f:
        B.field_table(ref, f)
    if nimg:
        B.choice_table(ref, "image", "Image :", [("conserver", "Conserver l’image actuelle"), ("remplacer", "Remplacer l’image"),
                                                  ("supprimer", "Supprimer l’image")])
        ff = []
        for n in range(1, nimg + 1):
            sfx = f" {n}" if nimg > 1 else ""
            ff.append((f"fichier{n}", f"Nom du fichier photo{sfx}", 0.8, f"ex. {ref}-photo-….jpg"))
        ff.append(("alt", "Description de l’image", 0.8, "Une phrase, pour les personnes qui ne voient pas l’image (facultatif)"))
        B.field_table(ref, ff)
    bf = []
    for n in range(1, nbtn + 1):
        sfx = f" {n}" if nbtn > 1 else ""
        bf.append((f"bouton{n}_texte", f"Texte du bouton{sfx}", 0.9, None))
        bf.append((f"bouton{n}_lien", f"Destination du bouton{sfx}", 0.9, "Page du site ou adresse internet"))
    if bf:
        B.field_table(ref, bf)
    B.field_table(ref, [("remarques", "Autres remarques", 1.4, "Si vous déplacez la section : indiquez où (ex. « après XXX-02 »)" if move else None)])
    if mp:
        register(ref, name, page, url, **mp)


def section_xref(ref, name, page, url, master, master_page, mp=None, why=None):
    B.heading(f"{ref} — {name}", 2)
    meta_line(page, url)
    B.picture(shot(ref) if os.path.exists(shot(ref)) else shot(master), max_w=9.5, max_h=5.2,
              caption=f"Capture réelle du site — {ref}")
    B.callout(
        [f"Cette section reprend **le même contenu** que **{master}** ({master_page}). "
         "Vous n’avez qu’une seule réponse à donner : celle que vous écrirez en " + master + "."
         + (f" {why}" if why else "")],
        fill=SAND, color=INK,
    )
    B.choice_table(ref, "choix", "Votre choix :", [("meme", f"Même choix que {master}"), ("different", "Je souhaite un contenu différent ici")])
    B.field_table(ref, [("different_texte", "Contenu différent souhaité (si besoin)", 1.4, None)])
    if mp:
        register(ref, name, page, url, **mp)


def page_map(file, items, max_h=12.0):
    t = B.doc.add_table(rows=1, cols=2)
    B.table_borders(t, BEIGE, 4, inside=False)
    l, r = t.rows[0].cells
    B.cell_margins(l); B.cell_margins(r, 100, 100, 200, 100)
    B.shade(l, "FFFFFF")
    p = l.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    from PIL import Image as _I
    with _I.open(file) as im:
        w, h = im.size
    wcm = min(4.6, max_h * w / h)
    p.add_run().add_picture(file, width=Cm(wcm))
    B._runs(r.paragraphs[0], "Plan de la page", 11, SAGE_DARK, True)
    for ref, name in items:
        q = r.add_paragraph(); q.paragraph_format.space_after = Pt(3)
        B._runs(q, f"**{ref}**  {fr(name)}", 9.5)
    q = r.add_paragraph(); q.paragraph_format.space_before = Pt(6)
    B._runs(q, "À gauche : vue réduite de la page, avec les références repérées en orange. Les détails de chaque section suivent.", 8.5, TAUPE, None, True)
    B.no_split(t.rows[0])
    B.set_widths(t, [5.6, 11.4])
    B.spacer(4)


def chapter_end(chap, label):
    B.heading(f"Pour terminer : {label}", 3)
    B.para("Utilisez ces zones pour tout ce qui concerne l’ensemble de cette page.", size=9, color=TAUPE, after=3, keep_next=True)
    B.field_table(f"FIN-{chap}", [
        ("supprimer", "Sections à supprimer", 1.5, "Indiquez les références (ex. ACC-04)"),
        ("ajouter", "Nouvelles sections à ajouter", 2.2, "Décrivez le contenu souhaité et, si possible, la place"),
        ("ordre", "Ordre des sections souhaité", 1.5, "ex. ACC-01, ACC-03, ACC-02…"),
        ("remarques", "Autres remarques", 1.8, None),
    ])


def chapter(letter, title, intro=None):
    B.heading(f"{letter}. {title}", 1)
    if intro:
        B.para(intro, after=6)


# ---------------------------------------------------------------------------
# COUVERTURE
# ---------------------------------------------------------------------------

def cover():
    d = B.doc
    t = d.add_table(rows=1, cols=1)
    B.set_widths(t, [17.0])
    c = t.rows[0].cells[0]
    B.shade(c, SAGE_DARK)
    B.cell_margins(c, 220, 220, 300, 300)
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("NOUVEAU SITE INTERNET")
    r.font.size = Pt(11); r.font.color.rgb = rgb("FFFFFF"); r.bold = True
    r.font.name = FONT_BODY
    B.para("", after=14)
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(LOGO, width=Cm(5.2))
    B.para("", after=6)
    p = B.para("Yoga et Vie Albertville", align="center", size=30, color=FOREST, after=2)
    for r in p.runs:
        r.font.name = FONT_HEAD
    p = B.para("Nouveau site internet", align="center", size=20, color=SAGE_DARK, after=2)
    for r in p.runs:
        r.font.name = FONT_HEAD
    p = B.para("Cahier de validation des contenus", align="center", size=20, color=CLAY, after=14)
    for r in p.runs:
        r.font.name = FONT_HEAD
    B.para("Document de travail à compléter par l’association\navant la mise en ligne du nouveau site".replace("\n", " "),
           align="center", size=13, color=TAUPE, after=26)
    B.callout(["Ce document présente, page par page et section par section, ce qui apparaît aujourd’hui sur la version "
               "de démonstration du nouveau site. Sous chaque section, vous pouvez écrire ce que vous souhaitez à la place."],
              fill=SAGE_LIGHT, title="À quoi sert ce document ?")
    t2 = d.add_table(rows=0, cols=2)
    B.table_borders(t2, SAGE, 4)
    for lab in ("Association", "Document rempli par (nom et fonction)", "Date de retour du document", "Adresse e-mail pour nous joindre"):
        row = t2.add_row()
        B.no_split(row)
        B.min_height(row, 0.9)
        lc, vc = row.cells
        B.shade(lc, SAND)
        B.cell_margins(lc); B.cell_margins(vc)
        B._runs(lc.paragraphs[0], lab, 9.5, FOREST, True)
        B.sdt_block(vc, "COUVERTURE|" + lab, lab)
    B.set_widths(t2, [6.2, 10.8])
    B.para("", after=10)
    B.para("Version 1 — décembre 2026", align="center", size=9, color=TAUPE)


# ---------------------------------------------------------------------------
# INTRODUCTION
# ---------------------------------------------------------------------------

def introduction():
    B.heading("Sommaire", 1, toc=False)
    B.toc_placeholder()
    B.heading("Avant de commencer", 1, toc=True)
    B.heading("Bienvenue", 2)
    B.para("Le nouveau site de l’association Yoga et Vie Albertville est prêt sous la forme d’une **version de démonstration**. "
           "Ce document vous permet de la relire tranquillement et de nous dire, section par section, ce que vous souhaitez garder, "
           "modifier, supprimer ou ajouter.")
    B.bullets([
        "Le site actuellement visible est une **démonstration** : les textes, les images, les dates et les informations pratiques sont **provisoires**.",
        "Chaque section du site est présentée **séparément** dans ce document, avec une **vraie image du site** et le **texte exact** qui s’y trouve.",
        "Vous pouvez **conserver, modifier, supprimer ou déplacer** n’importe quelle section.",
        "Vous pouvez **demander de nouvelles sections** : des zones libres sont prévues à la fin de chaque page.",
        "Les textes de remplacement s’écrivent **directement dans le document**, dans les cases prévues sous chaque section.",
        "Les photos s’envoient **séparément**, en utilisant les **numéros de référence** du document (voir le chapitre « Photos et documents »).",
        "Ce qui ne doit pas changer peut simplement être marqué « **À conserver** » : il suffit de cocher la case.",
        "Vous n’avez **pas besoin de connaître WordPress** ni le fonctionnement d’un site internet. Écrivez comme vous le feriez dans un courrier ou un e-mail.",
    ])
    B.heading("Comment remplir ce document", 2)
    steps = [
        ("1", "Repérez la section", "Chaque section a un numéro de référence (par exemple **ACC-02**) et une capture d’écran du site."),
        ("2", "Cochez votre choix", "Cliquez sur la petite case ☐ : une croix apparaît. Une seule réponse par section suffit."),
        ("3", "Écrivez votre texte", "Cliquez dans la zone grise sous « Nouveau texte souhaité » et écrivez. La zone s’agrandit toute seule."),
        ("4", "Envoyez-nous le document", "Enregistrez-le (Fichier > Enregistrer sous) et renvoyez-le avec vos photos."),
    ]
    t = B.doc.add_table(rows=0, cols=3)
    B.table_borders(t, BEIGE)
    for n, ti, tx in steps:
        row = t.add_row(); B.no_split(row)
        a, b, c = row.cells
        B.shade(a, CLAY); B.shade(b, SAND)
        for x in (a, b, c):
            B.cell_margins(x, 90, 90, 110, 110)
        pa = a.paragraphs[0]; pa.alignment = WD_ALIGN_PARAGRAPH.CENTER
        B._runs(pa, n, 14, "FFFFFF", True)
        B._runs(b.paragraphs[0], ti, 10, FOREST, True)
        B._runs(c.paragraphs[0], fr(tx), 9.5)
    B.set_widths(t, [1.1, 4.4, 11.5])
    B.spacer(6)
    B.callout([
        "**Vous ne savez pas quoi écrire ?** Laissez la zone vide : nous garderons le texte actuel, ou nous vous recontacterons.",
        "**Une information n’est pas encore connue ?** Écrivez « à confirmer » : le site l’affichera ainsi en attendant.",
        "**Vous préférez écrire dans un autre document ?** Pas de souci : indiquez simplement la référence de la section (ex. ACC-02) en tête de chaque texte.",
    ], fill=SAND, color=INK, title="Bon à savoir")
    B.heading("Comprendre les références", 2)
    B.para("Chaque section porte une référence formée de trois lettres, d’un tiret et d’un numéro. "
           "Ce même numéro sert partout : dans ce document, dans le nom de vos photos et dans nos échanges.")
    refs = [
        ("GEN", "Éléments généraux du site (logo, couleurs, bandeaux…)"), ("HDR", "En-tête et menu de navigation"),
        ("ACC", "Page d’accueil"), ("YOG", "Page « Le yoga »"), ("COU", "Page « Les cours »"),
        ("FIC / CRS", "Pages de présentation d’un cours / fiches à remplir pour chaque cours"),
        ("ASS / ENS", "Page « L’association » / fiches des enseignant·e·s"),
        ("EVT / EVE / ACT", "Page « Événements & actualités » / fiches d’événements et d’actualités"),
        ("INF", "Page « Infos pratiques »"), ("CON", "Page « Contact »"),
        ("LEG", "Mentions légales"), ("CNF", "Politique de confidentialité"), ("FTR", "Pied de page"),
        ("PHO", "Inventaire des photos et documents"),
    ]
    B.label_table([(a, b) for a, b in refs], widths=(3.0, 14.0))
    B.callout(["**Contenus qui reviennent sur plusieurs pages.** Certaines sections (par exemple « Envie d’essayer ? » ou les questions fréquentes) "
               "apparaissent à plusieurs endroits du site. Elles ne sont à valider **qu’une seule fois** : les autres emplacements renvoient "
               "vers cette première réponse."], fill=SAGE_LIGHT, title="Pour ne pas répéter les mêmes réponses")
    B.heading("Ce que ce document ne couvre pas", 2)
    B.para("Les aspects techniques (hébergement, nom de domaine, sécurité, performance, réglages internes) seront traités par nous. "
           "Les textes juridiques seront **finalisés avant la mise en ligne** : vous nous fournissez les informations qui concernent l’association, "
           "nous nous occupons de la forme (voir les chapitres « Mentions légales » et « Politique de confidentialité »).")
    B.heading("Pages du site et leurs références", 2)
    rows = [
        ("Accueil", "/", "ACC-01 à ACC-08"), ("Le yoga", "/le-yoga/", "YOG-01 à YOG-06"), ("Les cours", "/les-cours/", "COU-01 à COU-04"),
        ("Une page de cours (×5)", "/cours/…", "FIC-01 à FIC-03, fiches CRS-01 à CRS-07"), ("L’association", "/association/", "ASS-01 à ASS-06, fiches ENS-01 à ENS-04"),
        ("Événements & actualités", "/evenements/", "EVT-01, EVT-02"), ("Une page d’événement ou d’actualité (×4)", "/nom-de-l-article/", "EVT-03, EVT-04, fiches EVE-01 à EVE-04, ACT-01 à ACT-02"),
        ("Infos pratiques", "/infos-pratiques/", "INF-01 à INF-08"), ("Contact", "/contact/", "CON-01 à CON-04"),
        ("Mentions légales", "/mentions-legales/", "LEG-01 à LEG-05"), ("Politique de confidentialité", "/politique-de-confidentialite/", "CNF-01 à CNF-08"),
        ("Sur toutes les pages", "—", "GEN-01 à GEN-07, HDR-01 à HDR-02, FTR-01 à FTR-04"),
    ]
    t = B.doc.add_table(rows=1, cols=3)
    B.table_borders(t, BEIGE)
    for c, txt in zip(t.rows[0].cells, ("Page", "Adresse", "Références")):
        B.shade(c, SAGE_DARK); B.cell_margins(c)
        B._runs(c.paragraphs[0], txt, 9.5, "FFFFFF", True)
    for a, b, c3 in rows:
        row = t.add_row(); B.no_split(row)
        for cell, txt in zip(row.cells, (a, b, c3)):
            B.cell_margins(cell, 50, 50, 110, 110)
            B._runs(cell.paragraphs[0], fr(txt), 9)
    B.set_widths(t, [5.6, 4.6, 6.8])
    B.spacer(4)


# ---------------------------------------------------------------------------
# A. ÉLÉMENTS GÉNÉRAUX
# ---------------------------------------------------------------------------

def chap_general():
    chapter("A", "Éléments généraux du site",
            "Ce chapitre regroupe ce qui se retrouve sur **toutes les pages** : le logo, le nom du site, les couleurs, les bandeaux "
            "et la page qui s’affiche quand une adresse n’existe pas.")
    # GEN-01
    B.heading("GEN-01 — Logo", 2)
    meta_line("Toutes les pages (en-tête)", "—")
    B.picture(shot("GEN-01"), max_w=10, max_h=3, caption="Capture réelle du site — GEN-01")
    B.label_table([("Logo actuel", "Le sceau rond officiel fourni par l’association (« Fédération Française de Hatha Yoga »), affiché à gauche de l’en-tête. Il sert aussi d’icône dans l’onglet du navigateur."),
                   ("Taille", "Le fichier fourni est utilisé tel quel, sans retouche.")])
    B.choice_table("GEN-01", "choix", "Votre choix :", [("conserver", "Conserver ce logo"), ("remplacer", "Remplacer le logo")])
    B.field_table("GEN-01", [("fichier", "Nom du fichier du nouveau logo", 0.9, "ex. GEN-01-logo.png ou .svg (idéalement un fichier vectoriel : SVG, PDF)"),
                              ("remarques", "Autres remarques", 1.4, "Faut-il afficher le logo ailleurs ou à une autre taille ?")])
    register("GEN-01", "Logo", "Toutes les pages", "—", wp="Réglage du site : Logo du site + Icône du site (Apparence > Personnaliser / Éditeur)",
             pattern="parts/header.html (bloc Logo du site)", dyn="Option WP `custom_logo` et `site_icon`",
             files=f"{THEME}/parts/header.html ; {THEME}/assets/images/branding/yoga-et-vie-logo-original.png ; tools/demo-content/images/yoga-et-vie-logo.png",
             img="Médiathèque WP, puis Éditeur du site > En-tête > Logo (ou `set_theme_mod custom_logo`). Icône : Réglages > Général > Icône du site",
             method="Remplacer le média du logo ; vérifier l’affichage 56 px de large dans l’en-tête et le favicon 512×512.")
    # GEN-02
    B.heading("GEN-02 — Nom du site et slogan", 2)
    meta_line("Toutes les pages (en-tête, onglet du navigateur)", "—")
    B.picture(shot("GEN-02"), max_w=10, max_h=3, caption="Capture réelle du site — GEN-02")
    B.label_table([("Nom du site", "Yoga et Vie Albertville"), ("Slogan sous le nom", "Association de yoga à Albertville"),
                   ("Dans l’onglet du navigateur", "« Titre de la page – Yoga et Vie Albertville » (ex. « Le yoga – Yoga et Vie Albertville »)")])
    B.choice_table("GEN-02", "choix", "Votre choix :", [("conserver", "Conserver le nom et le slogan"), ("modifier", "Modifier")])
    B.field_table("GEN-02", [("nom", "Nom exact à afficher", 0.9, "ex. « Yoga et Vie » ou « Yoga et Vie Albertville »"),
                              ("slogan", "Slogan souhaité", 0.9, "Une courte phrase, ou « aucun »"),
                              ("remarques", "Autres remarques", 1.2, None)])
    register("GEN-02", "Nom du site et slogan", "Toutes les pages", "—", wp="Réglages > Général : Titre du site + Slogan (`blogname`, `blogdescription`)",
             pattern="parts/header.html (blocs Titre du site / Slogan du site)", dyn="Options WP `blogname`, `blogdescription` ; suffixe de titre : `inc/seo.php`",
             files=f"{THEME}/parts/header.html ; {THEME}/inc/seo.php ; tools/seed-demo-content.php (ligne `blogdescription`)",
             img="—", method="`wp option update blogname|blogdescription` ou Réglages > Général.")
    # GEN-03 couleurs
    B.heading("GEN-03 — Couleurs et polices", 2)
    meta_line("Toutes les pages", "—")
    B.para("Les couleurs du site s’inspirent de la nature (crème, vert sauge, argile). Voici la palette actuelle :", after=3, keep_next=True)
    pal = [("Crème", "FAF6EF", "Fond principal"), ("Sable", "F2EBDF", "Bandeaux de titre"), ("Beige", "E7DCCA", "Section « Envie d’essayer ? »"),
           ("Sauge clair", "E1E7DA", "Fonds de sections"), ("Sauge", "7D9275", "Accents"), ("Sauge foncé", "4A5E45", "Boutons"),
           ("Forêt", "33432F", "Pied de page, bandeau « Site en préparation »"), ("Argile", "A65A36", "Petits titres et liens"), ("Encre", "2C2B27", "Texte")]
    t = B.doc.add_table(rows=0, cols=3)
    B.table_borders(t, BEIGE)
    for i in range(0, len(pal), 3):
        row = t.add_row(); B.no_split(row)
        for cell, (n, hx, use) in zip(row.cells, pal[i:i + 3]):
            B.shade(cell, hx)
            B.cell_margins(cell, 120, 120, 120, 120)
            dark = hx in ("4A5E45", "33432F", "A65A36", "2C2B27", "7D9275")
            col = "FFFFFF" if dark else INK
            B._runs(cell.paragraphs[0], f"{n}  #{hx}", 9.5, col, True)
            q = cell.add_paragraph(); q.paragraph_format.space_after = Pt(0)
            B._runs(q, fr(use), 8.5, col)
    B.set_widths(t, [5.66, 5.66, 5.68])
    B.spacer(4)
    B.label_table([("Polices", "Titres : Lora (élégante, avec empattements). Texte : Figtree (simple et lisible).")])
    B.choice_table("GEN-03", "choix", "Votre choix :", [("conserver", "Conserver les couleurs et polices"), ("modifier", "Souhaiter des changements")])
    B.field_table("GEN-03", [("couleurs", "Couleurs souhaitées", 1.4, "Décrivez ou donnez des exemples (ex. « plus de bleu »)"),
                              ("remarques", "Autres remarques", 1.2, None)])
    register("GEN-03", "Couleurs et polices", "Toutes les pages", "—", wp="Styles globaux du thème", pattern="—", dyn="—",
             files=f"{THEME}/theme.json (palette, typographie) ; {THEME}/style.css ; {THEME}/assets/css/",
             img="—", method="Modifier `theme.json` (settings.color.palette, typography.fontFamilies). Changement de design : hors périmètre « contenu », à valider avant.")
    # GEN-04 CTA
    B.heading("GEN-04 — Bandeau « Envie d’essayer ? » (repris sur plusieurs pages)", 2)
    meta_line("Pages : Accueil, Le yoga, Les cours, L’association, Infos pratiques et chaque page de cours", "—")
    B.picture(shot("GEN-04"), max_w=17, max_h=6, caption="Capture réelle du site — GEN-04 (identique sur les pages concernées)")
    rows, c = cur_rows("", [7], band=False)
    B.para("Ce qui est affiché actuellement", bold=True, size=10, color=SAGE_DARK, after=2, keep_next=True)
    B.label_table(rows)
    B.choice_table("GEN-04", "choix", "Votre choix :", [("conserver", "Conserver ce bandeau tel quel"), ("modifier", "Modifier ce bandeau"), ("supprimer", "Supprimer ce bandeau")])
    B.field_table("GEN-04", [("titre", "Nouveau titre souhaité", 1.1, None), ("texte", "Nouveau texte souhaité", 2.2, None),
                              ("bouton1_texte", "Texte du bouton 1", 0.9, None), ("bouton1_lien", "Destination du bouton 1", 0.9, None),
                              ("bouton2_texte", "Texte du bouton 2", 0.9, None), ("bouton2_lien", "Destination du bouton 2", 0.9, None),
                              ("remarques", "Autres remarques (ex. pages où le supprimer)", 1.4, None)])
    register("GEN-04", "Bandeau « Envie d’essayer ? »", "Accueil, Le yoga, Les cours, L’association, Infos pratiques, pages cours", "/ (ACC-08), /le-yoga/ (YOG-06), /les-cours/ (COU-04), /association/ (ASS-06), /infos-pratiques/ (INF-05), /cours/* (FIC-03)",
             wp="Contenu copié dans chaque page (pattern `yoga-et-vie/contact-cta`) ; pour les cours : template `single-yev_cours`", pattern=f"{THEME}/patterns/contact-cta.php", dyn="—",
             files=f"{THEME}/patterns/contact-cta.php ; {THEME}/templates/single-yev_cours.html",
             img="—", method="**Même texte à mettre à jour dans toutes les pages** (le contenu des pages est une copie, pas un lien) : 5 pages + template des cours. Mettre aussi à jour le pattern.")
    # GEN-05 404
    B.heading("GEN-05 — Page « introuvable » (erreur 404)", 2)
    meta_line("S’affiche quand une adresse n’existe pas", "ex. /cette-page-n-existe-pas/")
    B.picture(shot("GEN-05"), max_w=11, max_h=9, caption="Capture réelle du site — GEN-05")
    B.label_table([("Petit titre", "Erreur 404"), ("Titre actuel", "Ce sentier ne mène nulle part…"),
                   ("Texte actuel", "La page demandée n’existe pas ou a été déplacée. Pas d’inquiétude : respirez, et reprenons le chemin ensemble."),
                   ("Bouton 1", "« Retour à l’accueil » → page « Accueil »"), ("Bouton 2", "« Voir les cours » → page « Les cours »")])
    B.choice_table("GEN-05", "choix", "Votre choix :", [("conserver", "Conserver cette page telle quelle"), ("modifier", "Modifier cette page")])
    B.field_table("GEN-05", [("titre", "Nouveau titre souhaité", 1.1, None), ("texte", "Nouveau texte souhaité", 1.8, None), ("remarques", "Autres remarques", 1.2, None)])
    register("GEN-05", "Page introuvable (404)", "Page automatique", "toute adresse inexistante", wp="Modèle de page `404` (non lié à une page WP)", pattern="—", dyn="—",
             files=f"{THEME}/templates/404.html", img="—", method="Éditer le modèle 404 dans l’éditeur du site ou modifier le fichier du thème.")
    # GEN-06 demo
    B.heading("GEN-06 — Bandeau « Site en préparation »", 2)
    meta_line("Toutes les pages, tout en haut (version de démonstration)", "—")
    B.picture(shot("GEN-06"), max_w=17, max_h=3.2, caption="Capture réelle du site — GEN-06")
    B.label_table([("Texte actuel", "Site en préparation — les textes, horaires et images sont provisoires et en attente de validation par l’association.")])
    B.callout("Ce bandeau est réservé à la version de démonstration. **Il sera retiré le jour de la mise en ligne**, sauf avis contraire de votre part.", fill=SAND, color=INK)
    B.choice_table("GEN-06", "choix", "Votre choix :", [("retirer", "Retirer le bandeau à la mise en ligne (prévu)"), ("garder", "Le garder encore quelque temps")])
    B.field_table("GEN-06", [("remarques", "Autres remarques", 1.0, None)])
    register("GEN-06", "Bandeau « Site en préparation »", "Toutes les pages", "—", wp="Réglage : Réglages > Yoga et Vie > « Afficher le bandeau de démonstration »", pattern="—",
             dyn="Option `yev_settings[demo_notice]`", files=f"{PLUG}/includes/demo-notice.php ; {PLUG}/includes/settings.php", img="—",
             method="Décocher l’option au lancement (`wp option patch update yev_settings demo_notice 0`).")
    # GEN-07 SEO
    B.heading("GEN-07 — Titre et description dans Google (facultatif)", 2)
    meta_line("Résultats des moteurs de recherche", "—")
    B.para("Quand une personne cherche « yoga Albertville », Google affiche un titre et une courte description. Le site les prépare automatiquement :", after=3)
    B.bullets(["**Page d’accueil** : « Yoga et Vie, association de yoga à Albertville (Savoie) : des cours accessibles et bienveillants, pour tous les âges et tous les niveaux. »",
               "**Autres pages** : le sous-titre qui figure sous le titre de la page (par exemple « Postures, respiration, relaxation… » pour la page « Le yoga »).",
               "**Cours et articles** : leur description courte."])
    B.choice_table("GEN-07", "choix", "Votre choix :", [("conserver", "Conserver ce fonctionnement"), ("modifier", "Je souhaite une description précise pour certaines pages")])
    B.field_table("GEN-07", [("texte", "Description souhaitée (page + texte)", 1.8, "ex. « Accueil : … »"), ("remarques", "Autres remarques", 1.0, None)])
    register("GEN-07", "Titre et description pour Google", "Toutes les pages", "—", wp="Extrait (excerpt) de chaque page / cours / article ; page d’accueil : extrait de la page « Accueil »", pattern="—",
             dyn="Meta description générée depuis l’extrait ou les 30 premiers mots", files=f"{THEME}/inc/seo.php", img="—",
             method="Renseigner le champ « Extrait » de la page concernée (déjà utilisé comme sous-titre visible). Pas de plugin SEO.")
    # Mobile
    B.heading("Aperçu du site sur téléphone", 2)
    B.para("Le site s’adapte automatiquement aux téléphones. Voici quelques exemples **réels** de ce que voient les visiteurs sur un téléphone. "
           "Les mêmes textes et les mêmes images s’y affichent : il n’y a rien de plus à remplir.", after=4)
    t = B.doc.add_table(rows=2, cols=3)
    caps = [("MOB-01", "Accueil (ACC-01)"), ("MOB-02", "Menu ouvert (HDR-02)"), ("MOB-03", "Planning (ACC-05)"),
            ("MOB-04", "Formulaire de contact (CON-02)"), ("MOB-05", "Page d’un cours (FIC-01)"), ("MOB-06", "Enseignant·e·s (ASS-04)")]
    for i, (ref, cap) in enumerate(caps):
        cell = t.rows[i // 3].cells[i % 3]
        B.cell_margins(cell)
        pp = cell.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.add_run().add_picture(os.path.join(SHOTS, ref + ".jpg"), height=Cm(8.2))
        q = cell.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        B._runs(q, f"{ref} — {fr(cap)}", 8, TAUPE, None, True)
    B.set_widths(t, [5.66, 5.66, 5.68])
    B.spacer(4)
    chapter_end("GEN", "éléments généraux")


# ---------------------------------------------------------------------------
# B. EN-TÊTE ET MENU
# ---------------------------------------------------------------------------

def chap_header():
    chapter("B", "En-tête et menu de navigation",
            "L’en-tête est la barre qui reste en haut de toutes les pages : logo, nom de l’association et menu pour passer d’une page à l’autre.")
    B.heading("HDR-01 — Menu principal", 2)
    meta_line("Toutes les pages (en haut)", "—")
    B.picture(shot("HDR-01"), max_w=17, max_h=3.5, caption="Capture réelle du site — HDR-01 (affichage sur ordinateur)")
    B.para("Les éléments du menu, dans l’ordre actuel :", bold=True, size=10, color=SAGE_DARK, after=2, keep_next=True)
    items = [("Accueil", "Accueil"), ("Le yoga", "Le yoga"), ("Les cours", "Les cours"), ("L’association", "L’association"),
             ("Événements", "Événements & actualités"), ("Infos pratiques", "Infos pratiques"), ("Contact", "Contact (affiché comme un bouton)")]
    t = B.doc.add_table(rows=1, cols=4)
    B.table_borders(t, SAGE)
    for c, txt in zip(t.rows[0].cells, ("Intitulé actuel", "Page ouverte", "Nouvel intitulé souhaité", "Votre choix")):
        B.shade(c, SAGE_DARK); B.cell_margins(c)
        B._runs(c.paragraphs[0], txt, 9, "FFFFFF", True)
    for i, (lab, page) in enumerate(items, 1):
        row = t.add_row(); B.no_split(row); B.min_height(row, 0.8)
        a, b, c3, d = row.cells
        for x in (a, b, c3, d):
            B.cell_margins(x, 50, 50, 90, 90)
        B._runs(a.paragraphs[0], fr(lab), 9.5, INK, True)
        B._runs(b.paragraphs[0], fr(page), 9)
        B.sdt_block(c3, f"HDR-01|menu{i}_nouvel_intitule", f"Nouvel intitulé de « {lab} »", "Écrivez ici")
        d.paragraphs[0].paragraph_format.space_after = Pt(0)
        d.paragraphs[0]._p.append(B.checkbox_xml(f"HDR-01|menu{i}|garder", f"Garder {lab}"))
        d.paragraphs[0].add_run(" Garder   ").font.size = Pt(8.5)
        d.paragraphs[0]._p.append(B.checkbox_xml(f"HDR-01|menu{i}|masquer", f"Masquer {lab}"))
        d.paragraphs[0].add_run(" Masquer").font.size = Pt(8.5)
    B.set_widths(t, [3.4, 4.4, 4.6, 4.6])
    B.spacer(6)
    B.callout("Le menu compte 7 éléments, mais sur ordinateur « Accueil » n’est pas affiché (le logo ramène déjà à l’accueil) : il n’apparaît que dans le menu des téléphones. Les pages « Mentions légales » et « Politique de confidentialité » sont placées dans le pied de page (chapitre N).", fill=SAND, color=INK)
    B.field_table("HDR-01", [("ordre", "Ordre souhaité du menu", 1.0, "ex. Accueil, Les cours, Le yoga…"),
                              ("ajouter", "Éléments à ajouter au menu", 1.2, None), ("remarques", "Autres remarques", 1.4, None)])
    register("HDR-01", "Menu principal", "Toutes les pages", "—", wp="Menu de navigation « Menu principal » (entité Navigation WP)", pattern="parts/header.html (bloc Navigation)",
             dyn="Liens vers pages WP ; classes `yev-nav-home`, `yev-nav-cta`", files=f"{THEME}/parts/header.html ; {THEME}/styles/ ; {THEME}/assets/css/",
             img="—", method="Éditeur du site > Navigation (ou Apparence > Menus) : renommer / réordonner / ajouter. Le libellé « Événements » diffère du titre de la page.")
    B.heading("HDR-02 — Menu sur téléphone", 2)
    meta_line("Toutes les pages, sur téléphone ou tablette", "—")
    B.picture(shot("HDR-02"), max_w=5.2, max_h=11, caption="Capture réelle du site — HDR-02 (téléphone, menu ouvert)")
    B.callout("Sur téléphone, le menu se replie derrière une icône (trois traits) et affiche **les mêmes éléments**. "
              "Il suit donc automatiquement ce que vous choisissez pour HDR-01 : rien de plus à remplir.", fill=SAND, color=INK)
    B.choice_table("HDR-02", "choix", "Votre choix :", [("ok", "Rien à changer"), ("remarque", "J’ai une remarque")])
    B.field_table("HDR-02", [("remarques", "Remarques", 1.2, None)])
    register("HDR-02", "Menu sur téléphone", "Toutes les pages", "—", wp="Même bloc Navigation que HDR-01 (`overlayMenu: mobile`)", pattern="parts/header.html", dyn="—",
             files=f"{THEME}/parts/header.html", img="—", method="Aucune action séparée : suit HDR-01.")
    chapter_end("HDR", "en-tête et menu")
    pass


# ---------------------------------------------------------------------------
# C. ACCUEIL
# ---------------------------------------------------------------------------

def chap_home():
    chapter("C", "Accueil", "La page d’accueil est la première page vue par les visiteurs. Elle présente l’association en huit sections.")
    page_map(os.path.join(SHOTS, "MAP-ACC.jpg"), [("ACC-01","Section principale"),("ACC-02","Présentation"),("ACC-03","Types de cours"),("ACC-04","Bienfaits"),("ACC-05","Planning"),("ACC-06","L’association"),("ACC-07","Événements à venir"),("ACC-08","Bandeau « Envie d’essayer ? »")])
    U = ""
    pg, url = "Accueil", "/"
    rows, c = cur_rows(U, [0], img_desc=["Illustration de montagnes dans une arche (dessin provisoire, à remplacer par une photo)"])
    section("ACC-01", "Section principale (bandeau d’accueil)", pg, url, rows, pos="Section 1 sur 8", title=True, sub=False, text=True, nimg=1, nbtn=2, move=False, max_h=9.5,
            text_label="Nouveau texte d’introduction souhaité",
            extra_fields=[("petit_titre", "Nouveau petit titre souhaité", 0.9, "Le texte en orange au-dessus du titre"), ("note", "Nouvelle phrase sous les boutons", 0.9, "Actuellement : « Saison 2026–2027 · Horaires et inscriptions à confirmer »")],
            mp=dict(wp="Page « Accueil » (modèle `page-no-title`)", pattern="yoga-et-vie/hero", dyn="—", files=f"{THEME}/patterns/hero.php ; {THEME}/templates/page-no-title.html ; {THEME}/assets/images/hero-montagnes.svg",
                    img="Bloc Image de la section (illustration `hero-montagnes.svg`, ratio 4/5 en arche) → remplacer par une photo portrait de la médiathèque", method="Éditer le bloc dans la page Accueil (Éditeur de blocs) ; image : remplacer le média + texte alternatif."))
    rows, c = cur_rows(U, [1])
    section("ACC-02", "Présentation de l’association", pg, url, rows, pos="Section 2 sur 8", title=True, text=True, move=True,
            mp=dict(wp="Page « Accueil » — bloc Groupe/Colonnes", pattern="yoga-et-vie/intro", dyn="—", files=f"{THEME}/patterns/intro.php", img="—", method="Éditer titre + 2 paragraphes + lien « En savoir plus… » (vers /association/)."))
    rows, c = cur_rows(U, [2], auto=False)
    section("ACC-03", "Types de cours (quatre cartes)", pg, url, rows, pos="Section 3 sur 8", title=True, text=True, nbtn=1, text_h=3.2,
            text_label="Nouveaux titres et textes souhaités",
            hint_text="Pour chaque carte (1 à 4), écrivez un titre puis un texte. Vous pouvez en ajouter ou en retirer.",
            mp=dict(wp="Page « Accueil » — grille de 4 cartes", pattern="yoga-et-vie/course-types", dyn="Statique (pas lié aux fiches cours)", files=f"{THEME}/patterns/course-types.php",
                    img="—", method="Éditer chaque carte (numéro, titre, texte). Attention : ces cartes sont **indépendantes** des fiches cours (CRS)."))
    rows, c = cur_rows(U, [3])
    section("ACC-04", "Bienfaits de la pratique (cinq blocs)", pg, url, rows, pos="Section 4 sur 8", title=True, text=True, text_h=3.2,
            text_label="Nouveaux titres et textes souhaités", hint_text="Pour chaque bloc (Mobilité, Respiration, Équilibre, Détente, Écoute du corps) : titre + texte. Cette section est aussi sur la page « Le yoga » (YOG-03).",
            mp=dict(wp="Page « Accueil » — 5 blocs + mention médicale", pattern="yoga-et-vie/benefits", dyn="—", files=f"{THEME}/patterns/benefits.php",
                    img="—", method="**Même contenu que YOG-03** : modifier dans les deux pages. Conserver la mention « Le yoga ne remplace pas un avis médical » sauf avis contraire (prudence santé)."))
    eb, ti, su, lines, bts, imgs = current(U, [4], auto=True)
    rows = [("Petit titre", eb), ("Titre actuel", ti), ("Texte actuel", lines),
            ("Lignes du planning", [("p", "Une ligne par cours, **générée automatiquement** à partir des fiches cours (chapitre F). Pour chaque cours : jour et horaire, nom, niveau / public, lieu."),
                                    ("p", "Actuellement, 5 cours sont affichés, tous avec « Jour et horaire à confirmer » et « Lieu à confirmer » car ces informations ne sont pas encore renseignées.")])]
    for n, (lab, href) in enumerate(bts, 1):
        rows.append((f"Bouton {n}", f"« {lab} » → {HREF_NAMES.get(href, href)}"))
    section("ACC-05", "Planning de la semaine", pg, url, rows, pos="Section 5 sur 8", title=True, text=True, nbtn=2, max_h=10, text_label="Nouveau texte d’introduction souhaité",
            note="Le tableau des cours se remplit tout seul : voir le chapitre F. Vous n’avez à valider ici que le titre, le texte d’introduction et les boutons.",
            mp=dict(wp="Page « Accueil » — Boucle de requête (type de contenu Cours)", pattern="yoga-et-vie/schedule", dyn="Cours (`yev_cours`) triés par jour puis heure ; champs via source Block Bindings `yoga-et-vie/field` (when, level, place)",
                    files=f"{THEME}/patterns/schedule.php ; {PLUG}/includes/courses.php ; {PLUG}/includes/block-bindings.php", img="—",
                    method="Titre/intro/boutons : éditer la page. Lignes : modifier les **fiches cours** (CRS), jamais ce bloc. Même section que COU-02."))
    rows, c = cur_rows(U, [5], img_desc=["Illustration : cercle stylisé (dessin provisoire, à remplacer par une photo)"])
    section("ACC-06", "L’association (aperçu)", pg, url, rows, pos="Section 6 sur 8", title=True, text=True, nimg=1, nbtn=1, text_h=3.0,
            mp=dict(wp="Page « Accueil » — Colonnes image + texte", pattern="yoga-et-vie/association", dyn="—", files=f"{THEME}/patterns/association.php ; {THEME}/assets/images/illustration-cercle.svg",
                    img="Bloc Image (illustration-cercle.svg) → photo de la médiathèque", method="Éditer texte, liste à puces et bouton (vers /association/)."))
    eb, ti, su, lines, bts, imgs = current(U, [6], auto=True)
    rows = [("Petit titre", eb), ("Titre actuel", ti), ("Texte actuel", lines),
            ("Cartes d’événements", [("p", "Les trois derniers événements publiés s’affichent **automatiquement** (image, titre, date, résumé). Ils se modifient dans les fiches d’événement (chapitre I).")])]
    section("ACC-07", "Événements à venir (aperçu)", pg, url, rows, pos="Section 7 sur 8", title=True, text=False, remove=True, max_h=9.5,
            note="Les cartes se remplissent toutes seules : voir le chapitre I. Message affiché s’il n’y a aucun événement : « Aucun événement annoncé pour le moment. Revenez bientôt ! »",
            extra_fields=[("message_vide", "Message souhaité si aucun événement", 1.0, None)],
            mp=dict(wp="Page « Accueil » — Boucle de requête (articles de la catégorie Événements, 3 derniers)", pattern="yoga-et-vie/events", dyn="Articles `post` de la catégorie `evenements` ; champs `yev_event_date`, image mise en avant, extrait",
                    files=f"{THEME}/patterns/events.php ; {PLUG}/includes/events.php", img="Image mise en avant de chaque article", method="Titre de section : éditer la page. Cartes : éditer les articles (EVE-xx)."))
    section_xref("ACC-08", "Bandeau « Envie d’essayer ? »", pg, url, "GEN-04", "chapitre A", mp=dict(wp="Page « Accueil » (copie du pattern)", pattern="yoga-et-vie/contact-cta", dyn="—",
                 files=f"{THEME}/patterns/contact-cta.php", img="—", method="Voir GEN-04."))
    chapter_end("ACC", "page d’accueil")


# ---------------------------------------------------------------------------
# D. LE YOGA
# ---------------------------------------------------------------------------

def chap_yoga():
    chapter("D", "Le yoga", "Cette page présente le yoga et répond aux questions des débutants.")
    page_map(os.path.join(SHOTS, "MAP-YOG.jpg"), [("YOG-01","Titre de la page"),("YOG-02","Qu’est-ce que le yoga ?"),("YOG-03","Bienfaits"),("YOG-04","Citation"),("YOG-05","Questions fréquentes"),("YOG-06","Bandeau « Envie d’essayer ? »")])
    U, pg, url = "le-yoga/", "Le yoga", "/le-yoga/"
    rows, c = cur_rows(U, [0], band=True)
    section("YOG-01", "Titre de la page", pg, url, rows, pos="Section 1 sur 6", title=True, sub=True, text=False, move=False, remove=False, max_h=4,
            mp=dict(wp="Page « Le yoga » : titre = Titre de la page ; sous-titre = Extrait de la page", pattern="—", dyn="Titre et extrait de la page WP", files=f"{THEME}/templates/page.html", img="—", method="Modifier le titre et l’**extrait** de la page (champ « Extrait »)."))
    rows, c = cur_rows(U, [1], img_desc=["Illustration : souffle (dessin provisoire, à remplacer par une photo)"])
    section("YOG-02", "Qu’est-ce que le yoga ?", pg, url, rows, pos="Section 2 sur 6", title=True, text=True, nimg=1, text_h=3.4,
            mp=dict(wp="Page « Le yoga » — Image + texte", pattern="yoga-et-vie/image-text", dyn="—", files=f"{THEME}/patterns/image-text.php ; {THEME}/assets/images/illustration-souffle.svg",
                    img="Bloc Image (illustration-souffle.svg)", method="Éditer le texte et remplacer l’image."))
    section_xref("YOG-03", "Bienfaits de la pratique", pg, url, "ACC-04", "page d’accueil", mp=dict(wp="Page « Le yoga » (copie du pattern)", pattern="yoga-et-vie/benefits", dyn="—", files=f"{THEME}/patterns/benefits.php", img="—", method="Même contenu que ACC-04 : appliquer la même modification."))
    rows, c = cur_rows(U, [3])
    section("YOG-04", "Citation", pg, url, rows, pos="Section 4 sur 6", text=True, title=False, text_label="Nouvelle citation souhaitée", text_h=1.6,
            extra_fields=[("auteur", "Auteur ou source de la citation", 0.9, "ex. « D’après Patañjali, Yoga Sūtra, I.2 »")],
            mp=dict(wp="Page « Le yoga » — Citation", pattern="yoga-et-vie/quote", dyn="—", files=f"{THEME}/patterns/quote.php", img="—", method="Éditer le bloc Citation."))
    # FAQ
    B.heading("YOG-05 — Questions fréquentes", 2).paragraph_format.page_break_before = True
    meta_line(pg + " (la même liste figure aussi sur la page « Infos pratiques », INF-04)", url, "Section 5 sur 6")
    B.picture(shot("YOG-05"), max_w=17, max_h=9.5, caption="Capture réelle du site — YOG-05 (réponses dépliées)")
    B.callout("Les visiteurs cliquent sur une question pour voir la réponse. **Cette liste est identique sur les pages « Le yoga » et « Infos pratiques »** : "
              "vous ne la validez qu’ici. Les passages « à confirmer » sont ceux qui nécessitent une information de l’association.", fill=SAND, color=INK)
    faq = []
    for it in PAGES[U]["sections"][4]["items"]:
        if it["t"] == "summary":
            faq.append([it["text"], ""])
        elif it["t"] == "p" and faq and not faq[-1][1] and not it.get("cls", "").startswith("is-style-eyebrow") and it["text"] not in ("VOS QUESTIONS",):
            faq[-1][1] = it["text"]
    t = B.doc.add_table(rows=1, cols=2)
    B.table_borders(t, SAGE)
    for c, txt in zip(t.rows[0].cells, ("Question et réponse actuelles", "Votre version (question et/ou réponse)")):
        B.shade(c, SAGE_DARK); B.cell_margins(c)
        B._runs(c.paragraphs[0], txt, 9, "FFFFFF", True)
    for i, (q, a) in enumerate(faq, 1):
        row = t.add_row(); B.no_split(row); B.min_height(row, 2.2)
        l, r = row.cells
        B.shade(l, SAGE_LIGHT); B.cell_margins(l); B.cell_margins(r)
        B._runs(l.paragraphs[0], f"Question {i} : " + q, 9, FOREST, True)
        p2 = l.add_paragraph(); p2.paragraph_format.space_after = Pt(0)
        B._runs(p2, a, 9)
        B.sdt_block(r, f"YOG-05|faq{i}", f"Votre version de la question {i}")
    for j in (6, 7):
        row = t.add_row(); B.no_split(row); B.min_height(row, 2.0)
        l, r = row.cells
        B.shade(l, SAND); B.cell_margins(l); B.cell_margins(r)
        B._runs(l.paragraphs[0], f"Question supplémentaire {j - 5} (facultative)", 9, FOREST, True)
        B.sdt_block(r, f"YOG-05|faq_nouvelle{j - 5}", f"Question supplémentaire {j - 5}", "Question puis réponse")
    B.set_widths(t, [8.0, 9.0])
    B.spacer(6)
    B.choice_table("YOG-05", "choix", "Votre choix :", [("conserver", "Conserver cette section"), ("modifier", "Modifier cette section"), ("supprimer", "Supprimer cette section"), ("deplacer", "Déplacer cette section")])
    B.field_table("YOG-05", [("titre", "Nouveau titre de la section", 0.9, "Actuellement : « Questions fréquentes »"), ("remarques", "Autres remarques", 1.4, None)])
    register("YOG-05", "Questions fréquentes", pg + " + Infos pratiques", url + " ; /infos-pratiques/ (INF-04)", wp="Pages « Le yoga » et « Infos pratiques » — 5 blocs Détails (accordéon)",
             pattern="yoga-et-vie/faq", dyn="—", files=f"{THEME}/patterns/faq.php", img="—", method="**Même contenu dans 2 pages** : modifier les blocs « Détails » dans les deux. Données : 5 questions.")
    rows, c = cur_rows(U, [5])
    section_xref("YOG-06", "Bandeau « Envie d’essayer ? »", pg, url, "GEN-04", "chapitre A", mp=dict(wp="Page « Le yoga » (copie du pattern)", pattern="yoga-et-vie/contact-cta", dyn="—", files=f"{THEME}/patterns/contact-cta.php", img="—", method="Voir GEN-04."))
    chapter_end("YOG", "page « Le yoga »")


# ---------------------------------------------------------------------------
# E. LES COURS
# ---------------------------------------------------------------------------

def chap_courses():
    chapter("E", "Les cours", "Cette page présente le planning de la semaine et une carte par cours. Les lignes du planning et les cartes sont **générées automatiquement** à partir des fiches cours (chapitre F).")
    page_map(os.path.join(SHOTS, "MAP-COU.jpg"), [("COU-01","Titre de la page"),("COU-02","Planning de la semaine"),("COU-03","Choisir son cours (cartes)"),("COU-04","Bandeau « Envie d’essayer ? »")])
    U, pg, url = "les-cours/", "Les cours", "/les-cours/"
    rows, c = cur_rows(U, [0], band=True)
    section("COU-01", "Titre de la page", pg, url, rows, pos="Section 1 sur 4", title=True, sub=True, text=False, move=False, remove=False, max_h=4,
            mp=dict(wp="Page « Les cours » : titre + extrait", pattern="—", dyn="Titre et extrait de la page", files=f"{THEME}/templates/page.html", img="—", method="Modifier titre + extrait de la page."))
    section_xref("COU-02", "Planning de la semaine", pg, url, "ACC-05", "page d’accueil", why="Le tableau est le même que sur l’accueil et se remplit tout seul à partir des fiches cours.",
                 mp=dict(wp="Page « Les cours » (copie du pattern)", pattern="yoga-et-vie/schedule", dyn="Cours triés par jour puis heure", files=f"{THEME}/patterns/schedule.php ; {PLUG}/includes/courses.php", img="—", method="Même section que ACC-05."))
    eb, ti, su, lines, bts, imgs = current(U, [2], auto=True)
    rows = [("Petit titre", eb), ("Titre actuel", ti), ("Texte actuel", lines),
            ("Cartes des cours", [("p", "Une carte par cours (jour et horaire, nom, description courte, niveau, lieu), **générée automatiquement**. Chaque carte mène à la page du cours.")])]
    section("COU-03", "Choisir son cours (cartes)", pg, url, rows, pos="Section 3 sur 4", title=True, text=True, max_h=10, text_label="Nouveau texte d’introduction souhaité",
            note="Les cartes se remplissent toutes seules à partir des fiches cours (chapitre F).",
            mp=dict(wp="Page « Les cours » — Boucle de requête (Cours)", pattern="yoga-et-vie/courses-grid", dyn="Cours `yev_cours` : titre, extrait (description courte), champs when/level/place", files=f"{THEME}/patterns/courses-grid.php ; {PLUG}/includes/courses.php",
                    img="—", method="Titre/intro : éditer la page. Cartes : fiches cours."))
    section_xref("COU-04", "Bandeau « Envie d’essayer ? »", pg, url, "GEN-04", "chapitre A", mp=dict(wp="Page « Les cours » (copie du pattern)", pattern="yoga-et-vie/contact-cta", dyn="—", files=f"{THEME}/patterns/contact-cta.php", img="—", method="Voir GEN-04."))
    chapter_end("COU", "page « Les cours »")


# ---------------------------------------------------------------------------
# F. PAGES DE COURS + FICHES
# ---------------------------------------------------------------------------

DAYS = [("lundi", "Lundi"), ("mardi", "Mardi"), ("mercredi", "Mercredi"), ("jeudi", "Jeudi"), ("vendredi", "Vendredi"), ("samedi", "Samedi"), ("dimanche", "Dimanche")]


def course_sheet(ref, slug=None, blank=False, n=None):
    d = DATA.get(slug) if slug else None
    title = d["title"] if d else "Nouveau cours"
    hp = B.heading(f"{ref} — Fiche cours : {title}" if d else f"{ref} — Fiche cours vierge (nouveau cours)", 2)
    hp.paragraph_format.page_break_before = (ref in ("CRS-01", "CRS-03", "CRS-05", "CRS-07"))
    if d:
        meta_line("Page de cours", f"/cours/{d['slug']}/")
        B.callout("Cette fiche alimente **à la fois** la page de ce cours, une ligne du planning (accueil et page « Les cours ») et une carte « Choisir son cours ». "
                  "Vous ne la remplissez qu’une seule fois.", fill=SAND, color=INK)
        blocks = d["blocks"]
        intro = [b[1] for b in blocks if b[0] == "p"][0:1]
        desc = [("p", blocks[0][1])] if blocks else []
        full = []
        for kind, txt in blocks:
            full.append(("h" if kind == "h2" else "p", txt))
        rows = [("Nom du cours", d["title"]), ("Description courte", d["excerpt"] or "—"),
                ("Description complète", full), ("Niveau / public", d["meta"].get("yev_level", "") or "Non renseigné"),
                ("Jour", "Non renseigné (le site affiche « à confirmer »)"), ("Heure de début et de fin", "Non renseigné (« à confirmer »)"),
                ("Lieu", "Non renseigné (« à confirmer »)"), ("Enseignant·e", "Non renseigné (« à confirmer »)"),
                ("Information pratique", "Non renseigné (rien ne s’affiche)"), ("Photo du cours", "Aucune photo (rien ne s’affiche)")]
        B.para("Ce qui est enregistré actuellement", bold=True, size=10, color=SAGE_DARK, after=2, keep_next=True)
        B.label_table(rows)
        B.choice_table(ref, "choix", "Votre choix :", [("conserver", "Conserver ce cours tel quel"), ("modifier", "Modifier ce cours"), ("supprimer", "Ce cours n’existe plus")])
    else:
        meta_line("Nouvelle page de cours", "/cours/nom-du-cours/")
        B.para("Utilisez cette fiche pour ajouter un cours qui n’existe pas encore. Pour un cours qui a lieu **deux fois par semaine**, remplissez **une fiche par créneau** "
               "(par exemple une fiche pour le lundi et une autre pour le jeudi).", size=9.5)
    f = [("nom", "Nom du cours", 0.9, None),
         ("court", "Description courte", 1.4, "1 ou 2 phrases : affichée sur la carte du cours et sous le titre de sa page"),
         ("complet", "Description complète", 3.4, "Texte de la page du cours. Titres actuels : « Déroulement d’une séance » et « Pour qui ? »"),
         ("niveau", "Niveau / public", 0.9, "ex. Tous niveaux, Débutants, Seniors…")]
    B.field_table(ref, f)
    B.choice_table(ref, "jour", "Jour du cours", [(k, v) for k, v in DAYS], inline=True)
    B.field_table(ref, [("debut", "Heure de début", 0.9, "ex. 18h30"), ("fin", "Heure de fin", 0.9, "ex. 19h45"),
                        ("lieu", "Lieu", 0.9, "Nom de la salle et adresse (ou renvoi vers INF-03)"),
                        ("enseignant", "Enseignant·e", 0.9, "Prénom et nom (voir fiches ENS)"),
                        ("info", "Information pratique (facultatif)", 0.9, "ex. Tapis fournis, apporter une couverture")])
    B.choice_table(ref, "photo", "Photo", [("sans", "Pas de photo"), ("avec", "J’envoie une photo")], inline=True)
    B.field_table(ref, [("fichier", "Nom du fichier photo", 0.9, f"ex. {ref}-photo-cours.jpg"), ("remarques", "Autres remarques", 1.4, None)])
    B.para("Tarifs et modalités d’inscription : à valider **une seule fois** dans la section INF-02 (page « Infos pratiques »). "
           "La page de chaque cours y renvoie automatiquement.", size=8.5, color=TAUPE, italic=True, after=6)
    if d:
        register(ref, f"Fiche cours — {title}", f"Cours « {title} » + planning + cartes", f"/cours/{d['slug']}/ ; /, /les-cours/",
                 wp=f"Contenu de type **Cours** (`yev_cours`), slug `{d['slug']}` (ID démo #{d['id']})", pattern="Gabarit `single-yev_cours`", dyn="Champs `yev_day`, `yev_start`, `yev_end`, `yev_level`, `yev_teacher`, `yev_place`, `yev_info` ; titre ; extrait ; contenu ; image mise en avant",
                 files=f"{PLUG}/includes/courses.php ; {PLUG}/includes/fields.php ; {PLUG}/includes/block-bindings.php ; {THEME}/templates/single-yev_cours.html",
                 img="Image mise en avant du cours (affichée en 16/9 sur la page du cours uniquement)", method="`wp post update <ID>` / éditeur : titre, extrait, contenu ; `wp post meta update <ID> yev_day lundi` (clés lundi…dimanche), `yev_start 18:30`, `yev_end 19:45`. Le planning se met à jour seul. 1 fiche = 1 créneau.")
    else:
        register(ref, "Fiche cours vierge (nouveau cours)", "Nouveau cours", "/cours/<slug>/", wp="Nouveau contenu **Cours** (`yev_cours`)", pattern="Gabarit `single-yev_cours`",
                 dyn="Mêmes champs que les autres fiches", files=f"{PLUG}/includes/courses.php", img="Image mise en avant", method="Créer un Cours (Cours & planning > Ajouter) puis renseigner les champs ; publié = visible dans planning et cartes.")


def chap_course_pages():
    chapter("F", "Pages de présentation des cours et fiches à remplir",
            "Chaque cours a **sa propre page** sur le site. Les cinq pages ont exactement la même présentation : seuls les textes changent. "
            "Vous trouverez d’abord cette présentation commune, puis **une fiche à remplir par cours**.")
    B.callout([
        "**Un seul endroit à remplir.** Les informations d’un cours (jour, horaire, lieu, enseignant·e…) servent à trois endroits du site : "
        "la page du cours, le planning de la semaine et les cartes « Choisir son cours ». Le planning est **généré automatiquement** à partir des fiches : "
        "vous ne saisissez jamais deux fois le même horaire.",
        "**Un créneau = une fiche.** Si un cours a lieu deux fois par semaine, remplissez deux fiches.",
        "**Tri automatique.** Le planning classe les cours par jour de la semaine puis par heure. Tant que les jours ne sont pas renseignés, ils sont classés par ordre alphabétique et affichent « Jour et horaire à confirmer ».",
    ], fill=SAGE_LIGHT, title="Comment fonctionne le planning")
    U = "cours/yoga-pour-tous/"
    pg, url = "Page d’un cours (exemple : « Yoga pour tous »)", "/cours/yoga-pour-tous/"
    rows = [("Lien de retour", "← Tous les cours"), ("Pastille", "Jour et horaire du cours (ex. « Jour et horaire à confirmer »)"), ("Titre", "Nom du cours (fiche CRS)"), ("Texte sous le titre", "Description courte du cours (fiche CRS)")]
    B.heading("FIC-01 — En-tête d’une page de cours", 2)
    meta_line(pg, url, "Section 1 sur 3")
    B.picture(shot("FIC-01"), max_w=17, max_h=5, caption="Capture réelle du site — FIC-01")
    B.label_table(rows)
    B.callout("Cette partie est **entièrement alimentée par la fiche du cours** (nom, description courte, jour et horaire). Rien d’autre à écrire ici ; "
              "le texte « ← Tous les cours » est fixe.", fill=SAND, color=INK)
    B.choice_table("FIC-01", "choix", "Votre choix :", [("conserver", "Conserver cette présentation"), ("modifier", "Souhaiter un changement")])
    B.field_table("FIC-01", [("remarques", "Remarques", 1.2, None)])
    register("FIC-01", "En-tête d’une page de cours", "Pages de cours", "/cours/<slug>/", wp="Gabarit `single-yev_cours` (Éditeur du site > Modèles)", pattern="—", dyn="Titre, extrait, champs yev_day/yev_start/yev_end (badge `when`)",
             files=f"{THEME}/templates/single-yev_cours.html ; {PLUG}/includes/block-bindings.php", img="—", method="Modifier le gabarit pour un changement structurel ; sinon la fiche cours.")
    B.heading("FIC-02 — Texte et informations pratiques d’une page de cours", 2).paragraph_format.page_break_before = True
    meta_line(pg, url, "Section 2 sur 3")
    B.picture(shot("FIC-02"), max_w=17, max_h=8, caption="Capture réelle du site — FIC-02 (exemple « Yoga pour tous »)")
    B.label_table([("Colonne de gauche", "Description complète du cours (fiche CRS) : paragraphe d’introduction, puis « Déroulement d’une séance » et « Pour qui ? »."),
                   ("Colonne de droite (encadré)", [("p", "Titre fixe : « Informations pratiques »"), ("p", "Jour · Horaire · Niveau / public · Enseignant·e · Lieu · (Information pratique si renseignée)"),
                                                     ("p", "Phrase fixe : « Tarifs et modalités d’inscription : voir les infos pratiques. »"), ("p", "Bouton : « Nous contacter » → page « Contact »")]),
                   ("Photo (facultative)", "Si une photo est ajoutée à la fiche, elle s’affiche au-dessus du texte. Aucune photo pour l’instant.")])
    B.choice_table("FIC-02", "choix", "Votre choix :", [("conserver", "Conserver cette présentation"), ("modifier", "Modifier les textes fixes")])
    B.field_table("FIC-02", [("texte_fixe", "Nouvelle phrase fixe sur les tarifs", 1.0, "Actuellement : « Tarifs et modalités d’inscription : voir les infos pratiques. »"),
                              ("bouton", "Texte du bouton", 0.9, "Actuellement : « Nous contacter »"), ("remarques", "Autres remarques", 1.4, None)])
    register("FIC-02", "Texte et infos pratiques d’une page de cours", "Pages de cours", "/cours/<slug>/", wp="Gabarit `single-yev_cours`", pattern="—",
             dyn="Contenu du cours + champs day/time/level/teacher/place/info via Block Bindings", files=f"{THEME}/templates/single-yev_cours.html ; {PLUG}/includes/block-bindings.php",
             img="Image mise en avant du cours (16/9)", method="Textes fixes (phrase tarifs, bouton) : modifier le gabarit. Reste : fiche cours.")
    section_xref("FIC-03", "Bandeau « Envie d’essayer ? »", pg, url, "GEN-04", "chapitre A", mp=dict(wp="Gabarit `single-yev_cours`", pattern="yoga-et-vie/contact-cta", dyn="—", files=f"{THEME}/templates/single-yev_cours.html", img="—", method="Voir GEN-04 ; ici le bloc est dans le gabarit."))
    B.heading("Fiches cours à remplir", 2, toc=False)
    B.para("Une fiche par cours existant, puis deux fiches vierges pour ajouter des cours. Les informations manquantes sont marquées « non renseigné » : "
           "c’est la raison pour laquelle le site affiche « à confirmer ».", after=4)
    for n, slug in enumerate(["yoga-pour-tous", "yoga-doux", "yoga-debutants", "respiration-relaxation", "yoga-pratique-reguliere"], 1):
        course_sheet(f"CRS-0{n}", slug)
    course_sheet("CRS-06", blank=True)
    course_sheet("CRS-07", blank=True)
    chapter_end("FIC", "pages de cours")


# ---------------------------------------------------------------------------
# G. ASSOCIATION
# ---------------------------------------------------------------------------

def chap_assoc():
    chapter("G", "L’association", "Cette page présente l’histoire, les valeurs, l’équipe et les modalités d’adhésion.")
    page_map(os.path.join(SHOTS, "MAP-ASS.jpg"), [("ASS-01","Titre de la page"),("ASS-02","Notre histoire"),("ASS-03","Nos valeurs"),("ASS-04","Les enseignant·e·s"),("ASS-05","Rejoindre l’association"),("ASS-06","Bandeau « Envie d’essayer ? »")])
    U, pg, url = "association/", "L’association", "/association/"
    rows, c = cur_rows(U, [0], band=True)
    section("ASS-01", "Titre de la page", pg, url, rows, pos="Section 1 sur 6", title=True, sub=True, text=False, move=False, remove=False, max_h=4,
            mp=dict(wp="Page « L’association » : titre + extrait", pattern="—", dyn="Titre et extrait de la page", files=f"{THEME}/templates/page.html", img="—", method="Modifier titre + extrait."))
    rows, c = cur_rows(U, [1])
    section("ASS-02", "Notre histoire", pg, url, rows, pos="Section 2 sur 6", title=True, text=True, text_h=4.0,
            text_label="Nouveau texte souhaité (histoire, date de création, bureau…)",
            hint_text="Les phrases « à compléter / à confirmer » attendent vos informations : date de création, personnes à l’origine, affiliation éventuelle à une fédération, composition du bureau.",
            mp=dict(wp="Page « L’association » — Colonnes titre + texte", pattern="Bloc propre à la composition `page-association` (pas de pattern séparé)", dyn="—", files=f"{THEME}/patterns/page-association.php", img="—", method="Éditer les paragraphes dans la page."))
    rows, c = cur_rows(U, [2])
    section("ASS-03", "Nos valeurs (trois blocs)", pg, url, rows, pos="Section 3 sur 6", title=True, text=True, text_h=3.0, text_label="Nouveaux titres et textes souhaités",
            hint_text="Pour chaque bloc (Accessibilité, Bienveillance, Convivialité) : titre + texte.",
            mp=dict(wp="Page « L’association » — 3 colonnes", pattern="yoga-et-vie/values", dyn="—", files=f"{THEME}/patterns/values.php", img="—", method="Éditer chaque colonne."))
    eb, ti, su, lines, bts, imgs = current(U, [3])
    rows = [("Petit titre", eb), ("Titre actuel", ti), ("Texte d’introduction", [l for l in lines[:1]]),
            ("Trois présentations (identiques)", [("h", "Prénom Nom"), ("p", "Présentation à venir : parcours, formation, approche du yoga, ce qu’elle ou il aime transmettre."), ("p", "Cours : à confirmer")]),
            ("Images", "Trois silhouettes « Portrait à venir » (illustration provisoire)")]
    section("ASS-04", "Les enseignant·e·s (trois emplacements)", pg, url, rows, pos="Section 4 sur 6", title=True, text=True, text_h=1.6, text_label="Nouveau texte d’introduction souhaité",
            note="Les présentations de chaque enseignant·e se rédigent dans les fiches ENS-01 à ENS-04 qui suivent : ne les écrivez pas ici.", max_h=9,
            mp=dict(wp="Page « L’association » — 3 cartes", pattern="yoga-et-vie/instructors", dyn="Statique (les cartes ne sont pas liées au champ « Enseignant·e » des cours)", files=f"{THEME}/patterns/instructors.php ; {THEME}/assets/images/portrait-a-venir.svg",
                    img="Image de chaque carte (portrait-a-venir.svg) → photo portrait carrée", method="Éditer chaque carte avec les fiches ENS ; dupliquer/supprimer des cartes selon le nombre d’enseignant·e·s."))
    rows, c = cur_rows(U, [4])
    section("ASS-05", "Rejoindre l’association (adhésion)", pg, url, rows, pos="Section 5 sur 6", title=True, text=True, nbtn=1, text_h=3.0,
            hint_text="Montant de l’adhésion et modalités : à écrire une seule fois dans INF-02 (page « Infos pratiques »). Ici, vous pouvez le reprendre ou renvoyer vers cette page.",
            mp=dict(wp="Page « L’association » — Groupe adhésion", pattern="Bloc propre à la composition `page-association`", dyn="—", files=f"{THEME}/patterns/page-association.php", img="—", method="Éditer le texte ; le montant détaillé est dans INF-02."))
    section_xref("ASS-06", "Bandeau « Envie d’essayer ? »", pg, url, "GEN-04", "chapitre A", mp=dict(wp="Page « L’association » (copie du pattern)", pattern="yoga-et-vie/contact-cta", dyn="—", files=f"{THEME}/patterns/contact-cta.php", img="—", method="Voir GEN-04."))
    B.heading("Fiches enseignant·e·s", 2, toc=False)
    B.para("Une fiche par emplacement actuellement affiché (trois « Prénom Nom »), plus une fiche vierge. **Aucun nom ni aucune qualification n’a été inventé** : tout est à compléter par l’association.", after=4)
    for n in range(1, 5):
        ref = f"ENS-0{n}"
        B.heading(f"{ref} — Fiche enseignant·e " + (f"n° {n}" if n < 4 else "(supplémentaire, vierge)"), 2).paragraph_format.page_break_before = (n % 2 == 1)
        meta_line("Page « L’association », section ASS-04", url)
        if n < 4:
            B.label_table([("Affiché actuellement", [("h", "Prénom Nom"), ("p", "Présentation à venir : parcours, formation, approche du yoga, ce qu’elle ou il aime transmettre."), ("p", "Cours : à confirmer"), ("note", "Image : silhouette « Portrait à venir »")])])
            B.choice_table(ref, "choix", "Votre choix :", [("conserver", "Garder cet emplacement"), ("modifier", "Le remplir (ci-dessous)"), ("supprimer", "Supprimer cet emplacement")])
        B.field_table(ref, [("nom", "Prénom et nom", 0.9, None), ("presentation", "Présentation", 3.0, "Parcours, approche du yoga, ce qu’elle ou il aime transmettre"),
                            ("formation", "Formation ou qualifications (si souhaité)", 1.4, "ex. diplômes, fédération, années d’expérience"),
                            ("cours", "Cours assurés", 1.0, "Noms des cours (voir CRS-01 à CRS-07)")])
        B.choice_table(ref, "photo", "Photo", [("sans", "Pas de photo"), ("avec", "J’envoie une photo")])
        B.field_table(ref, [("fichier", "Nom du fichier photo", 0.9, f"ex. {ref}-photo-prenom-nom.jpg"), ("complements", "Informations complémentaires", 1.4, None)])
        B.para("Il est prudent d’obtenir l’accord de chaque personne avant de publier son nom, sa photo et son parcours.", size=8.5, color=TAUPE, italic=True)
        register(ref, f"Fiche enseignant·e {n}", "L’association (ASS-04)", url, wp="Carte n° " + str(n) + " de la section ASS-04 (blocs dans la page « L’association »)", pattern="yoga-et-vie/instructors", dyn="Statique",
                 files=f"{THEME}/patterns/instructors.php", img="Image de la carte (portrait)", method="Éditer la carte n° " + str(n) + " : image, nom (titre 3), présentation, ligne « Cours : … ». Le nom doit être identique au champ « Enseignant·e » des fiches cours concernées.")
    chapter_end("ASS", "page « L’association »")


# ---------------------------------------------------------------------------
# H. ÉVÉNEMENTS (liste)
# ---------------------------------------------------------------------------

def chap_events():
    chapter("H", "Événements & actualités", "Cette page liste automatiquement les événements (stages, ateliers, assemblée générale…) et les actualités de l’association.")
    page_map(os.path.join(SHOTS, "MAP-EVT.jpg"), [("EVT-01","Titre de la page"),("EVT-02","Liste des événements et actualités")])
    U, pg, url = "evenements/", "Événements & actualités", "/evenements/"
    rows, c = cur_rows(U, [0], band=True)
    section("EVT-01", "Titre de la page", pg, url, rows, pos="Section 1 sur 2", title=True, sub=True, text=False, move=False, remove=False, max_h=4,
            mp=dict(wp="Page « Événements & actualités » : titre + extrait", pattern="—", dyn="Titre et extrait de la page", files=f"{THEME}/templates/page.html", img="—", method="Modifier titre + extrait. Le libellé du menu (« Événements ») est séparé (HDR-01)."))
    rows = [("Cartes", [("p", "Chaque carte affiche : une image, la catégorie (« Événements » ou « Actualités »), le titre, la pastille de date (« Date à confirmer » tant qu’aucune date n’est saisie), un résumé court et la date de publication.")]),
            ("Cartes affichées actuellement", [("li", "Assemblée générale de l’association (événement)"), ("li", "Atelier découverte de la respiration (événement)"), ("li", "Stage : respirer, s’ancrer (événement)"), ("li", "Bienvenue sur le nouveau site de Yoga et Vie (actualité)")]),
            ("Ordre", "Du plus récent au plus ancien selon la **date de publication** de chaque article.")]
    section("EVT-02", "Liste des événements et actualités", pg, url, rows, pos="Section 2 sur 2", text=False, move=False, remove=False, max_h=10,
            note="Cette liste se remplit toute seule à partir des fiches EVE et ACT (chapitre I). Rien à écrire ici, sauf si vous souhaitez un autre fonctionnement.",
            extra_fields=[("souhait", "Autre présentation souhaitée", 1.6, "ex. séparer événements et actualités, n’afficher que les événements à venir…")],
            mp=dict(wp="Page « Événements & actualités » — Boucle de requête (articles)", pattern="Bloc Query Loop dans la page (sans pattern séparé)", dyn="Articles `post` (catégories Événements / Actualités) ; champ `yev_event_date` ; images mises en avant",
                    files=f"{THEME}/templates/home.html ; {THEME}/templates/archive.html ; {PLUG}/includes/events.php", img="Images mises en avant des articles", method="Aucun contenu éditorial dans cette liste. Pages d’archives automatiques aussi : /category/evenements/ et /category/actualites/ (même présentation)."))
    B.callout("Deux pages d’archives automatiques existent aussi : **/category/evenements/** et **/category/actualites/**. Elles reprennent la même présentation "
              "(titre de la catégorie + cartes) et n’ont pas de texte propre à valider.", fill=SAND, color=INK)
    chapter_end("EVT", "page « Événements & actualités »")


# ---------------------------------------------------------------------------
# I. PAGES D'ÉVÉNEMENT + FICHES
# ---------------------------------------------------------------------------

def event_sheet(ref, slug=None, kind="evenement", blank=False):
    d = DATA.get(slug) if slug else None
    if d:
        B.heading(f"{ref} — Fiche : {d['title']}", 2).paragraph_format.page_break_before = (ref in ("EVE-01", "EVE-03", "ACT-01"))
        meta_line("Page d’un " + ("événement" if kind == "evenement" else "article d’actualité"), f"/{d['slug']}/")
        blocks = [("h" if k == "h2" else ("li" if k == "li" else "p"), t) for k, t in d["blocks"]]
        rows = [("Type", "Événement" if kind == "evenement" else "Actualité"), ("Titre", d["title"]), ("Résumé court", d["excerpt"] or "—")]
        if kind == "evenement":
            rows += [("Date", "Non renseignée (« Date à confirmer »)"), ("Horaire", "Non renseigné (« à confirmer »)"), ("Lieu", "Non renseigné (« Lieu à confirmer »)"),
                     ("Bouton d’inscription", "Aucun (le bouton n’apparaît que s’il est renseigné)")]
        rows += [("Texte complet", blocks), ("Image", "Illustration provisoire (dessin)")]
        B.para("Ce qui est enregistré actuellement", bold=True, size=10, color=SAGE_DARK, after=2, keep_next=True)
        B.label_table(rows)
        B.choice_table(ref, "choix", "Votre choix :", [("conserver", "Conserver tel quel"), ("modifier", "Modifier"), ("supprimer", "Supprimer")])
    else:
        B.heading(f"{ref} — Fiche vierge : nouvel " + ("événement" if kind == "evenement" else "article d’actualité"), 2)
        meta_line("Nouvelle page", "/nom-de-l-article/")
        B.para("Utilisez cette fiche pour annoncer un nouvel " + ("événement." if kind == "evenement" else "article d’actualité."), size=9.5)
    f = [("titre", "Titre", 0.9, None), ("court", "Résumé court", 1.4, "1 ou 2 phrases : affichées sur la carte dans la liste et sur l’accueil")]
    if kind == "evenement":
        f += [("date", "Date", 0.9, "jour/mois/année — laissez vide si inconnue"), ("horaire", "Horaire", 0.9, "ex. 14h – 17h"), ("lieu", "Lieu", 0.9, "Salle, adresse")]
    f += [("texte", "Texte complet", 3.6, "Présentation, programme, informations pratiques (tarif, nombre de places, inscription…)")]
    B.field_table(ref, f)
    if kind == "evenement":
        B.field_table(ref, [("bouton_texte", "Texte du bouton (facultatif)", 0.9, "ex. « S’inscrire »"), ("bouton_lien", "Lien du bouton (facultatif)", 0.9, "Adresse internet ou page du site")])
    B.choice_table(ref, "photo", "Photo", [("conserver", "Garder l’illustration actuelle"), ("remplacer", "J’envoie une photo"), ("sans", "Pas de photo")])
    B.field_table(ref, [("fichier", "Nom du fichier photo", 0.9, f"ex. {ref}-photo.jpg"), ("alt", "Description de la photo", 0.9, "Une phrase (facultatif)"), ("remarques", "Autres remarques", 1.4, None)])
    if d:
        register(ref, f"Fiche — {d['title']}", "Page de l’article", f"/{d['slug']}/ ; /evenements/", wp=f"Article `post`, slug `{d['slug']}` (ID démo #{d['id']}), catégorie " + ("Événements" if kind == "evenement" else "Actualités"),
                 pattern="Modèle `single` + pattern `yoga-et-vie/event-content` à l’insertion", dyn="Champs `yev_event_date`, `yev_event_time`, `yev_event_place`, `yev_event_cta_label`, `yev_event_cta_url` ; extrait ; image mise en avant",
                 files=f"{PLUG}/includes/events.php ; {PLUG}/includes/fields.php ; {THEME}/templates/single.html ; {THEME}/patterns/event-content.php", img="Image mise en avant de l’article",
                 method="`wp post update <ID>` + `wp post meta update <ID> yev_event_date YYYY-MM-DD` (+ time/place/cta). Catégorie `evenements` = événement ; `actualites` = actualité.")
    else:
        register(ref, "Fiche vierge " + ("événement" if kind == "evenement" else "actualité"), "Nouvel article", "/<slug>/", wp="Nouvel article (catégorie " + ("Événements" if kind == "evenement" else "Actualités") + ")", pattern="`yoga-et-vie/event-content` (événement)",
                 dyn="Mêmes champs que les autres fiches", files=f"{PLUG}/includes/events.php ; {THEME}/patterns/event-content.php", img="Image mise en avant", method="Créer un article (Articles > Ajouter) dans la bonne catégorie.")


def chap_event_pages():
    chapter("I", "Pages d’un événement ou d’une actualité et fiches à remplir",
            "Chaque événement ou actualité a sa propre page. Voici la présentation commune, puis **une fiche à remplir** pour chaque contenu existant et des fiches vierges.")
    pg = "Page d’un événement"
    B.heading("EVT-03 — Page d’un événement (exemple : « Stage : respirer, s’ancrer »)", 2).paragraph_format.page_break_before = True
    meta_line(pg, "/stage-respirer-sancrer/")
    B.picture(shot("EVT-03"), max_w=11, max_h=13, caption="Capture réelle du site — EVT-03")
    B.label_table([("En-tête", "Lien « ← Tous les événements et actualités », titre, date de publication"),
                   ("Encadré « L’événement en bref »", "Quand (date) · Où (lieu) · Horaire et bouton d’inscription s’ils sont renseignés — **repris des champs de la fiche EVE**"),
                   ("Image", "Image de l’événement (fiche EVE)"), ("Texte", "Présentation, « Au programme » (liste), « Informations pratiques » — texte de la fiche EVE"),
                   ("Bas de page", "Liens vers l’événement précédent et suivant")])
    B.choice_table("EVT-03", "choix", "Votre choix :", [("conserver", "Conserver cette présentation"), ("modifier", "Souhaiter un changement")])
    B.field_table("EVT-03", [("remarques", "Remarques", 1.4, None)])
    register("EVT-03", "Page d’un événement", "Pages d’événements", "/<slug>/", wp="Modèle `single` (articles) + contenu de l’article", pattern="yoga-et-vie/event-content", dyn="Champs d’événement affichés en encadré (via Block Bindings) ; image mise en avant",
             files=f"{THEME}/templates/single.html ; {THEME}/patterns/event-content.php ; {PLUG}/includes/events.php", img="Image mise en avant", method="Changement structurel : modèle `single`. Sinon : fiches EVE.")
    B.heading("EVT-04 — Page d’une actualité (exemple : « Bienvenue sur le nouveau site »)", 2).paragraph_format.page_break_before = True
    meta_line("Page d’une actualité", "/bienvenue-nouveau-site/")
    B.picture(shot("EVT-04"), max_w=10, max_h=13, caption="Capture réelle du site — EVT-04")
    B.label_table([("Différence", "Même présentation qu’un événement, **sans** l’encadré « L’événement en bref » (une actualité n’a pas de date ni de lieu).")])
    B.choice_table("EVT-04", "choix", "Votre choix :", [("conserver", "Conserver cette présentation"), ("modifier", "Souhaiter un changement")])
    B.field_table("EVT-04", [("remarques", "Remarques", 1.4, None)])
    register("EVT-04", "Page d’une actualité", "Pages d’actualités", "/<slug>/", wp="Modèle `single` (articles) — encadré masqué si aucun champ d’événement", pattern="—", dyn="Image mise en avant ; contenu de l’article",
             files=f"{THEME}/templates/single.html", img="Image mise en avant", method="Voir fiches ACT.")
    B.heading("Fiches à remplir", 2, toc=False)
    event_sheet("EVE-01", "assemblee-generale")
    event_sheet("EVE-02", "atelier-decouverte-respiration")
    event_sheet("EVE-03", "stage-respirer-sancrer")
    event_sheet("ACT-01", "bienvenue-nouveau-site", kind="actualite")
    event_sheet("EVE-04", None)
    event_sheet("ACT-02", None, kind="actualite")
    chapter_end("EVE", "événements et actualités")


# ---------------------------------------------------------------------------
# J. INFOS PRATIQUES
# ---------------------------------------------------------------------------

def chap_infos():
    chapter("J", "Infos pratiques",
            "Cette page rassemble ce que les visiteurs veulent savoir avant de venir : lieux, tarifs, inscription, matériel. "
            "**C’est ici que vous validez une seule fois** les tarifs, l’adhésion, l’inscription, les horaires de la saison et les lieux ; les autres pages y renvoient.")
    page_map(os.path.join(SHOTS, "MAP-INF.jpg"), [("INF-01","Titre de la page"),("INF-02","Bon à savoir (tarifs, inscription…)"),("INF-03","Lieux de pratique"),("INF-04","Questions fréquentes"),("INF-05","Bandeau « Envie d’essayer ? »"),("INF-06 à 08","Zones complémentaires à remplir")])
    U, pg, url = "infos-pratiques/", "Infos pratiques", "/infos-pratiques/"
    rows, c = cur_rows(U, [0], band=True)
    section("INF-01", "Titre de la page", pg, url, rows, pos="Section 1 sur 5", title=True, sub=True, text=False, move=False, remove=False, max_h=4,
            mp=dict(wp="Page « Infos pratiques » : titre + extrait", pattern="—", dyn="Titre et extrait de la page", files=f"{THEME}/templates/page.html", img="—", method="Modifier titre + extrait."))
    # INF-02 : blocs
    B.heading("INF-02 — Bon à savoir (cinq blocs)", 2).paragraph_format.page_break_before = True
    meta_line(pg, url, "Section 2 sur 5")
    B.picture(shot("INF-02"), max_w=17, max_h=10, caption="Capture réelle du site — INF-02")
    B.callout("Cette section contient **les informations qui reviennent le plus souvent dans les questions** : tarifs, adhésion, inscription, horaires de la saison. "
              "Remplissez-les ici, une fois pour toutes. Les pages « Les cours », « L’association » et les pages de cours y renvoient.", fill=SAND, color=INK)
    blocks = [
        ("Où pratiquer ?", "Les cours ont lieu à Albertville. Adresse(s) des salles à confirmer.  [Lien : « Voir les lieux de pratique » → section INF-03]", "Lieux et adresses : voir INF-03 (ne les écrivez qu’une fois)."),
        ("Tarifs", "Tarifs 2026–2027 à venir. Ils comprendront l’adhésion à l’association et la participation aux cours.  Modes de paiement acceptés : à confirmer.", "Montants (cotisation d’adhésion, cours à l’année / au trimestre / à la séance, tarifs réduits, cours d’essai), modes de paiement acceptés."),
        ("Inscription", "Procédure d’inscription à confirmer (formulaire, permanence, certificat médical éventuel…).  [Lien : « Nous contacter pour s’inscrire » → page Contact]", "Comment s’inscrire, à quelles dates, quels documents fournir (certificat médical ? bulletin d’inscription ?)."),
        ("À apporter", "• Une tenue souple et confortable  • Une petite couverture pour la relaxation  • Une bouteille d’eau  • Un tapis : à confirmer (prêt possible ou non)", "Liste du matériel à apporter ; précisez si des tapis sont prêtés."),
        ("Saison et vacances", "Calendrier de la saison 2026–2027 (reprise des cours, vacances, périodes sans cours) : à confirmer.", "Date de reprise, vacances scolaires suivies ou non, jours fériés, date de fin de saison."),
    ]
    t = B.doc.add_table(rows=1, cols=2)
    B.table_borders(t, SAGE)
    for c, txt in zip(t.rows[0].cells, ("Actuellement sur le site", "Votre version")):
        B.shade(c, SAGE_DARK); B.cell_margins(c)
        B._runs(c.paragraphs[0], txt, 9, "FFFFFF", True)
    for i, (ti, tx, hint) in enumerate(blocks, 1):
        row = t.add_row(); B.no_split(row); B.min_height(row, 2.4)
        l, r = row.cells
        B.shade(l, SAGE_LIGHT); B.cell_margins(l); B.cell_margins(r)
        B._runs(l.paragraphs[0], ti, 9.5, FOREST, True)
        p2 = l.add_paragraph(); p2.paragraph_format.space_after = Pt(2)
        B._runs(p2, fr(tx), 8.8)
        p3 = l.add_paragraph(); p3.paragraph_format.space_after = Pt(0)
        B._runs(p3, fr("À fournir : " + hint), 8, TAUPE, None, True)
        B.sdt_block(r, f"INF-02|bloc{i}_{ti}", f"Votre version : {ti}")
    B.set_widths(t, [8.0, 9.0])
    B.spacer(6)
    B.choice_table("INF-02", "choix", "Votre choix :", [("conserver", "Conserver la structure"), ("modifier", "Modifier cette section"), ("deplacer", "Déplacer cette section")])
    B.field_table("INF-02", [("titre", "Nouveau titre de la section", 0.9, "Actuellement : « Infos pratiques » (petit titre : « Bon à savoir »)"),
                              ("blocs_sup", "Blocs à ajouter ou à supprimer", 1.6, "ex. ajouter « Certificat médical », supprimer « À apporter »"), ("remarques", "Autres remarques", 1.4, None)])
    register("INF-02", "Bon à savoir (5 blocs : lieux, tarifs, inscription, à apporter, saison)", pg, url, wp="Page « Infos pratiques » — grille de 5 cartes", pattern="yoga-et-vie/practical-info", dyn="Statique",
             files=f"{THEME}/patterns/practical-info.php", img="—", method="Éditer chaque carte. **Source unique** pour tarifs / adhésion / inscription / saison : les autres pages renvoient ici. Contient aussi des liens internes vers `#lieux` (INF-03) et /contact/.")
    section("INF-03", "Lieux de pratique (deux cartes)", pg, url, cur_rows(U, [2])[0], pos="Section 3 sur 5", title=True, text=True, text_h=3.4, text_label="Nouveaux noms et adresses souhaités",
            hint_text="Pour chaque lieu : nom de la salle, adresse complète, accès (stationnement, accessibilité PMR). Supprimez la 2e carte si tous les cours ont lieu au même endroit. Cette section est aussi sur la page « Contact » (CON-04).",
            mp=dict(wp="Pages « Infos pratiques » et « Contact » — 2 cartes + liens OpenStreetMap", pattern="yoga-et-vie/locations", dyn="Statique ; liens externes vers OpenStreetMap (aucune carte intégrée)", files=f"{THEME}/patterns/locations.php",
                    img="—", method="**Même contenu dans 2 pages** (INF-03, CON-04). Remplacer les liens OpenStreetMap par l’adresse réelle (recherche ou coordonnées)."),
            extra_fields=[("liens_cartes", "Liens vers les cartes", 0.9, "Laissez vide : nous ajouterons les liens à partir des adresses")])
    section_xref_placeholder = None
    # INF-04
    B.heading("INF-04 — Questions fréquentes", 2)
    meta_line(pg, url, "Section 4 sur 5")
    B.picture(shot("INF-04"), max_w=9.5, max_h=7, caption="Capture réelle du site — INF-04")
    B.callout("Cette liste est **identique** à celle de la page « Le yoga » (**YOG-05**). Une seule réponse à donner : en YOG-05.", fill=SAND, color=INK)
    B.choice_table("INF-04", "choix", "Votre choix :", [("meme", "Même choix que YOG-05"), ("different", "Je souhaite une liste différente ici")])
    B.field_table("INF-04", [("different_texte", "Contenu différent souhaité (si besoin)", 1.4, None)])
    register("INF-04", "Questions fréquentes", pg, url, wp="Page « Infos pratiques » (copie du pattern)", pattern="yoga-et-vie/faq", dyn="—", files=f"{THEME}/patterns/faq.php", img="—", method="Même contenu que YOG-05.")
    section_xref("INF-05", "Bandeau « Envie d’essayer ? »", pg, url, "GEN-04", "chapitre A", mp=dict(wp="Page « Infos pratiques » (copie du pattern)", pattern="yoga-et-vie/contact-cta", dyn="—", files=f"{THEME}/patterns/contact-cta.php", img="—", method="Voir GEN-04."))
    # Zones de validation complémentaires
    B.heading("INF-06 — Tarifs et adhésion (récapitulatif à compléter)", 2).paragraph_format.page_break_before = True
    B.para("Pour nous éviter de vous poser plusieurs fois la question, voici **un tableau unique** qui alimente les sections INF-02 (Tarifs, Inscription), ASS-05 (Adhésion) et les fiches de cours. "
           "Ne le remplissez que s’il est plus simple pour vous que les zones ci-dessus.", size=9.5)
    B.field_table("INF-06", [("adhesion", "Montant de l’adhésion 2026–2027", 0.9, None), ("cours", "Tarifs des cours", 1.8, "à l’année, au trimestre, à la séance, tarifs réduits…"),
                              ("essai", "Cours d’essai", 0.9, "gratuit ? conditions ?"), ("paiement", "Modes de paiement acceptés", 0.9, "chèque, espèces, virement, ANCV, Pass'Sport…"),
                              ("certificat", "Certificat médical", 0.9, "demandé ou non"), ("dates", "Dates d’inscription / permanences", 1.2, None)])
    register("INF-06", "Tarifs et adhésion (récapitulatif)", pg, url, wp="Alimente INF-02, ASS-05, fiches CRS", pattern="—", dyn="—", files=f"{THEME}/patterns/practical-info.php ; {THEME}/patterns/page-association.php", img="—", method="Répercuter dans INF-02 (source) et ASS-05.")
    B.heading("INF-07 — Documents PDF à mettre à disposition (ajout optionnel)", 2)
    B.para("Le site n’affiche aucun document à télécharger pour l’instant. Si vous souhaitez en proposer (bulletin d’inscription, règlement intérieur, planning imprimable…), listez-les ici. "
           "Un lien de téléchargement sera ajouté à l’endroit que vous indiquez.", size=9.5)
    t = B.doc.add_table(rows=1, cols=4)
    B.table_borders(t, SAGE)
    for c, txt in zip(t.rows[0].cells, ("Document", "Nom du fichier PDF", "Où l’afficher ?", "Texte du lien")):
        B.shade(c, SAGE_DARK); B.cell_margins(c)
        B._runs(c.paragraphs[0], txt, 9, "FFFFFF", True)
    for n in range(1, 4):
        row = t.add_row(); B.no_split(row); B.min_height(row, 1.0)
        for j, cell in enumerate(row.cells):
            B.cell_margins(cell)
            B.sdt_block(cell, f"INF-07|doc{n}_{j}", f"Document {n} — colonne {j + 1}", "Écrivez ici")
    B.set_widths(t, [4.6, 4.4, 4.0, 4.0])
    B.spacer(4)
    B.para("Nom conseillé : INF-07-bulletin-inscription.pdf (voir le chapitre « Photos et documents »).", size=8.5, color=TAUPE, italic=True)
    register("INF-07", "Documents PDF (ajout optionnel)", pg, url, wp="Nouveau : fichiers PDF dans la médiathèque + liens (bloc Fichier ou bouton)", pattern="—", dyn="—", files="—", img="PDF : médiathèque WP", method="Importer les PDF et ajouter un bloc Fichier/Bouton à l’endroit demandé. Aucune fonction dédiée dans le thème.")
    B.heading("INF-08 — Horaires, coordonnées et informations utiles", 2)
    B.para("**Horaires des cours** : ils sont saisis dans les fiches cours (CRS) et s’affichent automatiquement sur toutes les pages. "
           "**Lieux** : voir INF-03. **Coordonnées de l’association** (adresse postale, e-mail, téléphone, permanences) : voir CON-03, elles se retrouvent aussi dans le pied de page (FTR-03). "
           "Utilisez la zone ci-dessous pour toute autre information utile que les visiteurs devraient trouver.", size=9.5)
    B.field_table("INF-08", [("utiles", "Autres informations utiles", 2.4, "ex. accès en transports, stationnement, consignes, cours annulés en cas de…"), ("remarques", "Autres remarques", 1.4, None)])
    register("INF-08", "Autres informations utiles", pg, url, wp="Nouveau contenu éventuel dans la page « Infos pratiques »", pattern="—", dyn="—", files=f"{THEME}/patterns/practical-info.php", img="—", method="Ajouter un bloc dans la page si renseigné.")
    chapter_end("INF", "page « Infos pratiques »")


# ---------------------------------------------------------------------------
# K. CONTACT
# ---------------------------------------------------------------------------

def chap_contact():
    chapter("K", "Contact", "Cette page permet d’écrire à l’association et rassemble ses coordonnées.")
    page_map(os.path.join(SHOTS, "MAP-CON.jpg"), [("CON-01","Titre de la page"),("CON-02","Formulaire de contact"),("CON-03","Coordonnées"),("CON-04","Lieux de pratique")])
    U, pg, url = "contact/", "Contact", "/contact/"
    rows, c = cur_rows(U, [0], band=True)
    section("CON-01", "Titre de la page", pg, url, rows, pos="Section 1 sur 4", title=True, sub=True, text=False, move=False, remove=False, max_h=4,
            mp=dict(wp="Page « Contact » : titre + extrait", pattern="—", dyn="Titre et extrait de la page", files=f"{THEME}/templates/page.html", img="—", method="Modifier titre + extrait."))
    B.heading("CON-02 — Formulaire de contact", 2).paragraph_format.page_break_before = True
    meta_line(pg, url, "Section 2 sur 4 (colonne de gauche)")
    B.picture(shot("CON-02"), max_w=11, max_h=11, caption="Capture réelle du site — CON-02")
    B.label_table([("Titre actuel", "Écrivez-nous"), ("Texte actuel", "Une question sur les cours, l’inscription ou un événement ? Laissez-nous un message, un membre de l’association vous répondra."),
                   ("Message de démonstration", "Formulaire en mode démonstration : les messages ne sont pas encore envoyés. (disparaît lors de l’activation)"),
                   ("Champs du formulaire", [("li", "Nom et prénom *"), ("li", "Adresse e-mail *"), ("li", "Téléphone (facultatif)"), ("li", "Objet : Renseignements sur les cours · Inscription / adhésion · Stage ou événement · Autre demande"), ("li", "Votre message *"),
                                            ("li", "Case : « J’accepte que les informations saisies soient utilisées uniquement pour répondre à ma demande. Politique de confidentialité * »")]),
                   ("Bouton", "« Envoyer le message »")])
    B.callout("Les messages sont **envoyés par e-mail** à une adresse de l’association. Ils ne sont **pas conservés** sur le site. Le formulaire reste en mode démonstration tant que l’envoi n’est pas activé au moment de la mise en ligne.", fill=SAND, color=INK)
    B.choice_table("CON-02", "choix", "Votre choix :", [("conserver", "Conserver le formulaire tel quel"), ("modifier", "Modifier"), ("deplacer", "Déplacer")])
    B.field_table("CON-02", [("titre", "Nouveau titre souhaité", 0.9, None), ("texte", "Nouveau texte d’introduction souhaité", 1.6, None),
                              ("objets", "Choix du menu « Objet »", 1.6, "Une proposition par ligne (actuellement : 4 choix)"),
                              ("bouton", "Texte du bouton d’envoi", 0.9, None),
                              ("email_reception", "Adresse e-mail qui recevra les messages", 0.9, "Idéalement une adresse de l’association consultée régulièrement"),
                              ("delai", "Délai de réponse annoncé", 0.9, "Actuellement dans CON-03 : « quelques jours »"),
                              ("remarques", "Autres remarques", 1.4, None)])
    register("CON-02", "Formulaire de contact", pg, url, wp="Page « Contact » — code court `[yev_contact_form]`", pattern="Composition `page-contact` (code court)", dyn="Formulaire du plugin ; options Réglages > Yoga et Vie (envoi réel, adresse de réception)",
             files=f"{PLUG}/includes/contact-form.php ; {PLUG}/includes/settings.php ; {THEME}/patterns/page-contact.php", img="—",
             method="Textes du formulaire : `contact-form.php` (champs et menu « Objet » codés dans le plugin). Titre/intro : page. Adresse : option `yev_settings[contact_email]` ; activer `contact_enabled`.")
    B.heading("CON-03 — Coordonnées", 2).paragraph_format.page_break_before = True
    meta_line(pg, url, "Section 2 sur 4 (colonne de droite)")
    B.picture(shot("CON-03"), max_w=7.5, max_h=9, caption="Capture réelle du site — CON-03")
    B.label_table([("Titre", "Coordonnées"), ("Association", "Yoga et Vie — Adresse postale à confirmer — 73200 Albertville"), ("E-mail", "À confirmer"), ("Téléphone", "À confirmer"),
                   ("Permanences / accueil", "À confirmer"), ("Phrase de fin", "Nous répondons généralement sous quelques jours. Merci de votre patience : l’association est animée par des bénévoles.")])
    B.choice_table("CON-03", "choix", "Votre choix :", [("conserver", "Conserver"), ("modifier", "Modifier")])
    B.field_table("CON-03", [("nom", "Nom de l’association", 0.9, None), ("adresse", "Adresse postale complète", 1.2, None), ("email", "Adresse e-mail publique", 0.9, "Celle qui sera affichée sur le site"),
                              ("tel", "Numéro de téléphone", 0.9, "ou « aucun » si vous ne souhaitez pas en afficher"), ("permanences", "Permanences / accueil", 1.2, "jours, horaires, lieu"),
                              ("phrase", "Phrase de fin", 0.9, None), ("remarques", "Autres remarques", 1.0, None)])
    B.para("Ces coordonnées seront aussi reprises dans le pied de page (FTR-03) et dans les mentions légales (LEG-02) : une seule réponse suffit.", size=8.5, color=TAUPE, italic=True)
    register("CON-03", "Coordonnées", pg, url, wp="Page « Contact » — carte Coordonnées ; reprise partielle dans le pied de page", pattern="yoga-et-vie/contact-details", dyn="Statique", files=f"{THEME}/patterns/contact-details.php ; {THEME}/parts/footer.html",
             img="—", method="Éditer la carte ; **répercuter dans FTR-03 (pied de page) et LEG-02**.")
    section_xref("CON-04", "Lieux de pratique", pg, url, "INF-03", "page « Infos pratiques »", mp=dict(wp="Page « Contact » (copie du pattern)", pattern="yoga-et-vie/locations", dyn="—", files=f"{THEME}/patterns/locations.php", img="—", method="Même contenu que INF-03."))
    chapter_end("CON", "page « Contact »")


# ---------------------------------------------------------------------------
# L / M. LÉGAL
# ---------------------------------------------------------------------------

def legal_note():
    B.callout(["**Deux types d’informations sont distingués dans ce chapitre :**",
               "• **À fournir par l’association** : les faits qui vous concernent (nom officiel, adresse du siège, numéro d’association, personne responsable…). Seule l’association peut les donner.",
               "• **Formulations juridiques et techniques** : la rédaction des textes sera **finalisée avant la mise en ligne**. Les phrases actuelles sont des bases de travail ; elles ne sont pas encore validées.",
               "**Important :** remplir ce questionnaire ne suffit pas, à lui seul, à garantir la conformité du site au RGPD ou à toute autre réglementation. Nous vous accompagnerons dans la finalisation et nous vous recommandons de faire relire ces pages par une personne compétente."],
              fill=SAND, color=INK, title="À lire avant de remplir")


def legal_section(ref, name, pg, url, shot_ref, cur, fields, pos, mp):
    B.heading(f"{ref} — {name}", 2)
    meta_line(pg, url, pos)
    B.picture(shot(shot_ref), max_w=14.5, max_h=7, caption=f"Capture réelle du site — {ref}")
    B.para("Ce qui est affiché actuellement", bold=True, size=10, color=SAGE_DARK, after=2, keep_next=True)
    B.label_table([("Texte actuel", cur)])
    B.choice_table(ref, "choix", "Votre choix :", [("conserver", "Conserver (sous réserve de la relecture finale)"), ("modifier", "Informations à fournir ou à modifier")])
    B.field_table(ref, fields)
    register(ref, name, pg, url, **mp)


def chap_legal():
    chapter("L", "Mentions légales", "Cette page donne l’identité de l’association, l’hébergeur du site et les droits sur les contenus.")
    legal_note()
    U, pg, url = "mentions-legales/", "Mentions légales", "/mentions-legales/"
    lmp = lambda m: dict(wp="Page « Mentions légales » (modèle `page-legal`)", pattern="yoga-et-vie/legal-notice", dyn="« Dernière mise à jour » : date de modification de la page (affichée après la première modification)", files=f"{THEME}/patterns/legal-notice.php ; {THEME}/templates/page-legal.html", img="—", method=m)
    legal_section("LEG-01", "Titre et avertissement", pg, url, "LEG-01",
                  [("p", "Titre : Mentions légales"), ("p", "Dernière mise à jour : (la date s’affichera automatiquement après la première modification de la page)"),
                   ("p", "Page en cours de rédaction : les éléments entre crochets seront complétés par l’association.")],
                  [("remarques", "Remarques", 1.0, "L’avertissement « Page en cours de rédaction » sera retiré une fois la page complétée")], "Section 1 sur 5",
                  lmp("Retirer l’avertissement `yev-note` une fois la page complétée."))
    legal_section("LEG-02", "Éditeur du site", pg, url, "LEG-02",
                  [("p", "Yoga et Vie — association déclarée [forme juridique à confirmer]"), ("p", "Siège social : [adresse à compléter], 73200 Albertville"), ("p", "Numéro RNA : [à compléter] — SIRET : [le cas échéant]"),
                   ("p", "Contact : via la page Contact ou [adresse e-mail à compléter]"), ("p", "Directeur·rice de la publication : [nom, fonction — en général la présidence de l’association]")],
                  [("forme", "Forme juridique", 0.9, "ex. association loi 1901"), ("siege", "Adresse du siège social", 1.1, None), ("rna", "Numéro RNA (W…)", 0.9, "Figure sur le récépissé de déclaration"),
                   ("siret", "Numéro SIRET (le cas échéant)", 0.9, "Laissez vide si l’association n’en a pas"), ("email", "Adresse e-mail de contact", 0.9, None),
                   ("directeur", "Directeur·rice de la publication (nom et fonction)", 0.9, "En général la présidence")], "Section 2 sur 5", lmp("Remplacer les passages entre crochets."))
    legal_section("LEG-03", "Hébergement", pg, url, "LEG-03", [("p", "[Nom de l’hébergeur, adresse, téléphone — à compléter lors de la mise en ligne]")],
                  [("note", "Information", 0.9, "Cette information sera **complétée par nous** au moment de la mise en ligne, selon l’hébergeur retenu : rien à fournir."), ("remarques", "Remarques", 0.9, None)], "Section 3 sur 5",
                  lmp("À compléter par le développeur à la mise en ligne (hébergeur choisi). Aucun hébergeur n’est encore défini."))
    legal_section("LEG-04", "Propriété intellectuelle", pg, url, "LEG-04",
                  [("p", "Les textes, photographies et éléments graphiques de ce site sont la propriété de l’association Yoga et Vie ou de leurs auteurs, et ne peuvent être reproduits sans autorisation. Crédits photos : [à compléter]."),
                   ("p", "Polices de caractères : Lora et Figtree, sous licence SIL Open Font License, hébergées sur ce site (aucun appel à un service tiers).")],
                  [("credits", "Crédits photos", 1.4, "Nom du ou de la photographe pour chaque photo (voir l’inventaire PHO)"), ("remarques", "Remarques", 0.9, None)], "Section 4 sur 5", lmp("Renseigner les crédits à partir de l’inventaire PHO."))
    legal_section("LEG-05", "Données personnelles", pg, url, "LEG-05", [("p", "Pour en savoir plus sur la manière dont vos données sont traitées, consultez notre politique de confidentialité.")],
                  [("remarques", "Remarques", 0.9, "Ce paragraphe renvoie vers CNF-01 à CNF-08")], "Section 5 sur 5", lmp("Texte de renvoi uniquement."))
    chapter_end("LEG", "mentions légales")


def chap_privacy():
    chapter("M", "Politique de confidentialité", "Cette page explique aux visiteurs ce que devient ce qu’ils écrivent dans le formulaire de contact.")
    legal_note()
    U, pg, url = "politique-de-confidentialite/", "Politique de confidentialité", "/politique-de-confidentialite/"
    pmp = lambda m: dict(wp="Page « Politique de confidentialité » (modèle `page-legal`)", pattern="yoga-et-vie/privacy-policy", dyn="« Dernière mise à jour » : date de modification de la page", files=f"{THEME}/patterns/privacy-policy.php ; {THEME}/templates/page-legal.html", img="—", method=m)
    legal_section("CNF-01", "Titre et avertissement", pg, url, "CNF-01",
                  [("p", "Titre : Politique de confidentialité"), ("p", "Dernière mise à jour : (affichée automatiquement après la première modification)"), ("p", "Page en cours de rédaction : les éléments entre crochets seront complétés par l’association.")],
                  [("remarques", "Remarques", 0.9, None)], "Section 1 sur 8", pmp("Retirer l’avertissement une fois la page complétée."))
    legal_section("CNF-02", "Qui est responsable de vos données ?", pg, url, "CNF-02",
                  [("p", "L’association Yoga et Vie, [adresse du siège à compléter], 73200 Albertville, représentée par [nom et fonction]. Contact : [adresse e-mail à compléter].")],
                  [("siege", "Adresse du siège (si différente de LEG-02)", 0.9, "Sinon écrivez « idem LEG-02 »"), ("representant", "Nom et fonction de la personne qui représente l’association", 0.9, None), ("email", "Adresse e-mail de contact pour les données", 0.9, None)],
                  "Section 2 sur 8", pmp("Remplacer les crochets. Reprendre les informations de LEG-02."))
    legal_section("CNF-03", "Quelles données collectons-nous ?", pg, url, "CNF-03",
                  [("p", "Uniquement celles que vous nous transmettez volontairement via le formulaire de contact : nom, adresse e-mail, téléphone (facultatif) et contenu de votre message. [Ajouter ici, le cas échéant, les données liées aux inscriptions et adhésions.]")],
                  [("inscriptions", "Données demandées pour les inscriptions et adhésions", 1.8, "Que demandez-vous aux adhérents ? (nom, adresse, date de naissance, certificat médical…) et sur quel support (papier, tableur, logiciel) ?")],
                  "Section 3 sur 8", pmp("Compléter le crochet avec les données d’inscription décrites par l’association."))
    legal_section("CNF-04", "Pourquoi ?", pg, url, "CNF-04",
                  [("p", "Pour répondre à votre demande et, si vous adhérez, pour la gestion de votre adhésion et l’organisation des cours. Base légale : votre consentement (formulaire de contact) et l’exécution de l’adhésion.")],
                  [("remarques", "Remarques", 1.2, "La formulation juridique sera finalisée par nous avant la mise en ligne")], "Section 4 sur 8", pmp("Formulation à valider juridiquement."))
    legal_section("CNF-05", "Combien de temps ?", pg, url, "CNF-05",
                  [("p", "Les messages reçus sont conservés [durée à définir, par exemple 12 mois] puis supprimés. Ils ne sont pas enregistrés dans la base de données du site : ils sont transmis par e-mail à l’association.")],
                  [("duree", "Durée de conservation souhaitée pour les messages", 0.9, "ex. 12 mois — c’est une décision de l’association"), ("remarques", "Remarques", 0.9, None)], "Section 5 sur 8", pmp("Renseigner la durée. Fait technique à confirmer : messages non stockés dans la base du site (`contact-form.php`)."))
    legal_section("CNF-06", "Qui y a accès ?", pg, url, "CNF-06",
                  [("p", "Seuls les membres du bureau de l’association chargés de répondre. Vos données ne sont jamais vendues ni cédées à des tiers.")],
                  [("personnes", "Personnes qui lisent les messages", 0.9, "Président·e, secrétaire… (fonctions, pas forcément les noms)"), ("remarques", "Remarques", 0.9, None)], "Section 6 sur 8", pmp("Vérifier l’exactitude avec l’association."))
    legal_section("CNF-07", "Cookies et mesure d’audience", pg, url, "CNF-07",
                  [("p", "Ce site n’utilise ni cookie publicitaire, ni outil de mesure d’audience, ni réseau social intégré. Seuls des cookies techniques strictement nécessaires peuvent être déposés lorsqu’un administrateur se connecte à l’espace d’administration. Aucune bannière de consentement n’est donc nécessaire.")],
                  [("note", "Information", 0.9, "Texte technique : il décrit le site tel qu’il est aujourd’hui. Si vous souhaitez ajouter plus tard des statistiques de visite, une carte interactive ou des réseaux sociaux, **prévenez-nous** : ce texte devra changer."), ("remarques", "Remarques", 0.9, None)],
                  "Section 7 sur 8", pmp("Texte décrivant l’état technique actuel (aucun traceur). À revoir si un outil tiers est ajouté."))
    legal_section("CNF-08", "Vos droits", pg, url, "CNF-08",
                  [("p", "Vous disposez d’un droit d’accès, de rectification, d’effacement, d’opposition, de limitation et de portabilité de vos données. Pour les exercer, écrivez-nous via la page Contact. Vous pouvez également introduire une réclamation auprès de la CNIL (www.cnil.fr).")],
                  [("remarques", "Remarques", 1.0, "Les mentions de droits seront relues avant la mise en ligne")], "Section 8 sur 8", pmp("Formulation à valider juridiquement."))
    chapter_end("CNF", "politique de confidentialité")


# ---------------------------------------------------------------------------
# N. PIED DE PAGE
# ---------------------------------------------------------------------------

def chap_footer():
    chapter("N", "Pied de page", "Le pied de page se trouve tout en bas de **toutes** les pages. Il est vert foncé et se compose de trois colonnes et d’une barre inférieure.")
    B.picture(shot("FTR-ALL"), max_w=17, max_h=7, caption="Capture réelle du site — pied de page complet")
    pg, url = "Toutes les pages (en bas)", "—"
    section("FTR-01", "Présentation de l’association", pg, url,
            [("Titre", "Yoga et Vie"), ("Texte actuel", [("p", "Association de yoga à Albertville, en Savoie. Des cours accessibles, dans un esprit simple et bienveillant."), ("p", "Site sans publicité ni traceur publicitaire.")])],
            pos="Colonne 1", title=True, text=True, move=False, remove=False, max_h=5, text_h=1.6,
            mp=dict(wp="Modèle de partie « Pied de page »", pattern="parts/footer.html", dyn="—", files=f"{THEME}/parts/footer.html", img="—", method="Éditeur du site > Parties de modèle > Pied de page."))
    section("FTR-02", "Liens « Le site »", pg, url,
            [("Titre", "LE SITE"), ("Liens actuels", [("li", "Le yoga"), ("li", "Les cours"), ("li", "L’association"), ("li", "Événements"), ("li", "Infos pratiques")])],
            pos="Colonne 2", title=True, text=False, max_h=5, move=False,
            extra_fields=[("liens", "Liens souhaités", 1.2, "Écrivez la liste des pages à afficher dans l’ordre")],
            mp=dict(wp="Modèle de partie « Pied de page » — menu « Pied de page »", pattern="parts/footer.html", dyn="Entité Navigation WP", files=f"{THEME}/parts/footer.html", img="—", method="Modifier le menu du pied de page. Suivre HDR-01 si le menu principal change."))
    section("FTR-03", "Nous joindre", pg, url,
            [("Titre", "NOUS JOINDRE"), ("Texte actuel", [("p", "Adresse postale à confirmer — 73200 Albertville"), ("p", "E-mail et téléphone à confirmer"), ("p", "Écrire via le formulaire de contact (lien vers la page Contact)")])],
            pos="Colonne 3", title=True, text=True, max_h=5, move=False, remove=False, text_h=1.8, hint_text="Reprend CON-03 (coordonnées) : écrivez-les une seule fois là-bas et indiquez ici « idem CON-03 ».",
            mp=dict(wp="Modèle de partie « Pied de page »", pattern="parts/footer.html", dyn="—", files=f"{THEME}/parts/footer.html", img="—", method="Reprendre les coordonnées validées en CON-03."))
    B.heading("FTR-04 — Barre du bas", 2)
    meta_line(pg, url, "Barre inférieure")
    B.picture(shot("FTR-04"), max_w=17, max_h=3.4, caption="Capture réelle du site — FTR-04")
    B.label_table([("Texte actuel", [("p", "© Yoga et Vie Albertville"), ("p", "Liens : Contact · Mentions légales · Politique de confidentialité"), ("p", "« Espace administration » : lien discret réservé aux administrateurs du site (page de connexion).")])])
    B.callout("Le lien « Espace administration » permet à l’association de se connecter pour modifier le site. Les visiteurs n’en ont pas besoin ; il est discret. **Nous recommandons de le conserver.**", fill=SAND, color=INK)
    B.choice_table("FTR-04", "choix", "Votre choix :", [("conserver", "Conserver cette barre"), ("modifier", "Modifier"), ("admin_retirer", "Retirer le lien « Espace administration »")])
    B.field_table("FTR-04", [("copyright", "Mention de droits souhaitée", 0.9, "Actuellement : « © Yoga et Vie Albertville »"), ("remarques", "Autres remarques", 1.2, None)])
    register("FTR-04", "Barre du bas (droits, liens légaux, espace administration)", pg, url, wp="Modèle de partie « Pied de page » + menu « Informations légales »", pattern="parts/footer.html", dyn="Lien admin : `inc/admin-link.php`",
             files=f"{THEME}/parts/footer.html ; {THEME}/inc/admin-link.php", img="—", method="Modifier la partie de modèle. Le lien d’administration est ajouté par `admin-link.php`.")
    chapter_end("FTR", "pied de page")


# ---------------------------------------------------------------------------
# O. PHOTOS ET DOCUMENTS
# ---------------------------------------------------------------------------

def chap_assets():
    chapter("O", "Photos et documents", "Vos photos et documents (PDF) nous parviennent **séparément** de ce cahier. Les numéros de référence permettent de savoir exactement où chaque fichier doit être placé.")
    B.heading("Comment nommer vos fichiers", 2)
    B.para("Commencez toujours le nom du fichier par **la référence de la section**, puis une courte description, sans espace ni accent :")
    B.label_table([("Photos", [("li", "**ACC-01-photo-accueil.jpg** — photo de la section principale de l’accueil"), ("li", "**ENS-02-photo-prenom-nom.jpg** — photo d’un·e enseignant·e (fiche ENS-02)"), ("li", "**EVE-03-photo-stage.jpg** — photo d’un événement")]),
                   ("Documents PDF", [("li", "**INF-07-bulletin-inscription.pdf** — bulletin d’inscription"), ("li", "**INF-07-reglement-interieur.pdf** — règlement intérieur")]),
                   ("Règles simples", [("li", "Pas d’espace, d’accent ni de majuscule dans la description : utilisez des tirets (-)."), ("li", "Plusieurs photos pour une même section : ajoutez un numéro (ACC-01-photo-accueil-2.jpg)."),
                                       ("li", "Format JPG pour les photos, PDF pour les documents. Qualité : la photo telle qu’elle sort de l’appareil convient, nous la redimensionnerons."),
                                       ("li", "Pour les portraits, préférez une photo **carrée** ou **verticale**, bien éclairée.")])], widths=(3.4, 13.6))
    B.heading("Droit de publier les photos", 2)
    B.callout(["Avant de nous envoyer une photo, merci de **confirmer que l’association a le droit de la publier** : vous en êtes l’auteur·e, ou vous avez l’accord du ou de la photographe, "
               "et **les personnes reconnaissables** (adhérents, enseignant·e·s, surtout les enfants) ont donné leur accord écrit.",
               "En cas de doute, n’envoyez pas la photo : nous utiliserons une illustration sobre en attendant."], fill=SAND, color=INK, title="Autorisation de publication")
    B.choice_table("PHO", "droits", "Confirmation", [("oui", "Je confirme que l’association a le droit de publier toutes les photos envoyées, et que les personnes visibles ont donné leur accord")], inline=True, widths=(3.4, 13.6))
    B.field_table("PHO", [("credits", "Crédits photos à afficher", 1.2, "ex. « Photos : Prénom Nom »")], widths=(3.4, 13.6))
    B.heading("Inventaire des fichiers fournis", 2)
    B.para("Les premières lignes correspondent aux images actuellement provisoires du site. Complétez la colonne « Nom du fichier » quand vous envoyez une photo, et ajoutez vos propres lignes si besoin.", size=9.5)
    pre = [("GEN-01", "GEN-01-logo.svg", "GEN-01 — Logo", "Logo officiel (uniquement si vous souhaitez le remplacer)"),
           ("ACC-01", "ACC-01-photo-accueil.jpg", "ACC-01 — Section principale", "Remplace l’illustration de montagnes (format portrait conseillé)"),
           ("ACC-06", "ACC-06-photo-association.jpg", "ACC-06 — L’association", "Remplace l’illustration en cercle"),
           ("YOG-02", "YOG-02-photo-yoga.jpg", "YOG-02 — Qu’est-ce que le yoga ?", "Remplace l’illustration du souffle"),
           ("ENS-01", "ENS-01-photo-prenom-nom.jpg", "ENS-01 — Enseignant·e 1", "Portrait"), ("ENS-02", "ENS-02-photo-prenom-nom.jpg", "ENS-02 — Enseignant·e 2", "Portrait"),
           ("ENS-03", "ENS-03-photo-prenom-nom.jpg", "ENS-03 — Enseignant·e 3", "Portrait"),
           ("EVE-01", "EVE-01-photo-assemblee.jpg", "EVE-01 — Assemblée générale", "Remplace l’illustration"), ("EVE-02", "EVE-02-photo-atelier.jpg", "EVE-02 — Atelier respiration", "Remplace l’illustration"),
           ("EVE-03", "EVE-03-photo-stage.jpg", "EVE-03 — Stage", "Remplace l’illustration"), ("ACT-01", "ACT-01-photo-actualite.jpg", "ACT-01 — Actualité de bienvenue", "Remplace l’illustration"),
           ("CRS-01", "CRS-01-photo-cours.jpg", "CRS-01 à CRS-05 — Cours", "Photo facultative de chaque cours (page du cours)"),
           ("INF-07", "INF-07-bulletin-inscription.pdf", "INF-07 — Documents PDF", "Document à télécharger (facultatif)")]
    t = B.doc.add_table(rows=1, cols=5)
    B.table_borders(t, SAGE)
    for c, txt in zip(t.rows[0].cells, ("Référence", "Nom du fichier (exemple / à confirmer)", "Section concernée", "Description", "Commentaires")):
        B.shade(c, SAGE_DARK); B.cell_margins(c, 60, 60, 80, 80)
        B._runs(c.paragraphs[0], txt, 8.5, "FFFFFF", True)
    B.no_split(t.rows[0], header=True)
    for ref, fn, sec, desc in pre:
        row = t.add_row(); B.no_split(row); B.min_height(row, 0.9)
        cells = row.cells
        for c in cells:
            B.cell_margins(c, 50, 50, 80, 80)
        B._runs(cells[0].paragraphs[0], ref, 8.5, FOREST, True)
        B.sdt_block(cells[1], f"PHO|{ref}|fichier", f"Nom du fichier {ref}", fn)
        B._runs(cells[2].paragraphs[0], fr(sec), 8.5)
        B._runs(cells[3].paragraphs[0], fr(desc), 8.5)
        B.sdt_block(cells[4], f"PHO|{ref}|commentaires", f"Commentaires {ref}", "")
    for n in range(1, 9):
        row = t.add_row(); B.no_split(row); B.min_height(row, 0.9)
        for j, c in enumerate(row.cells):
            B.cell_margins(c, 50, 50, 80, 80)
            B.sdt_block(c, f"PHO|libre{n}_{j}", f"Ligne libre {n}, colonne {j + 1}", "")
    B.set_widths(t, [1.8, 4.6, 3.6, 4.2, 2.8])
    B.spacer(4)
    register("PHO", "Inventaire des photos et documents", "Transversal", "—", wp="Médiathèque WP", pattern="—", dyn="—", files="—", img="Médiathèque WP : importer `REF-…` puis remplacer dans la section", method="Renommer en `REF-description.ext`, importer, puis insérer à l’emplacement de la section. Vérifier les droits (case PHO).")


# ---------------------------------------------------------------------------
# P. DEMANDES COMPLÉMENTAIRES
# ---------------------------------------------------------------------------

def chap_final():
    chapter("P", "Demandes complémentaires concernant l’ensemble du site",
            "Cette dernière partie vous permet de demander des changements qui n’étaient pas prévus dans le modèle actuel : nouvelle page, nouvelle fonctionnalité, souhaits de présentation, etc.")
    B.heading("Demandes complémentaires concernant l’ensemble du site", 2, toc=True)
    B.field_table("FIN", [("pages", "Nouvelles pages souhaitées", 3.0, "ex. galerie photos, liens utiles, boutique, page « Presse »…"),
                           ("fonctions", "Nouvelles fonctionnalités souhaitées", 3.0, "ex. inscription en ligne, lettre d’information, agenda, paiement en ligne, réseaux sociaux…"),
                           ("design", "Remarques sur l’apparence générale", 2.5, "couleurs, polices, ambiance, éléments à ajouter ou retirer…"),
                           ("contenus", "Contenus que vous souhaitez ajouter plus tard", 2.5, None),
                           ("autres", "Autres demandes", 3.5, None)])
    B.heading("Récapitulatif avant l’envoi", 3)
    B.choice_table("FIN", "verif", "Avant d’envoyer", [("sections", "J’ai coché un choix pour chaque section"), ("fiches", "J’ai rempli les fiches cours, enseignant·e·s et événements"),
                                                        ("legal", "J’ai fourni les informations légales (LEG, CNF)"), ("photos", "Mes photos et documents sont nommés avec les références"),
                                                        ("droits", "J’ai confirmé le droit de publier les photos")], inline=False)
    B.para("Merci ! Une fois ce document reçu, nous mettrons à jour le site en respectant chacune de vos réponses, puis nous vous proposerons une nouvelle version à relire avant toute mise en ligne.", before=8, align="center", color=FOREST)


# ---------------------------------------------------------------------------
# ASSEMBLAGE
# ---------------------------------------------------------------------------

def main():
    B.header_footer(LOGO, "Cahier de validation des contenus")
    cover()
    introduction()
    chap_general()
    chap_header()
    chap_home()
    chap_yoga()
    chap_courses()
    chap_course_pages()
    chap_assoc()
    chap_events()
    chap_event_pages()
    chap_infos()
    chap_contact()
    chap_legal()
    chap_privacy()
    chap_footer()
    chap_assets()
    chap_final()
    B.fill_toc(TOC_PAGES)
    os.makedirs(OUT, exist_ok=True)
    B.save(os.path.join(OUT, FILENAME))
    json.dump({"headings": [(l, t, b) for l, t, b in B.headings]}, open(os.path.join(OUT, "_headings.json"), "w"), ensure_ascii=False)
    json.dump(MAPPING, open(os.path.join(OUT, "_mapping.json"), "w"), ensure_ascii=False, indent=1)
    print("OK", len(B.headings), "titres,", len(MAPPING), "références")


main()
