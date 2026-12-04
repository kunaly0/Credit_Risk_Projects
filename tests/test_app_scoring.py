"""Check the demo app scores exactly like the frozen scorecard v1 (D-069).

Everything here reads saved files only, so it runs in GitHub CI too.
"""

import hashlib
import json

import numpy as np
import pandas as pd
import pytest

from app.scoring import ScoringStop, find_band, load_model, score_loan
from src.model import freeze
from src.model.calibration import calibrate, load_calibrator
from src.model.prepare import REPO_ROOT, load_config

EXPORT = load_model()
FEATURES = load_config()["model_features"]
HAND_LOAN = {  # scored by hand from docs/s11_scorecard.csv, 4 Dec 2026
    "credit_score": 745,
    "original_ltv": 80,
    "rate_spread": 0.20,
    "original_dti_ratio": 36,
    "number_of_borrowers": 2,
    "loan_term": 360,
    "property_state": "CA",
    "channel": "R",
}


def test_export_is_from_the_frozen_pickle() -> None:
    pickle_bytes = (freeze.MODEL_DIR / f"{freeze.MODEL_NAME}.pkl").read_bytes()
    assert hashlib.sha256(pickle_bytes).hexdigest() == EXPORT["pickle_sha256"]
    calibrator = load_calibrator()
    assert EXPORT["calibration"]["a"] == calibrator["a"]
    assert EXPORT["calibration"]["b"] == calibrator["b"]


def test_points_match_the_s11_points_table() -> None:
    table = pd.read_csv(REPO_ROOT / "docs" / "s11_scorecard.csv")
    exported = [b["points"] for f in EXPORT["features"] for b in f["bins"]]
    assert exported == pytest.approx(table["points"].to_list(), abs=1e-9)


def random_loans(n: int = 5000) -> pd.DataFrame:
    """Made-up loans across every input's range, plus each cut point and the
    value just below it - the places where a rounded cut point would go wrong."""
    rng = np.random.default_rng(69)
    states = [v for b in EXPORT["features"][6]["bins"] for v in b["values"]]
    loans = pd.DataFrame(
        {
            "credit_score": rng.integers(300, 851, n).astype(float),
            "original_ltv": rng.integers(1, 106, n).astype(float),
            "rate_spread": rng.normal(0.1, 0.6, n).round(3),
            "original_dti_ratio": rng.integers(0, 66, n).astype(float),
            "number_of_borrowers": rng.integers(1, 5, n).astype(float),
            "loan_term": rng.choice([120, 180, 240, 300, 360, 480], n).astype(float),
            "property_state": rng.choice(states, n),
            "channel": rng.choice(["R", "B", "C", "T"], n),
        }
    )
    edges = []
    for feature in EXPORT["features"]:
        for cut in feature.get("cut_points", []):
            for value in (cut, np.nextafter(cut, -np.inf)):
                loan = loans.iloc[0].copy()
                loan[feature["name"]] = value
                edges.append(loan)
    return pd.concat([loans, pd.DataFrame(edges)], ignore_index=True)


def test_app_scores_like_the_frozen_model() -> None:
    loans = random_loans()
    raw = loans.assign(
        loan_sequence_number=[f"X{i}" for i in range(len(loans))],
        target=0,
        mi_percentage=0.0,  # binned but not in the model (D-064)
    )
    expected = freeze.score_set(freeze.load_model(), raw, "app check")
    expected_calibrated = calibrate(expected["pd"], load_calibrator())
    app = [score_loan(loan, EXPORT) for loan in loans[FEATURES].to_dict("records")]
    assert [r["score"] for r in app] == pytest.approx(expected["score"], abs=1e-9)
    assert [r["raw_pd"] for r in app] == pytest.approx(expected["pd"], abs=1e-12)
    assert [r["calibrated_pd"] for r in app] == pytest.approx(
        expected_calibrated, abs=1e-12
    )


def test_hand_scored_loan() -> None:
    result = score_loan(HAND_LOAN, EXPORT)
    assert result["score"] == pytest.approx(618.273, abs=0.001)
    assert result["raw_pd"] == pytest.approx(0.0105, abs=0.00005)
    assert result["band"] == 5
    assert result["filled"] == []


@pytest.mark.parametrize("score", [299, 851])
def test_stops_on_credit_score_out_of_range(score: int) -> None:
    with pytest.raises(ScoringStop, match="outside 300-850"):
        score_loan(HAND_LOAN | {"credit_score": score}, EXPORT)


@pytest.mark.parametrize("score", [300, 850])
def test_scores_credit_score_on_the_limits(score: int) -> None:
    assert score_loan(HAND_LOAN | {"credit_score": score}, EXPORT)["band"] >= 1


@pytest.mark.parametrize("name", ["rate_spread", "loan_term", "property_state"])
def test_stops_on_a_blank_with_no_fill_rule(name: str) -> None:
    with pytest.raises(ScoringStop, match="no fill rule"):
        score_loan(HAND_LOAN | {name: None}, EXPORT)


def test_stops_on_a_state_train_never_saw() -> None:
    with pytest.raises(ScoringStop, match="no train bin"):
        score_loan(HAND_LOAN | {"property_state": "ZZ"}, EXPORT)


def test_blank_dti_is_filled_with_35_and_reported() -> None:
    result = score_loan(HAND_LOAN | {"original_dti_ratio": None}, EXPORT)
    assert result["filled"] == ["original_dti_ratio"]
    dti = next(r for r in result["features"] if r["feature"] == "original_dti_ratio")
    assert dti["value"] == 35.0


def test_score_on_a_band_edge_goes_to_the_lower_band() -> None:
    edges = EXPORT["bands"]["edges"]
    assert find_band(edges[0], edges) == 1
    assert find_band(edges[0] + 0.001, edges) == 2
    assert find_band(edges[-1] + 0.001, edges) == 10


def test_export_file_is_valid_json() -> None:
    path = REPO_ROOT / "app" / "model_v1.json"
    assert json.loads(path.read_text(encoding="utf-8"))["model"] == "pd_scorecard_v1"
