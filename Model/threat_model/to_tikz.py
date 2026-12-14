#!/usr/bin/env python3
"""Builds the pytm model of `feddp_marginal_tm.py`, resolves its threats, checks the privacy boundary and writes:

- `feddp_marginal_dfd.tex`  the DFD as a TikZ picture (portrait, about 20 cm wide), every AV tag taken from the pytm findings;
- `feddp_marginal_dfd.json`  the same picture bundled with its LaTeX preamble;
- `feddp_marginal_findings.md`  the findings, the assets and the control, the privacy-boundary crossings and the assumptions;
- `feddp_marginal_dfd.dot`  pytm's own Graphviz DFD.

The picture redraws the author's draw.io diagram (`Threat_model_final.drawio`) with the usual DFD shapes: a process is a circle, a
data store two parallel lines, an external entity a rectangle, a trust boundary a red dashed frame, the privacy boundary a violet
frame. What a flow carries is written on the flow. The codes are small tags set on the edge of what they mark: A (asset, amber),
C (control, green), AV (attack vector, red). The two threat actors (the honest-but-curious server and the eavesdropper) are drawn
apart from the DFD (the eavesdropper as a hooded figure), each named in a red rounded box, with dashed red arrows to what they observe. A legend and a key sit under the picture.

The layout lives here; the semantics (elements, flows, flags, threats, assets, controls) live in the model. Check: every flow that
leaves the privacy boundary must carry DP noise; otherwise the script stops, because the model would hide a leak.

    python to_tikz.py                 # writes the files above into this folder
    python to_tikz.py --out FILE      # writes only the TikZ picture to FILE
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import feddp_marginal_tm as model  # noqa: E402

LIBRARIES = "arrows.meta,calc,fit,backgrounds,shapes.misc,shadows"

# ----------------------------------------------------------------------------------------------------------------------------
# Palette (xcolor mixes only, no colour definitions of its own)
# ----------------------------------------------------------------------------------------------------------------------------
TRUST = "red!70!black"
PRIV = "violet!70!black"
AVC = "red!72!black"
INK = "black!72"
SHADOW = "drop shadow={opacity=.18, shadow xshift=.5pt, shadow yshift=-.7pt}"

# ----------------------------------------------------------------------------------------------------------------------------
# Layout (cm)
# ----------------------------------------------------------------------------------------------------------------------------
TB = {  # trust boundaries: key -> (x0, y0, x1, y1, title above the frame or None)
    "B_gw": (0.0, 0.9, 5.0, 12.4, r"5$\times$ Gateway"),
    "B_srv": (14.0, 0.9, 19.8, 12.4, None),
}
# Elements: key -> (kind, (x, y), size in mm, text). kind: process, store, entity (external), internal (internal entity).
NODES = {
    "D_data": ("store", (1.3, 11.0), 18, r"Data"),
    "E_gw": ("internal", (1.3, 9.35), 18, r"Gateway"),
    "P1": ("process", (3.0, 6.0), 27.5, r"\textbf{P1} Local\\Statistics,\\Noise Addition\\\& Masking"),
    "P2": ("process", (17.4, 7.4), 26, r"\textbf{P2} Secure\\Aggregation\\(SecAgg$^{+}$)"),
    "D_tab": ("store", (17.4, 4.95), 25, r"Global Noisy\\Count Table"),
    "P3": ("process", (17.4, 2.7), 26, r"\textbf{P3} Post\\Processing,\\Generator"),
    "D_syn": ("store", (17.4, -0.6), 24, r"Synthetic Data"),
    "P4": ("process", (17.4, -3.15), 25, r"\textbf{P4} IDS\\training and\\evaluation"),
    "E_op": ("entity", (13.3, -3.15), 20, r"IDS Operator"),
}
# Where the A tag of a data store sits: anchor of the store.
STORE_TAG = {"D_data": "north west", "D_tab": "south west", "D_syn": "north west"}

LANE_X0, LANE_X1 = 5.3, 13.85
DF_X_UP, BOX_X, CTRL_X, AV_X = 5.78, 7.75, 11.0, 13.38
DF_X_DOWN = 10.05
BOX_W, CTRL_W = 3.25, 2.3
# Uplinks: flow -> (lane y, angle at P1, angle at P2, text)
UPLINKS = {
    "DF1": (8.9, 50, 150, r"one-way tables\\(fine bins, per class)"),
    "DF3": (7.4, 22, 180, r"pair tables\\(coarse bins)"),
    "DF5": (5.9, 0, 210, r"tree tables\\(root; parent, child; class)"),
}
# Downlinks: flow -> (lane y, angle at P3, angle at P1, text)
DOWNLINKS = {
    "DF2": (3.4, 160, -35, r"noise scale, coarse-bin maps\\\textit{post-processing of R1}"),
    "DF4": (2.0, 200, -70, r"noise scale, maps, tree $T^{\star}$\\\textit{post-processing of R1, R2}"),
}
BRACKET_X = 12.72
BRACKETS = {"Uplink": (5.2, 9.62, "above"), "Downlink": (1.42, 3.98, "below")}
CURIOUS = (16.9, 10.9)          # honest-but-curious server (threat actor)
SPY = (10.6, -1.95)               # eavesdropper: base of the laptop; its name sits in a threat-actor box, like the server
SPY_TARGETS = ((2.7, .38), (5.2, .55))   # (y on the bracket, position of the AV3 tag on the arrow)

BOX_X0, BOX_X1 = -0.2, 20.0
LEGEND_TOP = -4.95
BOX_HEAD = 0.46

PREAMBLE = r"""% Generated by Model/threat_model/to_tikz.py from the pytm model feddp_marginal_tm.py (after the draw.io diagram
% Threat_model_final.drawio). Do not edit by hand: change the model or the layout in to_tikz.py and run it again.
% Preamble needed:  \usepackage{tikz}  \usetikzlibrary{LIBS}
% To fit the text width:  \resizebox{\linewidth}{!}{\input{feddp_marginal_dfd.tex}}
""".replace("LIBS", LIBRARIES)

STYLES = rf"""  font=\sffamily\footnotesize, line join=round, >={{Latex[length=2.2mm, width=1.6mm]}},
  process/.style={{circle, draw=blue!55!black, line width=.9pt, top color=white, bottom color=blue!12, align=center,
    inner sep=1pt, {SHADOW}}},
  store/.style={{align=center, minimum height=8.5mm, inner sep=2.5pt, fill=green!5}},
  storeline/.style={{draw=green!40!black, line width=1.2pt}},
  entity/.style={{rectangle, draw=black!70, line width=.9pt, fill=gray!14, align=center, minimum height=11mm,
    inner sep=3pt, {SHADOW}}},
  internal/.style={{entity, draw=cyan!45!black, fill=cyan!14}},
  flow/.style={{->, line width=.8pt, draw={INK}}},
  carry/.style={{rectangle, rounded corners=2pt, draw=black!35, line width=.5pt, fill=white, align=center,
    font=\sffamily\scriptsize, inner sep=2.4pt, text width={BOX_W}cm}},
  ctrl/.style={{carry, draw=green!45!black, fill=green!4, text width={CTRL_W}cm, font=\sffamily\scriptsize\itshape}},
  dfpill/.style={{rectangle, rounded corners=1.5pt, fill=black!70, text=white, font=\sffamily\scriptsize\bfseries,
    inner xsep=2.2pt, inner ysep=1.6pt}},
  tag/.style={{rectangle, rounded corners=1pt, line width=.6pt, font=\sffamily\scriptsize\bfseries, inner xsep=2.4pt,
    inner ysep=1.5pt, minimum height=4.2mm, {SHADOW}}},
  atag/.style={{tag, fill=orange!22, draw=orange!72!black, text=orange!30!black}},
  ctag/.style={{tag, fill=green!20, draw=green!45!black, text=green!25!black}},
  avtag/.style={{tag, fill={AVC}, draw=red!45!black, text=white}},
  trust/.style={{draw={TRUST}, line width=1.4pt, dash pattern=on 6pt off 3pt, rounded corners=4pt}},
  privacy/.style={{draw={PRIV}, line width=1.2pt, dash pattern=on 6pt off 2pt on 1.5pt off 2pt, rounded corners=5pt}},
  blabel/.style={{font=\sffamily\scriptsize\bfseries, inner sep=2pt}},
  actor/.style={{rectangle, rounded corners=5pt, draw={AVC}, line width=1pt, fill=red!6, align=center,
    font=\sffamily\scriptsize\bfseries, text={AVC}, inner xsep=5pt, inner ysep=4pt, {SHADOW}}},
  threat/.style={{-{{Latex[length=2mm, width=1.7mm]}}, draw={AVC}, line width=.85pt, dash pattern=on 3pt off 2pt}},
  bracket/.style={{draw=black!55, line width=.9pt, double=white, double distance=1.2pt, line cap=butt}},
  bracketlab/.style={{font=\sffamily\scriptsize\bfseries, text=black!65, inner sep=2pt}},
  pill/.style={{font=\sffamily\scriptsize\bfseries, align=center, inner xsep=5pt, inner ysep=2.5pt, text=white,
    rounded corners=2.5pt, {SHADOW}}},"""


def threat_ids(findings) -> list[str]:
    return sorted({f.threat_id for f in findings}, key=lambda s: int(s.lstrip("AV")))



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
  \node[font=\ttfamily\bfseries\scriptsize, text={AVC}, inner sep=0pt] at (0,0.4) {{</>}};
  \fill[gray!62, rounded corners=.8pt] (-0.84,0) rectangle (0.84,0.1);
\end{{scope}}"""


def asset_of(key: str) -> str | None:
    return next((a for a, (k, _t) in model.ASSETS.items() if k == key), None)


def control_of(key: str) -> str | None:
    return next((c for c, (ks, _t) in model.CONTROLS.items() if key in ks), None)


def tikz(el) -> str:
    L = [PREAMBLE, r"\begin{tikzpicture}[", STYLES, "]"]

    L.append("% --- elements")
    for key, (kind, (x, y), size, text) in NODES.items():
        if kind == "process":
            L.append(rf"\node[process, minimum size={size}mm] ({key}) at ({x},{y}) {{{text}}};")
        elif kind == "store":
            L.append(rf"\node[store, minimum width={size}mm] ({key}) at ({x},{y}) {{{text}}};")
            L.append(rf"\draw[storeline] ({key}.north west) -- ({key}.north east) ({key}.south west) -- ({key}.south east);")
            a = asset_of(key)
            if a:
                corner = STORE_TAG[key]
                ys = "-1.4mm" if corner.startswith("north") else "1.4mm"
                anchor = "south west" if corner.startswith("north") else "north west"
                L.append(rf"\node[atag, anchor={anchor}] at ([xshift=-1.5mm, yshift={ys}]{key}.{corner}) {{{a}}};")
        else:
            L.append(rf"\node[{kind}, minimum width={size}mm] ({key}) at ({x},{y}) {{{text}}};")

    L.append("% --- trust boundaries and the privacy boundary")
    L.append(r"\begin{scope}[on background layer]")
    for key, (x0, y0, x1, y1, title) in TB.items():
        L.append(rf"\draw[trust] ({x0},{y0}) rectangle ({x1},{y1});")
    L.append(r"\node[fit=(P1), inner sep=2.4mm, rounded corners=5pt, fill=violet!4, draw=none] (PB) {};")
    L.append(r"\draw[privacy] (PB.south west) rectangle (PB.north east);")
    L.append(r"\end{scope}")
    for key, (x0, y0, x1, y1, title) in TB.items():
        L.append(rf"\node[blabel, text={TRUST}, anchor=north west] at ({x0 + 0.08},{y1 - 0.06}) {{Trust Boundary}};")
        if title:
            L.append(rf"\node[font=\sffamily\normalsize\bfseries, anchor=south] at ({(x0 + x1) / 2},{y1 + 0.1}) {{{title}}};")
    L.append(rf"\node[blabel, text={PRIV}, font=\sffamily\tiny\bfseries, anchor=north west, align=left] at ([xshift=1pt, yshift=-1pt]PB.north west) {{Privacy\\Boundary}};")

    L.append("% --- flows inside the trust boundaries")
    gw = el["_gw"]
    L.append(r"\draw[flow] (E_gw.east) -| (P1.north);")
    tags = ", ".join(threat_ids(gw.findings))
    L.append(rf"\node[avtag] at ($(E_gw.east -| P1.north)!.52!(P1.north)$) {{{tags}\enspace\mdseries Skip noise}};")
    L.append(r"\draw[flow] (P2.south) -- node[dfpill, right=4pt] {DF6} (D_tab.north);")
    L.append(r"\draw[flow] (D_tab.south) -- (P3.north);")
    L.append(r"\draw[flow] (P3.south) -- node[dfpill, right=4pt, pos=.45] {DF7} (D_syn.north);")
    L.append(r"\draw[flow] (D_syn.south) -- (P4.north);")
    L.append(r"\draw[flow] (P4.west) -- node[dfpill, above=3pt] {DF8} node[carry, text width=, below=2pt] {Result} (E_op.east);")

    L.append("% --- uplinks (gateway -> server)")
    for key, (y, a, b, text) in UPLINKS.items():
        f = el[key]
        L.append(rf"\draw[flow] (P1.{a}) to[out={a}, in=180] ({LANE_X0},{y}) -- ({LANE_X1},{y}) to[out=0, in={b}] (P2.{b});")
        L.append(rf"\node[dfpill] at ({DF_X_UP},{y}) {{{key}}};")
        L.append(rf"\node[carry] (C{key}) at ({BOX_X},{y}) {{{text}}};")
        L.append(rf"\node[atag, anchor=south west] at ([xshift=-1.5mm, yshift=-1.4mm]C{key}.north west) {{{asset_of(key)}}};")
        L.append(rf"\node[ctrl] (K{key}) at ({CTRL_X},{y}) {{noise share +\\SecAgg$^{{+}}$ mask}};")
        L.append(rf"\node[ctag, anchor=south west] at ([xshift=-1.5mm, yshift=-1.4mm]K{key}.north west) {{{control_of(key)}}};")
        av = [t for t in threat_ids(f.findings) if t != "AV3"]   # AV3 is drawn on the eavesdropper's arrows
        L.append(rf"\node[avtag] (A{key}) at ({AV_X},{y}) {{{', '.join(av)}}};")

    L.append("% --- downlinks (server -> gateway)")
    for key, (y, a, b, text) in DOWNLINKS.items():
        L.append(rf"\draw[flow] (P3.{a}) to[out={a}, in=0] ({LANE_X1},{y}) -- ({LANE_X0},{y}) to[out=180, in={b}] (P1.{b});")
        L.append(rf"\node[carry, text width={BOX_W + 0.35}cm] at ({BOX_X},{y}) {{{text}}};")
        L.append(rf"\node[dfpill] at ({DF_X_DOWN},{y}) {{{key}}};")

    L.append("% --- uplink and downlink groups")
    for name, (y0, y1, side) in BRACKETS.items():
        L.append(rf"\draw[bracket] ({BRACKET_X - 0.14},{y0}) -- ({BRACKET_X},{y0}) -- ({BRACKET_X},{y1}) -- ({BRACKET_X - 0.14},{y1});")
        yl = y1 if side == "above" else y0
        L.append(rf"\node[bracketlab, {side}=1pt] at ({BRACKET_X},{yl}) {{{name}}};")

    L.append("% --- threat actors")
    x, y = CURIOUS
    L.append(rf"\node[actor] (CUR) at ({x},{y}) {{Honest-but-curious\\server}};")
    for key, start in zip(UPLINKS, ("west", "south west", "south")):
        L.append(rf"\draw[threat] (CUR.{start}) -- (A{key}.east);")
    x, y = SPY
    L.append(hacker(x, y))
    L.append(rf"\node[actor, anchor=north] (SPY) at ({x},{y - 0.12:.2f}) {{Eavesdropper}};")
    spy_ids = sorted({t for k in (*UPLINKS, *DOWNLINKS) for t in threat_ids(el[k].findings)} - {"AV2"})
    for i, (ty, pos) in enumerate(SPY_TARGETS):
        sx = 0.3 if i == 0 else -0.3
        L.append(rf"\draw[threat] ({x + sx},{y + 1.9:.2f}) -- node[avtag, pos={pos}] {{{', '.join(spy_ids)}}} ({BRACKET_X - 0.05},{ty});")

    L.append("% --- legend and key")
    L += legend_and_key(el)
    L.append(r"\end{tikzpicture}")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------------------------------------------------------
# Legend and key
# ----------------------------------------------------------------------------------------------------------------------------
def framed(x0, y0, x1, y1, colour, title) -> list[str]:
    yt = y1 + BOX_HEAD
    return [rf"\path[fill=white, rounded corners=4pt, {SHADOW}] ({x0},{y0}) rectangle ({x1},{yt});",
            rf"\begin{{scope}} \clip[rounded corners=4pt] ({x0},{y0}) rectangle ({x1},{yt}); "
            rf"\fill[{colour}] ({x0},{y1}) rectangle ({x1},{yt}); \end{{scope}}",
            rf"\draw[draw={colour}, line width=.8pt, rounded corners=4pt] ({x0},{y0}) rectangle ({x1},{yt});",
            rf"\node[anchor=west, text=white, font=\sffamily\scriptsize\bfseries, inner sep=0pt] at ({x0 + 0.25},{y1 + BOX_HEAD / 2:.3f}) {{{title}}};"]


LEGEND_ROWS = [
    [(0.5, r"\node[process, minimum size=5mm, inner sep=0pt] at (0.25,0) {};", "process"),
     (0.8, r"\node[entity, minimum width=8mm, minimum height=3.6mm, inner sep=0pt] at (0.4,0) {};", "external entity"),
     (0.8, r"\node[internal, minimum width=8mm, minimum height=3.6mm, inner sep=0pt] at (0.4,0) {};", "internal entity"),
     (0.8, r"\draw[flow] (0,0) -- (0.8,0);", "data flow"),
     (0.62, r"\node[dfpill, anchor=west] at (0,0) {DF};", "data-flow code"),
     (0.8, r"\node[carry, text width=6mm, minimum height=3.6mm, inner sep=0pt] at (0.4,0) {};", "what the flow carries")],
    [(0.8, r"\draw[trust] (0,0) -- (0.8,0);", "trust boundary"),
     (0.8, r"\draw[privacy] (0,0) -- (0.8,0);", "privacy boundary"),
     (0.8, r"\node[actor, minimum width=8mm, minimum height=3.6mm, inner sep=0pt] at (0.4,0) {};", "threat actor"),
     (0.8, r"\draw[threat] (0,0) -- (0.8,0);", "what a threat actor observes"),
     (0.5, r"\draw[bracket] (0.36,-0.17) -- (0.5,-0.17) -- (0.5,0.17) -- (0.36,0.17);", "group of flows")],
    [(0.62, r"\node[atag, anchor=west] at (0,0) {A};", "asset"),
     (0.62, r"\node[ctag, anchor=west] at (0,0) {C};", "control (protection)"),
     (0.7, r"\node[avtag, anchor=west] at (0,0) {AV};", "attack vector")],
]
ROW_GAP = 0.6
KEY_STEP = 0.4


def legend_and_key(el) -> list[str]:
    out = []
    ly1 = LEGEND_TOP - BOX_HEAD
    ly0 = ly1 - 0.15 - 0.55 * len(LEGEND_ROWS)
    out += framed(BOX_X0, ly0, BOX_X1, ly1, "black!62", "Legend")
    out.append(r"\begin{scope}[font=\sffamily\scriptsize]")
    for r, row in enumerate(LEGEND_ROWS):
        yr = ly1 - 0.36 - r * 0.55
        prev = None
        for i, (w, sym, text) in enumerate(row):
            c = f"lg{r}s{i}"
            at = f"({BOX_X0 + 0.35},{yr:.3f})" if prev is None else f"([xshift={ROW_GAP}cm]{prev}.east)"
            out.append(rf"\coordinate ({c}) at {at};")
            if sym:
                out.append(rf"\begin{{scope}}[shift={{({c})}}] {sym} \end{{scope}}")
            style = ", text=black!60, font=\\sffamily\\scriptsize\\itshape" if not sym else ""
            out.append(rf"\node[anchor=west, inner sep=0pt{style}] (lg{r}t{i}) at ([xshift={w + 0.15}cm]{c}) {{{text}}};")
            prev = f"lg{r}t{i}"
    out.append(r"\end{scope}")

    tm = el["TM"]
    threats = {t.id: t for t in tm._get_state().threats}
    found = sorted({f.threat_id for f in tm.findings}, key=lambda s: int(s.lstrip("AV")))
    where = defaultdict(list)
    key_of = {id(v): k for k, v in el.items()}
    for f in tm.findings:
        k = key_of[id(f.element)]
        where[f.threat_id].append(k if not k.startswith("_") else "Gateway $\\rightarrow$ P1")
    order = lambda s: (len(s), s)  # noqa: E731
    col1 = [rf"\textcolor{{orange!72!black}}{{\textbf{{{a}}}}}~ {t}" for a, (_k, t) in model.ASSETS.items()]
    col1 = [s.replace("SecAgg+", "SecAgg$^{+}$") for s in col1]
    col2 = [rf"\textcolor{{green!45!black}}{{\textbf{{{c}}}}}~ {t.replace('SecAgg+', 'SecAgg$^{+}$')}  \\\hspace*{{2.1em}}(on {', '.join(ks)})"
            for c, (ks, t) in model.CONTROLS.items()]
    col2 += [rf"\textcolor{{{AVC}}}{{\textbf{{{tid}}}}}~ {threats[tid].short}\\\hspace*{{2.1em}}(on {', '.join(sorted(set(where[tid]), key=order))})"
             for tid in found]
    flows = [("DF1", "P1 $\\rightarrow$ P2"), ("DF2", "P3 $\\rightarrow$ P1"), ("DF3", "P1 $\\rightarrow$ P2"),
             ("DF4", "P3 $\\rightarrow$ P1"), ("DF5", "P1 $\\rightarrow$ P2"), ("DF6", "P2 $\\rightarrow$ Global Noisy Count Table"),
             ("DF7", "P3 $\\rightarrow$ Synthetic Data"), ("DF8", "P4 $\\rightarrow$ IDS Operator: Result")]
    col3 = [rf"\textbf{{{k}}}~ {t}" for k, t in flows]
    for k, _t in flows:
        if k not in el:
            raise SystemExit(f"{k} is in the key but not in the model")

    n = max(len(col1), sum(s.count(r"\\") + 1 for s in col2), len(col3))
    ky1 = ly0 - 0.3 - BOX_HEAD
    ky0 = ky1 - 0.3 - KEY_STEP * n
    w = (BOX_X1 - BOX_X0 - 0.5) / 3
    cols = (("Assets (A)", "orange!72!black", col1), ("Control (C) and attack vectors (AV)", AVC, col2),
            ("Data flows (DF)", "black!62", col3))
    for i, (title, colour, lines) in enumerate(cols):
        x0 = BOX_X0 + i * (w + 0.25)
        out += framed(x0, ky0, x0 + w, ky1, colour, title)
        yy = ky1 - 0.18
        for text in lines:
            out.append(rf"\node[anchor=north west, align=left, inner sep=0pt, font=\sffamily\scriptsize] at ({x0 + 0.3},{yy:.3f}) {{{text}}};")
            yy -= KEY_STEP * (text.count(r"\\") + 1)
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Checks and report
# ----------------------------------------------------------------------------------------------------------------------------
def crossings(el):
    priv = el["B_priv"]
    rows = []
    for key, f in el.items():
        if key.startswith(("DF", "_")) and hasattr(f, "source"):
            a, b = model.within(f.source, priv), model.within(f.sink, priv)
            if a != b:
                rows.append((key, f, "out" if a else "in"))
    return rows


def check(el) -> list[str]:
    errors = [f"{key} leaves the privacy boundary without DP noise" for key, f, d in crossings(el) if d == "out" and not f.dp]
    drawn = {*UPLINKS, *DOWNLINKS, "_gw", "DF6", "_tab", "DF7", "_syn", "DF8"}
    for key, f in el.items():
        if key.startswith(("DF", "_")) and key not in drawn:
            errors.append(f"{key} is in the model but not in the layout")
    errors += [f"{key} is in the layout but not in the model" for key in (*NODES, *drawn) if key not in el]
    for a, (k, _t) in model.ASSETS.items():
        if k not in el:
            errors.append(f"asset {a} marks {k}, which is not in the model")
    return errors


def report(el) -> str:
    tm = el["TM"]
    by_threat = defaultdict(list)
    for f in tm.findings:
        by_threat[f.threat_id].append(f)
    threats = {t.id: t for t in tm._get_state().threats}
    key_of = {id(v): k for k, v in el.items()}
    name = lambda k: "Gateway -> P1" if k == "_gw" else k  # noqa: E731
    out = ["# FedDP-Marginal threat model (pytm)", "",
           "Generated by `to_tikz.py` from `feddp_marginal_tm.py` and `threats_feddp.json`; do not edit by hand.", "",
           tm.description, "", "## Assumptions", ""]
    out += [f"- **{a.name}.** {a.description}" for a in tm.assumptions]
    out += ["", "## Findings", "", "| ID | Threat | Severity | Where |", "|---|---|---|---|"]
    for tid in sorted(by_threat, key=lambda s: int(s.lstrip("AV"))):
        where = ", ".join(sorted({name(key_of[id(f.element)]) for f in by_threat[tid]}))
        out.append(f"| {tid} | {threats[tid].description} | {threats[tid].severity} | {where} |")
    out += ["", "## Assets and control", "", "| Code | What | On |", "|---|---|---|"]
    out += [f"| {a} | {t} | {k} |" for a, (k, t) in model.ASSETS.items()]
    out += [f"| {c} | {t} | {', '.join(ks)} |" for c, (ks, t) in model.CONTROLS.items()]
    out += ["", "## Privacy-boundary crossings", "", "| Flow | From | To | Direction | DP noise |", "|---|---|---|---|---|"]
    for key, f, d in crossings(el):
        out.append(f"| {name(key)} | {f.source.name} | {f.sink.name} | {d} | {'yes' if f.dp else 'no'} |")
    out += ["", "## Threat details", ""]
    for tid in sorted(threats, key=lambda s: int(s.lstrip("AV"))):
        t = threats[tid]
        out += [f"### {tid}: {t.description}", "", t.details, "",
                f"- Severity: {t.severity}; likelihood: {t.likelihood}", f"- Mitigations: {t.mitigations}", ""]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="write only the TikZ picture to this file")
    args = ap.parse_args()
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
        print(f"{len(tm.findings)} findings; figure written to {args.out}")
        return 0
    (HERE / "feddp_marginal_dfd.tex").write_text(code, encoding="utf-8")
    bundle = {"title": tm.name, "generated_by": "Model/threat_model/to_tikz.py (pytm model feddp_marginal_tm.py)",
              "latex_preamble": [r"\usepackage{tikz}", rf"\usetikzlibrary{{{LIBRARIES}}}"],
              "latex_use": r"\resizebox{\linewidth}{!}{\input{feddp_marginal_dfd.tex}}",
              "findings": len(tm.findings), "tikz": code}
    (HERE / "feddp_marginal_dfd.json").write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (HERE / "feddp_marginal_findings.md").write_text(report(el), encoding="utf-8")
    (HERE / "feddp_marginal_dfd.dot").write_text(tm.dfd(), encoding="utf-8")
    print(f"{len(tm.findings)} findings from {len(tm._get_state().threats)} threats; "
          f"{len(crossings(el))} privacy-boundary crossings; files written to {HERE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
