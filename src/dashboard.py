"""Bundle local assets. No browser dependency, APIs, external fonts or data upload."""

import json

from pipeline import DATA, OUT, ROOT, read_csv


def matrix(path, numeric):
    rows = read_csv(path)
    return [[int(v) if k in numeric else v for k, v in row.items()] for row in rows]


if __name__ == "__main__":
    data = {
        "deals": matrix(DATA / "clean/deals.csv", {"amount_eur"}),
        "feedback": matrix(DATA / "clean/feedback.csv", {"score", "nps_vote"}),
        "tickets": read_csv(OUT / "issue_log.csv"),
        "exceptions": read_csv(DATA / "clean/exceptions.csv"),
        "cards": read_csv(DATA / "knowledge/policies.csv"),
        "qa": read_csv(OUT / "validation.csv"),
    }
    data_string = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    app = (ROOT / "src/dashboard.html").read_text(encoding="utf-8")
    (OUT / "GlassOps.html").write_text(app.replace("/*DATA*/", data_string), encoding="utf-8")
