# Purchase-to-Pay Controls Audit (real data)

An internal-audit style test of a real multinational's purchasing process, run on **100% of 251,734 purchase-order items** (net value EUR 996.8M, 1,975 vendors) from the public BPI Challenge 2019 log. Built by a finance person learning data tooling; not a production audit.

## Headline findings (all produced by the code in this repo)

- **Three-way match mostly holds:** 0.37% of paid 3-way items (674 items, EUR 1.2M) were paid with no net goods receipt. Invoice-before-receipt on GR-based items: 0 exceptions.
- **Price changes after receipt:** 3,406 items (1.45%), EUR 95.0M of item value. Quantity changes after receipt: 2,866 items (1.22%), EUR 24.8M.
- **Segregation of duties:** same user books the invoice and clears it on 2,526 items (1.49%, EUR 61.5M); same user orders and receives on 5,149 items (2.79%). No user both orders and books the invoice (0 items).
- **After-the-fact POs:** 3,502 items (1.67%, EUR 48.1M).
- **Top process deviation:** `PO>QTY>GR>IR>CLR` in the '3-way match, invoice before GR' category, 7,452 items (quantity changed). Overall 83.6% of items follow the intended flow.
- **GR/IR accrual at 2018-12-31:** 14,545 items, EUR 58.8M (upper bound). Ageing: 0-30 days EUR 25.4M, 31-60 EUR 11.6M, 61-90 EUR 5.0M, over 90 EUR 16.8M (28.6%). Quarter ends: 2018-03-31 EUR 23.7M, 2018-06-30 EUR 50.3M, 2018-09-30 EUR 41.9M, 2018-12-31 EUR 58.8M.
- **Benford's law (first digit):** MAD 0.0047 = close conformity (n = 211,322); chi-square 682 vs critical 15.5, so it rejects, as it always does at this size. 104 of 119 vendors with 300+ items fail on their own (expected for catalog prices).
- **Duplicate-payment candidates:** 1,723 pairs (1,817 items, 169 vendors): same vendor and value (>= EUR 1,000), different PO, cleared 1-7 days apart. 190,827 same-minute pairs were excluded as bulk payment runs. These are leads, not proven duplicates.
- **Audit sample vs census:** after-the-fact POs are 1.67% in the census. A 60-item attribute sample found 3 and its 95% upper bound was 12.42%; 200 items gave 2.35%. Over 10,000 simulated audits the bound covered the true rate 96.7% of the time at n=200.

Write-ups: [`outputs/audit_findings_memo.pdf`](outputs/audit_findings_memo.pdf) (the 2-page memo) and [`CONTROLS.md`](CONTROLS.md) (control matrix).

## Conformance by item category

| Category | Items | Variants | Conform to intended flow | Most common deviation |
|---|---|---|---|---|
| 3-way match, invoice after GR | 15,182 | 582 | 79.6% | `PO>PRC>GR>IR>CLR` (575, price changed) |
| 3-way match, invoice before GR | 221,010 | 1,304 | 83.5% | `PO>QTY>GR>IR>CLR` (7,452, quantity changed) |
| 2-way match | 1,044 | 13 | 97.6% | `PO>DEL` (5, PO item deleted) |
| Consignment | 14,498 | 44 | 88.2% | `PO>QTY>GR` (778, quantity changed) |

## How to run

Needs [uv](https://docs.astral.sh/uv/), about 3 GB free disk and about 15 minutes (the raw file is 728 MB).

```
uv run python run_all.py
```

That downloads the data (MD5-checked), loads it into DuckDB, builds the dbt models and runs the dbt tests, runs the analysis, writes `CONTROLS.md`, the memo PDF and this README, then runs the unit tests. Every number above is read from `outputs/results.json`; the CSVs behind the tables are in `outputs/`.

## Data

BPI Challenge 2019, Boudewijn van Dongen (2019), 4TU.ResearchData, [doi:10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1). License CC BY 4.0. 251,734 items, 1,595,923 events, 2018 data; company, vendor and user names are anonymised. The raw file is not in git (`data/raw/` is ignored).

## Method

- **Stack:** DuckDB + dbt-core (staging, `fct_item`, `fct_item_controls`, duplicate-payment and GR/IR models), PM4Py, scipy.
- **Control tests:** one boolean per control per item in `fct_item_controls`; the rate is exceptions over the applicable population. EUR exposure is the item's net value.
- **Process mining:** core activities only (PO, goods receipt, invoice receipt, clear invoice, cancellations, price and quantity changes, deletion), repeats collapsed. Each category has an intended flow written as a PM4Py process tree and as an equivalent regular expression. The regex decides fit for all variants; PM4Py optimal alignments on the 150 most frequent variants per category agree with it 150/150, 150/150, 13/13, 44/44 (in category order above). Items still open at the end of the log are not deviations. Any price or quantity change counts as a deviation, including harmless ones before receipt. The inductive-miner trees are in `outputs/process_mining.json`.
- **GR/IR:** at each 2018 month end, items with a net goods receipt, no net invoice receipt and not deleted; aged from the first goods receipt. Roll-forward = opening + new receipts - invoiced - reversed = closing (checked: max difference 0). Log starts in 2018, so the opening balance for January is zero by construction.
- **Statistics:** Benford first digit (chi-square, df 8, and Nigrini's MAD bands); exact (Clopper-Pearson) one-sided 95% bounds for attribute samples.

## Tests

dbt: unique and not-null keys, accepted category values, relationships, plus singular tests that row counts match the published 251,734 / 1,595,923, events are chronological per item, every item has one PO creation, and values and ages are non-negative. pytest: Benford on log-uniform data passes and on uniform digits fails, the n=59 rule of three, sampling coverage and unbiasedness, the GR/IR roll-forward identity and the conformance regexes.

## Limits (read these)

- The log has **one net value per item**, in **EUR** (not dollars), and no invoice amounts or quantities. So 'invoice vs PO value' is tested as item value at first invoice vs at PO creation (1,502 exceptions are in `P2P-03`); true invoice-vs-PO amount matching is not possible.
- The GR/IR amount uses the full item value and ignores partial deliveries, so it is an upper bound.
- User IDs are anonymised and roles are not given. Segregation findings are potential conflicts. 'NONE' and batch users are ignored.
- Vendor values are anonymised by a linear scaling; Benford and duplicates use those scaled values.
- 95 events (80 items) have impossible dates (1948 to 2008); they stay in the control census and are excluded from the accrual and duplicate tests.
- Candidate duplicates and vendor-level Benford failures are leads for review, not findings of error or fraud.

## Prior art and credit

- The dataset and challenge: van Dongen / BPI Challenge 2019 and its participants' reports on 4TU, which describe the four item categories.
- PM4Py (Fraunhofer FIT, AGPL v3) for process trees, alignments and discovery; dbt-core and dbt-duckdb; DuckDB.
- Attribute-sampling and Benford thresholds follow standard audit practice (Nigrini's MAD bands; exact binomial bounds). I did not copy code from other BPI 2019 analyses; the control definitions and the dbt models are my own.
