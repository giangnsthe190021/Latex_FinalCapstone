"""21-slide PowerPoint deck for the IEEE NICE-TEAS ASIA 2026 talk, built on the conference template.

Version 3. The deck is built on Template-4th-IEEE-NICE-TEAS-ASIA-2026-ppt-format.pptx: its title slide (conference header,
logos, dates, sponsor strip) is kept as slide 1, every other slide uses its "Title Only" layout with the template's own date,
footer and slide-number placeholders, and the conference colours (blue 215F9A, maroon 791617) on a white background with Times
New Roman. Slide order follows Sections I-VI of the paper (main.tex, IEEE branch): title, table of contents, 18 content slides,
references. Every figure, chart and table carries a running number (Fig. 1-16, Table I-IV).

Shapes named b<N>[w]_... appear on click N (w = wipe from the left, otherwise fade); several shapes with the same N appear together.
Shapes named !!... keep their name on every slide, so Morph holds the frame still and moves the section marker. Speaker notes are
the English script (about 17 minutes); **...** marks a keyword, set in bold in the notes.

Usage (Windows, PowerPoint and MiKTeX installed; pip install python-pptx pymupdf pillow pywin32):
    python scripts/make_slides.py --template <template.pptx>              # writes PPFedData_Slides.pptx and a PDF copy
    python scripts/make_slides.py --template <template.pptx> --png <dir>  # also exports every slide as PNG
"""
from __future__ import annotations

import argparse
import copy
import re
import subprocess
import tempfile
from pathlib import Path

import pymupdf
from lxml import etree
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "PPFedData_Slides.pptx"
DEFAULT_TEMPLATE = Path.home() / "Downloads" / "Template-4th-IEEE-NICE-TEAS-ASIA-2026-ppt-format.pptx"

# ---------------------------------------------------------------- palette and fonts (conference colours, white background)
PANEL, PANEL2, LINE = "FFFFFF", "EEF3F8", "D3DCE8"
TEXT, MUTED, DIM, NAVY = "0F1E36", "3E4F69", "6F7E95", "0E2841"
BLUE, MAROON = "215F9A", "791617"                       # the template's two text colours
TEAL = BLUE                                            # protected data / FedDP-Marginal
VIOLET, AMBER, ROSE, GREEN, LBLUE = "6B46C1", "B45309", MAROON, "1E7B45", "5B8FC7"
TEAL_L, VIOLET_L, AMBER_L, ROSE_L, GREEN_L = "E6EEF7", "EEE9FA", "FCF0E1", "F7E8E9", "E4F3EA"
SLATE = "8A9AB1"
F, SYM = "Times New Roman", "Segoe UI Symbol"
DATE_TEXT, FOOT_TEXT = "02/12/26 - 04/12/26", "IEEE NICE-TEAS ASIA 2026 · Hanoi, Vietnam"

SW, SH = 13.333, 7.5
SECTIONS = ["I", "II", "III", "IV", "V", "VI"]
SECTION_NAMES = {"I": "INTRODUCTION", "II": "RELATED WORK", "III": "SYSTEM MODEL AND METHODOLOGY",
                 "IV": "EXPERIMENTAL SETUP", "V": "RESULTS AND DISCUSSION", "VI": "CONCLUSION",
                 "TOC": "OUTLINE", "REF": "REFERENCES"}

ICON = {"gateway": 0xE968, "lock": 0xE72E, "shieldlock": 0xE705, "secagg": 0xED5D, "warn": 0xE7BA, "key": 0xE8D7,
        "chart": 0xE9D2, "pulse": 0xE9D9, "tree": 0xF22C, "bolt": 0xE945, "funnel": 0xE71C, "sliders": 0xE9E9, "cpu": 0xE950,
        "broadcast": 0xE704, "layers": 0xE81E}


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


class Num:
    """Running numbers for figures and tables (IEEE style: Fig. 1, Table I)."""
    fig = 0
    tab = 0
    ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]

    @classmethod
    def f(cls):
        cls.fig += 1
        return f"Fig. {cls.fig}."

    @classmethod
    def t(cls):
        cls.tab += 1
        return f"Table {cls.ROMAN[cls.tab - 1]}."


# ---------------------------------------------------------------- assets (icons, equations, figures)
class Assets:
    def __init__(self, work: Path):
        self.dir = work
        self.dir.mkdir(parents=True, exist_ok=True)
        self._icons: dict[tuple, str] = {}

    def icon(self, key: str, color: str) -> str:
        k = (key, color)
        if k not in self._icons:
            p = self.dir / f"icon_{key}_{color}.png"
            font = ImageFont.truetype("C:/Windows/Fonts/SegoeIcons.ttf", 200)
            img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
            d = ImageDraw.Draw(img)
            ch = chr(ICON[key])
            x0, y0, x1, y1 = d.textbbox((0, 0), ch, font=font)
            d.text(((256 - (x1 - x0)) / 2 - x0, (256 - (y1 - y0)) / 2 - y0), ch, font=font, fill="#" + color)
            img.save(p)
            self._icons[k] = str(p)
        return self._icons[k]

    EQS = {
        "eq2": r"T^\star = \arg\max_{T} \sum_{(i,j) \in T} \hat{I}(X_i; X_j)\qquad(2)",
        "eq3": r"\hat{P}(\mathbf{x} \mid c) = \hat{P}(x_r \mid c) \prod_{(u,v) \in T^\star} \hat{P}(x_v \mid x_u, c)\qquad(3)",
        "eq4": r"\Delta_{1,r} = m\,M_r, \qquad \Delta_{2,r} = m\sqrt{M_r}\qquad(4)",
        "eq5": r"\varepsilon_r(\lambda) \le \frac{\lambda \Delta_{2,r}^2}{2\mu_r} + \min\!\left( \frac{(2\lambda - 1)\Delta_{2,r}^2"
               r" + 6\Delta_{1,r}}{4\mu_r^2}, \frac{3\Delta_{1,r}}{2\mu_r} \right)\qquad(5)",
        "eq6": r"\varepsilon = \min_{\lambda} \Big[ \sum_{r=1}^{3} \varepsilon_r(\lambda) - \frac{\ln \delta + \ln \lambda}{\lambda - 1}"
               r" + \ln \frac{\lambda - 1}{\lambda} \Big]\qquad(6)",
        "eq7": r"S = \sum_{k \in \mathcal{K}} (\mathbf{x}_k + \boldsymbol{\xi}_k) \bmod 2^{32}\qquad(7)",
        "eq9": r"0 \notin \mathrm{CI}_{95\%}(\bar{\Delta}) \;\;\text{and}\;\; |\bar{\Delta}| > \max(\mathrm{sd}_A, \mathrm{sd}_B)\qquad(9)",
        "eqnoise": r"\xi_k \sim \mathrm{Sk}(\mu_r/t)",
    }

    def equations(self):
        tex = [r"\documentclass[12pt]{article}", r"\usepackage{amsmath,amssymb,xcolor,mathptmx}",
               r"\definecolor{ink}{HTML}{" + TEXT + "}",
               r"\usepackage[active,tightpage]{preview}", r"\setlength\PreviewBorder{2pt}", r"\begin{document}"]
        tex += [r"\begin{preview}\color{ink}$\displaystyle " + v + r"$\end{preview}" for v in self.EQS.values()]
        tex.append(r"\end{document}")
        (self.dir / "eqs.tex").write_text("\n".join(tex), encoding="utf-8")
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "eqs.tex"], cwd=self.dir, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.eq_size = {}
        for page, name_ in zip(pymupdf.open(self.dir / "eqs.pdf"), self.EQS):
            pix = page.get_pixmap(dpi=600, alpha=True)
            pix.save(self.dir / f"{name_}.png")
            self.eq_size[name_] = (pix.width / 600, pix.height / 600)

    def figures(self):
        self.fig_size = {}
        crops = {"Fig2": (430, 0, 1720, 709)}
        for n in ("fig1_architecture", "Fig2", "Fig3_python", "Fig4_python"):
            pix = pymupdf.open(ROOT / "graphics/paper" / f"{n}.pdf")[0].get_pixmap(dpi=300)
            p = self.dir / f"{n}.png"
            pix.save(p)
            if n in crops:
                Image.open(p).crop(crops[n]).save(p)
            w, h = Image.open(p).size
            self.fig_size[n] = w / h


# ---------------------------------------------------------------- low-level shape helpers
def _alpha(solid_fill, alpha: float):
    for c in solid_fill.iter():
        if c.tag in (qn("a:srgbClr"), qn("a:schemeClr")):
            etree.SubElement(c, qn("a:alpha")).set("val", str(int(alpha * 100000)))
            return


def name(shape, n):
    if n:
        shape.name = n
    return shape


def _shadow(sp_pr):
    eff = etree.SubElement(sp_pr, qn("a:effectLst"))
    sh = etree.SubElement(eff, qn("a:outerShdw"))
    for k, v in (("blurRad", "76200"), ("dist", "19050"), ("dir", "5400000"), ("algn", "t"), ("rotWithShape", "0")):
        sh.set(k, v)
    c = etree.SubElement(sh, qn("a:srgbClr"))
    c.set("val", "1F3A5F")
    etree.SubElement(c, qn("a:alpha")).set("val", "10000")


def box(sh, x, y, w, h, fill=PANEL, line=LINE, lw=0.75, radius=0.08, alpha=None, n=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
        dash=None, shadow=False):
    s = sh.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = min(0.5, radius / min(w, h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
        if alpha is not None:
            _alpha(s.fill._xPr.find(qn("a:solidFill")), alpha)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(lw)
        if dash:
            etree.SubElement(s.line._get_or_add_ln(), qn("a:prstDash")).set("val", dash)
    if shadow:
        _shadow(s._element.spPr)
    else:
        etree.SubElement(s._element.spPr, qn("a:effectLst"))
    s.text_frame.text = ""
    return name(s, n)


def card(sh, x, y, w, h, n=None, fill=PANEL, line=LINE):
    return box(sh, x, y, w, h, fill=fill, line=line, lw=0.75, shadow=True, n=n)


def _runs_into(para, runs, size, color, font, bold, italic):
    for run in runs:
        t, o = (run, {}) if isinstance(run, str) else run
        r = para.add_run()
        r.text = t
        f = r.font
        f.name = o.get("font", font)
        f.size = Pt(o.get("size", size))
        f.bold = o.get("bold", bold)
        f.italic = o.get("italic", italic)
        f.color.rgb = rgb(o.get("color", color))
        rpr = r._r.get_or_add_rPr()
        if o.get("sub") or o.get("sup"):
            rpr.set("baseline", "-25000" if o.get("sub") else "30000")
        if o.get("spc"):
            rpr.set("spc", str(o["spc"]))


def text(sh, x, y, w, h, paras, size=16, color=TEXT, font=F, bold=False, align="l", anchor="t", n=None, margin=0,
         spacing=None, para_after=0, italic=False, wrap=True):
    """paras: str | list of paragraphs; a paragraph is str or list of runs; a run is str or (text, opts)."""
    tb = sh.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
    if isinstance(paras, str):
        paras = [paras]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
        if spacing:
            para.line_spacing = spacing
        para.space_after = Pt(para_after)
        _runs_into(para, [(p, {})] if isinstance(p, str) else p, size, color, font, bold, italic)
    return name(tb, n)


def label(sh, x, y, w, txt, color=TEAL, size=13, n=None, align="l", h=0.32):
    return text(sh, x, y, w, h, [[(txt, {"spc": 80})]], size=size, color=color, bold=True, align=align, n=n, anchor="m")


def caption(sh, x, y, w, num, txt, size=14, n=None, h=0.34, align="l", color=MUTED):
    """IEEE-style numbered caption: bold 'Fig. 3.' / 'Table II.' then the description."""
    return text(sh, x, y, w, h, [[(num + " ", {"bold": True, "color": BLUE}), (txt, {})]], size=size, color=color, n=n,
                anchor="m", align=align)


def line(sh, x1, y1, x2, y2, color=LINE, lw=1.0, arrow=False, dash=None, n=None):
    c = sh.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash:
        etree.SubElement(ln, qn("a:prstDash")).set("val", dash)
    if arrow:
        te = etree.SubElement(ln, qn("a:tailEnd"))
        te.set("type", "triangle")
        te.set("w", "med")
        te.set("len", "med")
    return name(c, n)


def brackets(sh, x, y, w, h, color=TEAL, L=0.18, lw=2.0, n=None):
    g = sh.add_group_shape()
    pts = [((x, y + L), (x, y), (x + L, y)), ((x + w - L, y), (x + w, y), (x + w, y + L)),
           ((x + w, y + h - L), (x + w, y + h), (x + w - L, y + h)), ((x + L, y + h), (x, y + h), (x, y + h - L))]
    for a, b_, c in pts:
        fb = g.shapes.build_freeform(Inches(a[0]), Inches(a[1]), scale=1.0)
        fb.add_line_segments([(Inches(b_[0]), Inches(b_[1])), (Inches(c[0]), Inches(c[1]))], close=False)
        s = fb.convert_to_shape()
        s.fill.background()
        s.line.color.rgb = rgb(color)
        s.line.width = Pt(lw)
    return name(g, n)


def pic(sh, path, x, y, w=None, h=None, n=None):
    p = sh.add_picture(str(path), Inches(x), Inches(y), Inches(w) if w else None, Inches(h) if h else None)
    return name(p, n)


def icon(sh, A, key, color, x, y, s, n=None, ring=None, ring_fill=None):
    if ring:
        g = sh.add_group_shape()
        box(g.shapes, x, y, s, s, fill=ring_fill or PANEL, line=ring, lw=1.5, shape=MSO_SHAPE.OVAL)
        pic(g.shapes, A.icon(key, color), x + s * 0.22, y + s * 0.22, s * 0.56, s * 0.56)
        return name(g, n)
    return pic(sh, A.icon(key, color), x, y, s, s, n=n)


def chip(sh, x, y, w, h, label_, color=TEAL, size=15, fill=PANEL, n=None, bold=False, align="c", dash=None, text_color=None,
         italic=False):
    g = sh.add_group_shape()
    box(g.shapes, x, y, w, h, fill=fill, line=color, lw=1.25, radius=h / 2, dash=dash)
    text(g.shapes, x + 0.14, y, w - 0.28, h, label_, size=size, color=text_color or color, anchor="m", align=align, bold=bold,
         italic=italic)
    return name(g, n)


def eq(sh, A, key, x, y, w=None, h=None, n=None):
    nw, nh = A.eq_size[key]
    if w:
        h = w * nh / nw
    else:
        w = h * nw / nh
    return pic(sh, A.dir / f"{key}.png", x, y, w, h, n=n)


def figure(sh, A, key, x, y, w, h, n=None, pad=0.12):
    g = sh.add_group_shape()
    box(g.shapes, x, y, w, h, fill="FFFFFF", line=LINE, radius=0.08, shadow=True)
    r = A.fig_size[key]
    iw, ih = w - 2 * pad, h - 2 * pad
    fw, fh = (ih * r, ih) if iw / ih > r else (iw, iw / r)
    pic(g.shapes, A.dir / f"{key}.png", x + (w - fw) / 2, y + (h - fh) / 2, fw, fh)
    return name(g, n)


def set_cell(cell, txt, size=15, color=TEXT, bold=False, fill=None, align="l", border=LINE, italic=False):
    cell.text = ""
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    runs = [(txt, {})] if isinstance(txt, str) else txt
    for run in runs:
        t, o = (run, {}) if isinstance(run, str) else run
        r = p.add_run()
        r.text = t
        r.font.size = Pt(o.get("size", size))
        r.font.name = o.get("font", F)
        r.font.bold = o.get("bold", bold)
        r.font.italic = o.get("italic", italic)
        r.font.color.rgb = rgb(o.get("color", color))
    p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = cell.margin_right = Inches(0.1)
    cell.margin_top = cell.margin_bottom = Inches(0.02)
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = etree.SubElement(tcPr, qn(tag))
        if tag == "a:lnB":
            ln.set("w", "9525")
            etree.SubElement(etree.SubElement(ln, qn("a:solidFill")), qn("a:srgbClr")).set("val", border)
        else:
            ln.set("w", "0")
            etree.SubElement(ln, qn("a:noFill"))
    if fill:
        etree.SubElement(etree.SubElement(tcPr, qn("a:solidFill")), qn("a:srgbClr")).set("val", fill)
    else:
        etree.SubElement(tcPr, qn("a:noFill"))


def table(sh, x, y, col_w, row_h, rows, n=None, sizes=None, aligns=None, fills=None, colors=None, bolds=None):
    gf = sh.add_table(len(rows), len(col_w), Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * len(rows)))
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            hdr = i == 0
            set_cell(tbl.cell(i, j), val, size=13 if hdr else (sizes[j] if sizes else 15),
                     color=BLUE if hdr else (colors[i][j] if colors and colors[i] and colors[i][j] else TEXT),
                     bold=hdr or bool(bolds and bolds[j]), fill=(fills[i] if fills and fills[i] else None),
                     align=aligns[j] if aligns else "l", border=BLUE if hdr else LINE)
    return name(gf, n)


def style_chart(chart, vmin=None, vmax=None, gap=70, overlap=None, legend=False, cat_size=15):
    cs = chart._chartSpace
    sp = cs.find(qn("c:spPr"))
    if sp is None:
        sp = etree.Element(qn("c:spPr"))
        cs.find(qn("c:chart")).addnext(sp)
    etree.SubElement(sp, qn("a:noFill"))
    etree.SubElement(etree.SubElement(sp, qn("a:ln")), qn("a:noFill"))
    chart.font.name = F
    chart.font.size = Pt(14)
    chart.font.color.rgb = rgb(MUTED)
    chart.has_title = False
    chart.has_legend = legend
    if legend:
        chart.legend.include_in_layout = False
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.font.color.rgb = rgb(TEXT)
        chart.legend.font.size = Pt(15)
    va = chart.value_axis
    if vmin is not None:
        va.minimum_scale = vmin
    if vmax is not None:
        va.maximum_scale = vmax
    va.has_major_gridlines = False
    va.visible = False
    ca = chart.category_axis
    ca.format.line.color.rgb = rgb(SLATE)
    ca.tick_labels.font.size = Pt(cat_size)
    ca.tick_labels.font.color.rgb = rgb(TEXT)
    ca.has_major_gridlines = False
    plot = chart.plots[0]
    plot.gap_width = gap
    if overlap is not None:
        plot.overlap = overlap
    plot.has_data_labels = True
    return plot


def label_points(plot, fmt="{:.3f}", size=16, color=TEXT, bold=True):
    """Data labels as fixed text, so a comma-decimal locale (e.g. Vietnamese) still shows 0.505."""
    for ser in plot.series:
        for i, v in enumerate(ser.values):
            dl = ser.points[i].data_label
            tf = dl.text_frame
            tf.text = fmt.format(v)
            r = tf.paragraphs[0].runs[0]
            r.font.size, r.font.name, r.font.bold = Pt(size), F, bold
            r.font.color.rgb = rgb(color)
            dl.position = XL_LABEL_POSITION.OUTSIDE_END


def color_points(series, colors):
    for i, c in enumerate(colors):
        pt = series.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = rgb(c)
        pt.format.line.fill.background()


def morph(slide, dur_ms=900):
    xml = (
        '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
        '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
        f'<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
        f'xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" spd="slow" p14:dur="{dur_ms}">'
        '<p159:morph option="byObject"/></p:transition></mc:Choice>'
        '<mc:Fallback><p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow">'
        '<p:fade/></p:transition></mc:Fallback></mc:AlternateContent>')
    sld = slide._element
    clr = sld.find(qn("p:clrMapOvr"))
    (clr if clr is not None else sld.find(qn("p:cSld"))).addnext(etree.fromstring(xml))


def set_notes(slide, note: str):
    """Speaker notes; **...** is set in bold (keywords to remember)."""
    tf = slide.notes_slide.notes_text_frame
    tf.text = ""
    for i, line_ in enumerate(note.split("\n")):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        for j, part in enumerate(re.split(r"\*\*", line_)):
            if part:
                r = para.add_run()
                r.text = part
                r.font.bold = j % 2 == 1


# ---------------------------------------------------------------- deck frame on the conference template
class Deck:
    def __init__(self, A: Assets, template: Path):
        self.A = A
        self.prs = Presentation(str(template))
        self.layout = next(l for l in self.prs.slide_layouts if l.name == "Title Only")
        self.logo = self._template_logo()
        self.n = 1                                   # slide 1 is the template's own title slide

    def _template_logo(self):
        """The BAV + APEX logo picture of the template title slide, reused small in the header of content slides."""
        for sh in self.prs.slides[0].shapes:
            if sh.shape_type == 13 and sh.width / sh.height > 2.5:
                p = self.A.dir / "logo_header.png"
                p.write_bytes(sh.image.blob)
                return p
        return None

    def _footer(self, slide):
        """Clone the layout's date / footer / slide-number placeholders, the template's own footer."""
        for ph in self.layout.placeholders:
            t = ph.placeholder_format.type
            if t not in (PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.FOOTER, PP_PLACEHOLDER.SLIDE_NUMBER):
                continue
            el = copy.deepcopy(ph._element)
            slide.shapes._spTree.append(el)
            ps = el.findall(".//" + qn("a:p"))
            p = ps[0]
            for extra in ps[1:]:
                extra.getparent().remove(extra)
            for child in list(p):
                if child.tag in (qn("a:r"), qn("a:br")):
                    p.remove(child)
            fld = p.find(qn("a:fld"))
            if t == PP_PLACEHOLDER.SLIDE_NUMBER and fld is not None:
                fld.set("type", "slidenum")
                tnode = fld.find(qn("a:t"))
                tnode.text = str(self.n)
                rpr = fld.find(qn("a:rPr"))
            else:
                if fld is not None:
                    p.remove(fld)
                r = etree.SubElement(p, qn("a:r"))
                rpr = etree.SubElement(r, qn("a:rPr"))
                etree.SubElement(r, qn("a:t")).text = DATE_TEXT if t == PP_PLACEHOLDER.DATE else FOOT_TEXT
                end = p.find(qn("a:endParaRPr"))
                if end is not None:
                    p.remove(end)
                    p.append(end)
            if rpr is None:
                rpr = etree.Element(qn("a:rPr"))
                fld.insert(0, rpr)
            rpr.set("lang", "en-US")
            rpr.set("sz", "1200" if t == PP_PLACEHOLDER.SLIDE_NUMBER else "1100")
            rpr.set("b", "1" if t == PP_PLACEHOLDER.SLIDE_NUMBER else "0")
            for c in list(rpr):
                rpr.remove(c)
            etree.SubElement(etree.SubElement(rpr, qn("a:solidFill")), qn("a:srgbClr")).set("val", BLUE)
            for tag in ("a:latin", "a:cs"):
                etree.SubElement(rpr, qn(tag)).set("typeface", F)

    def slide(self, section, title, notes):
        self.n += 1
        s = self.prs.slides.add_slide(self.layout)
        sh = s.shapes
        if self.logo:
            pic(sh, self.logo, 0.45, 0.12, h=0.46, n="!!logo")
        text(sh, 2.12, 0.18, 7.4, 0.36, [[(section if section in SECTIONS else "", {"color": MAROON, "spc": 80}),
                                          ("   |   " if section in SECTIONS else "", {"color": SLATE}),
                                          (SECTION_NAMES[section], {"color": BLUE, "spc": 80})]],
             size=13, bold=True, n="!!tag", anchor="m")
        x0 = SW - 0.6 - 6 * 0.5 + 0.08
        for i, sec in enumerate(SECTIONS):
            x = x0 + i * 0.5
            text(sh, x, 0.14, 0.42, 0.24, sec, size=11, bold=sec == section, color=MAROON if sec == section else DIM,
                 align="c", n=f"!!raillbl{i}")
            box(sh, x, 0.42, 0.42, 0.06, fill="D8E0EB", line=None, radius=0.03, n=f"!!rail{i}")
        if section in SECTIONS:
            k = SECTIONS.index(section)
            box(sh, x0 + k * 0.5, 0.42, 0.42, 0.06, fill=MAROON, line=None, radius=0.03, n="!!marker")
        tp = sh.title
        tp.left, tp.top, tp.width, tp.height = Inches(0.6), Inches(0.62), Inches(12.13), Inches(1.15)
        tp.name = "!!title"
        tf = tp.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.BOTTOM
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        lines = title.split("\v")                    # "\v" marks a deliberate two-line title
        size = 31 if max(map(len, lines)) <= 58 else 28
        for i, ln in enumerate(lines):
            para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            para.alignment = PP_ALIGN.LEFT
            para.line_spacing = 0.92
            _runs_into(para, [ln], size, NAVY, F, True, False)
        self._footer(s)
        set_notes(s, notes)
        morph(s)
        return s, sh


# ---------------------------------------------------------------- slides
def build(A: Assets, template: Path) -> Presentation:
    D = Deck(A, template)
    Y0 = 2.0

    # 1 ── title: the template's own title slide, with the paper -------------------------------------------------
    s = D.prs.slides[0]
    sh = s.shapes
    text(sh, 0.9, 1.45, 11.55, 1.7, "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in "
         "MQTT-Based IoT Gateways", size=34, bold=True, color=NAVY, align="c", anchor="m", spacing=0.95, n="!!title")
    line(sh, 5.17, 3.33, 8.17, 3.33, color=MAROON, lw=1.5)
    text(sh, 0.9, 3.5, 11.55, 0.8, ["Nam-Khanh Nguyen, Son-Truong-Giang Nguyen, Tri-Dung Nguyen, Duc-Lam Vu,",
                                    "Trong-Hoang-Dat Nguyen, Anh-Nhat Nguyen, Thanh-Tuan Nguyen, Minh-Tri Luu"],
         size=17, color=TEXT, align="c", para_after=3)
    text(sh, 0.9, 4.4, 11.55, 0.4, "Faculty of Information Assurance, FPT University, Hanoi, Vietnam", size=16, italic=True,
         color=MUTED, align="c")
    chip(sh, 4.42, 5.05, 4.5, 0.5, [[("Presenter:  ", {"color": MUTED}), ("Nam-Khanh Nguyen", {"color": NAVY, "bold": True})]],
         color=BLUE, size=16)
    text(sh, 0.9, 5.8, 11.55, 0.4, [[("PP-FedData", {"bold": True, "color": BLUE}),
                                     ("  ·  federated synthetic MQTT traffic under differential privacy and SecAgg+",
                                      {"color": MUTED, "italic": True})]], size=15, align="c")
    set_notes(s, NOTES[1])
    morph(s)

    # 2 ── table of contents -----------------------------------------------------------------------------------
    s, sh = D.slide("TOC", "Table of contents", NOTES[2])
    toc = [("I", "Introduction", "the problem, four research questions, contributions", "3–4"),
           ("II", "Related Work", "privacy in FL, synthetic data for IDS, the research gap", "5–6"),
           ("III", "System Model and Methodology", "architecture, releases, accounting, noise sharing", "7–10"),
           ("IV", "Experimental Setup", "dataset, protocols and the decision rule", "11–12"),
           ("V", "Results and Discussion", "RQ1–RQ4, discussion and limitations", "13–19"),
           ("VI", "Conclusion", "findings and future work", "20"),
           ("", "References", "", "21")]
    for i, (num, nm, desc, rng) in enumerate(toc):
        y = Y0 - 0.05 + i * 0.68
        g = sh.add_group_shape()
        card(g.shapes, 0.6, y, 12.13, 0.58, fill=PANEL if num else PANEL2)
        if num:
            box(g.shapes, 0.78, y + 0.07, 0.62, 0.44, fill=TEAL_L, line=BLUE, lw=1.0, radius=0.22)
            text(g.shapes, 0.78, y + 0.07, 0.62, 0.44, num, size=16, bold=True, color=MAROON, align="c", anchor="m")
        text(g.shapes, 1.65, y, 4.6, 0.58, nm, size=19, bold=True, color=NAVY, anchor="m")
        text(g.shapes, 6.2, y, 4.6, 0.58, desc, size=15, color=MUTED, anchor="m")
        text(g.shapes, 10.9, y, 1.65, 0.58, [[("Slides " if "–" in rng else "Slide ", {"color": DIM, "size": 13}),
                                              (rng, {"bold": True})]], size=16, color=BLUE, align="r", anchor="m")
        name(g, f"toc{i}")

    # 3 ── motivation --------------------------------------------------------------------------------------------
    s, sh = D.slide("I", "Rare attacks are scattered,\vand each protection answers a different threat", NOTES[3])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 6.1, 4.05)
    caption(g.shapes, 0.85, Y0 + 0.08, 5.7, Num.f(), "Illustrative non-IID split over five gateways (schematic)")
    icon(g.shapes, A, "broadcast", NAVY, 0.88, Y0 + 0.55, 0.45)
    text(g.shapes, 1.45, Y0 + 0.5, 4.2, 0.55, [[("MQTT broker", {"bold": True}), ("  under DoS / DDoS [1]", {"color": MUTED})]],
         size=18, anchor="m")
    for xx in (5.55, 5.9, 6.25):
        icon(g.shapes, A, "bolt", ROSE, xx, Y0 + 0.6, 0.32)
    shares = [[50, 34, 6, 0, 6, 4], [62, 30, 0, 8, 0, 0], [40, 44, 8, 2, 0, 6], [70, 26, 0, 0, 4, 0], [55, 35, 3, 4, 3, 0]]
    cols = [SLATE, "6B7F9C", AMBER, "D97706", "F59E0B", "FBBF24"]
    for k, row in enumerate(shares):
        y = Y0 + 1.25 + k * 0.45
        text(g.shapes, 0.85, y, 0.9, 0.34, f"GW {k + 1}", size=16, bold=True, color=BLUE, anchor="m")
        x = 1.72
        for v, c in zip(row, cols):
            if v:
                wv = 4.45 * v / 100
                box(g.shapes, x, y + 0.05, wv - 0.02, 0.24, fill=c, line=None, radius=0.03)
                x += wv
        missing = sum(1 for v in row[2:] if v == 0)
        text(g.shapes, 6.22, y, 0.45, 0.34, f"−{missing}" if missing else "", size=15, bold=True, color=AMBER, anchor="m")
    text(g.shapes, 0.85, Y0 + 3.5, 5.7, 0.45, [[("■ ", {"color": SLATE}), ("common   ", {}), ("■ ", {"color": AMBER}),
                                               ("rare attacks   ", {}), ("−n ", {"color": AMBER, "bold": True}),
                                               ("rare classes missing (non-IID)", {})]], size=14, color=MUTED)
    name(g, "b1_gateways")
    g = sh.add_group_shape()
    box(g.shapes, 6.95, Y0, 5.78, 1.2, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
    icon(g.shapes, A, "warn", AMBER, 7.15, Y0 + 0.33, 0.52)
    text(g.shapes, 7.85, Y0 + 0.05, 4.8, 1.1, [[("FL keeps traffic local [2]", {"bold": True}),
                                                (" — but shared gradients can still reveal training records [3].", {})]],
         size=17, anchor="m")
    name(g, "b2_flleak")
    for i, (title, body, ic, col, light) in enumerate([
        ("Threat 1 · the server inspects each update", "SecAgg+ hides each gateway's update; the server learns only "
         "the sum [5], [6].", "secagg", VIOLET, VIOLET_L),
        ("Threat 2 · the released sum reveals a record", "DP bounds what the sum, and any model or synthetic data from "
         "it, reveals about one record [7].", "shieldlock", BLUE, TEAL_L)]):
        y = Y0 + 1.4 + i * 1.35
        g = sh.add_group_shape()
        card(g.shapes, 6.95, y, 5.78, 1.22)
        icon(g.shapes, A, ic, col, 7.13, y + 0.24, 0.74, ring=col, ring_fill=light)
        text(g.shapes, 8.05, y + 0.1, 4.55, 0.38, title, size=17, bold=True, color=col)
        text(g.shapes, 8.05, y + 0.47, 4.55, 0.72, body, size=15, color=MUTED)
        name(g, f"b{3 + i}_threat{i}")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 6.2, 12.13, 0.62, fill=TEAL_L, line=None)
    brackets(g.shapes, 0.6, 6.2, 12.13, 0.62, L=0.15)
    icon(g.shapes, A, "key", BLUE, 0.85, 6.31, 0.4)
    text(g.shapes, 1.4, 6.2, 11.2, 0.62, [[("Count tables are sums over records — exactly what secure aggregation computes.",
                                           {"bold": True, "color": NAVY})]], size=18, anchor="m")
    name(g, "b5_insight")

    # 4 ── RQs ---------------------------------------------------------------------------------------------------
    s, sh = D.slide("I", "Four research questions, no new synthesis algorithm", NOTES[4])
    rqs = [("RQ1", "Utility", "Synthetic data when raw traffic cannot be pooled — and when it can", "V-A"),
           ("RQ2", "Generators", "FedDP-Marginal vs a federated CVAE (DP-SGD) at the same (ε, δ)", "V-B"),
           ("RQ3", "Protection", "Cost and protection of DP, SecAgg+ and both, by unit and honest gateways", "V-C"),
           ("RQ4", "Choice", "The configuration that fits trust, privacy and bandwidth needs", "V-D")]
    for i, (code, lab, body, sec) in enumerate(rqs):
        x = 0.6 + i * 3.095
        g = sh.add_group_shape()
        card(g.shapes, x, Y0, 2.85, 2.35)
        text(g.shapes, x + 0.22, Y0 + 0.1, 1.4, 0.5, code, size=26, bold=True, color=BLUE)
        text(g.shapes, x + 1.6, Y0 + 0.16, 1.05, 0.4, f"§{sec}", size=14, italic=True, color=DIM, align="r")
        text(g.shapes, x + 0.22, Y0 + 0.62, 2.45, 0.4, lab, size=20, bold=True, color=NAVY)
        text(g.shapes, x + 0.22, Y0 + 1.05, 2.45, 1.28, body, size=17, color=MUTED)
        name(g, "b1_rq%d" % i)
    label(sh, 0.6, 4.6, 4, "OUR CONTRIBUTIONS", n="b3_contrhdr", size=14, color=MAROON)
    chip(sh, 7.83, 4.55, 4.9, 0.44, "✕  Not claimed: a new synthesis algorithm", color=AMBER, size=16, bold=True,
         dash="dash", fill=AMBER_L, n="b2_notclaimed")
    contrib = [("secagg", "Three-release protocol", "Skellam noise shares summed by Flower's SecAgg+; exact ε for any "
                "number of honest gateways"),
               ("chart", "Controlled comparison", "Same partitions, budgets, SecAgg+ and evaluation as a federated CVAE"),
               ("funnel", "Configuration guide", "Filters by trust, ε, bandwidth and priority; picks from the Pareto front")]
    for i, (ic, t, body) in enumerate(contrib):
        x = 0.6 + i * 4.11
        g = sh.add_group_shape()
        card(g.shapes, x, 5.1, 3.91, 1.75)
        icon(g.shapes, A, ic, BLUE, x + 0.2, 5.28, 0.62, ring=BLUE, ring_fill=TEAL_L)
        text(g.shapes, x + 0.98, 5.22, 2.85, 0.4, t, size=18, bold=True, color=NAVY)
        text(g.shapes, x + 0.98, 5.62, 2.85, 1.2, body, size=16, color=MUTED)
        name(g, "b3_contr%d" % i)

    # 5 ── related work (privacy in FL + synthetic data) ------------------------------------------------------------
    s, sh = D.slide("II", "Privacy tools for FL, and synthetic data for intrusion detection", NOTES[5])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 6.05, 4.85)
    caption(g.shapes, 0.82, Y0 + 0.08, 5.7, Num.f(), "Privacy protections in FL [4]–[7], [16], [17]")
    text(g.shapes, 0.82, Y0 + 0.5, 1.75, 0.38, [[("Survey [4]:", {"bold": True})]], size=14, anchor="m")
    x = 2.2
    for lab in ("DP", "HE", "MPC", "TEE", "Blockchain"):
        w = 0.4 + 0.1 * len(lab)
        on = lab == "DP"
        chip(g.shapes, x, Y0 + 0.5, w, 0.36, lab, color=BLUE if on else LINE, text_color=BLUE if on else DIM, size=13, bold=on,
             fill=TEAL_L if on else PANEL)
        if lab in ("MPC", "TEE", "Blockchain"):
            line(g.shapes, x + 0.1, Y0 + 0.68, x + w - 0.1, Y0 + 0.68, color=ROSE, lw=1.25)
        x += w + 0.08
    text(g.shapes, 0.82, Y0 + 0.9, 5.7, 0.32, "MPC, TEE and blockchain are too heavy for gateways", size=13, italic=True,
         color=DIM)
    cx, cy, d, ov = 1.0, Y0 + 1.28, 2.75, 1.05
    box(g.shapes, cx, cy, d, d, fill=BLUE, alpha=0.10, line=BLUE, lw=1.5, shape=MSO_SHAPE.OVAL)
    text(g.shapes, cx + 0.3, cy + 0.6, d - ov - 0.35, 1.6,
         [[("Differential", {"bold": True, "size": 17, "color": BLUE})], [("privacy [7]", {"bold": True, "size": 17, "color": BLUE})],
          [("DP-SGD [12]", {})], [("RDP [21]", {})]], size=14, para_after=1)
    sx = cx + d - ov
    box(g.shapes, sx, cy, d, d, fill=VIOLET, alpha=0.10, line=VIOLET, lw=1.5, shape=MSO_SHAPE.OVAL)
    text(g.shapes, sx + ov + 0.1, cy + 0.6, d - ov - 0.25, 1.6,
         [[("Secure", {"bold": True, "size": 17, "color": VIOLET})], [("aggregation", {"bold": True, "size": 17, "color": VIOLET})],
          [("SecAgg [5], [6]", {})], [("sum only, no noise", {"italic": True, "color": MUTED})]], size=14, para_after=1)
    text(g.shapes, sx + 0.02, cy + 0.85, ov - 0.04, 1.05, [[("Distributed", {"bold": True})], [("DP", {"bold": True})],
                                                          [("[16], [17]", {"color": MUTED, "size": 12})]],
         size=14, align="c", anchor="m", color=NAVY)
    box(g.shapes, 0.82, Y0 + 4.1, 5.6, 0.62, fill=TEAL_L, line=BLUE, lw=1.0)
    text(g.shapes, 0.98, Y0 + 4.1, 5.35, 0.62, [[("Client-side DP:", {"bold": True, "color": BLUE}),
                                                (" each gateway's release is DP by itself — not classical local DP", {})]],
         size=14, anchor="m")
    name(g, "b1_privacy")
    for i, (title, col, light, items, gap) in enumerate([
        ("Synthetic data for IDS", ROSE, ROSE_L,
         [("SMOTE [22]", "interpolates minority records — needs them pooled"),
          ("GAN · VAE [8]–[11]", "fill missing attacks; rebalancing")],
         "Gap: generator updates are not securely aggregated"),
        ("Marginal-based private synthesis", BLUE, TEAL_L,
         [("PrivBayes, MST, AIM [13]–[15]", "noisy count tables, no backpropagation"),
          ("FLAIM [18] · CaPS [19]", "federated / DP-in-MPC marginal synthesis")],
         "Gap: evaluated mainly on general tabular data")]):
        y = Y0 + i * 2.5
        g = sh.add_group_shape()
        card(g.shapes, 6.9, y, 5.83, 2.35)
        text(g.shapes, 7.12, y + 0.08, 5.4, 0.42, title, size=19, bold=True, color=col)
        for j, (k, v) in enumerate(items):
            yy = y + 0.55 + j * 0.56
            text(g.shapes, 7.12, yy, 5.45, 0.52, [[(k, {"bold": True, "color": NAVY})], [(v, {"color": MUTED, "size": 14})]],
                 size=15)
        box(g.shapes, 7.12, y + 1.74, 5.4, 0.46, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
        text(g.shapes, 7.28, y + 1.74, 5.15, 0.46, gap, size=14, bold=True, color=AMBER, anchor="m")
        name(g, f"b{2 + i}_syn{i}")

    # 6 ── research gap ------------------------------------------------------------------------------------------
    s, sh = D.slide("II", "No prior study combines these on IoT-MQTT traffic", NOTES[6])
    Y_, X_, O_ = ("✓", {"color": GREEN, "font": SYM, "bold": True}), ("✗", {"color": "C9A3AF", "font": SYM}), \
        ("◐", {"color": AMBER, "font": SYM})
    mp = {"Y": Y_, "X": X_, "O": O_}
    hdr = ["Work", "FL", "IoT", "Syn.", "DP", "SA", "Marg.", "D-DP", "IDS"]
    data = [("Hamouda et al. [9]", "YYYOXXXY"), ("Yao et al. [10]", "YYYYOXXY"), ("Shettar et al. [11]", "YYYYXXXY"),
            ("FLAIM [18]", "YXYYYYXX"), ("CaPS [19]", "XXYYYYXX"), ("PP-FedData", "YYYYYYYY")]
    rows = [hdr] + [[nm if nm != "PP-FedData" else [(nm, {"color": BLUE, "bold": True})]] + [[mp[c]] for c in v]
                    for nm, v in data]
    box(sh, 0.6, Y0, 7.75, 4.38, fill=PANEL, line=LINE, shadow=True, n="tablecard")
    caption(sh, 0.78, Y0 + 0.04, 7.4, Num.t(), "Comparison with the closest related work", n="tablecap")
    table(sh, 0.68, Y0 + 0.4, [2.4, 0.6, 0.62, 0.66, 0.6, 0.6, 0.8, 0.74, 0.6], 0.55, rows, n="gaptable",
          sizes=[16] + [20] * 8, aligns=["l"] + ["c"] * 8, fills=[None] * 6 + [TEAL_L])
    brackets(sh, 0.62, Y0 + 0.4 + 6 * 0.55 - 0.02, 7.71, 0.59, n="b1_ourrow")
    text(sh, 0.6, 6.45, 7.75, 0.4, [[("SA", {"bold": True, "color": TEXT}), (" secure aggregation or MPC   ", {}),
                                     ("Marg.", {"bold": True, "color": TEXT}), (" marginal DP synthesis   ", {}),
                                     ("D-DP", {"bold": True, "color": TEXT}), (" distributed DP   ", {}),
                                     ("◐", {"color": AMBER, "font": SYM}), (" partly", {})]], size=13, color=MUTED)
    gaps = [("(i)", "Marginal generator on IoT-MQTT traffic, judged by rare-class detection"),
            ("(ii)", "Fair comparison with a federated deep generator under identical conditions"),
            ("(iii)", "Distributed discrete DP + working SecAgg+, ε for every number of honest gateways")]
    for i, (k, v) in enumerate(gaps):
        y = Y0 + i * 1.32
        g = sh.add_group_shape()
        card(g.shapes, 8.6, y, 4.13, 1.2)
        text(g.shapes, 8.78, y, 0.75, 1.2, k, size=22, bold=True, color=MAROON, anchor="m")
        text(g.shapes, 9.55, y, 3.08, 1.2, v, size=15, color=TEXT, anchor="m")
        name(g, f"b2_gap{i}")
    text(sh, 8.6, 6.05, 4.13, 0.7, "Non-systematic search; to the best of our knowledge.", size=14, italic=True, color=DIM,
         n="b2_caveat")

    # 7 ── architecture --------------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Gateways keep raw traffic, the server sees only protected releases", NOTES[7])
    figure(sh, A, "fig1_architecture", 0.6, 1.95, 12.13, 3.5, n="b1_fig1")
    caption(sh, 0.6, 5.5, 12.13, Num.f(), "PP-FedData architecture (paper Fig. 1). Arrows are drawn from Gateway 2 only; "
            "every gateway sends the same way.", n="b1_cap", size=14)
    facts = [("PARTITION", [[("K = 5, Dirichlet α", {}), ("dir", {"sub": True}), (" = 0.5 [23]", {})]], BLUE),
             ("SERVER", "honest-but-curious: follows the protocol, inspects all", VIOLET),
             ("OUT OF SCOPE", "poisoning and Byzantine gateways", AMBER),
             ("OUTSIDE ε", "labels, class quotas, preprocessing statistics", MAROON)]
    for i, (k, v, c) in enumerate(facts):
        x = 0.6 + i * 3.06
        g = sh.add_group_shape()
        card(g.shapes, x, 5.95, 2.95, 0.92)
        label(g.shapes, x + 0.18, 6.0, 2.6, k, color=c, size=12)
        text(g.shapes, x + 0.18, 6.3, 2.65, 0.55, v, size=14, color=TEXT)
        name(g, f"b2_fact{i}")

    # 8 ── three releases ----------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Three noisy releases build one Chow–Liu tree", NOTES[8])
    figure(sh, A, "Fig2", 0.6, 1.95, 7.25, 3.72, n="b1_fig2")
    caption(sh, 0.6, 5.7, 7.25, Num.f(), "Three-release protocol of FedDP-Marginal (paper Fig. 2)", n="b1_fig2cap")
    for i, (big, small) in enumerate([("37", "attributes"), ("64", "fine bins"), ("666", "pairs")]):
        x = 0.6 + i * 2.45
        g = sh.add_group_shape()
        card(g.shapes, x, 6.14, 2.35, 0.72)
        text(g.shapes, x + 0.15, 6.14, 1.0, 0.72, big, size=24, bold=True, color=BLUE, anchor="m")
        text(g.shapes, x + 1.15, 6.14, 1.15, 0.72, small, size=15, color=MUTED, anchor="m")
        name(g, f"b1_stat{i}")
    g = sh.add_group_shape()
    card(g.shapes, 8.1, 1.95, 4.63, 1.5)
    label(g.shapes, 8.3, 2.03, 4.2, "RELEASE 2 → ONE TREE [20]")
    eq(g.shapes, A, "eq2", 8.35, 2.45, w=3.9)
    name(g, "b1_eq2")
    g = sh.add_group_shape()
    card(g.shapes, 8.1, 3.6, 4.63, 1.5)
    label(g.shapes, 8.3, 3.68, 4.2, "SAMPLE ROOT → LEAVES, PER CLASS")
    eq(g.shapes, A, "eq3", 8.3, 4.15, w=4.25)
    brackets(g.shapes, 8.1, 3.6, 4.63, 1.5, L=0.15)
    name(g, "b2_eq3")
    g = sh.add_group_shape()
    box(g.shapes, 8.1, 5.25, 4.63, 1.6, fill=GREEN_L, line=GREEN, lw=1.0)
    icon(g.shapes, A, "sliders", GREEN, 8.28, 5.42, 0.44)
    text(g.shapes, 8.85, 5.33, 3.8, 0.4, "MGr post-processing", size=18, bold=True, color=GREEN)
    text(g.shapes, 8.85, 5.73, 3.8, 1.1, [[("Fuses the noisy marginals and refits the edge tables: post-processing, so ", {}),
                                           ("no extra ε", {"bold": True, "color": GREEN}), (".", {})]], size=15, color=TEXT)
    name(g, "b3_mgr")

    # 9 ── accounting ---------------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Exact accounting: sensitivity, Rényi bound, conversion", NOTES[9])
    steps = [("1", "Sensitivity", [[("One packet adds one count to one cell of each table it touches; M", {}),
                                    ("r", {"sub": True}), (" = 37, 666, 37 tables; a unit of m packets multiplies both.", {})]],
              "eq4", 3.7),
             ("2", "Skellam RDP bound", "Zero-mean integer noise, closed under summation; bound per release "
              "[17, Cor. 3.6].", "eq5", 6.2),
             ("3", "Convert to (ε, δ)", "RDP adds up over the three releases [21], then converts to (ε, δ) [24].", "eq6", 5.6)]
    for i, (num, t, body, key, ew) in enumerate(steps):
        y = Y0 + i * 1.47
        g = sh.add_group_shape()
        card(g.shapes, 0.6, y, 12.13, 1.33)
        box(g.shapes, 0.8, y + 0.36, 0.6, 0.6, fill=TEAL_L, line=BLUE, lw=1.25, shape=MSO_SHAPE.OVAL)
        text(g.shapes, 0.8, y + 0.36, 0.6, 0.6, num, size=20, bold=True, color=MAROON, align="c", anchor="m")
        text(g.shapes, 1.6, y + 0.1, 4.6, 0.42, t, size=20, bold=True, color=NAVY)
        text(g.shapes, 1.6, y + 0.52, 4.55, 0.8, body, size=15, color=MUTED)
        nw, nh = A.eq_size[key]
        w = min(ew, 6.15)
        h = w * nh / nw
        eq(g.shapes, A, key, 6.4 + (6.15 - w) / 2, y + (1.33 - h) / 2, w=w)
        name(g, f"b{i + 1}_step{i}")
    text(sh, 0.6, 6.42, 2.6, 0.44, "Chosen on validation:", size=16, bold=True, anchor="m", n="b4_valhdr")
    for i, (e, bins) in enumerate([("1", "16"), ("5", "16"), ("10", "8")]):
        chip(sh, 3.2 + i * 3.2, 6.42, 3.05, 0.44, [[(f"ε = {e}", {"color": BLUE, "bold": True}),
                                                   (f"  →  {bins} coarse bins", {"color": TEXT})]],
             color=BLUE, size=16, fill=PANEL, n=f"b4_val{i}")

    # 10 ── noise sharing -----------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Integer noise is split across gateways; the CVAE baseline cannot do this", NOTES[10])
    g = sh.add_group_shape()
    for k in range(5):
        y = Y0 + 0.05 + k * 0.76
        card(g.shapes, 0.6, y, 2.2, 0.64)
        icon(g.shapes, A, "gateway", BLUE, 0.73, y + 0.12, 0.4)
        text(g.shapes, 1.2, y, 1.55, 0.64, [[(f"GW {k + 1}", {"bold": True})], [("x + ξ", {"color": BLUE, "italic": True})]],
             size=15, anchor="m")
        line(g.shapes, 2.8, y + 0.32, 3.7, 3.85, color=BLUE, lw=1.5, arrow=True)
    name(g, "b1_gws")
    g = sh.add_group_shape()
    box(g.shapes, 3.72, 3.07, 1.95, 1.56, fill=VIOLET_L, line=VIOLET, lw=1.5, shape=MSO_SHAPE.HEXAGON, shadow=True)
    icon(g.shapes, A, "secagg", VIOLET, 4.42, 3.2, 0.55)
    text(g.shapes, 3.72, 3.77, 1.95, 0.75, [[("SecAgg+", {"bold": True, "size": 17, "color": NAVY})],
                                           [("mod 2³²", {"color": VIOLET, "size": 15, "italic": True})]], align="c")
    line(g.shapes, 5.67, 3.85, 6.18, 3.85, color=VIOLET, lw=1.75, arrow=True)
    card(g.shapes, 6.22, 3.15, 1.4, 1.4)
    icon(g.shapes, A, "cpu", NAVY, 6.65, 3.25, 0.52)
    text(g.shapes, 6.22, 3.79, 1.4, 0.72, [[("Server", {"bold": True})], [("sees S only", {"color": MUTED, "size": 13})]],
         size=15, align="c")
    name(g, "b1_agg")
    g = sh.add_group_shape()
    card(g.shapes, 3.1, Y0 + 0.05, 4.52, 0.92)
    text(g.shapes, 3.27, Y0 + 0.05, 1.75, 0.92, "Each gateway adds its share", size=15, color=MUTED, anchor="m")
    eq(g.shapes, A, "eqnoise", 5.05, Y0 + 0.28, h=0.46)
    name(g, "b1_noise")
    g = sh.add_group_shape()
    card(g.shapes, 3.1, 4.82, 4.52, 0.92)
    eq(g.shapes, A, "eq7", 3.3, 5.0, h=0.58)
    name(g, "b1_eq7")
    caption(sh, 0.6, 5.8, 7.02, Num.f(), "Noise sharing through SecAgg+ (FedDP-Marginal, default t = K)", n="b1_cap")
    chip(sh, 0.6, 6.28, 7.02, 0.52, [[("MGl", {"color": LBLUE, "bold": True}),
                                      ("  client-side: every gateway adds the full μ → the sum carries Kμ", {"color": TEXT})]],
         color=LBLUE, size=16, align="l", n="b2_mgl")
    g = sh.add_group_shape()
    card(g.shapes, 7.9, Y0 + 0.05, 4.83, 4.8)
    text(g.shapes, 8.12, Y0 + 0.17, 4.4, 0.45, "Federated CVAE baseline", size=21, bold=True, color=ROSE)
    cv = [("B3", "FedAvg · 30 rounds × 2 local epochs"), ("M1", "DP-SGD: noise at every local step"),
          ("M2", "SecAgg+ on the weights"), ("M3", "M1 + M2")]
    for i, (k, v) in enumerate(cv):
        y = Y0 + 0.8 + i * 0.68
        box(g.shapes, 8.12, y, 0.7, 0.52, fill=ROSE_L, line=ROSE, lw=1.0, radius=0.08)
        text(g.shapes, 8.12, y, 0.7, 0.52, k, size=16, bold=True, color=ROSE, align="c", anchor="m")
        text(g.shapes, 9.0, y, 3.6, 0.52, v, size=17, anchor="m")
    box(g.shapes, 8.12, Y0 + 3.6, 4.4, 1.05, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
    text(g.shapes, 8.3, Y0 + 3.6, 4.1, 1.05, [[("Noise lives inside each gateway's training", {"color": TEXT})],
                                              [("→ client-side DP only, even with SecAgg+", {"color": AMBER, "bold": True})]],
         size=16, anchor="m")
    name(g, "b3_cvae")

    # 11 ── data -------------------------------------------------------------------------------------------------
    s, sh = D.slide("IV", "39 million packets, six classes, 60:1 training imbalance", NOTES[11])
    text(sh, 0.6, 1.8, 6.0, 1.0, "39,000,601", size=62, bold=True, color=BLUE, n="bigstat")
    text(sh, 0.6, 2.8, 6.2, 0.4, "raw packets in DoS/DDoS-MQTT-IoT [1]", size=15, italic=True, color=MUTED, n="bigstatlbl")
    g = sh.add_group_shape()
    for i, c in enumerate(["Export settings reproduce 47/48 captures", "Identifiers removed · p = 59 features",
                           "No single column above macro-F1 0.9"]):
        y = 1.95 + i * 0.44
        text(g.shapes, 7.0, y, 0.35, 0.4, "✓", size=17, font=SYM, color=GREEN, bold=True)
        text(g.shapes, 7.38, y, 5.35, 0.4, c, size=17, color=TEXT)
    name(g, "b2_checks")
    shares = [("NORMAL", 63.99, SLATE), ("BCF", 31.49, "6B7F9C"), ("DELAYED", 1.54, AMBER), ("SYN", 1.54, "D97706"),
              ("INVALID", 0.74, "F59E0B"), ("WILL", 0.69, "FBBF24")]
    g = sh.add_group_shape()
    x = 0.6
    for nm, v, c in shares:
        w = 12.13 * v / 100
        box(g.shapes, x, 3.4, max(w - 0.02, 0.04), 0.58, fill=c, line=None, radius=0.03)
        if v > 10:
            text(g.shapes, x + 0.18, 3.4, w - 0.3, 0.58, [[(nm, {"bold": True}), (f"   {v:.1f}%", {})]], size=17,
                 color="FFFFFF", anchor="m")
        x += w
    line(g.shapes, 12.73 - 0.545, 4.05, 12.73, 4.05, color=AMBER, lw=1.5)
    caption(g.shapes, 0.6, 4.06, 6.0, Num.f(), "Class shares of the 39,000,601 raw packets", size=14)
    text(g.shapes, 6.6, 4.06, 6.13, 0.34, "4 rare classes: DELAYED · SYN · INVALID · WILL = 4.5%", size=15, bold=True,
         color=AMBER, align="r", anchor="m")
    name(g, "b1w_share")
    g = sh.add_group_shape()
    card(g.shapes, 0.6, 4.6, 6.3, 2.27)
    label(g.shapes, 0.8, 4.68, 2.4, "TRAIN", color=MAROON)
    text(g.shapes, 0.8, 5.0, 2.4, 0.6, "88,500", size=34, bold=True, color=NAVY)
    text(g.shapes, 0.8, 5.65, 2.2, 1.15, "rows; NORMAL 60,000 down to WILL 1,000", size=15, color=MUTED)
    caption(g.shapes, 3.0, 4.66, 2.6, Num.f(), "Training quota per class", size=13, h=0.3)
    cd = CategoryChartData()
    cd.categories = ["NORM", "BCF", "DEL", "SYN", "INV", "WILL"]
    cd.add_series("train", (60000, 20000, 3000, 3000, 1500, 1000))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(3.0), Inches(4.95), Inches(3.8), Inches(1.88), cd)
    plot = style_chart(gf.chart, vmin=0, vmax=72000, gap=40, cat_size=12)
    color_points(plot.series[0], [SLATE, "6B7F9C", AMBER, "D97706", "F59E0B", "FBBF24"])
    label_points(plot, "{:,.0f}", size=12)
    chip(g.shapes, 5.62, 5.05, 1.15, 0.38, "60 : 1", color=AMBER, size=15, bold=True, fill=AMBER_L)
    name(g, "b3_train")
    for i, (t, big, body) in enumerate([("VALIDATION", "12,000", "2,000 per class; all tuning and selection"),
                                        ("TEST", "30,000", "5,000 per class, 11 capture groups, used once")]):
        x = 7.1 + i * 2.87
        g = sh.add_group_shape()
        card(g.shapes, x, 4.6, 2.76, 2.27)
        if i == 1:
            brackets(g.shapes, x, 4.6, 2.76, 2.27, L=0.15)
        label(g.shapes, x + 0.2, 4.68, 2.4, t, color=MAROON)
        text(g.shapes, x + 0.2, 5.0, 2.4, 0.6, big, size=34, bold=True, color=NAVY)
        text(g.shapes, x + 0.2, 5.65, 2.4, 1.15, body, size=15, color=MUTED)
        name(g, f"b3_split{i}")

    # 12 ── protocols and decision rule ---------------------------------------------------------------------------
    s, sh = D.slide("IV", "Every comparison uses one test set and one decision rule", NOTES[12])
    protos = [("TRTR", "pooled real data: the references", ["R", "R", "R"]),
              ("TSTR", "only 5,000 synthetic rows per class", ["S", "S", "S"]),
              ("TAug", "pooled real data + synthetic rows", ["R", "R", "S"]),
              ("Local aug.", "a gateway tops up the classes it lacks", ["L", "S", "S"])]
    cmap = {"R": SLATE, "S": BLUE, "L": LBLUE}
    for i, (t, body, stack) in enumerate(protos):
        x = 0.6 + i * 3.095
        g = sh.add_group_shape()
        card(g.shapes, x, Y0, 2.85, 2.1)
        for j, c in enumerate(stack):
            box(g.shapes, x + 0.25, Y0 + 0.22 + j * 0.2, 0.8, 0.14, fill=cmap[c], line=None, radius=0.02)
        line(g.shapes, x + 1.17, Y0 + 0.45, x + 1.62, Y0 + 0.45, color=DIM, lw=1.5, arrow=True)
        icon(g.shapes, A, "pulse", NAVY, x + 1.72, Y0 + 0.2, 0.5)
        text(g.shapes, x + 2.25, Y0 + 0.25, 0.55, 0.4, "IDS", size=13, bold=True, color=MUTED, anchor="m")
        text(g.shapes, x + 0.25, Y0 + 0.88, 2.45, 0.45, t, size=22, bold=True, color=BLUE if i else NAVY)
        text(g.shapes, x + 0.25, Y0 + 1.33, 2.5, 0.75, body, size=15, color=MUTED)
        name(g, f"b1_proto{i}")
    text(sh, 0.6, 4.14, 12.13, 0.36, [[(Num.f() + " ", {"bold": True, "color": BLUE}), ("Four evaluation protocols    ", {}),
                                       ("■ ", {"color": SLATE}), ("real   ", {}), ("■ ", {"color": BLUE}), ("synthetic   ", {}),
                                       ("■ ", {"color": LBLUE}), ("one gateway's rows    IDS = random forest or MLP", {})]],
         size=14, color=MUTED, n="b1_legend", anchor="m")
    g = sh.add_group_shape()
    card(g.shapes, 0.6, 4.6, 7.35, 2.27, fill=TEAL_L, line=BLUE)
    brackets(g.shapes, 0.6, 4.6, 7.35, 2.27)
    label(g.shapes, 0.85, 4.7, 6.8, "DECISION RULE · A BEATS B ONLY IF", color=MAROON)
    eq(g.shapes, A, "eq9", 0.95, 5.13, w=6.6)
    text(g.shapes, 0.85, 5.75, 6.95, 1.05, [[("3 seeds · 1,000 paired bootstrap resamples · otherwise ", {}),
                                             ("no effect", {"bold": True})],
                                            [("Every verdict repeated over whole TCP streams", {"color": BLUE, "italic": True})]],
         size=16, color=TEXT, para_after=3)
    name(g, "b2_rule")
    g = sh.add_group_shape()
    card(g.shapes, 8.2, 4.6, 4.53, 2.27)
    label(g.shapes, 8.4, 4.68, 4.2, "CONFIG NAMES · MG = FedDP-MARGINAL", color=MAROON)
    dec = [("B0 · B1a · B1b", "pooled real data", NAVY), ("B3 · M1–M3", "federated CVAE", ROSE),
           ("MGs · MGr", "MG, shared noise", BLUE), ("MGl", "MG, client-side DP", LBLUE), ("FedMLP", "detector trained by FL", MUTED)]
    for i, (k, v, c) in enumerate(dec):
        y = 5.03 + i * 0.36
        text(g.shapes, 8.4, y, 1.75, 0.36, k, size=15, bold=True, color=c, anchor="m")
        text(g.shapes, 10.15, y, 2.5, 0.36, v, size=15, color=MUTED, anchor="m")
    name(g, "b3_decoder")

    # 13 ── RQ1 pooled -------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ1: With pooled real data, synthetic rows add almost nothing", NOTES[13])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 6.65, 4.88)
    caption(g.shapes, 0.85, Y0 + 0.08, 6.2, Num.f(), "Test macro-F1, random forest, no DP")
    cd = CategoryChartData()
    cd.categories = ["B1b · SMOTE (real)", "B1a · weights (real)", "MG · synthetic only", "B0 · imbalanced (real)",
                     "CVAE · synthetic only"]
    cd.add_series("macro-F1", (0.505, 0.496, 0.459, 0.448, 0.413))
    gf = g.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.7), Inches(Y0 + 0.5), Inches(6.45), Inches(3.75), cd)
    plot = style_chart(gf.chart, vmin=0, vmax=0.6, gap=50, cat_size=15)
    gf.chart.category_axis.reverse_order = True
    color_points(plot.series[0], [SLATE, SLATE, BLUE, SLATE, ROSE])
    label_points(plot, size=16)
    text(g.shapes, 0.85, Y0 + 4.3, 6.2, 0.45, "Every real reference needs the raw traffic pooled.", size=16, italic=True,
         bold=True, color=AMBER)
    name(g, "b1_refs")
    g = sh.add_group_shape()
    card(g.shapes, 7.5, Y0, 5.23, 4.88)
    caption(g.shapes, 7.72, Y0 + 0.08, 3.0, Num.f(), "TAug gains vs. SMOTE")
    chip(g.shapes, 10.62, Y0 + 0.1, 1.95, 0.4, "Negative result", color=AMBER, size=15, bold=True, fill=AMBER_L)
    for i, (clf, cnt, gain, smote) in enumerate([("Random forest", "2 / 13", 0.001, 0.057), ("MLP", "9 / 13", 0.038, 0.134)]):
        y = Y0 + 0.6 + i * 1.75
        text(g.shapes, 7.72, y, 2.2, 0.4, clf, size=17, bold=True, color=NAVY)
        text(g.shapes, 7.72, y + 0.38, 2.0, 0.8, cnt, size=42, bold=True, color=NAVY)
        text(g.shapes, 7.72, y + 1.2, 2.0, 0.5, "configs pass rule (9)", size=14, italic=True, color=MUTED)
        scale = 2.05 / 0.134
        for j, (lab, v, c) in enumerate([("best synthetic", gain, BLUE), ("SMOTE", smote, SLATE)]):
            yy = y + 0.2 + j * 0.82
            text(g.shapes, 9.8, yy, 2.4, 0.32, lab, size=14, color=MUTED)
            box(g.shapes, 9.8, yy + 0.35, max(v * scale, 0.06), 0.26, fill=c, line=None, radius=0.03)
            text(g.shapes, 9.88 + max(v * scale, 0.06), yy + 0.27, 0.95, 0.42, f"+{v:.3f}", size=16, bold=True, color=c,
                 anchor="m")
    box(g.shapes, 7.72, Y0 + 4.05, 4.8, 0.66, fill=PANEL2, line=None)
    text(g.shapes, 7.88, Y0 + 4.05, 4.55, 0.66, [[("Rare-class recall moves ≤ 0.007", {"bold": True}),
                                                 (" (weights, SMOTE: +0.070 to +0.096)", {"color": MUTED})]],
         size=14, anchor="m")
    name(g, "b2_taug")

    # 14 ── RQ1 local --------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ1: The value appears where traffic must stay local", NOTES[14])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.95, 4.88)
    brackets(g.shapes, 0.6, Y0, 5.95, 4.88)
    caption(g.shapes, 0.85, Y0 + 0.08, 5.5, Num.f(), "Local augmentation: a gateway's own IDS")
    cd = CategoryChartData()
    cd.categories = ["local only", "+MG ε=1", "+MG ε=5", "+MG ε=10"]
    cd.add_series("macro-F1", (0.384, 0.423, 0.426, 0.427))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(Y0 + 0.5), Inches(5.65), Inches(3.55), cd)
    plot = style_chart(gf.chart, vmin=0.30, vmax=0.45, gap=55, cat_size=15)
    color_points(plot.series[0], [SLATE, BLUE, BLUE, BLUE])
    label_points(plot, size=17)
    text(g.shapes, 0.85, Y0 + 4.08, 5.55, 0.78, [[("11, 13, 13", {"color": BLUE, "bold": True}),
                                                  (" of 15 gateway-seed pairs gain", {})],
                                                 [("raw differences, not rule (9) · axis starts at 0.30",
                                                   {"color": DIM, "size": 13, "italic": True})]], size=17, para_after=3)
    name(g, "b1_local")
    g = sh.add_group_shape()
    card(g.shapes, 6.8, Y0, 5.93, 3.38)
    caption(g.shapes, 7.02, Y0 + 0.08, 5.6, Num.f(), "Direct FL detector vs. FedDP-Marginal (same MLP)")
    cd = CategoryChartData()
    cd.categories = ["ε = 1", "ε = 5", "ε = 10"]
    cd.add_series("FedMLP · DP-FedSGD", (0.350, 0.369, 0.389))
    cd.add_series("FedDP-Marginal (MLP)", (0.337, 0.425, 0.433))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.95), Inches(Y0 + 0.45), Inches(5.65), Inches(2.45), cd)
    plot = style_chart(gf.chart, vmin=0.25, vmax=0.48, gap=80, overlap=-10, legend=True, cat_size=15)
    for ser, c in zip(plot.series, [SLATE, BLUE]):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(c)
    label_points(plot, size=14)
    for i, v in enumerate(["no effect", "direct −0.057", "direct −0.043"]):
        text(g.shapes, 7.2 + i * 1.82, Y0 + 2.9, 1.82, 0.38, v, size=14, bold=i > 0, italic=i == 0,
             color=MUTED if i == 0 else AMBER, align="c")
    name(g, "b2_direct")
    g = sh.add_group_shape()
    card(g.shapes, 6.8, 5.53, 5.93, 1.35, fill=PANEL2)
    label(g.shapes, 7.02, 5.6, 2.7, "DIRECT ROUTE", color=AMBER)
    text(g.shapes, 7.02, 5.9, 2.8, 0.95, [[("2,593 rounds", {"color": AMBER, "bold": True, "size": 26})],
                                          [("about 7.7 GB", {"color": MUTED})]], size=16)
    line(g.shapes, 9.75, 5.68, 9.75, 6.75, color=LINE, lw=1)
    label(g.shapes, 9.95, 5.6, 2.7, "FEDDP-MARGINAL")
    text(g.shapes, 9.95, 5.9, 2.75, 0.95, [[("3 releases", {"color": BLUE, "bold": True, "size": 26})],
                                           [("about 0.5 MB", {"color": MUTED})]], size=16)
    name(g, "b3_cost")

    # 15 ── RQ2 -------------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ2: FedDP-Marginal leads the CVAE at every budget", NOTES[15])
    figure(sh, A, "Fig3_python", 0.6, 1.95, 6.85, 4.5, n="fig3")
    caption(sh, 0.6, 6.5, 6.85, Num.f(), "TSTR macro-F1 against the privacy budget (paper Fig. 3)", n="fig3cap")
    box(sh, 7.7, 1.95, 5.03, 2.5, fill=PANEL, line=LINE, shadow=True, n="b1_numsbox")
    caption(sh, 7.85, 1.99, 4.8, Num.t(), "TSTR macro-F1 at equal budgets", n="b1_numscap")
    rows = [["ε", "MG", "MGl", "CVAE"], ["1", "0.366", "0.267", "0.176"], ["5", "0.425", "0.397", "0.254"],
            ["10", "0.433", "0.406", "0.275"]]
    table(sh, 7.82, 2.38, [0.8, 1.35, 1.35, 1.3], 0.5, rows, sizes=[18, 19, 19, 19], aligns=["l", "r", "r", "r"],
          colors=[None] + [[MUTED, BLUE, LBLUE, ROSE]] * 3, bolds=[False, True, True, True], n="b1_nums")
    g = sh.add_group_shape()
    card(g.shapes, 7.7, 4.58, 5.03, 1.38, fill=GREEN_L, line=GREEN)
    brackets(g.shapes, 7.7, 4.58, 5.03, 1.38, color=GREEN)
    label(g.shapes, 7.9, 4.64, 4.7, "FAIR: SAME TRUST MODEL (MGl − CVAE)", color=GREEN)
    for i, v in enumerate(["+0.092", "+0.143", "+0.131"]):
        chip(g.shapes, 7.9 + i * 1.57, 5.0, 1.45, 0.46, v, color=GREEN, size=19, bold=True, fill=PANEL)
    text(g.shapes, 7.9, 5.5, 4.75, 0.4, "all pass rule (9); shared noise widens it to +0.16–0.19", size=14, italic=True,
         color=MUTED)
    name(g, "b2_fair")
    g = sh.add_group_shape()
    card(g.shapes, 7.7, 6.08, 5.03, 0.8)
    text(g.shapes, 7.9, 6.08, 4.75, 0.8, [[("0.48–0.53 MB", {"color": BLUE, "bold": True}), ("  vs  ", {"color": DIM}),
                                           ("13.6–72.4 MB", {"color": ROSE, "bold": True})],
                                          [("per run: more than 96% less traffic", {"color": MUTED, "size": 14})]],
         size=19, anchor="m")
    name(g, "b3_traffic")

    # 16 ── RQ3 cost and leakage ---------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ3: SecAgg+ is cheap, and DP measurably reduces table leakage", NOTES[16])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.0, 4.88)
    icon(g.shapes, A, "secagg", VIOLET, 0.83, Y0 + 0.2, 0.66, ring=VIOLET, ring_fill=VIOLET_L)
    text(g.shapes, 1.62, Y0 + 0.2, 3.9, 0.66, "SecAgg+ cost (MG)", size=20, bold=True, color=VIOLET, anchor="m")
    for i, (big, lab, sub) in enumerate([("1.39×", "bytes per round", "0.158 vs 0.114 MB"),
                                         ("1.06×", "time", "21.6 vs 20.4 s")]):
        y = Y0 + 1.1 + i * 1.15
        text(g.shapes, 0.85, y, 2.0, 0.9, big, size=46, bold=True, color=NAVY, anchor="m")
        text(g.shapes, 2.9, y + 0.1, 2.6, 0.4, lab, size=18, bold=True)
        text(g.shapes, 2.9, y + 0.5, 2.6, 0.4, sub, size=15, color=MUTED)
    box(g.shapes, 0.85, Y0 + 3.6, 4.5, 1.05, fill=GREEN_L, line=GREEN, lw=1.0)
    text(g.shapes, 1.05, Y0 + 3.6, 4.2, 1.05, [[("✓ ", {"font": SYM, "color": GREEN}), ("Utility unchanged", {"bold": True})],
                                               [("the secure sum equals the exact sum", {"color": MUTED, "size": 15})]],
         size=18, anchor="m")
    name(g, "b1_cost")
    g = sh.add_group_shape()
    card(g.shapes, 5.85, Y0, 6.88, 4.88)
    caption(g.shapes, 6.08, Y0 + 0.08, 6.4, Num.f(), "Membership attack on the released tables (AUC)")
    base_y, top_y, lo, hi = 5.75, 3.0, 0.45, 0.60

    def yv(v):
        return base_y - (v - lo) / (hi - lo) * (base_y - top_y)
    for i, (lab, v, c) in enumerate([("no DP", 0.573, AMBER), ("ε = 1", 0.515, BLUE), ("ε = 5", 0.525, BLUE),
                                     ("ε = 10", 0.539, BLUE)]):
        x = 6.4 + i * 1.45
        box(g.shapes, x, yv(v), 0.98, base_y - yv(v), fill=c, line=None, radius=0.03)
        text(g.shapes, x - 0.25, yv(v) - 0.44, 1.48, 0.4, f"{v:.3f}", size=17, bold=True, color=c, align="c")
        text(g.shapes, x - 0.25, base_y + 0.05, 1.48, 0.36, lab, size=15, color=TEXT, align="c")
    line(g.shapes, 6.2, yv(0.5), 12.45, yv(0.5), color=NAVY, lw=1.25, dash="dash")
    text(g.shapes, 11.25, yv(0.5) - 0.36, 1.35, 0.32, "chance 0.5", size=14, italic=True, color=NAVY, align="r")
    line(g.shapes, 6.2, base_y, 12.45, base_y, color=SLATE, lw=1)
    text(g.shapes, 6.08, 6.2, 6.5, 0.6, [[("Positive control 0.835 ✓", {"color": GREEN, "bold": True}),
                                          ("   all drops pass rule (9) · axis from 0.45", {"color": MUTED})]], size=13)
    name(g, "b2_mia")
    g = sh.add_group_shape()
    box(g.shapes, 8.15, Y0 + 0.55, 4.4, 0.85, fill=VIOLET_L, line=VIOLET, lw=1.0, dash="dash")
    text(g.shapes, 8.32, Y0 + 0.55, 4.1, 0.85, "SecAgg+ alone does not change these AUCs: it hides each gateway's tables, "
         "not what the sum reveals.", size=14, color=TEXT, anchor="m")
    name(g, "b3_note")

    # 17 ── RQ3 trust and unit -----------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ3: The guarantee depends on honest gateways and on the unit", NOTES[17])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.3, 4.88)
    caption(g.shapes, 0.85, Y0 + 0.08, 5.0, Num.f(), "Effective ε at target ε = 5 (per packet, δ = 10⁻⁵)")
    for i, (lab, hh, e, c) in enumerate([("t = 5, all 5 honest", 5, "ε = 5.00", BLUE), ("t = 5, only 1 honest", 1, "ε = 14.2", AMBER),
                                         ("t = 3, any 3 honest", 3, "ε ≤ 5", GREEN)]):
        y = Y0 + 0.6 + i * 1.4
        text(g.shapes, 0.85, y, 4.0, 0.38, lab, size=16, bold=True, color=NAVY)
        for k in range(5):
            icon(g.shapes, A, "gateway", c if k < hh else "C3CDDA", 0.85 + k * 0.52, y + 0.45, 0.44)
        text(g.shapes, 3.6, y + 0.32, 2.2, 0.7, e, size=28, bold=True, color=c, anchor="m")
    name(g, "b1_trust")
    rows = [["Config", "Protection", "F1", "ε h=5", "ε h=1"],
            ["MGr-eps5", "distributed, t = 5", "0.425", "5.00", "14.2"],
            ["MGr-t3-eps5", "distributed, t = 3", "0.420", "3.72", "10.1"],
            ["MGl-eps5", "client-side DP", "0.397", "5.00", "5.00"],
            ["MGr-strm1-eps5", "TCP stream, m = 1", "0.376", "5.00", "14.2"],
            ["MGr-cap50-eps5", "capture, m = 50", "0.177", "5.00", "13.0"]]
    colors = [None, [BLUE, None, None, None, AMBER], [GREEN, None, None, None, None], [LBLUE, None, None, None, None],
              [NAVY, None, None, None, None], [NAVY, None, ROSE, None, None]]
    box(sh, 6.15, Y0, 6.58, 3.48, fill=PANEL, line=LINE, shadow=True, n="b2_tablebox")
    caption(sh, 6.3, Y0 + 0.04, 6.3, Num.t(), "Protection options of FedDP-Marginal at ε = 5", n="b2_tablecap")
    table(sh, 6.22, Y0 + 0.4, [1.95, 1.95, 0.8, 0.9, 0.85], 0.5, rows, n="b2_table5", sizes=[15, 15, 16, 16, 16],
          aligns=["l", "l", "r", "r", "r"], colors=colors, bolds=[True, False, False, False, False])
    for i, (lab, val, c, light) in enumerate([("TCP-stream unit", "costs 0.03–0.05 macro-F1", AMBER, AMBER_L),
                                              ("Capture unit", "leaves only 0.09–0.18 macro-F1", ROSE, ROSE_L)]):
        y = 5.6 + i * 0.66
        g = sh.add_group_shape()
        box(g.shapes, 6.15, y, 6.58, 0.58, fill=light, line=c, lw=1.0)
        icon(g.shapes, A, "warn", c, 6.32, y + 0.1, 0.38)
        text(g.shapes, 6.9, y, 5.7, 0.58, [[(lab + "  ", {"color": c, "bold": True}), (val, {"color": TEXT})]], size=17,
             anchor="m")
        name(g, f"b3_unit{i}")

    # 18 ── RQ4 -------------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ4: The choice depends on trust, privacy and bandwidth", NOTES[18])
    g = sh.add_group_shape()
    for i, st in enumerate(["Keep valid configurations", "Apply the trust requirement", "Drop those over the ε, traffic or MIA limits",
                            "Keep the Pareto front", "Pick by the priority metric"]):
        w = 6.75 - i * 0.42
        y = 1.95 + i * 0.46
        box(g.shapes, 5.98, y, w, 0.4, fill=BLUE, alpha=0.08 + i * 0.06, line=BLUE, lw=0.75)
        text(g.shapes, 6.12, y, 0.4, 0.4, str(i + 1), size=16, bold=True, color=MAROON, anchor="m")
        text(g.shapes, 6.5, y, w - 0.6, 0.4, st, size=16, anchor="m")
    name(g, "b1_funnel")
    rows = [["Scenario", "Choice", "F1", "ε"],
            ["untrusted server, no DP", "MGs-nodp", "0.459", "∞"],
            ["cloud aggregator, ε ≤ 5", "MGd-eps5*", "0.426", "5"],
            ["gateways may collude", "MGr-t2-eps5", "0.425", "7.63"],
            ["TCP-stream unit, ε ≤ 5", "MGs-strm1-eps5", "0.397", "5"]]
    box(sh, 5.98, 4.35, 6.75, 2.52, fill=PANEL, line=LINE, shadow=True, n="b2_recbox")
    caption(sh, 6.12, 4.38, 6.5, Num.t(), "Recommended configurations; *MGd sum simulated in-process", n="b2_reccap")
    table(sh, 6.05, 4.74, [2.65, 2.0, 0.95, 1.0], 0.42, rows, n="b2_recommend", sizes=[15, 15, 16, 16],
          aligns=["l", "l", "r", "r"], colors=[None] + [[None, BLUE, None, None]] * 4, bolds=[False, True, False, False])
    figure(sh, A, "Fig4_python", 0.6, 1.95, 5.15, 3.72, n="b3_fig4")
    caption(sh, 0.6, 5.7, 5.15, Num.f(), "Utility against traffic per run (paper Fig. 4)", n="b3_fig4cap", size=13)
    g = sh.add_group_shape()
    card(g.shapes, 0.6, 6.1, 5.15, 0.77, fill=TEAL_L, line=BLUE)
    text(g.shapes, 0.78, 6.1, 4.9, 0.77, [[("17 / 18", {"bold": True, "color": BLUE}), (" Pareto configs are MG; ", {}),
                                          ("< 1.4 MB", {"bold": True, "color": BLUE}), (" per MG run vs 8.4–191 MB (CVAE)", {})]],
         size=15, anchor="m")
    name(g, "b3_pareto")

    # 19 ── discussion and limitations --------------------------------------------------------------------------
    s, sh = D.slide("V", "Discussion and limitations", NOTES[19])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.8, 4.88)
    label(g.shapes, 0.85, Y0 + 0.12, 5.4, "WHY THE MARGINAL ROUTE HOLDS UP", color=BLUE)
    for i, (ic, t) in enumerate([("layers", "Three releases, each one sum with known sensitivity: noise added once per cell"),
                                 ("tree", "The pooled pairwise release keeps the per-cell signal high"),
                                 ("secagg", "Sums fit distributed noise and SecAgg+ exactly")]):
        y = Y0 + 0.6 + i * 0.98
        icon(g.shapes, A, ic, BLUE, 0.85, y, 0.66, ring=BLUE, ring_fill=TEAL_L)
        text(g.shapes, 1.68, y - 0.1, 4.55, 0.86, t, size=17, anchor="m")
    box(g.shapes, 0.85, Y0 + 3.6, 5.3, 1.05, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
    text(g.shapes, 1.03, Y0 + 3.6, 5.0, 1.05, [[("In return: ", {"color": AMBER, "bold": True}),
                                               ("only pairwise dependencies, via one tree", {"color": TEXT})]],
         size=17, anchor="m")
    name(g, "b1_why")
    g = sh.add_group_shape()
    card(g.shapes, 6.65, Y0, 6.08, 4.88)
    label(g.shapes, 6.9, Y0 + 0.12, 5.6, "LIMITATIONS", color=MAROON)
    lims = ["One dataset, packet level, no stream context", "18.1% of SYN training rows were sent by the broker",
            "Federation and SecAgg+ simulated on one machine", "3 seeds; preprocessing and tuning outside ε",
            "Synthetic ≠ realistic: C2ST AUC 0.9995–1.0000", "Untested: FLAIM, AIM, CVAE with shared noise"]
    for i, t in enumerate(lims):
        y = Y0 + 0.55 + i * 0.7
        box(g.shapes, 6.9, y + 0.08, 0.5, 0.42, fill=ROSE_L, line=None, radius=0.06)
        text(g.shapes, 6.9, y + 0.08, 0.5, 0.42, f"L{i + 1}", size=14, bold=True, color=MAROON, align="c", anchor="m")
        text(g.shapes, 7.55, y, 5.05, 0.58, t, size=17, anchor="m")
        if i < 5:
            line(g.shapes, 6.9, y + 0.64, 12.48, y + 0.64, color=LINE, lw=0.75)
    name(g, "b2_lims")

    # 20 ── conclusion ------------------------------------------------------------------------------------------
    s, sh = D.slide("VI", "Conclusion: useful where traffic must stay local", NOTES[20])
    tiles = [("0.366–0.433", "vs 0.176–0.275", "TSTR macro-F1, MG vs CVAE", BLUE),
             ("< 1 MB", "per run", "FedDP-Marginal traffic, three releases", BLUE),
             ("1.06×", "time, no utility loss", "the cost of SecAgg+", VIOLET),
             ("0.573 → ≤ 0.539", "table-attack AUC with DP", "0.515 · 0.525 · 0.539 at ε = 1, 5, 10", GREEN)]
    for i, (big, mid, small, c) in enumerate(tiles):
        x, y = 0.6 + (i % 2) * 3.6, Y0 + (i // 2) * 2.0
        g = sh.add_group_shape()
        card(g.shapes, x, y, 3.45, 1.85)
        text(g.shapes, x + 0.22, y + 0.12, 3.1, 0.62, big, size=28, bold=True, color=c)
        text(g.shapes, x + 0.22, y + 0.75, 3.1, 0.4, mid, size=17, bold=True, color=NAVY)
        text(g.shapes, x + 0.22, y + 1.15, 3.1, 0.65, small, size=14, color=MUTED)
        name(g, f"b1_tile{i}")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 6.05, 7.05, 0.8, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
    text(g.shapes, 0.8, 6.05, 6.75, 0.8, [[("No gain when real data can be pooled", {"color": AMBER, "bold": True}),
                                           ("; the guarantee is per packet unless a stream unit is chosen.", {})]],
         size=15, anchor="m")
    name(g, "b2_caveat")
    g = sh.add_group_shape()
    card(g.shapes, 7.95, Y0, 4.78, 4.85, fill=TEAL_L, line=BLUE)
    label(g.shapes, 8.2, Y0 + 0.12, 4.3, "TAKE-HOME MESSAGE", color=MAROON)
    text(g.shapes, 8.2, Y0 + 0.55, 4.35, 1.7, [[("Choose the protection by the ", {}), ("deployment requirement", {"bold": True,
                                                                                                         "color": BLUE}),
                                               (", and know its ", {}), ("cost", {"bold": True, "color": BLUE}),
                                               (" in advance.", {})]], size=20, color=NAVY)
    label(g.shapes, 8.2, Y0 + 2.45, 4.3, "NEXT", color=MAROON)
    text(g.shapes, 8.2, Y0 + 2.85, 4.35, 1.9, ["Other IoT datasets", "FLAIM, AIM and a CVAE with shared noise",
                                               "Private preprocessing and tuning", "Physical gateways, real network"],
         size=16, color=TEXT, para_after=4)
    name(g, "b3_next")

    # 21 ── references --------------------------------------------------------------------------------------------
    s, sh = D.slide("REF", "References", NOTES[21])
    half = (len(REFERENCES) + 1) // 2
    for col, refs in enumerate((REFERENCES[:half], REFERENCES[half:])):
        paras = []
        for k, r in enumerate(refs, start=1 + col * half):
            paras.append([(f"[{k}]  ", {"bold": True, "color": BLUE}), (r, {})])
        text(sh, 0.6 + col * 6.2, 1.9, 5.98, 4.6, paras, size=10, color=TEXT, para_after=1.5, spacing=0.95, n=f"refs{col}")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 6.5, 12.13, 0.38, fill=TEAL_L, line=None)
    text(g.shapes, 0.6, 6.5, 12.13, 0.38, [[("Thank you", {"bold": True, "color": NAVY}),
                                             ("   ·   questions and discussion", {"italic": True, "color": BLUE})]],
         size=16, align="c", anchor="m")
    name(g, "thanks")
    return D.prs


# ---------------------------------------------------------------- references (as cited in the slides, IEEE order of the paper)
REFERENCES = [
    "A. Alatram et al., “DoS/DDoS-MQTT-IoT: A dataset for evaluating intrusions in IoT networks using the MQTT protocol,” "
    "Comput. Netw., vol. 231, p. 109809, 2023.",
    "B. McMahan et al., “Communication-efficient learning of deep networks from decentralized data,” in Proc. AISTATS, 2017, "
    "pp. 1273–1282.",
    "L. Zhu, Z. Liu, and S. Han, “Deep leakage from gradients,” in Proc. NeurIPS, vol. 32, 2019, pp. 14774–14784.",
    "A. Vyas et al., “Privacy-preserving federated learning for intrusion detection in IoT environments: A survey,” "
    "IEEE Access, vol. 12, pp. 127018–127050, 2024.",
    "K. Bonawitz et al., “Practical secure aggregation for privacy-preserving machine learning,” in Proc. ACM CCS, 2017, "
    "pp. 1175–1191.",
    "J. H. Bell et al., “Secure single-server aggregation with (poly)logarithmic overhead,” in Proc. ACM CCS, 2020, "
    "pp. 1253–1269.",
    "C. Dwork and A. Roth, “The algorithmic foundations of differential privacy,” Found. Trends Theor. Comput. Sci., "
    "vol. 9, no. 3–4, pp. 211–407, 2014.",
    "Z. Deng et al., “Generative AI in intrusion detection systems for internet of things: A systematic literature review,” "
    "IEEE Open J. Commun. Soc., vol. 6, pp. 4689–4717, 2025.",
    "D. Hamouda et al., “Revolutionizing intrusion detection in industrial IoT with distributed learning and deep generative "
    "techniques,” Internet Things, vol. 26, p. 101149, 2024.",
    "W. Yao, H. Zhao, and H. Shi, “Privacy-preserving collaborative intrusion detection in edge of Internet of Things: "
    "A robust and efficient deep generative learning approach,” IEEE Internet Things J., vol. 11, no. 9, pp. 15704–15722, 2024.",
    "R. Shettar, R. Coelho, and S. S. Veerasagar, “SYNAPSE: Synthetic network-traffic agent pipeline for federated edge "
    "security,” IEEE Access, vol. 14, pp. 117847–117860, 2026.",
    "M. Abadi et al., “Deep learning with differential privacy,” in Proc. ACM CCS, 2016, pp. 308–318.",
    "J. Zhang et al., “PrivBayes: Private data release via Bayesian networks,” ACM Trans. Database Syst., vol. 42, no. 4, "
    "pp. 25:1–25:41, 2017.",
    "R. McKenna, G. Miklau, and D. Sheldon, “Winning the NIST contest: A scalable and general approach to differentially "
    "private synthetic data,” J. Privacy Confidentiality, vol. 11, no. 3, pp. 1–35, 2021.",
    "R. McKenna et al., “AIM: An adaptive and iterative mechanism for differentially private synthetic data,” Proc. VLDB "
    "Endow., vol. 15, no. 11, pp. 2599–2612, 2022.",
    "P. Kairouz, Z. Liu, and T. Steinke, “The distributed discrete Gaussian mechanism for federated learning with secure "
    "aggregation,” in Proc. ICML, vol. 139, 2021, pp. 5201–5212.",
    "N. Agarwal, P. Kairouz, and Z. Liu, “The Skellam mechanism for differentially private federated learning,” in Proc. "
    "NeurIPS, vol. 34, 2021, pp. 5052–5064.",
    "S. Maddock, G. Cormode, and C. Maple, “FLAIM: AIM-based synthetic data generation in the federated setting,” in Proc. "
    "ACM SIGKDD, 2024, pp. 2165–2176.",
    "S. Pentyala, M. Pereira, and M. De Cock, “CaPS: Collaborative and private synthetic data generation from distributed "
    "sources,” in Proc. ICML, vol. 235, 2024, pp. 40397–40413.",
    "C. K. Chow and C. N. Liu, “Approximating discrete probability distributions with dependence trees,” IEEE Trans. Inf. "
    "Theory, vol. 14, no. 3, pp. 462–467, 1968.",
    "I. Mironov, “Rényi differential privacy,” in Proc. IEEE CSF, 2017, pp. 263–275.",
    "N. V. Chawla et al., “SMOTE: Synthetic minority over-sampling technique,” J. Artif. Intell. Res., vol. 16, "
    "pp. 321–357, 2002.",
    "T.-M. H. Hsu, H. Qi, and M. Brown, “Measuring the effects of non-identical data distribution for federated visual "
    "classification,” arXiv:1909.06335, 2019.",
    "A. Yousefpour et al., “Opacus: User-friendly differential privacy library in PyTorch,” arXiv:2109.12298, 2021.",
]


# ---------------------------------------------------------------- speaker notes: the English script (about 17 minutes)
# One line per spoken segment; a line that starts with [CLICK] begins at that click. **...** = keyword (bold).
NOTES = {
1: """[~35 s]
Good morning, everyone. I am **Nam-Khanh Nguyen** from the **Faculty of Information Assurance, FPT University**. Today I present our paper on **privacy-preserving federated synthetic data** for **intrusion detection** in **MQTT-based IoT gateways**.
Our message in one sentence: synthetic data is **not a free upgrade**. It pays off **where raw traffic must stay on the gateway** — and there, a simple **marginal-based generator** beats a **federated CVAE** under the **same privacy budget**.""",
2: """[~30 s]
The talk follows the **six sections** of the paper. First, the **problem** and our **four research questions**. Second, **related work** and the **research gap**. Third, the **system**: how **three noisy releases** build a synthetic dataset. Fourth, the **dataset** and the **decision rule**. Fifth, the **results**, one research question at a time. And finally, the **conclusion**. The **references** are on the last slide.""",
3: """[~60 s]
Let me start with the **problem**. **MQTT brokers** sit at the heart of many IoT systems, and they face **DoS and DDoS attacks** that abuse the protocol itself [1].
[CLICK] Look at **Figure 1** — a **schematic**, not measured data. The labeled traffic sits on **many gateways**, and the **rare attacks** are scattered unevenly: the data are **non-IID**. One gateway may hold a few rare packets, or **none at all**.
[CLICK] **Federated learning** keeps the traffic local [2]. But that is **not enough**: shared gradients can still **leak training records** [3].
[CLICK] So we need protection, against **two different threats**. Threat one: the **server** inspects each update. **SecAgg+** hides each update; the server sees **only the sum** [5], [6].
[CLICK] Threat two: the **sum itself** leaks a record. **Differential privacy** limits what the sum — and everything built from it — reveals about **one record** [7].
[CLICK] Here is our key idea: **count tables are sums**, and a sum is **exactly what secure aggregation computes**.""",
4: """[~50 s]
From this problem, we ask **four questions**.
[CLICK] **RQ1, utility**: does synthetic data help when traffic **cannot be pooled** — and when it can? **RQ2, generators**: marginal or deep, at the **same epsilon and delta**? **RQ3, protection**: what does each protection **cost**, and what does it **protect**? **RQ4, choice**: which configuration should a **deployment** pick? These four questions are the **roadmap of our results**.
[CLICK] To be clear: we do **not** claim a **new synthesis algorithm**.
[CLICK] Our contribution has **three parts**: a **three-release protocol**, a **controlled comparison** with a federated CVAE, and a **configuration guide**.""",
5: """[~60 s]
Now the **related work**, in two parts.
[CLICK] First, **privacy in FL**, in **Figure 2**. A survey lists **five families** [4]. **MPC, TEE and blockchain** are **too heavy** for small gateways, so we use the other two. **Differential privacy** [7] adds noise. **Secure aggregation** [5], [6] reveals only the sum, with **no noise**. Together they give **distributed DP** [16], [17]: each client adds a **share of the noise**. One term to remember: **client-side DP** means each gateway's release is DP **by itself** — it is **not** classical local DP.
[CLICK] Second, **synthetic data for IDS**. **SMOTE** [22] needs the minority records **pooled**. **GAN and VAE** studies [8]–[11] fill in missing attacks, but **none** secures the **generator updates**.
[CLICK] The alternative is **marginal synthesis**. **PrivBayes, MST and AIM** [13]–[15] measure **noisy count tables** — **no backpropagation**. **FLAIM and CaPS** [18], [19] bring it to distributed data, but test it mainly on **general tabular data**.""",
6: """[~45 s]
**Table I** puts the closest works side by side. The **IoT generators** have FL and an IDS, but **no secure aggregation** of the generator and **no distributed DP**. **FLAIM and CaPS** have marginals, but **no IoT traffic** and **no detection** task.
[CLICK] Our row is the **only full row**.
[CLICK] So — from a **non-systematic search**, and to the best of our knowledge — **no prior study** has: one, a **marginal generator on IoT-MQTT** traffic for rare attacks; two, a **fair comparison** with a deep generator; three, **distributed discrete DP** with a **working SecAgg+**, reported for **every number of honest gateways**.""",
7: """[~55 s]
Here is the **system**.
[CLICK] **Figure 3** shows **five MQTT gateways**. Each keeps its **raw packets**. We make them **non-IID** with a **Dirichlet split**, alpha **0.5** [23]. There are **two routes**. Route one, **FedDP-Marginal**, sends **three releases** of noisy count tables. Route two, the **federated CVAE**, sends **model updates** for **30 rounds**. Both go through **SecAgg+**. The figure draws arrows from **Gateway 2 only**, but **every gateway sends** the same way.
[CLICK] The server is **honest-but-curious**: it follows the protocol, but **looks at everything**. **Poisoning** and **Byzantine** gateways are **out of scope**. And **labels, quotas and preprocessing statistics** are treated as **public**, outside epsilon.""",
8: """[~75 s]
How does **FedDP-Marginal** work? **37 attributes**, **three releases**. Remember three words: **bins, pairs, tree**.
[CLICK] **Release 1, bins.** In **Figure 4**, each gateway counts every attribute **per class** on **64 fine bins**, plus its **noise share**. The server reads the noisy sum and sets **coarse cut points**.
**Release 2, pairs.** Gateways count all **666 attribute pairs**, **pooled over classes**. Why pooled? Splitting by class would **divide the signal** of each cell, while the **noise stays the same**. From these tables the server builds **one Chow–Liu tree** — **equation 2** [20].
**Release 3, tree.** Gateways count the **root table** and every **tree-edge table**, per class.
[CLICK] To generate data, the server samples each class **from the root to the leaves** — **equation 3**.
[CLICK] The refined variant, **MGr**, fuses the noisy tables. It is only **post-processing**, so it costs **no extra epsilon**.
Remember: **every release is one sum**. That is the key to the next two slides.""",
9: """[~55 s]
Because every release is a sum, the privacy accounting is **exact**, in **three steps**.
[CLICK] Step one, **sensitivity**. One packet adds **one count** to one cell of each table, so the sensitivity is **known** — **equation 4**. For a TCP stream or a capture of **m packets**, we **multiply by m**.
[CLICK] Step two, **noise**. Each cell gets **Skellam noise**: integer, zero-mean, and **closed under summation**. **Equation 5** is its **Rényi DP bound** [17].
[CLICK] Step three, **conversion**. The three releases **add up in RDP**, and **equation 6** converts the total to **epsilon and delta** [24].
[CLICK] All settings are chosen on **validation data only**: **16, 16 and 8** coarse bins at epsilon **1, 5 and 10**.""",
10: """[~55 s]
Now: **who adds the noise**?
[CLICK] In **Figure 5**, each gateway adds **one share**: Skellam noise with variance **mu over t**. **SecAgg+** sums the tables **modulo 2 to the 32** — **equation 7**. With all gateways honest, the sum carries the **full noise**. And the secure sum is **exact**: **no rounding error**.
[CLICK] This split is valid **because each release is one sum**. The **client-side** variant, **MGl**, adds the **full noise at every gateway**. It trusts **nobody**, but the sum carries **K times** the noise.
[CLICK] The **CVAE cannot do this**. It trains with **FedAvg** for **30 rounds**. M1 adds **DP-SGD noise** at **every local step**, M2 uses **SecAgg+**, and M3 uses **both**. The noise lives **inside each gateway's training**, so the CVAE has **client-side DP only** — even with SecAgg+.""",
11: """[~45 s]
Our data: the **DoS/DDoS-MQTT-IoT** dataset [1] — **39 million packets**.
[CLICK] **Figure 6**: after merging DoS and DDoS of each family, we have **six classes**. **Normal** traffic is **64 percent**. The **four rare classes** together are only **4.5 percent**.
[CLICK] Three checks. Normal traffic was **exported from PCAP** with the authors' settings, which **reproduce their rows** in **47 of 48** captures. **Identifiers are removed.** And **no single column** reaches macro-F1 **0.9**, so there is **no shortcut**.
[CLICK] **Figure 7**: training has **88,500 rows**, with a **60-to-1 imbalance**. **Validation**, 12,000 rows, is used for **all tuning**. The balanced **test set**, 30,000 rows, is used **only once**.""",
12: """[~50 s]
How do we compare? **One test set** and **one decision rule**.
[CLICK] **Figure 8** shows **four protocols**. **TRTR**: train on **pooled real data** — the **references**. **TSTR**: train **only on synthetic** rows — what a federation gets **without pooling**. **TAug**: real **plus** synthetic. **Local augmentation**: one gateway **tops up** the classes it lacks.
[CLICK] **Equation 9** is our **decision rule**. A difference counts only if the **95 percent interval excludes zero**, AND it is **larger than the seed spread**. We use **3 seeds** and **1,000 bootstrap** resamples, repeated over **whole TCP streams**. Otherwise: **no effect**.
[CLICK] For the next slides: **B** means real data, **M1 to M3** the CVAE, **MG** FedDP-Marginal.""",
13: """[~50 s]
**RQ1** starts with an **honest negative result**.
[CLICK] **Figure 9**. With pooled real data, a random forest gets **0.448**; **class weights 0.496**; **SMOTE 0.505**. Training **only on synthetic** data gives **0.459** for FedDP-Marginal and **0.413** for the CVAE — about the **imbalanced real level**, with **no raw packet** leaving a gateway. But every real reference **needs pooling**.
[CLICK] **Figure 10**: adding synthetic rows to pooled data **barely helps**. Random forest: **2 of 13** configurations pass, by at most **plus 0.001** — SMOTE gives **plus 0.057**. MLP: **9 of 13**, at most **plus 0.038** — SMOTE gives **plus 0.134**. So: if you **can pool**, synthetic data is **not the answer**.""",
14: """[~50 s]
But the picture **changes at the gateway**.
[CLICK] **Figure 11**. A gateway's **own IDS** gets **0.384**. Topping up its missing classes with FedDP-Marginal data gives **0.423 to 0.427**. **11, 13 and 13 of 15** gateway-seed pairs gain — these are **raw differences**, not rule 9.
[CLICK] Can we **skip synthetic data** and train the detector **directly by FL**? **Figure 12**. With shared noise, DP-FedSGD gets **0.350, 0.369, 0.389**. FedDP-Marginal with the same MLP gets **0.337, 0.425, 0.433**: **no effect at epsilon 1**, then the direct route **loses**.
[CLICK] And the cost: **2,593 rounds and 7.7 gigabytes**, against **three releases and half a megabyte**.""",
15: """[~60 s]
**RQ2**: at the **same budget**, FedDP-Marginal **leads at every epsilon**.
[CLICK] **Figure 13** and **Table II**. With shared noise, MG gets **0.366, 0.425 and 0.433** at epsilon **1, 5 and 10**. The best CVAE gets only **0.176, 0.254 and 0.275**.
[CLICK] But that is **not yet fair**: the CVAE has **client-side DP only**. The **fair comparison** is **MGl**, with the **same trust model**: **0.267, 0.397, 0.406**. It still wins by **0.092, 0.143 and 0.131** — **all pass rule 9**. Sharing the noise widens the gap to **0.16 to 0.19**.
[CLICK] And traffic: **about half a megabyte** per run, against **13.6 to 72.4 megabytes** — **more than 96 percent less**.""",
16: """[~50 s]
**RQ3**: what does each protection **cost**, and what does it **protect**?
[CLICK] **SecAgg+ is cheap**: **1.39 times** the bytes and **1.06 times** the time. Utility is **unchanged**, because the secure sum **equals** the exact sum.
[CLICK] **Figure 14**: **DP measurably reduces leakage**. Our membership attack **works** — **0.835** on the positive control. On the released tables its AUC is **0.573 without DP**, and **0.515, 0.525 and 0.539** with DP. All drops **pass rule 9**. In absolute terms, the leakage is **small** either way.
[CLICK] Note: **SecAgg+ alone** does **not** change these numbers. It hides **each gateway's tables**, not **what the sum reveals**.""",
17: """[~50 s]
The guarantee also depends on **trust** and on the **unit**.
[CLICK] **Figure 15**. Our **epsilon 5** is **per packet**, with delta **10 to the minus 5**, when **all five gateways are honest**. With **only one honest** gateway, it grows to **14.2**. A **threshold t equal to 3** keeps epsilon **at most 5** with **any three honest** gateways.
[CLICK] **Table III**: that threshold costs **almost nothing** — **0.420 versus 0.425**. **Client-side DP** keeps epsilon 5 for **any number** of honest gateways, at **0.397**.
[CLICK] The **unit** matters too. Protecting a **TCP stream** costs **0.03 to 0.05**. Protecting a **whole capture** leaves only **0.09 to 0.18**. So always ask: **epsilon per what?**""",
18: """[~55 s]
**RQ4**: which configuration should a deployment **choose**? One ranking is **not enough**.
[CLICK] Our rule has **five steps**: keep **valid** configurations; apply the **trust** requirement; drop those over the **limits**; keep the **Pareto front**; pick by the **priority** metric.
[CLICK] **Table IV** shows a few outcomes. **Untrusted server, no DP**: **MGs-nodp**. **Cloud aggregator** at epsilon 5: **MGd-eps5** — its secure sum is simulated, and it **ties** with MGs-t3-eps5 at **0.420**. **Gateways may collude**: **MGr-t2-eps5**, at an effective epsilon of **7.63**. **Stream privacy**: **MGs-strm1-eps5**.
[CLICK] **Figure 16** shows why: **17 of the 18** Pareto configurations are **FedDP-Marginal**, and every MG run stays **below 1.4 megabytes**, against **8.4 to 191** for the CVAE.""",
19: """[~45 s]
Why does the marginal route **hold up under DP**?
[CLICK] **Three reasons**: each release is **one sum**, so noise is added **once per cell**; the **pooled pairs** keep the signal high; and sums **fit SecAgg+ exactly**. The price: only **pairwise dependencies**, through **one tree**.
[CLICK] Our **limitations**, stated upfront: **one dataset**, at **packet level**; **18.1 percent** of SYN training rows were **sent by the broker**; everything was **simulated on one machine**; **3 seeds**, with **tuning outside epsilon**; synthetic rows are still **easy to tell from real** ones; and **FLAIM, AIM** and a CVAE with **shared noise** are **not yet compared**.""",
20: """[~35 s]
To **conclude**.
[CLICK] FedDP-Marginal kept **0.366 to 0.433** macro-F1, against **0.176 to 0.275** for the CVAE, with **under one megabyte** per run. **SecAgg+ is cheap**, and **DP reduces leakage**.
[CLICK] Synthetic data **does not help** when real data **can be pooled** — but it is **useful where traffic must stay local**.
[CLICK] So: **choose the protection by your requirements**, and **know the cost** in advance. Next, we will test **more datasets**, compare with **FLAIM and AIM**, and run on **real gateways**.""",
21: """[~10 s]
The full **references** are listed here. **Thank you** for your attention — I am happy to take your **questions**.""",
}


# ---------------------------------------------------------------- PowerPoint pass: click builds, PDF and PNG export
def powerpoint_pass(pptx: Path, png_dir: Path | None):
    import win32com.client
    app = win32com.client.Dispatch("PowerPoint.Application")
    pres = app.Presentations.Open(str(pptx), False, False, False)
    pat = re.compile(r"^b(\d+)(w?)_")
    report = []
    for sld in pres.Slides:
        seq = sld.TimeLine.MainSequence
        while seq.Count:
            seq.Item(1).Delete()
        groups: dict[int, list] = {}
        for shp in sld.Shapes:
            m = pat.match(shp.Name)
            if m:
                groups.setdefault(int(m.group(1)), []).append((shp, m.group(2) == "w"))
        for k in sorted(groups):
            for i, (shp, wipe) in enumerate(groups[k]):
                eff = seq.AddEffect(shp, 22 if wipe else 10, 0, 1 if i == 0 else 2)   # wipe / fade; on click / with previous
                eff.Timing.Duration = 0.6 if wipe else 0.45
                if wipe:
                    eff.EffectParameters.Direction = 4                                # from the left
        report.append(f"slide {sld.SlideIndex:2d}: {len(groups)} clicks")
    pres.Save()
    pres.SaveCopyAs(str(pptx.with_suffix(".pdf")), 32)                                # ppSaveAsPDF
    if png_dir:
        png_dir.mkdir(parents=True, exist_ok=True)
        for sld in pres.Slides:
            sld.Export(str(png_dir / f"slide{sld.SlideIndex:02d}.png"), "PNG", 1920, 1080)
    pres.Close()
    print("\n".join(report))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE)
    ap.add_argument("--work", type=Path, default=Path(tempfile.gettempdir()) / "ppfeddata_slides")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--png", type=Path, default=None)
    ap.add_argument("--no-powerpoint", action="store_true")
    a = ap.parse_args()
    A = Assets(a.work)
    A.equations()
    A.figures()
    prs = build(A, a.template)
    prs.save(a.out)
    print("wrote", a.out)
    if not a.no_powerpoint:
        powerpoint_pass(a.out.resolve(), a.png)


if __name__ == "__main__":
    main()
