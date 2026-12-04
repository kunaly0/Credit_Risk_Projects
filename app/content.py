"""Words and fixed facts for the demo app. Numbers come from the repo's docs.

Kept apart from streamlit_app.py so the page code stays about layout.
"""

from __future__ import annotations

REPO_URL = "https://github.com/kunaly0/Credit_Risk_Projects"
LINKEDIN_URL = "https://www.linkedin.com/in/kunall-yadav"

LABELS = {
    "credit_score": "Credit score",
    "original_ltv": "Loan-to-value",
    "rate_spread": "Rate spread",
    "original_dti_ratio": "Debt-to-income",
    "number_of_borrowers": "Borrowers",
    "loan_term": "Loan term",
    "property_state": "State",
    "channel": "Channel",
}

FEATURE_NOTES = {
    "credit_score": "The borrower's credit score when the loan was made. Higher "
    "scores earned more points in every bin.",
    "original_ltv": "The loan as a share of the home's value. Less of the "
    "borrower's own money in the home means more risk.",
    "rate_spread": "The loan's interest rate minus the average market rate for "
    "the same term in the month the rate was locked. A lender "
    "charges more when it sees more risk, so a wide spread costs points.",
    "original_dti_ratio": "Monthly debt payments as a share of income. Freddie "
    "Mac leaves any DTI above 65% blank.",
    "number_of_borrowers": "Two incomes on one loan default less often than one.",
    "loan_term": "Shorter loans pay down faster, so they default less.",
    "property_state": "States are grouped by how their train loans defaulted. "
    "States hit hardest by the 2008 crash (Florida, Nevada, Arizona) sit in the "
    "riskiest group. The state may stand in for race; that is untested "
    "(see Its limits, number 5).",
    "channel": "Retail loans came straight from the lender; broker, "
    "correspondent and unspecified third-party loans are scored as one group.",
}

CHANNELS = {
    "R": "Retail",
    "B": "Broker",
    "C": "Correspondent",
    "T": "Third party, not specified",
}

STATES = {
    "AK": "Alaska", "AL": "Alabama", "AR": "Arkansas", "AZ": "Arizona",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut",
    "DC": "District of Columbia", "DE": "Delaware", "FL": "Florida",
    "GA": "Georgia", "GU": "Guam", "HI": "Hawaii", "IA": "Iowa", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "KS": "Kansas", "KY": "Kentucky",
    "LA": "Louisiana", "MA": "Massachusetts", "MD": "Maryland", "ME": "Maine",
    "MI": "Michigan", "MN": "Minnesota", "MO": "Missouri", "MS": "Mississippi",
    "MT": "Montana", "NC": "North Carolina", "ND": "North Dakota",
    "NE": "Nebraska", "NH": "New Hampshire", "NJ": "New Jersey",
    "NM": "New Mexico", "NV": "Nevada", "NY": "New York", "OH": "Ohio",
    "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "PR": "Puerto Rico",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
    "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VA": "Virginia",
    "VI": "U.S. Virgin Islands", "VT": "Vermont", "WA": "Washington",
    "WI": "Wisconsin", "WV": "West Virginia", "WY": "Wyoming",
}  # fmt: skip

# Made-up borrowers for a quick start. "Typical" is the loan scored by hand
# in tests/test_app_scoring.py.
EXAMPLES = {
    "Low risk": {
        "credit_score": 800, "original_ltv": 60, "rate_spread": -0.40,
        "original_dti_ratio": 20, "number_of_borrowers": 2, "loan_term": 180,
        "property_state": "PA", "channel": "R",
    },
    "Typical": {
        "credit_score": 745, "original_ltv": 80, "rate_spread": 0.20,
        "original_dti_ratio": 36, "number_of_borrowers": 2, "loan_term": 360,
        "property_state": "CA", "channel": "R",
    },
    "High risk": {
        "credit_score": 640, "original_ltv": 95, "rate_spread": 0.60,
        "original_dti_ratio": 48, "number_of_borrowers": 1, "loan_term": 360,
        "property_state": "FL", "channel": "B",
    },
}  # fmt: skip

# Default rate within 24 months by vintage, all sample loans, before any
# exclusions - the sizing query in D-051.
VINTAGE_DEFAULT_RATES = {
    "2005": 0.011,
    "2006": 0.020,
    "2007": 0.050,
    "2008": 0.041,
    "2012": 0.006,
    "2017": 0.008,
}

SPLIT = [
    ("Train", "2005-2012, 60%", 131_366, 0.0263, "Fits the bins and the model"),
    ("Validation", "2005-2012, 20%", 43_790, 0.0263, "Choices, and the calibrator"),
    ("Test", "2005-2012, 20%", 43_793, 0.0264, "Graded once, on the frozen model"),
    ("Out of time", "2017, all", 46_484, 0.0080, "Graded once: a later, calm year"),
]

LIMITS = [
    (
        "Only one kind of loan",
        "Built on Freddie Mac's Standard Dataset: fixed-rate, fully documented "
        "home loans under the conforming limit, HARP refinances left out. On a "
        "no-doc loan nobody checks the stated income, so DTI looks better than "
        "it is and the PD comes out too low.",
        "Use it only on the same kind of loan, or build and test one on the "
        "lender's own loans of each type.",
    ),
    (
        "A crisis-heavy PD level",
        "Four of the five training years (2005-2008) met the crash inside the "
        "24-month window. On 2017 loans the average PD was 2.90% against 0.80% "
        "actual: the order holds (AUC 0.798), the level moved. The level was "
        "not re-set on 2017, which was kept aside as an untouched check.",
        "A point-in-time adjustment with macro data (the IFRS 9 project).",
    ),
    (
        "Selection bias",
        "The data holds only loans a lender approved and Freddie Mac bought. "
        "The few low-score loans in it were approved for a reason, so for a "
        "typical low-score applicant the PD is likely too low.",
        "Reject inference, which needs rejected applications. Freddie Mac "
        "data has none.",
    ),
    (
        "No monitoring",
        "Blanks are filled with train medians without an alarm: a blank DTI "
        "becomes 35, though Freddie Mac writes any DTI above 65% as blank. No "
        "PSI or CSI. The only alarm would be defaults, up to 24 months later.",
        "Monthly PSI on the score bands, CSI on each input, and a count of "
        "filled blanks with a limit that triggers review.",
    ),
    (
        "No reason codes, fairness untested",
        "A declined borrower must be told the main reasons, and the scorecard "
        "has no reason codes. The state input may act as a proxy for race; "
        "not tested, because the data has no race field.",
        "Reason codes from the points each input costs a borrower, and a "
        "fair-lending test on data that includes race.",
    ),
    (
        "The calibrator rule had no 'keep raw' option",
        "The rule chose between Platt and isotonic only. On validation, raw "
        "Brier 0.023674 was a touch better than Platt's 0.023678. Platt stays: "
        "switching after seeing results would be choosing on results.",
        "The next version's rule keeps the raw PD unless a method beats it.",
    ),
]
