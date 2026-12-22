"""Rebuild a self-contained relational model with assertions and a row-level audit trail."""

import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT = ROOT / "data", ROOT / "outputs"


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys())
        out.writeheader()
        out.writerows(map(dict, rows))


def build(db):
    db.row_factory = sqlite3.Row
    schema = {
        "erp_accounts": "account_id TEXT PRIMARY KEY,vat TEXT UNIQUE,email TEXT,region TEXT,customer_type TEXT",
        "crm_contacts": "crm_id TEXT PRIMARY KEY,vat TEXT,email TEXT,region TEXT",
        "crm_opportunities": "opportunity_id TEXT,crm_id TEXT,date TEXT,product TEXT,market TEXT,stage TEXT,amount_eur INTEGER,revision INTEGER",
        "surveys": "response_id TEXT,opportunity_id TEXT,score INTEGER,comment TEXT",
    }
    for name, spec in schema.items():
        rows = read_csv(DATA / "raw" / f"{name}.csv")
        db.execute(f"CREATE TABLE {name} ({spec})")
        cols = [col[1] for col in db.execute(f"PRAGMA table_info({name})")]
        db.executemany(
            f"INSERT INTO {name} VALUES ({','.join('?' for _ in cols)})",
            [[r[c] for c in cols] for r in rows],
        )
    db.executescript((ROOT / "sql/transform.sql").read_text(encoding="utf-8"))
    checks = [
        ("Unresolved account", "SELECT count(*) FROM crosswalk WHERE account_id IS NULL"),
        (
            "Lost opportunity",
            "SELECT count(DISTINCT opportunity_id)-(SELECT count(*) FROM deals) FROM ranked",
        ),
        (
            "Conflicting revisions",
            "SELECT count(*) FROM (SELECT 1 FROM ranked GROUP BY opportunity_id,revision HAVING count(*)>1)",
        ),
        (
            "Invalid stage or value",
            "SELECT count(*) FROM deals WHERE stage NOT IN ('Won','Lost','Open') OR amount_eur<0 OR typeof(amount_eur)<>'integer'",
        ),
        (
            "Unexpected survey loss",
            "SELECT count(*)-(SELECT count(*) FROM feedback)-(SELECT count(*) FROM reviewed WHERE error IS NOT NULL) FROM surveys",
        ),
    ]
    for label, q in checks:
        if db.execute(q).fetchone()[0] != 0:
            raise ValueError(label)
    return db


def publish(db):
    for table in ["crosswalk", "feedback", "deals", "exceptions", "commercial"]:
        write_csv(DATA / "clean" / f"{table}.csv", db.execute(f"SELECT * FROM {table}").fetchall())
    runs = read_csv(DATA / "acceptance.csv")
    for test in runs:
        n = db.execute(
            "SELECT count(*) FROM exceptions WHERE rule_id=?", (test["rule_id"],)
        ).fetchone()[0]
        test["observed"] = n
        test["test_result"] = "Pass" if n == int(test["expected"]) else "Investigate"
        test["follow_up"] = (
            "Awaiting source correction"
            if test["rule_id"] in ["Q07", "Q08"]
            else "Retest on next import"
        )
    write_csv(OUT / "issue_log.csv", runs)
    if any(row["test_result"] != "Pass" for row in runs):
        raise ValueError("Injected defects differ from plan. Inspect issue_log.csv")


if __name__ == "__main__":
    with sqlite3.connect(":memory:") as con:
        publish(build(con))
