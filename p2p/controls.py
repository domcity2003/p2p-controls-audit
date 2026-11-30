"""Control register, census (100%) control tests, duplicate payments, Benford and sampling.

All tests read the dbt marts in DuckDB. Results go to outputs/*.csv and a dict that the
report step turns into the README and the memo, so every published number comes from a run.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import stats

# id, mart column, applicable-population column, risk, type, frequency, owner role, evidence, test description
REGISTER = [
    ("P2P-01", "c01_cleared_without_gr", "app_c01",
     "Paying for goods that were never received (3-way match failure)",
     "Preventive (system three-way match)", "Every payment", "AP supervisor",
     "'Clear Invoice' event with a net goods-receipt count of zero",
     "Items in 3-way categories with a payment and no net goods receipt"),
    ("P2P-02", "c01b_invoice_before_gr_in_gr_based", "app_c01b",
     "Invoice booked before receipt where GR-based invoice verification should block it",
     "Preventive (system setting)", "Every invoice", "AP supervisor",
     "'Record Invoice Receipt' sequenced before the first 'Record Goods Receipt'",
     "GR-based items where first invoice receipt precedes first goods receipt"),
    ("P2P-03", "c02_value_differs_at_invoice", "app_c02",
     "Invoice booked against a PO value that no longer matches the original order",
     "Detective", "Monthly", "Procurement controller",
     "Item net value at first invoice receipt vs at PO creation",
     "Items where the two values differ (log has no separate invoice amount)"),
    ("P2P-04", "c03_after_the_fact_po", "app_c03",
     "Purchase committed without an approved PO (after-the-fact PO)",
     "Detective", "Monthly", "Procurement controller",
     "Vendor invoice date vs PO creation timestamp",
     "Vendor invoice dated more than 1 day before the PO was created"),
    ("P2P-05", "c04a_price_change_after_receipt", "app_c04",
     "Price altered after goods or invoice were already booked, bypassing approval",
     "Detective", "Monthly", "Procurement controller",
     "'Change Price' event sequenced after first goods or invoice receipt",
     "Items with at least one such price change"),
    ("P2P-06", "c04b_qty_change_after_receipt", "app_c04",
     "Quantity altered after receipt, hiding over- or under-delivery",
     "Detective", "Monthly", "Procurement controller",
     "'Change Quantity' event sequenced after first goods or invoice receipt",
     "Items with at least one such quantity change"),
    ("P2P-07", "c05a_same_user_po_and_invoice", "app_c05a",
     "One person can order and book the invoice (segregation of duties)",
     "Preventive (role design), detective test", "Quarterly", "Internal audit",
     "User IDs on 'Create Purchase Order Item' and 'Record Invoice Receipt'",
     "Items where a human user appears on both steps"),
    ("P2P-08", "c05b_same_user_gr_and_invoice", "app_c05b",
     "One person can confirm receipt and book the invoice (segregation of duties)",
     "Preventive (role design), detective test", "Quarterly", "Internal audit",
     "User IDs on 'Record Goods Receipt' and 'Record Invoice Receipt'",
     "Items where a human user appears on both steps"),
    ("P2P-09", "c05c_same_user_po_and_gr", "app_c05c",
     "One person can order and confirm receipt of the same goods (segregation of duties)",
     "Preventive (role design), detective test", "Quarterly", "Internal audit",
     "User IDs on 'Create Purchase Order Item' and 'Record Goods Receipt'",
     "Items where a human user appears on both steps"),
    ("P2P-10", "c05d_same_user_invoice_and_payment", "app_c05d",
     "One person can book an invoice and release its payment (segregation of duties)",
     "Preventive (role design), detective test", "Quarterly", "Internal audit",
     "User IDs on 'Record Invoice Receipt' and 'Clear Invoice'",
     "Items where a human user appears on both steps"),
]
MAIN_TESTS = [r[1] for r in REGISTER]


def q(con, sql):
    return con.execute(sql).fetchdf()


def census(con) -> dict:
    """100% control testing: rate and EUR exposure overall, by category and by vendor."""
    out, by_cat_rows, by_vendor_rows = {}, [], []
    base = q(con, "select * from fct_item_controls")
    for cid, col, app, *_ in REGISTER:
        pop = base[base[app]]
        exc = pop[pop[col]]
        out[cid] = {
            "column": col,
            "population": int(len(pop)),
            "exceptions": int(len(exc)),
            "rate": float(len(exc) / len(pop)) if len(pop) else 0.0,
            "eur": float(exc["value_eur"].sum()),
            "population_eur": float(pop["value_eur"].sum()),
        }
        for cat, g in pop.groupby("item_category"):
            ge = g[g[col]]
            by_cat_rows.append(dict(control=cid, item_category=cat, population=len(g),
                                    exceptions=len(ge), rate=len(ge) / len(g),
                                    exception_eur=ge["value_eur"].sum()))
        v = pop.groupby("vendor").agg(population=(col, "size"), exceptions=(col, "sum"),
                                      exception_eur=("value_eur", lambda s: 0.0))
        v["exception_eur"] = exc.groupby("vendor")["value_eur"].sum().reindex(v.index).fillna(0.0)
        v["rate"] = v["exceptions"] / v["population"]
        v = v[v["exceptions"] > 0].reset_index()
        v.insert(0, "control", cid)
        by_vendor_rows.append(v)
    by_cat = pd.DataFrame(by_cat_rows)
    by_vendor = pd.concat(by_vendor_rows, ignore_index=True).sort_values(
        ["control", "exception_eur"], ascending=[True, False])
    by_cat.to_csv("outputs/exceptions_by_category.csv", index=False)
    by_vendor.to_csv("outputs/exceptions_by_vendor.csv", index=False)
    # an item with at least one of the money-relevant exceptions
    main = ["c01_cleared_without_gr", "c03_after_the_fact_po", "c04a_price_change_after_receipt",
            "c04b_qty_change_after_receipt", "c05d_same_user_invoice_and_payment"]
    any_exc = base[main].any(axis=1)
    out["any_of_main"] = {"items": int(any_exc.sum()), "share": float(any_exc.mean()),
                          "eur": float(base.loc[any_exc, "value_eur"].sum())}
    out["totals"] = {"items": int(len(base)), "value_eur": float(base["value_eur"].sum()),
                     "vendors": int(base["vendor"].nunique())}
    # vendor concentration for the headline control(s)
    top = {}
    for cid in ("P2P-01", "P2P-04", "P2P-05", "P2P-10"):
        v = by_vendor[by_vendor.control == cid].head(5)
        tot = out[cid]["eur"] or 1
        top[cid] = [dict(vendor=r.vendor, exceptions=int(r.exceptions), eur=float(r.exception_eur),
                         share_of_control_eur=float(r.exception_eur / tot)) for r in v.itertuples()]
    out["top_vendors"] = top
    # SoD: which user pairs? (P2P-10) top users
    return out


def sod_users(con) -> pd.DataFrame:
    """Which users book the invoice AND clear it on the same item (P2P-10)."""
    df = q(con, """
        select u as user_id, count(*) as items
        from (select unnest(list_intersect(ir_users, clear_users)) as u from fct_item)
        group by 1 order by 2 desc""")
    df.to_csv("outputs/sod_invoice_and_payment_users.csv", index=False)
    return df


def duplicate_payments(con, min_value=1000.0) -> dict:
    d = q(con, "select * from fct_dup_payment_candidates")
    same_run = d[d.days_apart == 0]
    cand = d[(d.days_apart >= 1) & (d.value_eur >= min_value)].copy()
    cand.sort_values(["value_eur", "case_id", "matched_case_id"], ascending=[False, True, True]).to_csv("outputs/duplicate_payment_candidates.csv", index=False)
    items = pd.unique(cand[["case_id", "matched_case_id"]].values.ravel())
    return {
        "window_days": 7,
        "min_value_eur": min_value,
        "pairs_same_run_excluded": int(len(same_run)),
        "candidate_pairs": int(len(cand)),
        "candidate_items": int(len(items)),
        "candidate_eur_later_item": float(cand["value_eur"].sum()),
        "vendors": int(cand["vendor"].nunique()),
        "largest": cand.sort_values("value_eur", ascending=False).head(5)[
            ["vendor", "value_eur", "days_apart"]].to_dict("records"),
    }


def benford(con) -> dict:
    df = q(con, """select c.case_id, c.item_category, c.vendor, c.value_eur
                   from fct_item_controls c join fct_item i using (case_id)
                   where i.n_ir > 0 and c.value_eur > 0""")
    res = {"overall": stats.benford_test(df.value_eur), "by_category": {}}
    for cat, g in df.groupby("item_category"):
        if len(g) >= 300:
            res["by_category"][cat] = stats.benford_test(g.value_eur)
    rows = []
    for v, g in df.groupby("vendor"):
        if len(g) >= 300:
            t = stats.benford_test(g.value_eur)
            rows.append(dict(vendor=v, n=t["n"], mad=t["mad"], label=t["mad_label"], chi2=t["chi2"]))
    vend = pd.DataFrame(rows).sort_values("mad", ascending=False)
    vend.to_csv("outputs/benford_by_vendor.csv", index=False)
    res["vendors_tested"] = int(len(vend))
    res["vendors_nonconforming"] = int((vend.label == "nonconformity").sum())
    res["worst_vendors"] = vend.head(3).to_dict("records")
    return res


def sampling(con, seed=2019, tolerable=0.05) -> dict:
    """What would an auditor's attribute sample have concluded, vs the 100% census?"""
    # fixed row order, so the seeded sample picks the same items on every run
    base = q(con, "select * from fct_item_controls order by case_id")
    out = {"tolerable_rate": tolerable,
           "zero_dev_n_at_5pct": stats.zero_deviation_sample_size(0.05),
           "zero_dev_n_at_2pct": stats.zero_deviation_sample_size(0.02),
           "controls": {}}
    rng = np.random.default_rng(seed)
    for cid, col, app in [("P2P-01", "c01_cleared_without_gr", "app_c01"),
                          ("P2P-04", "c03_after_the_fact_po", "app_c03"),
                          ("P2P-10", "c05d_same_user_invoice_and_payment", "app_c05d")]:
        pop = base[base[app]].reset_index(drop=True)
        N, K = len(pop), int(pop[col].sum())
        one = {}
        for n in (60, 200, 500):
            idx = rng.choice(N, size=n, replace=False)
            k = int(pop.loc[idx, col].sum())
            one[n] = {"sample_deviations": k, "sample_rate": k / n,
                      "upper_bound_95": stats.clopper_pearson_upper(k, n)}
        sims = [stats.simulate_audits(N, K, n, tolerable, seed=seed + n) for n in (60, 200, 500, 1000)]
        out["controls"][cid] = {"population": N, "census_deviations": K, "census_rate": K / N,
                                "one_audit": one, "simulations": sims}
    pd.DataFrame([dict(control=c, **s) for c, v in out["controls"].items() for s in v["simulations"]]
                 ).to_csv("outputs/sampling_simulations.csv", index=False)
    return out
