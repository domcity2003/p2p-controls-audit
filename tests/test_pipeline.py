"""Checks on the built database and on the conformance rules (run after dbt build + analysis)."""
import json
import re
from pathlib import Path

import duckdb
import pytest

from p2p.mining import INTENDED_RE

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "p2p.duckdb"
pytestmark = pytest.mark.skipif(not DB.exists(), reason="database not built")


@pytest.fixture(scope="module")
def con():
    return duckdb.connect(str(DB), read_only=True)


def test_counts_match_published(con):
    assert con.execute("select count(*) from stg_cases").fetchone()[0] == 251734
    assert con.execute("select count(*) from stg_events").fetchone()[0] == 1595923


def test_grir_rollforward_identity():
    rf = json.load(open(ROOT / "outputs" / "results.json"))["grir"]["rollforward"]
    for r in rf:
        assert abs(r["opening_eur"] + r["new_goods_received_eur"] + r["invoiced_eur"]
                   + r["reversed_or_deleted_eur"] - r["closing_eur"]) < 0.5
    for a, b in zip(rf, rf[1:]):
        assert a["closing_eur"] == b["opening_eur"]


def test_aging_buckets_sum_to_total(con):
    tot = con.execute("select sum(value_eur) from fct_grir_snapshot where period_end = date '2018-12-31'").fetchone()[0]
    res = json.load(open(ROOT / "outputs" / "results.json"))["grir"]
    assert abs(sum(v["eur"] for v in res["year_end_aging"].values()) - tot) < 0.5


def test_exceptions_never_exceed_population():
    c = json.load(open(ROOT / "outputs" / "results.json"))["census"]
    for k, v in c.items():
        if k.startswith("P2P-"):
            assert 0 <= v["exceptions"] <= v["population"]


def test_conformance_rules():
    f = lambda cat, v: bool(re.fullmatch(INTENDED_RE[cat], v))  # noqa: E731
    a, b = "3-way match, invoice after GR", "3-way match, invoice before GR"
    assert f(a, "PO>GR>IR>CLR") and f(a, "PO>GR") and f(a, "PO>GR>IR>CLR>GR>IR")
    assert not f(a, "PO>IR>GR>CLR") and not f(a, "PO>GR>CLR") and not f(a, "PO>DEL")
    assert f(b, "PO>IR>GR>CLR") and f(b, "PO>GR>IR>CLR") and f(b, "PO>GR")
    assert not f(b, "PO>CLR") and not f(b, "PO>GR>CLR") and not f(b, "PO>PRC>GR")
    assert f("2-way match", "PO>IR>CLR") and not f("2-way match", "PO>GR>IR")
    assert f("Consignment", "PO>GR") and not f("Consignment", "PO>GR>IR")


def test_control_flags_consistent(con):
    # a payment-without-receipt exception must have a payment and no net GR
    bad = con.execute("""select count(*) from fct_item_controls c join fct_item i using (case_id)
                         where c.c01_cleared_without_gr and (i.n_clear = 0 or i.net_gr_count > 0)""").fetchone()[0]
    assert bad == 0
