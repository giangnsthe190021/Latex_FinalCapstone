#!/usr/bin/env python3
"""Threat model of FedDP-Marginal (OWASP pytm), drawn as two trust sides and the releases that cross between them.

The model keeps what crosses the trust boundary between the gateways and the aggregation server in the three releases of
FedDP-Marginal (`src/ppfeddata/fl/mg_app.py`): the uplink of each release (R1 one-way tables, R2 pair tables, R3 tree tables) and
the downlink that prepares the next one (round configuration). These messages are the assets. The threats are the attack vectors
(AV) of the custom library `threats_feddp.json`; a threat applies to an element when its `condition` holds on the flags set below,
so the findings follow from the model, not from hand-placed labels.

Left out on purpose: the preparation of the data of the simulation, the training and evaluation of the IDS, the steps that only
the simulation on one personal computer has (see the assumption "Scope: the federated protocol"), and the SecAgg+ control messages
(key exchange, shares, unmask requests and replies), which the figure does not draw. With every party on one machine there is no
network interface to count as an entry point, so the model lists none. The flows keep their numbers (DF8, DF9) after the control
flow DF7 was taken out.

Codes: TB1 = trust side of a gateway, TB2 = trust side of the aggregation server, PB = privacy boundary, P = process,
D = data store, DF = data flow (numbered by release), R1-R3 = the three releases.

Run with a Python that has pytm (kept out of the study's environment):

    python feddp_marginal_tm.py --report <template>  # pytm's own outputs (--dfd, --seq, --json, --list ...)
    python to_tikz.py                                # the TikZ figure and the findings report of this folder
"""
from __future__ import annotations

from pathlib import Path

from pytm import TM, Assumption, Boundary, Dataflow, Datastore, Process

HERE = Path(__file__).resolve().parent

# Flags read by the conditions of threats_feddp.json. Every element gets all of them (False by default) so that a condition never
# fails on a missing attribute.
FLAGS = ("serverSide", "holdsRaw", "perClientVector", "federationChannel", "uplink", "downlink", "dp")


def _flags(**on):
    unknown = set(on) - set(FLAGS)
    if unknown:
        raise ValueError(f"unknown flags {sorted(unknown)}")
    return {f: bool(on.get(f, False)) for f in FLAGS}


def build() -> dict:
    """Builds the model; returns the TM and every element by its short key (P2, D1, DF2, B_gw ...)."""
    tm = TM("FedDP-Marginal threat model",
            description="Five IoT/MQTT gateways (TB1) release noisy count tables in three releases (R1 one-way, R2 pairs, R3 tree "
                        "tables), each gateway adding its Skellam noise share, through Flower SecAgg+ to an honest-but-curious "
                        "aggregation server (TB2), which builds a Chow-Liu generator from the noisy sums. The messages that cross the "
                        "trust boundary between the two sides are the assets of the model.",
            threatsFile=str(HERE / "threats_feddp.json"))
    tm.isOrdered = False
    tm.assumptions = [
        Assumption("Honest-but-curious server", description="The server follows the protocol and may look at everything it receives."),
        Assumption("Gateways trusted with their own traffic", description="Each gateway holds its raw traffic; it is not trusted with "
                   "the traffic of the others."),
        Assumption("Privacy boundary", description="Raw records and exact counts exist only inside the privacy boundary of a gateway "
                   "(D1 and the counting in P2). Every message that leaves it carries the gateway's Skellam noise share and the "
                   "SecAgg+ mask, so what any party outside sees is a DP output or a masked value; the epsilon of the three releases "
                   "holds for the noisy sum."),
        Assumption("Scope: the federated protocol", description="The data preparation and the IDS training and evaluation are not in "
                   "the model. Shortcuts that exist only because the study simulates the gateways on one personal computer are not "
                   "part of the protocol and must be removed in a deployment: the diagnostic copy of each gateway's noisy vector that "
                   "the server reads to check the secure sum, the noise drawn from the run seed, and every simulated gateway reading "
                   "the whole training file. Limits of the study that are not threats of the protocol (statistics of the pooled "
                   "encoding, settings chosen on the real validation split, scores on the real test split, the epsilon of a "
                   "federated selection of the settings) are recorded in SPEC_DEVIATIONS (13.5, C.1, C.5, C.13). The SecAgg+ control "
                   "messages (key exchange, shares, unmask requests and replies) are not drawn."),
        Assumption("Out of scope: malicious parties", description="Malicious server or gateways (protocol deviation, forged drop-outs at "
                   "the SecAgg+ unmask step, poisoning) are not tested (SPEC_DEVIATIONS 10.12)."),
        Assumption("Out of scope: collusion above the threshold", description="Collusion beyond the SecAgg+ reconstruction threshold is "
                   "not tested (SPEC_DEVIATIONS 10.12)."),
        Assumption("Out of scope: availability", description="Network latency, failures and denial of service are not tested."),
        Assumption("Privacy unit", description="Epsilon protects one packet unless a group option (-strm, -cap) is used; delta = 1e-5."),
    ]
    el: dict = {"TM": tm}

    # The two trust sides, and the privacy boundary inside a gateway. A flow that leaves the privacy boundary must carry DP noise
    # (to_tikz.py checks this).
    el["B_gw"] = Boundary("TB1 Gateway k (k = 1-5): trusted with its own traffic", kind="trust")
    el["B_priv"] = Boundary("PB Privacy boundary: raw records and exact counts", kind="privacy", inBoundary=el["B_gw"])
    el["B_srv"] = Boundary("TB2 Honest-but-curious aggregation server", kind="trust")

    # Gateway side (one per gateway)
    el["D1"] = Datastore("D1 Local Traffic", inBoundary=el["B_priv"], privacyUnit="packet", **_flags(holdsRaw=True))
    el["P2"] = Process("P2 Local Statistics, Noise Addition & Masking", inBoundary=el["B_priv"], multiple=True,
                       description="Count tables of the release, add the gateway's Skellam noise share, mask for SecAgg+.",
                       **_flags())

    # Server side
    el["P3"] = Process("P3 Secure Aggregation (SecAgg+)", inBoundary=el["B_srv"],
                       description="Sums the masked noisy vectors; the masks cancel in the sum (masks of dropped gateways are rebuilt "
                                   "from their shares), so only the noisy sum over the gateways is revealed.",
                       **_flags(serverSide=True))
    el["D2"] = Datastore("D2 Global Noisy Count Table", inBoundary=el["B_srv"], **_flags(serverSide=True, dp=True))
    el["P4"] = Process("P4 Post-Processing and Generator", inBoundary=el["B_srv"],
                       description="Coarse bins from the noisy R1 sums, noisy mutual information and Chow-Liu tree from R2, generator "
                                   "from R3; post-processing of the noisy sums.",
                       **_flags(serverSide=True))

    def flow(key, src, dst, name, **kw):
        extra = {k: kw.pop(k) for k in list(kw) if k not in FLAGS}
        el[key] = Dataflow(el[src], el[dst], name, key=key, **extra, **_flags(**kw))

    up = dict(perClientVector=True, federationChannel=True, uplink=True, dp=True)
    down = dict(federationChannel=True, downlink=True)
    flow("DF1", "D1", "P2", "DF1 records")
    # Crossing the trust boundary, in protocol order.
    flow("DF2", "P2", "P3", "DF2 R1 uplink: one-way tables (fine bins, per class), noisy and masked", **up)
    flow("DF3", "P4", "P2", "DF3 Downlink for R2: noise scale, coarse-bin maps", **down, dp=True)
    flow("DF4", "P2", "P3", "DF4 R2 uplink: pair tables (coarse bins), noisy and masked", **up)
    flow("DF5", "P4", "P2", "DF5 Downlink for R3: noise scale, coarse-bin maps, tree T*", **down, dp=True)
    flow("DF6", "P2", "P3", "DF6 R3 uplink: tree tables (root, class; parent, child, class), noisy and masked", **up)
    # Inside the server (DF7, the SecAgg+ control messages, is not drawn).
    flow("DF8", "P3", "D2", "DF8 noisy sum", dp=True)
    flow("DF9", "D2", "P4", "DF9 noisy tables", dp=True)
    return el


def within(element, boundary) -> bool:
    """True if `element` lies in `boundary`, directly or through nested boundaries (pytm's own `inside` looks one level only)."""
    b = element.inBoundary
    while b is not None:
        if b is boundary:
            return True
        b = b.inBoundary
    return False


if __name__ == "__main__":
    build()["TM"].process()
