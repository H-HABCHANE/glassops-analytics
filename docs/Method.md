# Method and operational handoff

## From four exports to two reporting tables

| File | One row per | Key | Rule |
|---|---|---|---|
| erp_accounts | Reference account | account_id | Authoritative region and customer type |
| crm_contacts | Source record | crm_id | Match VAT, then unique normalised email only if VAT is absent |
| crm_opportunities | Deal revision | opportunity_id + revision | Keep the highest revision for each deal |
| surveys | Imported response | response_id | Deduplicate, require integer 0–10 and a valid opportunity ID |

The account crosswalk retains aliases. The pipeline stops if an account cannot be matched or a revision key is ambiguous. In this simulation duplicate survey IDs are identical copies. A live implementation would quarantine conflicting versions pending investigation. One survey response contributes one vote. A single account can submit multiple responses. The month is the linked opportunity month.

**Won sales** adds the value of deals marked Won. **Open pipeline** adds open amounts without probability weighting. **Win rate** divides wins by wins plus losses. The sales and survey tables are aggregated independently, preventing multiplication of revenue when several surveys reference one deal.

**NPS** equals 100 times the mean of the individual votes. Scores of 9–10 yield +1, 7–8 yield 0 and 0–6 yield −1. A blank ratio indicates an empty denominator. The browser flags small samples below 30 and scores below +30 as illustrative review thresholds.

**Comment themes** use a transparent first-match rule, in order of delivery, samples, billing, quality and support. Other text stays unclassified in Other. One comment receives one theme. Repeated templates and predefined categories make this a demonstration of qualitative coding. Review a sample of new verbatims before applying these rules to another collection.

## Is the NPS change larger than sampling noise?

`src/uncertainty.py` compares January–June with July–November in each region. It resamples accounts 2,000 times with a fixed seed and reports the 2.5th and 97.5th percentiles of the change. Resampling accounts keeps the responses of one customer together.

The calculation is repeated without the comments classified as Delivery. In Iberia the change moves from −57.5 to −12.1 points. Removing a theme also removes its satisfied customers, so this is a description and not a causal estimate. The split date was chosen after looking at the trend and eight intervals are reported without a multiple-comparison correction. With a real survey, response bias would add uncertainty that this interval does not measure.

## Reproduce Q05 and verify the fix

1. Pick a source ID in Exceptions with rule Q05. Locate the two revisions in crm_opportunities.csv.
2. Filter the raw file to Open. The total is €25,327,400 before revision control.
3. In sql/transform.sql, inspect the row number ordered by revision within each opportunity. Only the latest revision enters Deals.
4. Retest distinct opportunity IDs and the open total. Expect 7,200 IDs, 1,000 open deals and €24,686,300 in open pipeline. The reduction of €641,100 is a reporting correction.
5. Ask Sales Operations to confirm that the next export contains only current versions. Q07 and Q08 remain open for source correction. Their seven suspect rows are excluded from reporting. A passed count check alone cannot close an upstream incident.

## Knowledge management and assistant evaluation

Each of the 12 policies has an ID, topic, owner and revision. The cards describe fictional routing, sample and invoice rules. An embedding model retrieves one candidate. A similarity floor of 0.34, restricted regional matching and simple scope checks can route the question directly to a human. The local generator receives a single candidate and is asked to quote it verbatim.

The initial rule accepted a generated answer only when identical to the policy. That criterion rejected some useful paraphrases. After reviewing the drafts, the revised rule displays the source itself if the draft differs and similarity is at least 0.50, provided the scope checks passed. The system sent eight requests to review, including six expected referrals. The two unnecessary referrals concerned oversized panels. The next step is to add product synonyms, then test on separate questions without changing the existing benchmark.

An exact quotation checks fidelity to one source. A valid answer still requires choosing the right source and ensuring that it applies. Current scope checks are deliberately narrow. The assistant has no access to live inventory, billing status or customer records and cannot approve an order or modify payment details.

## Transfer to a Copilot or CRM pilot

1. Ask a policy owner to approve each source, define its audience, set a revision date and remove obsolete copies. Replace the fictional examples only within the approved environment.
2. Reuse the question set as a starting point for acceptance tests. Add independently written questions, ambiguous requests, conflicting revisions and restricted documents. Keep them separate from development cases.
3. For each run log the question, expected policy, observed citation, unsupported claims, human escalation, reviewer and decision. Reproduce failures with the same role and document version.
4. Require the business reviewer to approve high-impact changes. Keep bank changes, unsupported factory destinations and missing permissions in human review. Rerun prior failures after each fix and attach the results to the ticket.
5. For a live CRM export, confirm the regional hierarchy, currency conversion date, stage definitions, account merge rules and record access with Sales Operations. The exercise makes no assumptions about proprietary fields or credentials.
