#!/usr/bin/env python3
"""Builds the pytm model of `feddp_marginal_tm.py`, resolves its threats, checks the privacy boundary and writes:

- `feddp_marginal_dfd.tex`  the DFD as a TikZ picture, every threat tag (AV) taken from the pytm findings;
- `feddp_marginal_dfd.json`  the same picture bundled with its LaTeX preamble;
- `feddp_marginal_findings.md`  the findings, the assets that cross the trust boundary, the privacy-boundary crossings and the
  assumptions;
- `feddp_marginal_dfd.dot`  pytm's own Graphviz DFD (render with `dot -Tpdf` if Graphviz is installed).

Picture: the gateway side (TB1) on the left, the server side (TB2) on the right, and between them the trust boundary drawn as an
arc. Every message that crosses it is an asset: a card on the arc, its header in the colour of the side that sends it, with its
threat tag; the uplinks of R1-R3 above the middle and the downlinks below. An eavesdropper (AV2), drawn in TikZ, points at the
uplink and the downlink. The legend and the key sit in framed boxes under the picture.

The layout (positions, routes, texts of the cards, palette) lives here; the semantics (elements, flows, flags, threats) live in the
model. Check: every flow that leaves the privacy boundary must carry DP noise; otherwise the script stops, because the model would
hide a leak.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import feddp_marginal_tm as model  # noqa: E402

LIBRARIES = "arrows.meta,calc,fit,backgrounds,shapes.misc,shapes.multipart,shadows"

# ----------------------------------------------------------------------------------------------------------------------------
# Palette: xcolor mixes only, so the picture needs no colour definitions of its own. The gateway side is teal, the server side
# amber; an asset card takes the colour of the side that sends it. Red marks threats and the trust boundary, violet the privacy
# boundary, blue the processes and green the data stores (the usual DFD conventions).
# ----------------------------------------------------------------------------------------------------------------------------
GW, GW_FILL = "teal!62!black", "teal!5"
SRV, SRV_FILL = "orange!78!black", "orange!6"
AV = "red!72!black"
PRIV = "violet!72!black"
INK = "black!68"
KEYHEAD = "black!62"
SHADOW = "drop shadow={opacity=.2, shadow xshift=.6pt, shadow yshift=-.8pt}"

# ----------------------------------------------------------------------------------------------------------------------------
# Layout (cm)
# ----------------------------------------------------------------------------------------------------------------------------
# The trust boundary: an arc of the circle of centre (ARC_CX, ARC_CY) and radius ARC_R, bulging towards the server, ARC_H above and
# below the centre. A card sits on the arc at the height of its flow.
ARC_CX, ARC_CY, ARC_R, ARC_H = 2.45, 0.7, 8.0, 5.35
CARD_TW = 4.4          # text width of an asset card
TAG_GAP = 0.25         # between a card and its threat tag


def arc_x(y: float) -> float:
    return ARC_CX + math.sqrt(ARC_R ** 2 - (y - ARC_CY) ** 2)


NODES = {
    "D1": ((0.6, 0.7), "store, minimum width=15mm", r"D1 Local\\Traffic\\(raw)"),
    "P2": ((3.55, 0.7), "multi, minimum size=26.5mm", r"P2 Local\\Statistics,\\Noise Addition\\\& Masking"),
    "P3": ((18.0, 2.55), "process, minimum size=25mm", r"P3 Secure\\Aggregation\\(SecAgg$^{+}$)"),
    "D2": ((20.75, 0.3), "store, minimum width=21mm", r"D2 Global Noisy\\Count Table"),
    "P4": ((18.0, -1.95), "process, minimum size=25mm", r"P4 Post-\\Processing,\\Generator"),
}

# Assets: flow key -> (height on the arc, title, content, protection, route).
# route = (source anchor angle, target anchor angle); an uplink runs P2 -> card -> tag -> P3, a downlink P4 -> tag -> card -> P2.
ASSETS = {
    "DF2": (4.2, r"R1 uplink", r"one-way tables (fine bins, per class)", r"noise share + SecAgg$^{+}$ mask", (62, 148)),
    "DF4": (2.55, r"R2 uplink", r"pair tables (coarse bins)", r"noise share + SecAgg$^{+}$ mask", (34, 180)),
    "DF6": (0.9, r"R3 uplink", r"tree tables (root; parent, child; class)", r"noise share + SecAgg$^{+}$ mask", (7, 212)),
    "DF3": (-1.15, r"Downlink for R2", r"noise scale, coarse-bin maps", r"post-processing of R1", (152, -27)),
    "DF5": (-2.8, r"Downlink for R3", r"noise scale, maps, tree $T^{\star}$", r"post-processing of R1, R2", (208, -58)),
}

# Flows that stay inside one side: key -> (TikZ path with {lab} where the label node goes, label options, label text).
INNER = {
    "DF1": (r"(D1.east) -- {lab} (P2.west)", "pos=.5, above", r"DF1"),
    "DF8": (r"(P3.east) -| {lab} (D2.north)", "pos=.75, right", r"DF8\\noisy sum"),
    "DF9": (r"(D2.south) |- {lab} (P4.east)", "pos=.25, right", r"DF9\\noisy tables"),
}

# The two trust sides: key -> (x0, y0, x1, y1 of the body, header height, colour, fill, title, subtitle).
PANELS = {
    "B_gw": (-0.65, -3.6, 5.4, 5.25, 0.9, GW, GW_FILL, r"TB1~ Gateway \textit{k} (\textit{k}\,=\,1--5)", r"trusted with its own traffic"),
    "B_srv": (15.75, -3.6, 22.25, 5.25, 0.9, SRV, SRV_FILL, r"TB2~ Honest-but-curious", r"aggregation server"),
}

# The eavesdropper (base of the figure) and the two bundles it points at: name -> (x of the bracket, lower y, upper y).
SPY = (14.42, -6.05)
BUNDLES = {"uplink": (14.95, 0.3, 4.78, 3.38), "downlink": (13.9, -3.38, -0.58, -1.98)}   # (x, lower y, upper y, label y)

# Legend and key boxes under the picture.
BOX_X0, BOX_X1 = -0.65, 22.25
LEGEND_TOP = -6.95
BOX_HEAD = 0.46

PREAMBLE = r"""% Generated by Model/threat_model/to_tikz.py from the pytm model feddp_marginal_tm.py. Do not edit by hand: change the model or
% the layout in to_tikz.py and run it again.
% Preamble needed:  \usepackage{tikz}  \usetikzlibrary{LIBS}
% To fit the text width:  \resizebox{\linewidth}{!}{\input{feddp_marginal_dfd.tex}}
% No custom macros or colours: the same code also renders in a TikZ-only editor such as tikz.dev/editor/web.
""".replace("LIBS", LIBRARIES)

STYLES = r"""  font=\sffamily\footnotesize, line join=round, >={Latex[length=2.2mm, width=1.6mm]},
  process/.style={circle, draw=blue!55!black, line width=.9pt, top color=white, bottom color=blue!13, align=center,
    inner sep=1pt, <SHADOW>},
  multi/.style={process, double=white, double distance=1.3pt},
  store/.style={align=center, minimum height=9.5mm, inner sep=2.5pt, fill=green!4},
  storeline/.style={draw=green!40!black, line width=1.2pt},
  flow/.style={->, line width=.8pt, draw=<INK>},
  lab/.style={font=\sffamily\scriptsize, align=center, inner sep=1.5pt, fill=white, fill opacity=.95, text opacity=1,
    rounded corners=1pt},
  card/.style={rectangle split, rectangle split parts=2, draw=#1, line width=.8pt, rectangle split part fill={#1,white},
    text width=<CARDW>cm, align=center, inner sep=2.4pt, rounded corners=1.5pt, font=\sffamily\scriptsize,
    execute at begin node={\hyphenpenalty=10000\relax}},
  avtag/.style={rounded rectangle, rounded rectangle west arc=none, fill=<AV>, draw=red!45!black, line width=.5pt,
    text=white, font=\sffamily\scriptsize\bfseries, inner xsep=3.5pt, inner ysep=2.5pt, minimum height=6mm, <SHADOW>},
  trust/.style={draw=<AV>, line width=1.6pt, dash pattern=on 7pt off 3.5pt, line cap=round},
  privacy/.style={draw=<PRIV>, line width=1.3pt, dash pattern=on 7pt off 2pt on 1.5pt off 2pt},
  pill/.style={font=\sffamily\scriptsize\bfseries, align=center, inner xsep=5pt, inner ysep=2.5pt, text=white,
    rounded corners=2.5pt, <SHADOW>},
  tap/.style={-{Latex[length=2.2mm, width=1.8mm]}, draw=<AV>, line width=.9pt, dash pattern=on 3pt off 2pt},
  bracket/.style={draw=<AV>, line width=1.3pt, line cap=round},
  bundle/.style={font=\sffamily\scriptsize\itshape, text=<AV>, inner sep=1pt, fill=white, fill opacity=.95, text opacity=1,
    rounded corners=1pt},"""
STYLES_TEMPLATE = STYLES


def styles() -> str:
    out = STYLES_TEMPLATE
    for k, v in {"<SHADOW>": SHADOW, "<INK>": INK, "<AV>": AV, "<PRIV>": PRIV, "<CARDW>": f"{CARD_TW:.2f}"}.items():
        out = out.replace(k, v)
    return out


def threat_ids(findings) -> list[str]:
    return sorted({f.threat_id for f in findings}, key=lambda s: int(s.lstrip("AV")))


def bold_code(text: str) -> str:
    """The element or flow code at the start of a label in bold (followed by a space or a line break)."""
    return re.sub(r"^((?:DF|[PD])\d+)(?= |\\\\)", r"\\textbf{\1}", text)


def framed(x0, y0, x1, y1, head_h, colour, fill) -> list[str]:
    """A rounded box with a coloured header band of height head_h and a soft shadow (drawn on the current layer)."""
    yt = y1 + head_h
    return [rf"\path[fill={fill}, rounded corners=4pt, {SHADOW}] ({x0},{y0}) rectangle ({x1},{yt});",
            rf"\begin{{scope}} \clip[rounded corners=4pt] ({x0},{y0}) rectangle ({x1},{yt}); "
            rf"\fill[{colour}] ({x0},{y1}) rectangle ({x1},{yt}); \end{{scope}}",
            rf"\draw[draw={colour}, line width=.9pt, rounded corners=4pt] ({x0},{y0}) rectangle ({x1},{yt});"]


def hacker(x: float, y: float) -> str:
    """A hooded attacker behind a laptop, drawn with TikZ paths (no image). (x, y) = middle of the base of the laptop."""
    return rf"""\begin{{scope}}[shift={{({x},{y})}}]
  \fill[black, opacity=.13] (0,0) ellipse [x radius=1.0, y radius=0.09];
  \fill[black!80] (-0.88,0.02) .. controls (-0.88,0.46) and (-0.63,0.7) .. (-0.28,0.78) -- (0.28,0.78)
    .. controls (0.63,0.7) and (0.88,0.46) .. (0.88,0.02) -- cycle;
  \fill[black!80] (0,1.84) .. controls (0.47,1.83) and (0.64,1.43) .. (0.6,1.04) .. controls (0.57,0.8) and (0.44,0.7) .. (0.3,0.68)
    -- (-0.3,0.68) .. controls (-0.44,0.7) and (-0.57,0.8) .. (-0.6,1.04) .. controls (-0.64,1.43) and (-0.47,1.83) .. (0,1.84) -- cycle;
  \fill[black!52] (0,1.15) ellipse [x radius=0.34, y radius=0.41];
  \fill[black] (0,1.12) ellipse [x radius=0.28, y radius=0.35];
  \fill[red!90!orange] (-0.115,1.16) ellipse [x radius=0.075, y radius=0.03] (0.115,1.16) ellipse [x radius=0.075, y radius=0.03];
  \path[fill=gray!28, draw=gray!62, line width=.5pt, rounded corners=1.5pt, {SHADOW}] (-0.66,0.08) rectangle (0.66,0.72);
  \node[font=\ttfamily\bfseries\scriptsize, text={AV}, inner sep=0pt] at (0,0.4) {{</>}};
  \fill[gray!62, rounded corners=.8pt] (-0.84,0) rectangle (0.84,0.1);
\end{{scope}}"""


def tikz(el) -> str:
    L = [PREAMBLE, r"\begin{tikzpicture}[", styles(), "]"]

    L.append("% --- the two trust sides and the privacy boundary (behind everything)")
    L.append(r"\begin{scope}[on background layer]")
    for key, (x0, y0, x1, y1, hh, colour, fill, title, sub) in PANELS.items():
        L += framed(x0, y0, x1, y1, hh, colour, fill)
    L.append(r"\end{scope}")
    for key, (x0, y0, x1, y1, hh, colour, fill, title, sub) in PANELS.items():
        L.append(rf"\node[anchor=west, align=left, text=white, inner sep=0pt] at ({x0 + 0.28},{y1 + hh / 2:.3f}) "
                 rf"{{\textbf{{{title}}}\\{{\scriptsize {sub}}}}};")

    L.append("% --- elements")
    for key, ((x, y), shape, text) in NODES.items():
        L.append(rf"\node[{shape}] ({key}) at ({x},{y}) {{{bold_code(text)}}};")
        if shape.startswith("store"):
            L.append(rf"\draw[storeline] ({key}.north west) -- ({key}.north east) ({key}.south west) -- ({key}.south east);")

    L.append("% --- privacy boundary: raw records and exact counts stay inside a gateway")
    L.append(r"\begin{scope}[on background layer]")
    L.append(rf"\node[fit=(D1)(P2), inner sep=2.8mm, rounded corners=6pt, fill=violet!4, draw=none] (PB) {{}};")
    L.append(rf"\draw[privacy, rounded corners=6pt] (PB.south west) rectangle (PB.north east);")
    L.append(r"\end{scope}")
    L.append(rf"\node[pill, fill={PRIV}, anchor=north west] at ([yshift=-2.5pt]PB.south west) {{PB~ Privacy boundary}};")

    L.append("% --- trust boundary between the gateways and the server: an arc")
    a = math.degrees(math.asin(ARC_H / ARC_R))
    L.append(rf"\draw[trust] ({ARC_CX},{ARC_CY}) ++({a:.3f}:{ARC_R}) arc[start angle={a:.3f}, end angle={-a:.3f}, radius={ARC_R}];")
    top = arc_x(ARC_CY + ARC_H)
    L.append(rf"\node[pill, fill={AV}, anchor=south] at ({top:.3f},{ARC_CY + ARC_H + 0.12:.3f}) "
             rf"{{Trust boundary\\{{\mdseries gateway $\mid$ server}}}};")

    L.append("% --- assets: the messages that cross the trust boundary (cards on the arc, threat tags from the pytm findings)")
    for key, (y, title, content, prot, _route) in ASSETS.items():
        f = el[key]
        colour = GW if f.uplink else SRV
        L.append(rf"\node[card={colour}] (C{key}) at ({arc_x(y):.3f},{y}) "
                 rf"{{\textcolor{{white}}{{\textbf{{{key}}}\enspace {title}}}\nodepart{{two}}{content}\\\textit{{{prot}}}}};")
        # The part fills of a split rectangle sit behind its background path, so a drop shadow would cover them: the shadow of
        # a card is drawn by hand on the background layer instead.
        L.append(rf"\begin{{scope}}[on background layer] \fill[black, opacity=.2, rounded corners=1.5pt] "
                 rf"([xshift=.6pt, yshift=-.8pt]C{key}.south west) rectangle ([xshift=.6pt, yshift=-.8pt]C{key}.north east); "
                 rf"\end{{scope}}")
        tags = ", ".join(threat_ids(f.findings)) or "--"
        L.append(rf"\node[avtag, anchor=west] (T{key}) at ([xshift={TAG_GAP}cm]C{key}.east) {{{tags}}};")

    L.append("% --- data flows across the trust boundary")
    for key, (y, title, content, prot, (sa, ta)) in ASSETS.items():
        f = el[key]
        src, dst = f.source.name.split()[0], f.sink.name.split()[0]
        if f.uplink:
            path = (rf"({src}.{sa}) to[out={sa}, in=180] (C{key}.west) (C{key}.east) -- (T{key}.west) "
                    rf"(T{key}.east) to[out=0, in={ta}] ({dst}.{ta})")
        else:
            path = (rf"({src}.{sa}) to[out={sa}, in=0] (T{key}.east) (T{key}.west) -- (C{key}.east) "
                    rf"(C{key}.west) to[out=180, in={ta}] ({dst}.{ta})")
        L.append(rf"\draw[flow] {path};")

    L.append("% --- flows inside one side")
    for key, (path, opts, text) in INNER.items():
        L.append(rf"\draw[flow] {path.format(lab=rf'node[lab, {opts}] {{{bold_code(text + ' ')}}}')};")

    L.append("% --- AV2: an eavesdropper on the uplink and the downlink")
    x, y = SPY
    for name, (bx, y0, y1, ylab) in BUNDLES.items():
        L.append(rf"\draw[bracket] ({bx - 0.13},{y0}) -- ({bx},{y0}) -- ({bx},{y1}) -- ({bx - 0.13},{y1});")
        L.append(rf"\node[bundle, rotate=90, anchor=north] at ({bx + 0.05},{ylab}) {{{name}}};")  # between two flow lines
    L.append(hacker(x, y))
    for name, (bx, y0, y1, _ylab) in BUNDLES.items():
        L.append(rf"\draw[tap] ({x + (0.22 if bx > x else -0.22)},{y + 1.95:.3f}) -- ({bx},{y0 - 0.07:.3f});")
    L.append(rf"\node[pill, fill={AV}, anchor=north] at ({x},{y - 0.1:.3f}) {{AV2 Eavesdropper}};")

    L.append("% --- legend and key")
    L += legend_and_key(el["TM"])
    L.append(r"\end{tikzpicture}")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# Legend and key: three framed boxes under the picture
# ----------------------------------------------------------------------------------------------------------------------------
def _mini_card(x0: float, colour: str) -> str:
    return (rf"\fill[white] ({x0},-0.17) rectangle ({x0 + 0.5},0.17); \fill[{colour}] ({x0},0.05) rectangle ({x0 + 0.5},0.17); "
            rf"\draw[draw={colour}, line width=.6pt, rounded corners=.8pt] ({x0},-0.17) rectangle ({x0 + 0.5},0.17);")


def _mini_panel(x0: float, colour: str, fill: str) -> str:
    return (rf"\fill[{fill}] ({x0},-0.17) rectangle ({x0 + 0.5},0.17); \fill[{colour}] ({x0},0.08) rectangle ({x0 + 0.5},0.17); "
            rf"\draw[draw={colour}, line width=.6pt, rounded corners=.8pt] ({x0},-0.17) rectangle ({x0 + 0.5},0.17);")


# Legend rows: (symbol width, symbol drawn from x = 0 to its width around y = 0, text).
LEGEND_ROWS = [
    [(0.5, r"\node[process, minimum size=5mm, inner sep=0pt] at (0.25,0) {};", "process"),
     (0.5, r"\node[multi, minimum size=5mm, inner sep=0pt] at (0.25,0) {};", "one per gateway"),
     (0.8, r"\fill[green!4] (0,-0.17) rectangle (0.8,0.17); \draw[storeline] (0,0.17) -- (0.8,0.17) (0,-0.17) -- (0.8,-0.17);",
      "data store"),
     (0.8, r"\draw[flow] (0,0) -- (0.8,0);", "data flow"),
     (1.12, _mini_card(0, GW) + " " + _mini_card(0.62, SRV), "asset crossing the trust boundary"),
     (0.75, r"\node[avtag, minimum height=4.6mm, inner ysep=1.2pt, anchor=west] at (0,0) {AV};", "attack vector")],
    [(1.12, _mini_panel(0, GW, GW_FILL) + " " + _mini_panel(0.62, SRV, SRV_FILL), "trust side (TB1 gateway, TB2 server)"),
     (0.8, r"\draw[trust] (0,0) -- (0.8,0);", "trust boundary"),
     (0.8, r"\draw[privacy] (0,0) -- (0.8,0);",
      "privacy boundary (PB): raw records and exact counts inside; every flow out carries a DP noise share")],
]
LEGEND_ROWS_DEFAULT = LEGEND_ROWS
ROW_GAP = 0.62         # between the text of one legend item and the symbol of the next
KEY_STEP = 0.4
ABBREVIATIONS = [
    r"\textbf{R1--R3} the three releases: one-way, pairs, tree tables",
    r"\textbf{P}$n$ process; \textbf{D}$n$ data store; \textbf{DF}$n$ data flow",
    r"\textbf{TB} trust side; \textbf{PB} privacy boundary; $T^{\star}$ Chow--Liu tree",
    r"SecAgg$^{+}$ secure aggregation; \textbf{DP} differential privacy",
]


def legend_and_key(tm) -> list[str]:
    out = []
    # Legend box: full width, two rows.
    ly1 = LEGEND_TOP - BOX_HEAD
    ly0 = ly1 - 0.15 - 0.55 * len(LEGEND_ROWS)
    out += framed(BOX_X0, ly0, BOX_X1, ly1, BOX_HEAD, KEYHEAD, "white")
    out.append(rf"\node[anchor=west, text=white, font=\sffamily\scriptsize\bfseries, inner sep=0pt] at ({BOX_X0 + 0.28},"
               rf"{ly1 + BOX_HEAD / 2:.3f}) {{Legend}};")
    out.append(r"\begin{scope}[font=\sffamily\scriptsize]")
    for r, row in enumerate(LEGEND_ROWS):
        yr = ly1 - 0.36 - r * 0.55
        prev = None
        for i, (w, sym, text) in enumerate(row):
            c = f"lg{r}s{i}"
            at = f"({BOX_X0 + 0.35},{yr:.3f})" if prev is None else f"([xshift={ROW_GAP}cm]{prev}.east)"
            out.append(rf"\coordinate ({c}) at {at};")
            out.append(rf"\begin{{scope}}[shift={{({c})}}] {sym} \end{{scope}}")
            out.append(rf"\node[anchor=west, inner sep=0pt] (lg{r}t{i}) at ([xshift={w + 0.15}cm]{c}) {{{text}}};")
            prev = f"lg{r}t{i}"
    out.append(r"\end{scope}")

    # Key boxes: attack vectors (left) and abbreviations (right).
    found = {f.threat_id for f in tm.findings}
    threats = sorted((t for t in tm._get_state().threats if t.id in found), key=lambda t: int(t.id.lstrip("AV")))
    av_lines = [rf"\textcolor{{{AV}}}{{\textbf{{{t.id}}}}}~ {t.short}" for t in threats]
    n_lines = max(sum(s.count(r"\\") + 1 for s in av_lines), len(ABBREVIATIONS))
    ky1 = ly0 - 0.3 - BOX_HEAD
    ky0 = ky1 - 0.3 - KEY_STEP * n_lines
    xm = (BOX_X0 + BOX_X1) / 2
    for (x0, x1, title, colour, lines) in ((BOX_X0, xm - 0.15, "Attack vectors (AV)", AV, av_lines),
                                          (xm + 0.15, BOX_X1, "Abbreviations", KEYHEAD, ABBREVIATIONS)):
        out += framed(x0, ky0, x1, ky1, BOX_HEAD, colour, "white")
        out.append(rf"\node[anchor=west, text=white, font=\sffamily\scriptsize\bfseries, inner sep=0pt] at ({x0 + 0.28},"
                   rf"{ky1 + BOX_HEAD / 2:.3f}) {{{title}}};")
        yy = ky1 - 0.18
        for text in lines:
            out.append(rf"\node[anchor=north west, align=left, inner sep=0pt, font=\sffamily\scriptsize] at ({x0 + 0.35},{yy:.3f}) "
                       rf"{{{text}}};")
            yy -= KEY_STEP * (text.count(r"\\") + 1)
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Checks and report
# ----------------------------------------------------------------------------------------------------------------------------
def crossings(el):
    """Flows that cross the privacy boundary, with their direction."""
    priv = el["B_priv"]
    rows = []
    for key, f in el.items():
        if key.startswith("DF"):
            a, b = model.within(f.source, priv), model.within(f.sink, priv)
            if a != b:
                rows.append((key, f, "out" if a else "in"))
    return rows


def check(el) -> list[str]:
    errors = [f"{key} leaves the privacy boundary without DP noise" for key, f, d in crossings(el) if d == "out" and not f.dp]
    for key, f in el.items():
        if key.startswith("DF") and key not in ASSETS and key not in INNER:
            errors.append(f"{key} is in the model but not in the layout")
        if key.startswith("DF") and f.federationChannel and key not in ASSETS:
            errors.append(f"{key} crosses the trust boundary but has no asset card")
    errors += [f"{key} is in the layout but not in the model" for key in (*NODES, *ASSETS, *INNER) if key not in el]
    return errors


def natural(key: str):
    m = re.match(r"([A-Z]+)(\d+)$", key)
    return (m.group(1), int(m.group(2))) if m else (key, 0)


def plain(text: str) -> str:
    """LaTeX of a card back to plain text for the report."""
    return text.replace("$^{+}$", "+").replace("$T^{\\star}$", "T*").replace("--", "-")


def report(el) -> str:
    tm = el["TM"]
    by_threat = defaultdict(list)
    for f in tm.findings:
        by_threat[f.threat_id].append(f)
    threats = {t.id: t for t in tm._get_state().threats}
    key_of = {id(v): k for k, v in el.items()}
    order = lambda s: int(s.lstrip("AV"))  # noqa: E731
    out = ["# FedDP-Marginal threat model (pytm)", "",
           "Generated by `to_tikz.py` from `feddp_marginal_tm.py` and `threats_feddp.json`; do not edit by hand.", "",
           tm.description, "",
           "Severity and likelihood are a qualitative assessment written into `threats_feddp.json`, not a measurement.", "",
           "## Assumptions and scope", ""]
    out += [f"- **{a.name}.** {a.description}" for a in tm.assumptions]
    out += ["", "## Findings by threat", "", "| ID | Threat | Severity | Elements |", "|---|---|---|---|"]
    for tid in sorted(by_threat, key=order):
        elems = ", ".join(sorted({key_of[id(f.element)] for f in by_threat[tid]}, key=natural))
        out.append(f"| {tid} | {threats[tid].description} | {threats[tid].severity} | {elems} |")
    out += ["", "## Assets crossing the trust boundary", "",
            "Every message between a gateway (TB1) and the server (TB2) that the figure draws, in the order of the protocol.", "",
            "| Flow | Asset | From | To | Protection | Threats |", "|---|---|---|---|---|---|"]
    for key in sorted(ASSETS, key=natural):                 # the flows are numbered in protocol order
        f = el[key]
        _y, title, content, prot, _r = ASSETS[key]
        out.append(f"| {key} | {plain(f'{title}: {content}')} | {f.source.name} | {f.sink.name} | {plain(prot)} | "
                   f"{', '.join(threat_ids(f.findings)) or '-'} |")
    out += ["", "## Privacy-boundary crossings", "",
            "Raw records and exact counts exist only inside the privacy boundary of a gateway. A flow out of it must carry DP noise.",
            "", "| Flow | From | To | Direction | DP noise |", "|---|---|---|---|---|"]
    for key, f, d in sorted(crossings(el), key=lambda r: natural(r[0])):
        noise = ("one gateway's share" if f.perClientVector else "yes (post-processing)") if f.dp else "no (no data)"
        out.append(f"| {key} | {f.source.name} | {f.sink.name} | {d} | {noise} |")
    out += ["", "## Threat details", ""]
    for tid in sorted(threats, key=order):
        t = threats[tid]
        out += [f"### {tid}: {t.description}", "", t.details, "",
                f"- Applies to: {', '.join(sorted({key_of[id(f.element)] for f in by_threat[tid]}, key=natural)) or 'none'}",
                f"- Severity: {t.severity}; likelihood: {t.likelihood}",
                f"- Mitigations: {t.mitigations}",
                f"- References: {t.references}", ""]
    return "\n".join(out)


# ----------------------------------------------------------------------------------------------------------------------------
# Portrait layout (--portrait): the same picture, about 17 cm wide instead of 23 cm, for a portrait page of the thesis. The two
# trust sides become narrow columns (D1 above P2; P3, D2 and P4 one above the other), the asset cards are narrower, and the legend
# takes three rows. Elements, flows, cards and threat tags are the same as in the default layout.
# ----------------------------------------------------------------------------------------------------------------------------
def use_portrait() -> None:
    global ARC_CX, ARC_CY, ARC_R, ARC_H, CARD_TW, NODES, ASSETS, INNER, PANELS, SPY, BUNDLES, BOX_X0, BOX_X1, LEGEND_TOP, LEGEND_ROWS
    ARC_CX, ARC_CY, ARC_R, ARC_H = -0.6, 0.7, 8.0, 5.35
    CARD_TW = 3.55
    NODES = {
        "D1": ((1.8, 3.75), "store, minimum width=15mm", r"D1 Local\\Traffic\\(raw)"),
        "P2": ((1.8, 0.55), "multi, minimum size=26.5mm", r"P2 Local\\Statistics,\\Noise Addition\\\& Masking"),
        "P3": ((14.35, 3.0), "process, minimum size=25mm", r"P3 Secure\\Aggregation\\(SecAgg$^{+}$)"),
        "D2": ((14.35, 0.3), "store, minimum width=21mm", r"D2 Global Noisy\\Count Table"),
        "P4": ((14.35, -2.4), "process, minimum size=25mm", r"P4 Post-\\Processing,\\Generator"),
    }
    ASSETS = {key: (y, title, content, prot, route) for key, (y, (_y, title, content, prot, _r), route) in {
        "DF2": (4.35, ASSETS["DF2"], (75, 150)),
        "DF4": (2.55, ASSETS["DF4"], (42, 180)),
        "DF6": (0.75, ASSETS["DF6"], (8, 210)),
        "DF3": (-1.2, ASSETS["DF3"], (155, -22)),
        "DF5": (-3.0, ASSETS["DF5"], (210, -62)),
    }.items()}
    INNER = {
        "DF1": (r"(D1.south) -- {lab} (P2.north)", "pos=.45, right", r"DF1"),
        "DF8": (r"(P3.south) -- {lab} (D2.north)", "pos=.5, right=3pt", r"DF8 noisy sum"),
        "DF9": (r"(D2.south) -- {lab} (P4.north)", "pos=.5, right=3pt", r"DF9 noisy tables"),
    }
    PANELS = {
        "B_gw": (-0.55, -4.0, 4.15, 5.3, 0.9, GW, GW_FILL, r"TB1~ Gateway \textit{k} (\textit{k}\,=\,1--5)",
                 r"trusted with its own traffic"),
        "B_srv": (12.15, -4.0, 16.55, 5.3, 0.9, SRV, SRV_FILL, r"TB2~ Honest-but-curious", r"aggregation server"),
    }
    SPY = (11.0, -6.25)
    BUNDLES = {"uplink": (11.55, 0.2, 4.9, 3.45), "downlink": (10.5, -3.6, -0.65, -2.1)}
    BOX_X0, BOX_X1 = -0.55, 16.55
    LEGEND_TOP = -7.15
    LEGEND_ROWS = [LEGEND_ROWS_DEFAULT[0][:4],
                   LEGEND_ROWS_DEFAULT[0][4:] + LEGEND_ROWS_DEFAULT[1][:1],
                   LEGEND_ROWS_DEFAULT[1][1:]]


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--portrait", action="store_true", help="narrow layout for a portrait page (about 17 cm wide)")
    ap.add_argument("--out", type=Path, help="write only the TikZ picture to this file (the reports and the default "
                                             "figure of this folder are left as they are)")
    args = ap.parse_args()
    if args.portrait:
        use_portrait()
    el = model.build()
    tm = el["TM"]
    tm.check()
    tm.resolve()
    errors = check(el)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    code = tikz(el)
    if args.out:
        args.out.write_text(code, encoding="utf-8")
        print(f"{len(tm.findings)} findings from {len(tm._get_state().threats)} threats; "
              f"{'portrait' if args.portrait else 'default'} figure written to {args.out}")
        return 0
    (HERE / "feddp_marginal_dfd.tex").write_text(code, encoding="utf-8")
    bundle = {
        "title": tm.name,
        "generated_by": "Model/threat_model/to_tikz.py (pytm model feddp_marginal_tm.py)",
        "latex_preamble": [r"\usepackage{tikz}", rf"\usetikzlibrary{{{LIBRARIES}}}"],
        "latex_use": r"\resizebox{\linewidth}{!}{\input{feddp_marginal_dfd.tex}}",
        "paste_into_web_editor": "Copy the text of feddp_marginal_dfd.tex (the same as 'tikz' below, unescaped) into the Source pane.",
        "findings": len(tm.findings),
        "tikz": code,
    }
    (HERE / "feddp_marginal_dfd.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "feddp_marginal_findings.md").write_text(report(el), encoding="utf-8")
    (HERE / "feddp_marginal_dfd.dot").write_text(tm.dfd(), encoding="utf-8")
    print(f"{len(tm.findings)} findings from {len(tm._get_state().threats)} threats; "
          f"{len(crossings(el))} privacy-boundary crossings; files written to {HERE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
