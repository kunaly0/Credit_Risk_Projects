"""Grade the frozen calibrator on validation, test and 2017 (S13 steps 8-9).

Every set is scored by pd_scorecard_v1 (D-066) and calibrated by
pd_calibrator_v1 (D-067); nothing is fitted or chosen here. Test and 2017 come
from the sealed view through load_final_set, read once to grade.

Per set: average PD against the actual default rate, a binomial test on the
set's total defaults, Brier, the band checks and Hosmer-Lemeshow, for raw and
calibrated PDs. Validation is where the calibrator was fitted, so its row is a
reference, not a test. Score bands use train's edges, as in S12.

Results go to docs/s13_calibration.csv and docs/s13_calibration_bands.csv.

Run from the repo root:  python -m src.model.calibration_report
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from src.model import freeze
from src.model.calibration import (
    band_check,
    brier,
    calibrate,
    hosmer_lemeshow,
    load_calibrator,
)
from src.model.discrimination import band_edges
from src.model.prepare import REPO_ROOT, get_engine, load_final_set, load_set

SUMMARY_CSV = REPO_ROOT / "docs" / "s13_calibration.csv"
BANDS_CSV = REPO_ROOT / "docs" / "s13_calibration_bands.csv"
ROLES = {
    "validation": "calibrator fitted here - reference only",
    "test": "clean check, same years as the fit",
    "oot": "out of time - 2017",
}

log = logging.getLogger(__name__)


def grade_set(
    scored: pd.DataFrame, target: str, edges: np.ndarray, sample_set: str
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Summary row and band tables for one set with raw and calibrated PDs."""
    bands = pd.cut(scored["score"], edges, labels=range(1, len(edges)))
    loans, defaults = len(scored), int(scored[target].sum())
    row: dict[str, Any] = {
        "set": sample_set,
        "role": ROLES.get(sample_set, ""),
        "loans": loans,
        "defaults": defaults,
        "actual_rate": defaults / loans,
    }
    tables = {}
    for kind in ("raw", "calibrated"):
        prob = scored[kind]
        expected = float(prob.sum())
        table = band_check(prob, scored[target], bands)
        statistic, chance = hosmer_lemeshow(table)
        row |= {
            f"{kind}_avg_pd": float(prob.mean()),
            f"{kind}_times_actual": float(prob.mean()) / (defaults / loans),
            f"{kind}_total_p": binomtest(defaults, loans, expected / loans).pvalue,
            f"{kind}_brier": brier(prob, scored[target]),
            f"{kind}_hl": statistic,
            f"{kind}_hl_chance": chance,
            f"{kind}_bands_beyond_luck": int((table["binomial_p"] < 0.05).sum()),
        }
        tables[kind] = table
    return row, pd.concat(tables, names=["pd_kind"])


def score_sets(model: dict[str, Any]) -> tuple[np.ndarray, dict[str, pd.DataFrame]]:
    """Train's band edges, and validation, test and 2017 scored by v1."""
    cfg = model["config"]
    engine = get_engine()
    train = freeze.score_set(model, load_set(engine, "train", cfg), "train")
    raw = {"validation": load_set(engine, "validation", cfg)}
    raw |= {name: load_final_set(engine, name, cfg) for name in ("test", "oot")}
    scored = {name: freeze.score_set(model, df, name) for name, df in raw.items()}
    return band_edges(train["score"]), scored


def main() -> int:
    """Grade the calibrator on every set, save and print the results."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s"
    )
    try:
        model = freeze.load_model()
        calibrator = load_calibrator()
        target = model["config"]["target"]
        edges, scored = score_sets(model)
        rows, tables = [], {}
        for name, df in scored.items():
            df = df.rename(columns={"pd": "raw"})
            df["calibrated"] = calibrate(df["raw"], calibrator)
            row, table = grade_set(df, target, edges, name)
            rows.append(row)
            tables[name] = table
        summary = pd.DataFrame(rows)
        bands = pd.concat(tables, names=["set"])
        summary.to_csv(SUMMARY_CSV, index=False)
        bands.reset_index().to_csv(BANDS_CSV, index=False)
    except Exception:
        log.exception("calibration report failed")
        return 1
    print(summary.set_index("set").T.to_string())
    for name in ("test", "oot"):
        print(f"\n{name}, calibrated PD (band 1 = riskiest)")
        print(bands.loc[(name, "calibrated")].round(4).to_string())
    log.info("saved %s and %s", SUMMARY_CSV.name, BANDS_CSV.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
