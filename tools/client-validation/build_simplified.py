# -*- coding: utf-8 -*-
"""Génère l'ÉDITION SIMPLIFIÉE du cahier de validation (DOCX) + la table de correspondance associée.

Usage :
  python3 build_simplified.py <pages.json> <data.json> <dossier_captures> <dossier_sortie> [pages_toc.json]

Même source que build_docx.py (rendu réel du site local + export WordPress), mêmes références (ACC-01, CRS-03…),
mais une seule zone de réponse libre par section. Aucune donnée du site n'est modifiée.
"""
import json
import os
import re
import sys

from docx_lib import *  # noqa
from docx.shared import Pt, Cm

PAGES_JSON, DATA_JSON, SHOTS, OUT = sys.argv[1:5]
TOC_PAGES = json.load(open(sys.argv[5])) if len(sys.argv) > 5 and os.path.exists(sys.argv[5]) else {}
HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "logo-yoga-et-vie.png")
FILENAME = "Yoga-et-Vie-Albertville-Validation-Simplifiee.docx"

PAGES = json.load(open(PAGES_JSON))
DATA = {d["slug"]: d for d in json.load(open(DATA_JSON))}
ORIGINAL_MAPPING = json.load(open(os.path.join(os.path.dirname(PAGES_JSON), "out", "_mapping.json"))) \
    if os.path.exists(os.path.join(os.path.dirname(PAGES_JSON), "out", "_mapping.json")) else []

B = Builder()
B.doc.styles["Heading 1"].paragraph_format.page_break_before = False
B.doc.styles["Heading 1"].paragraph_format.space_before = Pt(6)
_sec = B.doc.sections[0]
_sec.top_margin, _sec.bottom_margin = Cm(1.9), Cm(1.6)

TRACE = []  # (ref, statut, où, balises)

HREF_NAMES = {
    "/les-cours/": "Les cours", "/contact/": "Contact", "/association/": "L’association", "/infos-pratiques/": "Infos pratiques",
    "/evenements/": "Événements & actualités", "/": "Accueil", "/le-yoga/": "Le yoga",
}

ALL4 = [("conserver", "À conserver"), ("modifier", "À modifier"), ("supprimer", "À supprimer"), ("deplacer", "À déplacer")]
NO_MOVE = [("conserver", "À conserver"), ("modifier", "À modifier"), ("supprimer", "À supprimer")]
NO_DEL = [("conserver", "À conserver"), ("modifier", "À modifier")]


def T(p, text, size=None, color=None, bold=None, italic=None):
    return B._runs(p, fr(text), size, color, bold, italic)


def shot(ref):
    return os.path.join(SHOTS, ref + ".jpg")


CROPS = os.path.join(OUT, "_crops")
CROPPED = []


def shot_crop(ref, ratio=0.42):
    """Capture réelle ; si la section est très haute, on garde le haut (texte plus lisible). Le texte complet est reproduit dans l'encadré."""
    from PIL import Image as _I
    src = shot(ref)
    with _I.open(src) as im:
        w, h = im.size
        if w < 1500 or h <= w * ratio:
            return src
        os.makedirs(CROPS, exist_ok=True)
        dst = os.path.join(CROPS, ref + ".jpg")
        im.crop((0, 0, w, int(w * ratio))).save(dst, quality=88)
    CROPPED.append(ref)
    return dst


# ---------------------------------------------------------------------------
# Texte réellement affiché (extrait du rendu du site)
# ---------------------------------------------------------------------------

def current(url, idxs, auto=False, band=False):
    secs = PAGES[url]["sections"]
    eyebrow = title = subtitle = None
    lines, buttons = [], []
    seen_auto = False
    prev_bq = None
    for i in idxs:
        for it in secs[i]["items"]:
            t = it["t"]
            if t == "li" and "\n" in it.get("text", "") and auto:
                seen_auto = True
                continue
            if seen_auto and t != "btn":
                continue
            if t == "btn":
                buttons.append((it["text"], it.get("href") or ""))
            elif t in ("img", "field", "label", "button", "div", "time"):
                continue
            elif t == "p" and "eyebrow" in it.get("cls", ""):
                eyebrow = it["text"]
            elif t == "h1" or (t == "h2" and title is None):
                if title is None:
                    title = it["text"]
                else:
                    lines.append(("h", it["text"]))
            elif t in ("h2", "h3", "summary"):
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
    out = []
    if eyebrow:
        out.append(("k", "Petit titre", eyebrow))
    if title:
        out.append(("k", "Titre", title))
    if subtitle:
        out.append(("k", "Sous-titre", subtitle))
    out.extend(lines)
    for lab, href in buttons:
        dest = HREF_NAMES.get(href)
        out.append(("k", "Bouton", f"« {lab} » → " + (f"page « {dest} »" if dest else (href or "lien"))))
    return out


# ---------------------------------------------------------------------------
# Briques de mise en page
# ---------------------------------------------------------------------------

def keep_together(table, last=False):
    rows = table.rows if not last else table.rows
    n = len(rows)
    for i, row in enumerate(rows):
        if i == n - 1 and not last:
            continue
        for p in row._tr.iter(qn("w:p")):
            ppr = p.find(qn("w:pPr"))
            if ppr is None:
                ppr = OxmlElement("w:pPr")
                p.insert(0, ppr)
            if ppr.find(qn("w:keepNext")) is None:
                kn = OxmlElement("w:keepNext")
                ps = ppr.find(qn("w:pStyle"))
                ppr.insert(1 if ps is not None else 0, kn)


def meta(text):
    B.para(text, size=8.5, color=TAUPE, after=3, keep_next=True)


def cur_box(lines, title="Texte actuellement affiché sur le site", size=8.7, bind=True):
    """Encadré unique : texte réel actuel (titres, paragraphes, listes, boutons)."""
    t = B.doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, BEIGE, 4, inside=False)
    c = t.rows[0].cells[0]
    B.shade(c, "FFFFFF")
    B.cell_margins(c, 70, 70, 140, 140)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    T(p, title, 8.5, SAGE_DARK, True)
    for ln in lines:
        q = c.add_paragraph()
        q.paragraph_format.space_after = Pt(1.5)
        kind = ln[0]
        if kind == "k":
            T(q, f"**{ln[1]} :** {ln[2]}", size)
        elif kind == "h":
            q.paragraph_format.space_before = Pt(3)
            T(q, ln[1], size, FOREST, True)
        elif kind == "li":
            q.paragraph_format.left_indent = Cm(0.4)
            q.paragraph_format.first_line_indent = Cm(-0.3)
            T(q, "• " + ln[1], size)
        elif kind == "note":
            T(q, ln[1], size - 0.5, TAUPE, None, True)
        else:
            T(q, ln[1], size)
    if len(lines) <= 14:
        B.no_split(t.rows[0])
    B.set_widths(t, [17.0])
    keep_together(t, last=bind)
    sp = B.spacer(3)
    if bind:
        sp.paragraph_format.keep_with_next = True
    return t


def answer_table(prefix, choices=ALL4, h=2.6, can=None, photo=False, free_label="Nouveau contenu souhaité / modifications",
                 free_hint=None, photo_label="Photo souhaitée / nom du fichier", extra=None, ref_hint=None):
    """Bloc de réponse : choix + une grande zone libre (+ photo)."""
    rows = []
    t = B.doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)
    # choix
    if choices:
        row = t.add_row()
        B.no_split(row)
        lc, vc = row.cells
        B.shade(lc, SAND)
        B.cell_margins(lc); B.cell_margins(vc)
        T(lc.paragraphs[0], "Votre choix", 9.5, FOREST, True)
        lc.paragraphs[0].paragraph_format.space_after = Pt(0)
        vp = vc.paragraphs[0]
        vp.paragraph_format.space_after = Pt(0)
        B.checkbox_line(vp, prefix, "choix", choices, size=9.5)
    # zone libre
    row = t.add_row()
    B.no_split(row)
    B.min_height(row, round(h * 0.72, 2))
    lc, vc = row.cells
    B.shade(lc, SAND)
    B.cell_margins(lc, 55, 55, 110, 110); B.cell_margins(vc, 55, 55, 110, 110)
    p = lc.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    T(p, free_label, 9.5, FOREST, True)
    hint = free_hint or can
    if hint:
        hp = lc.add_paragraph()
        hp.paragraph_format.space_after = Pt(0)
        T(hp, hint, 8, TAUPE, None, True)
    B.sdt_block(vc, f"{prefix}|contenu", free_label)
    if photo:
        row = t.add_row()
        B.no_split(row)
        B.min_height(row, 0.8)
        lc, vc = row.cells
        B.shade(lc, SAND)
        B.cell_margins(lc, 50, 50, 110, 110); B.cell_margins(vc, 50, 50, 110, 110)
        p = lc.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        T(p, photo_label, 9.5, FOREST, True)
        hp = lc.add_paragraph()
        hp.paragraph_format.space_after = Pt(0)
        T(hp, f"ex. {prefix.split('+')[0]}-photo-….jpg", 8, TAUPE, None, True)
        B.sdt_block(vc, f"{prefix}|photo", photo_label)
    if extra:
        for key, label, hh, hn in extra:
            row = t.add_row()
            B.no_split(row)
            B.min_height(row, round(hh * 0.88, 2))
            lc, vc = row.cells
            B.shade(lc, SAND)
            B.cell_margins(lc, 50, 50, 110, 110); B.cell_margins(vc, 50, 50, 110, 110)
            p = lc.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            T(p, label, 9.5, FOREST, True)
            if hn:
                hp = lc.add_paragraph()
                hp.paragraph_format.space_after = Pt(0)
                T(hp, hn, 8, TAUPE, None, True)
            B.sdt_block(vc, f"{prefix}|{key}", label)
    B.set_widths(t, [4.4, 12.6])
    keep_together(t)
    B.spacer(6)
    return t


def sec(refs, name, lines, *, shots=None, shot_w=16.0, shot_h=7.4, choices=ALL4, h=2.6, can=None, photo=False, place=None,
        note=None, free_label="Nouveau contenu souhaité / modifications", free_hint=None, extra=None, bind=False, where=None, newpage=False):
    """Section complète : titre, capture, texte actuel, choix, zone libre."""
    refs = [refs] if isinstance(refs, str) else refs
    prefix = "+".join(refs)
    head = " · ".join(refs) + " — " + name
    hp = B.heading(head, 2)
    if newpage:
        hp.paragraph_format.page_break_before = True
    if place:
        meta(place)
    if note:
        B.para(note, size=9, color=TAUPE, italic=True, after=3, keep_next=True)
    for s in (shots if shots is not None else [refs[0]]):
        if isinstance(s, tuple):
            B.picture(shot_crop(s[0]), max_w=s[1], max_h=s[2])
        else:
            B.picture(shot_crop(s), max_w=shot_w, max_h=shot_h)
    B.doc.paragraphs[-1].paragraph_format.keep_with_next = False
    cur_box(lines, bind=(len(lines) <= 14) if bind is False else bind)
    answer_table(prefix, choices, h, can, photo, free_label, free_hint, extra=extra)
    status = "retenue" if len(refs) == 1 else "regroupée"
    for r in refs:
        TRACE.append((r, status, head, f"{prefix}|choix|…, {prefix}|contenu" + (f", {prefix}|photo" if photo else "")))


def xref(ref, name, master, where_master, why=None):
    """Section reprise ailleurs : une ligne de renvoi, pas de nouvelle capture."""
    hp = B.heading(f"{ref} — {name}", 3)
    t = B.doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)
    row = t.rows[0]
    B.no_split(row)
    l, r = row.cells
    B.shade(l, SAND)
    B.cell_margins(l, 60, 60, 120, 120); B.cell_margins(r, 60, 60, 120, 120)
    p = l.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    T(p, f"Même contenu que **{master}** ({where_master}). Rien de plus à remplir ici : votre réponse pour {master} vaut aussi pour cet emplacement." + (f" {why}" if why else ""), 9)
    B.sdt_block(r, f"{ref}|contenu", f"{ref} contenu différent", "Écrivez ici (facultatif)")
    rp = r.add_paragraph()
    rp.paragraph_format.space_after = Pt(2)
    rp._p.append(B.checkbox_xml(f"{ref}|choix|different", "Contenu différent ici"))
    rr = rp.add_run(" Je souhaite un contenu différent ici :")
    rr.font.size = Pt(9)
    tc = r._tc
    tc.remove(rp._p)
    tc.insert(1 if tc.tcPr is not None else 0, rp._p)
    B.set_widths(t, [9.0, 8.0])
    keep_together(t)
    B.spacer(5)
    TRACE.append((ref, "renvoi", f"{ref} — {name} (renvoie à {master})", f"{ref}|choix|different, {ref}|contenu"))


def chapter(num, title, intro=None, newpage=False):
    hp = B.heading(f"{num}. {title}", 1)
    if newpage:
        hp.paragraph_format.page_break_before = True
    if intro:
        B.para(intro, after=5, keep_next=True)
    return hp


def chapter_end(code, label="cette page"):
    B.heading(f"Autres demandes pour {label}", 3)
    answer_table(f"FIN-{code}", choices=None, h=1.9, free_label="Ajouter, supprimer, réordonner, autres remarques",
                 free_hint="Nouvelles sections souhaitées, sections à retirer, ordre souhaité…")
    TRACE.append((f"FIN-{code}", "retenue", f"Autres demandes pour {label}", f"FIN-{code}|contenu"))


# ---------------------------------------------------------------------------
# Couverture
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
    B.para("", after=10)
    p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(LOGO, width=Cm(4.6))
    B.para("", after=4)
    for txt, size, col, aft in (("Yoga et Vie Albertville", 30, FOREST, 2), ("Nouveau site internet", 20, SAGE_DARK, 2),
                                ("Cahier de validation des contenus", 20, CLAY, 2), ("Édition simplifiée", 14, TAUPE, 12)):
        p = B.para(txt, align="center", size=size, color=col, after=aft)
        for r in p.runs:
            r.font.name = FONT_HEAD
    B.para("Document de travail à compléter par l’association avant la mise en ligne du nouveau site", align="center", size=12.5, color=TAUPE, after=16)
    B.callout(["**Vous n’avez pas besoin de remplir toutes les cases.**",
               "**Complétez uniquement les sections que vous souhaitez modifier.**"],
              fill=SAGE_LIGHT, title="L’essentiel en deux phrases", size=11)
    t2 = d.add_table(rows=0, cols=2)
    B.table_borders(t2, SAGE, 4)
    for lab in ("Association", "Document rempli par (nom et fonction)", "Date de retour du document", "Adresse e-mail pour nous joindre"):
        row = t2.add_row()
        B.no_split(row)
        B.min_height(row, 0.9)
        lc, vc = row.cells
        B.shade(lc, SAND)
        B.cell_margins(lc); B.cell_margins(vc)
        T(lc.paragraphs[0], lab, 9.5, FOREST, True)
        B.sdt_block(vc, "COUVERTURE|" + lab, lab)
    B.set_widths(t2, [6.2, 10.8])
    B.para("", after=8)
    B.para("Version simplifiée — décembre 2026", align="center", size=9, color=TAUPE)


# ---------------------------------------------------------------------------
# Introduction
# ---------------------------------------------------------------------------

def introduction():
    B.heading("Sommaire", 1, toc=False).paragraph_format.page_break_before = True
    B.toc_placeholder()
    B.heading("Avant de commencer", 1, toc=False)
    B.callout(["**Vous n’avez pas besoin de remplir toutes les cases.**",
               "**Complétez uniquement les sections que vous souhaitez modifier.**"], fill=SAGE_LIGHT, size=11)
    B.bullets([
        "Le site que vous voyez est une **version de démonstration** : tous les textes, images, dates et informations pratiques sont **provisoires**.",
        "Pour chaque section, vous voyez une **vraie image du site** et le **texte actuel**. Cochez ce que vous voulez : **à conserver, à modifier, à supprimer, à déplacer**.",
        "Dans la grande zone « Nouveau contenu souhaité », **écrivez librement** ce que vous voulez : nouveau texte, titre, bouton, lien… Pas besoin de tout détailler : indiquez seulement ce qui change.",
        "Vous pouvez **demander de nouvelles sections** et **supprimer** celles qui ne vous servent pas : une zone « Autres demandes » termine chaque chapitre.",
        "Les **photos et les documents PDF** s’envoient **séparément**, avec le numéro de référence de la section dans le nom du fichier (voir chapitre 10).",
        "Une section **laissée sans réponse n’est pas considérée comme validée** : les informations manquantes seront revues avec vous avant la mise en ligne. Rien n’est publié sans votre accord.",
    ], size=10)
    B.callout(["**Un champ à compléter, mais vous ne savez pas encore ?** Écrivez « à confirmer ».",
               "**Vous préférez écrire dans un autre document ?** C’est possible : indiquez simplement le numéro de la section (par exemple ACC-02) avant chaque texte.",
               "**Les cours, les enseignant·e·s et les événements** ont chacun leur fiche. Le planning de la semaine s’en déduit automatiquement : **ne le saisissez pas deux fois**."],
              fill=SAND, color=INK, title="Bon à savoir")
    B.heading("Comprendre les numéros de section", 2)
    B.para("Chaque section a un numéro, par exemple **ACC-02**. Il sert partout : ici, dans le nom de vos photos et dans nos échanges. "
           "Quand plusieurs sections se ressemblent ou se trouvent au même endroit, elles sont regroupées ou renvoient vers la première réponse.", after=3, keep_next=True)
    refs = [("GEN · HDR · FTR", "Logo, couleurs, menu, pied de page (chapitre 1)"), ("ACC", "Page Accueil (2)"), ("YOG", "Page Le yoga (3)"),
            ("COU · FIC · CRS", "Page Les cours, pages de cours, fiches cours (4)"), ("ASS · ENS", "Page L’association, fiches enseignant·e·s (5)"),
            ("EVT · EVE · ACT", "Événements & actualités, fiches (6)"), ("INF", "Infos pratiques (7)"), ("CON", "Contact (8)"),
            ("LEG · CNF", "Mentions légales, confidentialité (9)"), ("PHO", "Photos et documents (10)")]
    half = (len(refs) + 1) // 2
    t = B.doc.add_table(rows=half, cols=4)
    B.table_borders(t, BEIGE)
    for i, (a, b) in enumerate(refs):
        row, col = i % half, (i // half) * 2
        ca, cb = t.rows[row].cells[col], t.rows[row].cells[col + 1]
        for c in (ca, cb):
            B.cell_margins(c, 40, 40, 90, 90)
        B.shade(ca, SAGE_LIGHT)
        T(ca.paragraphs[0], a, 8.5, FOREST, True)
        T(cb.paragraphs[0], b, 8.5)
        ca.paragraphs[0].paragraph_format.space_after = Pt(0)
        cb.paragraphs[0].paragraph_format.space_after = Pt(0)
    B.set_widths(t, [2.6, 5.9, 2.6, 5.9])
    B.spacer(4)
    B.para("**Ce document ne couvre pas** les aspects techniques (hébergement, nom de domaine, sécurité, réglages internes), que nous traitons nous-mêmes. "
           "Les textes juridiques seront **finalisés séparément avant la mise en ligne** ; nous vous demandons seulement les informations qui concernent l’association (chapitre 9).", size=9.5)


# ---------------------------------------------------------------------------
# 1. Réglages généraux
# ---------------------------------------------------------------------------

def chap_general():
    chapter("1", "Réglages généraux", "Ce qui se retrouve sur **toutes les pages** : logo, nom, couleurs, menu et pied de page.")
    sec(["GEN-01", "GEN-02"], "Logo, nom de l’association et slogan", [
        ("k", "Logo", "le sceau rond officiel (« Fédération Française de Hatha Yoga »), à gauche de l’en-tête ; il sert aussi d’icône dans l’onglet du navigateur"),
        ("k", "Nom du site", "Yoga et Vie Albertville"), ("k", "Slogan", "Association de yoga à Albertville")],
        shots=[("GEN-02", 15, 3)], place="Toutes les pages (en haut)", can="Modifiable : nom exact, slogan (ou « aucun »), logo.", h=2.0, photo=True)
    # couleurs
    B.heading("GEN-03 — Couleurs et polices", 2)
    meta("Toutes les pages")
    pal = [("Crème", "FAF6EF", INK), ("Sable", "F2EBDF", INK), ("Beige", "E7DCCA", INK), ("Sauge clair", "E1E7DA", INK), ("Sauge", "7D9275", "FFFFFF"),
           ("Sauge foncé", "4A5E45", "FFFFFF"), ("Forêt", "33432F", "FFFFFF"), ("Argile", "A65A36", "FFFFFF"), ("Encre", "2C2B27", "FFFFFF")]
    t = B.doc.add_table(rows=1, cols=9)
    B.table_borders(t, "FFFFFF", 6)
    for c, (n, hx, col) in zip(t.rows[0].cells, pal):
        B.shade(c, hx)
        B.cell_margins(c, 120, 120, 40, 40)
        pp = c.paragraphs[0]
        pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.space_after = Pt(0)
        T(pp, n, 8, col, True)
        q = c.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER; q.paragraph_format.space_after = Pt(0)
        T(q, "#" + hx, 7, col)
    B.set_widths(t, [1.89] * 9)
    keep_together(t, last=True)
    B.spacer(3)
    cur_box([("k", "Polices", "titres en Lora (élégante, avec empattements) ; texte en Figtree (simple et lisible)"),
             ("k", "Ambiance", "couleurs inspirées de la nature : crème, vert sauge, argile")])
    answer_table("GEN-03", NO_DEL, 1.5, can="Décrivez les changements (ex. « un vert plus clair »).")
    TRACE.append(("GEN-03", "retenue", "GEN-03 — Couleurs et polices", "GEN-03|choix|…, GEN-03|contenu"))
    # menu
    sec(["HDR-01", "HDR-02"], "Menu de navigation (ordinateur et téléphone)", [
        ("h", "Éléments du menu, dans l’ordre actuel"),
        ("li", "Accueil (affiché seulement dans le menu du téléphone : sur ordinateur, le logo ramène déjà à l’accueil)"), ("li", "Le yoga"), ("li", "Les cours"),
        ("li", "L’association"), ("li", "Événements (la page s’appelle « Événements & actualités »)"), ("li", "Infos pratiques"), ("li", "Contact (affiché comme un bouton)"),
        ("note", "Sur téléphone, le menu se replie derrière une icône et reprend exactement les mêmes éléments (HDR-02).")],
        shots=[("HDR-01", 17, 2.6)], place="Toutes les pages (en haut)", can="Modifiable : intitulés, ordre, éléments à ajouter ou à masquer.", h=2.2, choices=NO_DEL)
    mob = [("MOB-01", "Accueil"), ("MOB-02", "Menu ouvert"), ("MOB-03", "Planning")]
    t = B.doc.add_table(rows=1, cols=3)
    for c, (ref, cap) in zip(t.rows[0].cells, mob):
        B.cell_margins(c, 30, 30, 60, 60)
        pp = c.paragraphs[0]; pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pp.paragraph_format.keep_with_next = True
        pp.add_run().add_picture(os.path.join(SHOTS, ref + ".jpg"), height=Cm(6.2))
        q = c.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        T(q, f"Aperçu sur téléphone — {cap}", 8, TAUPE, None, True)
    B.set_widths(t, [5.66, 5.66, 5.68])
    B.no_split(t.rows[0])
    B.spacer(4)
    # pied de page
    sec(["FTR-01", "FTR-02", "FTR-03", "FTR-04"], "Pied de page (en bas de toutes les pages)", [
        ("h", "Colonne 1 — Yoga et Vie"), ("p", "Association de yoga à Albertville, en Savoie. Des cours accessibles, dans un esprit simple et bienveillant. Site sans publicité ni traceur publicitaire."),
        ("h", "Colonne 2 — Le site"), ("p", "Liens : Le yoga · Les cours · L’association · Événements · Infos pratiques"),
        ("h", "Colonne 3 — Nous joindre"), ("p", "Adresse postale à confirmer — 73200 Albertville / E-mail et téléphone à confirmer / lien vers la page Contact"),
        ("h", "Barre du bas"), ("p", "© Yoga et Vie Albertville · Contact · Mentions légales · Politique de confidentialité · « Espace administration » (lien discret réservé aux administrateurs du site ; nous conseillons de le conserver)")],
        shots=[("FTR-ALL", 17, 5.5)], place="Toutes les pages (en bas)", can="Modifiable : texte de présentation, liens, coordonnées (à reprendre de CON-03), mention de droits.", h=2.2, bind=False)
    # bandeau envie d'essayer (maître)
    lines = current("", [7])
    sec("GEN-04", "Bandeau « Envie d’essayer ? » (repris sur plusieurs pages)", lines, shots=[("GEN-04", 17, 5)],
        place="Se retrouve sur : Accueil (ACC-08), Le yoga (YOG-06), Les cours (COU-04), L’association (ASS-06), Infos pratiques (INF-05) et chaque page de cours (FIC-03). "
              "Une seule réponse ici suffit pour tous ces emplacements.",
        can="Modifiable : titre, texte, 2 boutons (texte et page de destination).", h=2.2, choices=ALL4)
    # gérés par nous
    B.heading("GEN-05 · GEN-06 · GEN-07 — Éléments que nous gérons pour vous", 3)
    B.para("Sans validation de votre part : la page « adresse introuvable » (GEN-05), le bandeau « Site en préparation » visible sur la démonstration, qui sera **retiré à la mise en ligne** (GEN-06), "
           "et les courtes descriptions affichées dans les moteurs de recherche, tirées des sous-titres de vos pages (GEN-07). Dites-le-nous si vous souhaitez en changer les textes :", size=9.5, keep_next=True)
    answer_table("GEN-05+GEN-06+GEN-07", None, 1.2, free_label="Remarques éventuelles", free_hint="Facultatif")
    for r in ("GEN-05", "GEN-06", "GEN-07"):
        TRACE.append((r, "traitée en interne", "GEN-05 · GEN-06 · GEN-07 — Éléments que nous gérons pour vous", "GEN-05+GEN-06+GEN-07|contenu"))
    chapter_end("GEN", "les réglages généraux")


# ---------------------------------------------------------------------------
# 2. Accueil
# ---------------------------------------------------------------------------

def chap_home():
    chapter("2", "Accueil", "La page d’accueil est la première page vue par les visiteurs. Elle comporte huit sections.")
    U = ""
    sec("ACC-01", "Section principale (bandeau d’accueil)", current(U, [0]) + [("k", "Image", "illustration de montagnes dans une arche (dessin provisoire)"),
                                                                              ("k", "Sous les boutons", "Saison 2026–2027 · Horaires et inscriptions à confirmer")],
        shot_h=8.5, place="Accueil · section 1 sur 8", choices=NO_MOVE, h=2.8, photo=True,
        can="Modifiable : petit titre, titre, texte, 2 boutons (texte et destination), phrase sous les boutons, image.")
    sec("ACC-02", "Présentation de l’association", current(U, [1]), shot_h=6, place="Accueil · section 2 sur 8", h=2.8, can="Modifiable : titre, textes, lien « En savoir plus ».")
    sec("ACC-03", "Types de cours (quatre cartes)", current(U, [2]), shot_h=8, place="Accueil · section 3 sur 8", h=3.0,
        can="Pour chaque carte : titre et texte. Vous pouvez en ajouter ou en retirer. Ces cartes sont indépendantes des fiches cours.")
    sec("ACC-04", "Bienfaits de la pratique (cinq blocs)", current(U, [3]), shot_h=7, place="Accueil · section 4 sur 8 — identique à YOG-03 (page Le yoga)", h=3.0,
        can="Pour chaque bloc : titre et texte. Votre réponse vaut aussi pour YOG-03.")
    lines = current(U, [4], auto=True) + [("note", "Les lignes du planning (jour, horaire, cours, niveau, lieu) se remplissent toutes seules à partir des fiches cours (chapitre 4). Aujourd’hui : 5 cours, tous avec « Jour et horaire à confirmer » et « Lieu à confirmer ».")]
    sec("ACC-05", "Planning de la semaine", lines, shot_h=8, place="Accueil · section 5 sur 8 — identique à COU-02 (page Les cours)", h=2.0,
        can="Modifiable : titre, texte d’introduction, boutons. Les horaires, eux, se règlent dans les fiches cours (CRS).")
    sec("ACC-06", "L’association (aperçu)", current(U, [5]) + [("k", "Image", "illustration en cercle (dessin provisoire)")], shot_h=6.5, place="Accueil · section 6 sur 8", h=2.8, photo=True,
        can="Modifiable : titre, texte, liste, bouton, image.")
    lines = current(U, [6], auto=True) + [("note", "Les trois derniers événements s’affichent automatiquement (image, titre, date, résumé) à partir des fiches d’événements (chapitre 6). Sans événement : « Aucun événement annoncé pour le moment. Revenez bientôt ! »")]
    sec("ACC-07", "Événements à venir (aperçu)", lines, shot_h=8, place="Accueil · section 7 sur 8", h=1.8, can="Modifiable : titre, texte d’introduction, message affiché s’il n’y a aucun événement.")
    xref("ACC-08", "Bandeau « Envie d’essayer ? »", "GEN-04", "chapitre 1")
    chapter_end("ACC", "l’accueil")


# ---------------------------------------------------------------------------
# 3. Le yoga
# ---------------------------------------------------------------------------

def chap_yoga():
    chapter("3", "Le yoga", "Cette page présente le yoga et répond aux questions des débutants.")
    U = "le-yoga/"
    sec("YOG-01", "Titre de la page", current(U, [0], band=True), shot_h=3, shot_w=12, place="Le yoga · section 1 sur 6", choices=NO_DEL, h=1.4, can="Modifiable : titre et sous-titre.")
    sec("YOG-02", "Qu’est-ce que le yoga ?", current(U, [1]) + [("k", "Image", "illustration du souffle (dessin provisoire)")], shot_h=6, place="Le yoga · section 2 sur 6", h=2.8, photo=True,
        can="Modifiable : titre, textes, image.")
    xref("YOG-03", "Bienfaits de la pratique", "ACC-04", "chapitre 2")
    sec("YOG-04", "Citation", current(U, [3]), shot_h=4, place="Le yoga · section 4 sur 6", h=1.6, can="Modifiable : citation et son auteur ou sa source.")
    faq = []
    for it in PAGES[U]["sections"][4]["items"]:
        if it["t"] == "summary":
            faq.append([it["text"], ""])
        elif it["t"] == "p" and faq and not faq[-1][1] and not it.get("cls", "").startswith("is-style-eyebrow") and it["text"] != "VOS QUESTIONS":
            faq[-1][1] = it["text"]
    lines = []
    for q, a in faq:
        lines += [("h", q), ("p", a)]
    sec("YOG-05", "Questions fréquentes", lines, shot_h=8, place="Le yoga · section 5 sur 6 — la même liste figure sur Infos pratiques (INF-04)", h=3.2, bind=False,
        can="Modifiable : questions et réponses, nouvelles questions. Les passages « à confirmer » attendent une information de l’association.")
    xref("YOG-06", "Bandeau « Envie d’essayer ? »", "GEN-04", "chapitre 1")
    chapter_end("YOG", "la page Le yoga")


# ---------------------------------------------------------------------------
# 4. Les cours (page + pages de cours + fiches)
# ---------------------------------------------------------------------------

DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


def course_sheet(ref, slug=None, newpage=False, also=None):
    d = DATA.get(slug) if slug else None
    title = d["title"] if d else "Nouveau cours"
    head = f"{ref} — Fiche cours : {title}" if d else (f"{ref} · {also} — Fiche cours vierge (à utiliser pour chaque nouveau cours)" if also else f"{ref} — Fiche cours vierge")
    hp = B.heading(head, 2)
    if newpage:
        hp.paragraph_format.page_break_before = True
    if d:
        meta(f"Page du cours : /cours/{d['slug']}/ · alimente aussi une ligne du planning et une carte « Choisir son cours »")
        lines = [("k", "Description courte", d["excerpt"] or "—"), ("k", "Niveau / public", d["meta"].get("yev_level", "") or "non renseigné")]
        lines.append(("p", " ".join(("**" + txt + " :**") if kind == "h2" else txt for kind, txt in d["blocks"])))
        lines.append(("note", "Jour, heure de début et de fin, lieu, enseignant·e, information pratique et photo : non renseignés pour l’instant (le site affiche « à confirmer »)."))
        cur_box(lines, "Ce qui est enregistré actuellement", size=8.5, bind=False)
    else:
        B.para("Pour un cours qui a lieu **deux fois par semaine**, remplissez **une fiche par créneau** (par exemple une pour le lundi, une autre pour le jeudi). "
               "Plusieurs cours à ajouter ? Copiez cette fiche (sélection, copier-coller) ou décrivez-les dans « Autres demandes » en fin de chapitre.", size=9, keep_next=True)
    t = B.doc.add_table(rows=0, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)

    def line(items, h=0.8):
        row = t.add_row()
        B.no_split(row)
        B.min_height(row, round(h * 0.88, 2))
        cells = row.cells
        if len(items) == 1:
            cells[1].merge(cells[3])
        for i, (key, label, hint) in enumerate(items):
            lc, vc = (cells[0], cells[1]) if len(items) == 1 else (cells[i * 2], cells[i * 2 + 1])
            B.shade(lc, SAND)
            B.cell_margins(lc, 50, 50, 100, 80); B.cell_margins(vc, 50, 50, 100, 100)
            p = lc.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            T(p, label, 9, FOREST, True)
            if hint:
                q = lc.add_paragraph(); q.paragraph_format.space_after = Pt(0)
                T(q, hint, 7.5, TAUPE, None, True)
            B.sdt_block(vc, f"{ref}|{key}", label, "…")
    if d:
        row = t.add_row()
        B.no_split(row)
        a = row.cells[0].merge(row.cells[3])
        B.shade(a, "FFFFFF")
        B.cell_margins(a, 50, 50, 100, 100)
        pp = a.paragraphs[0]; pp.paragraph_format.space_after = Pt(0)
        pp._p.append(B.checkbox_xml(f"{ref}|choix|conserver", "À conserver"))
        r = pp.add_run(" À conserver      "); r.font.size = Pt(9.5)
        pp._p.append(B.checkbox_xml(f"{ref}|choix|modifier", "À modifier"))
        r = pp.add_run(" À modifier (complétez ci-dessous)      "); r.font.size = Pt(9.5)
        pp._p.append(B.checkbox_xml(f"{ref}|choix|supprimer", "À supprimer"))
        r = pp.add_run(" Ce cours n’existe plus"); r.font.size = Pt(9.5)
    line([("nom", "Nom du cours", None)])
    line([("court", "Description courte", "1 à 2 phrases (carte et sous-titre)")], 1.3)
    line([("complet", "Description complète", "texte de la page du cours")], 2.4)
    line([("niveau", "Niveau / public", "ex. tous niveaux"), ("jour", "Jour", "ex. mardi")])
    line([("debut", "Heure de début", "ex. 18h30"), ("fin", "Heure de fin", "ex. 19h45")])
    line([("lieu", "Lieu", None), ("enseignant", "Enseignant·e", None)])
    line([("photo", "Photo (nom du fichier)", f"ex. {ref}-photo.jpg"), ("info", "Information complémentaire", "ex. tapis fournis")])
    B.set_widths(t, [3.0, 5.4, 3.0, 5.6])
    keep_together(t)
    B.spacer(6)
    TRACE.append((ref, "retenue" if not also else "regroupée", head, f"{ref}|choix|…, {ref}|nom, court, complet, niveau, jour, debut, fin, lieu, enseignant, photo, info"))
    if also:
        TRACE.append((also, "regroupée", head, f"{ref}|nom … (fiche vierge unique : une copie par cours supplémentaire)"))


def chap_courses():
    chapter("4", "Les cours", "Cette page présente le planning de la semaine et une carte par cours ; chaque cours a ensuite sa propre page. "
            "Planning et cartes sont **générés automatiquement** à partir des fiches cours placées à la fin du chapitre.")
    U = "les-cours/"
    sec("COU-01", "Titre de la page", current(U, [0], band=True), shot_h=3, shot_w=12, place="Les cours · section 1 sur 4", choices=NO_DEL, h=1.4, can="Modifiable : titre et sous-titre.")
    xref("COU-02", "Planning de la semaine", "ACC-05", "chapitre 2", why="Le tableau se remplit tout seul à partir des fiches cours.")
    lines = current(U, [2], auto=True) + [("note", "Une carte par cours (jour et horaire, nom, description courte, niveau, lieu), générée automatiquement ; chaque carte mène à la page du cours.")]
    sec("COU-03", "Choisir son cours (cartes)", lines, shot_h=8, place="Les cours · section 3 sur 4", h=1.8, can="Modifiable : titre et texte d’introduction. Les cartes viennent des fiches cours.")
    xref("COU-04", "Bandeau « Envie d’essayer ? »", "GEN-04", "chapitre 1")
    # pages de cours
    sec(["FIC-01", "FIC-02"], "Page d’un cours (présentation commune aux 5 cours)", [
        ("h", "En-tête (FIC-01)"), ("p", "Lien « ← Tous les cours » · pastille avec le jour et l’horaire · nom du cours · description courte — tout vient de la fiche du cours."),
        ("h", "Texte et informations pratiques (FIC-02)"),
        ("li", "Colonne de gauche : description complète du cours (« Déroulement d’une séance », « Pour qui ? »)."),
        ("li", "Colonne de droite, encadré « Informations pratiques » : jour, horaire, niveau / public, enseignant·e, lieu, information complémentaire."),
        ("li", "Phrase fixe : « Tarifs et modalités d’inscription : voir les infos pratiques. » · bouton « Nous contacter »."),
        ("li", "Photo du cours : s’affiche si une photo est fournie dans la fiche (aucune pour l’instant)."),
        ("note", "Les 5 pages de cours ont exactement la même présentation ; seuls les contenus des fiches changent. Le bandeau « Envie d’essayer ? » (FIC-03) renvoie à GEN-04.")],
        shots=[("FIC-01", 16.5, 3.2), ("FIC-02", 16.5, 7)], place="Pages de cours (exemple : « Yoga pour tous »)", choices=NO_DEL, h=1.8,
        can="Modifiable : phrase sur les tarifs, texte du bouton. Tout le reste vient des fiches.", bind=False)
    xref("FIC-03", "Bandeau « Envie d’essayer ? »", "GEN-04", "chapitre 1")
    B.heading("Fiches cours à remplir", 2, toc=False)
    B.para("Une fiche par cours existant, puis deux fiches vierges. **Un créneau = une fiche.** Le planning est classé par jour puis par heure : "
           "**ne saisissez les horaires qu’ici, jamais deux fois.** Les informations manquantes sont marquées « non renseigné » : c’est pourquoi le site affiche « à confirmer ». "
           "Tarifs et inscription : une seule réponse, en INF-02.", size=9.5, keep_next=True)
    for n, slug in enumerate(["yoga-pour-tous", "yoga-doux", "yoga-debutants", "respiration-relaxation", "yoga-pratique-reguliere"], 1):
        course_sheet(f"CRS-0{n}", slug)
    course_sheet("CRS-06", also="CRS-07")
    chapter_end("COU", "les cours")


# ---------------------------------------------------------------------------
# 5. L'association
# ---------------------------------------------------------------------------

def teacher_sheet(n):
    ref = f"ENS-0{n}"
    head = f"{ref} — Fiche enseignant·e " + (f"n° {n}" if n < 4 else "(supplémentaire, vierge)")
    B.heading(head, 2)
    t = B.doc.add_table(rows=0, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)
    if n < 4:
        row = t.add_row(); B.no_split(row)
        a = row.cells[0].merge(row.cells[3])
        B.shade(a, "FFFFFF"); B.cell_margins(a, 50, 50, 100, 100)
        pp = a.paragraphs[0]; pp.paragraph_format.space_after = Pt(0)
        T(pp, "**Affiché actuellement :** « Prénom Nom » — « Présentation à venir… » — « Cours : à confirmer » — silhouette « Portrait à venir ».   ", 8.5)
        for key, lab in (("conserver", "Garder"), ("modifier", "Remplir ci-dessous"), ("supprimer", "Supprimer")):
            pp._p.append(B.checkbox_xml(f"{ref}|choix|{key}", lab))
            r = pp.add_run(f" {lab}   "); r.font.size = Pt(9)

    def line(items, h=0.8):
        row = t.add_row(); B.no_split(row); B.min_height(row, round(h * 0.88, 2))
        cells = row.cells
        if len(items) == 1:
            cells[1].merge(cells[3])
        for i, (key, label, hint) in enumerate(items):
            lc, vc = (cells[0], cells[1]) if len(items) == 1 else (cells[i * 2], cells[i * 2 + 1])
            B.shade(lc, SAND)
            B.cell_margins(lc, 50, 50, 100, 80); B.cell_margins(vc, 50, 50, 100, 100)
            p = lc.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            T(p, label, 9, FOREST, True)
            if hint:
                q = lc.add_paragraph(); q.paragraph_format.space_after = Pt(0)
                T(q, hint, 7.5, TAUPE, None, True)
            B.sdt_block(vc, f"{ref}|{key}", label, "…")
    line([("nom", "Prénom et nom", None), ("cours", "Cours assurés", "voir CRS")])
    line([("presentation", "Présentation", "parcours, formation, approche du yoga")], 2.0)
    line([("photo", "Photo (nom du fichier)", f"ex. {ref}-photo.jpg"), ("info", "Information complémentaire", None)])
    B.set_widths(t, [3.0, 5.4, 3.0, 5.6])
    keep_together(t)
    B.spacer(5)
    TRACE.append((ref, "retenue", head, f"{ref}|choix|…, {ref}|nom, cours, presentation, photo, info"))


def chap_assoc():
    chapter("5", "L’association", "Cette page présente l’histoire, les valeurs, l’équipe et les modalités d’adhésion.")
    U = "association/"
    sec("ASS-01", "Titre de la page", current(U, [0], band=True), shot_h=3, shot_w=12, place="L’association · section 1 sur 6", choices=NO_DEL, h=1.4, can="Modifiable : titre et sous-titre.")
    sec("ASS-02", "Notre histoire", current(U, [1]), shot_h=6, place="L’association · section 2 sur 6", h=3.2,
        can="Les phrases « à compléter / à confirmer » attendent vos informations : date de création, personnes à l’origine, fédération, composition du bureau.")
    sec("ASS-03", "Nos valeurs (trois blocs)", current(U, [2]), shot_h=5.5, place="L’association · section 3 sur 6", h=2.6, can="Pour chaque bloc : titre et texte.")
    lines = [("k", "Petit titre", "L’ÉQUIPE"), ("k", "Titre", "Les enseignant·e·s")] + current(U, [3])[2:3] + [
        ("h", "Trois emplacements identiques"), ("p", "« Prénom Nom » — « Présentation à venir : parcours, formation, approche du yoga, ce qu’elle ou il aime transmettre. » — « Cours : à confirmer »"),
        ("note", "Image : trois silhouettes « Portrait à venir » (illustration provisoire). La présentation de chaque personne s’écrit dans les fiches ENS à la fin du chapitre.")]
    sec("ASS-04", "Les enseignant·e·s (trois emplacements)", lines, shot_h=8, place="L’association · section 4 sur 6", h=1.8,
        can="Modifiable ici : titre et texte d’introduction. Les présentations se rédigent dans les fiches ENS.", bind=True)
    sec("ASS-05", "Rejoindre l’association (adhésion)", current(U, [4]), shot_h=6, place="L’association · section 5 sur 6", h=2.6,
        can="Le montant et les modalités se donnent une seule fois en INF-02 / INF-06 ; ici, reprenez-les ou renvoyez vers « Infos pratiques ».")
    xref("ASS-06", "Bandeau « Envie d’essayer ? »", "GEN-04", "chapitre 1")
    B.heading("Fiches enseignant·e·s", 2, toc=False)
    B.para("Aucun nom ni aucune qualification n’a été inventé : tout est à compléter par l’association. "
           "Il est prudent d’obtenir l’accord de chaque personne avant de publier son nom, sa photo et son parcours.", size=9.5, keep_next=True)
    for n in range(1, 5):
        teacher_sheet(n)
    chapter_end("ASS", "la page L’association")


# ---------------------------------------------------------------------------
# 6. Événements et actualités
# ---------------------------------------------------------------------------

def event_sheet(ref, slug=None, kind="evenement"):
    d = DATA.get(slug) if slug else None
    if d:
        head = f"{ref} — Fiche : {d['title']}"
    else:
        head = f"{ref} — Fiche vierge : nouvel " + ("événement" if kind == "evenement" else "article d’actualité")
    B.heading(head, 2)
    if d:
        lines = [("k", "Type", "Événement" if kind == "evenement" else "Actualité"), ("k", "Résumé court", d["excerpt"] or "—")]
        if kind == "evenement":
            lines.append(("k", "Date, horaire, lieu, bouton d’inscription", "non renseignés (« Date à confirmer », « Lieu à confirmer » ; pas de bouton)"))
        lines.append(("p", " ".join(("**" + tx + " :**") if k == "h2" else ("• " + tx if k == "li" else tx) for k, tx in d["blocks"])))
        lines.append(("note", "Image : illustration provisoire (dessin)."))
        cur_box(lines, "Ce qui est enregistré actuellement", size=8.5, bind=False)
    t = B.doc.add_table(rows=0, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)
    if d:
        row = t.add_row(); B.no_split(row)
        a = row.cells[0].merge(row.cells[3])
        B.shade(a, "FFFFFF"); B.cell_margins(a, 50, 50, 100, 100)
        pp = a.paragraphs[0]; pp.paragraph_format.space_after = Pt(0)
        for key, lab in (("conserver", "À conserver"), ("modifier", "À modifier (complétez ci-dessous)"), ("supprimer", "À supprimer")):
            pp._p.append(B.checkbox_xml(f"{ref}|choix|{key}", lab))
            r = pp.add_run(f" {lab}      "); r.font.size = Pt(9.5)

    def line(items, h=0.8):
        row = t.add_row(); B.no_split(row); B.min_height(row, round(h * 0.88, 2))
        cells = row.cells
        if len(items) == 1:
            cells[1].merge(cells[3])
        for i, (key, label, hint) in enumerate(items):
            lc, vc = (cells[0], cells[1]) if len(items) == 1 else (cells[i * 2], cells[i * 2 + 1])
            B.shade(lc, SAND)
            B.cell_margins(lc, 50, 50, 100, 80); B.cell_margins(vc, 50, 50, 100, 100)
            p = lc.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            T(p, label, 9, FOREST, True)
            if hint:
                q = lc.add_paragraph(); q.paragraph_format.space_after = Pt(0)
                T(q, hint, 7.5, TAUPE, None, True)
            B.sdt_block(vc, f"{ref}|{key}", label, "…")
    line([("titre", "Titre", None)])
    line([("court", "Résumé court", "1 à 2 phrases (carte)")], 1.2)
    if kind == "evenement":
        line([("date", "Date", "jour/mois/année"), ("horaire", "Horaire", "ex. 14h – 17h")])
        line([("lieu", "Lieu", None), ("bouton", "Bouton d’inscription", "texte et lien (facultatif)")])
    line([("texte", "Texte complet", "programme, tarif, places, inscription…")], 2.4)
    line([("photo", "Photo (nom du fichier)", f"ex. {ref}-photo.jpg"), ("info", "Information complémentaire", None)])
    B.set_widths(t, [3.0, 5.4, 3.0, 5.6])
    keep_together(t)
    B.spacer(6)
    TRACE.append((ref, "retenue", head, f"{ref}|choix|…, {ref}|titre, court, date, horaire, lieu, bouton, texte, photo, info"))


def chap_events():
    chapter("6", "Événements & actualités", "Cette page liste automatiquement les événements (stages, ateliers, assemblée…) et les actualités. Chacun a sa propre page.")
    U = "evenements/"
    sec("EVT-01", "Titre de la page", current(U, [0], band=True), shot_h=3, shot_w=12, place="Événements & actualités · section 1 sur 2", choices=NO_DEL, h=1.4, can="Modifiable : titre et sous-titre.")
    sec("EVT-02", "Liste des événements et actualités", [
        ("h", "Cartes affichées actuellement"), ("li", "Assemblée générale de l’association (événement)"), ("li", "Atelier découverte de la respiration (événement)"),
        ("li", "Stage : respirer, s’ancrer (événement)"), ("li", "Bienvenue sur le nouveau site de Yoga et Vie (actualité)"),
        ("note", "Chaque carte affiche : image, catégorie, titre, date (« Date à confirmer » tant qu’aucune date n’est saisie), résumé court. Du plus récent au plus ancien. "
                 "La liste se remplit toute seule à partir des fiches ci-dessous ; des pages par catégorie (/category/evenements/, /category/actualites/) reprennent la même présentation.")],
        shot_h=8, place="Événements & actualités · section 2 sur 2", choices=NO_DEL, h=1.6, can="Autre présentation souhaitée ? (ex. séparer événements et actualités, n’afficher que les événements à venir)")
    sec(["EVT-03", "EVT-04"], "Page d’un événement et page d’une actualité", [
        ("h", "Page d’un événement (EVT-03)"),
        ("p", "Lien « ← Tous les événements et actualités » · titre · date de publication · encadré « L’événement en bref » (quand, où, horaire, bouton d’inscription s’ils sont renseignés) · image · texte (présentation, « Au programme », « Informations pratiques ») · liens vers l’événement précédent et suivant."),
        ("h", "Page d’une actualité (EVT-04)"),
        ("p", "Même présentation, sans l’encadré « L’événement en bref » (une actualité n’a ni date ni lieu).")],
        shots=[("EVT-03", 8.2, 9.5), ("EVT-04", 8.2, 9.5)], place="Pages d’événements et d’actualités (exemples : « Stage : respirer, s’ancrer » et « Bienvenue sur le nouveau site »)",
        choices=NO_DEL, h=1.5, can="Modifiable : présentation (rarement utile). Le contenu vient des fiches ci-dessous.", bind=False)
    B.heading("Fiches à remplir", 2, toc=False)
    B.para("Une fiche par événement ou actualité existant, puis des fiches vierges. Pour en ajouter ou en retirer, utilisez les cases de chaque fiche.", size=9.5, keep_next=True)
    event_sheet("EVE-01", "assemblee-generale")
    event_sheet("EVE-02", "atelier-decouverte-respiration")
    event_sheet("EVE-03", "stage-respirer-sancrer")
    event_sheet("ACT-01", "bienvenue-nouveau-site", kind="actualite")
    event_sheet("EVE-04", None)
    event_sheet("ACT-02", None, kind="actualite")
    chapter_end("EVT", "événements et actualités")


# ---------------------------------------------------------------------------
# 7. Infos pratiques
# ---------------------------------------------------------------------------

def chap_infos():
    chapter("7", "Infos pratiques", "Ce que les visiteurs veulent savoir avant de venir. **C’est ici que vous validez une seule fois** les tarifs, l’adhésion, l’inscription, les lieux et la saison ; les autres pages y renvoient.")
    U = "infos-pratiques/"
    sec("INF-01", "Titre de la page", current(U, [0], band=True), shot_h=3, shot_w=12, place="Infos pratiques · section 1 sur 5", choices=NO_DEL, h=1.4, can="Modifiable : titre et sous-titre.")
    sec("INF-02", "Bon à savoir (cinq blocs)", current(U, [1]), shot_h=8, place="Infos pratiques · section 2 sur 5", h=4.2, bind=False,
        can="Cinq blocs : Où pratiquer ? · Tarifs · Inscription · À apporter · Saison et vacances. Écrivez, bloc par bloc, ce que vous voulez afficher (montants, démarches, matériel, dates de reprise et de vacances).")
    sec("INF-03", "Lieux de pratique (deux cartes)", current(U, [2]), shot_h=6.5, place="Infos pratiques · section 3 sur 5 — repris sur la page Contact (CON-04)", h=3.0,
        can="Pour chaque lieu : nom de la salle, adresse complète, accès et stationnement. Un lieu à ajouter ? Écrivez-le ici.")
    xref("INF-04", "Questions fréquentes", "YOG-05", "chapitre 3")
    xref("INF-05", "Bandeau « Envie d’essayer ? »", "GEN-04", "chapitre 1")
    B.heading("INF-06 — Tarifs et adhésion", 2)
    meta("Infos pratiques · informations à fournir (alimente INF-02, ASS-05 et les fiches cours)")
    B.para("Un récapitulatif unique évite de vous poser plusieurs fois la même question. Ne le remplissez que s’il est plus simple pour vous que de passer par INF-02.", size=9, keep_next=True)
    answer_table("INF-06", None, 3.2, free_label="Tarifs et adhésion 2026–2027",
                 free_hint="Adhésion · tarifs des cours (année, trimestre, séance, réduits) · cours d’essai · modes de paiement · certificat médical · dates d’inscription ou permanences")
    TRACE.append(("INF-06", "retenue", "INF-06 — Tarifs et adhésion", "INF-06|contenu"))
    B.heading("INF-07 — Documents PDF à télécharger", 2)
    meta("Infos pratiques · ajout facultatif — le site n’affiche aucun document pour l’instant")
    answer_table("INF-07", None, 2.0, free_label="Documents à proposer", free_hint="Bulletin d’inscription, règlement intérieur, planning imprimable… : nom du fichier PDF, texte du lien et endroit où l’afficher",
                 photo=True, photo_label="Nom du fichier PDF")
    TRACE.append(("INF-07", "retenue", "INF-07 — Documents PDF à télécharger", "INF-07|contenu, INF-07|photo"))
    B.heading("INF-08 — Horaires, coordonnées et autres informations utiles", 2)
    meta("Infos pratiques · les horaires viennent des fiches cours (CRS), les lieux de INF-03, les coordonnées de CON-03")
    answer_table("INF-08", None, 2.4, free_label="Autres informations utiles", free_hint="Accès en transports, stationnement, consignes, cours annulés en cas de…")
    TRACE.append(("INF-08", "retenue", "INF-08 — Horaires, coordonnées et autres informations utiles", "INF-08|contenu"))
    chapter_end("INF", "la page Infos pratiques")


# ---------------------------------------------------------------------------
# 8. Contact
# ---------------------------------------------------------------------------

def chap_contact():
    chapter("8", "Contact", "Cette page permet d’écrire à l’association et rassemble ses coordonnées.")
    U = "contact/"
    sec("CON-01", "Titre de la page", current(U, [0], band=True), shot_h=3, shot_w=12, place="Contact · section 1 sur 4", choices=NO_DEL, h=1.4, can="Modifiable : titre et sous-titre.")
    sec("CON-02", "Formulaire de contact", [
        ("k", "Titre", "Écrivez-nous"), ("p", "Une question sur les cours, l’inscription ou un événement ? Laissez-nous un message, un membre de l’association vous répondra."),
        ("li", "Champs : nom et prénom * · adresse e-mail * · téléphone (facultatif) · objet (Renseignements sur les cours / Inscription ou adhésion / Stage ou événement / Autre demande) · message *"),
        ("li", "Case à cocher : « J’accepte que les informations saisies soient utilisées uniquement pour répondre à ma demande. » avec lien vers la politique de confidentialité"),
        ("li", "Bouton : « Envoyer le message »"),
        ("note", "Version de démonstration : les messages ne sont pas encore envoyés. À la mise en ligne, ils arriveront par e-mail à une adresse de l’association.")],
        shots=[("CON-02", 6.5, 8.2)], place="Contact · section 2 sur 4 (colonne de gauche)", h=2.6,
        can="Modifiable : titre, texte, choix du menu « Objet », texte du bouton. Indiquez aussi l’adresse e-mail qui recevra les messages et le délai de réponse annoncé.")
    sec("CON-03", "Coordonnées", [
        ("k", "Titre", "Coordonnées"), ("k", "Association", "Yoga et Vie — Adresse postale à confirmer — 73200 Albertville"), ("k", "E-mail", "à confirmer"), ("k", "Téléphone", "à confirmer"),
        ("k", "Permanences / accueil", "à confirmer"), ("p", "Nous répondons généralement sous quelques jours. Merci de votre patience : l’association est animée par des bénévoles.")],
        shots=[("CON-03", 4.6, 8.2)], place="Contact · section 2 sur 4 (colonne de droite) — reprises dans le pied de page (FTR-03) et les mentions légales", h=3.0,
        can="Adresse postale, e-mail public, téléphone (ou « aucun »), permanences (jours, horaires, lieu), phrase de fin. Une seule réponse suffit pour tout le site.")
    xref("CON-04", "Lieux de pratique", "INF-03", "chapitre 7")
    chapter_end("CON", "la page Contact")


# ---------------------------------------------------------------------------
# 9. Informations légales
# ---------------------------------------------------------------------------

LEG_ROWS = [
    ("LEG-01", "Mentions légales — titre et avertissement", "« Page en cours de rédaction : les éléments entre crochets seront complétés par l’association. »"),
    ("LEG-02", "Éditeur du site", "Yoga et Vie, forme juridique, siège social, numéro RNA, SIRET, contact, directeur·rice de la publication : tous « à compléter »."),
    ("LEG-03", "Hébergement", "« Nom de l’hébergeur… à compléter lors de la mise en ligne » : complété par nous une fois l’hébergeur choisi."),
    ("LEG-04", "Propriété intellectuelle", "Droits sur les textes et photos, crédits photos « à compléter », polices Lora et Figtree."),
    ("LEG-05", "Données personnelles", "Renvoi vers la politique de confidentialité."),
    ("CNF-01", "Confidentialité — titre et avertissement", "Même avertissement « page en cours de rédaction »."),
    ("CNF-02", "Qui est responsable de vos données ?", "L’association, siège « à compléter », représentant « à compléter »."),
    ("CNF-03", "Quelles données collectons-nous ?", "Celles du formulaire de contact ; « données d’inscription et d’adhésion » à compléter."),
    ("CNF-04", "Pourquoi ?", "Répondre aux demandes, gérer les adhésions et les cours."),
    ("CNF-05", "Combien de temps ?", "Durée de conservation des messages « à définir »."),
    ("CNF-06", "Qui y a accès ?", "Membres du bureau chargés de répondre."),
    ("CNF-07", "Cookies et mesure d’audience", "Texte décrivant le site tel qu’il est aujourd’hui (pas de traceur ni de statistiques)."),
    ("CNF-08", "Vos droits", "Droits d’accès, rectification, effacement… et recours possible."),
]


def chap_legal():
    chapter("9", "Informations légales", "Les pages « Mentions légales » et « Politique de confidentialité » exigent des informations précises sur l’association.")
    B.callout(["Vous nous donnez ici **uniquement les faits** qui concernent l’association. **La rédaction juridique et technique des deux pages sera finalisée séparément, avant la mise en ligne.**",
               "Les phrases actuellement visibles sont des **bases de travail provisoires** : elles ne sont pas validées. **Remplir cette page ne suffit pas à établir la conformité du site à la réglementation** (RGPD notamment) : "
               "nous vous accompagnerons pour la finalisation et vous recommandons de faire relire ces pages par une personne compétente."],
              fill=SAND, color=INK, title="À lire avant de remplir")
    B.picture(shot("LEG-02"), max_w=11, max_h=4.2)
    B.picture(shot("CNF-03"), max_w=11, max_h=3.2)
    B.heading("LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées", 2)
    t = B.doc.add_table(rows=1, cols=3)
    B.table_borders(t, BEIGE)
    for c, txt in zip(t.rows[0].cells, ("Réf.", "Section", "Ce que dit la page aujourd’hui")):
        B.shade(c, SAGE_DARK); B.cell_margins(c, 40, 40, 90, 90)
        T(c.paragraphs[0], txt, 8.5, "FFFFFF", True)
    B.no_split(t.rows[0], header=True)
    for ref, nm, cur in LEG_ROWS:
        row = t.add_row(); B.no_split(row)
        for c, txt, b in zip(row.cells, (ref, nm, cur), (True, True, False)):
            B.cell_margins(c, 35, 35, 90, 90)
            c.paragraphs[0].paragraph_format.space_after = Pt(0)
            T(c.paragraphs[0], txt, 8.5, FOREST if b else INK, b)
    B.set_widths(t, [1.8, 5.2, 10.0])
    B.spacer(6)
    B.heading("Informations à fournir par l’association", 2)
    fields = [
        ("forme_juridique", "Forme juridique et nom officiel", 0.9, "ex. association loi 1901"), ("siege", "Adresse du siège social", 1.1, None),
        ("rna", "Numéro RNA (et SIRET, le cas échéant)", 0.9, "Figure sur le récépissé de déclaration"),
        ("contact_email", "Adresse e-mail de contact", 0.9, None), ("directeur", "Directeur·rice de la publication", 0.9, "nom et fonction, en général la présidence"),
        ("credits", "Crédits photos", 0.9, "voir aussi le chapitre 10"),
        ("donnees_contact", "Personne qui répond aux demandes sur les données personnelles", 0.9, "nom ou fonction, et e-mail"),
        ("lecteurs", "Personnes qui lisent les messages du formulaire", 0.9, "fonctions (présidence, secrétariat…)"),
        ("inscriptions", "Informations demandées aux adhérents", 1.5, "nom, adresse, date de naissance, certificat médical… et sur quel support (papier, tableur, logiciel)"),
        ("conservation", "Pendant combien de temps gardez-vous les messages et dossiers ?", 0.9, "votre pratique actuelle ou souhaitée"),
        ("outils", "Outils prévus plus tard", 0.9, "statistiques de visite, carte, vidéos, réseaux sociaux, lettre d’information… (ou « aucun »)"),
        ("remarques", "Autres remarques", 1.4, None),
    ]
    t = B.doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)
    for key, label, h, hint in fields:
        row = t.add_row(); B.no_split(row); B.min_height(row, round(h * 0.88, 2))
        lc, vc = row.cells
        B.shade(lc, SAND)
        B.cell_margins(lc, 50, 50, 110, 110); B.cell_margins(vc, 50, 50, 110, 110)
        p = lc.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
        T(p, label, 9, FOREST, True)
        if hint:
            q = lc.add_paragraph(); q.paragraph_format.space_after = Pt(0)
            T(q, hint, 8, TAUPE, None, True)
        B.sdt_block(vc, f"LEG|{key}", label)
    B.set_widths(t, [7.2, 9.8])
    B.spacer(4)
    B.para("L’hébergeur (LEG-03) sera indiqué par nous au moment de la mise en ligne : rien à fournir.", size=9, color=TAUPE, italic=True)
    for ref, nm, cur in LEG_ROWS:
        TRACE.append((ref, "regroupée", "LEG-01 à LEG-05 · CNF-01 à CNF-08 — Pages concernées (chapitre 9)", "LEG|forme_juridique, siege, rna, contact_email, directeur, credits, donnees_contact, lecteurs, inscriptions, conservation, outils, remarques"))
    chapter_end("LEG", "les informations légales")


# ---------------------------------------------------------------------------
# 10. Photos et documents
# ---------------------------------------------------------------------------

def chap_assets():
    chapter("10", "Photos et documents", "Photos et PDF nous parviennent **séparément** de ce cahier. Le numéro de section au début du nom de fichier nous dit où le placer.")
    B.heading("PHO — Comment nommer vos fichiers", 2)
    B.label_table([
        ("Modèle", [("li", "Commencez par **la référence de la section**, puis quelques mots, sans espace ni accent, avec des tirets."),
                    ("li", "Exemples : **ACC-01-photo-accueil.jpg** · **ENS-02-photo-prenom-nom.jpg** · **INF-07-bulletin-inscription.pdf**"),
                    ("li", "Plusieurs photos pour une section : ajoutez un numéro (ACC-01-photo-accueil-2.jpg)."),
                    ("li", "Photos en JPG, documents en PDF. La photo telle qu’elle sort de l’appareil convient : nous la redimensionnerons. Portraits : photo carrée ou verticale, bien éclairée.")]),
        ("Autorisation", [("p", "Avant d’envoyer une photo, confirmez que l’association a **le droit de la publier** : vous en êtes l’auteur·e ou vous avez l’accord du photographe, et les personnes reconnaissables (surtout les enfants) ont donné leur accord écrit. "
                                "En cas de doute, ne l’envoyez pas : nous utiliserons une illustration sobre en attendant.")])], widths=(3.0, 14.0))
    t = B.doc.add_table(rows=1, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    B.table_borders(t, SAGE, 4)
    lc, vc = t.rows[0].cells
    B.shade(lc, SAND); B.cell_margins(lc); B.cell_margins(vc)
    T(lc.paragraphs[0], "Confirmation", 9.5, FOREST, True)
    vp = vc.paragraphs[0]; vp.paragraph_format.space_after = Pt(0)
    vp._p.append(B.checkbox_xml("PHO|droits|oui", "Droit de publier les photos"))
    r = vp.add_run(" Je confirme que l’association a le droit de publier toutes les photos envoyées."); r.font.size = Pt(9)
    B.set_widths(t, [3.0, 14.0])
    B.no_split(t.rows[0])
    B.spacer(6)
    B.heading("Inventaire des fichiers envoyés", 2)
    B.para("Les premières lignes correspondent aux images provisoires du site. Écrivez le nom du fichier quand vous l’envoyez ; ajoutez vos propres lignes en bas si besoin.", size=9, keep_next=True)
    pre = [("GEN-01", "Logo (seulement pour le remplacer)"), ("ACC-01", "Section principale — remplace l’illustration de montagnes (format portrait conseillé)"), ("ACC-06", "L’association — remplace l’illustration en cercle"),
           ("YOG-02", "Qu’est-ce que le yoga ? — remplace l’illustration du souffle"), ("ENS-01", "Portrait enseignant·e 1"), ("ENS-02", "Portrait enseignant·e 2"), ("ENS-03", "Portrait enseignant·e 3"),
           ("CRS-01", "Photos des cours (CRS-01 à CRS-07, facultatif)"), ("EVE-01", "Événements et actualités (EVE-01 à EVE-04, ACT-01, ACT-02)"), ("INF-07", "Documents PDF à télécharger")]
    t = B.doc.add_table(rows=1, cols=3)
    B.table_borders(t, SAGE)
    for c, txt in zip(t.rows[0].cells, ("Réf.", "Pour quoi ?", "Nom du fichier / commentaire")):
        B.shade(c, SAGE_DARK); B.cell_margins(c, 50, 50, 90, 90)
        T(c.paragraphs[0], txt, 8.5, "FFFFFF", True)
    B.no_split(t.rows[0], header=True)
    for ref, desc in pre:
        row = t.add_row(); B.no_split(row); B.min_height(row, 0.8)
        for c in row.cells:
            B.cell_margins(c, 45, 45, 90, 90)
        T(row.cells[0].paragraphs[0], ref, 8.5, FOREST, True)
        T(row.cells[1].paragraphs[0], desc, 8.5)
        B.sdt_block(row.cells[2], f"PHO|{ref}|fichier", f"Fichier {ref}", "")
    for n in range(1, 5):
        row = t.add_row(); B.no_split(row); B.min_height(row, 0.8)
        for j, c in enumerate(row.cells):
            B.cell_margins(c, 45, 45, 90, 90)
            B.sdt_block(c, f"PHO|libre{n}_{j}", f"Ligne libre {n}, colonne {j + 1}", "")
    B.set_widths(t, [1.8, 8.0, 7.2])
    B.spacer(4)
    TRACE.append(("PHO", "retenue", "PHO — Comment nommer vos fichiers / Inventaire (chapitre 10)", "PHO|droits|oui, PHO|<réf>|fichier, PHO|libre*"))


# ---------------------------------------------------------------------------
# 11. Demandes complémentaires
# ---------------------------------------------------------------------------

def chap_final():
    chapter("11", "Demandes complémentaires pour l’ensemble du site", "Tout ce qui n’a pas trouvé sa place plus haut : nouvelle page, nouvelle fonction, souhaits de présentation.", newpage=False)
    B.heading("Demandes complémentaires concernant l’ensemble du site", 2)
    answer_table("FIN", None, 5.0, free_label="Vos demandes", free_hint="Nouvelles pages (galerie, liens utiles…) · nouvelles fonctions (inscription en ligne, lettre d’information, réseaux sociaux…) · apparence · autres souhaits")
    B.heading("Avant d’envoyer", 3)
    t = B.doc.add_table(rows=1, cols=1)
    B.table_borders(t, SAGE, 4, inside=False)
    c = t.rows[0].cells[0]
    B.cell_margins(c, 70, 70, 140, 140)
    first = True
    for key, lab in (("sections", "J’ai complété les sections que je souhaite modifier (les autres restent à valider avec vous)."),
                     ("fiches", "J’ai rempli les fiches cours, enseignant·e·s et événements concernés."),
                     ("legal", "J’ai donné les informations du chapitre 9."),
                     ("photos", "Mes photos et PDF sont nommés avec les numéros de section, et j’ai confirmé le droit de publier les photos.")):
        p = c.paragraphs[0] if first else c.add_paragraph()
        first = False
        p.paragraph_format.space_after = Pt(2)
        p._p.append(B.checkbox_xml(f"FIN|verif|{key}", lab))
        r = p.add_run(" " + fr(lab)); r.font.size = Pt(9.5)
    B.set_widths(t, [17.0])
    B.no_split(t.rows[0])
    B.spacer(6)
    B.para("Merci ! Nous mettrons le site à jour en respectant chacune de vos réponses, puis nous vous proposerons une nouvelle version à relire avant toute mise en ligne.", size=10, color=SAGE_DARK, bold=True)
    TRACE.append(("FIN", "retenue", "Demandes complémentaires concernant l’ensemble du site", "FIN|contenu, FIN|verif|…"))


# ---------------------------------------------------------------------------
# Assemblage
# ---------------------------------------------------------------------------

def main():
    B.header_footer(LOGO, "Cahier de validation — édition simplifiée")
    cover()
    introduction()
    chap_general()
    chap_home()
    chap_yoga()
    chap_courses()
    chap_assoc()
    chap_events()
    chap_infos()
    chap_contact()
    chap_legal()
    chap_assets()
    chap_final()
    B.headings = [h for h in B.headings if h[0] == 1]
    B.fill_toc(TOC_PAGES)
    for it in B.doc.element.body.iter(qn("w:instrText")):
        if "TOC" in (it.text or ""):
            it.text = it.text.replace("1-2", "1-1")
    os.makedirs(OUT, exist_ok=True)
    B.save(os.path.join(OUT, FILENAME))
    json.dump({"headings": [(l, t, b) for l, t, b in B.headings]}, open(os.path.join(OUT, "_headings_simplified.json"), "w"), ensure_ascii=False)
    json.dump(TRACE, open(os.path.join(OUT, "_trace_simplified.json"), "w"), ensure_ascii=False, indent=1)
    print("OK", len(TRACE), "références tracées")


main()
