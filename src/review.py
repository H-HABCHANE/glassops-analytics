"""Re-score logged drafts without inference. Run this after assistant.py."""

from pipeline import DATA, OUT, read_csv, write_csv

# A development-set comparison, not an estimate of out-of-sample accuracy.
MIN_EXTRACT = 0.50


def decide(row, policies):
    out = dict(row)
    out["candidate_policy"] = policies[row["retrieved"]]["answer"]
    out["final_id"] = row["decision"]
    out["method"] = "Human review" if row["decision"] == "REVIEW" else "Verified generation"
    if row["reason"] == "Draft differs from policy" and float(row["similarity"]) >= MIN_EXTRACT:
        out.update(final_id=row["retrieved"], method="Policy excerpt")
    out["final_answer"] = (
        policies[out["final_id"]]["answer"]
        if out["final_id"] != "REVIEW"
        else "Request human review."
    )
    if "expected" in row:
        out["final_pass"] = int(out["final_id"] == row["expected"])
    return out


if __name__ == "__main__":
    docs = {d["id"]: d for d in read_csv(DATA / "knowledge" / "policies.csv")}
    results = [decide(r, docs) for r in read_csv(OUT / "ai_audit.csv")]
    write_csv(OUT / "validation.csv", results)
    print(f"Correct source or escalation: {sum(i['final_pass'] for i in results)}/{len(results)}")
