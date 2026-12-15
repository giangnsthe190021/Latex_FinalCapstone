"""Numbers of the passage on hypothesis H2 (volumetric classes BCF and SYN at epsilon = 1), so that no number is typed by hand.

For each configuration the classifier is the one with the higher validation macro-F1 (as everywhere in Chapter 4). The script
reads results/runs.csv (per-class F1, precision and recall of every run) and the saved test predictions of each run, and writes
analysis/h2_analysis.json with:
  * per-class F1 (mean and standard deviation over seeds, ddof = 0) of the CVAE without DP decoded as M1 is decoded (B3-plain),
    the main CVAE route at epsilon = 1 (M1-eps1), FedDP-Marginal without DP (MGs-nodp) and with DP (MGs-eps1);
  * the gap between the generators without DP and at epsilon = 1, and the loss that DP causes to each generator;
  * precision and recall of BCF and SYN, and the mean number of test rows of each true class predicted as BCF.

Usage (from the Latex_FinalCapstone folder):
    python scripts/make_h2_analysis.py --repo ..
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

CLASSES = ["NORMAL", "BCF", "DELAYED", "SYN", "INVALID", "WILL"]
# thesis name -> ledger configuration (results/scorecard.json gives M1-eps1 = M1d-t18-eps1-plain)
CONFIGS = {"B3, plain decoding": "B3-plain", "M1-eps1": "M1d-t18-eps1-plain", "MGs-nodp": "MGs-nodp", "MGs-eps1": "MGs-eps1"}


def chosen(df: pd.DataFrame, base: str) -> str:
    best = None
    for c in ("rf", "mlp"):
        g = df[df["config"] == f"{base}-TSTR-{c}"]
        if len(g) and (best is None or g["val_macro_f1"].mean() > best[0]):
            best = (g["val_macro_f1"].mean(), f"{base}-TSTR-{c}")
    return best[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="..")
    ap.add_argument("--out", default="analysis/h2_analysis.json")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    df = pd.read_csv(repo / "results" / "runs.csv", low_memory=False)
    df = df[df["label_mode"] == "6class"]
    y = np.load(repo / "data" / "processed" / "6class" / "test.npz")["y"]

    out: dict = {"classes": CLASSES, "configs": {}}
    for name, base in CONFIGS.items():
        cfg = chosen(df, base)
        g = df[df["config"] == cfg]
        conf = np.zeros((6, 6))
        for s in sorted(g["seed"].astype(int)):
            p = np.load(repo / "artifacts" / f"{cfg}_{s}" / "preds" / "test.npz")["y_pred"]
            np.add.at(conf, (y, p), 1)
        conf /= len(g)
        out["configs"][name] = {
            "config": cfg, "seeds": int(len(g)), "val_macro_f1": float(g["val_macro_f1"].mean()),
            "f1": {k: float(g[f"f1_{k}"].mean()) for k in CLASSES},
            "f1_sd": {k: float(g[f"f1_{k}"].std(ddof=0)) for k in CLASSES},
            "precision": {k: float(g[f"precision_{k}"].mean()) for k in CLASSES},
            "recall": {k: float(g[f"recall_{k}"].mean()) for k in CLASSES},
            "predicted_as_BCF": {k: float(conf[i, 1]) for i, k in enumerate(CLASSES)},
            "confusion_mean": conf.tolist(),
        }
    c = out["configs"]
    f = lambda n, k: c[n]["f1"][k]                                   # noqa: E731
    out["decomposition"] = {k: {"gap_no_dp": f("MGs-nodp", k) - f("B3, plain decoding", k),
                                "gap_eps1": f("MGs-eps1", k) - f("M1-eps1", k),
                                "dp_loss_cvae": f("M1-eps1", k) - f("B3, plain decoding", k),
                                "dp_loss_marginal": f("MGs-eps1", k) - f("MGs-nodp", k),
                                "largest_sd_no_dp": max(c["MGs-nodp"]["f1_sd"][k], c["B3, plain decoding"]["f1_sd"][k]),
                                "largest_sd_eps1": max(c["MGs-eps1"]["f1_sd"][k], c["M1-eps1"]["f1_sd"][k])}
                            for k in CLASSES[1:]}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"wrote {a.out}")
    for k, d in out["decomposition"].items():
        print(k, {n: round(v, 3) for n, v in d.items()})
    for n, d in c.items():
        print(n, d["config"], "BCF P/R", round(d["precision"]["BCF"], 3), round(d["recall"]["BCF"], 3),
              "SYN P/R", round(d["precision"]["SYN"], 3), round(d["recall"]["SYN"], 3),
              "non-BCF rows predicted BCF", round(sum(v for kk, v in d["predicted_as_BCF"].items() if kk != "BCF")))


if __name__ == "__main__":
    main()
