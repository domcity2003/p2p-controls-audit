# Purchase-to-Pay Controls Audit

![Python](https://img.shields.io/badge/Python-3.12-2a78d6) ![DuckDB](https://img.shields.io/badge/DuckDB-SQL-2a78d6) ![dbt](https://img.shields.io/badge/dbt--core-models%20%2B%20tests-2a78d6) ![PM4Py](https://img.shields.io/badge/PM4Py-process%20mining-2a78d6) ![Data](https://img.shields.io/badge/data-BPI%202019%20(CC%20BY%204.0)-52514e) ![Tests](https://img.shields.io/badge/tests-dbt%20%2B%20pytest%20passing-0ca30c)

> An internal-audit style test of a real multinational's purchasing process: every one of **251,734 purchase-order items** (EUR 996.8M, 1,975 vendors) from the public BPI Challenge 2019 log, tested for three-way match, change control and segregation of duties, plus process mining, the month-end GR/IR accrual and audit statistics. Built by a finance person learning data tooling; not a production audit.

| Items tested | Follow the intended flow | Fail a money-relevant control | GR/IR accrual at year end |
|:---:|:---:|:---:|:---:|
| **251,734** (100%) | **83.6%** | **4.9%** (EUR 168.2M) | **EUR 58.8M** (28.6% over 90 days) |

**Read the write-ups:** [audit findings memo (PDF, 2 pages)](outputs/audit_findings_memo.pdf) &nbsp;|&nbsp; [control matrix](CONTROLS.md) &nbsp;|&nbsp; [all results](outputs/results.json)

Every number on this page is written by the code from `outputs/results.json`; none is typed by hand.

## Findings

![Control exceptions by control](docs/controls.png)

| | Finding | Items | Rate | EUR exposure |
|---|---|---:|---:|---:|
| F1 | Price changed after goods or invoice were booked (P2P-05) | 3,406 | 1.45% | EUR 95.0M |
| F2 | Same user books an invoice and clears its payment (P2P-10) | 2,526 | 1.49% | EUR 61.5M |
| F3 | Same user orders and confirms receipt (P2P-09) | 5,149 | 2.79% | EUR 84.9M |
| F4 | After-the-fact PO: invoice dated before the PO existed (P2P-04) | 3,502 | 1.67% | EUR 48.1M |
| F5 | Quantity changed after receipt (P2P-06) | 2,866 | 1.22% | EUR 24.8M |

**What works:** three-way match mostly holds. Only 0.37% of paid 3-way items (674 items, EUR 1.2M) were paid with no net goods receipt, invoice-before-receipt on GR-based items had 0 exceptions, and no user both orders and books the invoice (0 items).

## Process conformance

PM4Py and rule checks compare each item's real path with the intended flow for its category. Overall **83.6%** conform. The top deviation is `PO>QTY>GR>IR>CLR` in '3-way match, invoice before GR' (7,452 items, quantity changed).

| Category | Items | Variants | Conform | Most common deviation |
|---|---:|---:|---:|---|
| 3-way match, invoice after GR | 15,182 | 582 | 79.6% | `PO>PRC>GR>IR>CLR` (575, price changed) |
| 3-way match, invoice before GR | 221,010 | 1,304 | 83.5% | `PO>QTY>GR>IR>CLR` (7,452, quantity changed) |
| 2-way match | 1,044 | 13 | 97.6% | `PO>DEL` (5, PO item deleted) |
| Consignment | 14,498 | 44 | 88.2% | `PO>QTY>GR` (778, quantity changed) |

<sub>PO = PO created, PRC / QTY = price / quantity change, GR = goods receipt, IR = invoice receipt, CLR = invoice cleared, DEL = item deleted.</sub>

## Month-end close: GR/IR accrual

![GR/IR accrual by month end, stacked by age](docs/grir.png)

At 2018-12-31: **14,545 items, EUR 58.8M** received but not invoiced (upper bound). Ageing: 0-30 days EUR 25.4M, 31-60 EUR 11.6M, 61-90 EUR 5.0M, over 90 EUR 16.8M. Quarter ends: 2018-03-31 EUR 23.7M, 2018-06-30 EUR 50.3M, 2018-09-30 EUR 41.9M, 2018-12-31 EUR 58.8M. The monthly roll-forward (opening + receipts - invoiced - reversed = closing) ties to EUR 0.

## Audit statistics

<p><img src="docs/benford.png" width="49%" alt="Benford first-digit test"> <img src="docs/sampling.png" width="49%" alt="Sample vs census"></p>

- **Benford's law:** MAD 0.0047 = close conformity (n = 211,322). Chi-square 682 vs critical 15.5 rejects, as it always does at this size. 104 of 119 vendors with 300+ items fail on their own, which is expected for catalog prices.
- **Sample vs census:** after-the-fact POs are 1.67% in the census. A 60-item attribute sample found 2 and could only bound the rate at 10.12%; 200 items gave 5.83%. Over 10,000 simulated audits the bound covered the true rate 96.7% of the time at n=200.
- **Duplicate-payment candidates:** 1,723 pairs (1,817 items, 169 vendors): same vendor and value (>= EUR 1,000), different PO, cleared 1-7 days apart. 190,827 same-minute pairs were excluded as bulk payment runs. These are leads, not proven duplicates.

## How it works

```mermaid
flowchart LR
    A["BPI 2019 XES<br/>728 MB, MD5-checked"] --> B[("DuckDB<br/>raw events")]
    B --> C["dbt<br/>staging, fct_item,<br/>fct_item_controls"]
    C --> D["Control tests<br/>100% of items"]
    C --> E["PM4Py<br/>conformance"]
    C --> F["GR/IR accrual<br/>and ageing"]
    C --> G["Benford, duplicates,<br/>sampling"]
    D & E & F & G --> H["results.json"]
    H --> I["README, memo PDF,<br/>CONTROLS.md, charts"]
```

### Run it

Needs [uv](https://docs.astral.sh/uv/), about 3 GB free disk and about 15 minutes.

```
uv run python run_all.py
```

One command downloads the data, loads DuckDB, builds the dbt models and runs the dbt tests, runs the analysis, draws the charts, writes `CONTROLS.md`, the memo PDF and this README, then runs the unit tests. The CSVs behind every table are in `outputs/`.

## Data

BPI Challenge 2019, Boudewijn van Dongen (2019), 4TU.ResearchData, [doi:10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1). License CC BY 4.0. 251,734 items, 1,595,923 events, 2018 data from a multinational coatings company; company, vendor and user names are anonymised. The raw file is not in git (`data/raw/` is ignored).

## Limits

- The log has **one net value per item**, in **EUR**, and no invoice amounts or quantities. So 'invoice vs PO value' is tested as item value at first invoice vs at PO creation (1,502 exceptions in `P2P-03`); true invoice-vs-PO amount matching is not possible.
- The GR/IR amount uses the full item value and ignores partial deliveries, so it is an upper bound.
- User IDs are anonymised and roles are not given, so segregation findings are potential conflicts. 'NONE' and batch users are ignored.
- Vendor values are anonymised by a linear scaling; Benford and duplicates use those scaled values.
- 95 events (80 items) have impossible dates (1948 to 2008); they stay in the control census and are excluded from the accrual and duplicate tests.
- Candidate duplicates and vendor-level Benford failures are leads for review, not findings of error or fraud.

<details>
<summary><b>Method details</b></summary>

- **Stack:** DuckDB + dbt-core (staging, `fct_item`, `fct_item_controls`, duplicate-payment and GR/IR models), PM4Py, scipy, matplotlib.
- **Control tests:** one boolean per control per item in `fct_item_controls`; the rate is exceptions over the applicable population. EUR exposure is the item's net value.
- **Process mining:** core activities only (PO, goods receipt, invoice receipt, clear invoice, cancellations, price and quantity changes, deletion), repeats collapsed. Each category has an intended flow written as a PM4Py process tree and as an equivalent regular expression. The regex decides fit for all variants; PM4Py optimal alignments on the 150 most frequent variants per category agree with it 150/150, 150/150, 13/13, 44/44 (in category order above). Items still open at the end of the log are not deviations. Any price or quantity change counts as a deviation, including harmless ones before receipt. The inductive-miner trees are in `outputs/process_mining.json`.
- **GR/IR:** at each 2018 month end, items with a net goods receipt, no net invoice receipt and not deleted; aged from the first goods receipt. The log starts in 2018, so January's opening balance is zero by construction.
- **Statistics:** Benford first digit (chi-square, df 8, and Nigrini's MAD bands); exact (Clopper-Pearson) one-sided 95% bounds for attribute samples, drawn with a fixed seed from rows in a fixed order so reruns give the same sample.

</details>

<details>
<summary><b>Tests</b></summary>

dbt: unique and not-null keys, accepted category values, relationships, plus singular tests that row counts match the published 251,734 / 1,595,923, events are chronological per item, every item has one PO creation, and values and ages are non-negative. pytest: Benford on log-uniform data passes and on uniform digits fails, the n=59 rule of three, sampling coverage and unbiasedness, the GR/IR roll-forward identity and the conformance regexes.

</details>

<details>
<summary><b>Prior art and credit</b></summary>

- The dataset and challenge: van Dongen / BPI Challenge 2019 and its participants' reports on 4TU, which describe the four item categories.
- PM4Py (Fraunhofer FIT, AGPL v3) for process trees, alignments and discovery; dbt-core and dbt-duckdb; DuckDB.
- Attribute-sampling and Benford thresholds follow standard audit practice (Nigrini's MAD bands; exact binomial bounds). No code was copied from other BPI 2019 analyses; the control definitions and the dbt models are original to this repo.

</details>
