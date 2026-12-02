"""Check the calibration report's per-set grading on a tiny hand example.

No database: test and 2017 are read only by the report itself, once.
"""

import numpy as np
import pandas as pd
import pytest

from src.model.calibration_report import grade_set


def two_bands() -> pd.DataFrame:
    # Band 1 (score 500): 500 loans, 30 defaults. Band 2 (score 600): 500 loans,
    # 5 defaults. Raw PDs 4% and 1% expect 20 + 5 = 25 defaults: too low.
    # Calibrated PDs 6% and 1% expect 30 + 5 = 35: exactly right.
    return pd.DataFrame(
        {
            "score": [500] * 500 + [600] * 500,
            "target": [1] * 30 + [0] * 470 + [1] * 5 + [0] * 495,
            "raw": [0.04] * 500 + [0.01] * 500,
            "calibrated": [0.06] * 500 + [0.01] * 500,
        }
    )


def test_grade_set_hand_example() -> None:
    edges = np.array([-np.inf, 550, np.inf])
    row, tables = grade_set(two_bands(), "target", edges, "hand")
    assert (row["loans"], row["defaults"]) == (1000, 35)
    assert row["actual_rate"] == pytest.approx(0.035)
    # raw: average PD 2.5% against 3.5% actual; band 1 is 2.28 wobbles off
    assert row["raw_avg_pd"] == pytest.approx(0.025)
    assert row["raw_times_actual"] == pytest.approx(0.025 / 0.035)
    assert row["raw_hl"] == pytest.approx(2.282**2, abs=0.01)
    assert row["raw_bands_beyond_luck"] == 1
    # calibrated: expected equals actual in both bands, so nothing is off
    assert row["calibrated_times_actual"] == pytest.approx(1)
    assert row["calibrated_hl"] == pytest.approx(0)
    assert row["calibrated_bands_beyond_luck"] == 0
    assert row["calibrated_total_p"] == pytest.approx(1)
    assert tables.loc[("raw", 1), "expected"] == pytest.approx(20)
