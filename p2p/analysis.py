"""Run every analysis against the dbt marts and write outputs/results.json."""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from p2p import controls, grir, mining  # noqa: E402


def main():
    (ROOT / "outputs").mkdir(exist_ok=True)
    con = duckdb.connect(str(ROOT / "data" / "p2p.duckdb"), read_only=True)
    res = {}
    print("control census ..."); res["census"] = controls.census(con)
    res["sod_users"] = controls.sod_users(con).head(5).to_dict("records")
    print("duplicate payments ..."); res["duplicates"] = controls.duplicate_payments(con)
    print("benford ..."); res["benford"] = controls.benford(con)
    print("sampling ..."); res["sampling"] = controls.sampling(con)
    print("GR/IR ..."); res["grir"] = grir.run(con)
    print("process mining ..."); res["mining"] = mining.run(con)
    res["data_quality"] = {
        "events_with_impossible_dates": con.execute("select count(*) from stg_events where bad_timestamp").fetchone()[0],
        "items_with_impossible_dates": con.execute("select count(*) from fct_item where has_bad_timestamp").fetchone()[0],
        "items_zero_value": con.execute("select count(*) from fct_item_controls where value_eur = 0").fetchone()[0],
        "items_value_changes": con.execute("select count(*) from fct_item where max_value_eur <> min_value_eur").fetchone()[0],
    }
    json.dump(res, open(ROOT / "outputs" / "results.json", "w"), indent=2, default=str)
    print("wrote outputs/results.json")


if __name__ == "__main__":
    main()
