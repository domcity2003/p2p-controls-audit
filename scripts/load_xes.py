"""Stream the BPI 2019 XES file into DuckDB tables raw_cases and raw_events.
Streaming parse (lxml iterparse) keeps memory low; PM4Py is used later on the
event table. No filtering or cleaning happens here: raw is raw."""
import sys
from pathlib import Path
import duckdb, pandas as pd
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
XES = ROOT / "data" / "raw" / "BPI_Challenge_2019.xes"
DB = ROOT / "data" / "p2p.duckdb"

def main():
    cases, events = [], []
    case_id = None
    n_trace = 0
    for ev, el in etree.iterparse(str(XES), events=("end",), tag=("trace",)):
        attrs = {c.get("key"): c.get("value") for c in el if c.tag != "event"}
        cid = attrs.get("concept:name")
        attrs["case_id"] = cid
        cases.append(attrs)
        for i, e in enumerate(el.iterfind("event")):
            d = {c.get("key"): c.get("value") for c in e}
            d["case_id"] = cid
            d["seq"] = i
            events.append(d)
        n_trace += 1
        el.clear()
        while el.getprevious() is not None:
            del el.getparent()[0]
    c = pd.DataFrame(cases).drop(columns=["concept:name"])
    e = pd.DataFrame(events)
    e = e.rename(columns={"concept:name": "activity", "time:timestamp": "ts",
                          "org:resource": "resource", "User": "user_name",
                          "Cumulative net worth (EUR)": "net_worth_eur"})
    e["ts"] = pd.to_datetime(e["ts"], utc=True).dt.tz_localize(None)
    e["net_worth_eur"] = e["net_worth_eur"].astype(float)
    e = e[["case_id", "seq", "activity", "ts", "user_name", "resource", "net_worth_eur"]]
    con = duckdb.connect(str(DB))
    con.execute("drop table if exists raw_cases"); con.execute("drop table if exists raw_events")
    con.register("c", c); con.register("e", e)
    con.execute("create table raw_cases as select * from c")
    con.execute("create table raw_events as select * from e")
    print(con.execute("select count(*) from raw_cases").fetchone(), con.execute("select count(*) from raw_events").fetchone())

if __name__ == "__main__":
    main()
