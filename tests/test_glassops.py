"""Regression tests for the shipped simulation and its reporting contract."""

import sqlite3
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import DATA, OUT, build, read_csv
from review import decide
from snapshot import summary
from uncertainty import interval, table


class DataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = build(sqlite3.connect(":memory:"))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def row(self, q):
        return tuple(self.db.execute(q).fetchone())

    def test_account_match(self):
        self.assertEqual(
            self.row(
                "select count(*),count(distinct account_id),sum(matched_by='email'),sum(account_id is null) from crosswalk"
            ),
            (1272, 1200, 6, 0),
        )

    def test_every_revision_group_survives_once(self):
        self.assertEqual(
            self.row("select count(*),count(distinct opportunity_id) from deals"), (7200, 7200)
        )
        self.assertEqual(self.row("select count(*) from ranked where pos=1 and revision!=2"), (0,))

    def test_overstatement(self):
        self.assertEqual(
            self.row(
                "select sum(amount_eur)-(select sum(amount_eur) from deals where stage='Open') from ranked where stage='Open'"
            ),
            (641100,),
        )

    def test_issue_log(self):
        got = dict(self.db.execute("select rule_id,count(*) from exceptions group by rule_id"))
        expected = {t["rule_id"]: int(t["expected"]) for t in read_csv(DATA / "acceptance.csv")}
        self.assertEqual(got, expected)
        self.assertEqual(sum(got.values()), 162)

    def test_survey_rejections(self):
        self.assertEqual(
            self.row(
                "select count(*),count(distinct response_id),sum(score<0 or score>10) from feedback"
            ),
            (1800, 1800, 0),
        )
        self.assertEqual(self.row("select count(*) from reviewed where error is not null"), (12,))

    def test_scores(self):
        scores = {0: -1, 6: -1, 7: 0, 8: 0, 9: 1, 10: 1}
        for score, vote in self.db.execute("select distinct score,nps_vote from feedback"):
            self.assertEqual(vote, scores.get(score, -1))

    def test_case(self):
        self.assertEqual(
            self.row("""select count(*),sum(nps_vote=-1),sum(nps_vote=-1 and theme='Delivery'),round(100*avg(nps_vote),1)
            from feedback where region='Iberia' and month>='2026-07'"""),
            (211, 92, 77, -14.7),
        )
        self.assertEqual(
            self.row(
                "select count(*),round(100*avg(nps_vote),1) from feedback where region='Iberia' and month<'2026-07'"
            ),
            (273, 42.9),
        )

    def test_gross_sales(self):
        self.assertEqual(
            self.row(
                "select sum(won),sum(closed),sum(bookings_eur),sum(pipeline_eur) from commercial"
            ),
            (3781, 6200, 92286000, 24686300),
        )

    def test_grain_independence(self):
        before = self.row("select sum(bookings_eur) from commercial")
        self.db.execute("SAVEPOINT multi")
        try:
            self.db.execute("insert into feedback select * from feedback limit 1")
            self.assertEqual(self.row("select sum(bookings_eur) from commercial"), before)
        finally:
            self.db.execute("ROLLBACK TO multi")
            self.db.execute("RELEASE multi")


class UncertaintyTests(unittest.TestCase):
    def test_published_table(self):
        got = [
            {k: str(v) for k, v in r.items()} for r in table(read_csv(DATA / "clean/feedback.csv"))
        ]
        self.assertEqual(got, read_csv(OUT / "nps_uncertainty.csv"))

    def test_only_iberia_moves(self):
        rows = read_csv(OUT / "nps_uncertainty.csv")
        moved = [
            (r["scope"], r["region"])
            for r in rows
            if float(r["high_95"]) < 0 or float(r["low_95"]) > 0
        ]
        self.assertEqual(moved, [("All responses", "Iberia")])

    def test_no_change_when_votes_are_constant(self):
        rows = [
            {"account_id": str(i), "month": m, "nps_vote": "1"}
            for i in range(20)
            for m in ["2026-03", "2026-09"]
        ]
        self.assertEqual(interval(rows, draws=100), (100, 100, 0, 0, 0))


class ReportingTests(unittest.TestCase):
    def test_case_filters(self):
        for region in ["France", "Iberia", "Nordics", "Italy"]:
            d = [r for r in read_csv(DATA / "clean/deals.csv") if r["region"] == region]
            f = [r for r in read_csv(DATA / "clean/feedback.csv") if r["region"] == region]
            sql = next(r for r in read_csv(DATA / "clean/commercial.csv") if r["region"] == region)
            s = summary(d, f)
            self.assertEqual(s["C"], int(sql["bookings_eur"]))
            self.assertAlmostEqual(s["L"], float(sql["nps"]), delta=0.051)
        self.assertEqual(summary([], [])["I"], "")
        self.assertEqual(summary([], [])["L"], "")

    def test_workbook_preview(self):
        book = load_workbook(OUT / "GlassOps.xlsx", data_only=True, read_only=True)
        s = book["Dashboard"]
        self.assertEqual([s[k].value for k in ["A8", "D8"]], [92286000, 24686300])
        self.assertAlmostEqual(s["G8"].value, 3781 / 6200)
        self.assertAlmostEqual(s["J8"].value, 100 * (965 - 360) / 1800)
        self.assertEqual(s["J20"].value, 128)
        self.assertEqual(s["J13"].value, 484)
        book.close()

    def test_sheet_integrity(self):
        ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        with ZipFile(OUT / "GlassOps.xlsx") as z:
            self.assertIsNone(z.testzip())
            self.assertIn("xl/charts/chart1.xml", z.namelist())
            for i in range(1, 5):
                root = ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
                formulas = list(root.iter(ns + "f"))
                self.assertTrue(all("#REF!" not in f.text for f in formulas))
                if i == 1:
                    self.assertEqual(len(list(root.iter(ns + "dataValidation"))), 4)
                if i >= 3:
                    self.assertEqual(len(formulas), 7200 if i == 3 else 1800)
                    self.assertTrue(
                        all(t in formulas[0].text for t in ["!$A$5", "!$D$5", "!$G$5", "!$J$5"])
                    )

    def test_qa_replay(self):
        cards = {d["id"]: d for d in read_csv(DATA / "knowledge/policies.csv")}
        rows = read_csv(OUT / "ai_audit.csv")
        self.assertEqual(len(rows), 42)
        self.assertEqual(
            [(r["question"], r["expected"]) for r in rows],
            [(r["question"], r["expected"]) for r in read_csv(DATA / "knowledge/questions.csv")],
        )
        decisions = [decide(r, cards) for r in rows]
        self.assertEqual(sum(r["final_pass"] for r in decisions), 40)
        self.assertEqual(sum(int(r["passed"]) for r in rows), 19)
        self.assertEqual(
            sum(r["final_id"] == "REVIEW" and r["expected"] == "REVIEW" for r in decisions), 6
        )
        self.assertTrue(
            all(
                r["final_id"] == "REVIEW" or r["final_answer"] == cards[r["expected"]]["answer"]
                for r in decisions
            )
        )

    def test_no_ground_truth_leakage_in_fallback(self):
        cards = {d["id"]: d for d in read_csv(DATA / "knowledge/policies.csv")}
        for row in read_csv(OUT / "ai_audit.csv"):
            self.assertEqual(
                decide(row, cards)["final_id"],
                decide(dict(row, expected="dummy"), cards)["final_id"],
            )

    def test_html(self):
        page = (OUT / "GlassOps.html").read_text(encoding="utf-8")
        self.assertNotIn("/*DATA*/", page)
        self.assertNotIn('src="http', page)
        self.assertIn("77 of 92", page)


if __name__ == "__main__":
    unittest.main()
