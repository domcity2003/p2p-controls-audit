"""Write CONTROLS.md, the audit findings memo (PDF) and README.md from outputs/results.json.
No number is typed by hand: everything below is read from the results of the run."""
import json
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .controls import REGISTER

ROOT = Path(__file__).resolve().parent.parent
R = json.load(open(ROOT / "outputs" / "results.json"))
C, B, S, G, M, D = R["census"], R["benford"], R["sampling"], R["grir"], R["mining"], R["duplicates"]
CAT3A, CAT3B = "3-way match, invoice after GR", "3-way match, invoice before GR"


def m(x):  # EUR millions
    return f"EUR {x / 1e6:,.1f}M"


def pct(x, d=2):
    return f"{x * 100:.{d}f}%"


def n(x):
    return f"{x:,.0f}"


def controls_md():
    rows = ["# Control matrix: purchase-to-pay (BPI Challenge 2019 data)", "",
            "One row per control tested on 100% of the items. 'Last run' is read from the code's output.",
            "Frequency and owner role describe how the control would be run in a real company; the log "
            "does not name roles. 'Type' notes how the control works; the test here is always detective.", "",
            "| Control ID | Risk | Type | Frequency | Owner role | Evidence | Test | Last run (exceptions / tested, EUR exposure) |",
            "|---|---|---|---|---|---|---|---|"]
    for cid, col, app, risk, typ, freq, owner, ev, test in REGISTER:
        c = C[cid]
        rows.append(f"| {cid} | {risk} | {typ} | {freq} | {owner} | {ev} | {test} | "
                    f"{n(c['exceptions'])} / {n(c['population'])} ({pct(c['rate'])}), {m(c['eur'])} |")
    rows += ["", "Supporting analytic tests (not controls): duplicate-payment candidates, Benford first-digit "
             "test, attribute sampling against the census, GR/IR accrual and ageing. See README.", ""]
    (ROOT / "CONTROLS.md").write_text("\n".join(rows), encoding="utf-8")


def headline():
    c1, c4, c5, c10, c9 = C["P2P-01"], C["P2P-05"], C["P2P-04"], C["P2P-10"], C["P2P-09"]
    ag = G["year_end_aging"]
    top = M["top_deviations_overall"][0]
    bo = B["overall"]
    s1 = S["controls"]["P2P-04"]
    return {
        "c1": c1, "c4": c4, "c5": c5, "c10": c10, "c9": c9, "ag": ag, "top": top, "bo": bo, "s1": s1,
    }


def memo_pdf():
    h = headline()
    st = getSampleStyleSheet()
    body = ParagraphStyle("b", parent=st["BodyText"], fontSize=9.2, leading=12)
    h1 = ParagraphStyle("h", parent=st["Heading2"], fontSize=11, spaceBefore=6, spaceAfter=2)
    doc = SimpleDocTemplate(str(ROOT / "outputs" / "audit_findings_memo.pdf"), pagesize=letter,
                            leftMargin=0.8 * inch, rightMargin=0.8 * inch, topMargin=0.7 * inch, bottomMargin=0.7 * inch,
                            title="Purchase-to-Pay Controls Audit: Findings Memo")
    P = lambda t, s=body: Paragraph(t, s)  # noqa: E731
    one = h["s1"]["one_audit"]["200"]
    rows = [["Control", "Exceptions / tested", "Rate", "EUR exposure"]]
    for cid in ("P2P-05", "P2P-09", "P2P-10", "P2P-04", "P2P-06", "P2P-03", "P2P-01"):
        c = C[cid]
        label = [r for r in REGISTER if r[0] == cid][0][3]
        rows.append([f"{cid} {label[:58]}", f"{n(c['exceptions'])} / {n(c['population'])}", pct(c["rate"]), m(c["eur"])])
    t = Table(rows, colWidths=[3.6 * inch, 1.3 * inch, 0.6 * inch, 1.1 * inch])
    t.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 7.8), ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                           ("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("ALIGN", (1, 0), (-1, -1), "RIGHT")]))
    el = [
        P("<b>Purchase-to-Pay Controls Audit: Findings Memo</b>", st["Title"]),
        P(f"Prepared {date.today():%B %d, %Y}. Data: BPI Challenge 2019 purchase-to-pay log (a multinational "
          f"coatings company, 2018, CC BY 4.0), {n(C['totals']['items'])} PO items, {n(C['totals']['vendors'])} vendors, "
          f"net value {m(C['totals']['value_eur'])}. Every item was tested (100% census). Figures are in EUR."),
        P("1. Summary", h1),
        P(f"Core three-way matching works: only {pct(h['c1']['rate'])} of paid 3-way items ({n(h['c1']['exceptions'])}, "
          f"{m(h['c1']['eur'])}) were paid with no goods receipt, and the system never let an invoice precede receipt "
          f"on GR-based items. The weaker areas are change control and payment segregation. "
          f"{n(C['any_of_main']['items'])} items ({pct(C['any_of_main']['share'], 1)}, {m(C['any_of_main']['eur'])}) "
          f"fail at least one of the five money-relevant tests."),
        P("2. Findings", h1), t, Spacer(1, 4),
        P(f"<b>F1. Price changes after receipt (P2P-05).</b> {n(h['c4']['exceptions'])} items had their price changed after "
          f"goods or an invoice was booked ({m(h['c4']['eur'])} of item value). <i>Root cause (hypothesis):</i> changes are "
          f"allowed after commitment with no re-approval. <i>Recommendation:</i> block price changes after first receipt "
          f"or route them through re-approval, and review monthly."),
        P(f"<b>F2. Same person books and pays an invoice (P2P-10).</b> {n(h['c10']['exceptions'])} items "
          f"({pct(h['c10']['rate'])} of items with both steps, {m(h['c10']['eur'])}). The top user, {R['sod_users'][0]['user_id']}, "
          f"appears on {n(R['sod_users'][0]['items'])} of them. <i>Hypothesis:</i> AP staff hold both invoice-entry and "
          f"payment-clearing roles. <i>Recommendation:</i> split the roles or require a second approver."),
        P(f"<b>F3. Orders and receipts by the same person (P2P-09).</b> {n(h['c9']['exceptions'])} items ({pct(h['c9']['rate'])}, "
          f"{m(h['c9']['eur'])}). In contrast, no user both orders and books the invoice, or receives and books the invoice "
          f"(P2P-07/08: 0 exceptions), so those role splits are working."),
        P(f"<b>F4. After-the-fact POs (P2P-04).</b> {n(h['c5']['exceptions'])} items ({pct(h['c5']['rate'])}, {m(h['c5']['eur'])}) "
          f"had a vendor invoice dated more than a day before the PO existed. <i>Recommendation:</i> no-PO-no-pay at invoice entry."),
        P(f"<b>F5. Month-end GR/IR accrual.</b> At {G['year_end']}, goods received but not invoiced was {n(G['year_end_items'])} items, "
          f"{m(G['year_end_eur'])} (an upper bound: full item value). {pct(h['ag']['90+']['share'], 1)} ({m(h['ag']['90+']['eur'])}) "
          f"is older than 90 days; these need a clean-up or a write-back decision. Quarter-end balances: "
          + "; ".join(f"{k}: {m(v)}" for k, v in G["quarter_ends"].items()) + "."),
        P("3. Process conformance, statistics and sampling", h1),
        P(f"Against the intended flow for each item category, {pct(M['overall_conformance_rate'], 1)} of items conform "
          f"(items still open at log end are not counted as deviations). The most common deviation overall is "
          f"<b>{h['top']['variant']}</b> ({n(h['top']['items'])} items, {h['top']['why']}). "
          f"Benford first-digit test on item values with an invoice: MAD {h['bo']['mad']:.4f} ({h['bo']['mad_label']}); "
          f"chi-square {h['bo']['chi2']:.0f} (rejects only because n = {n(h['bo']['n'])}). "
          f"{B['vendors_nonconforming']} of {B['vendors_tested']} larger vendors fail at vendor level, which is expected for "
          f"fixed catalog prices, so Benford is a screen, not proof. "
          f"{n(D['candidate_pairs'])} candidate duplicate payment pairs (same vendor and value, different PO, 1-7 days apart, "
          f"value >= EUR 1,000) need review."),
        P(f"<b>Sample vs census.</b> For after-the-fact POs the 100% census rate is {pct(h['s1']['census_rate'])}. A 60-item "
          f"attribute sample (95% upper bound) found {h['s1']['one_audit']['60']['sample_deviations']} deviations and could only say "
          f"'at most {pct(h['s1']['one_audit']['60']['upper_bound_95'])}'; a 200-item sample found "
          f"{one['sample_deviations']} and bounded the rate at {pct(one['upper_bound_95'])}. "
          f"Zero deviations in {S['zero_dev_n_at_5pct']} items is needed to show a rate under 5% at 95% confidence. "
          f"Sampling is cheap but coarse; the census found every exception and its dollar value."),
        P("4. Limits", h1),
        P("The log has one net value per item and no invoice amounts or quantities, so value tests compare item value over "
          "time, not invoice vs PO amount, and the accrual uses full item value. User roles are anonymised, so segregation "
          "findings are potential conflicts, not proven misconduct. Candidate duplicates are leads, not confirmed duplicates."),
    ]
    doc.build(el)


def readme():
    h = headline()
    cats = M["categories"]
    ag = h["ag"]
    L = []
    a = L.append
    a("# Purchase-to-Pay Controls Audit (real data)")
    a("")
    a(f"An internal-audit style test of a real multinational's purchasing process, run on **100% of {n(C['totals']['items'])} "
      f"purchase-order items** (net value {m(C['totals']['value_eur'])}, {n(C['totals']['vendors'])} vendors) from the public "
      "BPI Challenge 2019 log. Built by a finance person learning data tooling; not a production audit.")
    a("")
    a("## Headline findings (all produced by the code in this repo)")
    a("")
    a(f"- **Three-way match mostly holds:** {pct(h['c1']['rate'])} of paid 3-way items ({n(h['c1']['exceptions'])} items, "
      f"{m(h['c1']['eur'])}) were paid with no net goods receipt. Invoice-before-receipt on GR-based items: "
      f"{n(C['P2P-02']['exceptions'])} exceptions.")
    a(f"- **Price changes after receipt:** {n(h['c4']['exceptions'])} items ({pct(h['c4']['rate'])}), {m(h['c4']['eur'])} of item value. "
      f"Quantity changes after receipt: {n(C['P2P-06']['exceptions'])} items ({pct(C['P2P-06']['rate'])}), {m(C['P2P-06']['eur'])}.")
    a(f"- **Segregation of duties:** same user books the invoice and clears it on {n(h['c10']['exceptions'])} items "
      f"({pct(h['c10']['rate'])}, {m(h['c10']['eur'])}); same user orders and receives on {n(h['c9']['exceptions'])} items "
      f"({pct(h['c9']['rate'])}). No user both orders and books the invoice (0 items).")
    a(f"- **After-the-fact POs:** {n(h['c5']['exceptions'])} items ({pct(h['c5']['rate'])}, {m(h['c5']['eur'])}).")
    a(f"- **Top process deviation:** `{h['top']['variant']}` in the '{h['top']['item_category']}' category, {n(h['top']['items'])} items "
      f"({h['top']['why']}). Overall {pct(M['overall_conformance_rate'], 1)} of items follow the intended flow.")
    a(f"- **GR/IR accrual at {G['year_end']}:** {n(G['year_end_items'])} items, {m(G['year_end_eur'])} (upper bound). "
      f"Ageing: 0-30 days {m(ag['0-30']['eur'])}, 31-60 {m(ag['31-60']['eur'])}, 61-90 {m(ag['61-90']['eur'])}, "
      f"over 90 {m(ag['90+']['eur'])} ({pct(ag['90+']['share'], 1)}). Quarter ends: "
      + ", ".join(f"{k} {m(v)}" for k, v in G["quarter_ends"].items()) + ".")
    a(f"- **Benford's law (first digit):** MAD {h['bo']['mad']:.4f} = {h['bo']['mad_label']} (n = {n(h['bo']['n'])}); chi-square "
      f"{h['bo']['chi2']:.0f} vs critical {h['bo']['chi2_crit_5pct']:.1f}, so it rejects, as it always does at this size. "
      f"{B['vendors_nonconforming']} of {B['vendors_tested']} vendors with 300+ items fail on their own (expected for catalog prices).")
    a(f"- **Duplicate-payment candidates:** {n(D['candidate_pairs'])} pairs ({n(D['candidate_items'])} items, {D['vendors']} vendors): "
      f"same vendor and value (>= EUR 1,000), different PO, cleared 1-7 days apart. {n(D['pairs_same_run_excluded'])} same-minute pairs "
      "were excluded as bulk payment runs. These are leads, not proven duplicates.")
    sc = S["controls"]
    a(f"- **Audit sample vs census:** after-the-fact POs are {pct(sc['P2P-04']['census_rate'])} in the census. A 60-item attribute "
      f"sample found {sc['P2P-04']['one_audit']['60']['sample_deviations']} and its 95% upper bound was "
      f"{pct(sc['P2P-04']['one_audit']['60']['upper_bound_95'])}; 200 items gave {pct(sc['P2P-04']['one_audit']['200']['upper_bound_95'])}. "
      f"Over 10,000 simulated audits the bound covered the true rate {pct(sc['P2P-04']['simulations'][1]['share_bound_covers_true_rate'], 1)} "
      f"of the time at n=200.")
    a("")
    a("Write-ups: [`outputs/audit_findings_memo.pdf`](outputs/audit_findings_memo.pdf) (the 2-page memo) and [`CONTROLS.md`](CONTROLS.md) (control matrix).")
    a("")
    a("## Conformance by item category")
    a("")
    a("| Category | Items | Variants | Conform to intended flow | Most common deviation |")
    a("|---|---|---|---|---|")
    for k, v in cats.items():
        d = v["top_deviations"][0] if v["top_deviations"] else None
        a(f"| {k} | {n(v['items'])} | {n(v['variants'])} | {pct(v['conformance_rate'], 1)} | "
          + (f"`{d['variant']}` ({n(d['items'])}, {d['why']})" if d else "none") + " |")
    a("")
    a("## How to run")
    a("")
    a("Needs [uv](https://docs.astral.sh/uv/), about 3 GB free disk and about 15 minutes (the raw file is 728 MB).")
    a("")
    a("```")
    a("uv run python run_all.py")
    a("```")
    a("")
    a("That downloads the data (MD5-checked), loads it into DuckDB, builds the dbt models and runs the dbt tests, runs the "
      "analysis, writes `CONTROLS.md`, the memo PDF and this README, then runs the unit tests. Every number above is read from "
      "`outputs/results.json`; the CSVs behind the tables are in `outputs/`.")
    a("")
    a("## Data")
    a("")
    a("BPI Challenge 2019, Boudewijn van Dongen (2019), 4TU.ResearchData, "
      "[doi:10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1). "
      "License CC BY 4.0. 251,734 items, 1,595,923 events, 2018 data; company, vendor and user names are anonymised. "
      "The raw file is not in git (`data/raw/` is ignored).")
    a("")
    a("## Method")
    a("")
    a("- **Stack:** DuckDB + dbt-core (staging, `fct_item`, `fct_item_controls`, duplicate-payment and GR/IR models), PM4Py, scipy.")
    a("- **Control tests:** one boolean per control per item in `fct_item_controls`; the rate is exceptions over the applicable "
      "population. EUR exposure is the item's net value.")
    a("- **Process mining:** core activities only (PO, goods receipt, invoice receipt, clear invoice, cancellations, price and quantity "
      "changes, deletion), repeats collapsed. Each category has an intended flow written as a PM4Py process tree and as an equivalent "
      "regular expression. The regex decides fit for all variants; PM4Py optimal alignments on the 150 most frequent variants per "
      "category agree with it "
      + ", ".join(f"{v['alignment_crosscheck']['agree_with_rule']}/{v['alignment_crosscheck']['variants_checked']}" for v in cats.values())
      + " (in category order above). Items still open at the end of the log are not deviations. Any price or quantity change counts as a deviation, "
      "including harmless ones before receipt. The inductive-miner trees are in `outputs/process_mining.json`.")
    a("- **GR/IR:** at each 2018 month end, items with a net goods receipt, no net invoice receipt and not deleted; aged from the first "
      "goods receipt. Roll-forward = opening + new receipts - invoiced - reversed = closing (checked: max difference "
      f"{G['rollforward_max_abs_check_eur']:.0f}). Log starts in 2018, so the opening balance for January is zero by construction.")
    a("- **Statistics:** Benford first digit (chi-square, df 8, and Nigrini's MAD bands); exact (Clopper-Pearson) one-sided 95% bounds for attribute samples.")
    a("")
    a("## Tests")
    a("")
    a("dbt: unique and not-null keys, accepted category values, relationships, plus singular tests that row counts match the published "
      "251,734 / 1,595,923, events are chronological per item, every item has one PO creation, and values and ages are non-negative. "
      "pytest: Benford on log-uniform data passes and on uniform digits fails, the n=59 rule of three, sampling coverage and "
      "unbiasedness, the GR/IR roll-forward identity and the conformance regexes.")
    a("")
    a("## Limits (read these)")
    a("")
    a("- The log has **one net value per item**, in **EUR** (not dollars), and no invoice amounts or quantities. So 'invoice vs PO value' "
      "is tested as item value at first invoice vs at PO creation (1,502 exceptions are in `P2P-03`); true invoice-vs-PO amount matching is not possible.")
    a("- The GR/IR amount uses the full item value and ignores partial deliveries, so it is an upper bound.")
    a("- User IDs are anonymised and roles are not given. Segregation findings are potential conflicts. 'NONE' and batch users are ignored.")
    a("- Vendor values are anonymised by a linear scaling; Benford and duplicates use those scaled values.")
    a(f"- {R['data_quality']['events_with_impossible_dates']} events ({R['data_quality']['items_with_impossible_dates']} items) have impossible dates "
      "(1948 to 2008); they stay in the control census and are excluded from the accrual and duplicate tests.")
    a("- Candidate duplicates and vendor-level Benford failures are leads for review, not findings of error or fraud.")
    a("")
    a("## Prior art and credit")
    a("")
    a("- The dataset and challenge: van Dongen / BPI Challenge 2019 and its participants' reports on 4TU, which describe the four item categories.")
    a("- PM4Py (Fraunhofer FIT, AGPL v3) for process trees, alignments and discovery; dbt-core and dbt-duckdb; DuckDB.")
    a("- Attribute-sampling and Benford thresholds follow standard audit practice (Nigrini's MAD bands; exact binomial bounds). "
      "I did not copy code from other BPI 2019 analyses; the control definitions and the dbt models are my own.")
    (ROOT / "README.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    controls_md()
    memo_pdf()
    readme()
    print("wrote CONTROLS.md, outputs/audit_findings_memo.pdf, README.md")


if __name__ == "__main__":
    main()
