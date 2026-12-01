# Worked example

Input: the models directory with `fct_orders.sql`, `stg_orders.sql`, `schema.yml` (see `tests/fixtures/benign/models/`).

Extractor result (abridged, full golden in `tests/fixtures/benign/golden/lineage.json`):
- edges: raw.shop.orders to stg_orders; stg_orders to fct_orders; crm.customers to fct_orders
- fct_orders columns: order_id, customer_id, region (passthrough), net_amount (derived), email (name-based contact hint)
- YAML: owner data-platform, source freshness loaded_at_field and warn_after

Resulting doc for fct_orders (abridged):

```
# fct_orders
Status: DRAFT   Completeness: 98/100

Purpose: Orders enriched with customer region. [STATED, comment] High
Grain: one row per order. [STATED, comment] High (unique_key order_id agrees)
Owner: data-platform [STATED, schema.yml meta]
Lineage: stg_orders, crm.customers -> fct_orders ; downstream UNKNOWN
Freshness: materialized table. Source crm freshness warn after 12 hours. [STATED]

| Column | Description | Evidence | Confidence | Hint |
| order_id | Passed through unchanged from stg_orders (o.order_id) | DERIVED | High | |
| customer_id | Passed through unchanged from stg_orders (o.customer_id) | DERIVED | High | |
| region | Passed through unchanged from crm.customers (c.region) | DERIVED | High | |
| net_amount | Formula: amount_usd multiplied by 1.0. Meaning of "net" is not stated anywhere | DERIVED (formula) / INFERRED (meaning) | High / Low, half credit | |
| email | Passed through unchanged from crm.customers (c.email) | DERIVED | High | contact (name-based hint, unconfirmed) |
Gaps: P2 net_amount meaning of net unconfirmed; P3 no column types (no metadata requested).
```

Score arithmetic: purpose 15 + grain 15 + owner 15 + lineage 15 + freshness 10 + columns 22.5 (four columns full credit; net_amount has a mechanical formula but an unconfirmed business term, so half credit: 25 x 4.5/5) + flags 5 = 97.5, shown as 98. Downstream UNKNOWN is listed as a note, not penalized.



