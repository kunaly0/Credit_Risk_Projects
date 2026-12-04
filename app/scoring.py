"""Score one loan with the exported scorecard v1 (D-069).

Plain Python with no Streamlit, so the tests can check it without a browser.
Same steps and stop rules as src/model: merge channel, check the credit
score, fill blanks with the train values, find each bin, add the points.
"""

from __future__ import annotations

import json
import math
from bisect import bisect_left, bisect_right
from pathlib import Path
from typing import Any

MODEL_PATH = Path(__file__).parent / "model_v1.json"


class ScoringStop(ValueError):
    """A stop rule fired, so the loan is not scored."""


def load_model(path: Path = MODEL_PATH) -> dict[str, Any]:
    """Read the export written by scripts/export_app_model.py."""
    return json.loads(path.read_text(encoding="utf-8"))


def prepare(loan: dict[str, Any], model: dict[str, Any]) -> tuple[dict, list[str]]:
    """Merge channel, check the credit score, fill blanks - the src/model order."""
    loan = dict(loan)  # a copy, so the loan passed in is not changed
    channel = loan.get("channel")
    loan["channel"] = model["channel_merge"].get(channel, channel)  # D-062

    score = loan.get("credit_score")
    low, high = model["credit_score_range"]
    if score is not None and (score < low or score > high):
        raise ScoringStop(f"credit score {score} is outside {low}-{high}")

    filled = []
    for feature in model["features"]:
        name = feature["name"]
        if loan.get(name) is None:
            if name not in model["fills"]:
                raise ScoringStop(f"{name} is blank and has no fill rule")
            loan[name] = model["fills"][name]  # D-061: the train median
            filled.append(name)
    return loan, filled


def find_bin(feature: dict[str, Any], value: Any) -> dict[str, Any]:
    """The bin a value falls in. A number: count the cut points at or below it."""
    if feature["kind"] == "numerical":
        position = bisect_right(feature["cut_points"], value)
        return feature["bins"][position]
    for bin_ in feature["bins"]:
        if value in bin_["values"]:
            return bin_
    raise ScoringStop(f"{feature['name']} {value!r} is in no train bin")


def score_to_pd(score: float, scaling: dict[str, Any]) -> float:
    """The S11 ladder: 600 points = 50:1 odds, every 20 points doubles the odds."""
    steps = (score - scaling["base_score"]) / scaling["pdo"]
    odds = scaling["base_odds"] * 2**steps
    return 1 / (1 + odds)


def calibrate(raw_pd: float, calibration: dict[str, Any]) -> float:
    """Platt (D-067): PD = 1 / (1 + exp(-(a + b x ln(raw PD / (1 - raw PD)))))."""
    log_odds = math.log(raw_pd / (1 - raw_pd))
    return 1 / (1 + math.exp(-(calibration["a"] + calibration["b"] * log_odds)))


def find_band(score: float, edges: list[float]) -> int:
    """Band 1 (riskiest) to 10. A score on an edge goes to the lower band (S12)."""
    return bisect_left(edges, score) + 1


def score_loan(loan: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    """Score, points per feature, raw and calibrated PD, and band for one loan."""
    prepared, filled = prepare(loan, model)
    rows = []
    for feature in model["features"]:
        bin_ = find_bin(feature, prepared[feature["name"]])
        best = max(other["points"] for other in feature["bins"])
        rows.append(
            {
                "feature": feature["name"],
                "value": prepared[feature["name"]],
                "bin": bin_["label"],
                "points": bin_["points"],
                "points_lost": best - bin_["points"],
            }
        )
    score = sum(row["points"] for row in rows)
    raw_pd = score_to_pd(score, model["scaling"])
    return {
        "score": score,
        "raw_pd": raw_pd,
        "calibrated_pd": calibrate(raw_pd, model["calibration"]),
        "band": find_band(score, model["bands"]["edges"]),
        "features": rows,
        "filled": filled,
    }
