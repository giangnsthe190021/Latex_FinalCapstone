#!/usr/bin/env python3
"""Threat model of FedDP-Marginal (OWASP pytm), after the author's draw.io diagram `Threat_model_final.drawio`.

The drawing is kept and completed with what a threat model of the architecture needs: where the traffic comes from, the entry point
of every trust boundary, the assets grouped by class, the zone of the data user, the round configuration sent before R1, the threat
to the released output, and the threats left out of scope. A process is a circle, a data store two parallel lines, an external
entity a rectangle; the threat actors are drawn apart from the DFD.

Elements:
- Monitored IoT network (outside every trust boundary): the external entity "IoT devices, MQTT broker". The gateway captures its
  packets through the entry point EP1 into the data store Data (A01).
- Trust boundary TB1, one gateway (drawn once for the five): Data (A01) and P1 (Local Statistics, Noise Addition & Masking), both
  inside the privacy boundary, the DP perimeter: raw records and exact counts exist only there. P1 holds the protocol secrets, the
  gateway's noise share with its randomness (A07) and its SecAgg+ keys and secret shares (A08). AV1: a gateway skips its noise share.
- Untrusted network, the federation channel between TB1 and TB2. Downlink, received by the gateway at EP3: DF0 release stage and
  noise scale, public parameters (before R1), DF2 noise scale and coarse-bin maps (before R2), DF4 noise scale, maps and tree T* (before R3). Uplink, received by the server
  at EP2: DF1 one-way tables (A02), DF3 pair tables (A03), DF5 tree tables (A04), each protected by the control C01 (noise share +
  SecAgg+ mask). AV2: the honest-but-curious server reads an uplink. AV3: an eavesdropper on every message of the channel.
- Trust boundary TB2, the honest-but-curious server: P2 Secure Aggregation (SecAgg+), DF6 to the Global Noisy Count Table (A05), P3
  Round Setup, Post Processing, Generator.
- Trust boundary TB3, the data user: DF7 brings the synthetic data (A06) in through EP4; P4 trains and evaluates the IDS; DF8 gives
  the result to the IDS operator. AV4: a reader of the release tries membership inference or reconstruction.

The AV tags follow from the threats of `threats_feddp.json`: a threat applies to an element when its `condition` holds on the flags
set below, so no AV tag is placed by hand. The asset groups and assets (A), the control (C), the entry points (EP) and the threats
left out of scope (O) are the codes of the dictionaries below; `to_tikz.py` checks that every flow entering a trust boundary passes
through a listed entry point.

Run with a Python that has pytm (kept out of the study's environment):

    python to_tikz.py            # the TikZ figure, the preview and the findings report of this folder
"""
from __future__ import annotations

from pathlib import Path

from pytm import TM, Assumption, Boundary, Dataflow, Datastore, ExternalEntity, Process

HERE = Path(__file__).resolve().parent

# Flags read by the conditions of threats_feddp.json. Every element gets all of them (False by default).
FLAGS = ("serverSide", "holdsRaw", "addsNoise", "perClientVector", "federationChannel", "uplink", "downlink", "dp", "release")

# Asset groups: code -> (name, class). Assets: code -> (group, element or flow key, text).
ASSET_GROUPS = {
    "G1": ("Raw data", "sensitive"),
    "G2": ("Gateway contributions", "sensitive, one noise share each"),
    "G3": ("DP outputs", "released under DP"),
    "G4": ("Protocol secrets", "secret"),
}
ASSETS = {
    "A01": ("G1", "D_data", "raw traffic of the gateway"),
    "A02": ("G2", "DF1", "one-way tables (fine bins, per class)"),
    "A03": ("G2", "DF3", "pair tables (coarse bins)"),
    "A04": ("G2", "DF5", "tree tables (root; parent, child; class)"),
    "A05": ("G3", "D_tab", "global noisy count table"),
    "A06": ("G3", "D_syn", "synthetic data"),
    "A07": ("G4", "P1", "noise share and its randomness"),
    "A08": ("G4", "P1", "SecAgg+ keys and secret shares"),
}
CONTROLS = {
    "C01": (("DF1", "DF3", "DF5"), "noise share + SecAgg+ mask"),
}
# Entry points: code -> (trust boundary entered, flows that enter through it, text).
ENTRY_POINTS = {
    "EP1": ("B_gw", ("_cap",), "capture interface of the gateway"),
    "EP2": ("B_srv", ("DF1", "DF3", "DF5"), "federation endpoint of the server"),
    "EP3": ("B_gw", ("DF0", "DF2", "DF4"), "federation client of the gateway"),
    "EP4": ("B_user", ("DF7",), "release interface to the data user"),
}
# Threats left out of scope (the "Out of scope" assumptions below): code -> (where it is drawn, STRIDE, text).
# NET is the untrusted network between the trust boundaries.
OUT_OF_SCOPE = {
    "O1": ("P1", "T", "malicious gateway: poisoning, Byzantine behaviour"),
    "O2": ("P3", "T, S", "malicious server: deviation, forged messages"),
    "O3": ("NET", "I", "side channels: timing, message sizes"),
    "O4": ("NET", "D", "availability: dropouts, denial of service"),
}


def _flags(**on):
    unknown = set(on) - set(FLAGS)
    if unknown:
        raise ValueError(f"unknown flags {sorted(unknown)}")
    return {f: bool(on.get(f, False)) for f in FLAGS}


def build() -> dict:
    """Builds the model; returns the TM and every element by its short key (P1, D_data, DF1, B_gw ...)."""
    tm = TM("FedDP-Marginal threat model",
            description="Five gateways capture the packets of their IoT network and send noisy, masked count tables in three uplinks "
                        "(one-way, pair and tree tables) through SecAgg+ to an honest-but-curious server. The server sends the round "
                        "configuration on three downlinks, sums the uplinks into the global noisy count table, post-processes it and "
                        "releases synthetic data to the data user, who trains and evaluates an IDS on them.",
            threatsFile=str(HERE / "threats_feddp.json"))
    tm.isOrdered = False
    tm.assumptions = [
        Assumption("Honest-but-curious server", description="The server follows the protocol and may look at everything it receives."),
        Assumption("Gateways trusted with their own traffic", description="Each gateway holds its raw traffic; it is not trusted with "
                   "the traffic of the others."),
        Assumption("Privacy boundary", description="Raw records and exact counts exist only inside the privacy boundary (Data and P1). "
                   "Every uplink that leaves it carries the gateway's noise share and the SecAgg+ mask (C01)."),
        Assumption("Authenticated links", description="The links between the gateways and the server are authenticated; a deployment "
                   "also encrypts them (TLS), which the simulation does not exercise."),
        Assumption("Collusion", description="If T_recon or more gateways hand their secret shares to the server, it can unmask one "
                   "gateway's vector, which carries only that gateway's noise share; epsilon is reported for every number of honest "
                   "gateways (AV1, AV2)."),
        Assumption("Out of scope (O1): malicious gateways", description="Data or model poisoning and Byzantine behaviour by gateways are "
                   "not analysed."),
        Assumption("Out of scope (O2): malicious server", description="A server that deviates from the protocol (for example sends "
                   "different cut-points to different gateways or excludes honest gateways) or forges messages is not analysed; "
                   "SecAgg+ is used in its semi-honest setting."),
        Assumption("Out of scope (O3): side channels", description="Timing and message sizes on the links are not analysed."),
        Assumption("Out of scope (O4): availability", description="Network latency, dropouts and denial of service are not tested."),
    ]
    el: dict = {"TM": tm}

    el["B_gw"] = Boundary("TB1 Gateway (x5)", kind="trust")
    el["B_priv"] = Boundary("PB Privacy boundary (DP perimeter)", kind="privacy", inBoundary=el["B_gw"])
    el["B_srv"] = Boundary("TB2 Aggregation server", kind="trust")
    el["B_user"] = Boundary("TB3 Data user", kind="trust")

    # Monitored IoT network (outside every trust boundary)
    el["E_iot"] = ExternalEntity("IoT devices, MQTT broker", **_flags())
    # Gateway side
    el["D_data"] = Datastore("Data", inBoundary=el["B_priv"], **_flags(holdsRaw=True))
    el["P1"] = Process("P1 Local Statistics, Noise Addition & Masking", inBoundary=el["B_priv"], **_flags(addsNoise=True))
    # Server side
    el["P2"] = Process("P2 Secure Aggregation (SecAgg+)", inBoundary=el["B_srv"], **_flags(serverSide=True))
    el["D_tab"] = Datastore("Global Noisy Count Table", inBoundary=el["B_srv"], **_flags(serverSide=True, dp=True))
    el["P3"] = Process("P3 Round Setup, Post Processing, Generator", inBoundary=el["B_srv"], **_flags(serverSide=True))
    # Data user
    el["D_syn"] = Datastore("Synthetic Data", inBoundary=el["B_user"], **_flags(dp=True))
    el["P4"] = Process("P4 IDS training and evaluation", inBoundary=el["B_user"], **_flags())
    el["E_op"] = ExternalEntity("IDS Operator", inBoundary=el["B_user"], **_flags())

    def flow(key, src, dst, name, **kw):
        el[key] = Dataflow(el[src], el[dst], name, key=key, **_flags(**kw))

    up = dict(perClientVector=True, federationChannel=True, uplink=True, dp=True)
    down = dict(federationChannel=True, downlink=True)
    flow("_cap", "E_iot", "D_data", "captured packets", holdsRaw=True)
    flow("_rec", "D_data", "P1", "records", holdsRaw=True)
    flow("DF0", "P3", "P1", "DF0 release stage, noise scale (public, before R1)", **down)
    flow("DF1", "P1", "P2", "DF1 one-way tables (fine bins, per class)", **up)
    flow("DF2", "P3", "P1", "DF2 noise scale, coarse-bin maps (post-processing of R1)", **down, dp=True)
    flow("DF3", "P1", "P2", "DF3 pair tables (coarse bins)", **up)
    flow("DF4", "P3", "P1", "DF4 noise scale, maps, tree T* (post-processing of R1, R2)", **down, dp=True)
    flow("DF5", "P1", "P2", "DF5 tree tables (root; parent, child; class)", **up)
    flow("DF6", "P2", "D_tab", "DF6 noisy sum", serverSide=True, dp=True)
    flow("_tab", "D_tab", "P3", "noisy tables", serverSide=True, dp=True)
    flow("DF7", "P3", "D_syn", "DF7 synthetic data", dp=True, release=True)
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


def trust_boundary(element, el) -> str | None:
    """Key of the trust boundary (TB1-TB3) that holds `element`, or None outside every trust boundary."""
    return next((k for k in ("B_gw", "B_srv", "B_user") if within(element, el[k])), None)


if __name__ == "__main__":
    build()["TM"].process()
