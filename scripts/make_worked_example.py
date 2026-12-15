"""Numbers of the worked example (one training packet through FedDP-Marginal) and of the fine-bin occupancy, so that no number of
these thesis passages is typed by hand.

The script reads the files of the code repository (PP-FedData) and writes analysis/worked_example.json:
  * the fine-bin edges of every numeric attribute in raw units, from the pooled encoding (feature_schema.json);
  * for each numeric attribute, the fine bins that hold no row of the pooled training split, and the bins that hold no value
    the field can take under its specification (the public bounds of the phase-0 encoding);
  * one training packet: its line in the authors' CSV file, its 37 attributes, its fine bins, the cells of Release 1 it adds 1 to,
    the true and noisy count of one of those cells at its gateway and in the sum, and the server's log of the three releases of
    that run (MGs-eps1, seed 0).

The packet is fixed by a rule, not picked by hand: the first row (in training-split order) of class WILL held by gateway 2,
the smallest gateway of seed 0, that is an MQTT CONNECT packet with the Will Flag set.

Usage (from the Latex_FinalCapstone folder; the raw data path is read from the repository's configs/local.yaml):
    python scripts/make_worked_example.py --repo ..
"""
from __future__ import annotations

import argparse
import glob
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RUN = "MGs-eps1_0"            # main configuration at epsilon = 1, seed 0
GATEWAY = 2                   # smallest gateway of the seed-0 partition (4,810 rows)
CLASS = "WILL"
SHOWN = ["time_delta_from_previous_displayed_frame", "frame_length_on_wire_2", "tcp_segment_len", "calculated_window_size",
         "keep_alive", "user_name_length", "password_length", "msg_len"]


def edges_raw(p: dict, B: int, clip: float) -> np.ndarray:
    """B + 1 fine-bin edges of one numeric attribute in raw units: x_j = g^{-1}(mu + sigma z_j) / s, z_j = -c + 2cj/B."""
    z = -clip + 2.0 * clip * np.arange(B + 1) / B
    v = p["mean"] + p["std"] * z
    x = np.expm1(v) if p["log1p"] else v
    return x / float(p.get("scale", 1.0))


def encode_value(raw: float, p: dict, clip: float) -> float:
    v = raw * float(p.get("scale", 1.0))
    v = math.log1p(v) if p["log1p"] else v
    return float(np.clip((v - p["mean"]) / p["std"], -clip, clip))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="..")
    ap.add_argument("--out", default="analysis/worked_example.json")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()

    import sys
    sys.path.insert(0, str(repo / "src"))
    from ppfeddata.data import phase0
    from ppfeddata.models import marginal as mg

    dd = repo / "data" / "processed" / "6class"
    schema = json.loads((dd / "feature_schema.json").read_text(encoding="utf-8"))
    clip = float(schema["settings"]["clip_sigma"])
    attrs = mg.attributes(schema)
    B = mg.FINE
    classes = list(json.loads((dd / "label_map.json").read_text(encoding="utf-8")))
    k = len(classes)
    tr = np.load(dd / "train.npz")
    X, y = tr["X"], tr["y"].astype(np.int64)
    inter = pd.read_parquet(repo / "data" / "interim" / "6class" / "train.parquet")
    assert (inter["group_id"].to_numpy() == tr["group_id"]).all(), "interim and processed training rows are not aligned"
    F = mg.discretise_fine(X, attrs, clip)

    # ---- fine-bin occupancy of the pooled encoding -------------------------------------------------------------------
    unit = {"byte": 1.0, "s": 1.0, "tick": 1e-6}                    # raw units: lengths and seconds are whole; times in ticks of 1e-6 s
    occupancy = []
    for j, at in enumerate(attrs):
        if at.kind != "numeric":
            continue
        p = schema["params"][at.name]
        e = edges_raw(p, B, clip)
        lo_spec, hi_spec, _, u_name, _ = phase0.NUMERIC[at.name]
        u = unit[u_name]
        lo_raw, hi_raw = lo_spec * u, hi_spec * u                    # phase-0 bounds are in ticks for the time columns
        counts = np.bincount(F[:, j], minlength=B)
        impossible = 0
        for b in range(B):
            a0 = -math.inf if b == 0 else e[b]                       # the end bins also take the values clipped at -c and +c
            a1 = math.inf if b == B - 1 else e[b + 1]
            lo, hi = max(a0, lo_raw), min(a1, hi_raw)
            first = math.ceil(lo / u - 1e-9) * u                     # smallest whole unit >= lo
            if not (first < hi or (b == B - 1 and first <= hi)):
                impossible += 1
        occupancy.append({"attribute": at.name, "log1p": bool(p["log1p"]), "scale": float(p.get("scale", 1.0)),
                          "mean": p["mean"], "std": p["std"], "empty_in_training": int((counts == 0).sum()),
                          "impossible_by_specification": impossible, "edges_raw": [float(v) for v in e]})

    # ---- the packet --------------------------------------------------------------------------------------------------
    part = json.loads((repo / "data" / "partitions" / "alpha0.5_seed0.json").read_text(encoding="utf-8"))
    idx = np.asarray(part["parts"][GATEWAY])
    c = classes.index(CLASS)
    sel = [i for i in idx if y[i] == c and inter.iloc[i]["protocol"] == "MQTT"
           and inter.iloc[i]["message_type"] == "Connect Command" and inter.iloc[i]["will_flag"] == "Set"]
    i = int(sel[0])
    row = inter.iloc[i]

    cfg = yaml.safe_load((repo / "configs" / "local.yaml").read_text(encoding="utf-8"))
    raw_root = cfg["paths"]["raw_root"]
    path = glob.glob(str(Path(raw_root) / "**" / row["source_file"]), recursive=True)[0]
    with open(path, encoding="utf-8", errors="strict", newline="") as fh:
        header = fh.readline().rstrip("\r\n")
        line = next(itertools.islice(fh, int(row["row_idx"]), int(row["row_idx"]) + 1)).rstrip("\r\n")
    assert line.startswith(f'"{int(row["no"])}"'), "CSV line does not carry the frame number of the training row"

    attributes = []
    for j, at in enumerate(attrs):
        rec = {"attribute": at.name, "kind": at.kind, "fine_bin": int(F[i, j]), "n_values": at.n_fine}
        if at.kind == "numeric":
            p = schema["params"][at.name]
            raw = row[at.name]
            rawv = 0.0 if raw is None or (isinstance(raw, float) and math.isnan(raw)) else float(raw)
            z = encode_value(rawv, p, clip)
            assert abs(z - float(X[i, at.start])) < 1e-6, at.name
            e = edges_raw(p, B, clip)
            rec.update(raw=None if raw is None else str(raw), value_used=rawv, z=z,
                       interval=[float(e[F[i, j]]), float(e[F[i, j] + 1])])
        elif at.kind == "categorical":
            blk = next(b for b in schema["blocks"] if b["name"] == at.name)
            rec.update(raw=None if row[at.name] is None else str(row[at.name]), width=blk["width"])
        else:
            src = at.name[:-6] if at.name.endswith("_is_na") else at.name
            rec.update(raw=None if src not in row or row[src] is None else str(row[src]))
        attributes.append(rec)

    # cells of Release 1 the packet adds 1 to, and the length of a gateway's Release-1 vector
    one = [t.ravel() for t in mg.client_tables("fine", F[i:i + 1], y[i:i + 1], attrs, k)]
    sizes = [len(t) for t in one]
    vec1 = np.concatenate(one)
    cells = [int(v) for v in np.flatnonzero(vec1)]
    assert len(cells) == len(attrs)

    # one cell followed through the release: tcp_segment_len, class WILL, the packet's fine bin
    jt = next(j for j, at in enumerate(attrs) if at.name == "tcp_segment_len")
    pos = int(sum(sizes[:jt]) + c * attrs[jt].n_fine + F[i, jt])
    gw_true = int(((y[idx] == c) & (F[idx, jt] == F[i, jt])).sum())
    all_true = int(((y == c) & (F[:, jt] == F[i, jt])).sum())
    rdir = repo / "artifacts" / RUN
    spec = json.loads((rdir / "spec.json").read_text(encoding="utf-8"))
    vecs = [np.load(rdir / f"client{g}_fine.npy") for g in range(int(spec["num_clients"]))]
    scales = mg.noise_scales(float(spec["eps"]), float(spec["delta"]), len(attrs), spec["split"], spec["mechanism"], 1)
    rounds = [json.loads(s) for s in (rdir / "mg_rounds.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]

    out = {
        "fine_bins": B, "clip_sigma": clip, "classes": classes,
        "occupancy": occupancy,
        "packet": {"train_row": i, "gateway": GATEWAY, "gateway_rows": int(len(idx)), "class": CLASS, "rule":
                   "first WILL row of the smallest seed-0 gateway that is an MQTT CONNECT with the Will Flag set",
                   "source_file": row["source_file"], "csv_data_line": int(row["row_idx"]) + 1, "frame_number": int(row["no"]),
                   "group_id": row["group_id"], "stream_id": row["stream_id"], "csv_header": header, "csv_line": line,
                   "attributes": attributes, "shown_numeric": SHOWN},
        "release1": {"vector_length": int(len(vec1)), "table_sizes": sizes, "cells_incremented": cells,
                     "followed_cell": {"attribute": "tcp_segment_len", "class": CLASS, "fine_bin": int(F[i, jt]), "position": pos,
                                       "true_count_gateway": gw_true, "noisy_count_gateway": float(vecs[GATEWAY][pos]),
                                       "true_count_all_gateways": all_true, "noisy_sum": float(sum(v[pos] for v in vecs))},
                     "skellam_variance_total": float(scales["fine"]),
                     "skellam_variance_per_gateway": float(scales["fine"]) * float(spec["noise_share"]),
                     "noise_share": float(spec["noise_share"])},
        "run": {"run_id": RUN, "eps": spec["eps"], "delta": spec["delta"], "B_coarse": spec["bins"], "split": spec["split"],
                "secagg": spec["secagg"]["params"], "rounds": rounds},
    }
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"wrote {a.out}")


if __name__ == "__main__":
    main()
