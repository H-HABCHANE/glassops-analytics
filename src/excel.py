"""Build the interactive workbook. No macros, connections or credentials."""

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.page import PageMargins
from openpyxl.worksheet.properties import PageSetupProperties
from openpyxl.worksheet.table import Table, TableStyleInfo

from pipeline import DATA, OUT, read_csv
from snapshot import cache

NAVY, TEAL, INK, BLUE, PALE, WHITE, ORANGE = (
    "122F46",
    "00796F",
    "16354E",
    "185F8A",
    "EAF3F6",
    "FFFFFF",
    "AC441B",
)
FMT = '"€"#,##0;[Red]("€"#,##0);"-"'
NPS = "+0.0;[Red]-0.0;0.0"
book = Workbook()
book.properties.creator = "Hicham Habchane"
book.properties.title = "GlassOps | Sales & customer insights • simulated portfolio"
s = book.active
s.title = "Dashboard"
s.sheet_view.showGridLines = False
s.sheet_view.zoomScale = 85
s.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
s.page_setup.orientation = "landscape"
s.page_setup.paperSize = s.PAPERSIZE_A4
s.page_setup.fitToWidth = 1
s.page_setup.fitToHeight = 1
s.page_margins = PageMargins(left=0.28, right=0.28, top=0.35, bottom=0.35, header=0.08, footer=0.08)
s.print_area = "A1:L32"
s.sheet_properties.tabColor = TEAL
for i in range(1, 13):
    s.column_dimensions[col(i)].width = 13.7
for i in range(1, 33):
    s.row_dimensions[i].height = 19.5


def fill(color):
    return PatternFill("solid", fgColor=color)


def cell(row, start, end, value, bg=WHITE, ink=INK, size=11, bold=False, align="left", fmt=None):
    if start != end:
        s.merge_cells(start_row=row, start_column=start, end_row=row, end_column=end)
    c = s.cell(row, start, value)
    c.fill = fill(bg)
    c.font = Font(name="Calibri", size=size, bold=bold, color=ink)
    c.alignment = Alignment(horizontal=align, vertical="center", indent=int(align != "center"))
    if fmt:
        c.number_format = fmt
    return c


def data_sheet(title, records, widths, scope=None):
    sh = book.create_sheet(title)
    sh.sheet_view.showGridLines = False
    sh.sheet_view.zoomScale = 85
    sh.sheet_properties.tabColor = BLUE
    sh.freeze_panes = "B2"
    headers = list(records[0].keys())
    sh.append([k.replace("_", " ").title() for k in headers] + (["In scope"] if scope else []))
    for j, item in enumerate(records, 2):
        values = [
            int(item[h])
            if h
            in [
                "score",
                "nps_vote",
                "amount_eur",
                "alias_rank",
                "expected",
                "observed",
                "passed",
                "final_pass",
            ]
            and item[h].lstrip("-").isdigit()
            else item[h]
            for h in headers
        ]
        if scope:
            parts = [
                f'OR(Dashboard!${z}$5="All",Dashboard!${z}$5={k}{j})' for z, k in zip("ADGJ", scope)
            ]
            values.append("=--AND(" + ",".join(parts) + ")")
        sh.append(values)
    for i, w in enumerate(widths, 1):
        sh.column_dimensions[col(i)].width = w
    sh.row_dimensions[1].height = 26
    for c in sh[1]:
        c.font = Font(name="Calibri", bold=True, color=WHITE)
        c.fill = fill(NAVY)
        c.alignment = Alignment(vertical="center")
    table = Table(displayName="t" + title, ref=sh.dimensions)
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    sh.add_table(table)
    return sh


d = read_csv(DATA / "clean/deals.csv")
f = read_csv(DATA / "clean/feedback.csv")
nd, nf = len(d) + 1, len(f) + 1
cell(1, 1, 7, "GLASSOPS     /     COMMERCIAL ANALYTICS", NAVY, "7AE1C9", 11, True)
cell(1, 8, 12, "JAN – NOV 2026     /     SIMULATED DATA", NAVY, WHITE, 10, True, "right")
cell(2, 1, 12, "Sales performance & customer feedback", NAVY, WHITE, 20, True)
s.row_dimensions[2].height = 33
cell(
    3,
    1,
    12,
    "Select any combination below. Choose All in each field to reset. All amounts in EUR. One survey response counts as one vote.",
    PALE,
    INK,
    10,
)
for x, title, key in [
    (1, "REGION", "region"),
    (4, "PRODUCT", "product"),
    (7, "MARKET", "market"),
    (10, "CUSTOMER TYPE", "customer_type"),
]:
    cell(4, x, x + 2, title, WHITE, BLUE, 9, True)
    c = cell(5, x, x + 2, "All", "D8F4EB", TEAL, 12, True)
    choices = ["All"] + sorted({row[key] for row in d})
    dv = DataValidation(
        type="list",
        formula1='"' + ",".join(choices) + '"',
        allow_blank=False,
        showErrorMessage=True,
    )
    dv.error = "Choose a value from the list."
    s.add_data_validation(dv)
    dv.add(c)
s.row_dimensions[5].height = 24
s.row_dimensions[6].height = s.row_dimensions[9].height = s.row_dimensions[17].height = 7
for x, label, formula, fmt in [
    (1, "WON SALES", "=C16", FMT),
    (4, "OPEN PIPELINE", "=E16", FMT),
    (7, "WIN RATE", "=I16", "0.0%"),
    (10, "NET PROMOTER SCORE", "=L16", NPS),
]:
    bg = NAVY if x in (1, 7) else TEAL
    cell(7, x, x + 2, label, bg, WHITE, 10, True)
    cell(8, x, x + 2, formula, bg, WHITE, 18, True, fmt=fmt)
s.row_dimensions[8].height = 32
cell(10, 1, 12, "01     Regional performance", PALE, BLUE, 12, True)
layout = [
    (1, 2, "Region"),
    (3, 4, "Won sales"),
    (5, 6, "Open pipeline"),
    (7, 7, "Wins"),
    (8, 8, "Closed"),
    (9, 9, "Win rate"),
    (10, 10, "Surveys"),
    (11, 11, "Detractors"),
    (12, 12, "NPS"),
]
for a, b, title in layout:
    cell(11, a, b, title, WHITE, TEAL, 10, True, "left" if a == 1 else "right")


def dr(k):
    return f"Deals!${k}$2:${k}${nd}"


def fr(k):
    return f"Feedback!${k}$2:${k}${nf}"


def kpis(r, dim="E", ref="A"):
    region = f",{dr(dim)},{ref}{r}" if dim else ""
    survey = f",{fr(dim)},{ref}{r}" if dim else ""
    dd = f"{dr('K')},1{region}"
    ff = f"{fr('M')},1{survey}"
    return [
        f'=SUMIFS({dr("J")},{dd},{dr("I")},"Won")',
        f'=SUMIFS({dr("J")},{dd},{dr("I")},"Open")',
        f'=COUNTIFS({dd},{dr("I")},"Won")',
        f'=COUNTIFS({dd},{dr("I")},"<>Open")',
        f'=IFERROR(G{r}/H{r},"")',
        f"=COUNTIFS({ff})",
        f"=COUNTIFS({ff},{fr('J')},-1)",
        f'=IFERROR(100*AVERAGEIFS({fr("J")},{ff}),"")',
    ]


for r, place in enumerate(sorted({a["region"] for a in d}) + ["Total"], 12):
    values = [place] + kpis(r, "E" if r != 16 else "")
    for (a, b, _), v, num in zip(
        layout, values, [None, FMT, FMT, "#,##0", "#,##0", "0.0%", "#,##0", "#,##0", NPS]
    ):
        cell(
            r,
            a,
            b,
            v,
            "D8F4EB" if r == 16 else "F2F7F9" if r % 2 == 0 else WHITE,
            INK,
            11,
            r == 16 or a == 1,
            "left" if a == 1 else "right",
            num,
        )
s.conditional_formatting.add(
    "L12:L15",
    ColorScaleRule(start_type="min", start_color="FCE1CF", end_type="max", end_color="C0EFDB"),
)
cell(18, 1, 6, "02     Won sales by month   /   € million", PALE, BLUE, 12, True)
cell(18, 7, 12, "03     What detractors mentioned", PALE, BLUE, 12, True)
for a, b, name in [
    (7, 8, "Theme"),
    (9, 9, "Surveys"),
    (10, 10, "Detractors"),
    (11, 11, "Share¹"),
    (12, 12, "NPS"),
]:
    cell(19, a, b, name, WHITE, TEAL, 10, True, "left" if a == 7 else "right")
for r, label in enumerate(["Delivery", "Billing", "Quality", "Samples", "Support", "Other"], 20):
    bg = "F2F7F9" if r % 2 == 0 else WHITE
    cell(r, 7, 8, label, bg, INK, 11, True)
    expr = f"{fr('M')},1,{fr('K')},G{r}"
    for a, v, fmt in [
        (9, f"=COUNTIFS({expr})", "0"),
        (10, f"=COUNTIFS({expr},{fr('J')},-1)", "0"),
        (11, f'=IFERROR(J{r}/$K$16,"")', "0.0%"),
        (12, f'=IFERROR(100*AVERAGEIFS({fr("J")},{expr}),"")', NPS),
    ]:
        cell(r, a, a, v, bg, INK, 11, False, "right", fmt)
s.conditional_formatting.add(
    "K20:K25",
    DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="7AD1B8"),
)
cell(26, 7, 12, "¹ Share of all detractor responses within the current selection.", WHITE, BLUE, 10)
cell(27, 7, 12, "CHECK THE EVIDENCE", NAVY, WHITE, 10, True)
cell(
    28,
    7,
    12,
    '=IF(K16=0,"No detractors in scope.",J20&" of "&K16&" detractor responses mention delivery.")',
    "D8F4EB",
    TEAL,
    11,
    True,
)
cell(29, 7, 12, "Filter Feedback by In scope = 1 to read the comments.", WHITE, INK, 10)
cell(30, 7, 12, "See Issues for data checks and AIreview for policy tests.", WHITE, INK, 10)
cell(
    31,
    1,
    12,
    "Win rate = won / (won + lost). NPS = 100 × (promoters − detractors) / responses. Blank ratios have no denominator. Treat segments under 30 responses with caution.",
    PALE,
    INK,
    10,
)
cell(
    32,
    1,
    12,
    "HICHAM HABCHANE      /      Independent case study      •      Fictional glass sales and survey records      •      Snapshot at 30 November 2026",
    NAVY,
    WHITE,
    10,
    True,
)
sh = book.create_sheet("Monthly")
sh.append(["Month", "Won sales (€m)", "Period", "Surveys", "NPS"])
for r, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"], 2
):
    item = kpis(r, "D", "C")
    sh.append([m, item[0] + "/1000000", f"2026-{r - 1:02}", item[5], item[-1]])
    sh[f"B{r}"].number_format = "0.00"
    sh[f"E{r}"].number_format = NPS
for c in "ABCDE":
    sh.column_dimensions[c].width = 20
for c in sh[1]:
    c.fill = fill(NAVY)
    c.font = Font(bold=True, color=WHITE)
chart = BarChart()
chart.type = "col"
chart.height = 8.05
chart.width = 15.8
chart.legend = None
chart.add_data(Reference(sh, min_col=2, min_row=1, max_row=12), titles_from_data=True)
chart.set_categories(Reference(sh, min_col=1, min_row=2, max_row=12))
chart.series[0].graphicalProperties.solidFill = TEAL
chart.series[0].graphicalProperties.line.noFill = True
chart.y_axis.scaling.min = 0
chart.gapWidth = 55
chart.y_axis.majorGridlines = ChartLines(spPr=GraphicalProperties())
chart.y_axis.majorGridlines.spPr.line.solidFill = "DFEAEE"
s.add_chart(chart, "A19")
data_sheet("Deals", d, [20, 16, 15, 14, 16, 19, 21, 21, 13, 18, 15], "EFGH")
data_sheet("Feedback", f, [18, 20, 16, 14, 16, 19, 21, 20, 12, 14, 16, 56, 15], "EFGH")
data_sheet("Issues", read_csv(OUT / "issue_log.csv"), [13, 32, 36, 13, 22, 14, 62, 15, 16, 36])
data_sheet("Exceptions", read_csv(DATA / "clean/exceptions.csv"), [13, 18, 32])
data_sheet("Crosswalk", read_csv(DATA / "clean/crosswalk.csv"), [15, 18, 16, 21, 17, 22, 15])
cols = [
    "question",
    "expected",
    "retrieved",
    "draft",
    "reason",
    "final_id",
    "method",
    "final_answer",
    "final_pass",
]
audit = [{k: row[k] for k in cols} for row in read_csv(OUT / "validation.csv")]
data_sheet("AIreview", audit, [77, 14, 15, 105, 31, 15, 24, 105, 16])
book.save(OUT / "GlassOps.xlsx")
cache(OUT / "GlassOps.xlsx")
