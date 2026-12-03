# -*- coding: utf-8 -*-
"""Petite bibliothèque de mise en forme Word (python-docx) pour le cahier de validation.

Outil interne : il ne touche ni au site, ni au thème, ni à l'extension.
Les zones à remplir sont de vrais contrôles de contenu Word (texte riche et cases à cocher),
placés dans des cellules de tableau qui s'agrandissent naturellement.
"""
import copy
import re
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor, Emu
from PIL import Image

# --- Palette du site (theme.json) -----------------------------------------
CREAM = "FAF6EF"
SAND = "F2EBDF"
BEIGE = "E7DCCA"
SAGE_LIGHT = "E1E7DA"
SAGE = "7D9275"
SAGE_DARK = "4A5E45"
FOREST = "33432F"
CLAY = "A65A36"
TAUPE = "5C574E"
INK = "2C2B27"

FONT_BODY = "Calibri"
FONT_HEAD = "Georgia"

W14 = "http://schemas.microsoft.com/office/word/2010/wordml"


def rgb(hexstr):
    return RGBColor.from_string(hexstr)


def fr(text):
    """Typographie française : espaces insécables avant : ; ? ! » et après «."""
    text = re.sub(r" ([:;?!»])", " \\1", text)
    text = re.sub(r"« ", "« ", text)
    return text


class Builder:
    def __init__(self):
        self.doc = Document()
        self._sdt_id = 1000
        self._bm_id = 0
        self.headings = []  # (level, text, bookmark)
        self._setup_styles()
        self._setup_page()

    # ------------------------------------------------------------------ setup
    def _setup_page(self):
        s = self.doc.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin, s.bottom_margin = Cm(2.2), Cm(2)
        s.header_distance, s.footer_distance = Cm(0.9), Cm(0.9)

    def _style_font(self, style, name, size, color=INK, bold=None, italic=None):
        f = style.font
        f.name = name
        f.size = Pt(size)
        f.color.rgb = rgb(color)
        if bold is not None:
            f.bold = bold
        if italic is not None:
            f.italic = italic
        rpr = style.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.append(rfonts)
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rfonts.set(qn(a), name)

    def _setup_styles(self):
        st = self.doc.styles
        n = st["Normal"]
        self._style_font(n, FONT_BODY, 10.5)
        n.paragraph_format.space_after = Pt(4)
        n.paragraph_format.line_spacing = 1.12
        # Langue française
        rpr = n.element.get_or_add_rPr()
        lang = OxmlElement("w:lang")
        lang.set(qn("w:val"), "fr-FR")
        lang.set(qn("w:eastAsia"), "fr-FR")
        rpr.append(lang)

        h1 = st["Heading 1"]
        self._style_font(h1, FONT_HEAD, 22, FOREST, bold=False)
        h1.paragraph_format.space_before = Pt(0)
        h1.paragraph_format.space_after = Pt(8)
        h1.paragraph_format.keep_with_next = True
        h1.paragraph_format.page_break_before = True
        h2 = st["Heading 2"]
        self._style_font(h2, FONT_HEAD, 14.5, SAGE_DARK, bold=False)
        h2.paragraph_format.space_before = Pt(16)
        h2.paragraph_format.space_after = Pt(4)
        h2.paragraph_format.keep_with_next = True
        h3 = st["Heading 3"]
        self._style_font(h3, FONT_BODY, 11, CLAY, bold=True)
        h3.paragraph_format.space_before = Pt(8)
        h3.paragraph_format.space_after = Pt(3)
        h3.paragraph_format.keep_with_next = True
        for name in ("Heading 1", "Heading 2", "Heading 3"):
            pass
        # Styles de la table des matières
        for lvl, size, bold, indent in ((1, 11, True, 0), (2, 9.5, False, 0.5)):
            try:
                ts = st[f"TOC {lvl}"]
            except KeyError:
                from docx.enum.style import WD_STYLE_TYPE
                ts = st.add_style(f"TOC {lvl}", WD_STYLE_TYPE.PARAGRAPH)
                ts.base_style = st["Normal"]
            self._style_font(ts, FONT_BODY, size, FOREST if lvl == 1 else INK, bold=bold)
            ts.paragraph_format.space_after = Pt(1 if lvl == 2 else 2)
            ts.paragraph_format.space_before = Pt(5 if lvl == 1 else 0)
            ts.paragraph_format.left_indent = Cm(indent)
        # Texte « placeholder »
        from docx.enum.style import WD_STYLE_TYPE
        ph = st.add_style("PlaceholderText", WD_STYLE_TYPE.CHARACTER)
        ph.font.color.rgb = rgb("8A8578")
        ph.font.italic = True

    # ------------------------------------------------------------- header/footer
    def header_footer(self, logo_path, title):
        sec = self.doc.sections[0]
        sec.different_first_page_header_footer = True
        hp = sec.header.paragraphs[0]
        hp.paragraph_format.tab_stops.add_tab_stop(Cm(17), alignment=2)  # droite
        r = hp.add_run()
        r.add_picture(logo_path, height=Cm(0.9))
        r2 = hp.add_run("\tYoga et Vie Albertville — " + title)
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = rgb(TAUPE)
        self._border(hp, "bottom", SAGE, 6)
        fp = sec.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self._border(fp, "top", BEIGE, 6)
        for txt, fld in (("Page ", None), (None, "PAGE"), (" sur ", None), (None, "NUMPAGES")):
            if fld:
                self._field(fp, fld, size=9)
            else:
                rr = fp.add_run(txt)
                rr.font.size = Pt(9)
                rr.font.color.rgb = rgb(TAUPE)

    def _field(self, p, instr, size=9, cached="1"):
        def run(child):
            r = OxmlElement("w:r")
            rpr = OxmlElement("w:rPr")
            sz = OxmlElement("w:sz")
            sz.set(qn("w:val"), str(int(size * 2)))
            col = OxmlElement("w:color")
            col.set(qn("w:val"), TAUPE)
            rpr.append(col)
            rpr.append(sz)
            r.append(rpr)
            r.append(child)
            p._p.append(r)
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "begin"); run(fc)
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; run(it)
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "separate"); run(fc)
        t = OxmlElement("w:t"); t.text = cached; run(t)
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "end"); run(fc)

    # ------------------------------------------------------------- mise en forme
    def _border(self, p, side, color, sz=4):
        ppr = p._p.get_or_add_pPr()
        b = ppr.find(qn("w:pBdr"))
        if b is None:
            b = OxmlElement("w:pBdr")
            ppr.insert_element_before(b, "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:spacing", "w:ind", "w:contextualSpacing", "w:jc", "w:rPr")
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "4")
        e.set(qn("w:color"), color)
        b.append(e)

    def shade(self, cell, color):
        tcpr = cell._tc.get_or_add_tcPr()
        for old in tcpr.findall(qn("w:shd")):
            tcpr.remove(old)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), color)
        tcpr.append(shd)

    def cell_margins(self, cell, top=55, bottom=55, left=110, right=110):
        tcpr = cell._tc.get_or_add_tcPr()
        m = OxmlElement("w:tcMar")
        for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
            e = OxmlElement(f"w:{k}")
            e.set(qn("w:w"), str(v))
            e.set(qn("w:type"), "dxa")
            m.append(e)
        tcpr.append(m)

    def table_borders(self, table, color=BEIGE, sz=4, inside=True):
        tblpr = table._tbl.tblPr
        b = OxmlElement("w:tblBorders")
        sides = ["top", "left", "bottom", "right"] + (["insideH", "insideV"] if inside else [])
        for s in sides:
            e = OxmlElement(f"w:{s}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), str(sz))
            e.set(qn("w:space"), "0")
            e.set(qn("w:color"), color)
            b.append(e)
        tblpr.insert_element_before(b, "w:tblLayout", "w:tblCellMar", "w:tblLook")

    def set_widths(self, table, widths_cm):
        table.autofit = False
        tblpr = table._tbl.tblPr
        lay = OxmlElement("w:tblLayout")
        lay.set(qn("w:type"), "fixed")
        tblpr.insert_element_before(lay, "w:tblCellMar", "w:tblLook")
        tw = tblpr.find(qn("w:tblW"))
        if tw is None:
            tw = OxmlElement("w:tblW")
            tblpr.append(tw)
        tw.set(qn("w:w"), str(int(sum(widths_cm) * 567)))
        tw.set(qn("w:type"), "dxa")
        grid = table._tbl.tblGrid
        for gc, w in zip(grid.findall(qn("w:gridCol")), widths_cm):
            gc.set(qn("w:w"), str(int(w * 567)))
        for row in table.rows:
            for c, w in zip(row.cells, widths_cm):
                c.width = Cm(w)

    def no_split(self, row, header=False):
        trpr = row._tr.get_or_add_trPr()
        e = OxmlElement("w:cantSplit")
        trpr.append(e)
        if header:
            h = OxmlElement("w:tblHeader")
            trpr.append(h)

    def min_height(self, row, cm):
        trpr = row._tr.get_or_add_trPr()
        h = OxmlElement("w:trHeight")
        h.set(qn("w:val"), str(int(cm * 567)))
        h.set(qn("w:hRule"), "atLeast")
        trpr.append(h)

    # ----------------------------------------------------------------- textes
    def _runs(self, p, text, size=None, color=None, bold=None, italic=None, font=None):
        """Ajoute du texte ; **gras** autorisé."""
        parts = re.split(r"(\*\*.+?\*\*)", text)
        for part in parts:
            if not part:
                continue
            b = bold
            if part.startswith("**") and part.endswith("**"):
                part = part[2:-2]
                b = True
            r = p.add_run(part)
            if size:
                r.font.size = Pt(size)
            if color:
                r.font.color.rgb = rgb(color)
            if b is not None:
                r.bold = b
            if italic:
                r.italic = True
            if font:
                r.font.name = font
        return p

    def para(self, text="", size=None, color=None, bold=None, italic=None, align=None,
             after=None, before=None, keep_next=False, style=None, container=None, translate=True):
        c = container if container is not None else self.doc
        p = c.add_paragraph(style=style)
        if text:
            self._runs(p, fr(text) if translate else text, size, color, bold, italic)
        if align == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        if before is not None:
            p.paragraph_format.space_before = Pt(before)
        if keep_next:
            p.paragraph_format.keep_with_next = True
        return p

    def bullets(self, items, container=None, size=None, indent=0.55):
        for it in items:
            p = self.para("", container=container)
            p.paragraph_format.left_indent = Cm(indent)
            p.paragraph_format.first_line_indent = Cm(-0.4)
            p.paragraph_format.space_after = Pt(2)
            self._runs(p, "•  " + fr(it), size)

    def heading(self, text, level, toc=True):
        p = self.doc.add_paragraph(style=f"Heading {level}")
        self._runs(p, fr(text))
        if toc and level <= 2:
            self._bm_id += 1
            name = f"_Toc{900000 + self._bm_id}"
            s = OxmlElement("w:bookmarkStart")
            s.set(qn("w:id"), str(self._bm_id))
            s.set(qn("w:name"), name)
            e = OxmlElement("w:bookmarkEnd")
            e.set(qn("w:id"), str(self._bm_id))
            p._p.insert(1 if p._p.pPr is not None else 0, s)
            p._p.append(e)
            self.headings.append((level, text, name))
        return p

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ------------------------------------------------------- contrôles de contenu
    def _next_id(self):
        self._sdt_id += 1
        return self._sdt_id

    def sdt_block(self, cell, tag, alias, placeholder="Cliquez ici et écrivez votre texte…", lines=1):
        """Contrôle de contenu « texte riche » de niveau bloc dans une cellule."""
        ph = placeholder
        xml = (
            f'<w:sdt {nsdecls("w")}>'
            f'<w:sdtPr><w:alias w:val="{alias}"/><w:tag w:val="{tag}"/><w:id w:val="{self._next_id()}"/>'
            f'<w:showingPlcHdr/></w:sdtPr>'
            f'<w:sdtContent><w:p><w:pPr><w:spacing w:after="0"/></w:pPr>'
            f'<w:r><w:rPr><w:rStyle w:val="PlaceholderText"/><w:i/><w:color w:val="8A8578"/><w:sz w:val="19"/></w:rPr>'
            f'<w:t xml:space="preserve">{ph}</w:t></w:r></w:p></w:sdtContent></w:sdt>'
        )
        sdt = parse_xml(xml)
        tc = cell._tc
        # retire le paragraphe vide initial puis ajoute SDT + paragraphe de fin minuscule
        for p in tc.findall(qn("w:p")):
            tc.remove(p)
        tc.append(sdt)
        end = parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:after="0" w:line="40" w:lineRule="exact"/>'
                        f'<w:rPr><w:sz w:val="2"/></w:rPr></w:pPr></w:p>')
        tc.append(end)

    def checkbox_xml(self, tag, alias, checked=False):
        v = "1" if checked else "0"
        glyph = "☒" if checked else "☐"
        return parse_xml(
            f'<w:sdt {nsdecls("w")} xmlns:w14="{W14}">'
            f'<w:sdtPr><w:alias w:val="{alias}"/><w:tag w:val="{tag}"/><w:id w:val="{self._next_id()}"/>'
            f'<w14:checkbox><w14:checked w14:val="{v}"/>'
            f'<w14:checkedState w14:val="2612" w14:font="MS Gothic"/>'
            f'<w14:uncheckedState w14:val="2610" w14:font="MS Gothic"/></w14:checkbox></w:sdtPr>'
            f'<w:sdtContent><w:r><w:rPr><w:rFonts w:ascii="MS Gothic" w:eastAsia="MS Gothic" w:hAnsi="MS Gothic" w:hint="eastAsia"/>'
            f'<w:sz w:val="24"/></w:rPr><w:t>{glyph}</w:t></w:r></w:sdtContent></w:sdt>'
        )

    def checkbox_line(self, container, ref, group, options, size=10, inline=True):
        """Une ou plusieurs cases à cocher. options = [(clé, libellé)]. Dans un paragraphe par option si inline=False."""
        p = None
        for i, (key, label) in enumerate(options):
            if p is None or not inline:
                p = container.add_paragraph() if hasattr(container, "add_paragraph") else container
                p.paragraph_format.space_after = Pt(2)
            p._p.append(self.checkbox_xml(f"{ref}|{group}|{key}", label))
            r = p.add_run(" " + fr(label) + ("      " if inline and i < len(options) - 1 else ""))
            r.font.size = Pt(size)
        return p

    # ------------------------------------------------------------------- images
    def picture(self, path, max_w=17.0, max_h=9.5, caption=None, align="center", container=None):
        with Image.open(path) as im:
            w, h = im.size
        scale = min(max_w / (w / 100.0), max_h / (h / 100.0))
        wcm, hcm = (w / 100.0) * scale, (h / 100.0) * scale
        c = container if container is not None else self.doc
        p = c.add_paragraph()
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        if align == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Cm(wcm))
        # fine bordure autour de la capture
        for dr in p._p.iter(qn("a:graphic")):
            pass
        ppr = p._p.get_or_add_pPr()
        if caption:
            cp = c.add_paragraph()
            cp.alignment = WD_ALIGN_PARAGRAPH.CENTER if align == "center" else WD_ALIGN_PARAGRAPH.LEFT
            cp.paragraph_format.space_after = Pt(6)
            r = cp.add_run(fr(caption))
            r.font.size = Pt(8)
            r.font.italic = True
            r.font.color.rgb = rgb(TAUPE)
        return p

    # ---------------------------------------------------------------- tableaux
    def label_table(self, rows, widths=(3.6, 13.4), label_fill=SAGE_LIGHT, value_fill="FFFFFF", size=9.5):
        """Tableau « libellé | valeur » ; value = str ou liste de lignes (tuples ('h', txt) / ('p', txt) / ('li', txt))."""
        t = self.doc.add_table(rows=0, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self.table_borders(t, BEIGE)
        for label, value in rows:
            row = t.add_row()
            self.no_split(row)
            lc, vc = row.cells
            self.shade(lc, label_fill)
            self.shade(vc, value_fill)
            for c in (lc, vc):
                self.cell_margins(c)
            p = lc.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            self._runs(p, fr(label), size - 0.5, FOREST, True)
            self._fill_value(vc, value, size)
        self.set_widths(t, list(widths))
        self.spacer(4)
        return t

    def _fill_value(self, cell, value, size=9.5):
        if isinstance(value, str):
            value = [("p", value)]
        first = True
        for kind, txt in value:
            p = cell.paragraphs[0] if first else cell.add_paragraph()
            first = False
            p.paragraph_format.space_after = Pt(2)
            if kind == "h":
                self._runs(p, txt, size, SAGE_DARK, True, translate=False) if False else self._runs(p, txt, size, SAGE_DARK, True)
            elif kind == "li":
                p.paragraph_format.left_indent = Cm(0.4)
                p.paragraph_format.first_line_indent = Cm(-0.3)
                self._runs(p, "• " + txt, size)
            elif kind == "note":
                self._runs(p, txt, size - 0.5, TAUPE, None, True)
            else:
                self._runs(p, txt, size)

    def spacer(self, pts=4):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.line_spacing = Pt(pts)
        for r in p.runs:
            r.font.size = Pt(1)
        return p

    def field_table(self, ref, fields, widths=(4.2, 12.8), size=9.5):
        """fields = [(clé, libellé, hauteur_cm, aide|None)] -> zones de saisie (contrôles de contenu)."""
        t = self.doc.add_table(rows=0, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self.table_borders(t, SAGE, 4)
        for key, label, h, hint in fields:
            row = t.add_row()
            self.no_split(row)
            self.min_height(row, round(h * 0.88, 2))
            lc, vc = row.cells
            self.shade(lc, SAND)
            self.cell_margins(lc, 50, 50, 110, 110)
            self.cell_margins(vc, 50, 50, 110, 110)
            p = lc.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            self._runs(p, fr(label), size, FOREST, True)
            if hint:
                hp = lc.add_paragraph()
                hp.paragraph_format.space_after = Pt(0)
                self._runs(hp, fr(hint), 8, TAUPE, None, True)
            self.sdt_block(vc, f"{ref}|{key}", label)
        self.set_widths(t, list(widths))
        self.spacer(4)
        return t

    def choice_table(self, ref, group, label, options, widths=(4.2, 12.8), size=9.5, inline=True):
        t = self.doc.add_table(rows=1, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self.table_borders(t, SAGE, 4)
        row = t.rows[0]
        self.no_split(row)
        lc, vc = row.cells
        self.shade(lc, SAND)
        self.cell_margins(lc)
        self.cell_margins(vc)
        p = lc.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        self._runs(p, fr(label), size, FOREST, True)
        vp = vc.paragraphs[0]
        vp.paragraph_format.space_after = Pt(0)
        if inline:
            self.checkbox_line(vp, ref, group, options, size=size - 0.5)
        else:
            first = True
            for key, lab in options:
                q = vp if first else vc.add_paragraph()
                first = False
                q.paragraph_format.space_after = Pt(1)
                q._p.append(self.checkbox_xml(f"{ref}|{group}|{key}", lab))
                r = q.add_run(" " + fr(lab))
                r.font.size = Pt(size - 0.5)
        self.set_widths(t, list(widths))
        self.spacer(4)
        return t

    def callout(self, text, fill=SAGE_LIGHT, color=FOREST, size=9.5, title=None):
        t = self.doc.add_table(rows=1, cols=1)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        self.table_borders(t, fill, 4, inside=False)
        c = t.rows[0].cells[0]
        self.shade(c, fill)
        self.cell_margins(c, 100, 100, 160, 160)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(2)
        if title:
            self._runs(p, fr(title), size + 0.5, color, True)
            p = c.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
        lines = text if isinstance(text, list) else [text]
        for i, ln in enumerate(lines):
            if i:
                p = c.add_paragraph()
                p.paragraph_format.space_after = Pt(2)
            self._runs(p, fr(ln), size, color)
        self.no_split(t.rows[0])
        self.set_widths(t, [17.0])
        self.spacer(4)
        return t

    # -------------------------------------------------- table des matières (champ)
    def toc_placeholder(self):
        """Insère un paragraphe marqueur ; remplacé par fill_toc() une fois les titres connus."""
        p = self.doc.add_paragraph()
        p.add_run("@@TOC@@")
        self._toc_marker = p
        return p

    def fill_toc(self, pages):
        """pages : dict bookmark -> numéro de page (str)."""
        marker = self._toc_marker
        body = marker._p.getparent()
        idx = list(body).index(marker._p)
        body.remove(marker._p)
        entries = self.headings
        paras = []
        for i, (lvl, text, bm) in enumerate(entries):
            p = OxmlElement("w:p")
            ppr = parse_xml(
                f'<w:pPr {nsdecls("w")}><w:pStyle w:val="TOC{lvl}"/>'
                f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9638"/></w:tabs></w:pPr>'
            )
            p.append(ppr)
            if i == 0:
                for ft, extra in (("begin", None), ("instr", ' TOC \\o "1-2" \\h \\z \\u '), ("separate", None)):
                    r = OxmlElement("w:r")
                    if ft == "instr":
                        it = OxmlElement("w:instrText")
                        it.set(qn("xml:space"), "preserve")
                        it.text = extra
                        r.append(it)
                    else:
                        fc = OxmlElement("w:fldChar")
                        fc.set(qn("w:fldCharType"), ft)
                        r.append(fc)
                    p.append(r)
            h = OxmlElement("w:hyperlink")
            h.set(qn("w:anchor"), bm)
            h.set(qn("w:history"), "1")
            r = OxmlElement("w:r")
            t = OxmlElement("w:t")
            t.set(qn("xml:space"), "preserve")
            t.text = fr(text)
            r.append(t)
            h.append(r)
            r2 = OxmlElement("w:r")
            r2.append(OxmlElement("w:tab"))
            h.append(r2)
            r3 = OxmlElement("w:r")
            t3 = OxmlElement("w:t")
            t3.text = str(pages.get(bm, "0"))
            r3.append(t3)
            h.append(r3)
            p.append(h)
            if i == len(entries) - 1:
                r = OxmlElement("w:r")
                fc = OxmlElement("w:fldChar")
                fc.set(qn("w:fldCharType"), "end")
                r.append(fc)
                p.append(r)
            paras.append(p)
        for k, p in enumerate(paras):
            body.insert(idx + k, p)

    def save(self, path):
        self.doc.save(path)
