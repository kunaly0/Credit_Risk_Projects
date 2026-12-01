"""Check Platt, isotonic, the Brier score and the D-067 rule on tiny hand examples.

The maths tests need no database and run everywhere, GitHub CI included.
The last test needs the local database and skips where there is none.
"""

import math
import os

import numpy as np
import pandas as pd
import pytest
from dotenv import load_dotenv

from src.model import freeze
from src.model.calibration import (
    apply_isotonic,
    apply_platt,
    brier,
    choose,
    cross_validate,
    fit_isotonic,
    fit_platt,
)
from src.model.prepare import get_engine, load_set

load_dotenv()
needs_db = pytest.mark.skipif(
    not os.getenv("DB_HOST"), reason="needs the local credit_risk database"
)


def groups(raw_pds: list[float], loans: list[int], defaults: list[int]) -> pd.DataFrame:
    """One row per loan: each group's raw PD, with its defaults first."""
    rows = []
    for raw_pd, n, bad in zip(raw_pds, loans, defaults, strict=True):
        rows += [{"pd": raw_pd, "target": int(i < bad)} for i in range(n)]
    return pd.DataFrame(rows)


def test_platt_changes_nothing_when_pds_are_already_right() -> None:
    # 1 default in 10 loans at 10%, 1 in 4 at 25%, 1 in 2 at 50%: every
    # group's PD is already its default rate, so a = 0 and b = 1.
    loans = groups([0.10, 0.25, 0.50], [10, 4, 2], [1, 1, 1])
    a, b = fit_platt(loans["pd"], loans["target"])
    assert a == pytest.approx(0, abs=1e-6)
    assert b == pytest.approx(1, abs=1e-6)


def test_platt_shift_halves_the_odds() -> None:
    # PD 20% = odds 0.25. a = ln(0.5), b = 1 halves the odds to 0.125: PD 1/9.
    result = apply_platt(pd.Series([0.20]), math.log(0.5), 1.0)
    assert result.iloc[0] == pytest.approx(1 / 9)


def test_isotonic_pools_the_backwards_pair() -> None:
    # 100 loans per group, safest first: 1%, 2%, 6%, 5%, 12% actual. The 6% then
    # 5% steps down, so the two groups are pooled: 5.5% each.
    raw_pds = [0.01, 0.02, 0.03, 0.04, 0.05]
    loans = groups(raw_pds, [100] * 5, [1, 2, 6, 5, 12])
    staircase = fit_isotonic(loans["pd"], loans["target"])
    result = apply_isotonic(pd.Series(raw_pds), staircase)
    assert result.tolist() == pytest.approx([0.01, 0.02, 0.055, 0.055, 0.12])


def test_isotonic_gives_zero_where_there_are_no_defaults() -> None:
    # The safest group has no defaults, so its step is a PD of exactly 0 (D-067).
    loans = groups([0.01, 0.05], [100, 100], [0, 5])
    staircase = fit_isotonic(loans["pd"], loans["target"])
    assert apply_isotonic(loans["pd"], staircase).min() == 0


def test_brier_hand_example() -> None:
    # PD 20%, defaulted: (0.2 - 1)^2 = 0.64. PD 10%, paid: 0.1^2 = 0.01. Average 0.325.
    assert brier(pd.Series([0.2, 0.1]), pd.Series([1, 0])) == pytest.approx(0.325)


def test_d067_rule() -> None:
    wins = pd.DataFrame({"isotonic_wins": [True] * 5})
    four_of_five = pd.DataFrame({"isotonic_wins": [True] * 4 + [False]})
    assert choose(wins, 0.0005, 0.0004) == "isotonic"
    assert choose(four_of_five, 0.0005, 0.0004) == "platt"
    assert choose(wins, 0.0005, 0.0) == "platt"  # a PD of 0 knocks isotonic out
    with pytest.raises(ValueError, match="both methods"):
        choose(four_of_five, 0.0, 0.0)


def test_folds_use_every_loan_once_and_keep_the_default_rate() -> None:
    rng = np.random.default_rng(0)
    loans = pd.DataFrame(
        {"pd": rng.uniform(0.01, 0.20, 1000), "target": [1] * 50 + [0] * 950}
    )
    table = cross_validate(loans, "target", n_folds=5, seed=67)
    assert table["loans"].sum() == 1000
    assert table["defaults"].tolist() == [10] * 5


@needs_db
def test_platt_on_train_changes_nothing() -> None:
    # D-067: v1 was fitted on train, so Platt fitted there returns a = 0, b = 1.
    model = freeze.load_model()
    train = load_set(get_engine(), "train", model["config"])
    scored = freeze.score_set(model, train, "train")
    a, b = fit_platt(scored["pd"], scored[model["config"]["target"]])
    assert a == pytest.approx(0, abs=1e-4)
    assert b == pytest.approx(1, abs=1e-4)
