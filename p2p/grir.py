"""Month-end close: goods received not invoiced (GR/IR) accrual, roll-forward and ageing.

The accrual population is built in dbt (fct_grir_snapshot). This module adds the roll-forward
between consecutive month ends and the 0-30 / 31-60 / 61-90 / 90+ day ageing.
"""
from __future__ import annotations

import pandas as pd

BUCKETS = [(0, 30, "0-30"), (31, 60, "31-60"), (61, 90, "61-90"), (91, 10**9, "90+")]


def bucket(age: int) -> str:
    for lo, hi, name in BUCKETS:
        if lo <= age <= hi:
            return name
    return "0-30"


def run(con) -> dict:
    s = con.execute("select * from fct_grir_snapshot").fetchdf()
    s["bucket"] = s["age_days"].map(bucket)
    periods = sorted(s["period_end"].unique())
    # how did each released item leave? (invoiced vs reversed/deleted)
    items = con.execute("""select case_id, first_ir_ts, n_deleted from fct_item""").fetchdf().set_index("case_id")

    aging, roll = [], []
    prev = set()
    prev_val = {}
    for p in periods:
        cur = s[s.period_end == p]
        cur_ids = set(cur.case_id)
        val = dict(zip(cur.case_id, cur.value_eur))
        for name in [b[2] for b in BUCKETS]:
            g = cur[cur.bucket == name]
            aging.append(dict(period_end=str(pd.Timestamp(p).date()), bucket=name,
                              items=len(g), eur=float(g.value_eur.sum())))
        added = cur_ids - prev
        released = prev - cur_ids
        inv = [c for c in released if pd.notna(items.at[c, "first_ir_ts"])
               and items.at[c, "first_ir_ts"] < pd.Timestamp(p) + pd.Timedelta(days=1)]
        other = [c for c in released if c not in set(inv)]
        opening = sum(prev_val.values())
        add_eur = sum(val[c] for c in added)
        rel_inv = sum(prev_val[c] for c in inv)
        rel_oth = sum(prev_val[c] for c in other)
        closing = sum(val.values())
        roll.append(dict(period_end=str(pd.Timestamp(p).date()), opening_eur=opening,
                         new_goods_received_eur=add_eur, invoiced_eur=-rel_inv,
                         reversed_or_deleted_eur=-rel_oth, closing_eur=closing,
                         check_eur=opening + add_eur - rel_inv - rel_oth - closing,
                         opening_items=len(prev), added_items=len(added), released_items=len(released),
                         closing_items=len(cur_ids)))
        prev, prev_val = cur_ids, val
    a = pd.DataFrame(aging)
    r = pd.DataFrame(roll)
    a.to_csv("outputs/grir_aging.csv", index=False)
    r.to_csv("outputs/grir_rollforward.csv", index=False)
    last = str(pd.Timestamp(periods[-1]).date())
    la = a[a.period_end == last].set_index("bucket")
    tot_eur = float(la.eur.sum())
    q4 = [str(pd.Timestamp(p).date()) for p in periods if pd.Timestamp(p).month in (3, 6, 9, 12)]
    return {
        "year_end": last,
        "year_end_items": int(la["items"].sum()),
        "year_end_eur": tot_eur,
        "year_end_aging": {b: {"items": int(la.at[b, "items"]), "eur": float(la.at[b, "eur"]),
                               "share": float(la.at[b, "eur"] / tot_eur)}
                           for b in la.index},
        "over_30_eur": float(la.loc[["31-60", "61-90", "90+"], "eur"].sum()),
        "over_60_eur": float(la.loc[["61-90", "90+"], "eur"].sum()),
        "over_90_eur": float(la.at["90+", "eur"]),
        "quarter_ends": {d: float(r.loc[r.period_end == d, "closing_eur"].iloc[0]) for d in q4},
        "rollforward": r.to_dict("records"),
        "rollforward_max_abs_check_eur": float(r.check_eur.abs().max()),
    }
