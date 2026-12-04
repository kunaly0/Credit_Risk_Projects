# Credit Risk Projects

[![CI](https://github.com/kunaly0/Credit_Risk_Projects/actions/workflows/ci.yml/badge.svg)](https://github.com/kunaly0/Credit_Risk_Projects/actions/workflows/ci.yml)

Before a bank can build a credit risk model, it needs loan data it can trust
and trace back to the source. This project builds that foundation for a
probability of default model: about 300,000 Freddie Mac mortgages and their 19.9 million monthly records, from six vintages covering pre-crisis, crisis, recovery and benign years, loaded into
PostgreSQL alongside FRED macroeconomic data, with data quality rules, an
audit trail and a log of every decision. One early lesson: Freddie Mac's own
user guide did not match the files I downloaded, which had three more fields
and loss and recovery amounts with their signs reversed, so every field was
checked against the data rather than the document.

| Project | Status |
|---|---|
| 0 - Data foundation: Freddie Mac loans and FRED macro data in PostgreSQL, with data quality rules and an audit trail | Complete, October 2026 |
| 1 - Probability of default scorecard | Complete, December 2026: target (S08), sample split and leakage audit (S09), WoE binning and IV (S10), scorecard (S11), discrimination (S12), calibration (S13), self-audit (S14). Monitoring and explainability are not built; see the self-audit |

## Try the scorecard

**[mortgage-pd-scorecard.streamlit.app](https://mortgage-pd-scorecard.streamlit.app)**:
enter a loan's eight facts and see its score, the points each one earns, the
raw and calibrated PD and the score band, next to the model's results and its
limits. It is a demo of the frozen scorecard v1, not a lending tool. The page
scores from an export of the frozen model, and a test on every push checks
that both give the same scores (D-069). A scheduled check opens the page
every 6 hours so it never sleeps.

![The scorecard demo](docs/images/streamlit_app.png)

## Project 0 at a glance

![Data quality dashboard](docs/images/dq_dashboard.png)

- **299,999 loans and 19,859,812 loan-months** from six Freddie Mac vintages
  (2005-2008, 2012, 2017), in a partitioned star schema and reconciled to the
  source files. The one missing loan is a 2009 loan found in the 2008 file and
  rejected on purpose.
- **20 data quality rules**, 8 of them run automatically with results stored
  in the database. Missing DTI jumps to 32-39% for 2012 loans; the cause is
  HARP refinances, which Freddie Mac publishes without a DTI.
- **FRED macro data** (unemployment, house prices, mortgage rates, GDP) at
  national and state level, with every loan month matched nationally.
- **An audit trail that can be checked**: every raw file has a SHA-256
  checksum, verified on two disks; every load writes an audit row, failed
  ones included; the database backup is tested by restoring it.
- **The full dataset (8.7 million loans) is downloaded and checksummed** but
  not loaded. Development uses Freddie Mac's sample; the full files are kept
  for out-of-sample validation in Project 1.

```mermaid
flowchart LR
    RAW["Raw files<br/>Freddie Mac zips, FRED JSON<br/>SHA-256 checked"] --> LOAD["Python loaders<br/>sentinels to NULL, dates parsed,<br/>out-of-scope rows rejected"]
    LOAD --> DB["PostgreSQL star schema<br/>dim_loan, fact_loan_performance,<br/>dim_vintage, dim_macro, dim_macro_state"]
    LOAD -. "every run" .-> AUD["load_audit"]
    DB --> DQ["DQ suite"] --> RES["dq_results"]
    DB --> VIEWS["summary views"] --> PBI["Power BI"]
    RES --> VIEWS
```

## Project 1 at a glance

![Calibration curve](docs/images/s13_calibration_curve.png)

- **Target:** a loan defaults if it is 90+ days late, sold at a loss or
  modified within 24 months of its first payment (D-050, D-051): 2.3% of
  the 265,433 loans in the model.
- **Sample:** 2005-2012 loans split 60/20/20 into train, validation and test;
  all of 2017 held back as an out-of-time test (D-056).
- **Scorecard:** 8 origination features as WoE, logistic regression, scaled to
  600 points at 50:1 odds with 20 points to double them.
- **Ranking:** Gini 0.70 on validation, 0.68 on test, 0.60 on 2017.
- **Calibration:** on test the PDs match the actual default rate (2.59%
  against 2.64%, no score band off by more than chance). On 2017, a calm
  year, they are 3.6 times too high: the order holds, the level moved with
  the economy (D-068).
- **Self-audit:** [six weaknesses](docs/self_audit.md) an outside reviewer
  would raise, from the loan types it fits to the monitoring it still needs.

## How the data is organised

| Table | One row per | Rows |
|---|---|---|
| dim_loan | loan | 299,999 |
| fact_loan_performance | loan per month, in 24 partitions by vintage | 19,859,812 |
| dim_vintage | origination quarter | 24 |
| dim_macro | month, national | 322 |
| dim_macro_state | state per month | 16,690 |
| load_audit, load_audit_field | load run, and field count per run | - |
| dq_results | rule measurement per DQ run | - |
| pd_target | loan: its Project 1 default label, or why it is left out | 299,999 |
| pd_sample_split | loan in the model: train, validation, test or oot | 265,433 |

The fact table's primary key includes `vintage_code` because PostgreSQL
requires the partition key in it. That alone would let one loan-month appear
under two vintages, so a DQ rule (R-08) checks it never does.

## Reproduce it

The data is not in this repo. You need the Freddie Mac sample files (free
download after registering with Freddie Mac), a FRED API key, PostgreSQL 15
or later and Python 3.13.

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # then fill in the database login, DATA_ROOT and FRED_API_KEY

createdb -h localhost -U postgres credit_risk
psql -h localhost -U postgres -d credit_risk -f sql/ops/build_all.sql
python -m scripts.load_sample --root <folder holding sample_2005/ to sample_2017/>
python src/macro/load_fred.py
python src/dq/run_dq_suite.py
psql -h localhost -U postgres -d credit_risk -f sql/model/build_pd_target.sql
psql -h localhost -U postgres -d credit_risk -f sql/model/build_pd_sample_split.sql
psql -h localhost -U postgres -d credit_risk -f sql/model/check_pd_sample.sql
python -m src.model.scorecard
python -m src.model.discrimination
python -m src.model.calibration
python -m src.model.calibration_report
python -m pytest
```

Then check the result: `sql/ops/table_row_counts.sql` for row counts,
`sql/dq/macro_coverage.sql` for macro coverage, and
`python scripts/verify_raw_checksums.py` for the raw files. A new FRED pull
returns the latest revised figures, so macro values can differ slightly from
mine (D-041). `src.model.scorecard` refits the scorecard on the train rows and
writes docs/s11_scorecard.csv. The scorecard used from S12 on is the frozen
copy in models/, built once by `src.model.freeze` (D-066);
`src.model.discrimination` scores all four sets from it and writes the S12
results. `src.model.calibration` compares Platt and isotonic on validation
(D-067); with `--freeze` it saves models/pd_calibrator_v1.json once, from a
committed state. `src.model.calibration_report` grades that calibrator on
validation, test and 2017 and writes the S13 results. All 86 tests should
pass; without the database, the 17 that need it are skipped.
To run the demo app: `pip install -r app/requirements.txt`, then
`streamlit run app/streamlit_app.py`. `python -m scripts.export_app_model`
rebuilds its scoring file from the frozen model and stops if the result
differs from the committed one.

## How it was built

The work ran in sections, S00 to S14, and commit messages start with the
section they belong to.

| Section | What it covered |
|---|---|
| S00 | Setup: repository, secret scanning, cloud database and deployment test, load speed measurements |
| S01 | Data dictionary for both Freddie Mac files, checked field by field against the data |
| S02 | Schema: star schema, 24 partitions, constraints |
| S03 | Loading: Python loader, sentinel handling, audit tables, reconciliation |
| S04 | Data quality: 18 rules (R-01 to R-18), the automated suite, missing-data methodology |
| S05 | SQL check against the loaded data (joins, window functions, CTEs). No code committed |
| S06 | Macro data: FRED national and state series, coverage check. Rules R-19 and R-20 cover the macro data |
| S07 | Governance: lineage, governance report, dashboard, backup, CI, this README |
| S08 | Project 1 target: what counts as a default, a 24-month window, which loans are left out (D-050 to D-054), the `pd_target` table, backup script |
| S09 | Project 1 sample: 2017 as the out-of-time test, which columns may be features, leakage audit (D-055 to D-057), the `pd_sample_split` table, two feature views and their checks |
| S10 | Project 1 features: field checks and missing values, a rate spread over the matching FRED market rate, HARP refinances out of scope, WoE binning and IV fitted on train, 9 features kept (D-058 to D-063) |
| S11 | Project 1 scorecard: preparation and binning moved into src/model and tested against S10, logistic regression on the WoE values with mortgage insurance dropped (D-064), points scaled to 600 at 50:1 odds with 20 points to double the odds (D-065), scoring code and tests |
| S12 | Project 1 discrimination: the fitted scorecard frozen as pd_scorecard_v1 (D-066), test and 2017 read once from the sealed view, KS, AUC and Gini for each set: Gini 0.70 on validation and 0.60 on 2017 |
| S13 | Project 1 calibration: Platt and isotonic fitted on validation and compared by 5-fold cross-validation under a rule set beforehand (D-067), Platt frozen as pd_calibrator_v1, checked with Brier, a binomial test per score band and Hosmer-Lemeshow. Fits on test; 3.6 times too high on 2017, level kept and the gap reported (D-068) |
| S14 | Project 1 self-audit: six weaknesses written as an outside model risk reviewer would - the loan types it fits, a crisis-heavy PD level, selection bias, no monitoring, approval gaps (reason codes, fair-lending test) and the calibrator rule. No change to the model |

## Documents

| Document | What it holds |
|---|---|
| [Decision log](docs/DECISIONS.md) | 64 decisions, including incidents and what changed because of them |
| [Decision index](docs/decisions_index.md) | One line per decision and whether it is still in force |
| [DQ rules](docs/dq_rules.md) | The 20 rules, their thresholds and results |
| [Lineage](docs/lineage.md) | From raw file to table, and what the lineage cannot show |
| [Governance report](docs/governance_report.md) | Controls tested, findings, open items, limitations |
| [Known defects](docs/known_defects.md) | Defects found, fixed and still open |
| [Data dictionaries](docs/data_dictionary_origination.md) | Every field, for [origination](docs/data_dictionary_origination.md) and [performance](docs/data_dictionary_performance.md) files |
| [Missing data](docs/missing_data_methodology.md) | How each field's gaps will be treated in Project 1 |
| [Leakage audit](docs/leakage_audit.md) | The Project 1 sample sets, which columns may be features, and the checks |
| [Backup](docs/postgres_backup.md) | How the database is backed up and the restore test |
| [Binning tables](docs/s10_binning_tables.csv) | The 9 WoE binnings fitted on train: bins, counts, WoE and IV |
| [Scorecard](docs/s11_scorecard.csv) | Points for every bin of the 8 model features |
| [Discrimination](docs/s12_discrimination.csv) | KS, AUC and Gini on train, validation, test and 2017 |
| [Score bands](docs/s12_band_tables.csv) | Loans and defaults per score band for each set, bands set on train |
| [Calibration](docs/s13_calibration.csv) | Average PD against the actual default rate, Brier and Hosmer-Lemeshow on validation, test and 2017 |
| [Calibration bands](docs/s13_calibration_bands.csv) | Expected and actual defaults per score band, with the binomial test, raw and calibrated PD |
| [Self-audit](docs/self_audit.md) | Project 1's weaknesses as an outside reviewer would see them, and what each needs |

## Repository layout

```text
config/       loader, FRED and model settings
dashboards/   Power BI file
docs/         the documents above, data dictionaries, provenance checksums
models/       the frozen scorecard pd_scorecard_v1 and its card, the calibrator pd_calibrator_v1
notebooks/    S10 feature analysis and S11 scorecard
scripts/      sample loader, checksum verification, database backup
sql/          numbered build files 01-19, plus dq/ (rule queries), ops/ (build, counts)
              and model/ (Project 1 tables and checks)
src/          etl/ (loader), macro/ (FRED), dq/ (DQ suite), model/ (Project 1 scorecard)
tests/        unit tests, run on every push; those needing the database skip there
```

Built with PostgreSQL 18, Python 3.13 (psycopg 3, pandas, optbinning, statsmodels, scikit-learn), Power BI Desktop and
GitHub Actions.

The larger Python files were written with AI help from my decisions and reviewed by me.

## Licence

MIT
