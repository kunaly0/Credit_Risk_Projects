# Decision index

One line per entry in [DECISIONS.md](DECISIONS.md). The context, rejected
options and costs are in each entry. D-004, D-007, D-009 and D-012 were
removed on 2026-10-13 and D-019 was never used, so they are not listed.

## Project 0 - data foundation

| Decision | Date | What was decided | Status |
|---|---|---|---|
| D-001 | 2026-08-20 | Six vintages (2005-2008, 2012, 2017) to cover the boom, the crisis, post-crisis tightening and a calm year | In force |
| D-002 | 2026-08-21 | Build on the Freddie Mac sample files; validate the finished pipeline on the standard files | In force; volumes corrected by D-025, standard load deferred (D-035) |
| D-003 | 2026-08-21 | SHA-256 checksum for every raw archive; the raw layer is never modified, extracted in place or deleted | In force |
| D-005 | 2026-08-21 | Incident: the FRED API key was pasted into a chat; no credential goes anywhere outside .env | Closed 2026-10-01 (key replaced) |
| D-006 | 2026-08-21 | Control failure: secret scanning was installed but never switched on; config written and hook installed | Closed |
| D-008 | 2026-08-22 | The live artifact is a public Streamlit app reading cloud PostgreSQL (Neon), not Power BI Service | In force |
| D-010 | 2026-08-22 | Packages recorded as installed were missing; installed and requirements rebuilt | Closed |
| D-011 | 2026-08-23 | Measured: Neon loads about 1,335 rows a second, so bulk data stays in local PostgreSQL | Measurement |
| D-013 | 2026-08-23 | The Neon credential lives in Streamlit Cloud's secrets store, never in the repo | In force |
| D-014 | 2026-08-23 | Test passed: the Streamlit app read from Neon at a public URL, end to end | Measurement |
| D-015 | 2026-08-23 | Measured: 8.2 GB of archives extract to 62.8 GB | Measurement |
| D-016 | 2026-08-23 | The performance file has 34 fields against the guide's 32; checked against the file layout | Closed 2026-08-24 |
| D-017 | 2026-08-23 | Measured: COPY speed; the first figure measured the memory cache, not the disk, and was dropped | Measurement; resolved in D-035 |
| D-018 | 2026-08-23 | Stale environment notes removed from the project documentation (recorded late) | Closed |
| D-020 | 2026-08-24 | A loan's vintage comes from its source file, not its first payment date | In force |
| D-021 | 2026-08-30 | Incident: a byte-order mark in a SQL file silently dropped one partition | Closed |
| D-022 | 2026-08-30 | Fact partitions on the D: disk, dimension tables on C: | Superseded by D-047 |
| D-023 | 2026-08-30 | Fact table partitioned by vintage quarter: 24 partitions | In force |
| D-024 | 2026-08-30 | Star schema: three dimension tables and one partitioned fact table | In force |
| D-025 | 2026-08-30 | Volume figures in D-002 replaced with measured counts; the decision stands | Correction |
| D-026 | 2026-09-01 | Dates parsed in Python, because PostgreSQL read YYYYMM as the wrong date | In force |
| D-027 | 2026-09-01 | Sign checks removed from money flows, kept on balances | In force |
| D-028 | 2026-09-02 | Loan IDs must be exactly 12 characters, checked in Python as well as SQL | In force |
| D-029 | 2026-09-03 | The loader writes rows with psycopg's COPY write_row, not a hand-built text stream | In force |
| D-030 | 2026-09-10 | Sentinel '7' set to NULL on property_valuation_method, kept as a value on the MI cancellation indicator | In force |
| D-031 | 2026-09-10 | months_to_maturity floor relaxed from 0 to -12 | Superseded by D-034 |
| D-032 | 2026-09-10 | Interest rates above 30 set to NULL and counted; the rest of the row loads | In force |
| D-033 | 2026-09-10 | Rows from vintages outside the six are rejected and counted | In force |
| D-034 | 2026-09-11 | months_to_maturity check dropped; negative values counted instead | In force |
| D-035 | 2026-09-11 | Loading the standard dataset is feasible but deferred | Deferred |
| D-036 | 2026-09-14 | Missing-data method: each field kept as a category, imputed or excluded, with evidence | In force; DTI part superseded by D-061 and D-062 |
| D-037 | 2026-09-15 | dq_results table: long format, surrogate key, duplicate guard on the natural key | In force |
| D-038 | 2026-09-17 | The DQ runner keeps its own copy of get_connection instead of importing the loader's | In force |
| D-039 | 2026-09-17 | Disk sleep turned off on D: to stop read failures | Did not stop them; superseded by D-047 |
| D-040 | 2026-09-17 | black, ruff and detect-secrets hooks run through python -m | In force |
| D-041 | 2026-09-24 | Macro tables keep the latest revised figures and the date pulled, not past versions | In force |
| D-042 | 2026-09-26 | State unemployment and house prices in a separate table, dim_macro_state | In force |
| D-043 | 2026-09-26 | Quarterly series repeated across their three months; the weekly mortgage rate averaged by month | In force |
| D-044 | 2026-09-26 | Two macro CHECK rules corrected because they blocked real values | In force |
| D-045 | 2026-09-28 | Macro gaps left as NULL or missing rows, never filled | In force |
| D-046 | 2026-09-30 | Which FRED series feed the macro tables, and why (recorded late) | In force |
| D-047 | 2026-09-30 | Fact partitions moved from D: to C: after repeated read failures; raw files kept on both disks | In force |
| D-048 | 2026-10-01 | A fresh build runs every numbered SQL file in order; earlier files are edited only to keep that working | In force |
| D-049 | 2026-10-05 | Project 0 closed with two stated exceptions and a list of deferrals | Closed |

## Project 1 - probability of default scorecard

| Decision | Date | What was decided | Status |
|---|---|---|---|
| D-050 | 2026-10-08 | Default = 90+ days past due, repossession, a sale at a loss or a modification | In force |
| D-051 | 2026-10-08 | Each loan is watched for 24 months from its first payment | In force |
| D-052 | 2026-10-08 | Paid-off loans kept as non-defaults; buybacks excluded | In force |
| D-053 | 2026-10-10 | Loans not seen from their first payment excluded (15,437) | In force |
| D-054 | 2026-10-10 | No COVID adjustment needed under the 24-month window | In force |
| D-055 | 2026-10-13 | The first scorecard uses only facts known when the loan was made; no macro inputs | In force |
| D-056 | 2026-10-15 | 2017 sealed as the out-of-time test; 2005-2012 split 60/20/20 into train, validation and test | In force |
| D-057 | 2026-10-16 | Only origination fields can be features; year markers excluded | In force |
| D-058 | 2026-10-29 | Rate spread uses the market rate 3 months before first payment, the rate-lock month | In force; month capped 2026-11-02 |
| D-059 | 2026-10-30 | Loans of 180 months or less are compared with the 15-year market rate, longer loans with the 30-year | In force |
| D-060 | 2026-11-05 | Five fields left out of the feature list; location comes from property_state | In force |
| D-061 | 2026-11-05 | Missing values get their own bin only at 5% or more of train; smaller gaps filled with train values | In force |
| D-062 | 2026-11-06 | HARP refinances out of scope (19,203 loans); channel as retail vs third party | In force |
| D-063 | 2026-11-08 | Binning rules and the nine binned features | In force |
| D-064 | 2026-11-18 | Mortgage insurance dropped; 8 features in the model | In force |
| D-065 | 2026-11-18 | Score scale: 600 points at 50:1 odds, 20 points to double the odds | In force |
| D-066 | 2026-11-22 | Scorecard frozen as pd_scorecard_v1; every later step scores from it | In force |
| D-067 | 2026-12-01 | Calibrator fitted on validation; Platt unless isotonic wins all 5 folds | In force |
| D-068 | 2026-12-02 | PD level kept at the 2005-2012 level; the 3.6 times gap on 2017 is reported, not fixed | In force |
| D-069 | 2026-12-04 | The demo app scores from an exact export of scorecard v1; a test checks it against the frozen model | In force |
