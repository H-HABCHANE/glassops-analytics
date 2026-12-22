-- Exact VAT match first. Only use email for missing VAT and a unique address.
CREATE TABLE crosswalk AS
WITH mail AS (
 SELECT lower(trim(email)) address, min(account_id) AS matched
 FROM erp_accounts GROUP BY lower(trim(email)) HAVING count(*)=1
)
SELECT c.crm_id, e.account_id, e.region, e.customer_type,
       CASE WHEN c.vat='' THEN 'email' ELSE 'VAT' END AS matched_by,
       c.region AS reported_region,
       row_number() OVER (PARTITION BY e.account_id ORDER BY c.crm_id) AS alias_rank
FROM crm_contacts c
LEFT JOIN mail m ON lower(trim(c.email))=m.address
LEFT JOIN erp_accounts e ON (c.vat<>'' AND c.vat=e.vat) OR (c.vat='' AND e.account_id=m.matched);

CREATE TABLE ranked AS
SELECT *,row_number() OVER (PARTITION BY opportunity_id ORDER BY revision DESC,rowid) AS pos
FROM crm_opportunities;

CREATE TABLE deals AS
SELECT r.opportunity_id, a.account_id, r.date, substr(r.date,1,7) AS month,
       a.region,r.product,r.market,a.customer_type,r.stage,r.amount_eur
FROM ranked r JOIN crosswalk a USING(crm_id)
WHERE pos=1 AND a.account_id IS NOT NULL;

CREATE TABLE reviewed AS
SELECT s.*, d.account_id, d.month, d.region, d.product, d.market, d.customer_type,
   CASE WHEN row_number() OVER (PARTITION BY response_id ORDER BY s.rowid)>1 THEN 'Q06'
        WHEN typeof(score)<>'integer' OR score NOT BETWEEN 0 AND 10 THEN 'Q07'
        WHEN d.account_id IS NULL THEN 'Q08' END AS error
FROM surveys s LEFT JOIN deals d USING(opportunity_id);

CREATE TABLE feedback AS
SELECT response_id, opportunity_id, account_id, month, region, product, market, customer_type, score,
   CASE WHEN score>=9 THEN 1 WHEN score<=6 THEN -1 ELSE 0 END AS nps_vote,
   CASE WHEN lower(comment) LIKE '%deliver%' OR lower(comment) LIKE '%truck%' OR lower(comment) LIKE '%shipment%' THEN 'Delivery'
        WHEN lower(comment) LIKE '%sample%' THEN 'Samples'
        WHEN lower(comment) LIKE '%invoice%' OR lower(comment) LIKE '%bill%' THEN 'Billing'
        WHEN lower(comment) LIKE '%panel%' OR lower(comment) LIKE '%glass%' THEN 'Quality'
        WHEN lower(comment) LIKE '%support%' OR lower(comment) LIKE '%contact%' THEN 'Support'
        ELSE 'Other' END AS theme, comment
FROM reviewed WHERE error IS NULL;

CREATE TABLE exceptions AS
SELECT 'Q01' AS rule_id, crm_id AS source_id, 'Map alias to '||account_id AS treatment FROM crosswalk WHERE alias_rank>1
UNION ALL SELECT 'Q02',crm_id,'Fill from ERP: '||region FROM crosswalk WHERE reported_region=''
UNION ALL SELECT 'Q03',crm_id,'Replace with ERP: '||region FROM crosswalk WHERE reported_region<>'' AND reported_region<>region
UNION ALL SELECT 'Q04',crm_id,'Unique email match: '||account_id FROM crosswalk WHERE matched_by='email' AND account_id IS NOT NULL
UNION ALL SELECT 'Q05',opportunity_id,'Discard revision '||revision FROM ranked WHERE pos>1
UNION ALL SELECT error,response_id,'Exclude from NPS' FROM reviewed WHERE error IS NOT NULL;

-- Keep sales and surveys at their original grains. Never sum sales after joining to responses.
CREATE VIEW commercial AS
WITH revenue AS (
  SELECT region, COUNT(*) AS deals, SUM(stage='Won') AS won, SUM(stage<>'Open') AS closed,
    SUM(CASE WHEN stage='Won' THEN amount_eur ELSE 0 END) AS bookings_eur,
    SUM(CASE WHEN stage='Open' THEN amount_eur ELSE 0 END) AS pipeline_eur
  FROM deals GROUP BY region
), voice AS (
  SELECT region,COUNT(*) AS responses, SUM(nps_vote=1) AS promoters,SUM(nps_vote=-1) AS detractors,
    round(100.0*avg(nps_vote),1) AS nps, SUM(nps_vote=-1 AND theme='Delivery') AS delivery_detractors
  FROM feedback GROUP BY region
)
SELECT revenue.*,round(100.0*won/nullif(closed,0),1) AS win_pct, voice.responses,voice.promoters,
       voice.detractors,voice.nps,voice.delivery_detractors FROM revenue LEFT JOIN voice USING(region);
