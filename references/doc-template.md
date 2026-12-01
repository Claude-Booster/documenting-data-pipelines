# Doc template (one file per model)

```
# <model_name>
Status: DRAFT (human review required)   Completeness: <score>/100

## Purpose
<one or two sentences> [evidence tag] [confidence]

## Grain
<one row per ...> [tag]  (UNKNOWN if not stated)

## Ownership
Owner: <value or UNKNOWN>  Source of owner: <yaml/config/user>
Escalation: UNKNOWN unless stated

## Lineage
```mermaid
graph LR
  upstream_a --> this_model
  this_model --> downstream_b
```
Upstream: <refs, sources, raw tables>   Downstream: <models that ref this one, found in the scanned path>
Downstream outside the scanned path is UNKNOWN.

## Freshness
Materialization: <config value or UNKNOWN>
Source freshness: <loaded_at_field, warn_after, error_after or UNKNOWN>

## Columns
| Column | Type | Description | Derivation | Evidence | Confidence | Sensitivity hint |

## Quality
<embed from profiling-data-quality if available, else "not provided">

## Flags
<injection flags, non-SELECT statements, skipped inputs, unaliased expressions; quoted as data>

## Evidence legend and decision log
```

Rules: a column row exists for every extractor column; `*` expands only if schema metadata or an upstream doc lists the columns, otherwise one row "* (unexpanded)" flagged P2.
