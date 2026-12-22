"""How much of each regional NPS change could be survey sampling noise?

Accounts, not responses, are resampled because one customer can answer several surveys.
"""

import random
from collections import defaultdict

from pipeline import DATA, OUT, read_csv, write_csv

SPLIT = "2026-07"
DRAWS = 2000


def nps(votes):
    return 100 * sum(votes) / len(votes)


def interval(rows, draws=DRAWS, seed=202612):
    """Return NPS before, after, their difference and a 95% percentile interval."""
    accounts = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        late = 2 * (r["month"] >= SPLIT)
        accounts[r["account_id"]][late] += int(r["nps_vote"])
        accounts[r["account_id"]][late + 1] += 1
    groups = list(accounts.values())

    def scores(sample):
        a, n, b, m = map(sum, zip(*sample))
        return 100 * a / n, 100 * b / m

    before, after = scores(groups)
    rng = random.Random(seed)
    changes = []
    for _ in range(draws):
        x, y = scores(rng.choices(groups, k=len(groups)))
        changes.append(y - x)
    changes.sort()
    low, high = changes[int(0.025 * draws)], changes[int(0.975 * draws) - 1]
    return before, after, after - before, low, high


def table(feedback):
    rows = []
    regions = sorted({r["region"] for r in feedback})
    for scope, keep in [
        ("All responses", lambda r: True),
        ("Without delivery comments", lambda r: r["theme"] != "Delivery"),
    ]:
        for region in regions:
            part = [r for r in feedback if r["region"] == region and keep(r)]
            values = interval(part)
            rows.append(
                {
                    "scope": scope,
                    "region": region,
                    "responses_jan_jun": sum(r["month"] < SPLIT for r in part),
                    "responses_jul_nov": sum(r["month"] >= SPLIT for r in part),
                    **dict(
                        zip(
                            ["nps_jan_jun", "nps_jul_nov", "change", "low_95", "high_95"],
                            [round(v, 1) for v in values],
                        )
                    ),
                }
            )
    return rows


if __name__ == "__main__":
    result = table(read_csv(DATA / "clean/feedback.csv"))
    write_csv(OUT / "nps_uncertainty.csv", result)
    for r in result:
        print(r["scope"], r["region"], r["change"], f"[{r['low_95']}, {r['high_95']}]")
