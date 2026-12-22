"""Draw the README charts from the published CSV files. Needs matplotlib."""

from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pipeline import DATA, OUT, ROOT, read_csv

FIG = ROOT / "docs/figures"
BLUE, ORANGE, CONTEXT = "#257de0", "#f47230", "#b9bfc6"
INK, SOFT, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov".split()
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": SOFT,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "svg.hashsalt": "glassops",
    }
)


def canvas(title, subtitle, height=4.2, left=0.09, right=0.95, bottom=0.12):
    fig, ax = plt.subplots(figsize=(9, height))
    fig.subplots_adjust(left=left, right=right, bottom=bottom, top=1 - 0.95 / height)
    fig.text(0.02, 1 - 0.32 / height, title, size=13.5, weight="bold")
    fig.text(0.02, 1 - 0.60 / height, subtitle, size=9.5, color=SOFT)
    return fig, ax


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=160, facecolor="white", metadata={"Software": None})
    plt.close(fig)


def nps_trend(feedback):
    fig, ax = canvas(
        "Iberia's NPS drops from July while the other regions stay stable",
        "Monthly Net Promoter Score, January to November 2026. Simulated data.",
        right=0.86,
    )

    def series(rows):
        out = []
        for m in range(1, 12):
            v = [int(r["nps_vote"]) for r in rows if r["month"] == f"2026-{m:02}"]
            out.append(100 * sum(v) / len(v))
        return out

    others = series([r for r in feedback if r["region"] != "Iberia"])
    iberia = series([r for r in feedback if r["region"] == "Iberia"])
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.axhline(0, color=AXIS, lw=1)
    for values, color, label in [
        (others, CONTEXT, "Other three\nregions"),
        (iberia, ORANGE, "Iberia"),
    ]:
        ax.plot(range(11), values, color=color, lw=2, solid_capstyle="round")
        ax.plot(10, values[-1], "o", ms=8, color=color, mec="white", mew=1.5)
        ax.annotate(
            f"{label}\n{values[-1]:+.0f}",
            (10, values[-1]),
            (12, 0),
            textcoords="offset points",
            va="center",
        )
    ax.set_xticks(range(11), MONTHS)
    ax.set_ylim(-60, 80)
    ax.spines["left"].set_visible(False)
    save(fig, "nps-trend")


def nps_change(rows):
    fig, ax = canvas(
        "Only Iberia's fall is larger than survey noise",
        "NPS change, Jul–Nov minus Jan–Jun, with 95% bootstrap interval (accounts resampled).",
        height=4.6,
        left=0.13,
        right=0.96,
        bottom=0.2,
    )
    order = ["Iberia", "Nordics", "Italy", "France"]
    styles = [("All responses", BLUE, 0.15), ("Without delivery comments", "#7d858d", -0.15)]
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.axvline(0, color=SOFT, lw=1)
    for scope, color, shift in styles:
        for i, region in enumerate(reversed(order)):
            r = next(x for x in rows if x["scope"] == scope and x["region"] == region)
            lo, mid, hi = (float(r[k]) for k in ["low_95", "change", "high_95"])
            ax.plot([lo, hi], [i + shift] * 2, color=color, lw=2, solid_capstyle="round")
            ax.plot(
                mid,
                i + shift,
                "o",
                ms=9,
                color=color,
                mec="white",
                mew=1.5,
                label=scope if i == 0 else None,
            )
            if region == "Iberia":
                ax.annotate(
                    f"{mid:+.1f}", (hi, i + shift), (8, 0), textcoords="offset points", va="center"
                )
    ax.set_yticks(range(4), list(reversed(order)), color=INK, size=11)
    ax.set_xlim(-80, 40)
    ax.set_ylim(-0.5, 3.5)
    ax.set_xlabel("NPS points")
    ax.spines["left"].set_visible(False)
    fig.legend(
        *ax.get_legend_handles_labels(),
        loc="lower left",
        bbox_to_anchor=(0.01, 0.0),
        ncol=2,
        frameon=False,
    )
    save(fig, "nps-change")


def themes(feedback):
    rows = [
        r
        for r in feedback
        if r["region"] == "Iberia" and r["month"] >= "2026-07" and r["nps_vote"] == "-1"
    ]
    count = sorted(Counter(r["theme"] for r in rows).items(), key=lambda x: x[1])
    fig, ax = canvas(
        f"Delivery is mentioned in {dict(count)['Delivery']} of {len(rows)} detractor comments in Iberia",
        "Detractor responses by comment theme, July to November 2026. Simulated data.",
        height=3.6,
        left=0.12,
        bottom=0.05,
    )
    ax.barh(
        [k for k, _ in count],
        [v for _, v in count],
        height=0.5,
        color=[ORANGE if k == "Delivery" else CONTEXT for k, _ in count],
    )
    for i, (_, v) in enumerate(count):
        ax.annotate(str(v), (v, i), (6, 0), textcoords="offset points", va="center")
    ax.set_xticks([])
    ax.tick_params(axis="y", labelcolor=INK, labelsize=11)
    ax.spines["bottom"].set_visible(False)
    save(fig, "iberia-themes")


def assistant(rows):
    policy = [r for r in rows if r["expected"] != "REVIEW"]
    scope = [r for r in rows if r["expected"] == "REVIEW"]
    before = sum(int(r["passed"]) for r in rows)
    after = sum(int(r["final_pass"]) for r in rows)
    fig, ax = canvas(
        f"Quoting the approved policy raises correct decisions from {before} to {after} of {len(rows)}",
        "Same 42 development questions, before and after the fallback rule. Not an out-of-sample score.",
        height=3.2,
        left=0.2,
        right=0.93,
        bottom=0.2,
    )
    for y, key in [(1, "passed"), (0, "final_pass")]:
        a = sum(int(r[key]) for r in policy)
        b = sum(int(r[key]) for r in scope)
        for left, width, color, label in [
            (0, a, BLUE, "Correct policy"),
            (a, b, "#84b9f3", "Correct referral to a human"),
            (a + b, len(rows) - a - b, GRID, "Not correct"),
        ]:
            ax.barh(
                y,
                width,
                left=left,
                height=0.45,
                color=color,
                edgecolor="white",
                lw=2,
                label=label if y else None,
            )
            if width >= 2:
                ax.text(
                    left + width / 2,
                    y,
                    str(width),
                    ha="center",
                    va="center",
                    color="white" if color == BLUE else INK,
                )
    ax.set_yticks([1, 0], ["Exact match only", "With fallback"], color=INK, size=11)
    ax.set_xticks([])
    ax.set_xlim(0, len(rows))
    ax.spines[["left", "bottom"]].set_visible(False)
    fig.legend(
        *ax.get_legend_handles_labels(),
        loc="lower left",
        bbox_to_anchor=(0.01, 0.0),
        ncol=3,
        frameon=False,
    )
    save(fig, "assistant-evaluation")


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    votes = read_csv(DATA / "clean/feedback.csv")
    nps_trend(votes)
    nps_change(read_csv(OUT / "nps_uncertainty.csv"))
    themes(votes)
    assistant(read_csv(OUT / "validation.csv"))
