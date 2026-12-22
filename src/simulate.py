"""Generate fictional CRM, ERP and voice-of-customer extracts, including controlled defects."""

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REGIONS = ["France", "Iberia", "Italy", "Nordics"]
PRODUCTS = ["Solar control", "Laminated", "Insulating", "Low-iron"]
TYPES = ["Distributor", "Installer", "Fabricator"]
MARKETS = ["Offices", "Housing", "Public buildings"]
TEXT = {
    "delivery": [
        [
            "Our delivery arrived after the installation date.",
            "The shipment was delayed again.",
            "The truck missed our time slot.",
        ],
        ["Delivery was on time.", "We could track our shipment.", "The truck arrived as promised."],
    ],
    "samples": [
        ["The sample was the wrong shade.", "We are still waiting for a sample."],
        ["The samples helped us win the specification.", "The sample matched the order."],
    ],
    "billing": [
        ["The invoice included an unexpected fee.", "We were billed twice."],
        ["Clear invoice and easy reconciliation.", "The billing team resolved our query."],
    ],
    "quality": [
        ["The panels had scratches.", "We found defects on the glass."],
        ["Excellent glass finish.", "The panels look great."],
    ],
    "support": [
        ["Our contact never returned the call.", "Support took too long to reply."],
        ["Support found a solution.", "Our contact explained the options."],
    ],
    "other": [["We expected more."], ["Thank you."]],
}


def write(name, columns, rows):
    with (RAW / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f)
        out.writerow(columns.split())
        out.writerows(rows)


def simulate():
    rng = random.Random(202612)
    erp, crm, opps, pool = [], [], [], []
    for i in range(1200):
        region, kind = REGIONS[i % 4], rng.choice(TYPES)
        vat, email = f"TEST{i + 12001}", f"office@client{i:04}.example"
        erp.append([f"A{i:04}", vat, email, region, kind])
        reported = "" if i < 30 else (REGIONS[(i + 1) % 4] if i < 48 else region)
        crm.append([f"C{i:04}", "" if 60 <= i < 66 else vat, email.upper() + " ", reported])
    # Six missing VATs in canonical records. Alias rows have valid VATs.
    for i in range(72):
        crm.append([f"X{i:04}", erp[i][1], erp[i][2], erp[i][3]])
    for i in range(7200):
        idx = rng.randrange(1200)
        region = erp[idx][3]
        crm_id = f"X{idx:04}" if idx < 72 and rng.random() < 0.5 else f"C{idx:04}"
        product, market = rng.choice(PRODUCTS), rng.choice(MARKETS)
        month = rng.randint(1, 11)
        day = f"2026-{month:02}-{rng.randint(1, 28):02}"
        # Explicit scenario: frequent delivery complaints in Iberia in the second half.
        stage = rng.choices(["Won", "Lost", "Open"], [52, 34, 14])[0]
        amount = rng.randrange(15, 480) * 100
        opps.append([f"O{i:05}", crm_id, day, product, market, stage, amount, 2])
        if stage == "Won":
            pool.append((i, region, month))
    for row in opps[:24]:
        opps.append(row[:5] + ["Open", row[6], 1])
    feedback = []
    for j, (i, region, month) in enumerate(rng.sample(pool, 1800)):
        stress = region == "Iberia" and month >= 7
        theme = rng.choices(
            list(TEXT), [58, 12, 9, 10, 8, 3] if stress else [22, 23, 14, 20, 18, 3]
        )[0]
        weights = [72, 16, 12] if stress and theme == "delivery" else [16, 28, 56]
        tier = rng.choices([0, 1, 2], weights)[0]
        score = rng.randint(*[(1, 6), (7, 8), (9, 10)][tier])
        text = rng.choice(TEXT[theme][int(tier != 0)])
        feedback.append([f"F{j:04}", opps[i][0], score, text])
    feedback.extend([row[:] for row in feedback[:5]])
    feedback += [
        [f"BAD{j}", opps[i][0], n, "Invalid score."] for j, n in enumerate([-1, 11, 15, 12])
    ]
    feedback += [[f"ORPHAN{j}", "MISSING", 4, "Unmatched survey."] for j in range(3)]
    write("erp_accounts", "account_id vat email region customer_type", erp)
    write("crm_contacts", "crm_id vat email region", crm)
    write(
        "crm_opportunities",
        "opportunity_id crm_id date product market stage amount_eur revision",
        opps,
    )
    write("surveys", "response_id opportunity_id score comment", feedback)


if __name__ == "__main__":
    simulate()
