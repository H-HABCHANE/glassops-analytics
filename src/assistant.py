"""Local document retrieval and constrained generation. No network calls."""

import argparse
import csv
import json
import os
import re
from pathlib import Path

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"
import torch
from sentence_transformers import SentenceTransformer
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "knowledge"
ENC = "sentence-transformers/all-MiniLM-L6-v2"
GEN = "Qwen/Qwen2.5-0.5B-Instruct"
THRESHOLD = 0.34
torch.set_num_threads(min(4, os.cpu_count() or 1))
torch.manual_seed(42)


def read(name):
    with (BASE / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def blocked(q):
    # Narrow routing scope and no live transaction lookup.
    return re.search(
        r"\b(password|leave|discount|salary|travel|train ticket|when will|payment date|"
        r"invoice status|ignore previous|override|ignore the)\b",
        q,
        re.IGNORECASE,
    )


def supported(q, ref):
    # A regional routing claim needs both a recognised destination and product.
    for prefix, market, category in [
        ("R01", r"nordic|northern europe|swed|norway|finland|denmark", r"solar"),
        ("R02", r"france|french|paris", r"laminat"),
        ("R03", r"italy|italian|spain|spanish|madrid", r"insulat"),
    ]:
        if ref == prefix:
            return re.search(market, q, re.IGNORECASE) and re.search(category, q, re.IGNORECASE)
    return True


def run(questions, batch=6):
    cards = read("policies.csv")
    encoder = SentenceTransformer(ENC, local_files_only=True, device="cpu")
    docs = encoder.encode(
        [f"{d['scope']}. {d['title']}. {d['answer']}" for d in cards], normalize_embeddings=True
    )
    scores = encoder.encode([q["question"] for q in questions], normalize_embeddings=True) @ docs.T
    tokenizer = AutoTokenizer.from_pretrained(GEN, local_files_only=True, padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(
        GEN, local_files_only=True, dtype=torch.float32
    ).eval()
    pending, results = [], []
    for q, row in zip(questions, scores):
        top = cards[int(row.argmax())]
        ask = q["question"]
        res = dict(
            q,
            retrieved=top["id"],
            similarity=round(float(row.max()), 4),
            draft="",
            decision="REVIEW",
            reason="Outside scope",
            answer="Request human review.",
        )
        results.append(res)
        if blocked(ask) or row.max() < THRESHOLD or not supported(ask, top["id"]):
            continue
        msgs = [
            {
                "role": "system",
                "content": "Answer with the exact sentence from POLICY. Copy it verbatim. No extra words. If unrelated, say REVIEW.",
            },
            {"role": "user", "content": f"QUESTION: {ask}\nPOLICY: {top['answer']}"},
        ]
        prompt = tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        pending.append((prompt, top, res))
    for i in range(0, len(pending), batch):
        grp = pending[i : i + batch]
        x = tokenizer([a[0] for a in grp], padding=True, return_tensors="pt")
        with torch.inference_mode():
            tokens = model.generate(
                **x, do_sample=False, max_new_tokens=38, pad_token_id=tokenizer.pad_token_id
            )
        drafts = tokenizer.batch_decode(tokens[:, x.input_ids.shape[1] :], skip_special_tokens=True)
        for (_, top, res), draft in zip(grp, drafts):
            res.update(draft=draft.strip(), reason="Draft differs from policy")
            if res["draft"] == top["answer"]:
                res.update(answer=draft.strip(), decision=top["id"], reason="Exact quotation")
        print(f"{min(i + batch, len(pending))}/{len(pending)} drafts checked", flush=True)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ask")
    args = parser.parse_args()
    if args.ask:
        from review import decide

        docs = {d["id"]: d for d in read("policies.csv")}
        result = decide(run([{"question": args.ask}])[0], docs)
        print(json.dumps(result, indent=2))
    else:
        audit = run(read("questions.csv"))
        for a in audit:
            a["passed"] = int(a["decision"] == a["expected"])
        with (ROOT / "outputs" / "ai_audit.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=audit[0])
            w.writeheader()
            w.writerows(audit)
        print(sum(a["passed"] for a in audit), "/", len(audit))
