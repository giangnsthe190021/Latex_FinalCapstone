"""20-slide PowerPoint deck for the IEEE paper, with Morph transitions, click builds and the spoken script in the notes.

Content follows huong_dan/HUONG_DAN_LAM_SLIDE.md (slide order = Sections I-VI of the paper) and the numbers of main.pdf on the IEEE
branch. The four paper figures are used once each (slides 7, 8, 15, 18); every other visual is drawn natively in PowerPoint
(shapes, charts, tables) or is a Segoe Fluent icon, so nothing is taken from the web.

Visual system ("SOC console"): deep navy background with a dot grid, cyan = protected / FedDP-Marginal, violet = SecAgg+,
amber = risk or leakage, rose = attack / CVAE, green = passes the decision rule. Fonts that ship with Windows:
Bahnschrift (headings), Segoe UI (body), Consolas (labels and numbers).

Shapes named b<N>[w]_... appear on click N (w = wipe from the left, otherwise fade); several shapes with the same N appear together.
Shapes named !!... keep their name on every slide, so Morph holds the frame still and moves the section marker.

Usage (Windows, PowerPoint and MiKTeX installed; pip install python-pptx pymupdf pillow pywin32):
    python scripts/make_slides.py                      # writes PPFedData_Slides.pptx and a PDF copy
    python scripts/make_slides.py --png out_dir        # also exports every slide as PNG for checking
"""
from __future__ import annotations

import argparse
import math
import os
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf
from lxml import etree
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "PPFedData_Slides.pptx"

# ---------------------------------------------------------------- palette and fonts
BG, PANEL, PANEL2, LINE = "070E1A", "0D1828", "122238", "22385A"
TEXT, MUTED, DIM = "E8EEF6", "9AABC3", "5F7391"
CYAN, VIOLET, AMBER, ROSE, GREEN, SLATE = "36D6F0", "A78BFA", "F6A93B", "F2668B", "4ADE80", "4A6A90"
H, H2, B, M, SYM = "Bahnschrift SemiBold", "Bahnschrift", "Segoe UI", "Consolas", "Segoe UI Symbol"

SW, SH = 13.333, 7.5
SECTIONS = ["I", "II", "III", "IV", "V", "VI"]
SECTION_NAMES = {"I": "INTRODUCTION", "II": "RELATED WORK", "III": "SYSTEM MODEL AND METHODOLOGY",
                 "IV": "EXPERIMENTAL SETUP", "V": "RESULTS AND DISCUSSION", "VI": "CONCLUSION"}

ICON = {"gateway": 0xE968, "lock": 0xE72E, "shieldlock": 0xE705, "shield": 0xEA18, "shieldwarn": 0xE730,
        "secagg": 0xED5D, "warn": 0xE7BA, "key": 0xE8D7, "chart": 0xE9D2, "pulse": 0xE9D9, "tree": 0xF22C,
        "bolt": 0xE945, "funnel": 0xE71C, "doc": 0xE8A5, "check": 0xEE92, "bulb": 0xEA80, "gauge": 0xEC4A,
        "sliders": 0xE9E9, "cube": 0xF158, "globe": 0xE774, "settings": 0xE713, "search": 0xE71E, "cpu": 0xE950,
        "list": 0xE8FD, "cloud": 0xE753, "broadcast": 0xE704, "clock": 0xECC5, "layers": 0xE81E}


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

    # backgrounds ------------------------------------------------------------
    def backgrounds(self):
        W, Hh = 1920, 1080
        rnd = random.Random(7)

        def base():
            img = Image.new("RGB", (W, Hh), "#" + BG)
            glow = Image.new("RGB", (W, Hh), (0, 0, 0))
            g = ImageDraw.Draw(glow)
            for r in range(900, 0, -12):          # soft radial light top-left
                c = int(26 * (1 - r / 900) ** 1.6)
                g.ellipse((260 - r, 120 - r, 260 + r, 120 + r), fill=(int(c * 0.35), int(c * 0.75), c))
            img = ImageChops.add(img, glow)
            d = ImageDraw.Draw(img, "RGBA")
            for x in range(24, W, 36):            # dot grid
                for y in range(24, Hh, 36):
                    d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(60, 90, 130, 70))
            for i, r in enumerate(range(160, 900, 110)):   # faint radar arcs, bottom right
                d.arc((W + 40 - r, Hh + 60 - r, W + 40 + r, Hh + 60 + r), 180, 270, fill=(54, 214, 240, 16 - i), width=1)
            return img

        main = base()
        main.save(self.dir / "bg_main.png")

        self.hub, self.nodes = self._network(base, "bg_title", (1460, 520), 1.0, rnd)
        self.end_hub, self.end_nodes = self._network(base, "bg_end", (1585, 455), 0.6, rnd)

    def _network(self, base, fname, hub, k, rnd):
        W, Hh = 1920, 1080
        art = base()
        layer = Image.new("RGBA", (W, Hh), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        nodes = [(hub[0] + 300 * k * math.cos(math.radians(a)), hub[1] + 300 * k * math.sin(math.radians(a)))
                 for a in (-90, -18, 54, 126, 198)]
        for r in (380 * k, 470 * k):
            for a in range(0, 360, 6):
                if (a // 6) % 2 == 0:
                    d.arc((hub[0] - r, hub[1] - r, hub[0] + r, hub[1] + r), a, a + 3, fill=(54, 214, 240, 60), width=2)
        for i, n in enumerate(nodes):         # spokes and ring
            d.line([n, hub], fill=(54, 214, 240, 150), width=3)
            m = nodes[(i + 1) % 5]
            d.line([n, m], fill=(167, 139, 250, 70), width=2)
            for t in (0.3, 0.55, 0.8):        # packets on the spokes
                px, py = n[0] + (hub[0] - n[0]) * t, n[1] + (hub[1] - n[1]) * t
                d.rectangle((px - 5 * k, py - 5 * k, px + 5 * k, py + 5 * k), fill=(54, 214, 240, 210))
        for _ in range(70):                   # constellation dust
            a, r = rnd.uniform(0, 2 * math.pi), rnd.uniform(330 * k, 640 * k)
            x, y = hub[0] + r * math.cos(a), hub[1] + r * math.sin(a) * 0.8
            s = rnd.choice((1, 1, 2, 3))
            d.ellipse((x - s, y - s, x + s, y + s), fill=(154, 171, 195, rnd.randint(40, 140)))
        rn, rh = 52 * k, 86 * k
        for n in nodes:
            d.ellipse((n[0] - rn, n[1] - rn, n[0] + rn, n[1] + rn), fill=(13, 24, 40, 255), outline=(54, 214, 240, 230), width=3)
        d.ellipse((hub[0] - rh, hub[1] - rh, hub[0] + rh, hub[1] + rh), fill=(13, 24, 40, 255), outline=(167, 139, 250, 255),
                  width=4)
        blur = layer.filter(ImageFilter.GaussianBlur(10))
        art = art.convert("RGBA")
        art.alpha_composite(blur)
        art.alpha_composite(layer)
        art.convert("RGB").save(self.dir / f"{fname}.png")
        return (hub[0] / 144, hub[1] / 144), [(x / 144, y / 144) for x, y in nodes]

    # equations ---------------------------------------------------------------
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
        tex = [r"\documentclass[12pt]{article}", r"\usepackage{amsmath,amssymb,xcolor}",
               r"\usepackage[active,tightpage]{preview}", r"\setlength\PreviewBorder{2pt}", r"\begin{document}"]
        tex += [r"\begin{preview}\color{white}$\displaystyle " + v + r"$\end{preview}" for v in self.EQS.values()]
        tex.append(r"\end{document}")
        (self.dir / "eqs.tex").write_text("\n".join(tex), encoding="utf-8")
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "eqs.tex"], cwd=self.dir, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.eq_size = {}
        for page, name in zip(pymupdf.open(self.dir / "eqs.pdf"), self.EQS):
            pix = page.get_pixmap(dpi=600, alpha=True)
            pix.save(self.dir / f"{name}.png")
            self.eq_size[name] = (pix.width / 600, pix.height / 600)   # natural size in inches (12 pt body)

    def figures(self):
        self.fig_size = {}
        crops = {"Fig2": (430, 0, 1720, 709)}           # Fig. 2 has wide white margins (guide: crop margins only)
        for n in ("fig1_architecture", "Fig2", "Fig3_python", "Fig4_python"):
            pix = pymupdf.open(ROOT / "graphics/paper" / f"{n}.pdf")[0].get_pixmap(dpi=300)
            p = self.dir / f"{n}.png"
            pix.save(p)
            if n in crops:
                Image.open(p).crop(crops[n]).save(p)
            w, h = Image.open(p).size
            self.fig_size[n] = w / h


# ---------------------------------------------------------------- low-level shape helpers
def _alpha(fill_fore_color_elm_parent, alpha: float):
    """Add <a:alpha> to the solid fill colour (python-pptx has no transparency API)."""
    clr = fill_fore_color_elm_parent
    for c in clr.iter():
        if c.tag in (qn("a:srgbClr"), qn("a:schemeClr")):
            a = etree.SubElement(c, qn("a:alpha"))
            a.set("val", str(int(alpha * 100000)))
            return


def name(shape, n):
    if n:
        shape.name = n
    return shape


def box(sh, x, y, w, h, fill=PANEL, line=LINE, lw=0.75, radius=0.06, alpha=None, n=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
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
            ln = s.line._get_or_add_ln()
            pd = etree.SubElement(ln, qn("a:prstDash"))
            pd.set("val", dash)
    if not shadow:
        sp = s._element.spPr
        etree.SubElement(sp, qn("a:effectLst"))
    s.text_frame.text = ""
    return name(s, n)


def text(sh, x, y, w, h, paras, size=14, color=TEXT, font=B, bold=False, align="l", anchor="t", n=None, margin=0,
         spacing=None, para_after=0, italic=False, wrap=True):
    """paras: str | list of paragraphs; a paragraph is str or list of (text, opts) runs. opts: color, font, size, bold, italic,
    sub, sup."""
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
            if o.get("sub") or o.get("sup"):
                r._r.get_or_add_rPr().set("baseline", "-25000" if o.get("sub") else "30000")
    return name(tb, n)


def line(sh, x1, y1, x2, y2, color=LINE, lw=1.0, arrow=False, dash=None, n=None, head="triangle"):
    c = sh.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash:
        pd = etree.SubElement(ln, qn("a:prstDash"))
        pd.set("val", dash)
    if arrow:
        te = etree.SubElement(ln, qn("a:tailEnd"))
        te.set("type", head)
        te.set("w", "med")
        te.set("len", "med")
    return name(c, n)


def brackets(sh, x, y, w, h, color=CYAN, L=0.16, lw=1.5, n=None):
    """HUD-style corner brackets: the deck's motif for 'this is the protected / key element'."""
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


def icon(sh, A, key, color, x, y, s, n=None, ring=None, ring_fill=PANEL2):
    """Icon, optionally inside a filled circle with a coloured ring."""
    if ring:
        g = sh.add_group_shape()
        c = box(g.shapes, x, y, s, s, fill=ring_fill, line=ring, lw=1.25, shape=MSO_SHAPE.OVAL)
        pic(g.shapes, A.icon(key, color), x + s * 0.22, y + s * 0.22, s * 0.56, s * 0.56)
        return name(g, n)
    return pic(sh, A.icon(key, color), x, y, s, s, n=n)


def chip(sh, x, y, w, h, label, color=CYAN, size=11, fill=PANEL2, font=M, n=None, bold=False, align="c", dash=None,
         text_color=None):
    g = sh.add_group_shape()
    box(g.shapes, x, y, w, h, fill=fill, line=color, lw=1.0, radius=h / 2, dash=dash)
    text(g.shapes, x + 0.12, y, w - 0.24, h, label, size=size, color=text_color or color, font=font, anchor="m", align=align,
         bold=bold)
    return name(g, n)


def eq(sh, A, key, x, y, w=None, h=None, scale=None, n=None):
    nw, nh = A.eq_size[key]
    if scale:
        w, h = nw * scale, nh * scale
    elif w:
        h = w * nh / nw
    else:
        w = h * nw / nh
    return pic(sh, A.dir / f"{key}.png", x, y, w, h, n=n)


def figure(sh, A, key, x, y, w, h, n=None, pad=0.14):
    """Paper figure on a white 'evidence panel' (the figures have white backgrounds), fitted inside w x h."""
    g = sh.add_group_shape()
    box(g.shapes, x, y, w, h, fill="FFFFFF", line=None, radius=0.1)
    r = A.fig_size[key]
    iw, ih = w - 2 * pad, h - 2 * pad
    if iw / ih > r:
        fw, fh = ih * r, ih
    else:
        fw, fh = iw, iw / r
    pic(g.shapes, A.dir / f"{key}.png", x + (w - fw) / 2, y + (h - fh) / 2, fw, fh)
    return name(g, n)


def set_cell(cell, txt, size=12, color=TEXT, font=B, bold=False, fill=None, align="l", border=LINE):
    cell.text = ""
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    runs = [(txt, {})] if isinstance(txt, str) else txt
    for t, o in runs:
        r = p.add_run()
        r.text = t
        r.font.size = Pt(o.get("size", size))
        r.font.name = o.get("font", font)
        r.font.bold = o.get("bold", bold)
        r.font.color.rgb = rgb(o.get("color", color))
    p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = cell.margin_right = Inches(0.08)
    cell.margin_top = cell.margin_bottom = Inches(0.03)
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = etree.SubElement(tcPr, qn(tag))
        if tag == "a:lnB":
            ln.set("w", "9525")
            sf = etree.SubElement(ln, qn("a:solidFill"))
            etree.SubElement(sf, qn("a:srgbClr")).set("val", border)
        else:
            ln.set("w", "0")
            etree.SubElement(ln, qn("a:noFill"))
    if fill:
        sf = etree.SubElement(tcPr, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr")).set("val", fill)
    else:
        etree.SubElement(tcPr, qn("a:noFill"))


def table(sh, x, y, col_w, row_h, rows, n=None, header_color=MUTED, sizes=None, aligns=None, fills=None, colors=None,
          fonts=None):
    gf = sh.add_table(len(rows), len(col_w), Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * len(rows)))
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is None:
        sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
    sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"       # No Style, No Grid
    for j, w in enumerate(col_w):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            hdr = i == 0
            set_cell(tbl.cell(i, j), val, size=(sizes[j] if sizes else 12) if not hdr else 10.5,
                     color=header_color if hdr else (colors[i][j] if colors and colors[i] and colors[i][j] else TEXT),
                     font=M if hdr else (fonts[j] if fonts else B), bold=False,
                     fill=(fills[i] if fills and fills[i] else None), align=aligns[j] if aligns else "l",
                     border=LINE if not hdr else DIM)
    return name(gf, n)


def style_chart(chart, vmin=None, vmax=None, fmt="0.000", label_size=12, gap=70, overlap=None, axis_visible=True,
                legend=False, major=None):
    cs = chart._chartSpace
    sp = cs.find(qn("c:spPr"))
    if sp is None:
        sp = etree.Element(qn("c:spPr"))
        cs.find(qn("c:chart")).addnext(sp)
    etree.SubElement(sp, qn("a:noFill"))
    ln = etree.SubElement(sp, qn("a:ln"))
    etree.SubElement(ln, qn("a:noFill"))
    chart.font.name = M
    chart.font.size = Pt(11)
    chart.font.color.rgb = rgb(MUTED)
    chart.has_title = False
    chart.has_legend = legend
    if legend:
        chart.legend.include_in_layout = False
        chart.legend.font.color.rgb = rgb(MUTED)
        chart.legend.font.size = Pt(11)
    va = chart.value_axis
    if vmin is not None:
        va.minimum_scale = vmin
    if vmax is not None:
        va.maximum_scale = vmax
    if major:
        va.major_unit = major
    va.has_major_gridlines = axis_visible
    if axis_visible:
        va.major_gridlines.format.line.color.rgb = rgb("1A2C47")
        va.major_gridlines.format.line.width = Pt(0.5)
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(10)
    va.tick_labels.font.color.rgb = rgb(DIM)
    va.tick_labels.number_format = "0.00"
    va.tick_labels.number_format_is_linked = False
    va.visible = axis_visible
    ca = chart.category_axis
    ca.format.line.color.rgb = rgb(LINE)
    ca.tick_labels.font.size = Pt(11)
    ca.tick_labels.font.color.rgb = rgb(MUTED)
    ca.has_major_gridlines = False
    plot = chart.plots[0]
    plot.gap_width = gap
    if overlap is not None:
        plot.overlap = overlap
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = fmt
    dl.number_format_is_linked = False
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size = Pt(label_size)
    dl.font.color.rgb = rgb(TEXT)
    dl.font.name = M
    return plot


def label_points(plot, fmt="{:.3f}", size=12, color=TEXT):
    """Data labels as fixed text, so a Vietnamese (or any comma-decimal) locale still shows 0.505, not 0,505."""
    for ser in plot.series:
        for i, v in enumerate(ser.values):
            dl = ser.points[i].data_label
            tf = dl.text_frame
            tf.text = fmt.format(v)
            r = tf.paragraphs[0].runs[0]
            r.font.size, r.font.name = Pt(size), M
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
    el = etree.fromstring(xml)
    sld = slide._element
    clr = sld.find(qn("p:clrMapOvr"))
    (clr if clr is not None else sld.find(qn("p:cSld"))).addnext(el)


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
            text(sh, 0.6, 0.36, 7.5, 0.3, [[(f"{section}", {"color": CYAN}), ("  /  ", {"color": DIM}),
                                            (SECTION_NAMES[section], {"color": MUTED})]],
                 size=11, font=M, n="!!tag")
            x0 = SW - 0.6 - 6 * 0.5 + 0.08
            for i, sec in enumerate(SECTIONS):
                x = x0 + i * 0.5
                text(sh, x, 0.24, 0.42, 0.2, sec, size=8, font=M, color=CYAN if sec == section else DIM, align="c",
                     n=f"!!raillbl{i}")
                box(sh, x, 0.48, 0.42, 0.055, fill="1C2D47", line=None, radius=0.02, n=f"!!rail{i}")
            k = SECTIONS.index(section)
            box(sh, x0 + k * 0.5, 0.48, 0.42, 0.055, fill=CYAN, line=None, radius=0.02, n="!!marker")
            text(sh, 0.6, 0.72, 12.13, 1.05, title, size=28 if len(title) <= 64 else 25, font=H, color=TEXT, n="!!title",
                 spacing=0.95)
            text(sh, 0.6, 7.02, 6, 0.25, [[("PP-FedData", {"color": MUTED}), ("  ·  IEEE NICE–TEAS ASIA 2026", {"color": DIM})]],
                 size=9, font=M, n="!!foot")
            text(sh, SW - 0.6 - 1.2, 7.0, 1.2, 0.28, [[(f"{self.n:02d}", {"color": CYAN}), (" / 20", {"color": DIM})]],
                 size=10, font=M, align="r", n="!!page")
        s.notes_slide.notes_text_frame.text = notes
        morph(s)
        return s, sh


# ---------------------------------------------------------------- slides
def build(A: Assets) -> Presentation:
    D = Deck(A)

    # 1 ── title ------------------------------------------------------------------------------------------------
    s, sh = D.slide(None, "", NOTES[1], bg="bg_title")
    text(sh, 0.7, 0.85, 7.4, 0.3, [[("IEEE NICE–TEAS ASIA 2026", {"color": CYAN}), ("  ·  PAPER PRESENTATION", {"color": DIM})]],
         size=12, font=M, n="!!tag")
    text(sh, 0.7, 1.35, 7.3, 2.75, "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in "
         "MQTT-Based IoT Gateways", size=34, font=H, spacing=0.95, n="!!title")
    text(sh, 0.7, 4.2, 7.0, 0.7, [[("PP-FedData", {"color": CYAN, "font": H2}),
                                   ("  —  federated synthetic MQTT traffic under differential privacy and SecAgg+",
                                    {"color": MUTED})]], size=16)
    text(sh, 0.7, 5.2, 7.6, 0.75, ["Nam-Khanh Nguyen  ·  Son-Truong-Giang Nguyen  ·  Tri-Dung Nguyen  ·  Duc-Lam Vu",
                                   "Trong-Hoang-Dat Nguyen  ·  Anh-Nhat Nguyen  ·  Thanh-Tuan Nguyen  ·  Minh-Tri Luu"],
         size=12.5, color=TEXT, para_after=3)
    text(sh, 0.7, 5.95, 7.6, 0.3, "Faculty of Information Assurance  ·  FPT University  ·  Hanoi, Vietnam", size=11, font=M,
         color=MUTED)
    chip(sh, 0.7, 6.5, 3.6, 0.38, [[("PRESENTED BY  ", {"color": DIM}), ("Nam-Khanh Nguyen", {"color": TEXT})]],
         color=LINE, size=10.5, align="l")
    hx, hy = A.hub
    icon(sh, A, "lock", VIOLET, hx - 0.32, hy - 0.32, 0.64, n="!!hub")
    for i, (nx, ny) in enumerate(A.nodes):
        icon(sh, A, "gateway", CYAN, nx - 0.2, ny - 0.2, 0.4, n=f"!!node{i}")
    text(sh, hx - 1.8, hy + 2.55, 3.6, 0.3, "K = 5 gateways  ·  one protected sum", size=10, font=M, color=DIM, align="c")

    # 2 ── motivation -------------------------------------------------------------------------------------------
    s, sh = D.slide("I", "Rare attacks are scattered, and each protection answers a different threat", NOTES[2])
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 2.0, 6.15, 3.95, fill=PANEL, alpha=0.85)
    text(g.shapes, 0.85, 2.15, 5.6, 0.3, "WHERE THE LABELED TRAFFIC LIVES", size=10.5, font=M, color=MUTED)
    icon(g.shapes, A, "broadcast", TEXT, 0.88, 2.58, 0.42)
    text(g.shapes, 1.42, 2.55, 5.1, 0.5, [[("MQTT broker", {"bold": True}), ("  under protocol-level DoS / DDoS [1]",
                                                                            {"color": MUTED})]], size=13, anchor="m")
    for k, xx in enumerate((5.55, 5.9, 6.25)):
        icon(g.shapes, A, "bolt", ROSE, xx, 2.62, 0.3)
    name(g, "b1_gateways")
    shares = [[50, 34, 6, 0, 6, 4], [62, 30, 0, 8, 0, 0], [40, 44, 8, 2, 0, 6], [70, 26, 0, 0, 4, 0], [55, 35, 3, 4, 3, 0]]
    cols = [SLATE, "35557C", AMBER, "F59E0B", "FBBF24", "FDE68A"]
    for k, sh_ in enumerate(shares):
        y = 3.25 + k * 0.42
        text(g.shapes, 0.85, y, 0.9, 0.3, f"GW {k + 1}", size=11, font=M, color=CYAN, anchor="m")
        x = 1.75
        for v, c in zip(sh_, cols):
            if v:
                wv = 4.6 * v / 100
                box(g.shapes, x, y + 0.04, wv - 0.02, 0.22, fill=c, line=None, radius=0.02)
                x += wv
        missing = sum(1 for v in sh_[2:] if v == 0)
        text(g.shapes, 6.42, y, 0.3, 0.3, "" if not missing else f"-{missing}", size=10, font=M, color=AMBER, anchor="m")
    text(g.shapes, 0.85, 5.38, 5.8, 0.5, [[("■ ", {"color": SLATE}), ("common   ", {"color": MUTED}),
                                         ("■ ", {"color": AMBER}), ("rare attack classes   ", {"color": MUTED}),
                                         ("-n ", {"color": AMBER, "font": M}),
                                         ("rare classes missing at that gateway (non-IID)", {"color": MUTED})]],
         size=10.5)
    g2 = sh.add_group_shape()
    box(g2.shapes, 7.05, 2.0, 5.68, 1.15, fill=PANEL2, line=AMBER, lw=0.75, dash="dash")
    icon(g2.shapes, A, "warn", AMBER, 7.3, 2.33, 0.45)
    text(g2.shapes, 7.95, 2.1, 4.65, 0.95, [[("FL keeps traffic at each gateway [2] ", {"bold": True}),
                                            ("— but shared gradients can still reveal training records [3].",
                                             {"color": MUTED})]], size=13, anchor="m")
    name(g2, "b2_flleak")
    for i, (title, body, ic, col) in enumerate([
        ("Threat 1 · the server inspects each update", "SecAgg+ hides each gateway's contribution; the server learns "
         "only the sum [5], [6].", "secagg", VIOLET),
        ("Threat 2 · the released sum reveals a record", "DP bounds what the sum — and any model or synthetic record "
         "derived from it — reveals about one record [7].", "shieldlock", CYAN)]):
        y = 3.35 + i * 1.35
        gg = sh.add_group_shape()
        box(gg.shapes, 7.05, y, 5.68, 1.2, fill=PANEL)
        icon(gg.shapes, A, ic, col, 7.25, y + 0.25, 0.7, ring=col)
        text(gg.shapes, 8.15, y + 0.12, 4.45, 0.35, title, size=13.5, font=H2, color=col)
        text(gg.shapes, 8.15, y + 0.47, 4.45, 0.7, body, size=12, color=MUTED)
        name(gg, f"b{3 + i}_threat{i}")
    g3 = sh.add_group_shape()
    box(g3.shapes, 0.6, 6.15, 12.13, 0.68, fill=PANEL2, line=None)
    brackets(g3.shapes, 0.6, 6.15, 12.13, 0.68, color=CYAN, L=0.14)
    icon(g3.shapes, A, "key", CYAN, 0.85, 6.3, 0.38)
    text(g3.shapes, 1.4, 6.15, 11.2, 0.68, [[("Count tables are sums over records — exactly what secure aggregation computes.",
                                             {"bold": True}),
                                            ("  Deep generators ship full models every round.", {"color": MUTED})]],
         size=13, anchor="m")
    name(g3, "b5_insight")

    # 3 ── RQs --------------------------------------------------------------------------------------------------
    s, sh = D.slide("I", "Four research questions, no new synthesis algorithm", NOTES[3])
    rqs = [("RQ1", "Utility", "IDS utility of federated synthetic data when raw traffic cannot be pooled — and when it can", "V-A"),
           ("RQ2", "Generators", "FedDP-Marginal vs a federated CVAE with DP-SGD at the same (ε, δ)", "V-B"),
           ("RQ3", "Protection", "What DP, SecAgg+ and both cost and protect, by protected unit and honest gateways", "V-C"),
           ("RQ4", "Choice", "Which configuration fits a deployment's trust, privacy and bandwidth needs", "V-D")]
    line(sh, 0.6, 2.32, 12.73, 2.32, color=LINE, lw=1.0, dash="sysDot", n="b1_rqline")
    for i, (code, lab, body, sec) in enumerate(rqs):
        x = 0.6 + i * 3.095
        g = sh.add_group_shape()
        box(g.shapes, x, 2.05, 2.85, 2.2, fill=PANEL)
        box(g.shapes, x + 0.2, 2.22, 0.2, 0.2, fill=CYAN, line=None, shape=MSO_SHAPE.OVAL)
        text(g.shapes, x + 0.55, 2.12, 1.4, 0.4, code, size=20, font=M, color=CYAN, bold=True)
        text(g.shapes, x + 1.75, 2.17, 0.9, 0.35, f"→ §{sec}", size=10, font=M, color=DIM, align="r")
        text(g.shapes, x + 0.22, 2.6, 2.45, 0.35, lab, size=16, font=H2)
        text(g.shapes, x + 0.22, 3.0, 2.45, 1.2, body, size=12, color=MUTED)
        name(g, "b1_rq%d" % i)
    text(sh, 0.6, 4.55, 4, 0.3, "CONTRIBUTIONS", size=10.5, font=M, color=MUTED, n="b3_contrhdr")
    chip(sh, 8.4, 4.5, 4.33, 0.38, "✕  NOT CLAIMED: a new synthesis algorithm", color=AMBER, size=10.5, dash="dash",
         n="b2_notclaimed")
    contrib = [("secagg", "Three-release protocol", "Skellam noise shares summed by Flower's SecAgg+; exact accounting for "
                "every number of honest gateways"),
               ("chart", "Controlled comparison", "vs a federated CVAE on the same partitions, budgets, SecAgg+ and "
                "evaluation"),
               ("funnel", "Configuration guide", "filters by trust, ε, bandwidth and attack priority, then picks from "
                "the Pareto front")]
    for i, (ic, t, body) in enumerate(contrib):
        x = 0.6 + i * 4.11
        g = sh.add_group_shape()
        box(g.shapes, x, 5.0, 3.91, 1.75, fill=PANEL2, line=None)
        icon(g.shapes, A, ic, CYAN, x + 0.22, 5.2, 0.6, ring=CYAN, ring_fill=PANEL)
        text(g.shapes, x + 0.98, 5.2, 2.8, 0.35, [[(f"{i + 1}  ", {"font": M, "color": CYAN}), (t, {})]], size=14, font=H2)
        text(g.shapes, x + 0.98, 5.56, 2.8, 1.15, body, size=11.5, color=MUTED)
        name(g, "b3_contr%d" % i)

    # 4 ── related work: privacy in FL --------------------------------------------------------------------------
    s, sh = D.slide("II", "Privacy protection in FL: DP, secure aggregation, and both", NOTES[4])
    text(sh, 0.6, 2.0, 3.0, 0.32, "SURVEY [4] · FIVE FAMILIES", size=10.5, font=M, color=MUTED, anchor="m")
    fams = [("DP", CYAN, None), ("HE", DIM, None), ("MPC", DIM, "s"), ("TEE", DIM, "s"), ("Blockchain", DIM, "s")]
    x = 3.55
    for lab, col, st in fams:
        w = 0.35 + 0.11 * len(lab)
        chip(sh, x, 2.0, w, 0.34, lab, color=col if lab == "DP" else "34486A", text_color=col, size=10.5,
             fill=PANEL2 if lab == "DP" else PANEL)
        if st:
            line(sh, x + 0.12, 2.17, x + w - 0.12, 2.17, color=ROSE, lw=1.25)
        x += w + 0.12
    text(sh, x + 0.1, 2.0, 12.73 - x - 0.1, 0.34, "MPC, TEE, blockchain: too heavy for gateways", size=10.5, font=M,
         color=DIM, anchor="m")
    cx, cy, d, ov = 1.25, 2.75, 3.75, 1.45
    box(sh, cx, cy, d, d, fill=CYAN, alpha=0.10, line=CYAN, lw=1.25, shape=MSO_SHAPE.OVAL, n="b1_dpcircle")
    text(sh, cx + 0.4, cy + 0.8, d - ov - 0.5, 2.3,
         [[("Differential", {"font": H2, "size": 16, "color": CYAN})], [("privacy [7]", {"font": H2, "size": 16, "color": CYAN})],
          [("", {"size": 6})],
          "client-side DP", "DP-SGD [12]", "RDP accounting [21]"], size=12, color=TEXT, n="b1_dptext", para_after=2)
    sx = cx + d - ov
    box(sh, sx, cy, d, d, fill=VIOLET, alpha=0.10, line=VIOLET, lw=1.25, shape=MSO_SHAPE.OVAL, n="b2_sacircle")
    text(sh, sx + ov + 0.15, cy + 0.8, d - ov - 0.4, 2.3,
         [[("Secure", {"font": H2, "size": 16, "color": VIOLET})], [("aggregation", {"font": H2, "size": 16, "color": VIOLET})],
          [("", {"size": 6})], "SecAgg [5]", "SecAgg+ [6]", [("sum only, no noise", {"color": MUTED, "size": 11})]],
         size=12, n="b2_satext", para_after=2)
    g = sh.add_group_shape()
    text(g.shapes, sx + 0.02, cy + 1.25, ov - 0.04, 1.3, [[("Distributed", {"bold": True})], [("DP", {"bold": True})],
                                                         [("[16], [17]", {"color": MUTED, "font": M, "size": 10.5})]],
         size=12.5, align="c", anchor="m")
    name(g, "b3_ddp")
    g = sh.add_group_shape()
    box(g.shapes, 8.65, 2.75, 4.08, 3.75, fill=PANEL)
    text(g.shapes, 8.9, 2.9, 3.6, 0.3, "WHO ADDS THE NOISE", size=10.5, font=M, color=MUTED)
    rows = [("Central DP", "a trusted curator adds noise once", DIM),
            ("Client-side DP", "each gateway's release is DP by itself — used here", CYAN),
            ("Local DP", "every single record is randomized: much more noise", DIM)]
    for i, (t, b_, col) in enumerate(rows):
        y = 3.32 + i * 1.02
        box(g.shapes, 8.9, y, 3.55, 0.88, fill=PANEL2 if col == CYAN else PANEL, line=col, lw=1.0 if col == CYAN else 0.5)
        text(g.shapes, 9.05, y + 0.07, 3.3, 0.3, t, size=13, font=H2, color=CYAN if col == CYAN else TEXT)
        text(g.shapes, 9.05, y + 0.38, 3.3, 0.48, b_, size=10.5, color=MUTED)
    name(g, "b4_spectrum")

    # 5 ── related work: synthetic data -------------------------------------------------------------------------
    s, sh = D.slide("II", "Synthetic data for IDS, and the marginal alternative", NOTES[5])
    for side, (x, title, col, items, gap) in enumerate([
        (0.6, "Synthetic data for IDS", ROSE,
         [("SMOTE [22]", "interpolates minority neighbours — needs the records pooled"),
          ("GAN · VAE [8]–[11]", "augmentation and rebalancing; mode collapse, unstable training"),
          ("Federated GANs [9]–[11]", "DP on the classifier or uplink only")],
         "No secure aggregation of the generator updates"),
        (6.88, "Marginal-based private synthesis", CYAN,
         [("PrivBayes [13]", "Bayesian network on noisy low-order marginals"),
          ("MST [14] · AIM [15]", "2-way marginals on a spanning tree; adaptive selection"),
          ("FLAIM [18] · CaPS [19]", "federated / DP-in-MPC marginal synthesis")],
         "Evaluated mainly on general tabular benchmarks")]):
        g = sh.add_group_shape()
        box(g.shapes, x, 2.0, 5.85, 4.8, fill=PANEL)
        # mini illustration
        if side == 0:
            layers = [3, 4, 4, 3]
            for li, nn in enumerate(layers):
                for ni in range(nn):
                    px, py = x + 0.45 + li * 0.5, 2.35 + ni * 0.27 + (4 - nn) * 0.135
                    if li < len(layers) - 1:
                        nn2 = layers[li + 1]
                        for nj in range(nn2):
                            line(g.shapes, px + 0.07, py + 0.07, x + 0.45 + (li + 1) * 0.5 + 0.07,
                                 2.35 + nj * 0.27 + (4 - nn2) * 0.135 + 0.07, color="3A2440", lw=0.5)
                    box(g.shapes, px, py, 0.14, 0.14, fill=ROSE, line=None, shape=MSO_SHAPE.OVAL)
        else:
            for r in range(4):
                for c in range(5):
                    v = (r * 5 + c * 3) % 7
                    box(g.shapes, x + 0.4 + c * 0.24, 2.35 + r * 0.24, 0.2, 0.2, fill=CYAN, alpha=0.15 + v * 0.11,
                        line=None, radius=0.02)
            pts = [(x + 2.0, 2.45), (x + 1.75, 2.95), (x + 2.25, 2.95), (x + 2.45, 3.4)]
            for a_, b_ in [(0, 1), (0, 2), (2, 3)]:
                line(g.shapes, pts[a_][0] + 0.07, pts[a_][1] + 0.07, pts[b_][0] + 0.07, pts[b_][1] + 0.07, color=CYAN, lw=1)
            for px, py in pts:
                box(g.shapes, px, py, 0.14, 0.14, fill=PANEL, line=CYAN, lw=1.25, shape=MSO_SHAPE.OVAL)
        text(g.shapes, x + 2.75, 2.35, 2.9, 0.9, title, size=18, font=H2, color=col, anchor="m")
        for i, (k, v) in enumerate(items):
            y = 3.65 + i * 0.72
            text(g.shapes, x + 0.5, y, 5.1, 0.3, k, size=13, font=M, color=TEXT, bold=True)
            text(g.shapes, x + 0.5, y + 0.3, 5.1, 0.35, v, size=12, color=MUTED)
        box(g.shapes, x + 0.3, 5.95, 5.25, 0.6, fill=PANEL2, line=AMBER, lw=0.75, dash="dash")
        icon(g.shapes, A, "warn", AMBER, x + 0.45, 6.08, 0.34)
        text(g.shapes, x + 0.95, 5.95, 4.5, 0.6, gap, size=12.5, color=AMBER, anchor="m")
        name(g, f"b{side + 1}_col{side}")
    box(sh, 6.42, 3.98, 0.76, 0.76, fill=BG, line=LINE, shape=MSO_SHAPE.OVAL, n="b2_vs")
    text(sh, 6.42, 3.98, 0.76, 0.76, "vs", size=15, font=H2, color=MUTED, align="c", anchor="m", n="b2_vstxt")

    # 6 ── research gap -----------------------------------------------------------------------------------------
    s, sh = D.slide("II", "No prior study combines these on IoT-MQTT traffic", NOTES[6])
    Y, X, O = ("✓", {"color": GREEN, "font": SYM}), ("✗", {"color": "6B4A5A", "font": SYM}), ("◐", {"color": AMBER, "font": SYM})
    hdr = ["Work", "FL", "IoT", "Syn.", "DP", "SA", "Marg.", "D-DP", "IDS"]
    data = [("Hamouda et al. [9]", "YYYOXXXY"), ("Yao et al. [10]", "YYYYOXXY"), ("Shettar et al. [11]", "YYYYXXXY"),
            ("FLAIM [18]", "YXYYYYXX"), ("CaPS [19]", "XXYYYYXX"), ("PP-FedData", "YYYYYYYY")]
    mp = {"Y": Y, "X": X, "O": O}
    rows = [hdr] + [[(nm if nm != "PP-FedData" else [(nm, {"color": CYAN, "bold": True})])] +
                    [[mp[c]] for c in v] for nm, v in data]
    fills = [None] * 6 + ["0F2A3A"]
    table(sh, 0.6, 2.05, [2.45] + [0.64] * 8, 0.56, rows, n="gaptable", sizes=[12.5] + [16] * 8,
          aligns=["l"] + ["c"] * 8, fills=fills)
    brackets(sh, 0.55, 2.05 + 6 * 0.56 - 0.03, 7.67, 0.62, color=CYAN, n="b1_ourrow")
    text(sh, 0.6, 6.1, 7.6, 0.6, [[("SA ", {"color": TEXT, "font": M}), ("secure aggregation or MPC   ", {}),
                                   ("Marg. ", {"color": TEXT, "font": M}), ("marginal-based DP synthesis   ", {}),
                                   ("D-DP ", {"color": TEXT, "font": M}), ("distributed DP   ", {}),
                                   ("◐ ", {"color": AMBER, "font": SYM}), ("partly", {})]], size=10.5, color=MUTED)
    gaps = [("(i)", "Marginal generator on IoT-MQTT traffic, evaluated by downstream rare-class detection"),
            ("(ii)", "Fair comparison with a federated deep generator: same partitions, budgets and SecAgg+"),
            ("(iii)", "Distributed discrete DP + working SecAgg+, guarantee reported per number of honest gateways")]
    for i, (k, v) in enumerate(gaps):
        y = 2.05 + i * 1.3
        g = sh.add_group_shape()
        box(g.shapes, 8.6, y, 4.13, 1.15, fill=PANEL)
        text(g.shapes, 8.8, y + 0.1, 0.7, 0.4, k, size=17, font=M, color=CYAN, bold=True)
        text(g.shapes, 9.5, y + 0.1, 3.1, 0.98, v, size=12, color=TEXT, anchor="m")
        name(g, f"b2_gap{i}")
    text(sh, 8.6, 6.05, 4.13, 0.6, "Non-systematic search · to the best of our knowledge", size=10.5, font=M, color=DIM,
         n="b2_caveat")

    # 7 ── architecture -----------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Gateways keep raw traffic, the server sees only protected releases", NOTES[7])
    figure(sh, A, "fig1_architecture", 0.6, 1.95, 12.13, 4.0, n="b1_fig1")
    text(sh, 0.6, 6.0, 12.13, 0.28, "Fig. 1 · arrows are drawn from Gateway 2 only — every gateway sends the same way",
         size=10, font=M, color=DIM, n="b1_cap")
    chips = [([[("K = 5 gateways · Dir(α", {}), ("dir", {"sub": True}), (" = 0.5) [23]", {})]], CYAN),
             ("Server: honest-but-curious", VIOLET),
             ("Out of scope: poisoning, Byzantine", AMBER), ("Outside ε: labels, quotas, preprocessing stats", MUTED)]
    ws = [3.0, 2.45, 2.85, 3.53]
    x = 0.6
    for (t, c), w in zip(chips, ws):
        chip(sh, x, 6.38, w, 0.42, t, color=c, size=11, font=B, n=f"b2_chip{int(x * 10)}")
        x += w + 0.1

    # 8 ── three releases ---------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Three noisy releases build one Chow–Liu tree", NOTES[8])
    figure(sh, A, "Fig2", 0.6, 1.95, 7.35, 4.15, n="b1_fig2")
    stats = [("d = 37", "attributes"), ("64", "fine bins"), ("666", "attribute pairs")]
    for i, (big, small) in enumerate(stats):
        x = 0.6 + i * 2.48
        g = sh.add_group_shape()
        box(g.shapes, x, 6.25, 2.36, 0.6, fill=PANEL2, line=None)
        text(g.shapes, x + 0.15, 6.25, 1.0, 0.6, big, size=17, font=M, color=CYAN, bold=True, anchor="m")
        text(g.shapes, x + 1.12, 6.25, 1.2, 0.6, small, size=10.5, color=MUTED, anchor="m")
        name(g, f"b1_stat{i}")
    g = sh.add_group_shape()
    box(g.shapes, 8.2, 1.95, 4.53, 1.55, fill=PANEL)
    text(g.shapes, 8.4, 2.05, 4.1, 0.3, "RELEASE 2 → ONE TREE  [20]", size=10.5, font=M, color=MUTED)
    eq(g.shapes, A, "eq2", 8.4, 2.5, w=3.9)
    name(g, "b1_eq2")
    g = sh.add_group_shape()
    box(g.shapes, 8.2, 3.65, 4.53, 1.45, fill=PANEL)
    text(g.shapes, 8.4, 3.75, 4.1, 0.3, "SAMPLE ROOT → LEAVES, PER CLASS", size=10.5, font=M, color=MUTED)
    eq(g.shapes, A, "eq3", 8.4, 4.25, w=4.1)
    brackets(g.shapes, 8.2, 3.65, 4.53, 1.45, color=CYAN, L=0.14)
    name(g, "b2_eq3")
    g = sh.add_group_shape()
    box(g.shapes, 8.2, 5.25, 4.53, 1.6, fill=PANEL2, line=GREEN, lw=0.75)
    icon(g.shapes, A, "sliders", GREEN, 8.4, 5.45, 0.42)
    text(g.shapes, 8.95, 5.38, 3.65, 0.35, "MGr post-processing", size=14, font=H2, color=GREEN)
    text(g.shapes, 8.95, 5.73, 3.65, 1.05, [[("Fuses the noisy marginals and fits each edge table to them. Only "
                                               "post-processing, so ", {}), ("no extra ε", {"color": GREEN, "bold": True}),
                                              (".", {})]], size=11.5, color=MUTED)
    name(g, "b3_mgr")

    # 9 ── accounting -------------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Exact accounting: sensitivity, Rényi bound, conversion", NOTES[9])
    steps = [("01", "Sensitivity", [[("One packet adds one count to one cell of every table it touches. Releases of M", {}),
                                      ("r", {"sub": True}), (" = 37, 666, 37 tables; a unit of m packets multiplies both.", {})]],
              "eq4", 1.25),
             ("02", "Skellam RDP bound", "Sk(μ) = Pois(μ/2) − Pois(μ/2): zero mean, variance μ, closed under summation. "
              "Bound per release [17, Cor. 3.6].", "eq5", 1.02),
             ("03", "Convert to (ε, δ)", "RDP adds up over the three releases [21]; the total is converted with the "
              "Opacus accountant's formula [24].", "eq6", 1.12)]
    for i, (num, t, body, key, sc) in enumerate(steps):
        y = 2.0 + i * 1.45
        g = sh.add_group_shape()
        box(g.shapes, 0.6, y, 12.13, 1.3, fill=PANEL)
        text(g.shapes, 0.8, y + 0.12, 0.8, 0.5, num, size=22, font=M, color=CYAN, bold=True)
        text(g.shapes, 1.55, y + 0.16, 2.6, 0.4, t, size=16, font=H2)
        text(g.shapes, 1.55, y + 0.55, 4.6, 0.75, body, size=11, color=MUTED)
        nw, nh = A.eq_size[key]
        w, h = nw * sc, nh * sc
        if w > 6.1:
            w, h = 6.1, 6.1 * nh / nw
        eq(g.shapes, A, key, 6.45 + (6.1 - w) / 2, y + (1.3 - h) / 2, w=w)
        name(g, f"b{i + 1}_step{i}")
        if i < 2:
            line(sh, 0.98, y + 1.3, 0.98, y + 1.45, color=CYAN, lw=1.25, n=f"b{i + 2}_link{i}")
    text(sh, 0.6, 6.42, 2.4, 0.42, "CHOSEN ON VALIDATION", size=10.5, font=M, color=MUTED, anchor="m", n="b4_valhdr")
    for i, (e, bins, sp) in enumerate([("1", "16", "(0.3, 0.1, 0.6)"), ("5", "16", "(0.15, 0.05, 0.8)"),
                                       ("10", "8", "(0.5, 0.1, 0.4)")]):
        chip(sh, 2.95 + i * 3.29, 6.42, 3.19, 0.42, [[(f"ε = {e}", {"color": CYAN}), (f"  →  {bins} bins · {sp}",
                                                                                   {"color": TEXT})]],
             color=LINE, size=10, n=f"b4_val{i}")

    # 10 ── noise sharing ---------------------------------------------------------------------------------------
    s, sh = D.slide("III", "Integer noise is split across gateways; the CVAE baseline cannot do this", NOTES[10])
    g = sh.add_group_shape()
    for k in range(5):
        y = 2.05 + k * 0.82
        box(g.shapes, 0.6, y, 2.35, 0.66, fill=PANEL)
        icon(g.shapes, A, "gateway", CYAN, 0.75, y + 0.15, 0.36)
        text(g.shapes, 1.2, y, 1.7, 0.66, [[(f"GW {k + 1}", {"color": TEXT})], [("x + ξ", {"color": CYAN})]], size=11,
             font=M, anchor="m")
        line(g.shapes, 2.95, y + 0.33, 3.85, 3.95, color=CYAN, lw=1.25, arrow=True)
    name(g, "b1_gws")
    g = sh.add_group_shape()
    box(g.shapes, 3.9, 3.2, 1.75, 1.5, fill=PANEL2, line=VIOLET, lw=1.25, shape=MSO_SHAPE.HEXAGON)
    icon(g.shapes, A, "secagg", VIOLET, 4.5, 3.38, 0.55)
    text(g.shapes, 3.9, 3.95, 1.75, 0.6, [[("SecAgg+", {"color": TEXT, "font": H2, "size": 13})],
                                          [("ℤ / 2³² ", {"color": VIOLET, "font": M, "size": 10.5})]], align="c")
    line(g.shapes, 5.65, 3.95, 6.3, 3.95, color=VIOLET, lw=1.5, arrow=True)
    box(g.shapes, 6.35, 3.3, 1.3, 1.3, fill=PANEL)
    icon(g.shapes, A, "cpu", MUTED, 6.75, 3.42, 0.5)
    text(g.shapes, 6.35, 3.95, 1.3, 0.6, [["server"], [("sees S only", {"color": MUTED, "size": 9.5})]], size=11, font=M,
         align="c")
    name(g, "b1_agg")
    g = sh.add_group_shape()
    box(g.shapes, 3.3, 2.05, 4.35, 0.95, fill=PANEL)
    text(g.shapes, 3.45, 2.1, 1.9, 0.85, [[("each gateway adds", {"color": MUTED})], [("its noise share", {"color": MUTED})]],
         size=10.5, font=M, anchor="m")
    eq(g.shapes, A, "eqnoise", 5.4, 2.31, h=0.42)
    name(g, "b1_noise")
    g = sh.add_group_shape()
    box(g.shapes, 3.3, 4.95, 4.35, 0.9, fill=PANEL)
    eq(g.shapes, A, "eq7", 3.5, 5.12, h=0.55)
    name(g, "b1_eq7")
    chip(sh, 0.6, 6.25, 7.05, 0.5, [[("MGl  ", {"color": CYAN}), ("client-side: every gateway adds the full μ → the sum "
                                                                 "carries Kμ", {"color": TEXT})]],
         color=LINE, size=11, align="l", n="b2_mgl")
    g = sh.add_group_shape()
    box(g.shapes, 8.0, 2.05, 4.73, 4.7, fill=PANEL)
    text(g.shapes, 8.25, 2.18, 4.2, 0.4, "Federated CVAE baseline", size=16, font=H2, color=ROSE)
    cv = [("B3", "FedAvg · 30 rounds × 2 local epochs"), ("M1", "DP-SGD: noise at every local step"),
          ("M2", "SecAgg+ on the weights"), ("M3", "M1 + M2")]
    for i, (k, v) in enumerate(cv):
        y = 2.75 + i * 0.66
        box(g.shapes, 8.25, y, 0.62, 0.48, fill=PANEL2, line=ROSE, lw=0.75, radius=0.08)
        text(g.shapes, 8.25, y, 0.62, 0.48, k, size=12, font=M, color=ROSE, align="c", anchor="m", bold=True)
        text(g.shapes, 9.05, y, 3.55, 0.48, v, size=12.5, anchor="m")
    box(g.shapes, 8.25, 5.5, 4.23, 1.0, fill=PANEL2, line=AMBER, lw=0.75, dash="dash")
    text(g.shapes, 8.45, 5.5, 3.9, 1.0, [[("Noise lives inside each gateway's optimization", {"color": TEXT})],
                                         [("→ client-side DP only, even with SecAgg+", {"color": AMBER, "bold": True})]],
         size=12, anchor="m")
    name(g, "b3_cvae")

    # 11 ── data ------------------------------------------------------------------------------------------------
    s, sh = D.slide("IV", "39 million packets, six classes, 60:1 training imbalance", NOTES[11])
    text(sh, 0.6, 1.85, 6.0, 0.95, "39,000,601", size=54, font=H, color=CYAN, n="bigstat")
    text(sh, 0.6, 2.78, 6.0, 0.35, "raw packets  ·  DoS/DDoS-MQTT-IoT [1]  ·  DoS + DDoS merged per family", size=11,
         font=M, color=MUTED, n="bigstatlbl")
    checks = ["Normal exported from PCAP with the authors' settings: 47/48 match",
              "Identifiers removed  ·  p = 59 features", "No single column exceeds macro-F1 0.9 — no shortcut feature"]
    g = sh.add_group_shape()
    for i, c in enumerate(checks):
        y = 1.98 + i * 0.42
        text(g.shapes, 6.9, y, 0.3, 0.35, "✓", size=13, font=SYM, color=GREEN)
        text(g.shapes, 7.2, y, 5.55, 0.38, c, size=11.5, color=TEXT)
    name(g, "b2_checks")
    shares = [("NORMAL", 63.99, SLATE), ("BCF", 31.49, "35557C"), ("DELAYED", 1.54, AMBER), ("SYN", 1.54, "F59E0B"),
              ("INVALID", 0.74, "FBBF24"), ("WILL", 0.69, "FDE68A")]
    g = sh.add_group_shape()
    x = 0.6
    for nm, v, c in shares:
        w = 12.13 * v / 100
        box(g.shapes, x, 3.45, max(w - 0.02, 0.04), 0.5, fill=c, line=None, radius=0.03)
        if v > 10:
            text(g.shapes, x + 0.15, 3.45, w - 0.3, 0.5, [[(nm, {"bold": True}), (f"   {v:.1f}%", {"color": "C9D6E6"})]],
                 size=12, font=M, color="FFFFFF", anchor="m")
        x += w
    line(g.shapes, 12.73 - 0.545, 4.05, 12.73, 4.05, color=AMBER, lw=1.25)
    text(g.shapes, 8.2, 4.08, 4.53, 0.3, "4 rare classes: DELAYED · SYN · INVALID · WILL  =  4.5%", size=10.5, font=M,
         color=AMBER, align="r")
    name(g, "b1w_share")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 4.55, 6.3, 2.3, fill=PANEL)
    text(g.shapes, 0.8, 4.65, 2.5, 0.35, "TRAIN", size=11, font=M, color=MUTED)
    text(g.shapes, 0.8, 4.95, 2.5, 0.55, "88,500", size=26, font=H, color=TEXT)
    text(g.shapes, 0.8, 5.5, 2.3, 1.2, "rows by capture group; NORMAL 60,000 down to WILL 1,000", size=11, color=MUTED)
    cd = CategoryChartData()
    cd.categories = ["NORM", "BCF", "DEL", "SYN", "INV", "WILL"]
    cd.add_series("train", (60000, 20000, 3000, 3000, 1500, 1000))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(3.05), Inches(4.65), Inches(3.75), Inches(2.1), cd)
    plot = style_chart(gf.chart, vmin=0, vmax=70000, fmt="#,##0", label_size=9, gap=40, axis_visible=False)
    gf.chart.category_axis.tick_labels.font.size = Pt(9)
    color_points(plot.series[0], [SLATE, "35557C", AMBER, "F59E0B", "FBBF24", "FDE68A"])
    label_points(plot, "{:,.0f}", size=9)
    chip(g.shapes, 5.55, 4.68, 1.2, 0.34, "60 : 1", color=AMBER, size=11, bold=True)
    name(g, "b3_train")
    for i, (t, big, body) in enumerate([("VALIDATION", "12,000", "2,000 per class · all tuning and model selection"),
                                        ("TEST", "30,000", "5,000 per class · 11 capture groups · used once")]):
        x = 7.1 + i * 2.87
        g = sh.add_group_shape()
        box(g.shapes, x, 4.55, 2.76, 2.3, fill=PANEL)
        if i == 1:
            brackets(g.shapes, x, 4.55, 2.76, 2.3, color=CYAN, L=0.14)
        text(g.shapes, x + 0.2, 4.65, 2.4, 0.35, t, size=11, font=M, color=MUTED)
        text(g.shapes, x + 0.2, 4.95, 2.4, 0.55, big, size=26, font=H, color=TEXT)
        text(g.shapes, x + 0.2, 5.55, 2.4, 1.2, body, size=11, color=MUTED)
        name(g, f"b3_split{i}")

    # 12 ── protocols and decision rule -------------------------------------------------------------------------
    s, sh = D.slide("IV", "Every comparison uses one test set and one decision rule", NOTES[12])
    protos = [("TRTR", "train on pooled real data — the references", ["R", "R", "R"]),
              ("TSTR", "train only on 5,000 synthetic rows per class", ["S", "S", "S"]),
              ("TAug", "pooled real data + synthetic rows (≥ 20,000 per class)", ["R", "R", "S"]),
              ("Local aug.", "each gateway tops up the classes it lacks", ["L", "S", "S"])]
    cmap = {"R": TEXT, "S": CYAN, "L": "7FB8FF"}
    for i, (t, body, stack) in enumerate(protos):
        x = 0.6 + i * 3.095
        g = sh.add_group_shape()
        box(g.shapes, x, 2.0, 2.85, 2.05, fill=PANEL)
        for j, c in enumerate(stack):
            box(g.shapes, x + 0.25, 2.2 + j * 0.2, 0.75, 0.14, fill=cmap[c], line=None, radius=0.02,
                alpha=0.9 if c != "R" else 0.75)
        line(g.shapes, x + 1.12, 2.43, x + 1.6, 2.43, color=DIM, lw=1.25, arrow=True)
        icon(g.shapes, A, "pulse", TEXT, x + 1.7, 2.2, 0.46)
        text(g.shapes, x + 2.22, 2.25, 0.6, 0.4, "IDS", size=10, font=M, color=MUTED, anchor="m")
        text(g.shapes, x + 0.25, 2.92, 2.4, 0.4, t, size=17, font=M, color=CYAN if i else TEXT, bold=True)
        text(g.shapes, x + 0.25, 3.33, 2.45, 0.7, body, size=11, color=MUTED)
        name(g, f"b1_proto{i}")
    text(sh, 0.6, 4.12, 9, 0.3, [[("■ ", {"color": TEXT}), ("real   ", {}), ("■ ", {"color": CYAN}), ("synthetic   ", {}),
                                  ("■ ", {"color": "7FB8FF"}), ("one gateway's local rows   ·   IDS = random forest or MLP", {})]],
         size=10, font=M, color=MUTED, n="b1_legend")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 4.55, 7.4, 2.3, fill=PANEL2, line=None)
    brackets(g.shapes, 0.6, 4.55, 7.4, 2.3, color=CYAN)
    text(g.shapes, 0.85, 4.68, 6, 0.3, "DECISION RULE · A IS BETTER / WORSE THAN B ONLY IF", size=10.5, font=M, color=MUTED)
    eq(g.shapes, A, "eq9", 0.95, 5.12, w=6.7)
    text(g.shapes, 0.85, 5.75, 7.0, 0.9, [[("3 seeds  ·  1,000 paired bootstrap resamples  ·  otherwise ", {}),
                                           ("no effect", {"color": TEXT, "bold": True})],
                                          [("↻ every verdict repeated with a bootstrap over whole TCP streams", {"color": CYAN})]],
         size=11.5, color=MUTED, para_after=4)
    name(g, "b2_rule")
    g = sh.add_group_shape()
    box(g.shapes, 8.25, 4.55, 4.48, 2.3, fill=PANEL)
    text(g.shapes, 8.45, 4.65, 4.1, 0.3, "READING THE CONFIG NAMES", size=10.5, font=M, color=MUTED)
    dec = [("B0 · B1a · B1b", "pooled real data", TEXT), ("B3 · M1–M3", "federated CVAE", ROSE),
           ("MGs · MGr", "FedDP-Marginal, shared noise", CYAN), ("MGl", "FedDP-Marginal, client-side DP", "7FB8FF"),
           ("FedMLP", "detector trained by FL", MUTED)]
    for i, (k, v, c) in enumerate(dec):
        y = 5.0 + i * 0.36
        text(g.shapes, 8.45, y, 1.65, 0.34, k, size=11, font=M, color=c, bold=True, anchor="m")
        text(g.shapes, 10.1, y, 2.55, 0.34, v, size=11, color=MUTED, anchor="m")
    name(g, "b3_decoder")

    # 13 ── RQ1 pooled ------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ1: With pooled real data, synthetic rows add almost nothing", NOTES[13])
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 2.0, 6.5, 4.85, fill=PANEL)
    text(g.shapes, 0.85, 2.12, 6.0, 0.3, "TEST MACRO-F1 · RANDOM FOREST · NO DP", size=10.5, font=M, color=MUTED)
    cd = CategoryChartData()
    cd.categories = ["B1b · SMOTE (real)", "B1a · class weights (real)", "MG · TSTR synthetic", "B0 · imbalanced (real)",
                     "CVAE · TSTR synthetic"]
    cd.add_series("macro-F1", (0.505, 0.496, 0.459, 0.448, 0.413))
    gf = g.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.75), Inches(2.45), Inches(6.2), Inches(3.75), cd)
    plot = style_chart(gf.chart, vmin=0, vmax=0.6, gap=55, axis_visible=False, label_size=12)
    gf.chart.category_axis.reverse_order = True
    gf.chart.category_axis.tick_labels.font.size = Pt(11)
    color_points(plot.series[0], ["8597B0", "8597B0", CYAN, "8597B0", ROSE])
    label_points(plot, size=12)
    text(g.shapes, 0.85, 6.25, 6.0, 0.5, [[("Every real reference needs the raw traffic pooled.", {"color": AMBER})]],
         size=11.5)
    name(g, "b1_refs")
    g = sh.add_group_shape()
    box(g.shapes, 7.4, 2.0, 5.33, 4.85, fill=PANEL)
    text(g.shapes, 7.65, 2.12, 3.2, 0.3, "TAUG · SYNTHETIC ADDED TO POOLED REAL", size=10.5, font=M, color=MUTED)
    chip(g.shapes, 10.7, 2.1, 1.85, 0.34, "NEGATIVE RESULT", color=AMBER, size=10, bold=True)
    for i, (clf, cnt, gain, smote) in enumerate([("RF", "2 / 13", 0.001, 0.057), ("MLP", "9 / 13", 0.038, 0.134)]):
        y = 2.7 + i * 2.0
        text(g.shapes, 7.65, y, 1.0, 0.35, clf, size=13, font=M, color=MUTED, bold=True)
        text(g.shapes, 7.65, y + 0.35, 1.9, 0.7, cnt, size=30, font=H, color=TEXT)
        text(g.shapes, 7.65, y + 1.05, 1.9, 0.5, "configs pass rule (9)", size=10, font=M, color=DIM)
        scale = 2.3 / 0.134
        for j, (lab, v, c) in enumerate([("best synthetic", gain, CYAN), ("SMOTE", smote, "8597B0")]):
            yy = y + 0.25 + j * 0.62
            text(g.shapes, 9.75, yy - 0.02, 2.0, 0.25, lab, size=9.5, font=M, color=MUTED)
            box(g.shapes, 9.75, yy + 0.24, max(v * scale, 0.05), 0.2, fill=c, line=None, radius=0.02)
            text(g.shapes, 9.82 + max(v * scale, 0.05), yy + 0.17, 0.9, 0.32, f"+{v:.3f}", size=11, font=M, color=c,
                 anchor="m")
    name(g, "b2_taug")

    # 14 ── RQ1 local -------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ1: The value appears where traffic must stay local", NOTES[14])
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 2.0, 5.95, 4.85, fill=PANEL)
    brackets(g.shapes, 0.6, 2.0, 5.95, 4.85, color=CYAN)
    text(g.shapes, 0.85, 2.12, 5.5, 0.3, "LOCAL AUGMENTATION · A GATEWAY'S OWN IDS", size=10.5, font=M, color=MUTED)
    cd = CategoryChartData()
    cd.categories = ["local only", "+MG ε=1", "+MG ε=5", "+MG ε=10"]
    cd.add_series("macro-F1", (0.384, 0.423, 0.426, 0.427))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.75), Inches(2.5), Inches(5.65), Inches(3.3), cd)
    plot = style_chart(gf.chart, vmin=0.30, vmax=0.45, gap=60, label_size=13, axis_visible=False)
    color_points(plot.series[0], ["8597B0", CYAN, CYAN, CYAN])
    label_points(plot, size=13)
    text(g.shapes, 0.85, 5.85, 5.5, 0.9, [[("11, 13, 13", {"color": CYAN, "font": M, "bold": True}),
                                           (" of 15 gateway-seed pairs gain", {})],
                                          [("raw differences, not verdicts of rule (9) · axis starts at 0.30",
                                            {"color": DIM, "size": 10, "font": M})]], size=12.5, para_after=3)
    name(g, "b1_local")
    g = sh.add_group_shape()
    box(g.shapes, 6.85, 2.0, 5.88, 3.35, fill=PANEL)
    text(g.shapes, 7.1, 2.12, 5.4, 0.3, "OR TRAIN THE DETECTOR DIRECTLY BY FL? (SAME MLP)", size=10.5, font=M, color=MUTED)
    cd = CategoryChartData()
    cd.categories = ["ε = 1", "ε = 5", "ε = 10"]
    cd.add_series("FedMLP · DP-FedSGD", (0.350, 0.369, 0.389))
    cd.add_series("FedDP-Marginal (MLP)", (0.337, 0.425, 0.433))
    gf = g.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(7.0), Inches(2.45), Inches(5.6), Inches(2.5), cd)
    plot = style_chart(gf.chart, vmin=0.25, vmax=0.47, gap=80, overlap=-10, label_size=10.5, legend=True, axis_visible=False)
    gf.chart.legend.position = XL_LEGEND_POSITION.TOP
    for ser, c in zip(plot.series, ["8597B0", CYAN]):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(c)
    label_points(plot, size=10.5)
    for i, v in enumerate(["no effect", "direct −0.057", "direct −0.043"]):
        text(g.shapes, 7.35 + i * 1.78, 4.92, 1.7, 0.3, v, size=10, font=M, color=MUTED if i == 0 else AMBER, align="c")
    name(g, "b2_direct")
    g = sh.add_group_shape()
    box(g.shapes, 6.85, 5.5, 5.88, 1.35, fill=PANEL2, line=None)
    text(g.shapes, 7.1, 5.6, 2.6, 0.3, "DIRECT ROUTE", size=10, font=M, color=MUTED)
    text(g.shapes, 7.1, 5.88, 2.7, 0.9, [[("2,593", {"color": AMBER})], [("rounds · ~7.7 GB", {"color": MUTED, "size": 12})]],
         size=24, font=H)
    text(g.shapes, 9.85, 5.6, 2.7, 0.3, "FEDDP-MARGINAL", size=10, font=M, color=MUTED)
    text(g.shapes, 9.85, 5.88, 2.8, 0.9, [[("3", {"color": CYAN})], [("releases · ~0.5 MB", {"color": MUTED, "size": 12})]],
         size=24, font=H)
    line(g.shapes, 9.6, 5.65, 9.6, 6.7, color=LINE, lw=1)
    name(g, "b3_cost")

    # 15 ── RQ2 -------------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ2: FedDP-Marginal leads the CVAE at every budget", NOTES[15])
    figure(sh, A, "Fig3_python", 0.6, 1.95, 6.95, 4.9, n="fig3")
    box(sh, 7.85, 1.95, 4.88, 2.15, fill=PANEL, n="b1_numsbox")
    rows = [["ε", "MG", "MGl", "CVAE"],
            ["1", "0.366", "0.267", "0.176"], ["5", "0.425", "0.397", "0.254"], ["10", "0.433", "0.406", "0.275"]]
    colors = [None] + [[MUTED, CYAN, "7FB8FF", ROSE]] * 3
    table(sh, 8.0, 2.05, [0.8, 1.25, 1.25, 1.25], 0.47, rows, sizes=[13, 15, 15, 15], aligns=["l", "r", "r", "r"],
          colors=colors, fonts=[M, M, M, M], n="b1_nums")
    g = sh.add_group_shape()
    box(g.shapes, 7.85, 4.25, 4.88, 1.45, fill=PANEL2, line=None)
    brackets(g.shapes, 7.85, 4.25, 4.88, 1.45, color=GREEN)
    text(g.shapes, 8.05, 4.33, 4.5, 0.3, "FAIR: SAME TRUST MODEL · MGl − CVAE", size=10.5, font=M, color=MUTED)
    for i, v in enumerate(["+0.092", "+0.143", "+0.131"]):
        chip(g.shapes, 8.05 + i * 1.53, 4.75, 1.4, 0.45, v, color=GREEN, size=14, bold=True)
    text(g.shapes, 8.05, 5.25, 4.5, 0.4, "all pass rule (9) · shared noise widens it to +0.16–0.19", size=10.5, font=M,
         color=DIM)
    name(g, "b2_fair")
    g = sh.add_group_shape()
    box(g.shapes, 7.85, 5.85, 4.88, 1.0, fill=PANEL)
    text(g.shapes, 8.05, 5.85, 4.6, 1.0, [[("0.48–0.53 MB", {"color": CYAN, "font": M, "bold": True}),
                                           ("  vs  ", {"color": DIM}),
                                           ("13.6–72.4 MB", {"color": ROSE, "font": M, "bold": True})],
                                          [("per run · more than 96% less traffic at every budget", {"color": MUTED, "size": 11})]],
         size=15, anchor="m", para_after=2)
    name(g, "b3_traffic")

    # 16 ── RQ3 cost and leakage --------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ3: SecAgg+ is cheap, and DP measurably reduces table leakage", NOTES[16])
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 2.0, 4.9, 4.85, fill=PANEL)
    icon(g.shapes, A, "secagg", VIOLET, 0.85, 2.2, 0.62, ring=VIOLET)
    text(g.shapes, 1.65, 2.2, 3.7, 0.62, "SecAgg+ cost · FedDP-Marginal", size=15, font=H2, color=VIOLET, anchor="m")
    for i, (big, lab, sub) in enumerate([("1.39×", "bytes per round", "0.158 vs 0.114 MB"),
                                         ("1.06×", "time", "21.6 vs 20.4 s, mostly simulator start-up")]):
        y = 3.1 + i * 1.2
        text(g.shapes, 0.85, y, 1.9, 0.8, big, size=36, font=H, color=TEXT, anchor="m")
        text(g.shapes, 2.75, y + 0.08, 2.6, 0.35, lab, size=13, color=TEXT)
        text(g.shapes, 2.75, y + 0.42, 2.6, 0.4, sub, size=10.5, font=M, color=DIM)
    box(g.shapes, 0.85, 5.6, 4.4, 1.0, fill=PANEL2, line=GREEN, lw=0.75)
    text(g.shapes, 1.05, 5.6, 4.1, 1.0, [[("✓ ", {"font": SYM, "color": GREEN}), ("utility unchanged", {"bold": True})],
                                         [("the secure sum equals the exact sum", {"color": MUTED, "size": 11})]],
         size=13, anchor="m")
    name(g, "b1_cost")
    g = sh.add_group_shape()
    box(g.shapes, 5.8, 2.0, 6.93, 4.85, fill=PANEL)
    text(g.shapes, 6.05, 2.12, 6.4, 0.3, "MEMBERSHIP ATTACK ON THE RELEASED TABLES · AUC", size=10.5, font=M, color=MUTED)
    base_y, top_y, lo, hi = 5.6, 2.85, 0.45, 0.60
    def yv(v):
        return base_y - (v - lo) / (hi - lo) * (base_y - top_y)
    bars = [("no DP", 0.573, AMBER), ("ε = 1", 0.515, CYAN), ("ε = 5", 0.525, CYAN), ("ε = 10", 0.539, CYAN)]
    for i, (lab, v, c) in enumerate(bars):
        x = 6.4 + i * 1.45
        box(g.shapes, x, yv(v), 0.95, base_y - yv(v), fill=c, line=None, radius=0.03, alpha=0.9)
        text(g.shapes, x - 0.2, yv(v) - 0.38, 1.35, 0.34, f"{v:.3f}", size=13, font=M, color=c, align="c", bold=True)
        text(g.shapes, x - 0.2, base_y + 0.05, 1.35, 0.3, lab, size=11, font=M, color=MUTED, align="c")
    line(g.shapes, 6.2, yv(0.5), 12.4, yv(0.5), color=TEXT, lw=1, dash="dash")
    text(g.shapes, 11.3, yv(0.5) - 0.3, 1.3, 0.28, "chance 0.5", size=10, font=M, color=TEXT, align="r")
    line(g.shapes, 6.2, base_y, 12.4, base_y, color=LINE, lw=1)
    text(g.shapes, 6.05, 6.02, 6.5, 0.75, [[("positive control 0.835 ✓", {"color": GREEN}),
                                            ("   all drops pass rule (9)", {"color": TEXT})],
                                           [("absolute leakage is small · axis starts at 0.45", {"color": DIM})]],
         size=10.5, font=M, para_after=3)
    name(g, "b2_mia")
    g = sh.add_group_shape()
    box(g.shapes, 8.25, 2.55, 4.3, 0.75, fill=PANEL2, line=VIOLET, lw=0.75, dash="dash")
    text(g.shapes, 8.4, 2.55, 4.05, 0.75, "SecAgg+ alone does not change these AUCs: it hides each gateway's tables, "
         "not what their sum reveals", size=10.5, color=TEXT, anchor="m")
    name(g, "b3_note")

    # 17 ── RQ3 trust and unit ----------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ3: The guarantee depends on honest gateways and on the unit", NOTES[17])
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 2.0, 5.3, 4.85, fill=PANEL)
    text(g.shapes, 0.85, 2.12, 5.0, 0.3, "MG AT TARGET ε = 5 · PER PACKET · δ = 10⁻⁵", size=10.5, font=M, color=MUTED)
    scen = [("all 5 honest", 5, "ε = 5.00", CYAN, "t = 5"), ("1 honest", 1, "ε = 14.2", AMBER, "t = 5"),
            ("any 3 honest", 3, "ε ≤ 5", GREEN, "t = 3")]
    for i, (lab, h, e, c, t) in enumerate(scen):
        y = 2.6 + i * 1.38
        text(g.shapes, 0.85, y, 2.5, 0.3, [[(t + "  ", {"color": DIM}), (lab, {"color": TEXT})]], size=11, font=M)
        for k in range(5):
            icon(g.shapes, A, "gateway", c if k < h else "33465F", 0.85 + k * 0.5, y + 0.38, 0.4)
        text(g.shapes, 3.5, y + 0.25, 2.2, 0.6, e, size=22, font=H, color=c, anchor="m")
    name(g, "b1_trust")
    hdr = ["Config", "Protection", "F1", "ε h=5", "ε h=1"]
    rows = [hdr, ["MGr-eps5", "distributed, t = 5", "0.425", "5.00", "14.2"],
            ["MGr-t3-eps5", "distributed, t = 3", "0.420", "3.72", "10.1"],
            ["MGl-eps5", "client-side DP", "0.397", "5.00", "5.00"],
            ["MGr-strm1-eps5", "TCP stream, m = 1", "0.376", "5.00", "14.2"],
            ["MGr-cap50-eps5", "capture, m = 50", "0.177", "5.00", "13.0"]]
    colors = [None, [CYAN, None, None, None, AMBER], [GREEN, None, None, None, None], ["7FB8FF", None, None, None, None],
              [TEXT, None, None, None, None], [TEXT, None, ROSE, None, None]]
    table(sh, 6.2, 2.0, [1.75, 1.85, 0.85, 0.95, 1.13], 0.5, rows, n="b2_table5", sizes=[11, 11.5, 12.5, 12.5, 12.5],
          aligns=["l", "l", "r", "r", "r"], colors=colors, fonts=[M, B, M, M, M])
    for i, (lab, val, c) in enumerate([("TCP-stream unit", "costs 0.03–0.05 macro-F1", AMBER),
                                       ("Capture unit", "leaves only 0.09–0.18 macro-F1", ROSE)]):
        y = 5.25 + i * 0.82
        g = sh.add_group_shape()
        box(g.shapes, 6.2, y, 6.53, 0.68, fill=PANEL2, line=None)
        icon(g.shapes, A, "warn", c, 6.38, y + 0.15, 0.38)
        text(g.shapes, 6.95, y, 5.6, 0.68, [[(lab + "  ", {"color": c, "bold": True}), (val, {"color": TEXT})]], size=13,
             anchor="m")
        name(g, f"b3_unit{i}")

    # 18 ── RQ4 -------------------------------------------------------------------------------------------------
    s, sh = D.slide("V", "RQ4: The choice depends on trust, privacy and bandwidth", NOTES[18])
    steps = ["Keep valid configurations", "Apply the trust requirement", "Drop those over the ε, traffic or MIA limits",
             "Keep the Pareto front", "Pick by the priority metric"]
    g = sh.add_group_shape()
    for i, st in enumerate(steps):
        w = 6.6 - i * 0.45
        y = 1.95 + i * 0.43
        box(g.shapes, 6.13, y, w, 0.37, fill=CYAN, alpha=0.08 + i * 0.07, line=CYAN, lw=0.5)
        text(g.shapes, 6.3, y, 0.4, 0.37, str(i + 1), size=12, font=M, color=CYAN, bold=True, anchor="m")
        text(g.shapes, 6.7, y, w - 0.7, 0.37, st, size=12, anchor="m")
    name(g, "b1_funnel")
    rows = [["Scenario", "Choice", "F1", "ε"],
            ["untrusted server, no DP", "MGs-nodp", "0.459", "∞"],
            ["cloud aggregator, ε ≤ 5", "MGd-eps5", "0.426", "5"],
            ["gateways may collude", "MGr-t2-eps5", "0.425", "7.63"],
            ["TCP-stream unit, ε ≤ 5", "MGs-strm1-eps5", "0.397", "5"]]
    table(sh, 6.13, 4.18, [2.6, 1.95, 0.95, 1.1], 0.37, rows, n="b2_recommend", sizes=[11.5, 11.5, 12, 12],
          aligns=["l", "l", "r", "r"], colors=[None] + [[None, CYAN, None, None]] * 4, fonts=[B, M, M, M])
    figure(sh, A, "Fig4_python", 0.6, 1.95, 5.25, 4.9, n="b3_fig4")
    for i, (big, lab, c) in enumerate([("17 / 18", "Pareto configs are MG", CYAN),
                                       ("< 1.4 MB", "per MG run · CVAE 8.4–191", TEXT)]):
        x = 6.13 + i * 3.35
        g = sh.add_group_shape()
        box(g.shapes, x, 6.35, 3.25, 0.5, fill=PANEL2, line=None)
        text(g.shapes, x + 0.15, 6.35, 1.25, 0.5, big, size=14, font=M, color=c, bold=True, anchor="m")
        text(g.shapes, x + 1.4, 6.35, 1.8, 0.5, lab, size=10.5, color=MUTED, anchor="m")
        name(g, f"b3_pareto{i}")

    # 19 ── discussion and limitations --------------------------------------------------------------------------
    s, sh = D.slide("V", "Discussion and limitations", NOTES[19])
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 2.0, 5.75, 4.85, fill=PANEL)
    text(g.shapes, 0.85, 2.12, 5.3, 0.3, "WHY THE MARGINAL ROUTE HOLDS UP UNDER DP", size=10.5, font=M, color=MUTED)
    why = [("layers", "Three releases, each one sum with known sensitivity — noise is added once per cell"),
           ("tree", "The pooled pairwise release keeps the per-cell signal high"),
           ("secagg", "Sums fit distributed noise and SecAgg+ exactly")]
    for i, (ic, t) in enumerate(why):
        y = 2.6 + i * 0.95
        icon(g.shapes, A, ic, CYAN, 0.85, y, 0.6, ring=CYAN)
        text(g.shapes, 1.65, y - 0.05, 4.5, 0.75, t, size=13, anchor="m")
    box(g.shapes, 0.85, 5.55, 5.25, 1.05, fill=PANEL2, line=AMBER, lw=0.75, dash="dash")
    text(g.shapes, 1.05, 5.55, 4.95, 1.05, [[("In return: ", {"color": AMBER, "bold": True}),
                                             ("only pairwise dependencies through one tree; second-order structures "
                                              "did not help on this data", {"color": TEXT})]], size=12, anchor="m")
    name(g, "b1_why")
    g = sh.add_group_shape()
    box(g.shapes, 6.6, 2.0, 6.13, 4.85, fill=PANEL)
    text(g.shapes, 6.85, 2.12, 5.6, 0.3, "LIMITATIONS · RISK REGISTER", size=10.5, font=M, color=MUTED)
    lims = ["One dataset at packet level — no stream context",
            "18.1% of the SYN training rows are packets sent by the broker",
            "Federation, incl. SecAgg+, simulated on one machine",
            "3 seeds; preprocessing and tuning lie outside ε",
            "Synthetic ≠ realistic: C2ST AUC 0.9995–1.0000",
            "Not compared: FLAIM, AIM, CVAE with distributed noise"]
    for i, t in enumerate(lims):
        y = 2.55 + i * 0.7
        text(g.shapes, 6.85, y, 0.6, 0.5, f"L{i + 1}", size=11, font=M, color=AMBER, bold=True, anchor="m")
        text(g.shapes, 7.45, y, 5.1, 0.5, t, size=12.5, anchor="m")
        if i < 5:
            line(g.shapes, 6.85, y + 0.6, 12.48, y + 0.6, color="1A2C47", lw=0.75)
    name(g, "b2_lims")

    # 20 ── conclusion ------------------------------------------------------------------------------------------
    s, sh = D.slide("VI", "Conclusion: useful where traffic must stay local", NOTES[20], bg="bg_end")
    hx, hy = A.end_hub
    icon(sh, A, "lock", VIOLET, hx - 0.2, hy - 0.2, 0.4, n="!!hub")
    for i, (nx, ny) in enumerate(A.end_nodes):
        icon(sh, A, "gateway", CYAN, nx - 0.13, ny - 0.13, 0.26, n=f"!!node{i}")
    tiles = [("0.366–0.433", "vs 0.176–0.275", "TSTR macro-F1, MG vs CVAE at ε = 1–10", CYAN),
             ("< 1 MB", "per run", "FedDP-Marginal traffic, three releases", CYAN),
             ("1.06×", "time · no utility loss", "the cost of SecAgg+", VIOLET),
             ("0.573 → ≤ 0.539", "table-attack AUC with DP", "0.515 · 0.525 · 0.539 at ε = 1, 5, 10", GREEN)]
    for i, (big, mid, small, c) in enumerate(tiles):
        x, y = 0.6 + (i % 2) * 3.55, 2.0 + (i // 2) * 1.95
        g = sh.add_group_shape()
        box(g.shapes, x, y, 3.4, 1.8, fill=PANEL, alpha=0.92)
        text(g.shapes, x + 0.22, y + 0.15, 3.1, 0.6, big, size=24, font=H, color=c)
        text(g.shapes, x + 0.22, y + 0.75, 3.1, 0.35, mid, size=12, font=M, color=TEXT)
        text(g.shapes, x + 0.22, y + 1.12, 3.0, 0.6, small, size=11, color=MUTED)
        name(g, f"b1_tile{i}")
    g = sh.add_group_shape()
    box(g.shapes, 0.6, 5.95, 6.95, 0.9, fill=PANEL2, line=AMBER, lw=0.75, dash="dash")
    text(g.shapes, 0.8, 5.95, 6.6, 0.9, [[("No gain when real data can be pooled", {"color": AMBER, "bold": True}),
                                          ("  ·  synthetic packets stay distinguishable  ·  guarantee is per packet unless a "
                                           "stream unit is chosen", {"color": MUTED})]], size=11.5, anchor="m")
    name(g, "b2_caveat")
    text(sh, 8.3, 5.2, 4.43, 0.75, [[("Thank you", {"font": H, "size": 34, "color": TEXT})]], align="r", anchor="b",
         n="b3_thanks")
    text(sh, 8.3, 5.95, 4.43, 0.3, "QUESTIONS & DISCUSSION", size=11, font=M, color=CYAN, align="r", n="b3_q")
    text(sh, 8.3, 6.32, 4.43, 0.55, [[("NEXT  ", {"color": DIM}), ("other IoT datasets · FLAIM, AIM, distributed-noise CVAE · "
                                                              "private preprocessing · physical gateways", {"color": MUTED})]],
         size=10, align="r", n="b3_next")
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
[CLICK] And adding synthetic rows to pooled real data barely helps. With the random forest, only 2 of 13 generator configurations pass our rule, by at most 0.001, against 0.057 for SMOTE. With the MLP, 9 of 13 pass, but by at most 0.038, against 0.134 for SMOTE. So the conclusion does not change: when real data can be pooled, synthetic data does not improve the IDS.""",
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
