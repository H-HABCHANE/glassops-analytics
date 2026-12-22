"""Populate the initial All-filters preview in XLSX readers that do not calculate formulas.

These are independently computed cached values. Excel recalculates on open.
"""

import re
from statistics import mean
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

from pipeline import DATA, OUT, read_csv

SHEET = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
CHART = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"


def summary(deals, votes):
    won = [r for r in deals if r["stage"] == "Won"]
    closed = sum(r["stage"] != "Open" for r in deals)
    return {
        "C": sum(int(r["amount_eur"]) for r in won),
        "E": sum(int(r["amount_eur"]) for r in deals if r["stage"] == "Open"),
        "G": len(won),
        "H": closed,
        "I": len(won) / closed if closed else "",
        "J": len(votes),
        "K": sum(v["nps_vote"] == "-1" for v in votes),
        "L": 100 * mean(int(v["nps_vote"]) for v in votes) if votes else "",
    }


def cache(path):
    deals = read_csv(DATA / "clean/deals.csv")
    votes = read_csv(DATA / "clean/feedback.csv")
    dash = {}
    months = {}
    for i, reg in enumerate(["France", "Iberia", "Italy", "Nordics", None], 12):
        stats = summary(
            [r for r in deals if not reg or r["region"] == reg],
            [r for r in votes if not reg or r["region"] == reg],
        )
        for k, v in stats.items():
            dash[f"{k}{i}"] = v
    for target, src in zip("ADGJ", "CEIL"):
        dash[target + "8"] = dash[src + "16"]
    for i, t in enumerate(["Delivery", "Billing", "Quality", "Samples", "Support", "Other"], 20):
        stats = summary([], [v for v in votes if v["theme"] == t])
        dash[f"I{i}"] = stats["J"]
        dash[f"J{i}"] = stats["K"]
        dash[f"K{i}"] = stats["K"] / dash["K16"] if dash["K16"] else ""
        dash[f"L{i}"] = stats["L"]
    dash["G28"] = f"{dash['J20']} of {dash['K16']} detractor responses mention delivery."
    for i in range(2, 13):
        m = f"2026-{i - 1:02}"
        stats = summary(
            [r for r in deals if r["month"] == m], [r for r in votes if r["month"] == m]
        )
        months.update({f"B{i}": stats["C"] / 1e6, f"D{i}": stats["J"], f"E{i}": stats["L"]})
    temp = path.with_suffix(".tmp")
    with ZipFile(path) as old, ZipFile(temp, "w", compression=ZIP_DEFLATED) as z:
        for name in old.namelist():
            blob = old.read(name)
            match = re.fullmatch(r"xl/worksheets/sheet([1-4])\.xml", name)
            if match:
                index = int(match[1])
                tree = ET.fromstring(blob)
                for c in tree.iter(SHEET + "c"):
                    if c.find(SHEET + "f") is None:
                        continue
                    v = 1 if index > 2 else (dash if index == 1 else months)[c.get("r")]
                    if isinstance(v, str):
                        c.set("t", "str")
                    c.find(SHEET + "v").text = str(v)
                blob = ET.tostring(tree, encoding="utf-8")
            if name == "xl/charts/chart1.xml":
                tree = ET.fromstring(blob)
                series = tree.find(".//" + CHART + "ser")
                for target, values in [
                    (
                        "cat",
                        [
                            "Jan",
                            "Feb",
                            "Mar",
                            "Apr",
                            "May",
                            "Jun",
                            "Jul",
                            "Aug",
                            "Sep",
                            "Oct",
                            "Nov",
                        ],
                    ),
                    ("val", [months[f"B{i}"] for i in range(2, 13)]),
                ]:
                    ref = series.find(CHART + target)[0]
                    dtype = "str" if target == "cat" else "num"
                    ref.tag = CHART + dtype + "Ref"
                    vals = ET.SubElement(ref, CHART + dtype + "Cache")
                    ET.SubElement(vals, CHART + "ptCount", val=str(len(values)))
                    for i, value in enumerate(values):
                        ET.SubElement(
                            ET.SubElement(vals, CHART + "pt", idx=str(i)), CHART + "v"
                        ).text = str(value)
                blob = ET.tostring(tree, encoding="utf-8")
            z.writestr(name, blob)
    temp.replace(path)


if __name__ == "__main__":
    cache(OUT / "GlassOps.xlsx")
