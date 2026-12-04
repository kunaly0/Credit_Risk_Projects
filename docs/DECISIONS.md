# Decision Log - Credit Risk Portfolio

Record of non-obvious decisions about the data and the models, with the
reasoning and the date. An entry is added only when a choice changes the
data, a model, or how a result should be read.

**Conventions**
- What an entry decided is never rewritten. Corrections, outcomes and
  follow-ups are added under the entry as dated blocks. A changed decision
  gets a new entry marked `SUPERSEDES D-0XX`.
- Each entry records what was decided, what else was considered, why this
  option won, and what it costs.
- Mistakes, incidents and control failures are logged here too.
- D-001 to D-035 use older layouts. From D-036, entries use plain aligned
  labels (Context, Decision, Rejected, Cost).
- Edited 2026-10-01: dashes, arrows and other special characters in older
  entries replaced with plain ASCII, wording unchanged.
- Edited 2026-10-13: D-004, D-007, D-009 and D-012 removed. They recorded
  tool and account setup, not choices about the data or the models. D-008,
  D-014 and D-049 trimmed to match. Numbers are never reused, so those four
  stay empty. The earlier text is in git history.
- Edited 2026-10-19: the planned sections S10 (data exploration) and S11
  (binning) became one section, S10, so every later section moved down one
  number. Section numbers in the entries were updated to match; no decision
  changed. The earlier text is in git history.

---

### D-001 | 2026-08-20 | Vintage selection: 2005, 2006, 2007, 2008, 2012, 2017

**Context:** Freddie Mac Single Family Loan Performance covers 1999-present.
Full history is not required; regime coverage is.

**Decision:** Six vintages, selected to span four distinct credit regimes -
bubble-era underwriting (2005-2007), crisis (2008), post-crisis tightening
(2012), benign (2017).

**Alternatives considered:**
- *All available years* - large ETL and query cost, no additional regime
  information, materially slower iteration.
- *Adding 2009-2011* - near-duplicates of 2008 and 2012 in underwriting
  regime. New rows, no new story.
- *Pre-2005 vintages* - genuinely a fifth regime, but the dataset appears to
  include 15- and 20-year fixed-rate product only from 1 Jan 2005 onward.
  Comparing a 2002 cohort to a 2012 cohort would confound product-mix change
  with credit risk. **Unverified - confirm in the User Guide before revisiting.**

**Rationale:** Regime coverage over raw volume. More data is not more signal.

**Revisit if:** OOT validation shows insufficient recent data, or User Guide
disproves the pre-2005 product-mix concern.

---

### D-002 | 2026-08-21 | Develop on sample, validate on standard

**Decision:** Use Freddie Mac sample files for all development and iteration;
run the finished pipeline against the standard files for final validation.

**Measured basis:** Sample ~ 300 MB compressed across six vintages; standard
~ 8.2 GB. Ratio ~ 27x.

**Rationale:** S10 (WoE binning) will run hundreds of iterations. Iteration
speed is the binding constraint during development, not data volume.

**OPEN ITEM - CLOSED 2026-08-23:** Sampling methodology confirmed from
Freddie Mac General User Guide (Jan 2026). The sample dataset is a **simple
random sample of 50,000 loans from each full vintage year**, with a
proportionate number from each partial vintage year, containing the same
loan-level fields as the full Dataset.

Critically, this samples **loans, not rows** - each sampled loan retains its
complete monthly performance history. No truncation of performance windows.

Scale: 50,000 x 6 vintages ~ 300,000 loans, versus ~4-5 million in the
standard files (~15x reduction) with a documented, defensible selection
mechanism.

**Revisit if:** Sample proves non-representative on default rate or key
covariate distributions.

---

### D-003 | 2026-08-21 | Provenance controls on the raw data layer

**Decision:** SHA-256 checksum recorded for every source archive at
acquisition. Raw layer immutable - archives are never modified, extracted in
place, or deleted. All extraction and transformation occurs in a separate
working layer.

**Implementation:**
- `D:\Datasets\Raw\<source>\` - archives as received, plus
  `docs\provenance\` holding the checksum CSV
- `D:\Datasets\Working\<source>\` - extracted files
- Checksum CSVs also committed to `docs/provenance/` in the repo, so they are
  timestamped and tamper-evident under version control

**Provenance quality differs by source:**
- *Freddie Mac* - vendor-published, institutional distribution channel,
  official User Guide and file layout obtained. Strong provenance.
- *LendingClub* - obtained via Kaggle mirror, not from the originator
  (LendingClub ceased publishing this data). Source URL: **[FILL IN]**
  Downloaded 2026-08-21. Archive was named `archive (1).zip` by the browser
  and renamed to `lendingclub_accepted_rejected_2007_2018.zip`; hash verified
  unchanged after rename. **Third-party provenance - any accompanying data
  dictionary is community-maintained and must be validated against the actual
  data in S01, not trusted.**

**Rationale:** A hash proves a file has not changed since acquisition. It does
not prove what was acquired. Provenance requires source *and* integrity.

---

### D-005 | 2026-08-21 | INCIDENT: FRED API key exposed

**What happened:** FRED API key pasted into a chat window during setup.

**Severity assessment:** Low. The key is read-only, grants access only to
public economic time series available without an account, carries no billing
relationship, and reaches no other system. Realistic worst case is rate-limit
consumption.

**Action taken:** Regeneration attempted; no regeneration option located in
the FRED account interface. Exposure accepted and monitored.

**Control change:** No credential of any kind - key, token, password, or
connection string - is pasted anywhere outside `.env`. This applies
especially to the Neon connection string created on Day 2, which contains
username, password, host and database in a single line.

**Note for future reference:** In a professional environment the correct
response to credential exposure is to report it, not to self-assess severity.
The person who exposed a credential is the worst-placed person to judge how
serious it was.

Outcome   2026-10-01. A new key was requested, .env switched to it,
          and it was tested with one UNRATE request. The old key was
          deleted from the account. Data already pulled is unaffected:
          the key only authenticates requests and is never saved in the
          raw files or logs.

---

### D-006 | 2026-08-21 | CONTROL FAILURE: pre-commit hooks never operational

**Found:** `pre-commit` and `detect-secrets` were installed as Python packages
and recorded in the environment notes as configured. In fact
`.pre-commit-config.yaml` did not exist and the git hook had never been
installed. Every commit made to this repository prior to today ran with
**no secret scanning whatsoever.**

**How it surfaced:** A commit produced no hook output. Silence was noticed and
investigated rather than assumed to mean "passed."

**Root cause:** Package installation mistaken for control implementation.
Three distinct steps were required - install the package, write the config,
install the git hook - and only the first was done.

**Impact:** Low in practice. A baseline scan confirmed no credentials had been
committed. Would have been severe had `.env` been created before detection -
`.env` containing the Neon connection string is scheduled for Day 2.

**Remediation:** Config written covering trailing-whitespace, end-of-file,
YAML/TOML validation, merge-conflict detection, private-key detection,
large-file blocking (5 MB ceiling), black, ruff, and detect-secrets with a
reviewed baseline. Hook installed and verified by forced run across all files.

**Secondary issue during remediation:** The baseline file was initially
unreadable because PowerShell 5.1's `>` redirect writes UTF-16 while
`detect-secrets` expects UTF-8 JSON. Regenerated via `cmd /c` to bypass
PowerShell's re-encoding. **Carry into S03:** text encoding must be an
explicit parameter in the ETL loader, not an inherited default. The Freddie
Mac files are Windows-encoded pipe-delimited text and will fail silently on
mismatch - typically as a BOM fused to the first column name, producing
zero-row joins against SQL that is otherwise correct.

**Lesson:** Verify that controls *operate*. Do not infer operation from
installation. A control believed to be working but not working is more
dangerous than no control, because it removes vigilance without providing
protection.

### D-008 | 2026-08-22 | Streamlit adopted as primary live artifact

**Decision:** The Project 1 live-artifact requirement is met by a public
Streamlit app reading from cloud PostgreSQL (Neon), not a Power BI report
published to Power BI Service.

**Trigger:** Power BI Service publishes only from a work (organisational)
account, and none is available to this project.

**Consequence:** Streamlit connects to Postgres directly through a Python
driver, so scheduled refresh needs no Power BI gateway.

**Retained:** Power BI Desktop for dashboard development - data model,
relationships, DAX, KPI design. Only publishing is lost. The monthly PSI/CSI
monitoring script (S17) is unaffected; it writes to a Postgres table either
way.

**Lost:** A Power BI Service link.

**Deviation from the original plan:** the stretch-goal cut order (CI, Docker,
Streamlit, FastAPI, with Power BI Service never cut) assumed Power BI Service
was available. It is not, so Streamlit moves from stretch goal to primary live
artifact.

**Revisit if:** a work account becomes available. Publishing an existing
`.pbix` is then a short job.

---

### D-010 | 2026-08-22 | Environment audit - documented packages not installed
**Found:** `python-dotenv`, `seaborn`, `optbinning`, `imbalanced-learn`,
`jupyterlab`, `ipykernel` recorded as installed but absent. Third instance
this week of documentation describing intent rather than verified state
(see D-006).
**Remediation:** Installed; `requirements.txt` regenerated from `pip freeze`
so the manifest reflects actual environment with pinned versions.
**Lesson:** Verify state, don't trust records of intent.

### D-011 | 2026-08-23 | Measured: Neon write throughput ~1,335 rows/sec
**Measurement:** 10,000-row COPY to Neon completed in 7.49s. Includes
probable cold-start (free-tier auto-suspend). Local Postgres expected
50-200k rows/sec.
**Implication:** Bulk loading Freddie Mac to Neon is not viable - tens of
millions of rows would take hours. Confirms the two-database architecture:
local Postgres as development warehouse, Neon as serving layer holding only
scored outputs, monitoring tables and dashboard aggregates.
**Revisit if:** Serving-layer tables exceed ~500k rows.

### D-013 | 2026-08-23 | Streamlit Cloud holds the Neon credential

**Decision:** `NEON_DATABASE_URL` stored in Streamlit Cloud's secrets manager.
Encrypted at rest, outside the repository, absent from source code, not
visible to app viewers.

**Current scope:** Synthetic test data only. No real or sensitive data.

**Required before production (S22):** Create a dedicated **read-only**
PostgreSQL role for the deployed application. The `neondb_owner` credential
currently in use has write and DDL privileges that a read-only dashboard has
no need for. Least privilege - a deployed service should hold the minimum
rights required to function.

**Related control note:** Variable name case must match exactly across `.env`,
Streamlit secrets, and `os.getenv()` / `st.secrets[]` calls. Windows resolves
environment variables case-insensitively; Linux does not. A case mismatch
works locally and fails only on deployment.

---

### D-014 | 2026-08-23 | S00 Day 3 PASSED - live artifact path proven

**Test:** Streamlit application deployed to Streamlit Community Cloud, reading
`test_loan_sample` from Neon PostgreSQL. Public URL, verified accessible
externally on a device outside the local network.

**Result:** PASS. Full path confirmed end to end - local Python -> GitHub ->
Streamlit Cloud -> Neon, with the credential held in a managed secrets store
and never present in the repository.

**Validates D-008.** Streamlit as primary live artifact is no longer an
untested contingency adopted under pressure; it is a proven deployment path.

**Deployment issue encountered and resolved:** Initial build failed. Root
cause - `requirements.txt` generated by `pip freeze` listed ~50 packages
comprising the entire local environment, including development tools
(pytest, black, ruff, pre-commit) and packages requiring compilation on
Linux. The application imports four. Replaced with a scoped
`streamlit_app/requirements.txt`.

**Lesson:** A requirements file declares what an application *needs*, not what
a developer happens to have installed. `pip freeze` conflates environment with
dependency, ships development tooling to production, and breaks across
platforms.

### D-015 | 2026-08-23 | Measured: data volume 7.7x larger than compressed size

**Measurement:** 48 extracted files total **62.78 GB** uncompressed, from
8.2 GB of archives. `perf_2005Q1.txt` alone holds **27,132,644 rows** in
2.87 GB. Extrapolated: ~4-5M loans, ~550-600M performance rows across six
vintages.

**Disk read speed:** 27M rows in 27.2s (~1M rows/sec). I/O is not the
bottleneck; Postgres write throughput and index build will be.

**Finding:** Postgres `data_directory` is on `C:` with 127.5 GB free.
Estimated storage requirement 100-150 GB. Insufficient margin, and filling
the system drive risks OS instability.

**Remediation:** Tablespace `credit_risk_ts` created on `D:`
(227 GB free). Bulk tables to be placed there; system catalogs remain on `C:`.
Chosen over relocating the data directory - narrower, reversible, lower risk.

**Open item for S02:** A 2005 loan carries ~240 monthly performance records.
A 24-month PD performance window needs a fraction of that. Filtering during
load rather than after may reduce volume substantially. Weighed against
Project 4 (lifetime PD) and Project 1 (roll-rate/migration) needing longer
histories. **Decide deliberately in S02, not by default.**

### D-016 | 2026-08-23 | CLOSED 2026-08-24: performance file layout does not reconcile
**Guide (Jan 2026):** 32 columns. **File (Aug 2026 download):** 34 fields +
trailing delimiter, consistent across 2,000 sampled lines.
**Likely cause:** guide predates the release; document states it is updated
as the dataset is modified.
**To close in S01:** check `file_layout.xlsx` (linked in guide footnote 6)
and SFLLD Release Notes.
**BLOCKS S02 DDL.** Does not block Day 5 throughput measurement - staging
table is untyped TEXT and does not encode column meaning.

**Resolution:** Root cause is Freddie Mac Release 47 (effective July 2026,
one month before download), which added 3 fields to the Monthly
Performance Data File: MI Cancellation Indicator (33) and Servicer Name
(34), both moved in from the Origination file, plus a genuinely new field,
Bankruptcy Cramdown Costs (35). The Jan 2026 guide in project knowledge
predates Release 47 and documents the pre-Release-47 32-field layout.
`perf_YYYYQn.txt` naming on the downloaded files confirms they are already
on the Release 47 layout.

Original "34 fields + trailing delimiter" framing was a misread. Verified
against `perf_2005Q1.txt` (2 raw rows, incl. a Zero Balance Code 01
termination): all 35 positions map correctly to documented fields with
semantically consistent values (servicer name, interest rate, ELTV all
check out). Position 35 was empty in both sampled rows - bankruptcy
cramdowns are rare - which reads identically to a trailing delimiter
unless the field is already known to exist from documentation.

Also surfaced, folded into the S01 data dictionary: sign convention flip
on all loss/recovery fields (recoveries/gains now negative, expenses/
losses now positive - reverse of pre-Release-47), and Current Loan
Delinquency Status now a zero-padded 2-digit string capped at 99 ("XX" =
not available), not a plain int.

Sources: docs/provenance/release_notes.pdf, docs/provenance/
disclosure-changes-summary.pdf (freddiemac.com/fmac-resources/research/pdf/).

### D-017 | 2026-08-23 | Measured: COPY throughput - and a benchmarking error

**Pass 1:** 10,000,000 rows in 45.6s = 219,255 rows/sec. **This figure is
invalid.** 1.19 GB fits within Windows' RAM write cache (15.7 GB total), so
the measurement captured memory speed, not disk.

**Pass 2 (27.1M rows, ~3.2 GB):** collapsed to ~1 MB/sec (~8,000 rows/sec)
once writes exceeded cache. Aborted.

**Root cause - hardware, confirmed via Task Manager:**
- Disk 0 (`D:` `E:` `G:`) = **ST1000LM035, 5400 RPM HDD**, 932 GB
- Disk 1 (`C:`) = **Samsung PM991a NVMe SSD**, 239 GB
- Both idle at 0% with no load - no background contention.

Source files and the `credit_risk_ts` tablespace are **both on the HDD**, so
the load was reading and writing the same mechanical platter concurrently.

**Methodological lesson:** a benchmark small enough to fit in RAM measures
RAM. Sustained throughput must be measured beyond cache size. The pass-1
number should have been challenged as implausible rather than recorded.

**Reopens D-015 tablespace decision.** Capacity favours `D:` (227 GB vs
127.5 GB); performance strongly favours `C:` (NVMe, and no read/write
contention with source files). **Decide in S02**, jointly with the
performance-window filtering decision - filtering may reduce the footprint
enough to fit on `C:` and remove the trade-off entirely.

**Viability unchanged:** 63 GB -> ~72 GB in Postgres is achievable on either
drive. This is a time-budget question, not a capacity question.

### D-018 | 2026-08-23 | Stale environment documentation removed
**Recorded late (2026-09-26).** Drafted at S00 close but never pasted into
this file. Found in S06 from the gap between D-017 and D-020; git history
shows D-018 was never committed. Text below is the S00 draft, unchanged,
plus a status line.
**Found:** Project knowledge document described pre-S00 state (empty data
folders, no .env, packages that were absent). Fourth instance of
documentation recording intent rather than verified state (D-006, D-010).
**Action:** Replaced with a current environment document. Blueprint moved
to `docs/PHASE1_BLUEPRINT.md` as the authoritative version.
**Control:** Environment documentation is refreshed at every section close,
alongside the Section Pack and DECISIONS.md entries.
**Status (2026-09-26):** docs/PHASE1_BLUEPRINT.md confirmed present. Whether
the section-close refresh has actually happened since S00 is not verified -
check in the S07 governance report.

### D-019 | S00 | Number not used
**Recorded 2026-09-26.** Floated during the D-016 discussion in S00; the
resolution was folded into D-016 instead, so no D-019 decision exists.
Number retired, never reused.

### D-020 | 2026-08-24 | Vintage assignment: use file, not date field

Sample origination First Payment Date extends years past nominal vintage
(e.g. 2005-vintage loans showing 2011 dates) - confirmed as expected: this
field is overwritten to the modification's first payment date for modified
loans, not the original. Vintage must be determined by source file/quarter
(sample_YYYY, orig_YYYYQn.txt), never by filtering on this field.

### D-021 | 2026-08-30 | INCIDENT: UTF-8 BOM silently dropped one partition

**What happened:** `sql/03_create_partitions.sql` was written with
`Out-File -Encoding utf8`, which prepends a UTF-8 BOM (`EF BB BF`). The BOM sat
in front of the file's first `--`, so line 1 became invalid SQL. psql read
forward to the first semicolon - at the end of the 2005Q1 statement - and
rejected the header block and that first CREATE TABLE together. 23 partitions
created instead of 24; 2005Q1 absent.

**How it was found:** the partition list in `\d+` began at 2005Q2.
`Format-Hex` then confirmed the leading `EF BB BF`. psql had printed the
syntax error on first run; it scrolled past among 24 success lines and went
unread.

**Relationship to D-006:** D-006 recorded that PowerShell's `>` writes UTF-16.
Too narrow. This used `Out-File` and a BOM - different cmdlet, different
artefact, not covered. General rule: any tool writing a file for psql can
introduce an encoding surprise; verify from bytes before running.

**Control changes:**
1. Verify tooling-written `.sql` files with
   `Format-Hex <file> | Select-Object -First 1` before execution.
2. Verify object counts by query, not by reading a list:
   `SELECT count(*) FROM pg_inherits WHERE inhparent = '<table>'::regclass;`

**Why this matters more than it looks:** nothing about the database appeared
wrong. The schema was valid and every query would have worked. 2005Q1 rows
would have failed at load in S03, weeks later, with no obvious link to this
cause.

### D-022 | 2026-08-30 | Storage placement: fact partitions on credit_risk_ts (D:)
**CLOSES D-015 and D-017**

**Decision:** All 24 `fact_loan_performance` partitions created with an
explicit `TABLESPACE credit_risk_ts` clause, on D: (5400 RPM HDD, 227 GB free).
The three dimension tables remain on `pg_default`, which sits on C: (NVMe SSD,
127.5 GB free). The database is therefore already split - dimensions on fast
storage, the large fact table on capacious storage.

**Alternatives considered:**
- *All partitions on C: (`pg_default`)* - NVMe, materially faster. Sample data
  is ~3 GB and fits trivially. Standard is ~100 GB against 127.5 GB free,
  which leaves no headroom for the temporary sort space an index build needs.
- *Split now - some partitions on each drive* - possible, since PostgreSQL
  assigns tablespaces per partition. Rejected as premature: there is no data
  loaded yet, so there is no evidence about which partitions are hot.

**Why D: won:** measurement consistency, not capacity. Sample and standard
data both live on D:. Putting the sample load on C: would mean every
throughput figure measured during development said nothing about the standard
load that follows. Same storage, comparable numbers.

**Cost accepted:** speed. D-017 measured the HDD collapsing to ~8,000 rows/sec
once writes exceeded the RAM cache. The S03 load will be slower than it would
be on the NVMe, and this was chosen deliberately.

**Revisit if:** the S03 sample load throughput on D: proves unworkable. The
remedy is `ALTER TABLE <partition> SET TABLESPACE pg_default` on the
partitions that need speed - the choice is reversible per partition, which is
why deciding now costs little.

### D-023 | 2026-08-30 | Fact table partitioned by vintage, 24 quarterly partitions

**Decision:** `fact_loan_performance` is `PARTITION BY LIST (vintage_code)`,
with 24 partitions - one per quarter across the six D-001 vintages.

**Alternatives considered:**
- *Partition by `monthly_reporting_period`* - would make cross-sectional
  queries ("what happened in March 2008") fast, but scatters each loan's
  performance history across every month it was alive. A 2005 loan would span
  ~15 yearly chunks.
- *6 partitions, one per vintage year* instead of 24 quarterly ones - fewer
  objects to manage, but a coarser unit of reload.

**Why vintage won:** the workload is loan-level and longitudinal. Default
definition (S08), roll rates and migration (S15), and lifetime PD (Project 4)
all follow individual loans through time. A loan belongs to exactly one
vintage, so partitioning on vintage keeps its entire monthly history inside a
single partition. It also aligns partition boundaries with the vintage-based
out-of-time train/test split planned for S09.

**Why 24 rather than 6:** the partition then maps 1:1 onto a source file. A
bad load is fixed by dropping one partition and reloading one file, rather
than reloading four files to correct one quarter. Reconciliation in S03 also
becomes a straight per-file comparison. Query performance was not the deciding
factor - 24 vs 6 is negligible at this scale - operational recoverability was.

**Cost accepted:** any query slicing by calendar time rather than by vintage
must open all 24 partitions. Partition pruning only works on the partition
key. This was mitigated with an index on `monthly_reporting_period` (see
`sql/04_create_indexes.sql`), whose value is assumed rather than measured.

**Revisit if:** the analysis mix shifts toward cross-sectional, calendar-time
work rather than loan-level longitudinal analysis. Portfolio-level
time-series reporting in Project 11 is the most likely source of that
pressure.

### D-024 | 2026-08-30 | Star schema: three dimensions, one partitioned fact table

**Decision:** Four tables.

| Table | Grain | Rows (sample / standard) |
|---|---|---|
| `dim_loan` | one loan | 300,000 / 8,689,458 |
| `dim_vintage` | one origination quarter | 24 |
| `dim_macro` | one calendar month | ~330 |
| `fact_loan_performance` | one loan, one month | 19,860,018 / 601,762,231 |

Joined on `loan_sequence_number` (present in both source files) and
`vintage_code` (assigned by the loader from the filename, per D-020).

**Alternatives considered:**
- *`dim_state` for property location* - rejected. A state code carries no
  attributes beyond the two letters in this dataset. The test applied was
  whether the thing has facts of its own: vintage passed (year, quarter,
  economic regime), state did not. Stored as `CHAR(2)` on `dim_loan` instead.
  Revisit if state-level macro data is introduced.
- *`vintage` as a plain text column on `dim_loan`* - rejected once it was
  clear vintage carries `economic_regime`, which is a property of the vintage
  rather than of any loan. Repeating "Crisis" across 8.7M rows would also
  invite inconsistency.
- *`dim_macro` in long format* (one row per series per month) - rejected. The
  series list is fixed at four and every query wants them side by side, so
  wide format avoids a repeated pivot. Long would win if the series list were
  open-ended.

**Why this shape:** the two Freddie Mac files already have this structure -
origination is one row per loan and never changes after write; performance is
one row per loan-month and grows monthly. The schema follows the data rather
than imposing on it.

**Cost accepted:** PostgreSQL requires a partitioned table's primary key to
include the partition column, so the fact table's key is
`(vintage_code, loan_sequence_number, monthly_reporting_period)` rather than
the intended `(loan_sequence_number, monthly_reporting_period)`. The key
therefore does not, by itself, prevent the same loan-month appearing under two
vintages. This is acceptable because D-020 establishes that a loan's vintage
comes from its source file and each loan appears in exactly one file - the
loan ID itself encodes the vintage. A table-level CHECK enforces that the
`vintage_code` column matches the vintage embedded in `loan_sequence_number`,
which closes the gap.

**Documentation authority note:** the January 2026 General User Guide in
project knowledge predates Release 47 and is wrong on any field it changed.
Two errors were caught during S02 by checking against the S01 data
dictionaries and `disclosurechangessummary.pdf`: VantageScore 4.0 (position
31, new in Release 47) and Postal Code length (shortened from 5 to 3
characters). Reinforces D-016 - the disclosure changes summary is the
authority, not the User Guide.

**Revisit if:** state-level macro data is added (would create `dim_state`), or
the FRED series list becomes open-ended (would favour long-format
`dim_macro`).

### D-025 | 2026-08-30 | Corrected volumes in D-002
**SUPERSEDES the volume figures in D-002. The decision itself stands.**

**What was wrong:** D-002 estimated the standard files at ~4-5 million loans
and the sample as a ~15x reduction. Both figures were extrapolated from
compressed archive size (~300 MB sample vs ~8.2 GB standard).

**Measured in S01** by streaming byte counts, no pandas:

| | Loans | Performance rows |
|---|---|---|
| Standard | 8,689,458 | 601,762,231 |
| Sample | 300,000 | 19,860,018 |

Actual ratio: **~29x**, not ~15x.

**Root cause of the error:** compressed size is not a reliable proxy for row
count. Compression ratio varies with content, and pipe-delimited text with
many repeated and empty fields compresses far better than assumed. D-015
later measured the same 8.2 GB of archives expanding to 62.78 GB on disk -
a 7.7x expansion.

**Effect on the decision:** none, except to strengthen it. D-002 chose
development on the sample because iteration speed is the binding constraint
during S10's WoE binning work. A standard dataset twice the assumed size makes
that argument stronger, not weaker.

**Confirmed correct in D-002:** the sampling rule. 50,000 loans per full
vintage year, sampling *loans* rather than rows, so each sampled loan retains
its complete monthly performance history. No performance-window truncation.

**Lesson:** measure uncompressed size and row counts before making
load-scope decisions. An estimate from archive size can be wrong by a factor
of two in either direction.

### D-026 | 2026-09-01 | Dates parsed in Python, not cast by PostgreSQL

**Context.** Source dates are `YYYYMM`. Columns are `DATE` with `CHECK (day = 1)`.

**Finding.** With `DateStyle = ISO, DMY`, PostgreSQL parses six digits as
`YY|MM|DD`. `'200501'` -> `2020-05-01` - wrong by fifteen years, day = 1, and
the CHECK **accepts** it. `'200503'` -> `2020-05-03`, rejected. `'201712'` ->
error, month 17. Most months fail loudly; January passes silently.

**Decision.** The loader converts `YYYYMM` to a Python `date` at first-of-month
before COPY. Six fields: origination 2, 4; performance 2, 7, 10, 13.

**Rejected.** Setting `DateStyle = ISO, YMD` on the session - makes correctness
depend on a setting any future connection could omit, and the failure returns
silently.

**Cost.** Date parsing becomes loader logic requiring unit tests. The CHECK
constraints are demoted from mechanism to backstop.

### D-027 | 2026-09-01 | Sign constraints: removed from flows, retained on balances

**Context.** S02 constrained fifteen money fields by sign, inferred from
`docs/data_dictionary_performance.md` without checking data.

**Finding.** One REO row showed `delinquent_accrued_interest` positive against
a `<= 0` constraint. A full scan of `sample_perf_2005.txt` (3,877,176 rows)
then showed eight of the fifteen carry values against convention - the single
field was not the exception, it was the first one looked at. Evidence:
`docs/profiling/sign_scan_perf_2005.md`.

**Decision.**
- **Balances keep `CHECK (>= 0)`** - a position at a point in time cannot be
  negative: `current_actual_upb`, `current_non_interest_bearing_upb`,
  `current_interest_bearing_upb`, `zero_balance_removal_upb`.
- **Flows carry no sign constraint**, whether or not they failed here -
  reversals, clawbacks and escrow refunds are legitimate servicing activity.
  The remaining eleven money fields.

**Why structural, not "drop the eight that failed."** `mi_recoveries` passed
and `non_mi_recoveries` failed. Same quantity, same reversal mechanics -
`mi_recoveries` passed by luck, not by law. Keeping it would record an
accident rather than a rule, and defer the failure to row 400 million of the
standard load.

**Cost.** Sign constraints incidentally caught column misalignment; that is
lost. Replaced by an against-convention rate per field in the load audit - a
percentage rather than a gate, reviewed after load rather than enforced
during it.

**Principle.** Block the impossible, never the merely unusual (S02).

### D-028 | 2026-09-02 | Loan ID length validated in Python, stricter than the SQL CHECK

**Context**
`vintage_from_loan_id()` derives `vintage_code` from characters 2-5 of the loan
sequence number. The same rule already exists as a table-level CHECK on
`fact_loan_performance`, added in `sql/02`. The logic now lives in two places.

**Finding**
The two are not equivalent. `SUBSTRING()` in PostgreSQL returns whatever
characters exist and does not fail on a short string, and Python slicing behaves
the same way. A truncated loan ID of `F05Q1` yields `2005Q1` under both - a valid
vintage code that satisfies the CHECK and the foreign key. The row loads and is
indistinguishable from a correct one. Nothing downstream reports it.

**Decision**
Python rejects any loan ID that is not exactly 12 characters, raising
`ValueError` with the offending value included. The SQL CHECK is left unchanged.
The two guards serve different threats: Python fails at parse time with enough
detail to locate the source row, while the CHECK covers writes that bypass the
loader entirely - manual inserts, ad-hoc COPY, any future loader.

**Cost**
The rule is duplicated and the copies can drift. A change to one is not
propagated to the other automatically, and the divergence is silent. Tightening
the SQL CHECK to require `length(loan_sequence_number) = 12` would close the
asymmetry; this is not done here and is carried as an open item for S03 close.

### D-029 | 2026-09-03 | COPY via psycopg write_row, not a hand-built delimited stream

**Context**
The sample load is 300,000 origination and 19,860,018 performance rows.
INSERT was rejected on throughput - D-011 measured ~1,335 rows/sec against the
cloud database, which is over four hours for the performance file alone. COPY
is the bulk path. The remaining question was the stream format: FORMAT text or
FORMAT csv, both with DELIMITER '|'.

**Finding**
Tested both against a TEMP table. With an empty field between two delimiters,
FORMAT text loaded an empty string into a text column and reported
b IS NULL as false, while FORMAT csv loaded a true NULL. On a typed column
FORMAT text raised "invalid input syntax for type integer". Roughly two-thirds
of a performance row is empty, so text mode would silently populate text
columns with '' and every missingness measure in S04 would be wrong.
The original argument for text - commas inside servicer names - does not hold,
since FORMAT csv, DELIMITER '|' places commas inside fields safely.

**Decision**
Neither. The loader uses psycopg 3's copy() with write_row(), passing Python
tuples. Values are already Python objects by the time they reach the stream,
because dates are parsed in Python under D-026. psycopg maps None to NULL and
handles escaping itself, so no delimiter, format flag or NULL marker is chosen
by hand. FORMAT csv was the fallback but carries residual risk: it reserves the
double quote, and only sample_perf_2005.txt has been scanned for one.

**Cost**
write_row is slower than streaming pre-formatted bytes, since psycopg converts
each value per row. The margin is unmeasured and is a candidate if the
throughput measurement at step 14 falls short.

### D-030 | 2026-09-10 | Sentinel '7' converted on property_valuation_method, retained on
mortgage_insurance_cancellation_indicator

**Context**
sql/01's header states that every documented "not available" code is converted
to NULL at load, and the CHECK constraints assume this has happened.
property_valuation_method permitted '7' in its CHECK, contradicting that
header. Reviewing it surfaced a second field, mortgage_insurance_cancellation_
indicator, which also uses '7', and the two turned out not to be equivalent.

**Finding**
Three source documents disagree, and the disagreement is one of version, not
of fact. The User Guide dated January 2026 documents MI Cancellation Indicator
under the ORIGINATION file at position 32, with four values: Y, N, 7 = Not
Applicable, 9 = Not Disclosed. Release 47, July 2026, moved the field to the
Monthly Performance Data File. The disclosure changes summary records the new
enumeration: 9 is removed and 7 is redefined as "Not Applicable/Not
Available", merging what were previously two distinct codes.

The disclosure changes summary is the authority here, because it is the
document that describes the transition to the layout actually being loaded.
The User Guide is correct for the release it documents and stale for this one.

property_valuation_method '7' carries no such ambiguity. The User Guide and
the Release 46 redefinition both give it as "Not Available" only.

**Decision**
property_valuation_method '7' removed from its CHECK in sql/01 and added to
ORIGINATION sentinels, converting to NULL at load.
mortgage_insurance_cancellation_indicator '7' retained as a stored value and
NOT converted. Its merged meaning is documented in the sql/02 header and in
the S01 performance data dictionary. '9' is not added anywhere: it does not
exist in Release 47, and a scan of sample_perf_2005.txt found 0 occurrences in
3,877,176 rows. The same digit means different things on different fields,
which is why sentinels are keyed per field rather than applied as one rule.

**Cost**
A retained '7' means the field cannot distinguish a loan that carried no
mortgage insurance at purchase from one whose cancellation status was not
disclosed. Partial separation is possible downstream by joining
dim_loan.mi_percentage = 0. Conversely, converting property_valuation_method
loses the distinction between "no method recorded" and "no method exists"; the
load audit sentinel_null count for that field is the only surviving record. In
the 2005 sample it converted on all 50,000 rows, the field not having been
collected in 2005.

### D-031 | 2026-09-10 | months_to_maturity floor relaxed from 0 to -12

**Context**
The first attempt to load sample_perf_2005.txt failed at line 568,109 with a
CheckViolation on months_to_maturity >= 0. The transaction rolled back and no
rows were committed.

**Finding**
Scanning all 3,877,176 rows found 16 negative values, ranging from -1 to -4.
The failing row shows loan_age 181 on a 180-month term, zero_balance_code 01
and a zero balance: a loan that ran one month past its scheduled maturity and
then paid off. Late payoff is ordinary servicing behaviour, so >= 0 encoded an
assumption rather than an invariant. The schema already anticipated the mirror
case at the other end of a loan's life, where loan_age >= -12 permits
negatives for loans acquired before their first payment.

**Decision**
CHECK relaxed to months_to_maturity >= -12, matching loan_age. The bound is
not fitted to the observed -4; five sample vintages remain unscanned and a
loan five months past maturity is no less legitimate than one four months
past. A floor is retained rather than dropping the constraint, so that a
garbled field cannot load silently.

**Cost**
Values between -12 and -1 are now accepted without further scrutiny. If a
parsing fault ever produced a small negative in this field it would load
undetected. Negative counts are not currently tracked in the load audit.

### D-032 | 2026-09-10 | Out-of-range current_interest_rate nulled and counted, constraint kept

**Context**
The second attempt to load sample_perf_2005.txt failed at line 3,484,549 with
a CheckViolation on current_interest_rate BETWEEN 0 AND 30. The transaction
rolled back and no rows were committed.

**Finding**
Scanning all 3,877,176 rows found two values above 30, both exactly 48.750,
both on loan F05Q40256104 in consecutive reporting periods (2017-03 and
2017-04). The loan carries modification_flag P with 31,700.00 in
current_non_interest_bearing_upb. Neither the User Guide nor the disclosure
changes summary documents any computed or derived rate for modified loans, and
48.75% is not a plausible mortgage rate under any reading.

This is unlike D-031. There, 16 rows spanned -1 to -4 with an explicable
mechanism, so the constraint encoded a bad assumption. Here two rows carry one
identical impossible value with no documented mechanism, so the source data is
wrong and the constraint is right. Relaxing it would admit corrupt values
permanently to accommodate a single loan.

**Decision**
The CHECK is retained unchanged. The loader converts current_interest_rate to
NULL when it exceeds 30 and records the count in load_audit_field under a new
metric_type, out_of_range. The rest of each row is loaded: UPB, delinquency
status and modification flag are all sound, and a bad value in one field
should cost that field, not the whole record. Dropping the two rows was
rejected for the same reason.

**Cost**
The check is upper-bound only; a negative rate would still fail the load, and
none exists in the 2005 sample. float() now runs on every row of every
performance file, which is unmeasured overhead and a candidate if step 14's
throughput falls short. The original 48.750 is not preserved anywhere except
in the raw file; only the count survives in the audit.

### D-033 | 2026-09-10 | Out-of-scope vintages rejected and counted, dim_vintage unchanged

**Context**
Loading the five remaining sample origination files after 2005, the 2008 file
failed with a ForeignKeyViolation: vintage_code 2009Q1 is not present in
dim_vintage. 2006 and 2007 had already committed; 2008 rolled back and 2012
and 2017 never ran, the exception having ended the loop.

**Finding**
Counting derived vintages across all three unloaded files gave exactly 12,500
rows per quarter for 2012 and 2017, and for 2008: 12,500 in Q1, Q2 and Q3,
12,499 in Q4, and one row in 2009Q1. The sample is drawn as 12,500 per
quarter, and one 2008Q4 place is occupied by a loan from outside the year.

The row was inspected directly. Loan F09Q10107924: 12 characters, 31 fields,
first payment 200903, maturity 203902. A well-formed 360-month loan whose
first payment date agrees with a Q1 2009 origination. It is a genuine 2009Q1
loan Freddie Mac placed in the 2008 sample file, not corruption and not a
parsing artefact.

A second finding, incidental but material to Project 1: an equal draw per
quarter means the sample is stratified, not proportional to origination
volume. Vintage-level rates computed from it are not volume-weighted.

**Decision**
dim_vintage stays at 24 rows. The loader rejects any row whose derived vintage
is not present in the six selected vintages, and records the count in
load_audit_field under a new metric_type, out_of_scope. The row is rejected
because it falls outside the declared scope of D-002, not because it is
defective. Extending dim_vintage would create a vintage bucket holding a
single loan, which every vintage-level aggregate downstream would then have to
explain.

**Cost**
rows_read and rows_loaded can now differ, and the reconciliation at step 11
must accommodate that. The audit must therefore explain any gap, or a future
reader cannot distinguish a deliberate rejection from a silent loading fault.
The rejected loan's identifier is recorded only as a count; the loan itself
remains in the raw file.

### D-034 | 2026-09-11 | months_to_maturity constraint dropped, supersedes D-031

**Context**
D-031 relaxed the CHECK from >= 0 to >= -12 after finding 16 rows between -1
and -4 in sample_perf_2005.txt. Loading sample_perf_2008.txt then failed on a
value of -13.

**Finding**
Scanning every sample performance file gave: 2005, 16 rows to -4; 2008, 21 rows
to -15; 2012, 2 rows to -1; 2017, none. The depth tracks distress, not time.
The failing row carries loan_delinquency_status RA - REO Acquisition, meaning
the property was foreclosed and taken into Freddie Mac ownership - at loan_age
193 on a 180-month term, still holding a balance of 386,283.06.

D-031 claimed its bound was structural rather than fitted. It was fitted, to a
benign vintage. The mirror it borrowed does not hold: loan_age >= -12 has a
physical meaning, since a loan cannot be acquired much more than a year before
its first payment. Nothing bounds how far past scheduled maturity a foreclosure
or a serially modified loan can run, and the six sample vintages do not contain
the worst case the standard dataset will.

**Decision**
The CHECK is removed entirely. The column stays SMALLINT, which is a type, not
a constraint, and was never in question. Negative values are counted in
load_audit_field under out_of_range, the same mechanism D-032 introduced for
current_interest_rate. This closes the gap D-031's Cost section flagged.
D-031 is superseded.

**Cost**
A parsing fault producing a negative in this field would now load undetected
and surface only as a count. No upper bound is defined either; a nonsensically
large positive value would load unchallenged.

### D-035 | 2026-09-11 | Standard dataset load deferred; D-017 resolved as feasible

**Context**
D-017 left open whether the full standard dataset could be loaded to local
PostgreSQL, pending a real throughput measurement. Every earlier figure was
unusable: the S00 storage test measured RAM, the PowerShell scans in S03
measured shell overhead, and the load_audit duration column reads 00:00:00
because both timestamps come from now(), which in PostgreSQL returns the
transaction start time.

**Finding**
Timing in Python with time.perf_counter around a reload of
sample_perf_2017.txt gave 2,800,219 rows in 75.9 seconds: 36,869 rows/sec.
Against D-011's INSERT baseline of roughly 1,335 rows/sec on the cloud
database, COPY via psycopg write_row is about 27 times faster.

Extrapolated to the standard dataset: 601,762,231 performance rows at that
rate is about 4.5 hours, and 8,689,458 origination rows about 4 minutes.
Storage: 19,859,812 sample rows occupy 3,407 MB across 24 partitions, so the
standard performance data is roughly 101 GB. With approximately 67 GB of
source files on the same drive, the total is about 168 GB of 227 GB free.

The measurement is one file, once, with indexes maintained throughout. 2017
rows carry more empty fields than crisis-vintage rows, so this is likely the
easiest case rather than a representative one.

**Decision**
D-017 is resolved: the standard load is feasible. It is deferred, and no
standard data is loaded now. D-002 develops on the sample and validates on the
standard dataset, and validation does not begin until S12 at the earliest.
Loading 101 GB two months ahead of need would leave 59 GB of headroom for
sorts, index builds and temporary files, alongside everything Projects 0 and 1
still require on the same drive.

When a validation set is needed, two or three crisis quarters - 2007Q1 and
2008Q1 give roughly 25 million rows and about 5 GB - will be loaded against a
stated requirement rather than the full 24.

**Cost**
The 4.5-hour figure rests on a single measurement of the sparsest vintage and
is not a committed estimate. A crisis-vintage standard file may be materially
slower, and the 30x extrapolation is untested. The measurement also includes
index maintenance during load; dropping and rebuilding indexes would likely be
faster but needs working disk space not currently available.

### D-036 | 2026-09-14 | Missing-data methodology established

Context   S04 measured missingness across every dimension. Project 1 will
          have to decide what to do with each absent value, and that
          decision is only defensible if the reason for the absence is
          known first. Deciding field by field during feature work would
          mean improvising under time pressure.

Finding   Missingness in this dataset has three distinct causes, and they
          demand opposite treatments. Documented suppression: HARP loans
          carry no DTI by disclosure rule, and DTI above 65 is withheld
          (R-14, R-06). Field non-existence: vantagescore and
          property_valuation_method are Release 47 additions that did not
          exist for these originations (R-04). Incidental absence:
          credit_score at 0.06%, with no discernible pattern (R-03).
          Separately, loan_age is present but unreliable - 2.4% of rows
          repeat the previous value, 88% of affected loans modified
          (R-16, R-17).

Decision  A methodology document at docs/missing_data_methodology.md, one
          entry per field, each carrying evidence, a decision and a
          caveat. Three permitted decisions: KEEP AS CATEGORY, IMPUTE,
          EXCLUDE. Five fields decided:
            original_dti_ratio         KEEP AS CATEGORY
            credit_score               IMPUTE
            vantagescore               EXCLUDE
            property_valuation_method  EXCLUDE
            loan_age                   EXCLUDE column, DERIVE quantity
          These bind Project 1 feature work unless superseded by a dated
          entry here.

Cost      The DTI decision rests on a provisional target - "ever 90+ days
          past due" - because the real default definition is not set until
          S08. R-18 is also confounded: missing-DTI loans are almost
          entirely 2012 and 2017 originations with far shorter observation
          windows. Both must be revisited at S09. The credit_score
          decision was never tested against the outcome at all; it rests
          on the rate being negligible.

Revisited 2026-10-13. DTI re-tested on the S08 target (pd_target,
          D-050 to D-053), comparing within each vintage. The 13 Sep
          direction reverses: missing-DTI loans default about ten
          times as often as other 2012 loans (1.34% vs 0.14%) and about
          twice as often in 2017 (1.49% vs 0.80%). 2005-2008 show no
          consistent difference. Pooled, missing still looks safer
          (about 1.7% vs 2.3%) because 73% of missing-DTI loans are
          from 2012, the lowest-default vintage - the confounding the
          Cost block warned about. KEEP AS CATEGORY stands, on stronger
          evidence: missingness carries a signal, in the opposite
          direction to the one first recorded. New figures in R-18.

Update    2026-11-06: superseded for DTI by D-061 and D-062. With HARP
          refinances out of scope, DTI is missing for 1.97% of train
          (2,592 loans), so it is filled with the train median instead of
          getting its own bin.

### D-037 | 2026-09-15 | dq_results design - long format, surrogate key, write-before-run

Context   S04 produced 18 rules whose results come in incompatible shapes.
          R-01 is a single portfolio number. R-03 is one number per field
          per vintage, 48 rows for two fields and 768 if run across all
          32. R-12 emits six measurements from one query. A results table
          has to hold all of them, and keep holding new ones as rules are
          added in S06 and Project 1, without a schema change each time.

Finding   load_audit_field already solved the shape problem in S03 by
          naming the measurement in metric_type and holding it in
          metric_value. The same structure absorbs every S04 shape. Two
          further requirements surfaced that load_audit_field does not
          meet: results need a scope (portfolio, vintage, field or both),
          and portfolio-scope results have no scope value at all, which
          rules out a composite primary key because PostgreSQL forbids
          NULL in one.

Decision  dq_results in long format: run_id, rule_id, scope_type,
          scope_value, metric_name, metric_value, status, checked_at,
          keyed on a BIGSERIAL surrogate. scope_value stays nullable
          rather than carrying a sentinel such as 'ALL', because NULL
          means not-applicable and a sentinel would be indistinguishable
          from a real scope. Duplicate protection comes from a UNIQUE
          constraint on the natural key, declared NULLS NOT DISTINCT so
          that it still binds when scope_value is empty.
          The suite writes each row with status 'running' BEFORE executing
          the rule, committed on a separate connection, then updates it to
          pass, warn or fail. A 'running' row surviving the suite is the
          evidence a rule crashed.

Cost      The separate connection makes the runner more complex than a
          single transaction: two connections to manage, and an update
          path that must run even when the rule raises. Rules are also
          split across rows, so reading R-12's six measurements back means
          six rows rather than one, and any dashboard must pivot them.
          NULLS NOT DISTINCT requires PostgreSQL 15 or later, so the
          schema is no longer portable to older versions.

### D-038 | 2026-09-17 | Runner duplicates get_connection rather than importing it

Context   The DQ suite runner needs a database connection. loader.py
          already has get_connection, tested across six vintage loads in
          S03, and reusing it would keep one definition of how the project
          connects.

Finding   loader.py opens config/load_config.yaml at MODULE level, not
          inside a function, on a relative path. Importing anything from
          it therefore loads that config before the first line of calling
          code runs, and fails outright unless launched from the repo
          root. The runner needs none of that config - it reads SQL from
          its own RULES list.

Decision  Duplicate get_connection in src/dq/run_dq_suite.py. Six lines,
          no yaml import, no config dependency. Verified by running the
          file from D:\Projects, outside the repo entirely: it connected.

Cost      Two definitions of get_connection in one repo. A change to
          connection handling - a new credential, a pooling layer, an SSL
          requirement - must be made in both places, and nothing enforces
          that. The cleaner long-term fix is to move loader.py's config
          load inside its functions, after which both files could share
          one definition. Not attempted in S04.

### D-039 | 2026-09-17 | Disk sleep disabled on D:

Context   Twice during S04, every query against fact_loan_performance
          failed with "could not read blocks 0..0 ... Invalid argument",
          while dim_loan queries continued to work. Each time the fix was
          restarting the PostgreSQL service.

Finding   dim_loan sits in the default tablespace on C:; the fact
          partitions sit in credit_risk_ts on D:. The server log recorded
          "unrecognized win32 errorcode: 21" - ERROR_NOT_READY, meaning
          Windows reported the device unavailable. The laptop had slept
          between sessions, D: was powered down and remounted, and the
          running server held file handles pointing at a drive that was
          no longer there. The data was never damaged: all 72 files, 2.45
          GB, present throughout.

Decision  powercfg /change disk-timeout-ac 0 and disk-timeout-dc 0.
          Verified: DISKIDLE reads 0x00000000 on both AC and DC. Zero
          seconds means never.

Cost      Slightly higher battery drain, since drives stay spun up.
          Moving the tablespace to C: would remove the problem class
          entirely rather than suppressing its cause - C: has 110 GB free
          against 3.4 GB of data - but costs a rebuild. Restarting the
          service on each occurrence was the third option and is a
          workaround, not a fix; it was rejected for that reason.

Outcome   2026-10-01. Did not stop the failures: five more followed on
          18, 24 and 28 Sep. Superseded by D-047, which moved the data
          off D:.

### D-040 | 2026-09-17 | Pre-commit hooks routed through python -m

Context   Mid-S04, commits began failing with WinError 4551, "An
          Application Control policy has blocked this file". Five of the
          nine hooks failed at once, and pre-commit.exe itself would not
          run from the command line.

Finding   Windows Smart App Control had finished its evaluation period
          and switched itself on, which blocks unsigned executables.
          Everything pip installs into a virtual environment is unsigned.
          The Code Integrity log named .venv\Scripts\pre-commit.exe
          explicitly. python.exe is signed, so python -m pre_commit ran
          normally - the block is on the executable shims, not the code.
          Smart App Control offers no per-app exception and no "run
          anyway"; it can only be turned off, which has historically been
          irreversible without reinstalling Windows.

Decision  Convert black, ruff and detect-secrets to repo: local hooks with
          language: system, invoked as python -m. detect-secrets moves
          from pre-commit's own cache to a declared project dependency.
          Smart App Control is left ON. The eight remaining hooks are
          unchanged and began passing again on their own.

Cost      Black and ruff are configured but UNPROVEN - no .py file has
          been staged since the change, so neither has fired. Must be
          confirmed on the next Python commit.
          Hook versions are no longer pinned by rev: for the three local
          hooks; they now track whatever is installed in .venv, so
          formatting could shift on an unrelated upgrade. Why the other
          eight recovered without intervention is unexplained, so the
          recovery should not be relied on.

### D-041 | 2026-09-24 | dim_macro stores latest revised figures only, not past versions

Context   FRED serves only the current version of each series. Macro data
          is revised after publication - GDP several times in the first
          months and again years later, HPI as late sales arrive, UNRATE
          every January. ALFRED keeps every past version.

Finding   Q4 2008 real GDP (GDPC1), change vs Q3: -0.96% as known on
          15 Feb 2009, -2.19% as known today. The first estimate showed
          less than half the real fall, during the crisis itself.

Decision  Store latest figures only, with the date they were pulled.
          Enough for Project 0 and Project 1, where performance-window
          macro is not a scoring feature.

Cost      Any backtest joined to dim_macro uses revised numbers the bank
          did not have at the time, so it overstates what was knowable.
          Must be stated as a limitation wherever such a backtest appears.

Revisit   When Project 4 needs ECL backtested as of past reporting dates.
          Reversible - ALFRED keeps the history, so as-known figures can
          be fetched then.

Corrected 2026-10-02. The pull date is not stored in the tables:
          dim_macro and dim_macro_state have no such column, and
          load_fred.py writes nothing to load_audit. Which pull is
          loaded is recorded only in manifest.json of the pull folder
          and in docs/lineage.md.

### D-042 | 2026-09-26 | State macro series stored in a new table, dim_macro_state

Context   S06 adds state unemployment and state HPI. dim_macro (S02,
          D-024) holds national series at one row per month. dim_loan
          has 54 property_state values - 50 states, DC, PR, GU, VI.

Decision  New table dim_macro_state, one row per state per month:
          month, property_state, unemployment, hpi. Composite primary
          key (property_state, month). property_state is char(2),
          identical to dim_loan - verified live via information_schema.
          Missing values stored as NULL, never a placeholder zero; hpi
          must be > 0. Created by new migration sql/08 - applied
          scripts are never edited.

Rejected  Widening dim_macro - 54 states x 2 series = 108 new columns,
          and adding or dropping a state changes the table structure.
          One merged table at month + state grain - GDP and mortgage
          rate copied 54 times per month, and the copies can drift.

Cost      No dim_state, so no foreign key. The database does not check
          that state codes here are real or match dim_loan - 'ZZ'
          passes the format check. Only the S06 Step 7 anti-join proves
          the match, and it must be rerun after every reload.

Revisit   When a state-level attribute is needed, e.g. a judicial
          foreclosure flag for Project 2 LGD. That justifies dim_state
          (reopening D-024) and a foreign key from this table.

### D-043 | 2026-09-26 | Frequency alignment onto the monthly grain

Context   dim_macro and dim_macro_state hold one row per month. GDPC1 and
          state HPI are quarterly, stamped on the first day of the
          quarter. MORTGAGE30US is weekly, ending Thursday.

Decision  Quarterly series: the quarter's value repeated in all three
          months. Mortgage rate: average of the month's weekly values,
          a week counting in the month its Thursday falls in. GDP
          growth: annualised quarter-on-quarter,
          ((Q / previous Q) ^ 4 - 1) x 100, calculated in our code from
          raw GDPC1 levels. Values keyed by the period they describe,
          not the date they were published.

Rejected  Interpolation - invents unmeasured values and needs the next
          quarter, published months later (look-ahead). First month
          only - joins lose two-thirds of the data. Month-end weekly
          rate - a snapshot, while other monthly series describe the
          whole month. Year-on-year GDP - smoother, but Fed scenarios
          are written as annualised quarterly growth.

Cost      Step jumps at quarter boundaries. Annualised growth is
          volatile, with extreme values in crisis quarters. Publication
          lag not modelled - Q1 values sit on January rows though
          published in late April. A limitation alongside D-041.

Revisit   If a model needs smoother GDP, recalculate year-on-year from
          the raw GDPC1 levels. No re-pull needed.

### D-044 | 2026-09-26 | Migration 09 corrects two dim_macro CHECKs from S02

Context   The first load_fred.py run stopped on
          dim_macro_gdp_growth_check: Q3 2020 annualised growth +34.86
          (COVID rebound) broke the S02 range of -30 to +30. The
          transaction rolled back - nothing loaded. The S02 range was a
          guess at plausible values, written as a rule about impossible
          ones. dim_macro_hpi_check allowed hpi = 0, the placeholder
          zero that D-042 forbids.

Decision  sql/09, one transaction: hpi > 0; gdp_growth >= -100 with no
          upper bound. A CHECK blocks only impossible values - growth
          below -100 means the economy shrank below zero. numeric(5,2)
          still caps the column at 999.99.

Rejected  Switching GDP to year-on-year so values fit +-30 - picks a
          method to suit a guessed limit, against D-043. Capping values
          at 30 - falsifies real data.

Cost      Rare but real values now load without a CHECK stopping them.
          A Step 6 DQ rule must flag large moves for review with a
          written explanation, or they pass silently.

### D-045 | 2026-09-28 | Macro gaps stored as they are - never filled in the dim tables

Context   After the first full load (S06 Step 6), three kinds of gap.
          October 2025 unemployment was never measured - the US
          shutdown stopped the household survey and BLS will not
          collect it retroactively. NULL nationally and for 50 states
          + DC. PR has no state HPI series and no unemployment for
          March-April 2020 (survey stopped in the COVID lockdown).
          GU and VI have no state series at all.

Decision  Leave every gap as it is. A missing value stays NULL. A month
          with no values at all gets no row - load_fred.py drops empty
          rows (a choice made in the script, confirmed here), so the
          gap shows up in the Step 7 anti-join instead of hiding behind
          a row of NULLs. GU and VI get no rows.

Rejected  Interpolating October 2025 - needs November, published later
          (look-ahead, as in D-043), and invents a number BLS says does
          not exist. Carrying September forward - also invented.
          Keeping empty rows of NULLs - a join finds a row and the gap
          hides unless every column is checked.

Cost      Every model or report using these columns must handle NULLs
          and missing rows itself. If a model needs a fill, it happens
          in that model's own feature step, flagged as derived, and is
          never written back to the dim tables.

### D-046 | 2026-09-30 | Macro series selection (recorded late)

Context   Series chosen in S06 Step 2b but never logged; found owed at
          S06 close. The HPI mismatch below was found after the choice,
          not decided at the time.

Decision  dim_macro.hpi = HPIPONM226S, FHFA purchase-only, monthly,
          seasonally adjusted. Built from mortgages Fannie Mae and
          Freddie Mac bought, so the same kind of homes as the book.
          Sale prices only.
          dim_macro.mortgage_rate = MORTGAGE30US. Freddie Mac's own
          survey, same publisher as the loan data, pricing the same
          product. The book is 100% fixed-rate.
          dim_macro.unemployment = UNRATE, the official national rate
          (BLS).
          dim_macro.gdp_growth = GDPC1. Real GDP, so growth shows
          whether the economy grew, not just prices.
          dim_macro_state.unemployment = {ST}UR. Same BLS measure as
          UNRATE at state level, so the two can be compared.
          dim_macro_state.hpi = {ST}STHPI, FHFA all-transactions,
          quarterly, not seasonally adjusted. A different index from
          national HPI: it includes refinance appraisals as well as
          sales. Keep both. The two HPI columns are never compared
          directly, and any change on state HPI is year-on-year.
          Revisit in S10.

Rejected  Replacing {ST}STHPI with FHFA's state purchase-only index -
          not confirmed on FRED, so a second source and a reload, and
          nothing uses state HPI before S10.

Cost      National HPI has no state detail. State and national HPI
          cannot be compared directly.

### D-047 | 2026-09-30 | Fact partitions moved from D: to C: - supersedes D-022

Context   Read failures ("could not read blocks 0..0 ... Invalid
          argument") on fact table data in credit_risk_ts (D:): two in
          S05, one on 28 Sep. D: is a 306 GB partition of a laptop hard
          disk (Seagate ST1000LM035). C: is a separate Samsung NVMe
          SSD. Both NTFS, both Healthy. The 48 fact indexes were
          already on pg_default (C:) - created without a TABLESPACE
          clause, so they went to the database default. Not decided at
          the time. Server log, 28 Sep: gate query stopped 16:23,
          server shut down and restarted at 16:24:29 and 16:24:55. The
          S06 handoff said no restart. Root cause not found.

Decision  sql/10, one transaction: move the 24 fact partitions to
          pg_default (C:). Every failure was a read of table data on
          D:, and nothing on C: has failed, even though C: holds all 48
          indexes and every dimension table and is read constantly.
          Copy D:\Datasets\Raw to C:\Backup\Datasets\Raw so the raw
          layer is on both disks. working/ is rebuilt from Raw and is
          not copied.

Rejected  Keeping the fact tables on D: - Project 1 reads all 19.86M
          rows repeatedly, so a path that fails on reads fails more
          often, mid-work.

Cost      S03 throughput figures were measured on the old layout and no
          longer describe the current setup. About 12 GB added to C:
          against 110 GB free. If C: fails, the database is rebuilt
          from Raw on D:.

Corrected 2026-10-01. The server log shows 12 read failures, not 3, on
          five days (13, 14, 18, 24 and 28 Sep). Only three were
          recorded in handoffs. All 12 were on credit_risk_ts (D:), all
          on block 0, across four files. Decision unchanged; evidence
          stronger. The 30 Sep log search looked empty because
          PowerShell printed the matches as blank lines after an
          earlier table.

Reopen    If this error appears for a file on C:, the disk was not the
          cause and this decision is reopened.

Follow-up 2026-10-01. The parent table never had a tablespace; each
          partition was placed by its own TABLESPACE clause in sql/03.
          Those 24 clauses are removed, so a rebuild puts the partitions
          on pg_default. No script in the repo created credit_risk_ts -
          it was made by hand and never recorded, so before this change
          the repo could not be rebuilt on another machine. The empty
          tablespace is dropped (sql/11) so nothing lands on D: by
          accident.

Corrected 2026-10-01. The first failures were on 13-14 Sep, in S04,
          not S05, and D-039 recorded them as a disk-sleep problem.
          Its fix on 17 Sep was followed by five more failures, so
          that diagnosis did not hold.

Added     2026-10-01. D-035 estimated a full standard load at about
          101 GB, sized for D:. C: has about 98 GB free, so the full
          load no longer fits here. The validation subset D-035
          planned (2007Q1 and 2008Q1, about 5 GB) still does.

### D-048 | 2026-10-01 | SQL build order: every numbered file runs in sequence; earlier files edited only to keep a fresh build working

Context   D-047 moved the fact partitions to C:. sql/03 still placed
          all 24 on credit_risk_ts, a tablespace no script creates, so
          it had to be edited (D-047 follow-up). D-042 said applied
          scripts are never edited, while S03 edited files in place
          alongside ALTER TABLE on the live database. The repo was
          following two conventions.

Decision  A fresh build runs every numbered file in sql/ in order
          (sql/dq and sql/ops are checks, not build steps). A change to
          the live database goes in a new numbered file. An earlier
          file is edited only when it would fail on a new machine, and
          the edit is logged here. First two uses: sql/03 (D-047
          follow-up) and sql/11, now DROP TABLESPACE IF EXISTS, because
          on a fresh build the tablespace never existed.

Rejected  Never editing an applied file - the original sql/03 fails on
          any machine without credit_risk_ts, and no later file can fix
          a build that stops at 03. Editing files in place for every
          change - loses the record of what changed on the live
          database and when.

Cost      Breaks the consistency D-042 promised. A file in sql/ no
          longer proves exactly what ran on the live database; git
          history does. sql/01 still holds the S02 CHECKs that sql/09
          replaces, so the schema is only correct after the whole
          sequence has run.

### D-049 | 2026-10-05 | Project 0 closed with documented exceptions and deferrals

Context   The S07 review lists, mine and an outside one, still had
          items left. None of them changes the data Project 1 is built
          on.

Decision  Close Project 0 at S07. Gate PASS with two exceptions: a full
          12-file reload into a fresh database was not re-run (the schema
          build and a one-file load were), and load_config.yaml lists
          settings the loader does not read (#16). Deferred to Project 1:
          the loader reading its config, splitting the loader into
          modules, a second dashboard page, checking the S00 Streamlit
          app, the full reload test, restyling D-001 to D-035.

Rejected  Finishing every review item first - about a week more, for work
          that does not change what Project 1 builds on.

Cost      Two exceptions stay open, and the deferred items must be picked
          up when Project 1 touches that code or they will be forgotten.
          The S07 to S08 handoff lists them.

### D-050 | 2026-10-08 | PD default definition: 90+ days past due or a credit event

Context   Project 1 needs a 1/0 default label for every loan, and every
          later number (PD, AUC, calibration, IFRS 9 Stage 3) is
          measured against it. Freddie Mac has no default field. A
          whole-history sizing query over 299,999 loans found 30,191
          ever 90+ days past due, 22,885 ever 180+, 14,023 ending in a
          loss exit (zero balance code 02, 03, 09, 15) and 10,241 ever
          modified.

Decision  A loan defaults in the first month any of these happens:
          delinquency status 03 or worse (90+ days past due), status
          RA (house repossessed), zero balance code 02, 03, 09 or 15
          (house sold at a loss), or a modification. 90 days because
          it catches trouble early and is the Basel, IFRS 9 and RBI
          standard. Loss exits count because the bank lost money,
          however far behind the borrower was - 110 loans ended this
          way without reaching 90 days. A modification counts because
          the borrower accepted it knowing trouble was coming, and the
          bank accepted less than the original deal - 503 loans were
          modified without reaching 90 days. RA counts because the
          bank took the house - 6 loans. XX (not available) is never a
          default.

Rejected  180+ days past due - finds trouble late and goes against the
          90-day standard, with nothing in the data to justify it.
          Codes 96 (seller buyback for a defect) and 16 (reperforming
          loan sold) as default - the bank lost no money and the
          borrower did not fail to pay; the lender's mistake or Freddie
          Mac's own decision ended the loan. Buybacks and sales that
          reached 90 days first (1,045 and 3,663) are already defaults
          under the 90-day rule. The 539 that did not are not.

Cost      Counts borrowers who reached 90 days and then caught up. PD
          is higher because of them; LGD (Project 2) treats them as
          defaults with no loss, so expected loss is not overstated.
          S19 checks that the model ranks loans the same way under a
          180-day target. The 539 loans with 96 or 16 left the data
          early and their outcome is unknown - handled with the other
          early exits in S08 Step 3. Bankruptcy and most unlikely-to-pay
          signs are not in the data, so the definition follows Basel
          only as far as Freddie Mac discloses. All counts are whole
          history; the time window (S08 Step 2) will change them.

### D-051 | 2026-10-08 | PD performance window: 24 months from first payment

Context   D-050 defines default but not when. "Ever defaulted" is not
          comparable across vintages: data ends 2026-03, so 2005 loans
          have about 20 years of history and 2017 loans about 8. A
          sizing query on the D-050 definition gave default rates by
          vintage for 12, 24 and 36 months. At 24 months: 2005 1.1%,
          2006 2.0%, 2007 5.0%, 2008 4.1%, 2012 0.6%, 2017 0.8%.

Decision  Every loan is watched for the same 24 months, starting at
          its first payment date (the point the loan is approved and
          scored). Target = 1 if the D-050 default month falls before
          first_payment_date + 24 months, otherwise 0. 24 months is a
          common window for mortgage scorecards. It still covers the
          2008 crisis through the 2007 and 2008 vintages, the two
          highest rates. It ends before COVID for all but 80 loans,
          and gives about 6,800 defaults, enough to build on. Every
          vintage has a complete 24-month window.

Rejected  12 months - too few defaults (2012 has about 100 in 50,000
          loans). 36 months - the window of 45,705 of 50,000 loans
          from 2017 reaches March 2020 or later, and the 2017 rate
          jumps from 0.8% to 3.4%, most likely COVID payment holidays
          reported as missed payments. It would need a separate COVID
          fix and another judgment call. 60 months - the label would
          mostly record which loans lived through 2008 or COVID rather
          than borrower risk, more loans would pay off before the
          window ends, and in a bank the newest training loans would
          be at least 5 years old.

Cost      Defaults after month 24 are not counted. 2005 loans went bad
          mostly in 2008-2010, so 2005 shows 1.1% at 24 months against
          11.2% over its whole life. Basel and IFRS 9 Stage 1 need a
          1-year PD, so the 24-month PD is converted in S13. The 80
          loans whose window reaches March 2020 are handled in S08
          Step 4.

### D-052 | 2026-10-08 | Early leavers: paid-off loans kept as 0, buybacks excluded

Context   Under D-051 every loan is watched for 24 months, but some
          leave earlier without defaulting. A query on the D-050 and
          D-051 rules found 57,583 paid off (code 01), 309 bought back
          by the seller (code 96) and none sold as reperforming (code
          16) inside their first 24 months. Paid off early by vintage:
          2005 7,133, 2006 9,238, 2007 11,925, 2008 17,194, 2012
          5,234, 2017 6,859.

Decision  Paid-off loans stay in the sample as 0. Dropping them would
          make the default rate misleadingly high - 2008 would go from
          4.1% to 6.2% - and a paid-off loan cannot default any more,
          so its outcome is known. Buybacks inside the window are
          excluded. The loan still exists with the original lender and
          could still default, so a 0 would say it will not, which is
          not known. Model population: 299,690 loans, 6,708 defaults.

Rejected  Dropping paid-off loans - raises the default rate, and at
          application the bank scores everyone without knowing who
          will pay off early. Keeping buybacks as 0 - records an
          unknown outcome as good.

Cost      Defects are often found after a loan starts going wrong, so
          the 309 excluded buybacks may be riskier than average and
          excluding them can pull the default rate down slightly. At
          most 309 loans, about 0.1% of the sample. Reporting gaps
          inside the window (R-15) are checked next.

### D-053 | 2026-10-10 | Late-start loans excluded: only loans seen from their first payment

Context   D-051 watches each loan for its first 24 months, which
          assumes the data starts at the first payment. Comparing each
          loan's first reporting month with first_payment_date:
          260,989 start one month before the first payment, 23,573 in
          the first payment month, 13,659 start 1-23 months late,
          1,766 start 24 or more months late and 12 start two or more
          months early. The User Guide says the dataset includes loans
          seasoned before Freddie Mac bought them, and converted or
          seller-modified loans reported with a reset first payment
          date. S03 reconciled the load to the source files, so the
          missing months were never published. Reporting gaps (R-15)
          were also checked: 7 loans have a gap inside the window and
          all 7 are already defaults, so no label depends on a gap.

Decision  Keep only loans whose data starts one month before or in the
          first payment month. Exclude the other 15,437 (5.1%).
          Freddie Mac only buys loans that are being paid, so loans
          that went bad before the purchase were never bought and are
          not in the data. The late-start loans are survivors, and
          keeping them would make them look safer than they were. The
          scorecard is for loans at the moment they are made, and
          these were not new applications when Freddie Mac bought them.

Rejected  Excluding only the 1,766 with no visible window and labelling
          the rest from the months that can be seen - the missing
          months are not random. They are where early defaults would
          have been, and the loans that defaulted then are missing.

Cost      About 5% of the sample is lost; about 284,000 loans remain,
          enough to build on. The model is not built for loans bought
          after they were made, and its documentation must say so.

### D-054 | 2026-10-10 | COVID: no adjustment needed under the 24-month window

Context   From March 2020 borrowers with Freddie Mac loans could pause
          payments under the CARES Act, and the data reports paused
          payments as months behind. Under D-051 only 80 loans, all
          from the 2017 vintage (first payments 2018-04 to 2020-05),
          have a window that reaches March 2020. Checked: 1 of the 80
          defaults inside its window, and that default is before March
          2020. None defaults in March 2020 or later.

Decision  Keep the 80 loans with no adjustment. COVID changes no label
          in the target, so there is nothing to correct.

Rejected  Dropping the 80 - removes loans for a problem they do not
          have. Cutting their windows at February 2020 - extra logic
          that changes no label.

Cost      None today. If the window is lengthened (for example to 36
          months, D-051 Rejected), COVID has to be handled again.

### D-055 | 2026-10-13 | First PD scorecard uses loan and borrower facts only, no macro

Context   Default rates by vintage run from 0.57% (2012) to 5.03%
          (2007). Most of that gap comes from what the economy did
          after the loans were made (house prices fell from 2007), not
          from the borrowers. National macro figures at origination
          are the same for every loan made in the same month.

Decision  The first scorecard uses only borrower and loan facts known
          on the day the loan was made. Its job is to rank borrowers
          from safer to riskier. The level of PD is set in calibration
          (S13), and the economy enters through scenarios in Project 4.

Rejected  National macro at origination - it separates vintages, not
          borrowers. With six vintages the model would mostly learn
          which year a loan came from. Macro from inside the
          performance window - not known when the loan is made, so it
          is leakage. State macro at origination (D-042) - it does
          vary within a month, but needs the publication lag D-043
          left open and has gaps for PR, GU and VI (D-045). It can be
          tried later as a challenger.

Cost      Before calibration the model's PD will be too high or too
          low for years whose economy differs from the training years.
          Out-of-time results are read for ranking first (AUC, Gini)
          and for level only after S13.

### D-056 | 2026-10-15 | Sample split: 2017 is the out-of-time test, 2005-2012 split 60/20/20

Context   The model will score loans made after it is built, so the
          final test has to come from a year it has never seen. A
          random split across all six vintages puts test loans in the
          same years as the training loans, and its score flatters.
          2012 windows end by 2015 and 2017 windows start in 2017, so
          the two share no outcome months. In-model loans: 2005-2012
          hold 236,044 loans and 5,991 defaults (2.54%), 2017 holds
          48,231 and 398 (0.83%).

Decision  2017 is the out-of-time test. It is not used for any
          choice - binning, variable selection or settings - and is
          scored once, after the model is final. The 2005, 2006, 2007,
          2008 and 2012 loans are split 60/20/20 into train,
          validation and an in-time test, with each vintage and the
          default rate spread evenly across the three. Each loan's set
          is stored and does not change between runs.

Rejected  Random split across all six vintages - the test shares
          years with training, so it cannot show how the model does
          in a new year. Train 2005-2008 and validate on 2012 -
          training would hold no loans made after the crisis, and
          every choice would rest on 2012's 273 defaults. 2012 and
          2017 together as the test - the same problem. Train and
          validation only - validation is looked at many times, so
          there would be no honest in-time score to set against 2017.

Cost      2017 is a calm year, so the out-of-time test checks ranking
          in good times only; the crisis years are tested in-time.
          The model trains at 2.54% and 2017 runs at 0.83%, so its PD
          will be too high on 2017 until calibration (S13, D-055).
          398 defaults are enough to measure ranking, with some
          uncertainty in the result.

Revisited 2026-11-06: after D-062 the sets are train 131,366 (3,456
          defaults, 2.63%), validation 43,790, test 43,793 and oot 46,484
          (372, 0.80%). Only 2012 and 2017 changed; 2005-2008 are identical,
          because each vintage is dealt separately.

### D-057 | 2026-10-16 | Feature eligibility: origination fields only, year markers excluded

Context   Each of the 32 dim_loan columns was checked against the User
          Guide with one question: was it known on the day the loan was
          made? A field can pass that test and still mark the year,
          which lets the model learn vintage instead of borrower risk
          (D-055). Checked on dim_loan: harp_indicator is Y only in 2012
          (17,399) and 2017 (1,804); super_conforming_flag is Y only
          from 2008 (59 in 2008, 0 before); the average interest rate is
          5.80-6.40% for 2005-2008 and 3.76-4.19% for 2012 and 2017.

Decision  Candidate features: credit_score, first_time_homebuyer, msa,
          mi_percentage, number_of_units, occupancy_status,
          original_cltv, original_dti_ratio, original_upb,
          original_ltv, channel, prepayment_penalty_indicator,
          amortization_type, property_state, property_type,
          postal_code, loan_purpose, loan_term, number_of_borrowers,
          interest_only_indicator and harp_indicator.
          original_interest_rate is used only as a spread over the
          market rate of its month, built in S10. Excluded: the IDs and
          dates (loan_sequence_number, which contains the year and
          quarter, vintage_code, first_payment_date, maturity_date,
          pre_harp_loan_sequence_number), property_valuation_method and
          vantagescore (D-036), special_eligibility_program,
          seller_name and super_conforming_flag. Nothing from the
          performance table, pd_target, pd_sample_split or dim_vintage
          is a feature.

Rejected  Raw interest rate - mostly tells the year. seller_name - names
          lenders of a given era, and which lenders are named is decided
          quarter by quarter by volume. super_conforming_flag - cannot
          be Y before October 2008, and loan size is already in
          original_upb. special_eligibility_program - filled only from
          March 2015, so every training loan shows 9. Dropping
          harp_indicator - known at origination, and HARP loans carry no
          DTI by disclosure rule, so it explains the missing-DTI
          category (R-18).

Cost      In training harp_indicator is Y only in 2012, a low-default
          year, so it can act partly as a year marker; S10 checks it
          within 2012 alone. The spread needs the market rate for the
          month the loan was made, and the data gives only the first
          payment date; S10 sets that rule. Excluding seller_name loses
          any lender-quality signal.

### D-058 | 2026-10-29 | Market rate month for the rate spread

Context   The rate spread (D-057) subtracts the market rate, and dim_macro
          holds one market rate per month, so each loan must point to one
          month. Loans carry only first_payment_date, not an origination
          date, so a rule is needed to turn it into a month.

Decision  Market rate month = first_payment_date minus 3 months, taken as
          the month the borrower's rate was locked. Nothing from after the
          lock is used. Checked 29 Oct: all 299,999 loans find a rate.

Rejected  First payment minus 2 months (closing month) - about one month
          after the lock. Average of the origination quarter from the loan
          sequence number - for loans made early in the quarter it takes in
          months after the lock.

Cost      Lock timing varies: some borrowers lock 1 or 2 months before
          closing, so the month can be off by about one month either way.

Update    2026-11-02: the month is now capped at the last month of the
          loan's origination quarter (sql/18). 1,106 train and validation
          loans have a first payment date 6 to 77 months after their
          quarter, possibly rewritten after a modification (D-020). On
          train they default at 2.78% (23 of 826) against 2.54% for the
          rest, so no sign of leakage; the cap keeps every market rate
          inside the loan's own quarter anyway.

### D-059 | 2026-10-30 | Rate spread uses the market rate for the loan's term

Context   The rate spread of D-058 subtracts the 30-year market rate from
          every loan. Shorter loans carry lower rates because they are paid
          back sooner, so on train 180-month loans averaged -0.39 against
          +0.08 for 360-month loans, and they are 14% of train. The spread
          was measuring loan length as well as the borrower.

Decision  Loans of 180 months or less are compared with the 15-year market
          rate (FRED MORTGAGE15US), longer loans with the 30-year rate
          (MORTGAGE30US), same month rule as D-058. This is the usual
          spread at origination (SATO) measure.
          Checked 2 Nov on train: 180-month loans now average +0.13
          against +0.08 for 360-month loans (was -0.39), and all 10
          checks in check_pd_sample.sql pass.

Rejected  Comparing each loan with other loans of the same term and month -
          depends on the sample itself and cannot be applied the same way
          to test, oot or a new loan. Keeping the 30-year rate and relying
          on loan_term - bins look at one feature at a time, so term stays
          mixed into the spread.

Cost      One more FRED series and a new dim_macro column. Every loan over
          180 months is judged against the 30-year rate, including 18- and
          20-year loans (240 months averaged +0.03 against it).

### D-060 | 2026-11-05 | Five fields left out of the model's feature list

Context   Field checks on train (S10). amortization_type is FRM and
          interest_only_indicator is False for every loan, and
          prepayment_penalty_indicator is Y for only 22 of 141,623.
          Location comes at three sizes: postal_code 888 codes, msa 451
          codes (19% empty, codes redrawn in 2013 and kept as of funding),
          property_state 54. With 451 or 888 codes most groups hold only a
          handful of defaults.

Decision  Leave out amortization_type, interest_only_indicator,
          prepayment_penalty_indicator, msa and postal_code. Location comes
          from property_state. The drop is in the model's feature list; the
          views keep all D-057 candidates, so allowed and chosen stay
          separate.

Rejected  Keeping msa or postal_code and letting the binning group the
          codes - too few defaults per code, msa codes in 2017 can differ
          from training, and both are precise locations, a fair-lending
          question for S14. A yes/no "in a metro area" flag from msa - an
          empty msa mixes countryside with unknown.

Cost      City and zip-level detail is lost: two loans in the same state
          look alike on location.

### D-061 | 2026-11-05 | Missing values get their own bin only when it can stand

Context   Missing values on train (S10), after D-060: original_dti_ratio
          12,841 (9.1%), mostly 2012 HARP loans (S04); eight other fields
          under 0.06% each - credit_score 83, number_of_borrowers 47,
          number_of_units 40, first_time_homebuyer 21, original_cltv 6,
          original_ltv 5, mi_percentage 2, property_type 1.
          On train the DTI-missing loans default at 1.70% against 2.62%
          for the rest, so their own bin carries information.

Decision  A field's missing values get their own bin when they are 5% or
          more of train - only original_dti_ratio. Smaller ones are filled
          with a value learned on train (the median for numbers, the most
          common value for categories) and applied unchanged to
          validation, test and oot. Extends D-036 to every field.

Rejected  A missing bin for every field - eight bins of 0 to 2 defaults,
          so their WoE is noise. Dropping loans with any missing value -
          loses the 12,841 DTI-missing loans, mostly HARP, and skews the
          sample; a real applicant cannot be refused a score for one
          empty field.

Cost      Up to 205 filled values are treated as typical even if their
          emptiness meant something.

Revisited 2026-11-06: after D-062, original_dti_ratio is missing for 1.97%
          of train (2,592 loans), under the 5% line, so it is filled with the
          train median like the other fields; no field keeps a missing bin.
          Its default rate, 3.13% against 2.62%, rests on 81 defaults and
          is within luck.

### D-062 | 2026-11-06 | HARP refinances out of the model's scope; channel as retail vs third party

Context   Drift checks on train across 2005-2012 (S10). HARP loans exist only
          in 2012. Across all of train they default at 1.34%, below the 2.54%
          average, but within 2012 they default at 1.34% against 0.14% for
          other 2012 loans: about 10 times riskier. They look safe only
          because 2012 was a calm year (Simpson's paradox). They are also
          measured differently - no DTI collected, LTV up to 684 - so the
          same signal sat in the DTI-missing and LTV-over-100 bins, and the
          program ended in 2018. Separately, channel codes changed in 2008:
          only R and T before, B and C after, and no T in 2012.

Decision  HARP refinances are excluded in every set: harp_refinance is the
          first exclusion reason in build_pd_target.sql (allowed by sql/19).
          19,203 loans leave the model and 265,433 stay. harp_indicator is
          left out of the feature list, since it is now N for every loan.
          channel enters the model as retail (R) vs third party (B, C and T
          together), which means the same thing in every year.
          Together with D-061, SUPERSEDES the DTI part of D-036.

Rejected  Dropping only harp_indicator and keeping the loans - the backwards
          signal stays inside the LTV and DTI-missing bins. Keeping
          everything - the model would learn that HARP is safe. Dropping
          channel, or keeping its four codes - T only marks pre-2008 loans,
          and B and C are learned mostly from 2012.

Cost      The model is not built for HARP-style refinances. 2012 in train
          shrinks from 28,794 to 18,537 loans; 2005-2008 are unchanged.
          About a day of rebuild.

### D-063 | 2026-11-08 | Binning rules and the scorecard's nine features

Context   S10 binned 16 features on train with optbinning: each bin at
          least 5% of train, default rate moving one way across bins, at
          most 8 bins. IV on train: credit_score 1.00, original_ltv 0.41,
          rate_spread 0.36, original_cltv 0.36, original_dti_ratio 0.32,
          mi_percentage 0.25, number_of_borrowers 0.24, loan_term 0.21,
          property_state 0.17, channel 0.08, original_upb 0.03, five
          others under 0.02. The same bins applied unchanged to
          validation kept every IV close, but in five features two
          neighbouring bins swapped order: bins with almost the same
          default rate, or with about 30 defaults in validation. After
          WoE, original_ltv and original_cltv correlate 0.89, original_ltv
          and mi_percentage 0.66. By vintage, the property_state groups
          keep their order in 2006-2008 but not in 2005; 2012 has too few
          defaults to tell.

Decision  Nine features: credit_score, original_ltv, rate_spread,
          original_dti_ratio, mi_percentage, number_of_borrowers,
          loan_term, property_state, channel. rate_spread,
          original_dti_ratio and property_state are rebinned with at
          least 10% of train per bin and at least 0.3 points of default
          rate between neighbours; after that no bins swap on validation.
          IV train / validation: credit_score 1.00 / 1.08, original_ltv
          0.41 / 0.40, rate_spread 0.33 / 0.34, original_dti_ratio
          0.32 / 0.26, mi_percentage 0.25 / 0.24, number_of_borrowers
          0.24 / 0.23, loan_term 0.21 / 0.23, property_state 0.16 / 0.17,
          channel 0.08 / 0.11. Bins are learned on train; validation was
          used only to check and choose. Test and oot are untouched.

Rejected  Keeping original_cltv - a twin of original_ltv (0.89) and
          weaker on both sets. Keeping original_upb - weak (0.03), and it
          rises with house prices vintage after vintage, a year marker.
          Keeping loan_purpose, first_time_homebuyer, property_type and
          occupancy_status - under 0.02 on train and validation;
          number_of_units has a single bin. Dropping property_state - its
          worst group is the worst in every vintage. Rebinning until every
          feature passes - that would fit the bins to validation.

Cost      property_state partly measures where the 2007 crash hit, so in
          a calm year like 2017 it may rank less well; S12 shows it, and
          S14 takes the fair-lending question. mi_percentage overlaps
          original_ltv; S11 tests whether it adds anything. Bigger bins
          cost a little IV on train.

### D-064 | 2026-11-18 | Mortgage insurance dropped from the scorecard

Context   First logistic regression on the 9 WoE features (S11, train
          only). Eight coefficients came out negative, as they should.
          mi_percentage came out positive (+0.075) with a p-value of
          0.23. Mortgage insurance is required above 80% LTV, so MI was
          almost copying LTV and adding nothing about default.

Decision  Drop mi_percentage from the model and refit on 8 features.
          Without it, nothing changed much except LTV: its coefficient
          went from -0.736 to -0.675 and its standard error halved (0.059
          to 0.030). The other seven moved by 0.003 or less. MI stays
          binned, so the S10 binning tables are still reproduced.

Rejected  Keeping MI. Its sign said a safer MI bin means more default,
          and its p-value could not tell it apart from zero.

Cost      PD loses MI. It may still be useful in LGD (Project 2).

### D-065 | 2026-11-18 | Score scale: 600 points at 50:1 odds, PDO 20

Context   The scorecard turns each loan's log-odds of default into
          points. Three numbers set the scale: a base score, the
          good:bad odds it stands for, and the points that double the
          odds (PDO). Any choice ranks loans the same and gives the same
          PDs; only the labels change.

Decision  600 points = 50:1 odds, PDO 20. The common textbook scale and
          easy to follow: every 20 points down halves the odds. With the
          8 features of D-064, scores run from 476 to 764 and an average
          train loan scores 592.

Rejected  600 at 30:1 (PDO 20) and 660 at 72:1 (PDO 40). Same ranking
          and same PDs, so nothing gained over the simpler scale.

Cost      None to the model. The scale changes how scores look, not
          which loans rank riskier or their PD.

### D-066 | 2026-11-22 | Freeze the PD scorecard as pd_scorecard_v1

Context   No fitted model is saved: every run refits the fill values,
          binners and coefficients on train. The refit gives the same
          answer today (S11 notebook rerun on 22 Nov matched), but a
          package update, a database reload or a config edit would
          change the model without any error. Test and 2017 are scored
          once in S12, and calibration, PSI monitoring and the API must
          all use the same model that was measured.

Decision  Fit once on train and save it as models/pd_scorecard_v1.pkl:
          train fill values, the 9 binners, intercept and 8
          coefficients, and the scaling numbers. Coefficients are saved
          as plain numbers, not the statsmodels result, which carries
          the train rows. A metadata file records fit date, git commit,
          train loans and defaults, and package versions. Test, 2017 and
          every later step score only from this file. Two tests guard
          it: F05Q10000006 scores 518.59, and frozen scores equal refit
          scores on every validation loan. Any refit is a new version
          with its own entry.

Rejected  Refit on every run - the model could change silently, and an
          API cannot refit 131,366 loans for each request. A readable
          text model (bin edges, WoE, coefficients) with its own scorer -
          a second scorer that must match optbinning on every loan;
          possible later.

Cost      The file loads only with the pinned package versions (pandas,
          optbinning, scikit-learn, statsmodels). A pickle file can run
          code when opened, so only files built by this project are
          loaded.

Update    2026-11-22: CI failed because pandas on the local PC stores
          text such as CA, TX or R with a helper package, pyarrow, and
          the property_state and channel bins were saved in that form.
          pyarrow was installed locally (it came with Streamlit) but was
          not in requirements.txt, and GitHub installs only what
          requirements.txt lists. Fixed by pinning pyarrow 25.0.1 in
          requirements.txt.

### D-067 | 2026-12-01 | Calibrator fitted on validation, Platt unless isotonic clearly wins

Context   pd_scorecard_v1 (D-066) ranks well, but its PDs are only as right
          as the years it learned from. On train the average PD equals the
          default rate (2.63%), forced by the intercept. By score band,
          bands 1-5 match the actual rate (0.93-1.02 times); the safest
          bands drift high but rest on a few defaults (band 10: 8 expected,
          4 actual). Test and 2017 stay sealed (D-056), so the calibrator
          can be fitted only on train or validation.

Decision  Fit the calibrator on validation (43,790 loans, 1,152 defaults),
          on top of v1 scores, without changing v1. Platt scaling is the
          default. Isotonic regression replaces it only if it has the lower
          Brier score in all 5 folds of a 5-fold cross-validation on
          validation; by chance alone that happens 1 time in 32. A method
          whose final fit gives any loan a PD of exactly 0 is out. The
          chosen method is refitted on all of validation and saved as
          pd_calibrator_v1 with its own card. Test and 2017 grade it once
          each.

Rejected  Fitting on train: v1 was fitted on train by logistic regression,
          so Platt on train returns a = 0, b = 1 and changes nothing
          (checked 1 Dec). Fitting on 2017: uses the exam answers for a
          choice, and 2017 would no longer test calibration; the 2017 level
          question is D-068. Flooring isotonic at a minimum PD: the floor
          would be a new choice, and the safest steps would still rest on a
          few defaults.

Cost      Validation has a third of train's defaults, so the calibrator is
          noisier, mostly at the safe end. Validation was already used for
          choices in S10 and S11, so its fit may be slightly flattering;
          test is the clean check.

### D-068 | 2026-12-02 | PD level kept as the 2005-2012 level; the 2017 gap is reported, not fixed

Context   With pd_calibrator_v1 (D-067) the PDs fit 2005-2012: on test the
          average PD is 2.59% against 2.64% actual, no score band is beyond
          luck and Hosmer-Lemeshow is 11.2. On 2017 the ranking holds (AUC
          0.798) but the average PD is 2.90% against 0.80% actual, 3.6 times
          too high: bands 1-8 are 2.2 to 4.3 times too high, 8 of 10 bands
          are beyond luck and Hosmer-Lemeshow is 776. The shape holds and the
          level moved with the economy. 2005-2012 includes the 2007-2008
          crisis, so the PDs carry a crisis-heavy average level, while 2017
          was a calm year.

Decision  Keep the level. Read v1 + pd_calibrator_v1 PDs as the 2005-2012
          level - a fixed, crisis-heavy average, closer to through-the-cycle
          than point-in-time - and report the 2017 gap as the point-in-time
          gap. The adjustment to current and forecast conditions belongs to
          the IFRS 9 work in Project 4, with macro data (D-055). 2017 stays an
          unused, clean test. Two limits go with every PD: it is a 24-month
          default rate (D-051), not the 12-month PD of Basel or IFRS 9 stage
          1; and 2.63% is a sample rate with equal loans per quarter (D-033),
          not a portfolio rate.

Rejected  Anchoring the level to 2017 (shifting a so 2017 averages 0.80%):
          uses 2017 outcomes for a choice, so 2017 no longer tests the level,
          and ties the PDs to one calm year; in a downturn like 2007-2008
          they would be far too low. Anchoring to a long-run default rate
          from many more vintages: the right next step, but it needs data not
          yet loaded (the full standard data, D-035, or more sample years).

Cost      Used as they stand, the PDs overstate risk about 3.6 times in a
          calm year like 2017, which would overprice loans and overstate
          provisions. Any use must apply a point-in-time adjustment first.

### D-069 | 2026-12-04 | Demo app scores from an exact export of v1

Context   The live demo (D-008) must score a typed-in loan with exactly
          pd_scorecard_v1 and pd_calibrator_v1. Loading the pickle in the
          app needs pandas, optbinning, scikit-learn and statsmodels at the
          versions on its card (load_model stops otherwise). The points
          table in docs/s11_scorecard.csv shows rounded cut points:
          rate_spread splits at -0.3490, 0.1525 and 0.3625 but is shown as
          -0.35, 0.15 and 0.36, so a spread of 0.152 would get the wrong
          bin.

Decision  scripts/export_app_model.py reads the frozen v1 once and writes
          app/model_v1.json: exact cut points, state groups, points per
          bin, train fill values, the Platt a and b, the band edges from
          train scores (as in S12) and the SHA-256 of the pickle. The app
          scores only from that file, with the same stop rules and fills
          as src/model. It reads no database and holds no secrets; the S00
          app and its Neon credential (D-013) are deleted. A CI test
          scores the same loans through the export and through
          freeze.score_set and fails on any difference; another fails if
          the pickle's hash changes.
          Checked 4 Dec: 5,052 made-up loans (5,000 random, plus every
          cut point and the value just below it) score the same both
          ways, within 1e-9 points and 1e-12 in PD; the pickle's hash
          matches (tests/test_app_scoring.py, 15 tests).

Rejected  Loading the pickle in the app - a heavy install and a version
          lock on four packages, for the same numbers. Reading the points
          table CSV - rounded cut points.

Cost      Two copies of v1's numbers exist; only the test keeps them
          equal. A refit means a new export and a new test, never an edit
          of model_v1.json.
