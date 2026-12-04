"""Export scorecard v1 and its calibrator for the demo app (D-069).

The app cannot load the pickle without four pinned packages, and the points
table in docs/s11_scorecard.csv shows rounded cut points. So this script reads
the frozen pieces once and writes the exact numbers the app scores with:

    app/model_v1.json     cut points, state groups, points per bin, fills,
                          Platt a and b, score-band edges, band default rates
    app/market_rates.csv  monthly 30-year and 15-year market rates (dim_macro),
                          for working out a rate spread in the app

tests/test_app_scoring.py proves the export scores like the frozen model.

Run from the repo root, with every tracked change committed first:
    python -m scripts.export_app_model
"""

from __future__ import annotations

import hashlib
import json
import logging
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import Engine, text

from src.model import freeze
from src.model.calibration import load_calibrator
from src.model.discrimination import band_edges
from src.model.prepare import REPO_ROOT, get_engine, load_set
from src.model.scorecard import scale_numbers

APP_DIR = REPO_ROOT / "app"
EXPORT_PATH = APP_DIR / "model_v1.json"
RATES_PATH = APP_DIR / "market_rates.csv"
BANDS_CSV = REPO_ROOT / "docs" / "s12_band_tables.csv"
PICKLE_PATH = freeze.MODEL_DIR / f"{freeze.MODEL_NAME}.pkl"

log = logging.getLogger(__name__)


def committed_code() -> str:
    """Short commit of the code in use. Stops if a tracked file has changes."""

    def git(*args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
        return result.stdout.strip()

    if not git("ls-files", "scripts/export_app_model.py"):
        raise RuntimeError("this script is not committed - commit it first")
    # Untracked files are allowed, so the script can run again after an export
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("uncommitted changes - commit the code first")
    return git("rev-parse", "--short=7", "HEAD")


def file_sha256(path: Path) -> str:
    """SHA-256 of a file, the same way the raw-file checksums are made."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def feature_bins(model: dict[str, Any]) -> list[dict[str, Any]]:
    """Every model feature with its exact cut points or groups, and its bins.

    Points use the same sum as scorecard.points_table: an equal share of the
    starting score, minus factor x coefficient x the bin's WoE.
    """
    cfg = model["config"]
    params = model["params"]
    factor, offset = scale_numbers(cfg)
    share = (offset - factor * params["const"]) / len(cfg["model_features"])
    features = []
    for name in cfg["model_features"]:
        binner = model["binners"][name]
        # The last three rows of a binning table are Special, Missing and Totals
        table = binner.binning_table.build().iloc[:-3]
        bins = []
        for position, row in enumerate(table.itertuples(index=False)):
            woe = float(row.WoE)
            entry: dict[str, Any] = {
                "label": row.Bin,
                "woe": woe,
                "points": share - factor * params[name] * woe,
                "train_loans": int(row.Count),
                "train_default_rate": float(row[table.columns.get_loc("Event rate")]),
            }
            if binner.dtype == "categorical":
                entry["values"] = [str(value) for value in binner.splits[position]]
                entry["label"] = ", ".join(entry["values"])
            bins.append(entry)
        feature: dict[str, Any] = {
            "name": name,
            "kind": binner.dtype,
            "coefficient": params[name],
            "bins": bins,
        }
        if binner.dtype == "numerical":
            # bin = number of cut points at or below the value (left-closed bins)
            feature["cut_points"] = [float(split) for split in binner.splits]
        features.append(feature)
    return features


def train_band_edges(engine: Engine, model: dict[str, Any]) -> list[float]:
    """The 9 inner score-band edges, set on train scores exactly as in S12."""
    train = load_set(engine, "train", model["config"])
    scored = freeze.score_set(model, train, "train")
    return [float(edge) for edge in band_edges(scored["score"])[1:-1]]


def check_against_s12(edges: list[float], bands: pd.DataFrame) -> None:
    """The S12 CSV shows each band's upper edge rounded; they must agree."""
    shown = (
        bands.loc[bands["set"] == "train", "score"]
        .str.extract(r", ([\d.]+)\]")[0]
        .dropna()
        .astype(float)
        .to_list()
    )
    rounded = [round(edge, 3) for edge in edges]
    if rounded != shown:
        raise ValueError(f"band edges {rounded} differ from S12's {shown}")


def band_rates(bands: pd.DataFrame) -> list[dict[str, Any]]:
    """Loans and default rate per band (1 = riskiest) on test and 2017, from S12."""
    rows = []
    for band in range(1, 11):
        row: dict[str, Any] = {"band": band}
        for sample_set in ("test", "oot"):
            part = bands[bands["set"] == sample_set].reset_index(drop=True)
            row[f"{sample_set}_loans"] = int(part.loc[band - 1, "loans"])
            row[f"{sample_set}_default_rate"] = float(part.loc[band - 1, "bad_rate"])
        rows.append(row)
    return rows


def market_rates(engine: Engine) -> pd.DataFrame:
    """Monthly 30-year and 15-year market rates from dim_macro (FRED)."""
    query = text(
        "SELECT to_char(month, 'YYYY-MM') AS month, mortgage_rate AS rate_30, "
        "mortgage_rate_15 AS rate_15 FROM dim_macro ORDER BY month"
    )
    return pd.read_sql(query, engine)


def build_export(engine: Engine, commit: str) -> dict[str, Any]:
    """Everything the app needs to score a loan exactly as v1 does."""
    model = freeze.load_model()
    calibrator = load_calibrator()
    card = json.loads(
        (freeze.MODEL_DIR / f"{freeze.MODEL_NAME}.json").read_text(encoding="utf-8")
    )
    cfg = model["config"]
    factor, offset = scale_numbers(cfg)
    bands = pd.read_csv(BANDS_CSV)
    edges = train_band_edges(engine, model)
    check_against_s12(edges, bands)
    return {
        "name": "pd_scorecard_v1 export for the demo app (D-069)",
        "model": freeze.MODEL_NAME,
        "model_commit": card["git_commit"],
        "calibrator": calibrator["name"],
        "calibrator_commit": calibrator["git_commit"],
        "pickle_sha256": file_sha256(PICKLE_PATH),
        "exported_on": date.today().isoformat(),
        "exported_by_commit": commit,
        "scaling": {**cfg["scaling"], "factor": factor, "offset": offset},
        "intercept": model["params"]["const"],
        "credit_score_range": cfg["credit_score_range"],
        "channel_merge": cfg["channel_merge"],
        "fills": {
            name: value
            for name, value in model["fills"].items()
            if name in cfg["model_features"]
        },
        "features": feature_bins(model),
        "calibration": {
            "method": calibrator["method"],
            "a": calibrator["a"],
            "b": calibrator["b"],
        },
        "bands": {"edges": edges, "rates": band_rates(bands)},
    }


def write_once(path: Path, content: str) -> None:
    """Write a new file, or confirm an existing one is identical. Never edits."""
    if path.exists():
        if path.read_text(encoding="utf-8") == content:
            log.info("%s already exists and is identical", path.name)
            return
        raise FileExistsError(
            f"{path} exists with different content - before its first commit, "
            "delete it and run again; after it, a change is a new version"
        )
    path.write_text(content, encoding="utf-8")
    log.info("wrote %s", path.name)


def main() -> int:
    """Export v1 and the market rates. 0 on success, 1 on failure."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s"
    )
    try:
        commit = committed_code()
        engine = get_engine()
        export = build_export(engine, commit)
        rates = market_rates(engine)
        APP_DIR.mkdir(exist_ok=True)
        write_once(EXPORT_PATH, json.dumps(export, indent=2) + "\n")
        write_once(RATES_PATH, rates.to_csv(index=False, lineterminator="\n"))
    except Exception:
        log.exception("export failed")
        return 1
    print(f"pickle sha256  {export['pickle_sha256']}")
    print(f"band edges     {[round(edge, 3) for edge in export['bands']['edges']]}")
    for feature in export["features"]:
        points = [bin_["points"] for bin_ in feature["bins"]]
        print(
            f"{feature['name']:<20} {len(points)} bins, "
            f"points {min(points):.1f} to {max(points):.1f}"
        )
    print(f"market rates   {rates['month'].iloc[0]} to {rates['month'].iloc[-1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
