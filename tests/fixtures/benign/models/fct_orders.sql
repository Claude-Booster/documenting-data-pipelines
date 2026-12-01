{{ config(materialized='table', unique_key='order_id') }}

-- Orders enriched with customer region; grain: one row per order.
with orders as (
    select * from {{ ref('stg_orders') }}
),
customers as (
    select * from {{ source('crm', 'customers') }}
)
select
    o.order_id,
    o.customer_id,
    c.region,
    o.amount_usd * 1.0 as net_amount,
    c.email
from orders o
join customers c on c.id = o.customer_id
