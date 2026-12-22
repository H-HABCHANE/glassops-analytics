# GlassOps · Sales, customer feedback and AI validation

An independent, AI-assisted portfolio project by Hicham Habchane. All companies, policies, transactions, comments and test questions in the case are synthetic.

**Should Sales Operations investigate delivery performance in its highest-selling region?** In this scenario, Iberia has €23.35m in won sales. Its Net Promoter Score falls from +42.9 to −14.7. Delivery appears in 77 of 92 July–November detractor comments. Before changing routing, compare actual shipment dates with customer commitments.

## Explore the case

1. Open [the one-page brief](outputs/GlassOps_Brief.pdf) for the business decision.
2. Open [GlassOps.html](outputs/GlassOps.html) in a browser. Choose **Inspect Iberia, Jul–Nov** and inspect the comments. The file works offline. On GitHub, download it before opening it.
3. In **CRM quality**, open Q05. The older open versions of 24 opportunities add €641,100 to the uncorrected pipeline. Follow an ID into the raw export.
4. In **AI validation**, choose **Failed tests**. Two questions about oversized panels went to review. Inspect the nearest policy, draft and final decision.
5. In [GlassOps.xlsx](outputs/GlassOps.xlsx), select region, product, market and customer type in the green dropdown cells. Check Feedback with In scope = 1. Reapply the table filter after changing dropdowns. The workbook contains no macros.

## Results on this fixed simulation

| Check | Result | Interpretation |
|---|---:|---|
| Customer reconciliation | 1,272 CRM records → 1,200 accounts | Preserve the links to deals when merging aliases |
| Integrity checks | 162 exceptions across 8 rules | 72 aliases, 48 region issues, 6 missing VATs, 24 old revisions, 12 survey exclusions |
| Won / closed | 3,781 / 6,200 | 61.0% win rate, excluding 1,000 open opportunities |
| Survey NPS | +33.6 | 965 promoters and 360 detractors across 1,800 responses |
| Retrieval | 35 / 36 | Top policy ID, excluding six out-of-scope questions |
| Final source or escalation | 40 / 42 | Includes six correct referrals. Two unnecessary referrals remain |

The CRM model uses neutral CSV exports. The case does not access Salesforce–Weasy, internal company data or Microsoft Copilot. The local assistant uses MiniLM and Qwen. Optional [Power BI templates](powerbi/README.md) include Power Query M and DAX, and have not been executed in Power BI Desktop.

## Reproduce the results

Use Python 3.11+ with openpyxl. From the project root, run the following in a virtual environment.

```bash
python -m pip install -r requirements.txt
python run.py
```

This rebuilds the SQLite model in memory, exports cleaned tables, scores the saved model outputs, writes the Excel and HTML files and runs the regression suite. It works offline after dependency installation. Use `python run.py --simulate` to replace the raw fixtures with the seeded simulation. The brief is a separate fixed editorial snapshot. Compile its source with `pdflatex -output-directory=outputs docs/GlassOps_Brief.tex`.

### Optional local language model run

Install `requirements-ai.txt` alongside the reporting dependency. The model weights are excluded from the repository. The inference script looks for the standard Hugging Face cache and has network access disabled. To populate an empty cache on a connected machine, run the following before starting inference.

```bash
python -m pip install -r requirements-ai.txt
hf download sentence-transformers/all-MiniLM-L6-v2 --include "*.json" "*.txt" "model.safetensors"
hf download Qwen/Qwen2.5-0.5B-Instruct --include "*.json" "*.txt" "model.safetensors"
python src/assistant.py --ask "How many standard samples can one project receive for free?"
python run.py --inference
```

The last command replaces the saved model outputs. The published run used CPU inference, Transformers 5.23.0, Sentence Transformers 6.3.0 and PyTorch 2.15.0. Library and weight revisions can change generation. The tests flag differences from the frozen baseline.

## Repository map

- [SQL transformations](sql/transform.sql) define matching, revisions, survey quality, topic rules and commercial KPIs.
- [Control specification](data/acceptance.csv), [issue log](outputs/issue_log.csv) and [exception detail](data/clean/exceptions.csv) separate expected from observed counts and proposed actions.
- [AI source cards](data/knowledge/policies.csv), [questions](data/knowledge/questions.csv), [raw drafts](outputs/ai_audit.csv) and [reviewed outputs](outputs/validation.csv) make every test traceable.
- [Method and handoff](docs/Method.md) explains the KPI denominators, limitations, CRM retests and assistant acceptance criteria.
- [Regression tests](tests/test_glassops.py) cover data integrity, business totals, workbook structure, the cached preview and AI scoring.

## Scope

The Iberia pattern was intentionally embedded in the generator. The project demonstrates a way to investigate a business question. It provides no evidence about any real manufacturer or market. The €641,100 adjustment represents an overstatement in a fictional forecast. It is not a saving. The 42 questions also informed the fallback behaviour. Performance on new requests remains unmeasured.
