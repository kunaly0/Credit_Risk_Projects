"""Calibrate the frozen scorecard's PDs: Platt and isotonic on validation (S13).

The scorecard v1 (D-066) is never changed. A calibrator takes v1's raw PD for
a loan and returns a corrected PD; the order of the loans stays the same.

D-067: both methods are fitted on validation and compared by 5-fold
cross-validation. Platt is kept unless isotonic has the lower Brier score in
every fold, and a method that gives any loan a PD of exactly 0 is out. Train is
not used for fitting (v1 was fitted there, so Platt would change nothing), only to
set the score-band edges as in S12; test and 2017 are not read here.

Band checks: per score band, a z value and an exact binomial test (is the gap
between expected and actual defaults bigger than luck?), and Hosmer-Lemeshow
over all bands (do the bands fit as a whole?).

Run from the repo root:  python -m src.model.calibration
"""

from __future__ import annotations

import logging
import sys

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import binomtest, chi2
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import StratifiedKFold

from src.model import freeze
from src.model.discrimination import band_edges
from src.model.prepare import get_engine, load_config, load_set

FIT_SET = "validation"  # D-067

log = logging.getLogger(__name__)


def log_odds(prob: pd.Series) -> pd.Series:
    """PD to log-odds, the scale Platt works on: ln(PD / (1 - PD))."""
    return np.log(prob / (1 - prob))


def fit_platt(raw_pd: pd.Series, target: pd.Series) -> tuple[float, float]:
    """Fit new log-odds = a + b x old log-odds. Returns a and b as plain numbers."""
    x = sm.add_constant(log_odds(raw_pd).rename("old"), has_constant="add")
    fit = sm.Logit(target, x).fit(disp=0)
    if not fit.mle_retvals["converged"]:
        raise RuntimeError("Platt fit did not converge")
    return float(fit.params["const"]), float(fit.params["old"])


def apply_platt(raw_pd: pd.Series, a: float, b: float) -> pd.Series:
    """Calibrated PD from v1's raw PD and Platt's two numbers."""
    return 1 / (1 + np.exp(-(a + b * log_odds(raw_pd))))


def fit_isotonic(raw_pd: pd.Series, target: pd.Series) -> IsotonicRegression:
    """A staircase from raw PD to default rate that never steps down."""
    staircase = IsotonicRegression(increasing=True, out_of_bounds="clip")
    return staircase.fit(raw_pd.to_numpy(), target.to_numpy())


def apply_isotonic(raw_pd: pd.Series, staircase: IsotonicRegression) -> pd.Series:
    """Calibrated PD: the step each loan's raw PD falls on."""
    return pd.Series(staircase.predict(raw_pd.to_numpy()), index=raw_pd.index)


def brier(prob: pd.Series, target: pd.Series) -> float:
    """Average squared gap between PD and outcome (1 or 0). Lower is better."""
    return float(np.mean((prob.to_numpy() - target.to_numpy()) ** 2))


def cross_validate(
    scored: pd.DataFrame, target: str, n_folds: int, seed: int
) -> tuple[pd.DataFrame, pd.Series]:
    """Brier score per fold for raw v1, Platt and isotonic, each fitted on the rest.

    The folds keep the default rate the same (stratified), since defaults are rare.
    Also returns each loan's out-of-fold Platt PD: from the Platt fitted on the
    other folds, so the band checks never grade Platt on loans it learned from.
    """
    folds = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    out_of_fold = np.full(len(scored), np.nan)
    rows = []
    for fold, (fit_rows, check_rows) in enumerate(
        folds.split(scored, scored[target]), start=1
    ):
        fit, check = scored.iloc[fit_rows], scored.iloc[check_rows]
        a, b = fit_platt(fit["pd"], fit[target])
        staircase = fit_isotonic(fit["pd"], fit[target])
        platt_pd = apply_platt(check["pd"], a, b)
        out_of_fold[check_rows] = platt_pd.to_numpy()
        rows.append(
            {
                "fold": fold,
                "loans": len(check),
                "defaults": int(check[target].sum()),
                "raw": brier(check["pd"], check[target]),
                "platt": brier(platt_pd, check[target]),
                "isotonic": brier(
                    apply_isotonic(check["pd"], staircase), check[target]
                ),
            }
        )
    table = pd.DataFrame(rows)
    table["isotonic_wins"] = table["isotonic"] < table["platt"]
    return table, pd.Series(out_of_fold, index=scored.index)


def band_check(prob: pd.Series, target: pd.Series, bands: pd.Series) -> pd.DataFrame:
    """Per band: expected vs actual defaults, z, and the exact binomial p-value.

    z = (actual - expected) / sqrt(loans x PD x (1 - PD)), with PD the band's
    average. Between -2 and 2 the gap is luck. The binomial p-value is the exact
    version, needed where expected defaults are few: below 0.05 is beyond luck.
    """
    frame = pd.DataFrame({"pd": prob, "target": target, "band": bands})
    table = frame.groupby("band", observed=False).agg(
        loans=("pd", "count"), avg_pd=("pd", "mean"), actual=("target", "sum")
    )
    table["expected"] = table["loans"] * table["avg_pd"]
    table["actual_rate"] = table["actual"] / table["loans"]
    wobble = np.sqrt(table["loans"] * table["avg_pd"] * (1 - table["avg_pd"]))
    table["z"] = (table["actual"] - table["expected"]) / wobble
    table["binomial_p"] = [
        binomtest(int(k), int(n), float(p)).pvalue
        for k, n, p in zip(
            table["actual"], table["loans"], table["avg_pd"], strict=True
        )
    ]
    return table


def hosmer_lemeshow(table: pd.DataFrame) -> tuple[float, float]:
    """Sum of squared z over the bands, and the chance of one this big by luck.

    Out-of-sample, so compared with chi-square on as many degrees of freedom as
    bands: about 10 is normal for 10 bands, above 18.3 happens 1 time in 20.
    """
    statistic = float((table["z"] ** 2).sum())
    return statistic, float(chi2.sf(statistic, df=len(table)))


def choose(folds: pd.DataFrame, platt_min_pd: float, isotonic_min_pd: float) -> str:
    """D-067: Platt, unless isotonic wins every fold and never gives a PD of 0."""
    if folds["isotonic_wins"].all() and isotonic_min_pd > 0:
        return "isotonic"
    if platt_min_pd > 0:
        return "platt"
    raise ValueError("both methods give a PD of 0 - stop and investigate")


def main() -> int:
    """Compare Platt and isotonic on validation, print the D-067 choice and the
    band checks for raw v1 and out-of-fold Platt."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s"
    )
    try:
        model = freeze.load_model()
        cfg = model["config"]
        target = cfg["target"]
        settings = load_config()["calibration"]
        engine = get_engine()
        train = freeze.score_set(model, load_set(engine, "train", cfg), "train")
        edges = band_edges(train["score"])  # band edges set on train only (S12)
        scored = freeze.score_set(model, load_set(engine, FIT_SET, cfg), FIT_SET)
        folds, out_of_fold = cross_validate(
            scored, target, settings["n_folds"], settings["seed"]
        )
        a, b = fit_platt(scored["pd"], scored[target])
        staircase = fit_isotonic(scored["pd"], scored[target])
        platt_min = float(apply_platt(scored["pd"], a, b).min())
        isotonic_min = float(apply_isotonic(scored["pd"], staircase).min())
        chosen = choose(folds, platt_min, isotonic_min)
        bands = pd.cut(scored["score"], edges, labels=range(1, len(edges)))
        checks = {
            "raw v1": band_check(scored["pd"], scored[target], bands),
            "Platt, out of fold": band_check(out_of_fold, scored[target], bands),
        }
    except Exception:
        log.exception("calibration failed")
        return 1
    print(folds.to_string(index=False, float_format="{:.7f}".format))
    print(f"\nPlatt on all of {FIT_SET}: a = {a:.4f}, b = {b:.4f}")
    print(f"lowest PD - Platt {platt_min:.6f}, isotonic {isotonic_min:.6f}")
    print(f"isotonic steps: {len(staircase.X_thresholds_)}")
    print(f"chosen by the D-067 rule: {chosen}")
    for name, table in checks.items():
        statistic, chance = hosmer_lemeshow(table)
        print(f"\n{FIT_SET} bands, {name} (band 1 = riskiest)")
        print(table.round(4).to_string())
        print(f"Hosmer-Lemeshow {statistic:.2f}, chance by luck {chance:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
