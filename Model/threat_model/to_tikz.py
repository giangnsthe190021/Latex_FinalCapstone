#!/usr/bin/env python3
"""Builds the pytm model of `feddp_marginal_tm.py`, resolves its threats, checks the boundaries and writes:

- `feddp_marginal_dfd.tex`  the DFD as a TikZ picture (portrait, about 20 cm wide), every AV tag taken from the pytm findings;
- `feddp_marginal_dfd.json`  the same picture bundled with its LaTeX preamble;
- `feddp_marginal_findings.md`  the findings, the asset groups, the control, the entry points, the threats out of scope, the
  boundary crossings and the assumptions;
- `feddp_marginal_dfd.dot`  pytm's own Graphviz DFD.

The picture redraws the author's draw.io diagram (`Threat_model_final.drawio`) with the usual DFD shapes: a process is a circle, a
data store two parallel lines, an external entity a rectangle. The three trust boundaries (TB1 gateway, TB2 aggregation server,
TB3 data user) are red dashed frames, the privacy boundary (the DP perimeter inside the gateway) a violet frame, and the untrusted
network between them a grey dotted zone. An entry point (EP) is a teal bar on the trust boundary where flows enter it. What a flow
carries is written on the flow. The codes are small tags set on the edge of what they mark: A (asset, amber), C (control, green),
AV (attack vector, red), O (out of scope, grey dashed). The two threat actors (the honest-but-curious server and the eavesdropper)
are drawn apart from the DFD (the eavesdropper as a hooded figure), each named in a red rounded box, with dashed red arrows to what
they observe. A legend and a key sit under the picture.

The layout lives here; the semantics (elements, flows, flags, threats, assets, controls, entry points) live in the model. Checks:
every flow that leaves the privacy boundary must carry DP noise; every flow that enters a trust boundary must pass through an entry
point of that boundary; every finding must be drawn. Otherwise the script stops, because the figure would hide a leak or a threat.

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
EPC = "teal!60!black"
INK = "black!72"
SHADOW = "drop shadow={opacity=.18, shadow xshift=.5pt, shadow yshift=-.7pt}"

# ----------------------------------------------------------------------------------------------------------------------------
# Layout (cm)
# ----------------------------------------------------------------------------------------------------------------------------
TB = {  # trust boundaries: key -> (x0, y0, x1, y1, label)
    "B_gw": (0.0, 1.0, 5.0, 12.0, r"TB1: Gateway ($\times$5)"),
    "B_srv": (14.0, 1.0, 19.8, 12.0, r"TB2: Aggregation server"),
    "B_user": (14.0, -4.05, 19.8, 0.45, r"TB3: Data user"),
}
NET = (5.15, -2.95, 13.85, 12.0, r"Untrusted network (federation channel)")
# Elements: key -> (kind, (x, y), size in mm, text). kind: process, store, entity (external).
NODES = {
    "E_iot": ("entity", (3.0, 12.95), 30, r"IoT devices,\\MQTT broker"),
    "D_data": ("store", (3.0, 10.3), 18, r"Data"),
    "P1": ("process", (3.0, 6.0), 27.5, r"\textbf{P1} Local\\Statistics,\\Noise Addition\\\& Masking"),
    "P2": ("process", (17.4, 7.4), 26, r"\textbf{P2} Secure\\Aggregation\\(SecAgg$^{+}$)"),
    "D_tab": ("store", (17.4, 4.95), 25, r"Global Noisy\\Count Table"),
    "P3": ("process", (17.4, 2.7), 26, r"\textbf{P3} Round\\Setup, Post\\Processing,\\Generator"),
    "D_syn": ("store", (17.9, -0.7), 24, r"Synthetic Data"),
    "P4": ("process", (17.9, -2.8), 21, r"\textbf{P4} IDS\\training and\\evaluation"),
    "E_op": ("entity", (14.85, -2.8), 12, r"IDS\\Operator"),
}
# Where the A tag of a data store sits: anchor of the store. Assets held by a process: (angle on the circle, anchor of the tag).
STORE_TAG = {"D_data": "north east", "D_tab": "south west", "D_syn": "south west"}
PROCESS_TAG = {"P1": [(160, "east"), (200, "east")]}
AV_ON_PROCESS = {"P1": (235, "north east")}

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
# Downlinks: flow -> (lane y, angle at P3, direction out of P3, angle at P1, text)
DOWNLINKS = {
    "DF0": (3.55, 140, 180, -20, r"release stage, noise scale\\\textit{public parameters, before R1}"),
    "DF2": (2.45, 191, 180, -45, r"noise scale, coarse-bin maps\\\textit{post-processing of R1}"),
    "DF4": (1.35, 232, 205, -70, r"noise scale, maps, tree $T^{\star}$\\\textit{post-processing of R1, R2}"),
}
BRACKET_X = 12.72
BRACKETS = {"Uplink": (5.2, 9.62, "above"), "Downlink": (1.05, 3.9, "below")}
# DF7, from P3 down into TB3: x of the flow, y of its DF pill and of its AV tag (both to the left of the flow).
DF7_X, DF7_PILL_Y, DF7_AV_Y = 17.4, 0.75, 0.0
# Entry points: code -> (bar from, bar to, anchor of the tag, position of the tag). The bar lies on the frame of the boundary.
EP_LAYOUT = {
    "EP1": ((2.55, 12.0), (3.45, 12.0), "west", (3.55, 12.0)),
    "EP2": ((14.0, 5.6), (14.0, 9.25), "north west", (14.08, 5.5)),
    "EP3": ((5.0, 1.1), (5.0, 3.85), "south west", (5.08, 3.95)),
    "EP4": ((17.1, 0.45), (17.7, 0.45), "west", (17.8, 0.45)),
}
# Threats out of scope: code -> (anchor of the tag, position of the tag; TikZ coordinates, node names allowed).
O_LAYOUT = {
    "O1": ("north east", "([yshift=-1.2mm]tAV1.south east)"),
    "O2": ("west", "([xshift=1.2mm]P3.east)"),
    "O3": ("center", "(9.1,11.3)"),
    "O4": ("center", "(9.9,11.3)"),
}
CURIOUS = (17.3, 10.75)          # honest-but-curious server (threat actor)
SPY = (10.6, -1.95)              # eavesdropper: base of the laptop; its name sits in a threat-actor box, like the server
SPY_TARGETS = ((2.45, .38), (5.2, .55))   # (y on the bracket, position of the AV3 tag on the arrow)

BOX_X0, BOX_X1 = -0.2, 20.0
LEGEND_TOP = -4.45
BOX_HEAD = 0.46

# Short names of the assets for the key (the model holds the full text).
KEY_ASSET = {"A01": "raw traffic", "A02": "one-way tables", "A03": "pair tables", "A04": "tree tables",
             "A05": "global noisy count table", "A06": "synthetic data", "A07": "noise share",
             "A08": "SecAgg$^{+}$ keys and shares"}
BOUNDARY_CODE = {"B_gw": "TB1", "B_srv": "TB2", "B_user": "TB3"}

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
  eptag/.style={{tag, fill=teal!14, draw={EPC}, text=teal!30!black}},
  otag/.style={{tag, fill=gray!10, draw=gray!60, text=gray!40!black, dash pattern=on 1.6pt off 1pt}},
  epbar/.style={{draw={EPC}, line width=3.2pt, line cap=round}},
  trust/.style={{draw={TRUST}, line width=1.4pt, dash pattern=on 6pt off 3pt, rounded corners=4pt}},
  privacy/.style={{draw={PRIV}, line width=1.2pt, dash pattern=on 6pt off 2pt on 1.5pt off 2pt, rounded corners=5pt}},
  netzone/.style={{fill=black!4, draw=black!38, line width=.8pt, dash pattern=on .7pt off 1.8pt, line cap=round,
    rounded corners=4pt}},
  blabel/.style={{font=\sffamily\scriptsize\bfseries, inner sep=2pt}},
  actor/.style={{rectangle, rounded corners=5pt, draw={AVC}, line width=1pt, fill=red!6, align=center,
    font=\sffamily\scriptsize\bfseries, text={AVC}, inner xsep=5pt, inner ysep=4pt, {SHADOW}}},
  threat/.style={{-{{Latex[length=2mm, width=1.7mm]}}, draw={AVC}, line width=.85pt, dash pattern=on 3pt off 2pt}},
  bracket/.style={{draw=black!55, line width=.9pt, double=white, double distance=1.2pt, line cap=butt}},
  bracketlab/.style={{font=\sffamily\scriptsize\bfseries, text=black!65, inner sep=2pt}},"""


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


def assets_of(key: str) -> list[str]:
    return [a for a, (_g, k, _t) in model.ASSETS.items() if k == key]


def control_of(key: str) -> str | None:
    return next((c for c, (ks, _t) in model.CONTROLS.items() if key in ks), None)


def tex(s: str) -> str:
    return s.replace("SecAgg+", "SecAgg$^{+}$").replace("T*", "$T^{\\star}$")


def flows(el):
    return [(k, f) for k, f in el.items() if k.startswith(("DF", "_")) and hasattr(f, "source")]


def tikz(el) -> str:
    L = [PREAMBLE, r"\begin{tikzpicture}[", STYLES, "]"]

    L.append("% --- elements")
    for key, (kind, (x, y), size, text) in NODES.items():
        if kind == "process":
            L.append(rf"\node[process, minimum size={size}mm] ({key}) at ({x},{y}) {{{text}}};")
        elif kind == "store":
            L.append(rf"\node[store, minimum width={size}mm] ({key}) at ({x},{y}) {{{text}}};")
            L.append(rf"\draw[storeline] ({key}.north west) -- ({key}.north east) ({key}.south west) -- ({key}.south east);")
            for a in assets_of(key):
                corner = STORE_TAG[key]
                ys = "-1.4mm" if corner.startswith("north") else "1.4mm"
                xs = "-1.5mm" if corner.endswith("west") else "1.5mm"
                anchor = ("south " if corner.startswith("north") else "north ") + corner.split()[1]
                L.append(rf"\node[atag, anchor={anchor}] (t{a}) at ([xshift={xs}, yshift={ys}]{key}.{corner}) {{{a}}};")
        else:
            L.append(rf"\node[{kind}, minimum width={size}mm] ({key}) at ({x},{y}) {{{text}}};")
    L.append("% --- assets held by a process, and the attack vectors on a process")
    for key, places in PROCESS_TAG.items():
        for a, (angle, anchor) in zip(assets_of(key), places):
            L.append(rf"\node[atag, anchor={anchor}] (t{a}) at ({key}.{angle}) {{{a}}};")
    for key, (angle, anchor) in AV_ON_PROCESS.items():
        for t in threat_ids(el[key].findings):
            L.append(rf"\node[avtag, anchor={anchor}] (t{t}) at ({key}.{angle}) {{{t}}};")

    L.append("% --- untrusted network, trust boundaries and the privacy boundary")
    x0, y0, x1, y1, label = NET
    L.append(r"\begin{scope}[on background layer]")
    L.append(rf"\path[netzone] ({x0},{y0}) rectangle ({x1},{y1});")
    for key, (bx0, by0, bx1, by1, _label) in TB.items():
        L.append(rf"\draw[trust] ({bx0},{by0}) rectangle ({bx1},{by1});")
    fit = "".join(f"({k})" for k in ("D_data", "P1")) + "".join(f"(t{a})" for a in (*assets_of("D_data"), *assets_of("P1")))
    fit += "".join(f"(t{t})" for t in threat_ids(el["P1"].findings))
    L.append(rf"\node[fit={fit}, inner sep=2.4mm, rounded corners=5pt, fill=violet!4, draw=none] (PB) {{}};")
    L.append(r"\draw[privacy] (PB.south west) rectangle (PB.north east);")
    L.append(r"\end{scope}")
    L.append(rf"\node[blabel, text=black!55, anchor=north] at ({(x0 + x1) / 2:.3f},{y1 - 0.06}) {{{label}}};")
    for key, (bx0, by0, bx1, by1, label) in TB.items():
        L.append(rf"\node[blabel, text={TRUST}, anchor=north west] at ({bx0 + 0.08},{by1 - 0.06}) {{{label}}};")
    L.append(rf"\node[blabel, text={PRIV}, font=\sffamily\tiny\bfseries, anchor=north west, align=left] at ([xshift=1pt, yshift=-1pt]PB.north west) {{Privacy boundary\\(DP perimeter)}};")

    L.append("% --- flows inside the boundaries")
    L.append(r"\draw[flow] (E_iot.south) -- (D_data.north);")
    L.append(r"\draw[flow] (D_data.south) -- node[carry, text width=, left=3pt] {raw records} (P1.north);")
    L.append(r"\draw[flow] (P2.south) -- node[dfpill, right=4pt] {DF6} (D_tab.north);")
    L.append(r"\draw[flow] (D_tab.south) -- (P3.north);")
    L.append(rf"\draw[flow] (P3.south) -- ({DF7_X},0 |- D_syn.north);")
    L.append(rf"\node[dfpill, anchor=east] at ({DF7_X - 0.12},{DF7_PILL_Y}) {{DF7}};")
    av7 = threat_ids(el["DF7"].findings)
    if av7:
        L.append(rf"\node[avtag, anchor=east] at ({DF7_X - 0.12},{DF7_AV_Y}) {{{', '.join(av7)}}};")
    L.append(r"\draw[flow] (D_syn.south) -- (P4.north);")
    L.append(r"\draw[flow] (P4.west) -- node[dfpill, above=3pt] {DF8} node[carry, text width=, below=2pt] {Result} (E_op.east);")

    L.append("% --- uplinks (gateway -> server)")
    for key, (y, a, b, text) in UPLINKS.items():
        f = el[key]
        L.append(rf"\draw[flow] (P1.{a}) to[out={a}, in=180] ({LANE_X0},{y}) -- ({LANE_X1},{y}) to[out=0, in={b}] (P2.{b});")
        L.append(rf"\node[dfpill] at ({DF_X_UP},{y}) {{{key}}};")
        L.append(rf"\node[carry] (C{key}) at ({BOX_X},{y}) {{{text}}};")
        for a in assets_of(key):
            L.append(rf"\node[atag, anchor=south west] at ([xshift=-1.5mm, yshift=-1.4mm]C{key}.north west) {{{a}}};")
        L.append(rf"\node[ctrl] (K{key}) at ({CTRL_X},{y}) {{noise share +\\SecAgg$^{{+}}$ mask}};")
        L.append(rf"\node[ctag, anchor=south west] at ([xshift=-1.5mm, yshift=-1.4mm]K{key}.north west) {{{control_of(key)}}};")
        av = [t for t in threat_ids(f.findings) if t != "AV3"]   # AV3 is drawn on the eavesdropper's arrows
        L.append(rf"\node[avtag] (A{key}) at ({AV_X},{y}) {{{', '.join(av)}}};")

    L.append("% --- downlinks (server -> gateway)")
    for key, (y, a, o, b, text) in DOWNLINKS.items():
        L.append(rf"\draw[flow] (P3.{a}) to[out={o}, in=0] ({LANE_X1},{y}) -- ({LANE_X0},{y}) to[out=180, in={b}] (P1.{b});")
        L.append(rf"\node[carry, text width={BOX_W + 0.45}cm] at ({BOX_X},{y}) {{{text}}};")
        L.append(rf"\node[dfpill] at ({DF_X_DOWN},{y}) {{{key}}};")

    L.append("% --- uplink and downlink groups")
    for name, (by0, by1, side) in BRACKETS.items():
        L.append(rf"\draw[bracket] ({BRACKET_X - 0.14},{by0}) -- ({BRACKET_X},{by0}) -- ({BRACKET_X},{by1}) -- ({BRACKET_X - 0.14},{by1});")
        yl = by1 if side == "above" else by0
        L.append(rf"\node[bracketlab, {side}=1pt] at ({BRACKET_X},{yl}) {{{name}}};")

    L.append("% --- entry points on the trust boundaries")
    for ep, ((xa, ya), (xb, yb), anchor, (tx, ty)) in EP_LAYOUT.items():
        L.append(rf"\draw[epbar] ({xa},{ya}) -- ({xb},{yb});")
        L.append(rf"\node[eptag, anchor={anchor}] at ({tx},{ty}) {{{ep}}};")

    L.append("% --- threats out of scope")
    for o, (anchor, at) in O_LAYOUT.items():
        L.append(rf"\node[otag, anchor={anchor}] at {at} {{{o}}};")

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
     (0.8, r"\fill[green!5] (0,-0.17) rectangle (0.8,0.17); \draw[storeline] (0,0.17) -- (0.8,0.17) (0,-0.17) -- (0.8,-0.17);",
      "data store"),
     (0.8, r"\draw[flow] (0,0) -- (0.8,0);", "data flow"),
     (0.62, r"\node[dfpill, anchor=west] at (0,0) {DF};", "data-flow code"),
     (0.8, r"\node[carry, text width=6mm, minimum height=3.6mm, inner sep=0pt] at (0.4,0) {};", "what the flow carries")],
    [(0.8, r"\draw[trust] (0,0) -- (0.8,0);", "trust boundary (TB)"),
     (0.8, r"\draw[privacy] (0,0) -- (0.8,0);", "privacy boundary"),
     (0.8, r"\path[netzone] (0,-0.17) rectangle (0.8,0.17);", "untrusted network"),
     (0.85, r"\draw[epbar] (0.08,-0.17) -- (0.08,0.17); \node[eptag, anchor=west] at (0.22,0) {EP};", "entry point on a trust boundary"),
     (0.5, r"\draw[bracket] (0.36,-0.17) -- (0.5,-0.17) -- (0.5,0.17) -- (0.36,0.17);", "group of flows")],
    [(0.8, r"\node[actor, minimum width=8mm, minimum height=3.6mm, inner sep=0pt] at (0.4,0) {};", "threat actor"),
     (0.8, r"\draw[threat] (0,0) -- (0.8,0);", "what a threat actor observes"),
     (0.62, r"\node[atag, anchor=west] at (0,0) {A};", "asset"),
     (0.62, r"\node[ctag, anchor=west] at (0,0) {C};", "control (protection)"),
     (0.7, r"\node[avtag, anchor=west] at (0,0) {AV};", "attack vector"),
     (0.5, r"\node[otag, anchor=west] at (0,0) {O};", "out of scope (not analysed)")],
]
ROW_GAP = 0.6
KEY_STEP = 0.37


def where_text(keys: list[str]) -> str:
    """'DF0, DF1, ..., DF5' -> 'DF0--DF5' when the codes run without a gap; otherwise the codes joined by commas."""
    nums = [int(k[2:]) for k in keys if re.fullmatch(r"DF\d+", k)]
    if len(nums) == len(keys) and len(nums) >= 3 and nums == list(range(nums[0], nums[0] + len(nums))):
        return f"DF{nums[0]}--DF{nums[-1]}"
    return ", ".join(keys)


def finding_places(el) -> dict[str, list[str]]:
    key_of = {id(v): k for k, v in el.items()}
    where = defaultdict(set)
    for f in el["TM"].findings:
        where[f.threat_id].add(key_of[id(f.element)])
    return {t: sorted(ks, key=lambda s: (len(s), s)) for t, ks in where.items()}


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
            out.append(rf"\begin{{scope}}[shift={{({c})}}] {sym} \end{{scope}}")
            out.append(rf"\node[anchor=west, inner sep=0pt] (lg{r}t{i}) at ([xshift={w + 0.15}cm]{c}) {{{text}}};")
            prev = f"lg{r}t{i}"
    out.append(r"\end{scope}")

    tm = el["TM"]
    threats = {t.id: t for t in tm._get_state().threats}
    where = finding_places(el)
    orange, green, teal, grey = "orange!72!black", "green!45!black", "teal!45!black", "black!55"
    code = lambda colour, c: rf"\textcolor{{{colour}}}{{\textbf{{{c}}}}}~"  # noqa: E731

    col1 = []
    for g, (name, cls) in model.ASSET_GROUPS.items():
        members = [a for a, (gg, _k, _t) in model.ASSETS.items() if gg == g]
        col1.append(rf"\textbf{{{name}}} \textcolor{{{grey}}}{{({cls})}}\\\hspace*{{0.6em}}"
                    + ", ".join(code(orange, a) + KEY_ASSET[a] for a in members))
    col2 = [code(green, c) + rf"{tex(t)} ({', '.join(ks)})" for c, (ks, t) in model.CONTROLS.items()]
    for tid in sorted(where, key=lambda s: int(s.lstrip("AV"))):
        t = threats[tid]
        col2.append(code(AVC, tid) + rf"{tex(t.short)}\\\hspace*{{2.1em}}(on {where_text(where[tid])}; STRIDE: {t.stride})")
    col3 = [code(teal, ep) + rf"{t} ({BOUNDARY_CODE[b]})" for ep, (b, _ks, t) in model.ENTRY_POINTS.items()]
    col3.append(rf"\textcolor{{{grey}}}{{\textit{{Out of scope, not analysed:}}}}")
    col3 += [code(grey, o) + t for o, (_w, _s, t) in model.OUT_OF_SCOPE.items()]

    lines = lambda col: sum(s.count(r"\\") + 1 for s in col)  # noqa: E731
    n = max(lines(col1), lines(col2), lines(col3))
    ky1 = ly0 - 0.3 - BOX_HEAD
    ky0 = ky1 - 0.3 - KEY_STEP * n
    w = (BOX_X1 - BOX_X0 - 0.5) / 3
    cols = (("Assets (A), by group", orange, col1), ("Control (C) and attack vectors (AV)", AVC, col2),
            ("Entry points (EP) and threats out of scope (O)", EPC, col3))
    for i, (title, colour, entries) in enumerate(cols):
        x0 = BOX_X0 + i * (w + 0.25)
        out += framed(x0, ky0, x0 + w, ky1, colour, title)
        yy = ky1 - 0.18
        for text in entries:
            out.append(rf"\node[anchor=north west, align=left, inner sep=0pt, font=\sffamily\scriptsize] at ({x0 + 0.3},{yy:.3f}) {{{text}}};")
            yy -= KEY_STEP * (text.count(r"\\") + 1)
    return out


# ----------------------------------------------------------------------------------------------------------------------------
# Checks and report
# ----------------------------------------------------------------------------------------------------------------------------
def crossings(el):
    """Flows that cross the privacy boundary: (key, flow, 'out' or 'in')."""
    priv = el["B_priv"]
    rows = []
    for key, f in flows(el):
        a, b = model.within(f.source, priv), model.within(f.sink, priv)
        if a != b:
            rows.append((key, f, "out" if a else "in"))
    return rows


def tb_crossings(el):
    """Flows that cross a trust boundary: (key, flow, boundary of the source, boundary of the sink); None = outside every one."""
    rows = []
    for key, f in flows(el):
        a, b = model.trust_boundary(f.source, el), model.trust_boundary(f.sink, el)
        if a != b:
            rows.append((key, f, a, b))
    return rows


def entry_point_of(key: str) -> str | None:
    return next((ep for ep, (_b, ks, _t) in model.ENTRY_POINTS.items() if key in ks), None)


def check(el) -> list[str]:
    errors = [f"{key} leaves the privacy boundary without DP noise" for key, f, d in crossings(el) if d == "out" and not f.dp]
    drawn = {*UPLINKS, *DOWNLINKS, "_cap", "_rec", "DF6", "_tab", "DF7", "_syn", "DF8"}
    for key, _f in flows(el):
        if key not in drawn:
            errors.append(f"{key} is in the model but not in the layout")
    errors += [f"{key} is in the layout but not in the model" for key in (*NODES, *drawn) if key not in el]
    for a, (g, k, _t) in model.ASSETS.items():
        if k not in el:
            errors.append(f"asset {a} marks {k}, which is not in the model")
        if g not in model.ASSET_GROUPS:
            errors.append(f"asset {a} is in the unknown group {g}")
        if a not in KEY_ASSET:
            errors.append(f"asset {a} has no short name in the key")
        if k not in (*STORE_TAG, *PROCESS_TAG, *UPLINKS):
            errors.append(f"asset {a} marks {k}, which has no place for an A tag")
    for key, places in PROCESS_TAG.items():
        if len(assets_of(key)) > len(places):
            errors.append(f"{key} holds more assets than the layout has places for")
    # Entry points: every flow that enters a trust boundary passes through an entry point of that boundary, and back.
    for key, f, a, b in tb_crossings(el):
        ep = entry_point_of(key)
        if b is not None and (ep is None or model.ENTRY_POINTS[ep][0] != b):
            errors.append(f"{key} enters {b} through no entry point of {b}")
    for ep, (b, ks, _t) in model.ENTRY_POINTS.items():
        if ep not in EP_LAYOUT:
            errors.append(f"{ep} has no place in the layout")
        for k in ks:
            if k not in el:
                errors.append(f"{ep} lists {k}, which is not in the model")
            elif model.trust_boundary(el[k].sink, el) != b or model.trust_boundary(el[k].source, el) == b:
                errors.append(f"{ep} lists {k}, which does not enter {b}")
    for o, (w, _s, _t) in model.OUT_OF_SCOPE.items():
        if w != "NET" and w not in el:
            errors.append(f"{o} is drawn on {w}, which is not in the model")
        if o not in O_LAYOUT:
            errors.append(f"{o} has no place in the layout")
    # Every finding is drawn: on P1 (tag), on an uplink or a downlink (tag or eavesdropper), on DF7 (tag).
    places = {*AV_ON_PROCESS, *UPLINKS, *DOWNLINKS, "DF7"}
    for tid, ks in finding_places(el).items():
        errors += [f"finding {tid} on {k} is not drawn" for k in ks if k not in places]
    return errors


def report(el) -> str:
    tm = el["TM"]
    threats = {t.id: t for t in tm._get_state().threats}
    where = finding_places(el)
    name = lambda k: {"_cap": "IoT devices -> Data", "_rec": "Data -> P1"}.get(k, k)  # noqa: E731
    bname = lambda b: f"{BOUNDARY_CODE[b]} {el[b].name.split(' ', 1)[1]}" if b else "outside"  # noqa: E731
    order = lambda s: int(s.lstrip("AV"))  # noqa: E731
    out = ["# FedDP-Marginal threat model (pytm)", "",
           "Generated by `to_tikz.py` from `feddp_marginal_tm.py` and `threats_feddp.json`; do not edit by hand.", "",
           tm.description, "", "## Assumptions", ""]
    out += [f"- **{a.name}.** {a.description}" for a in tm.assumptions]
    out += ["", "## Findings", "", "| ID | Threat | STRIDE | Severity | Likelihood | Where |", "|---|---|---|---|---|---|"]
    for tid in sorted(where, key=order):
        t = threats[tid]
        out.append(f"| {tid} | {t.description} | {t.stride} | {t.severity} | {t.likelihood} | {', '.join(map(name, where[tid]))} |")
    out += ["", "## Assets by group, and the control", "", "| Code | Group | Class | What | On |", "|---|---|---|---|---|"]
    for a, (g, k, t) in model.ASSETS.items():
        gname, cls = model.ASSET_GROUPS[g]
        out.append(f"| {a} | {gname} | {cls} | {t} | {k} |")
    out += [f"| {c} | control | | {t} | {', '.join(ks)} |" for c, (ks, t) in model.CONTROLS.items()]
    out += ["", "## Entry points", "", "| Code | Trust boundary | What | Flows that enter through it |", "|---|---|---|---|"]
    out += [f"| {ep} | {bname(b)} | {t} | {', '.join(map(name, ks))} |" for ep, (b, ks, t) in model.ENTRY_POINTS.items()]
    out += ["", "## Threats out of scope", "", "| Code | Where | STRIDE | What |", "|---|---|---|---|"]
    for o, (w, s, t) in model.OUT_OF_SCOPE.items():
        plain = t.replace("$T_{\\text{recon}}$", "T_recon")
        out.append(f"| {o} | {'untrusted network' if w == 'NET' else w} | {s} | {plain} |")
    out += ["", "## Trust-boundary crossings", "", "| Flow | From | To | Entry point |", "|---|---|---|---|"]
    for key, f, a, b in tb_crossings(el):
        out.append(f"| {name(key)} | {f.source.name} ({bname(a)}) | {f.sink.name} ({bname(b)}) | {entry_point_of(key) or '-'} |")
    out += ["", "## Privacy-boundary crossings", "", "Every flow out of the privacy boundary must carry DP noise.", "",
            "| Flow | From | To | Direction | DP noise |", "|---|---|---|---|---|"]
    for key, f, d in crossings(el):
        out.append(f"| {name(key)} | {f.source.name} | {f.sink.name} | {d} | {('yes' if f.dp else 'no') if d == 'out' else '-'} |")
    out += ["", "## Threat details", ""]
    for tid in sorted(threats, key=order):
        t = threats[tid]
        out += [f"### {tid}: {t.description}", "", t.details, "",
                f"- STRIDE: {t.stride}; severity: {t.severity}; likelihood: {t.likelihood}", f"- Mitigations: {t.mitigations}", ""]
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
          f"{len(tb_crossings(el))} trust-boundary crossings, {len(crossings(el))} privacy-boundary crossings; files written to {HERE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
