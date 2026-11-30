"""Process mining with PM4Py: discovered flow and conformance against the intended flow.

Method
  1. Take the core purchase-to-pay activities per item (noise such as SRM workflow steps,
     service entry sheets and payment-block events is left out; see README).
  2. Collapse consecutive repeats (GR, GR -> GR): partial deliveries are normal.
  3. Group items by variant (the exact activity sequence) and replay each distinct variant,
     once, against a hand-written intended process model for the item category
     (optimal alignments). Item counts are the variant frequencies.
  4. Discover the actual flow (directly-follows graph, and an inductive-miner tree on a
     seeded sample) for comparison.
"""
from __future__ import annotations

import json
import re
import warnings

import pandas as pd
import pm4py

warnings.filterwarnings("ignore")

ABBR = {
    "Create Purchase Order Item": "PO",
    "Record Goods Receipt": "GR",
    "Record Invoice Receipt": "IR",
    "Clear Invoice": "CLR",
    "Cancel Goods Receipt": "xGR",
    "Cancel Invoice Receipt": "xIR",
    "Change Price": "PRC",
    "Change Quantity": "QTY",
    "Delete Purchase Order Item": "DEL",
}
OFF_MODEL = {"xGR": "goods receipt cancelled", "xIR": "invoice receipt cancelled",
             "PRC": "price changed", "QTY": "quantity changed", "DEL": "PO item deleted"}

# Intended flows (process-tree syntax). *(a, tau) means "a, one or more times".
# X(tau, ...) lets an item stop early: the log ends in early 2019, so open items (ordered but
# not yet received, received but not yet invoiced, invoiced but not yet paid) are NOT counted as
# deviations. A payment with no invoice, an invoice before receipt where GR-based verification
# is on, cancellations, price/quantity changes and deletions ARE deviations.
def R(a):
    return f"*('{a}',tau)"


INTENDED = {
    "3-way match, invoice after GR":
        f"->('PO', *(X(tau,->({R('GR')},X(tau,->({R('IR')},X(tau,{R('CLR')}))))),tau))",
    "3-way match, invoice before GR":
        f"->('PO', *(X(tau,X({R('GR')},->(X({R('IR')},+({R('GR')},{R('IR')})),X(tau,{R('CLR')})))),tau))",
    "2-way match":
        f"->('PO', *(X(tau,->({R('IR')},X(tau,{R('CLR')}))),tau))",
    "Consignment":
        f"->('PO', X(tau,{R('GR')}))",
}


# The same intended flows as regular expressions over the collapsed variant string. These decide
# fit for every variant (fast and exact for these regular languages); PM4Py alignments on the most
# frequent variants cross-check them (see run()).
INTENDED_RE = {
    "3-way match, invoice after GR": r"PO(?:>GR(?:>IR(?:>CLR)?)?)*",
    "3-way match, invoice before GR": r"PO(?:>(?:GR|(?:GR>)*IR(?:>(?:GR|IR))*(?:>CLR)?))*",
    "2-way match": r"PO(?:>IR(?:>CLR)?)*",
    "Consignment": r"PO(?:>GR)?",
}


def core_traces(con) -> pd.DataFrame:
    acts = ",".join(f"'{a}'" for a in ABBR)
    df = con.execute(f"""
        select e.case_id, c.item_category, e.activity
        from stg_events e join stg_cases c using (case_id)
        where e.activity in ({acts}) and not e.bad_timestamp
        order by e.case_id, e.seq""").fetchdf()
    df["a"] = df["activity"].map(ABBR)
    out = []
    for (cid, cat), g in df.groupby(["case_id", "item_category"], sort=False):
        seq = []
        for a in g["a"]:
            if not seq or seq[-1] != a:
                seq.append(a)
        out.append((cid, cat, ">".join(seq)))
    return pd.DataFrame(out, columns=["case_id", "item_category", "variant"])


def replay_variants(variants: list[str], tree_str: str) -> dict[str, dict]:
    tree = pm4py.parse_process_tree(tree_str)
    net, im, fm = pm4py.convert_to_petri_net(tree)
    rows = []
    for i, v in enumerate(variants):
        for j, a in enumerate(v.split(">")):
            rows.append((f"v{i}", a, pd.Timestamp("2018-01-01", tz="UTC") + pd.Timedelta(minutes=j)))
    df = pd.DataFrame(rows, columns=["case:concept:name", "concept:name", "time:timestamp"])
    log = pm4py.convert_to_event_log(df)
    # Optimal alignments (not token replay: token replay mis-scores nets with many silent steps).
    # Each real move on log or model costs 10000; silent model moves cost 1. cost < 10000 = perfect fit.
    res = pm4py.conformance_diagnostics_alignments(log, net, im, fm)
    out = {}
    for tr, r in zip(log, res):
        vid = int(tr.attributes["concept:name"][1:])
        out[variants[vid]] = {"fit": bool(r["cost"] < 10000), "fitness": float(r["fitness"])}
    return out


def explain(variant: str, fit: bool) -> str:
    if fit:
        return "conforms"
    acts = set(variant.split(">"))
    tags = [OFF_MODEL[a] for a in OFF_MODEL if a in acts]
    if tags:
        return "; ".join(tags)
    if "CLR" in acts and "IR" not in acts:
        return "paid with no invoice receipt on file"
    return "out-of-order (e.g. invoice before receipt) or payment without invoice"


def run(con) -> dict:
    t = core_traces(con)
    res = {"categories": {}, "core_activities": list(ABBR.values())}
    all_rows, dfg_rows = [], []
    for cat, tree_str in INTENDED.items():
        g = t[t.item_category == cat]
        vc = g["variant"].value_counts()
        rx = re.compile(INTENDED_RE[cat])
        rep = {v: {"fit": bool(rx.fullmatch(v))} for v in vc.index}
        top = vc.index.tolist()[:150]
        al = replay_variants(top, tree_str)
        agree = sum(al[v]["fit"] == rep[v]["fit"] for v in top)
        for v in rep:
            rep[v]["fitness"] = al[v]["fitness"] if v in al else float("nan")
        tab = pd.DataFrame({"variant": vc.index, "items": vc.values})
        tab["share"] = tab["items"] / tab["items"].sum()
        tab["fits_intended_flow"] = tab["variant"].map(lambda v: rep[v]["fit"])
        tab["replay_fitness"] = tab["variant"].map(lambda v: rep[v]["fitness"])
        tab["why"] = [explain(v, f) for v, f in zip(tab["variant"], tab["fits_intended_flow"])]
        tab.insert(0, "item_category", cat)
        all_rows.append(tab)
        n = int(tab["items"].sum())
        fit_items = int(tab.loc[tab.fits_intended_flow, "items"].sum())
        dev = tab[~tab.fits_intended_flow].head(5)
        # the reason groups across ALL deviating variants
        why = tab[~tab.fits_intended_flow].groupby("why")["items"].sum().sort_values(ascending=False)
        res["categories"][cat] = {
            "items": n,
            "variants": int(len(tab)),
            "conforming_items": fit_items,
            "conformance_rate": fit_items / n,
            "alignment_crosscheck": {"variants_checked": len(top), "agree_with_rule": int(agree),
                                     "items_covered": int(vc.iloc[:150].sum())},
            "top_variant": tab.iloc[0][["variant", "items", "share"]].to_dict(),
            "top_deviations": dev[["variant", "items", "share", "why"]].to_dict("records"),
            "deviation_reasons": {k: int(v) for k, v in why.items()},
            "intended_tree": tree_str,
        }
        # directly-follows edges for the discovered (actual) flow
        edges = {}
        for v, c in zip(tab["variant"], tab["items"]):
            s = ["START"] + v.split(">") + ["END"]
            for a, b in zip(s, s[1:]):
                edges[(a, b)] = edges.get((a, b), 0) + int(c)
        dfg_rows += [dict(item_category=cat, src=a, dst=b, items=c) for (a, b), c in edges.items()]
        # inductive miner (infrequent, 20% noise filter) on a seeded sample of items
        s = g.sample(min(3000, len(g)), random_state=7)
        rows = []
        for cid, v in zip(s["case_id"], s["variant"]):
            for j, a in enumerate(v.split(">")):
                rows.append((cid, a, pd.Timestamp("2018-01-01", tz="UTC") + pd.Timedelta(minutes=j)))
        log = pm4py.convert_to_event_log(pd.DataFrame(
            rows, columns=["case:concept:name", "concept:name", "time:timestamp"]))
        tree = pm4py.discover_process_tree_inductive(log, noise_threshold=0.2)
        res["categories"][cat]["discovered_tree_im_f_20pct_noise"] = str(tree)
    allv = pd.concat(all_rows, ignore_index=True)
    allv.to_csv("outputs/process_variants.csv", index=False)
    pd.DataFrame(dfg_rows).to_csv("outputs/process_dfg_edges.csv", index=False)
    tot = int(allv["items"].sum())
    res["overall_conformance_rate"] = float(allv.loc[allv.fits_intended_flow, "items"].sum() / tot)
    dev = allv[~allv.fits_intended_flow].sort_values("items", ascending=False)
    res["top_deviations_overall"] = dev.head(8)[["item_category", "variant", "items", "why"]].to_dict("records")
    res["total_items"] = tot
    json.dump(res, open("outputs/process_mining.json", "w"), indent=2, default=str)
    return res
