"""20-slide PowerPoint deck for the IEEE paper, with Morph transitions, click builds and the spoken script in the notes.

Content follows huong_dan/HUONG_DAN_LAM_SLIDE.md (slide order = Sections I-VI of the paper) and the numbers of main.pdf on the IEEE
branch. The four paper figures are used once each (slides 7, 8, 15, 18); every other visual is drawn natively in PowerPoint
(shapes, charts, tables) or is a Segoe Fluent icon, so nothing is taken from the web.

Version 2 (light theme). Light cool-grey background with a faint dot grid and white cards; Times New Roman for every text
(equations in Times math via mathptmx); body text 15-18 pt, titles 30 pt. Colour code: teal = protected / FedDP-Marginal,
violet = SecAgg+, amber = risk or leakage, rose = attack / CVAE, green = passes the decision rule. The dark first version is kept in
ban_nhap/ (draft).

Shapes named b<N>[w]_... appear on click N (w = wipe from the left, otherwise fade); several shapes with the same N appear together.
Shapes named !!... keep their name on every slide, so Morph holds the frame still and moves the section marker.

Usage (Windows, PowerPoint and MiKTeX installed; pip install python-pptx pymupdf pillow pywin32):
    python scripts/make_slides.py                      # writes PPFedData_Slides.pptx and a PDF copy
    python scripts/make_slides.py --png out_dir        # also exports every slide as PNG for checking
"""
from __future__ import annotations

import argparse
import math
import random
import re
import subprocess
import tempfile
from pathlib import Path

import pymupdf
from lxml import etree
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "PPFedData_Slides.pptx"

# ---------------------------------------------------------------- palette and fonts (light theme)
BG, PANEL, PANEL2, LINE = "F4F7FB", "FFFFFF", "EDF2F8", "D3DCE8"
TEXT, MUTED, DIM, NAVY = "0F1E36", "3E4F69", "6F7E95", "12305A"
TEAL, VIOLET, AMBER, ROSE, GREEN, BLUE = "0B7A96", "6B46C1", "B45309", "C0264E", "1E7B45", "2F64B8"
TEAL_L, VIOLET_L, AMBER_L, ROSE_L, GREEN_L = "E0F1F5", "EEE9FA", "FCF0E1", "FBE8ED", "E4F3EA"
SLATE = "8A9AB1"
F, SYM = "Times New Roman", "Segoe UI Symbol"

SW, SH = 13.333, 7.5
SECTIONS = ["I", "II", "III", "IV", "V", "VI"]
SECTION_NAMES = {"I": "INTRODUCTION", "II": "RELATED WORK", "III": "SYSTEM MODEL AND METHODOLOGY",
                 "IV": "EXPERIMENTAL SETUP", "V": "RESULTS AND DISCUSSION", "VI": "CONCLUSION"}

ICON = {"gateway": 0xE968, "lock": 0xE72E, "shieldlock": 0xE705, "shield": 0xEA18, "secagg": 0xED5D, "warn": 0xE7BA,
        "key": 0xE8D7, "chart": 0xE9D2, "pulse": 0xE9D9, "tree": 0xF22C, "bolt": 0xE945, "funnel": 0xE71C, "sliders": 0xE9E9,
        "cpu": 0xE950, "broadcast": 0xE704, "layers": 0xE81E}


def rgb(h: str) -> RGBColor:
    return RGBColor.from_string(h)


# ---------------------------------------------------------------- assets (backgrounds, icons, equations, figures)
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

    def backgrounds(self):
        W, Hh = 1920, 1080
        rnd = random.Random(7)

        def base():
            img = Image.new("RGB", (W, Hh), "#" + BG)
            d = ImageDraw.Draw(img, "RGBA")
            for r in range(640, 0, -32):            # very soft teal light, top right
                d.ellipse((W - 160 - r, -160 - r, W - 160 + r, -160 + r), fill=(11, 122, 150, 1))
            for x in range(24, W, 36):              # dot grid
                for y in range(24, Hh, 36):
                    d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(120, 145, 180, 55))
            for i, r in enumerate(range(160, 900, 110)):   # faint radar arcs, bottom right
                d.arc((W + 40 - r, Hh + 60 - r, W + 40 + r, Hh + 60 + r), 180, 270, fill=(11, 122, 150, 34 - 3 * i), width=2)
            return img

        base().save(self.dir / "bg_main.png")
        self.hub, self.nodes = self._network(base, "bg_title", (1460, 540), 1.0, rnd)
        self.end_hub, self.end_nodes = self._network(base, "bg_end", (1585, 450), 0.6, rnd)

    def _network(self, base, fname, hub, k, rnd):
        W, Hh = 1920, 1080
        art = base().convert("RGBA")
        layer = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        nodes = [(hub[0] + 300 * k * math.cos(math.radians(a)), hub[1] + 300 * k * math.sin(math.radians(a)))
                 for a in (-90, -18, 54, 126, 198)]
        for r in (380 * k, 470 * k):
            for a in range(0, 360, 6):
                if (a // 6) % 2 == 0:
                    d.arc((hub[0] - r, hub[1] - r, hub[0] + r, hub[1] + r), a, a + 3, fill=(11, 122, 150, 90), width=2)
        for i, n in enumerate(nodes):
            d.line([n, hub], fill=(11, 122, 150, 200), width=4)
            d.line([n, nodes[(i + 1) % 5]], fill=(107, 70, 193, 90), width=2)
            for t in (0.3, 0.55, 0.8):
                px, py = n[0] + (hub[0] - n[0]) * t, n[1] + (hub[1] - n[1]) * t
                d.rectangle((px - 6 * k, py - 6 * k, px + 6 * k, py + 6 * k), fill=(11, 122, 150, 230))
        for _ in range(70):
            a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(330 * k, 640 * k)
            x, y = hub[0] + r * math.cos(a), hub[1] + r * math.sin(a) * 0.8
            s = rnd.choice((1, 2, 2, 3))
            d.ellipse((x - s, y - s, x + s, y + s), fill=(90, 115, 150, rnd.randint(50, 140)))
        rn, rh = 54 * k, 88 * k
        shadow = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        for n in nodes + [hub]:
            r = rh if n == hub else rn
            sd.ellipse((n[0] - r, n[1] - r + 8, n[0] + r, n[1] + r + 8), fill=(18, 48, 90, 60))
        art.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12)))
        art.alpha_composite(layer)
        d2 = ImageDraw.Draw(art)
        for n in nodes:
            d2.ellipse((n[0] - rn, n[1] - rn, n[0] + rn, n[1] + rn), fill=(255, 255, 255, 255), outline=(11, 122, 150, 255),
                       width=4)
        d2.ellipse((hub[0] - rh, hub[1] - rh, hub[0] + rh, hub[1] + rh), fill=(255, 255, 255, 255),
                   outline=(107, 70, 193, 255), width=5)
        art.convert("RGB").save(self.dir / f"{fname}.png")
        return (hub[0] / 144, hub[1] / 144), [(x / 144, y / 144) for x, y in nodes]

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


def _shadow(sp_pr, strong=False):
    eff = etree.SubElement(sp_pr, qn("a:effectLst"))
    sh = etree.SubElement(eff, qn("a:outerShdw"))
    sh.set("blurRad", "114300" if strong else "76200")
    sh.set("dist", "25400" if strong else "19050")
    sh.set("dir", "5400000")
    sh.set("algn", "t")
    sh.set("rotWithShape", "0")
    c = etree.SubElement(sh, qn("a:srgbClr"))
    c.set("val", "1F3A5F")
    etree.SubElement(c, qn("a:alpha")).set("val", "16000" if strong else "11000")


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
        _shadow(s._element.spPr, strong=shadow == "strong")
    else:
        etree.SubElement(s._element.spPr, qn("a:effectLst"))
    s.text_frame.text = ""
    return name(s, n)


def card(sh, x, y, w, h, n=None, fill=PANEL, line=LINE):
    """The standard white card: thin border and a soft shadow."""
    return box(sh, x, y, w, h, fill=fill, line=line, lw=0.75, shadow=True, n=n)


def text(sh, x, y, w, h, paras, size=16, color=TEXT, font=F, bold=False, align="l", anchor="t", n=None, margin=0,
         spacing=None, para_after=0, italic=False, wrap=True):
    """paras: str | list of paragraphs; a paragraph is str or list of runs; a run is str or (text, opts).
    opts: color, font, size, bold, italic, sub, sup, spc (letter spacing, 1/100 pt)."""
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
        runs = [(p, {})] if isinstance(p, str) else p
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
    return name(tb, n)


def label(sh, x, y, w, txt, color=TEAL, size=13, n=None, align="l", h=0.32):
    """Small bold capital label with letter spacing (section and card headers)."""
    return text(sh, x, y, w, h, [[(txt, {"spc": 80})]], size=size, color=color, bold=True, align=align, n=n, anchor="m")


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
    """HUD-style corner brackets: the deck's motif for the key element of a slide."""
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


def figure(sh, A, key, x, y, w, h, n=None, pad=0.14):
    """Paper figure on a white card, fitted inside w x h."""
    g = sh.add_group_shape()
    box(g.shapes, x, y, w, h, fill="FFFFFF", line=LINE, radius=0.1, shadow=True)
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
    cell.margin_top = cell.margin_bottom = Inches(0.03)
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
                     color=MUTED if hdr else (colors[i][j] if colors and colors[i] and colors[i][j] else TEXT),
                     bold=hdr or bool(bolds and bolds[j]), fill=(fills[i] if fills and fills[i] else None),
                     align=aligns[j] if aligns else "l", border=SLATE if hdr else LINE)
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


# ---------------------------------------------------------------- deck frame
class Deck:
    def __init__(self, A: Assets):
        self.A = A
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = Inches(SW), Inches(SH)
        self.layout = self.prs.slide_layouts[6]
        self.n = 0

    def slide(self, section, title, notes, bg="bg_main"):
        self.n += 1
        s = self.prs.slides.add_slide(self.layout)
        sh = s.shapes
        pic(sh, self.A.dir / f"{bg}.png", 0, 0, SW, SH, n="!!bg")
        if section:
            text(sh, 0.6, 0.3, 8.0, 0.34, [[(section, {"color": TEAL, "spc": 80}), ("   |   ", {"color": SLATE}),
                                            (SECTION_NAMES[section], {"color": MUTED, "spc": 80})]],
                 size=13, bold=True, n="!!tag", anchor="m")
            x0 = SW - 0.6 - 6 * 0.5 + 0.08
            for i, sec in enumerate(SECTIONS):
                x = x0 + i * 0.5
                text(sh, x, 0.2, 0.42, 0.24, sec, size=11, bold=sec == section, color=TEAL if sec == section else DIM,
                     align="c", n=f"!!raillbl{i}")
                box(sh, x, 0.48, 0.42, 0.06, fill="D8E0EB", line=None, radius=0.03, n=f"!!rail{i}")
            k = SECTIONS.index(section)
            box(sh, x0 + k * 0.5, 0.48, 0.42, 0.06, fill=TEAL, line=None, radius=0.03, n="!!marker")
            lines = title.split("")              # "" marks a deliberate two-line title
            text(sh, 0.6, 0.62, 12.13, 1.15, lines, size=31 if max(map(len, lines)) <= 58 else 28, bold=True, color=NAVY,
                 n="!!title", spacing=0.92, anchor="b")
            text(sh, 0.6, 7.02, 7, 0.28, [[("PP-FedData", {"color": MUTED, "bold": True}),
                                           ("   ·   IEEE NICE–TEAS ASIA 2026", {"color": DIM})]], size=11, n="!!foot")
            text(sh, SW - 0.6 - 1.4, 7.0, 1.4, 0.3, [[(f"{self.n:02d}", {"color": TEAL, "bold": True}),
                                                      ("  /  20", {"color": DIM})]], size=12, align="r", n="!!page")
        s.notes_slide.notes_text_frame.text = notes
        morph(s)
        return s, sh


# ---------------------------------------------------------------- slides
def build(A: Assets) -> Presentation:
    D = Deck(A)
    Y0 = 2.0          # top of the content area on every content slide

    # 1 ── title ------------------------------------------------------------------------------------------------
    s, sh = D.slide(None, "", NOTES[1], bg="bg_title")
    label(sh, 0.7, 0.8, 7.6, "IEEE NICE–TEAS ASIA 2026   ·   PAPER PRESENTATION", size=14, n="!!tag")
    text(sh, 0.7, 1.3, 7.4, 2.75, "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in "
         "MQTT-Based IoT Gateways", size=38, bold=True, color=NAVY, spacing=0.92, n="!!title")
    text(sh, 0.7, 4.15, 7.2, 0.8, [[("PP-FedData", {"color": TEAL, "bold": True}),
                                    (" — federated synthetic MQTT traffic under differential privacy and SecAgg+",
                                     {"color": MUTED, "italic": True})]], size=20)
    text(sh, 0.7, 5.15, 7.8, 0.8, ["Nam-Khanh Nguyen · Son-Truong-Giang Nguyen · Tri-Dung Nguyen · Duc-Lam Vu",
                                   "Trong-Hoang-Dat Nguyen · Anh-Nhat Nguyen · Thanh-Tuan Nguyen · Minh-Tri Luu"],
         size=16, color=TEXT, para_after=4)
    text(sh, 0.7, 5.95, 7.8, 0.35, "Faculty of Information Assurance, FPT University, Hanoi, Vietnam", size=15,
         italic=True, color=MUTED)
    chip(sh, 0.7, 6.5, 4.1, 0.46, [[("Presented by  ", {"color": MUTED}), ("Nam-Khanh Nguyen", {"color": NAVY, "bold": True})]],
         color=LINE, size=15, align="l")
    hx, hy = A.hub
    icon(sh, A, "lock", VIOLET, hx - 0.32, hy - 0.32, 0.64, n="!!hub")
    for i, (nx, ny) in enumerate(A.nodes):
        icon(sh, A, "gateway", TEAL, nx - 0.21, ny - 0.21, 0.42, n=f"!!node{i}")
    text(sh, hx - 2.0, hy + 2.6, 4.0, 0.35, "K = 5 gateways · one protected sum", size=14, italic=True, color=MUTED,
         align="c")

    # 2 ── motivation -------------------------------------------------------------------------------------------
    s, sh = D.slide("I", "Rare attacks are scattered,and each protection answers a different threat", NOTES[2])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 6.1, 4.05)
    label(g.shapes, 0.85, Y0 + 0.12, 5.6, "WHERE THE LABELED TRAFFIC LIVES")
    icon(g.shapes, A, "broadcast", NAVY, 0.88, Y0 + 0.55, 0.45)
    text(g.shapes, 1.45, Y0 + 0.5, 4.2, 0.55, [[("MQTT broker", {"bold": True}), ("  under DoS / DDoS [1]", {"color": MUTED})]],
         size=18, anchor="m")
    for k, xx in enumerate((5.55, 5.9, 6.25)):
        icon(g.shapes, A, "bolt", ROSE, xx, Y0 + 0.6, 0.32)
    shares = [[50, 34, 6, 0, 6, 4], [62, 30, 0, 8, 0, 0], [40, 44, 8, 2, 0, 6], [70, 26, 0, 0, 4, 0], [55, 35, 3, 4, 3, 0]]
    cols = [SLATE, "6B7F9C", AMBER, "D97706", "F59E0B", "FBBF24"]
    for k, row in enumerate(shares):
        y = Y0 + 1.25 + k * 0.45
        text(g.shapes, 0.85, y, 0.9, 0.34, f"GW {k + 1}", size=16, bold=True, color=TEAL, anchor="m")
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
         "it, reveals about one record [7].", "shieldlock", TEAL, TEAL_L)]):
        y = Y0 + 1.4 + i * 1.35
        g = sh.add_group_shape()
        card(g.shapes, 6.95, y, 5.78, 1.22)
        icon(g.shapes, A, ic, col, 7.13, y + 0.24, 0.74, ring=col, ring_fill=light)
        text(g.shapes, 8.05, y + 0.1, 4.55, 0.38, title, size=17, bold=True, color=col)
        text(g.shapes, 8.05, y + 0.47, 4.55, 0.72, body, size=15, color=MUTED)
        name(g, f"b{3 + i}_threat{i}")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 6.2, 12.13, 0.66, fill=TEAL_L, line=None)
    brackets(g.shapes, 0.6, 6.2, 12.13, 0.66, L=0.15)
    icon(g.shapes, A, "key", TEAL, 0.85, 6.33, 0.4)
    text(g.shapes, 1.4, 6.2, 11.2, 0.66, [[("Count tables are sums over records — exactly what secure aggregation computes.",
                                           {"bold": True, "color": NAVY})]], size=18, anchor="m")
    name(g, "b5_insight")

    # 3 ── RQs --------------------------------------------------------------------------------------------------
    s, sh = D.slide("I", "Four research questions, no new synthesis algorithm", NOTES[3])
    rqs = [("RQ1", "Utility", "Synthetic data when raw traffic cannot be pooled — and when it can", "V-A"),
           ("RQ2", "Generators", "FedDP-Marginal vs a federated CVAE (DP-SGD) at the same (ε, δ)", "V-B"),
           ("RQ3", "Protection", "Cost and protection of DP, SecAgg+ and both, by unit and honest gateways", "V-C"),
           ("RQ4", "Choice", "The configuration that fits trust, privacy and bandwidth needs", "V-D")]
    for i, (code, lab, body, sec) in enumerate(rqs):
        x = 0.6 + i * 3.095
        g = sh.add_group_shape()
        card(g.shapes, x, Y0, 2.85, 2.35)
        text(g.shapes, x + 0.22, Y0 + 0.1, 1.4, 0.5, code, size=26, bold=True, color=TEAL)
        text(g.shapes, x + 1.6, Y0 + 0.16, 1.05, 0.4, f"§{sec}", size=14, italic=True, color=DIM, align="r")
        text(g.shapes, x + 0.22, Y0 + 0.62, 2.45, 0.4, lab, size=20, bold=True, color=NAVY)
        text(g.shapes, x + 0.22, Y0 + 1.05, 2.45, 1.28, body, size=17.5, color=MUTED)
        name(g, "b1_rq%d" % i)
    label(sh, 0.6, 4.6, 4, "OUR CONTRIBUTIONS", n="b3_contrhdr", size=14)
    chip(sh, 7.83, 4.55, 4.9, 0.44, "✕  Not claimed: a new synthesis algorithm", color=AMBER, size=16, bold=True,
         dash="dash", fill=AMBER_L, n="b2_notclaimed")
    contrib = [("secagg", "Three-release protocol", "Skellam noise shares summed by Flower's SecAgg+; exact ε for any "
                "number of honest gateways"),
               ("chart", "Controlled comparison", "Same partitions, budgets, SecAgg+ and evaluation as a federated CVAE"),
               ("funnel", "Configuration guide", "Filters by trust, ε, bandwidth and priority; picks from the Pareto front")]
    for i, (ic, t, body) in enumerate(contrib):
        x = 0.6 + i * 4.11
        g = sh.add_group_shape()
        card(g.shapes, x, 5.1, 3.91, 1.78)
        icon(g.shapes, A, ic, TEAL, x + 0.2, 5.28, 0.62, ring=TEAL, ring_fill=TEAL_L)
        text(g.shapes, x + 0.98, 5.22, 2.85, 0.4, t, size=18, bold=True, color=NAVY)
        text(g.shapes, x + 0.98, 5.62, 2.85, 1.25, body, size=16, color=MUTED)
        name(g, "b3_contr%d" % i)

    # 4 ── related work: privacy in FL --------------------------------------------------------------------------
    s, sh = D.slide("II", "Privacy protection in FL: DP, secure aggregation, and both", NOTES[4])
    text(sh, 0.6, Y0, 2.6, 0.44, [[("Survey [4]:", {"bold": True}), (" five families", {})]], size=16, anchor="m")
    x = 3.1
    for lab in ("DP", "HE", "MPC", "TEE", "Blockchain"):
        w = 0.5 + 0.12 * len(lab)
        on = lab == "DP"
        chip(sh, x, Y0, w, 0.44, lab, color=TEAL if on else LINE, text_color=TEAL if on else DIM, size=15, bold=on,
             fill=TEAL_L if on else PANEL)
        if lab in ("MPC", "TEE", "Blockchain"):
            line(sh, x + 0.14, Y0 + 0.22, x + w - 0.14, Y0 + 0.22, color=ROSE, lw=1.5)
        x += w + 0.12
    text(sh, x + 0.1, Y0, 12.73 - x - 0.1, 0.44, "too heavy for gateways", size=15, italic=True, color=DIM, anchor="m")
    cx, cy, d, ov = 0.85, 2.75, 3.95, 1.55
    box(sh, cx, cy, d, d, fill=TEAL, alpha=0.10, line=TEAL, lw=1.5, shape=MSO_SHAPE.OVAL, n="b1_dpcircle")
    text(sh, cx + 0.42, cy + 0.85, d - ov - 0.5, 2.4,
         [[("Differential", {"bold": True, "size": 21, "color": TEAL})], [("privacy [7]", {"bold": True, "size": 21, "color": TEAL})],
          [("", {"size": 6})], "client-side DP", "DP-SGD [12]", "RDP [21]"], size=17, n="b1_dptext", para_after=2)
    sx = cx + d - ov
    box(sh, sx, cy, d, d, fill=VIOLET, alpha=0.10, line=VIOLET, lw=1.5, shape=MSO_SHAPE.OVAL, n="b2_sacircle")
    text(sh, sx + ov + 0.15, cy + 0.85, d - ov - 0.45, 2.4,
         [[("Secure", {"bold": True, "size": 21, "color": VIOLET})], [("aggregation", {"bold": True, "size": 21, "color": VIOLET})],
          [("", {"size": 6})], "SecAgg [5]", "SecAgg+ [6]", [("sum only, no noise", {"color": MUTED, "italic": True})]],
         size=17, n="b2_satext", para_after=2)
    text(sh, sx + 0.03, cy + 1.3, ov - 0.06, 1.4, [[("Distributed", {"bold": True})], [("DP", {"bold": True})],
                                                  [("[16], [17]", {"color": MUTED, "size": 15})]],
         size=17, align="c", anchor="m", color=NAVY, n="b3_ddp")
    g = sh.add_group_shape()
    card(g.shapes, 8.55, 2.75, 4.18, 4.1)
    label(g.shapes, 8.8, 2.87, 3.7, "WHO ADDS THE NOISE")
    rows = [("Central DP", "a trusted curator adds the noise", False),
            ("Client-side DP", "each gateway's release is DP by itself — used here", True),
            ("Local DP", "every record is randomized: much more noise", False)]
    for i, (t, b_, on) in enumerate(rows):
        y = 3.3 + i * 1.15
        box(g.shapes, 8.8, y, 3.68, 1.02, fill=TEAL_L if on else PANEL2, line=TEAL if on else None, lw=1.25)
        text(g.shapes, 8.98, y + 0.06, 3.4, 0.38, t, size=17, bold=True, color=TEAL if on else NAVY)
        text(g.shapes, 8.98, y + 0.43, 3.4, 0.58, b_, size=14, color=MUTED)
    name(g, "b4_spectrum")

    # 5 ── related work: synthetic data -------------------------------------------------------------------------
    s, sh = D.slide("II", "Synthetic data for IDS, and the marginal alternative", NOTES[5])
    for side, (x, title, col, light, items, gap) in enumerate([
        (0.6, "Synthetic data for IDS", ROSE, ROSE_L,
         [("SMOTE [22]", "interpolates minority records — needs them pooled"),
          ("GAN · VAE [8]–[11]", "rebalancing; mode collapse, unstable training"),
          ("Federated GANs [9]–[11]", "DP on the classifier or the uplink only")],
         "No secure aggregation of generator updates"),
        (6.93, "Marginal-based private synthesis", TEAL, TEAL_L,
         [("PrivBayes [13]", "Bayesian network on noisy marginals"),
          ("MST [14] · AIM [15]", "2-way marginals on a tree; adaptive selection"),
          ("FLAIM [18] · CaPS [19]", "federated / DP-in-MPC marginal synthesis")],
         "Evaluated mainly on general tabular data")]):
        g = sh.add_group_shape()
        card(g.shapes, x, Y0, 5.8, 4.88)
        if side == 0:
            layers = [3, 4, 4, 3]
            for li, nn in enumerate(layers):
                for ni in range(nn):
                    px, py = x + 0.42 + li * 0.48, Y0 + 0.28 + ni * 0.26 + (4 - nn) * 0.13
                    if li < len(layers) - 1:
                        nn2 = layers[li + 1]
                        for nj in range(nn2):
                            line(g.shapes, px + 0.07, py + 0.07, x + 0.42 + (li + 1) * 0.48 + 0.07,
                                 Y0 + 0.28 + nj * 0.26 + (4 - nn2) * 0.13 + 0.07, color="E9B9C6", lw=0.6)
                    box(g.shapes, px, py, 0.14, 0.14, fill=ROSE, line=None, shape=MSO_SHAPE.OVAL)
        else:
            for r in range(4):
                for c in range(5):
                    v = (r * 5 + c * 3) % 7
                    box(g.shapes, x + 0.4 + c * 0.23, Y0 + 0.28 + r * 0.23, 0.19, 0.19, fill=TEAL, alpha=0.15 + v * 0.11,
                        line=None, radius=0.02)
            pts = [(x + 1.95, Y0 + 0.3), (x + 1.7, Y0 + 0.78), (x + 2.2, Y0 + 0.78), (x + 2.4, Y0 + 1.2)]
            for a_, b_ in [(0, 1), (0, 2), (2, 3)]:
                line(g.shapes, pts[a_][0] + 0.07, pts[a_][1] + 0.07, pts[b_][0] + 0.07, pts[b_][1] + 0.07, color=TEAL, lw=1.25)
            for px, py in pts:
                box(g.shapes, px, py, 0.15, 0.15, fill=PANEL, line=TEAL, lw=1.5, shape=MSO_SHAPE.OVAL)
        text(g.shapes, x + 2.75, Y0 + 0.2, 2.9, 1.1, title, size=22, bold=True, color=col, anchor="m")
        for i, (k, v) in enumerate(items):
            y = Y0 + 1.5 + i * 0.8
            text(g.shapes, x + 0.5, y, 5.1, 0.36, k, size=17, bold=True, color=NAVY)
            text(g.shapes, x + 0.5, y + 0.36, 5.1, 0.4, v, size=15, color=MUTED)
        box(g.shapes, x + 0.3, Y0 + 4.0, 5.2, 0.66, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
        icon(g.shapes, A, "warn", AMBER, x + 0.45, Y0 + 4.13, 0.4)
        text(g.shapes, x + 1.0, Y0 + 4.0, 4.45, 0.66, gap, size=16, bold=True, color=AMBER, anchor="m")
        name(g, f"b{side + 1}_col{side}")
    box(sh, 6.37, 3.97, 0.6, 0.6, fill=PANEL, line=LINE, shape=MSO_SHAPE.OVAL, shadow=True, n="b2_vs")
    text(sh, 6.37, 3.97, 0.6, 0.6, "vs", size=17, bold=True, italic=True, color=MUTED, align="c", anchor="m", n="b2_vstxt")

    # 6 ── research gap -----------------------------------------------------------------------------------------
    s, sh = D.slide("II", "No prior study combines these on IoT-MQTT traffic", NOTES[6])
    Y_, X_, O_ = ("✓", {"color": GREEN, "font": SYM, "bold": True}), ("✗", {"color": "C9A3AF", "font": SYM}), \
        ("◐", {"color": AMBER, "font": SYM})
    mp = {"Y": Y_, "X": X_, "O": O_}
    hdr = ["Work", "FL", "IoT", "Syn.", "DP", "SA", "Marg.", "D-DP", "IDS"]
    data = [("Hamouda et al. [9]", "YYYOXXXY"), ("Yao et al. [10]", "YYYYOXXY"), ("Shettar et al. [11]", "YYYYXXXY"),
            ("FLAIM [18]", "YXYYYYXX"), ("CaPS [19]", "XXYYYYXX"), ("PP-FedData", "YYYYYYYY")]
    rows = [hdr] + [[nm if nm != "PP-FedData" else [(nm, {"color": TEAL, "bold": True})]] + [[mp[c]] for c in v]
                    for nm, v in data]
    box(sh, 0.6, Y0, 7.75, 4.15, fill=PANEL, line=LINE, shadow=True, n="tablecard")
    table(sh, 0.68, Y0 + 0.06, [2.4, 0.6, 0.62, 0.66, 0.6, 0.6, 0.8, 0.74, 0.6], 0.57, rows, n="gaptable", sizes=[16] + [20] * 8,
          aligns=["l"] + ["c"] * 8, fills=[None] * 6 + [TEAL_L])
    brackets(sh, 0.62, Y0 + 0.06 + 6 * 0.57 - 0.02, 7.71, 0.61, n="b1_ourrow")
    text(sh, 0.6, 6.25, 7.75, 0.6, [[("SA", {"bold": True, "color": TEXT}), (" secure aggregation or MPC   ", {}),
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
        text(g.shapes, 8.78, y, 0.75, 1.2, k, size=22, bold=True, color=TEAL, anchor="m")
        text(g.shapes, 9.55, y, 3.08, 1.2, v, size=15, color=TEXT, anchor="m")
        name(g, f"b2_gap{i}")
    text(sh, 8.6, 6.05, 4.13, 0.7, "Non-systematic search; to the best of our knowledge.", size=14, italic=True, color=DIM,
         n="b2_caveat")

    # 7 ── architecture -----------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Gateways keep raw traffic, the server sees only protected releases", NOTES[7])
    figure(sh, A, "fig1_architecture", 0.6, 1.95, 12.13, 3.55, n="b1_fig1")
    text(sh, 0.6, 5.55, 12.13, 0.34, "Fig. 1. Arrows are drawn from Gateway 2 only; every gateway sends the same way.",
         size=14, italic=True, color=DIM, n="b1_cap")
    facts = [("PARTITION", [[("K = 5, Dirichlet α", {}), ("dir", {"sub": True}), (" = 0.5 [23]", {})]], TEAL),
             ("SERVER", "honest-but-curious: follows the protocol, inspects all", VIOLET),
             ("OUT OF SCOPE", "poisoning and Byzantine gateways", AMBER),
             ("OUTSIDE ε", "labels, class quotas, preprocessing statistics", MUTED)]
    for i, (k, v, c) in enumerate(facts):
        x = 0.6 + i * 3.06
        g = sh.add_group_shape()
        card(g.shapes, x, 5.95, 2.95, 0.92)
        label(g.shapes, x + 0.18, 6.0, 2.6, k, color=c, size=12)
        text(g.shapes, x + 0.18, 6.3, 2.65, 0.55, v, size=14, color=TEXT)
        name(g, f"b2_fact{i}")

    # 8 ── three releases ---------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Three noisy releases build one Chow–Liu tree", NOTES[8])
    figure(sh, A, "Fig2", 0.6, 1.95, 7.25, 4.0, n="b1_fig2")
    for i, (big, small) in enumerate([("37", "attributes"), ("64", "fine bins"), ("666", "pairs")]):
        x = 0.6 + i * 2.45
        g = sh.add_group_shape()
        card(g.shapes, x, 6.1, 2.35, 0.78)
        text(g.shapes, x + 0.15, 6.1, 1.15, 0.78, big, size=24, bold=True, color=TEAL, anchor="m")
        text(g.shapes, x + 1.25, 6.1, 1.05, 0.78, small, size=15, color=MUTED, anchor="m")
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
    box(g.shapes, 8.1, 5.25, 4.63, 1.63, fill=GREEN_L, line=GREEN, lw=1.0)
    icon(g.shapes, A, "sliders", GREEN, 8.28, 5.42, 0.44)
    text(g.shapes, 8.85, 5.33, 3.8, 0.4, "MGr post-processing", size=18, bold=True, color=GREEN)
    text(g.shapes, 8.85, 5.73, 3.8, 1.1, [[("Fuses the noisy marginals and refits the edge tables: post-processing, so ", {}),
                                           ("no extra ε", {"bold": True, "color": GREEN}), (".", {})]], size=15, color=TEXT)
    name(g, "b3_mgr")

    # 9 ── accounting -------------------------------------------------------------------------------------------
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
        box(g.shapes, 0.8, y + 0.36, 0.6, 0.6, fill=TEAL_L, line=TEAL, lw=1.25, shape=MSO_SHAPE.OVAL)
        text(g.shapes, 0.8, y + 0.36, 0.6, 0.6, num, size=20, bold=True, color=TEAL, align="c", anchor="m")
        text(g.shapes, 1.6, y + 0.1, 4.6, 0.42, t, size=20, bold=True, color=NAVY)
        text(g.shapes, 1.6, y + 0.52, 4.55, 0.8, body, size=15, color=MUTED)
        nw, nh = A.eq_size[key]
        w = min(ew, 6.15)
        h = w * nh / nw
        eq(g.shapes, A, key, 6.4 + (6.15 - w) / 2, y + (1.33 - h) / 2, w=w)
        name(g, f"b{i + 1}_step{i}")
    text(sh, 0.6, 6.45, 2.6, 0.44, "Chosen on validation:", size=16, bold=True, anchor="m", n="b4_valhdr")
    for i, (e, bins) in enumerate([("1", "16"), ("5", "16"), ("10", "8")]):
        chip(sh, 3.2 + i * 3.2, 6.45, 3.05, 0.44, [[(f"ε = {e}", {"color": TEAL, "bold": True}),
                                                   (f"  →  {bins} coarse bins", {"color": TEXT})]],
             color=TEAL, size=16, fill=PANEL, n=f"b4_val{i}")

    # 10 ── noise sharing ---------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Integer noise is split across gateways; the CVAE baseline cannot do this", NOTES[10])
    g = sh.add_group_shape()
    for k in range(5):
        y = Y0 + 0.05 + k * 0.8
        card(g.shapes, 0.6, y, 2.2, 0.66)
        icon(g.shapes, A, "gateway", TEAL, 0.73, y + 0.13, 0.4)
        text(g.shapes, 1.2, y, 1.55, 0.66, [[(f"GW {k + 1}", {"bold": True})], [("x + ξ", {"color": TEAL, "italic": True})]],
             size=15, anchor="m")
        line(g.shapes, 2.8, y + 0.33, 3.7, 3.98, color=TEAL, lw=1.5, arrow=True)
    name(g, "b1_gws")
    g = sh.add_group_shape()
    box(g.shapes, 3.72, 3.2, 1.95, 1.56, fill=VIOLET_L, line=VIOLET, lw=1.5, shape=MSO_SHAPE.HEXAGON, shadow=True)
    icon(g.shapes, A, "secagg", VIOLET, 4.42, 3.33, 0.55)
    text(g.shapes, 3.72, 3.9, 1.95, 0.75, [[("SecAgg+", {"bold": True, "size": 17, "color": NAVY})],
                                           [("mod 2³²", {"color": VIOLET, "size": 15, "italic": True})]], align="c")
    line(g.shapes, 5.67, 3.98, 6.18, 3.98, color=VIOLET, lw=1.75, arrow=True)
    card(g.shapes, 6.22, 3.28, 1.4, 1.4)
    icon(g.shapes, A, "cpu", NAVY, 6.65, 3.38, 0.52)
    text(g.shapes, 6.22, 3.92, 1.4, 0.72, [[("Server", {"bold": True})], [("sees S only", {"color": MUTED, "size": 13})]],
         size=15, align="c")
    name(g, "b1_agg")
    g = sh.add_group_shape()
    card(g.shapes, 3.1, Y0 + 0.05, 4.52, 0.98)
    text(g.shapes, 3.27, Y0 + 0.05, 1.75, 0.98, "Each gateway adds its share", size=15, color=MUTED, anchor="m")
    eq(g.shapes, A, "eqnoise", 5.05, Y0 + 0.31, h=0.46)
    name(g, "b1_noise")
    g = sh.add_group_shape()
    card(g.shapes, 3.1, 4.97, 4.52, 0.98)
    eq(g.shapes, A, "eq7", 3.3, 5.17, h=0.6)
    name(g, "b1_eq7")
    chip(sh, 0.6, 6.25, 7.02, 0.56, [[("MGl", {"color": BLUE, "bold": True}),
                                      ("  client-side: every gateway adds the full μ → the sum carries Kμ", {"color": TEXT})]],
         color=BLUE, size=16, align="l", n="b2_mgl")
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

    # 11 ── data ------------------------------------------------------------------------------------------------
    s, sh = D.slide("IV", "39 million packets, six classes, 60:1 training imbalance", NOTES[11])
    text(sh, 0.6, 1.8, 6.0, 1.0, "39,000,601", size=62, bold=True, color=TEAL, n="bigstat")
    text(sh, 0.6, 2.8, 6.2, 0.4, "raw packets in DoS/DDoS-MQTT-IoT [1]", size=15,
         italic=True, color=MUTED, n="bigstatlbl")
    g = sh.add_group_shape()
    for i, c in enumerate(["Normal exported from PCAP: 47/48 captures match", "Identifiers removed · p = 59 features",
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
        box(g.shapes, x, 3.45, max(w - 0.02, 0.04), 0.6, fill=c, line=None, radius=0.03)
        if v > 10:
            text(g.shapes, x + 0.18, 3.45, w - 0.3, 0.6, [[(nm, {"bold": True}), (f"   {v:.1f}%", {})]], size=17,
                 color="FFFFFF", anchor="m")
        x += w
    line(g.shapes, 12.73 - 0.545, 4.13, 12.73, 4.13, color=AMBER, lw=1.5)
    text(g.shapes, 6.7, 4.15, 6.03, 0.36, "4 rare classes: DELAYED · SYN · INVALID · WILL = 4.5%", size=15, bold=True,
         color=AMBER, align="r")
    name(g, "b1w_share")
    g = sh.add_group_shape()
    card(g.shapes, 0.6, 4.6, 6.3, 2.27)
    label(g.shapes, 0.8, 4.68, 2.4, "TRAIN")
    text(g.shapes, 0.8, 5.0, 2.4, 0.6, "88,500", size=34, bold=True, color=NAVY)
    text(g.shapes, 0.8, 5.65, 2.25, 1.15, "rows; NORMAL 60,000 down to WILL 1,000", size=15, color=MUTED)
    cd = CategoryChartData()
    cd.categories = ["NORM", "BCF", "DEL", "SYN", "INV", "WILL"]
    cd.add_series("train", (60000, 20000, 3000, 3000, 1500, 1000))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(3.0), Inches(4.75), Inches(3.8), Inches(2.05), cd)
    plot = style_chart(gf.chart, vmin=0, vmax=72000, gap=40, cat_size=12)
    color_points(plot.series[0], [SLATE, "6B7F9C", AMBER, "D97706", "F59E0B", "FBBF24"])
    label_points(plot, "{:,.0f}", size=12)
    chip(g.shapes, 5.5, 4.72, 1.25, 0.4, "60 : 1", color=AMBER, size=16, bold=True, fill=AMBER_L)
    name(g, "b3_train")
    for i, (t, big, body) in enumerate([("VALIDATION", "12,000", "2,000 per class; all tuning and selection"),
                                        ("TEST", "30,000", "5,000 per class, 11 capture groups, used once")]):
        x = 7.1 + i * 2.87
        g = sh.add_group_shape()
        card(g.shapes, x, 4.6, 2.76, 2.27)
        if i == 1:
            brackets(g.shapes, x, 4.6, 2.76, 2.27, L=0.15)
        label(g.shapes, x + 0.2, 4.68, 2.4, t)
        text(g.shapes, x + 0.2, 5.0, 2.4, 0.6, big, size=34, bold=True, color=NAVY)
        text(g.shapes, x + 0.2, 5.65, 2.4, 1.15, body, size=15, color=MUTED)
        name(g, f"b3_split{i}")

    # 12 ── protocols and decision rule -------------------------------------------------------------------------
    s, sh = D.slide("IV", "Every comparison uses one test set and one decision rule", NOTES[12])
    protos = [("TRTR", "pooled real data: the references", ["R", "R", "R"]),
              ("TSTR", "only 5,000 synthetic rows per class", ["S", "S", "S"]),
              ("TAug", "pooled real data + synthetic rows", ["R", "R", "S"]),
              ("Local aug.", "a gateway tops up the classes it lacks", ["L", "S", "S"])]
    cmap = {"R": SLATE, "S": TEAL, "L": BLUE}
    for i, (t, body, stack) in enumerate(protos):
        x = 0.6 + i * 3.095
        g = sh.add_group_shape()
        card(g.shapes, x, Y0, 2.85, 2.1)
        for j, c in enumerate(stack):
            box(g.shapes, x + 0.25, Y0 + 0.22 + j * 0.2, 0.8, 0.14, fill=cmap[c], line=None, radius=0.02)
        line(g.shapes, x + 1.17, Y0 + 0.45, x + 1.62, Y0 + 0.45, color=DIM, lw=1.5, arrow=True)
        icon(g.shapes, A, "pulse", NAVY, x + 1.72, Y0 + 0.2, 0.5)
        text(g.shapes, x + 2.25, Y0 + 0.25, 0.55, 0.4, "IDS", size=13, bold=True, color=MUTED, anchor="m")
        text(g.shapes, x + 0.25, Y0 + 0.88, 2.45, 0.45, t, size=22, bold=True, color=TEAL if i else NAVY)
        text(g.shapes, x + 0.25, Y0 + 1.33, 2.5, 0.75, body, size=15, color=MUTED)
        name(g, f"b1_proto{i}")
    text(sh, 0.6, 4.15, 12, 0.34, [[("■ ", {"color": SLATE}), ("real   ", {}), ("■ ", {"color": TEAL}), ("synthetic   ", {}),
                                    ("■ ", {"color": BLUE}), ("one gateway's rows      IDS = random forest or MLP", {})]],
         size=14, color=MUTED, n="b1_legend")
    g = sh.add_group_shape()
    card(g.shapes, 0.6, 4.6, 7.35, 2.27, fill=TEAL_L, line=TEAL)
    brackets(g.shapes, 0.6, 4.6, 7.35, 2.27)
    label(g.shapes, 0.85, 4.7, 6.8, "DECISION RULE · A BEATS B ONLY IF")
    eq(g.shapes, A, "eq9", 0.95, 5.13, w=6.6)
    text(g.shapes, 0.85, 5.75, 6.95, 1.05, [[("3 seeds · 1,000 paired bootstrap resamples · otherwise ", {}),
                                             ("no effect", {"bold": True})],
                                            [("Every verdict repeated over whole TCP streams", {"color": TEAL, "italic": True})]],
         size=16, color=TEXT, para_after=3)
    name(g, "b2_rule")
    g = sh.add_group_shape()
    card(g.shapes, 8.2, 4.6, 4.53, 2.27)
    label(g.shapes, 8.4, 4.68, 4.2, "CONFIG NAMES · MG = FedDP-MARGINAL")
    dec = [("B0 · B1a · B1b", "pooled real data", NAVY), ("B3 · M1–M3", "federated CVAE", ROSE),
           ("MGs · MGr", "MG, shared noise", TEAL), ("MGl", "MG, client-side DP", BLUE), ("FedMLP", "detector trained by FL", MUTED)]
    for i, (k, v, c) in enumerate(dec):
        y = 5.03 + i * 0.36
        text(g.shapes, 8.4, y, 1.75, 0.36, k, size=15, bold=True, color=c, anchor="m")
        text(g.shapes, 10.15, y, 2.5, 0.36, v, size=15, color=MUTED, anchor="m")
    name(g, "b3_decoder")

    # 13 ── RQ1 pooled ------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ1: With pooled real data, synthetic rows add almost nothing", NOTES[13])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 6.65, 4.88)
    label(g.shapes, 0.85, Y0 + 0.12, 6.0, "TEST MACRO-F1 · RANDOM FOREST · NO DP")
    cd = CategoryChartData()
    cd.categories = ["B1b · SMOTE (real)", "B1a · weights (real)", "MG · synthetic only", "B0 · imbalanced (real)",
                     "CVAE · synthetic only"]
    cd.add_series("macro-F1", (0.505, 0.496, 0.459, 0.448, 0.413))
    gf = g.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.7), Inches(Y0 + 0.5), Inches(6.45), Inches(3.75), cd)
    plot = style_chart(gf.chart, vmin=0, vmax=0.6, gap=50, cat_size=15)
    gf.chart.category_axis.reverse_order = True
    color_points(plot.series[0], [SLATE, SLATE, TEAL, SLATE, ROSE])
    label_points(plot, size=16)
    text(g.shapes, 0.85, Y0 + 4.3, 6.2, 0.45, "Every real reference needs the raw traffic pooled.", size=16, italic=True,
         bold=True, color=AMBER)
    name(g, "b1_refs")
    g = sh.add_group_shape()
    card(g.shapes, 7.5, Y0, 5.23, 4.88)
    label(g.shapes, 7.72, Y0 + 0.12, 3.0, "TAUG · SYNTHETIC + REAL")
    chip(g.shapes, 10.62, Y0 + 0.1, 1.95, 0.4, "Negative result", color=AMBER, size=15, bold=True, fill=AMBER_L)
    for i, (clf, cnt, gain, smote) in enumerate([("Random forest", "2 / 13", 0.001, 0.057), ("MLP", "9 / 13", 0.038, 0.134)]):
        y = Y0 + 0.6 + i * 1.75
        text(g.shapes, 7.72, y, 2.2, 0.4, clf, size=17, bold=True, color=NAVY)
        text(g.shapes, 7.72, y + 0.38, 2.0, 0.8, cnt, size=42, bold=True, color=NAVY)
        text(g.shapes, 7.72, y + 1.2, 2.0, 0.6, "configs pass rule (9)", size=14, italic=True, color=MUTED)
        scale = 2.05 / 0.134
        for j, (lab, v, c) in enumerate([("best synthetic", gain, TEAL), ("SMOTE", smote, SLATE)]):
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

    # 14 ── RQ1 local -------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ1: The value appears where traffic must stay local", NOTES[14])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.95, 4.88)
    brackets(g.shapes, 0.6, Y0, 5.95, 4.88)
    label(g.shapes, 0.85, Y0 + 0.12, 5.5, "LOCAL AUGMENTATION · A GATEWAY'S OWN IDS")
    cd = CategoryChartData()
    cd.categories = ["local only", "+MG ε=1", "+MG ε=5", "+MG ε=10"]
    cd.add_series("macro-F1", (0.384, 0.423, 0.426, 0.427))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(Y0 + 0.5), Inches(5.65), Inches(3.55), cd)
    plot = style_chart(gf.chart, vmin=0.30, vmax=0.45, gap=55, cat_size=15)
    color_points(plot.series[0], [SLATE, TEAL, TEAL, TEAL])
    label_points(plot, size=17)
    text(g.shapes, 0.85, Y0 + 4.08, 5.55, 0.78, [[("11, 13, 13", {"color": TEAL, "bold": True}),
                                                (" of 15 gateway-seed pairs gain", {})],
                                               [("raw differences, not rule (9) · axis starts at 0.30",
                                                 {"color": DIM, "size": 13, "italic": True})]], size=17, para_after=3)
    name(g, "b1_local")
    g = sh.add_group_shape()
    card(g.shapes, 6.8, Y0, 5.93, 3.38)
    label(g.shapes, 7.02, Y0 + 0.12, 5.5, "OR TRAIN THE DETECTOR DIRECTLY BY FL?")
    cd = CategoryChartData()
    cd.categories = ["ε = 1", "ε = 5", "ε = 10"]
    cd.add_series("FedMLP · DP-FedSGD", (0.350, 0.369, 0.389))
    cd.add_series("FedDP-Marginal (MLP)", (0.337, 0.425, 0.433))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.95), Inches(Y0 + 0.45), Inches(5.65), Inches(2.45), cd)
    plot = style_chart(gf.chart, vmin=0.25, vmax=0.48, gap=80, overlap=-10, legend=True, cat_size=15)
    for ser, c in zip(plot.series, [SLATE, TEAL]):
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
    text(g.shapes, 9.95, 5.9, 2.75, 0.95, [[("3 releases", {"color": TEAL, "bold": True, "size": 26})],
                                           [("about 0.5 MB", {"color": MUTED})]], size=16)
    name(g, "b3_cost")

    # 15 ── RQ2 -------------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ2: FedDP-Marginal leads the CVAE at every budget", NOTES[15])
    figure(sh, A, "Fig3_python", 0.6, 1.95, 6.85, 4.93, n="fig3")
    box(sh, 7.7, 1.95, 5.03, 2.25, fill=PANEL, line=LINE, shadow=True, n="b1_numsbox")
    rows = [["ε", "MG", "MGl", "CVAE"], ["1", "0.366", "0.267", "0.176"], ["5", "0.425", "0.397", "0.254"],
            ["10", "0.433", "0.406", "0.275"]]
    table(sh, 7.82, 2.03, [0.8, 1.35, 1.35, 1.3], 0.5, rows, sizes=[18, 19, 19, 19], aligns=["l", "r", "r", "r"],
          colors=[None] + [[MUTED, TEAL, BLUE, ROSE]] * 3, bolds=[False, True, True, True], n="b1_nums")
    g = sh.add_group_shape()
    card(g.shapes, 7.7, 4.35, 5.03, 1.45, fill=GREEN_L, line=GREEN)
    brackets(g.shapes, 7.7, 4.35, 5.03, 1.45, color=GREEN)
    label(g.shapes, 7.9, 4.42, 4.7, "FAIR: SAME TRUST MODEL (MGl − CVAE)", color=GREEN)
    for i, v in enumerate(["+0.092", "+0.143", "+0.131"]):
        chip(g.shapes, 7.9 + i * 1.57, 4.82, 1.45, 0.48, v, color=GREEN, size=19, bold=True, fill=PANEL)
    text(g.shapes, 7.9, 5.36, 4.75, 0.4, "all pass rule (9); shared noise widens it to +0.16–0.19", size=14, italic=True,
         color=MUTED)
    name(g, "b2_fair")
    g = sh.add_group_shape()
    card(g.shapes, 7.7, 5.95, 5.03, 0.93)
    text(g.shapes, 7.9, 5.95, 4.75, 0.93, [[("0.48–0.53 MB", {"color": TEAL, "bold": True}), ("  vs  ", {"color": DIM}),
                                            ("13.6–72.4 MB", {"color": ROSE, "bold": True})],
                                           [("per run: more than 96% less traffic", {"color": MUTED, "size": 15})]],
         size=20, anchor="m")
    name(g, "b3_traffic")

    # 16 ── RQ3 cost and leakage --------------------------------------------------------------------------------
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
    label(g.shapes, 6.08, Y0 + 0.12, 6.4, "MEMBERSHIP ATTACK ON THE RELEASED TABLES · AUC")
    base_y, top_y, lo, hi = 5.75, 3.0, 0.45, 0.60

    def yv(v):
        return base_y - (v - lo) / (hi - lo) * (base_y - top_y)
    for i, (lab, v, c) in enumerate([("no DP", 0.573, AMBER), ("ε = 1", 0.515, TEAL), ("ε = 5", 0.525, TEAL),
                                     ("ε = 10", 0.539, TEAL)]):
        x = 6.4 + i * 1.45
        box(g.shapes, x, yv(v), 0.98, base_y - yv(v), fill=c, line=None, radius=0.03)
        text(g.shapes, x - 0.25, yv(v) - 0.44, 1.48, 0.4, f"{v:.3f}", size=17, bold=True, color=c, align="c")
        text(g.shapes, x - 0.25, base_y + 0.05, 1.48, 0.36, lab, size=15, color=TEXT, align="c")
    line(g.shapes, 6.2, yv(0.5), 12.45, yv(0.5), color=NAVY, lw=1.25, dash="dash")
    text(g.shapes, 11.25, yv(0.5) - 0.36, 1.35, 0.32, "chance 0.5", size=14, italic=True, color=NAVY, align="r")
    line(g.shapes, 6.2, base_y, 12.45, base_y, color=SLATE, lw=1)
    text(g.shapes, 6.08, 6.2, 6.5, 0.6, [[("Positive control 0.835 ✓", {"color": GREEN, "bold": True}),
                                          ("   all drops pass rule (9) · axis from 0.45",
                                           {"color": MUTED})]], size=13)
    name(g, "b2_mia")
    g = sh.add_group_shape()
    box(g.shapes, 8.15, Y0 + 0.55, 4.4, 0.85, fill=VIOLET_L, line=VIOLET, lw=1.0, dash="dash")
    text(g.shapes, 8.32, Y0 + 0.55, 4.1, 0.85, "SecAgg+ alone does not change these AUCs: it hides each gateway's tables, "
         "not what the sum reveals.", size=14, color=TEXT, anchor="m")
    name(g, "b3_note")

    # 17 ── RQ3 trust and unit ----------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ3: The guarantee depends on honest gateways and on the unit", NOTES[17])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.3, 4.88)
    label(g.shapes, 0.85, Y0 + 0.12, 5.0, "MG AT TARGET ε = 5 · PER PACKET · δ = 10⁻⁵")
    for i, (lab, hh, e, c) in enumerate([("t = 5, all 5 honest", 5, "ε = 5.00", TEAL), ("t = 5, only 1 honest", 1, "ε = 14.2", AMBER),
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
    colors = [None, [TEAL, None, None, None, AMBER], [GREEN, None, None, None, None], [BLUE, None, None, None, None],
              [NAVY, None, None, None, None], [NAVY, None, ROSE, None, None]]
    box(sh, 6.15, Y0, 6.58, 3.3, fill=PANEL, line=LINE, shadow=True, n="b2_tablebox")
    table(sh, 6.22, Y0 + 0.06, [1.95, 1.95, 0.8, 0.9, 0.85], 0.53, rows, n="b2_table5", sizes=[15, 15, 16, 16, 16],
          aligns=["l", "l", "r", "r", "r"], colors=colors, bolds=[True, False, False, False, False])
    for i, (lab, val, c, light) in enumerate([("TCP-stream unit", "costs 0.03–0.05 macro-F1", AMBER, AMBER_L),
                                              ("Capture unit", "leaves only 0.09–0.18 macro-F1", ROSE, ROSE_L)]):
        y = 5.45 + i * 0.73
        g = sh.add_group_shape()
        box(g.shapes, 6.15, y, 6.58, 0.62, fill=light, line=c, lw=1.0)
        icon(g.shapes, A, "warn", c, 6.32, y + 0.12, 0.38)
        text(g.shapes, 6.9, y, 5.7, 0.62, [[(lab + "  ", {"color": c, "bold": True}), (val, {"color": TEXT})]], size=17,
             anchor="m")
        name(g, f"b3_unit{i}")

    # 18 ── RQ4 -------------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ4: The choice depends on trust, privacy and bandwidth", NOTES[18])
    g = sh.add_group_shape()
    for i, st in enumerate(["Keep valid configurations", "Apply the trust requirement", "Drop those over the ε, traffic or MIA limits",
                            "Keep the Pareto front", "Pick by the priority metric"]):
        w = 6.75 - i * 0.42
        y = 1.95 + i * 0.47
        box(g.shapes, 5.98, y, w, 0.41, fill=TEAL, alpha=0.08 + i * 0.06, line=TEAL, lw=0.75)
        text(g.shapes, 6.12, y, 0.4, 0.41, str(i + 1), size=16, bold=True, color=TEAL, anchor="m")
        text(g.shapes, 6.5, y, w - 0.6, 0.41, st, size=16, anchor="m")
    name(g, "b1_funnel")
    rows = [["Scenario", "Choice", "F1", "ε"],
            ["untrusted server, no DP", "MGs-nodp", "0.459", "∞"],
            ["cloud aggregator, ε ≤ 5", "MGd-eps5", "0.426", "5"],
            ["gateways may collude", "MGr-t2-eps5", "0.425", "7.63"],
            ["TCP-stream unit, ε ≤ 5", "MGs-strm1-eps5", "0.397", "5"]]
    box(sh, 5.98, 4.45, 6.75, 2.42, fill=PANEL, line=LINE, shadow=True, n="b2_recbox")
    table(sh, 6.05, 4.5, [2.65, 2.0, 0.95, 1.0], 0.46, rows, n="b2_recommend", sizes=[15, 15, 16, 16],
          aligns=["l", "l", "r", "r"], colors=[None] + [[None, TEAL, None, None]] * 4, bolds=[False, True, False, False])
    figure(sh, A, "Fig4_python", 0.6, 1.95, 5.15, 4.05, n="b3_fig4")
    g = sh.add_group_shape()
    card(g.shapes, 0.6, 6.12, 5.15, 0.76, fill=TEAL_L, line=TEAL)
    text(g.shapes, 0.78, 6.12, 4.9, 0.76, [[("17 / 18", {"bold": True, "color": TEAL}), (" Pareto configs are MG; ", {}),
                                           ("< 1.4 MB", {"bold": True, "color": TEAL}), (" per MG run vs 8.4–191 MB (CVAE)", {})]],
         size=15, anchor="m")
    name(g, "b3_pareto")

    # 19 ── discussion and limitations --------------------------------------------------------------------------
    s, sh = D.slide("V", "Discussion and limitations", NOTES[19])
    g = sh.add_group_shape()
    card(g.shapes, 0.6, Y0, 5.8, 4.88)
    label(g.shapes, 0.85, Y0 + 0.12, 5.4, "WHY THE MARGINAL ROUTE HOLDS UP")
    for i, (ic, t) in enumerate([("layers", "Three releases, each one sum with known sensitivity: noise added once per cell"),
                                 ("tree", "The pooled pairwise release keeps the per-cell signal high"),
                                 ("secagg", "Sums fit distributed noise and SecAgg+ exactly")]):
        y = Y0 + 0.6 + i * 0.98
        icon(g.shapes, A, ic, TEAL, 0.85, y, 0.66, ring=TEAL, ring_fill=TEAL_L)
        text(g.shapes, 1.68, y - 0.1, 4.55, 0.86, t, size=17, anchor="m")
    box(g.shapes, 0.85, Y0 + 3.6, 5.3, 1.05, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
    text(g.shapes, 1.03, Y0 + 3.6, 5.0, 1.05, [[("In return: ", {"color": AMBER, "bold": True}),
                                               ("only pairwise dependencies, via one tree", {"color": TEXT})]],
         size=17, anchor="m")
    name(g, "b1_why")
    g = sh.add_group_shape()
    card(g.shapes, 6.65, Y0, 6.08, 4.88)
    label(g.shapes, 6.9, Y0 + 0.12, 5.6, "LIMITATIONS", color=AMBER)
    lims = ["One dataset, packet level, no stream context", "18.1% of SYN training rows were sent by the broker",
            "Federation and SecAgg+ simulated on one machine", "3 seeds; preprocessing and tuning outside ε",
            "Synthetic ≠ realistic: C2ST AUC 0.9995–1.0000", "Untested: FLAIM, AIM, CVAE with shared noise"]
    for i, t in enumerate(lims):
        y = Y0 + 0.55 + i * 0.7
        box(g.shapes, 6.9, y + 0.08, 0.5, 0.42, fill=AMBER_L, line=None, radius=0.06)
        text(g.shapes, 6.9, y + 0.08, 0.5, 0.42, f"L{i + 1}", size=14, bold=True, color=AMBER, align="c", anchor="m")
        text(g.shapes, 7.55, y, 5.05, 0.58, t, size=17, anchor="m")
        if i < 5:
            line(g.shapes, 6.9, y + 0.64, 12.48, y + 0.64, color=LINE, lw=0.75)
    name(g, "b2_lims")

    # 20 ── conclusion ------------------------------------------------------------------------------------------
    s, sh = D.slide("VI", "Conclusion: useful where traffic must stay local", NOTES[20], bg="bg_end")
    hx, hy = A.end_hub
    icon(sh, A, "lock", VIOLET, hx - 0.21, hy - 0.21, 0.42, n="!!hub")
    for i, (nx, ny) in enumerate(A.end_nodes):
        icon(sh, A, "gateway", TEAL, nx - 0.14, ny - 0.14, 0.28, n=f"!!node{i}")
    tiles = [("0.366–0.433", "vs 0.176–0.275", "TSTR macro-F1 at ε = 1–10", TEAL),
             ("< 1 MB", "per run", "FedDP-Marginal traffic, three releases", TEAL),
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
    box(g.shapes, 0.6, 6.05, 7.05, 0.83, fill=AMBER_L, line=AMBER, lw=1.0, dash="dash")
    text(g.shapes, 0.8, 6.05, 6.75, 0.83, [[("No gain when real data can be pooled", {"color": AMBER, "bold": True}),
                                           ("; the guarantee is per packet unless a stream unit is chosen.", {})]],
         size=15, anchor="m")
    name(g, "b2_caveat")
    text(sh, 8.2, 5.05, 4.53, 0.8, "Thank you", size=44, bold=True, color=NAVY, align="r", anchor="b", n="b3_thanks")
    text(sh, 8.2, 5.85, 4.53, 0.38, "Questions and discussion", size=18, italic=True, color=TEAL, align="r", n="b3_q")
    text(sh, 7.55, 6.28, 5.18, 0.62, [[("Next: ", {"bold": True, "color": NAVY}),
                                      ("more IoT datasets, FLAIM and AIM, real gateways", {})]],
         size=13, color=MUTED, align="r", n="b3_next")
    return D.prs


# ---------------------------------------------------------------- speaker notes (the spoken script)
NOTES = {
1: """[~30 s]
Good morning everyone. I'm Nam-Khanh Nguyen, and on behalf of our team from the Faculty of Information Assurance at FPT University, I'll present our paper: "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in MQTT-Based IoT Gateways".
Our main finding in one sentence: federated synthetic data is not a free upgrade for every detector — its value appears where raw traffic must stay on the gateway, and there a marginal-based generator clearly outperforms a federated CVAE under the same privacy budgets.""",
2: """[~50 s]
MQTT brokers sit at the heart of many IoT deployments, and they are exposed to DoS and DDoS attacks that abuse the protocol itself [1]. The labeled traffic we need to detect them is spread across many gateways.
[CLICK] And look at how it is spread: rare attack classes are scattered unevenly — the data are non-IID — so one gateway may hold a handful of packets of a rare attack, or none at all.
[CLICK] Federated learning keeps that traffic at each gateway [2], but keeping data local is not enough: shared gradients can still reveal training records [3].
[CLICK] Two protections are usually mentioned together, but they answer different threats. SecAgg+ hides each gateway's contribution from the server, which learns only the sum [5], [6].
[CLICK] Differential privacy bounds what that sum — and any model or synthetic record derived from it — reveals about one record [7].
[CLICK] The key observation behind our design: count tables are sums over records, which is exactly what secure aggregation computes. Deep generators, by contrast, exchange full models over many rounds.""",
3: """[~45 s]
From this setting we ask four research questions.
[CLICK] RQ1: how much detection utility does federated synthetic data keep when raw traffic cannot be pooled — and does it help when it can? RQ2: at the same epsilon and delta, how does a marginal generator compare with a federated CVAE trained with DP-SGD? RQ3: what does each protection cost and protect, depending on the protected unit and on how many gateways are honest? RQ4: which configuration should a real deployment choose? These four questions are the roadmap of our results section.
[CLICK] To be clear: we do not claim a new synthesis algorithm.
[CLICK] Our contribution is the combination for IoT gateways: a three-release protocol with noise shares summed by SecAgg+, a controlled comparison with a federated CVAE, and a requirement-driven configuration guide.""",
4: """[~40 s]
On the privacy side, a recent survey [4] groups the techniques into five families. Multi-party computation, trusted execution and blockchain need heavy computation, special hardware or consensus overhead on constrained gateways, so we build on DP and secure aggregation.
[CLICK] Differential privacy [7]: we use client-side DP, meaning each gateway's own release is DP by itself. DP-SGD [12] adds noise at every training step, tracked with Rényi DP [21].
[CLICK] Secure aggregation — SecAgg [5] and its scalable variant SecAgg+ [6] — lets the server see only the sum, but it adds no noise.
[CLICK] Distributed DP [16], [17] combines the two: each client adds a share of the noise, and the secure sum carries the full noise.
[CLICK] One terminology point: client-side DP is not classical local DP. Local DP randomizes every single record, with much more noise; client-side DP protects each gateway's release as a whole.""",
5: """[~40 s]
For intrusion detection, the usual answer to rare classes is oversampling or generative models.
[CLICK] SMOTE [22] interpolates between minority records, so it needs those records pooled — exactly what a federation cannot do. GAN and VAE studies for IoT intrusion detection [8]–[11] synthesize the missing attacks, but none of them applies secure aggregation to the generator updates.
[CLICK] The alternative is marginal-based synthesis. PrivBayes [13], MST [14] and AIM [15] measure noisy low-order count tables and sample records from a graphical model — no backpropagation at all. FLAIM [18] and CaPS [19] bring this family to distributed data, but they were evaluated mainly on general tabular benchmarks, not on rare-attack detection in IoT traffic.""",
6: """[~40 s]
Table I puts the closest works side by side. The federated IoT generators have FL, IoT data and an IDS, but no secure aggregation of the generator and no distributed DP. FLAIM and CaPS have marginals and secure computation, but no IoT traffic and no downstream detection.
[CLICK] Our row is the only one that covers every column.
[CLICK] So — based on a non-systematic search and to the best of our knowledge — no prior study has: one, evaluated a federated marginal generator on IoT-MQTT traffic for rare-class detection; two, compared it with a federated deep generator under identical partitions, budgets and secure aggregation; three, combined distributed discrete DP with a working SecAgg implementation and reported the guarantee for every number of honest gateways.""",
7: """[~45 s]
Here is the system.
[CLICK] Five MQTT gateways keep their raw packets. To make them non-IID we use Dirichlet label skew with alpha equal to 0.5 [23], so some gateways see few or no packets of a rare class. Two generator routes share this architecture: FedDP-Marginal sends three releases of noisy count tables; the federated CVAE sends model updates over 30 training rounds. Both go through SecAgg+ to the server, which samples synthetic packets for the downstream IDS.
Note: the figure draws the release arrows only from Gateway 2, but every gateway sends the same way.
[CLICK] The server is honest-but-curious: it follows the protocol but inspects everything it receives. Poisoning and Byzantine gateways are out of scope. Labels, class quotas and preprocessing statistics are treated as public side information, outside epsilon.""",
8: """[~70 s]
FedDP-Marginal models 37 attributes and needs exactly three releases.
[CLICK] Release 1: each gateway counts every attribute per class on 64 fine bins and adds its noise share. From the noisy sum, the server places coarse cut points and broadcasts them back.
Release 2: gateways count all 666 attribute pairs on the coarse values, pooled over classes. Pooling is deliberate: splitting by class would divide the signal of each cell by about the number of classes while the sensitivity stays the same. From these tables the server estimates mutual information and builds a single Chow–Liu tree — equation 2 [20] — and broadcasts it.
Release 3: gateways count the root table and every tree-edge table, per class.
[CLICK] To generate, the server samples each class from the root to the leaves, as in equation 3.
[CLICK] The refined variant, MGr, fuses the noisy estimates and fits the edge tables to them. Because it only post-processes released values, it costs no extra privacy budget.
Every release is a single sum — and that is what makes the next two slides possible.""",
9: """[~50 s]
Because every release is a sum, the privacy accounting is exact.
[CLICK] Sensitivity: one packet adds one count to one cell of every table it touches, so a release of M_r tables has known L1 and L2 sensitivities. To protect a TCP stream or a capture of up to m packets, we multiply them by m — equation 4.
[CLICK] Each cell gets Skellam noise, which has zero mean and is closed under summation. The Rényi bound of Agarwal et al., Corollary 3.6 [17], gives equation 5 for each release.
[CLICK] The three releases add up in RDP, and equation 6 [24] converts the total into epsilon and delta.
[CLICK] The number of coarse bins and the budget split are chosen on validation data only: 16, 16 and 8 coarse bins at epsilon 1, 5 and 10.""",
10: """[~50 s]
Now the integer noise.
[CLICK] Each gateway adds Skellam noise with variance mu over t to every cell, and SecAgg+ sums the noisy integer tables modulo 2 to the 32 — equation 7. With all gateways honest, the sum carries the full variance mu. Secure aggregation adds no rounding error, and it receives no privacy credit.
[CLICK] Splitting the noise is valid because each release is one sum. The client-side variant, MGl, instead adds the full mu at every gateway: it trusts nobody, at the price of K times the noise.
[CLICK] The CVAE baseline cannot do this. It is trained with FedAvg for 30 rounds of 2 local epochs. M1 adds DP-SGD noise at every local step, M2 uses SecAgg+, and M3 combines both. Because its noise lives inside each gateway's optimization, the CVAE provides client-side DP only — even with SecAgg+.""",
11: """[~40 s]
We use the DoS/DDoS-MQTT-IoT dataset [1]: 39 million packets.
[CLICK] After merging the DoS and DDoS variants of each attack family, we have six classes. Normal traffic dominates at 64 percent; the four rare classes together are only 4.5 percent.
[CLICK] Normal traffic is published only as PCAP, so we exported it with the authors' settings, which reproduce their attack rows exactly in 47 of 48 captures. Identifiers were removed, and no single column reaches a macro-F1 above 0.9, so there is no shortcut feature.
[CLICK] Training has 88,500 rows with a 60-to-1 imbalance between NORMAL and WILL. Validation — 12,000 rows — is used for all tuning; the class-balanced test set of 30,000 rows is used only once.""",
12: """[~45 s]
All protocols are scored on that same real test set.
[CLICK] TRTR trains on pooled real data — these are the references. TSTR trains only on 5,000 synthetic rows per class — what a federation gets without pooling. TAug adds synthetic rows to pooled real data. Local augmentation lets each gateway top up the classes it lacks. The IDS is a random forest or an MLP.
[CLICK] Every comparison uses one decision rule, equation 9: we call a difference an effect only if the 95 percent bootstrap interval excludes zero AND the difference is larger than the seed standard deviation. We use 3 seeds and 1,000 paired bootstrap resamples, and every verdict is repeated with a bootstrap over whole TCP streams.
[CLICK] One more thing for the next slides — this is how to read the configuration names: B for real data, M1 to M3 for the CVAE, MG for FedDP-Marginal.""",
13: """[~45 s]
RQ1 starts with an honest negative result.
[CLICK] With all real data pooled, a random forest reaches 0.448 macro-F1; class weights give 0.496 and SMOTE 0.505. Without DP, training only on synthetic data reaches 0.459 for FedDP-Marginal and 0.413 for the CVAE — the level of the imbalanced real reference, with no raw packet leaving a gateway. But every real reference here requires pooling raw traffic.
[CLICK] And adding synthetic rows to pooled real data barely helps. With the random forest, only 2 of 13 generator configurations pass our rule, by at most 0.001, against 0.057 for SMOTE. With the MLP, 9 of 13 pass, but by at most 0.038, against 0.134 for SMOTE. Rare-class recall moves by at most 0.007 for any generator, against +0.070 to +0.096 for class weights and SMOTE. So the conclusion does not change: when real data can be pooled, synthetic data does not improve the IDS.""",
14: """[~45 s]
The picture changes when the comparison is the gateway itself.
[CLICK] A gateway's own IDS, trained on its local non-IID rows, reaches 0.384. Topping up the classes it lacks with FedDP-Marginal data raises this to 0.423, 0.426 and 0.427 at epsilon 1, 5 and 10. 11, 13 and 13 of the 15 gateway-seed pairs gain — note these are raw differences, not verdicts of equation 9.
[CLICK] Could we skip synthetic data and train the detector directly by FL? With shared noise, DP-FedSGD reaches 0.350, 0.369 and 0.389, against 0.337, 0.425 and 0.433 for FedDP-Marginal with the same MLP: no effect at epsilon 1, then a loss for the direct route at 5 and 10.
[CLICK] And the direct route needs 2,593 rounds and about 7.7 gigabytes, against three releases of about half a megabyte.""",
15: """[~60 s]
RQ2: at equal budgets, FedDP-Marginal leads the CVAE everywhere.
[CLICK] In Figure 3, FedDP-Marginal with shared noise reaches 0.366, 0.425 and 0.433 at epsilon 1, 5 and 10. The best CVAE configuration stays at 0.176, 0.254 and 0.275.
[CLICK] But that is not the fair comparison, because the CVAE only has client-side DP. The fair comparison under the same trust model is MGl, which also adds all of its noise at each gateway: 0.267, 0.397 and 0.406. It still beats the CVAE by 0.092, 0.143 and 0.131, and all three pass our decision rule. Sharing the noise across honest gateways widens the gap to 0.16 to 0.19.
[CLICK] And communication: about half a megabyte per run for FedDP-Marginal — 0.48 to 0.53 — against 13.6 to 72.4 megabytes for the CVAE. That is more than 96 percent less traffic at every budget.""",
16: """[~45 s]
RQ3: what does each protection cost, and what does it protect?
[CLICK] SecAgg+ is cheap for FedDP-Marginal: 1.39 times the bytes per round and 1.06 times the time. Utility is unchanged, because the secure sum equals the exact sum.
[CLICK] DP measurably reduces leakage from the released tables. Our membership attack passes its positive control at 0.835. Its AUC is 0.573 without DP and drops to 0.515, 0.525 and 0.539 at epsilon 1, 5 and 10 — all drops pass our rule. In absolute terms, the leakage is small in both cases.
[CLICK] Note that SecAgg+ alone does not change these AUC numbers: it hides each gateway's tables, not what their sum reveals.""",
17: """[~45 s]
The guarantee also depends on trust and on the protected unit.
[CLICK] Our epsilon of 5 holds per packet, with delta 10 to the minus 5, when all five gateways add their noise share. If only one gateway is honest, it degrades to 14.2. A threshold t equal to 3 keeps epsilon at or below 5 whenever any three gateways are honest.
[CLICK] As Table V shows, that threshold costs almost nothing: 0.420 against 0.425. Client-side DP keeps epsilon 5 for any number of honest gateways, at 0.397.
[CLICK] Protecting a whole TCP stream costs 0.03 to 0.05 macro-F1. Protecting a whole capture is only possible by capping each capture at a few dozen packets, and then too little data remains: 0.09 to 0.18.""",
18: """[~45 s]
So which configuration should a deployment pick? A single utility ranking does not settle it.
[CLICK] Our rule has five steps: keep valid configurations, apply the trust requirement, drop those over the epsilon, traffic or MIA limits, keep the Pareto front, and pick by the priority metric.
[CLICK] A few outcomes from Table VI: an untrusted server without DP takes MGs-nodp; a cloud aggregator at epsilon 5 takes MGd-eps5; a consortium where gateways may collude takes MGr-t2-eps5, at an effective epsilon of 7.63; and stream-level privacy takes MGs-strm1-eps5.
[CLICK] Figure 4 shows why FedDP-Marginal dominates: 17 of the 18 configurations on the Pareto front are marginal, and every variant stays below 1.4 megabytes per run, against 8.4 to 191 megabytes for the CVAE routes.""",
19: """[~40 s]
Why does the marginal route hold up under DP?
[CLICK] It spends its budget on three releases, each a single sum with known sensitivity, so noise is added once per cell; the pooled pairwise release keeps the signal high; and sums are exactly what distributed noise and SecAgg fit. The price: it captures only pairwise dependencies through one tree.
[CLICK] Our limitations, stated upfront: one dataset at packet level; 18.1 percent of the SYN training rows are packets sent by the broker; the federation, including SecAgg+, was simulated on one machine; three seeds, with preprocessing and tuning outside epsilon. Synthetic rows are still easy to tell from real ones — C2ST AUC close to 1. And we have not yet compared against FLAIM, AIM, or a CVAE with distributed noise.""",
20: """[~30 s]
To conclude.
[CLICK] FedDP-Marginal kept 0.366 to 0.433 macro-F1 at epsilon 1 to 10, against 0.176 to 0.275 for the federated CVAE, with under one megabyte per run. SecAgg+ cost little and no utility, and DP measurably reduced table leakage.
[CLICK] Synthetic data will not improve a detector whose real data can be pooled — but it is useful where traffic must stay local.
[CLICK] So: choose the protection from your deployment requirements, and know its cost in advance. Next, we will test other IoT datasets, compare with FLAIM and AIM, and measure on real gateways. Thank you — I'm happy to take your questions.""",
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
    ap.add_argument("--work", type=Path, default=Path(tempfile.gettempdir()) / "ppfeddata_slides")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--png", type=Path, default=None)
    ap.add_argument("--no-powerpoint", action="store_true")
    a = ap.parse_args()
    A = Assets(a.work)
    A.backgrounds()
    A.equations()
    A.figures()
    prs = build(A)
    prs.save(a.out)
    print("wrote", a.out)
    if not a.no_powerpoint:
        powerpoint_pass(a.out.resolve(), a.png)


if __name__ == "__main__":
    main()
