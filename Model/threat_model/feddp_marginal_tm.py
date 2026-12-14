#!/usr/bin/env python3
"""Threat model of FedDP-Marginal (OWASP pytm), following the author's draw.io diagram `Threat_model_final.drawio`.

Every element, flow, label and tag of the drawing is kept; the drawing's rectangles are mapped to the DFD shape of their role
(process = circle, data store = two parallel lines, external entity = rectangle, threat actor = drawn apart from the DFD).

Elements of the drawing:
- Trust boundary of the gateway side ("5x Gateway"): the data store Data (A01), the external entity Gateway and, inside the privacy
  boundary, the process P1 (Local Statistics, Noise Addition & Masking). The flow Gateway -> P1 carries the attack vector AV1
  (skip noise).
- Uplink, gateway -> server: DF1 one-way tables (A02), DF3 pair tables (A03), DF5 tree tables (A04); each protected by the control
  C01 (noise share + SecAgg+ mask) and observed by the honest-but-curious server (AV2).
- Downlink, server -> gateway: DF2 noise scale and coarse-bin maps (post-processing of R1), DF4 noise scale, maps and tree T*
  (post-processing of R1, R2).
- Trust boundary of the server: P2 Secure Aggregation (SecAgg+), the data store Global Noisy Count Table (A05, reached by DF6),
  P3 Post Processing, Generator, and the threat actor "Honest-but-curious server".
- After the server: DF7 to the data store Synthetic Data (A06), the process IDS training and evaluation, and DF8 (Result) to the
  external entity IDS Operator.
- The eavesdropper (AV3) observes the uplink and the downlink.

The processes are numbered P1-P4 along the path of the data (the drawing had P1, P3, P4, P4), and the drawing's second "DF7"
(Result) is DF8, so that every code is unique. Flows that the drawing leaves without a code keep none (`key` starting with an underscore).

The threats are those of `threats_feddp.json`; a threat applies to an element when its `condition` holds on the flags set below,
so the AV tags follow from the model, not from hand-placed labels. The assets (A) and the control (C) are the author's codes, kept
in ASSETS and CONTROLS below.

Run with a Python that has pytm (kept out of the study's environment):

    python to_tikz.py            # the TikZ figure, the preview and the findings report of this folder
"""
from __future__ import annotations

from pathlib import Path

from pytm import TM, Assumption, Boundary, Dataflow, Datastore, ExternalEntity, Process

HERE = Path(__file__).resolve().parent

# Flags read by the conditions of threats_feddp.json. Every element gets all of them (False by default).
FLAGS = ("serverSide", "holdsRaw", "noiseInput", "perClientVector", "federationChannel", "uplink", "downlink", "dp")

# Assets (A) and controls (C) of the drawing: code -> (element or flow key, text).
ASSETS = {
    "A01": ("D_data", "Data"),
    "A02": ("DF1", "one-way tables (fine bins, per class)"),
    "A03": ("DF3", "pair tables (coarse bins)"),
    "A04": ("DF5", "tree tables (root; parent, child; class)"),
    "A05": ("D_tab", "Global Noisy Count Table"),
    "A06": ("D_syn", "Synthetic Data"),
}
CONTROLS = {
    "C01": (("DF1", "DF3", "DF5"), "noise share + SecAgg+ mask"),
}


def _flags(**on):
    unknown = set(on) - set(FLAGS)
    if unknown:
        raise ValueError(f"unknown flags {sorted(unknown)}")
    return {f: bool(on.get(f, False)) for f in FLAGS}


def build() -> dict:
    """Builds the model; returns the TM and every element by its short key (P1, D_data, DF1, B_gw ...)."""
    tm = TM("FedDP-Marginal threat model",
            description="Five gateways (5x Gateway) send noisy, masked count tables in three uplinks (one-way, pair and tree tables) "
                        "through SecAgg+ to an honest-but-curious server, which sums them into the global noisy count table, "
                        "post-processes them, sends the round configuration back on two downlinks and generates synthetic data "
                        "for the training and evaluation of an IDS.",
            threatsFile=str(HERE / "threats_feddp.json"))
    tm.isOrdered = False
    tm.assumptions = [
        Assumption("Honest-but-curious server", description="The server follows the protocol and may look at everything it receives."),
        Assumption("Gateways trusted with their own traffic", description="Each gateway holds its raw traffic; it is not trusted with "
                   "the traffic of the others."),
        Assumption("Privacy boundary", description="Raw records and exact counts exist only inside the privacy boundary (P1). "
                   "Every uplink that leaves it carries the gateway's noise share and the SecAgg+ mask (C01)."),
        Assumption("Out of scope: malicious parties", description="Malicious server or gateways (protocol deviation, poisoning) are not "
                   "tested."),
        Assumption("Out of scope: collusion above the threshold", description="Collusion beyond the SecAgg+ reconstruction threshold is "
                   "not tested."),
        Assumption("Out of scope: availability", description="Network latency, failures and denial of service are not tested."),
    ]
    el: dict = {"TM": tm}

    el["B_gw"] = Boundary("TB1 5x Gateway", kind="trust")
    el["B_priv"] = Boundary("PB Privacy Boundary", kind="privacy", inBoundary=el["B_gw"])
    el["B_srv"] = Boundary("TB2 Server", kind="trust")

    # Gateway side
    el["D_data"] = Datastore("Data", inBoundary=el["B_gw"], **_flags(holdsRaw=True))
    el["E_gw"] = ExternalEntity("Gateway", inBoundary=el["B_gw"], **_flags(holdsRaw=True))
    el["P1"] = Process("P1 Local Statistics, Noise Addition & Masking", inBoundary=el["B_priv"], **_flags())
    # Server side
    el["P2"] = Process("P2 Secure Aggregation (SecAgg+)", inBoundary=el["B_srv"], **_flags(serverSide=True))
    el["D_tab"] = Datastore("Global Noisy Count Table", inBoundary=el["B_srv"], **_flags(serverSide=True, dp=True))
    el["P3"] = Process("P3 Post Processing, Generator", inBoundary=el["B_srv"], **_flags(serverSide=True))
    # Use of the output
    el["D_syn"] = Datastore("Synthetic Data", **_flags(dp=True))
    el["P4"] = Process("P4 IDS training and evaluation", **_flags())
    el["E_op"] = ExternalEntity("IDS Operator", **_flags())

    def flow(key, src, dst, name, **kw):
        el[key] = Dataflow(el[src], el[dst], name, key=key, **_flags(**kw))

    up = dict(perClientVector=True, federationChannel=True, uplink=True, dp=True)
    down = dict(federationChannel=True, downlink=True, dp=True)
    flow("_gw", "E_gw", "P1", "Gateway traffic", noiseInput=True)
    flow("DF1", "P1", "P2", "DF1 one-way tables (fine bins, per class)", **up)
    flow("DF2", "P3", "P1", "DF2 noise scale, coarse-bin maps (post-processing of R1)", **down)
    flow("DF3", "P1", "P2", "DF3 pair tables (coarse bins)", **up)
    flow("DF4", "P3", "P1", "DF4 noise scale, maps, tree T* (post-processing of R1, R2)", **down)
    flow("DF5", "P1", "P2", "DF5 tree tables (root; parent, child; class)", **up)
    flow("DF6", "P2", "D_tab", "DF6 noisy sum", serverSide=True, dp=True)
    flow("_tab", "D_tab", "P3", "noisy tables", serverSide=True, dp=True)
    flow("DF7", "P3", "D_syn", "DF7 synthetic data", dp=True)
    flow("_syn", "D_syn", "P4", "synthetic data", dp=True)
    flow("DF8", "P4", "E_op", "DF8 Result")
    return el


def within(element, boundary) -> bool:
    """True if `element` lies in `boundary`, directly or through nested boundaries."""
    b = element.inBoundary
    while b is not None:
        if b is boundary:
            return True
        b = b.inBoundary
    return False


if __name__ == "__main__":
    build()["TM"].process()
