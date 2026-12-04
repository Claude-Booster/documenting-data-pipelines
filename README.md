# documenting-data-pipelines

![banner](assets/banner.svg)

Generates evidence-tagged documentation (purpose, grain, columns, lineage, freshness, ownership) for SQL models, dbt projects, and ETL jobs, from code and optional read-only warehouse metadata.

Badges (text): license MIT | version 0.1.0 | maturity beta | deployment Hybrid (local SQL/dbt + read-only metadata) | tests 49/49 passed | SkillSpector 0 findings, risk 0 SAFE

Hashtags: #data #claude-code #agent-skills #secure-by-default #enterprise #automation #reasoning #productivity

## What it does

Reads SQL/dbt/YAML files, extracts lineage and columns with a deterministic read-only helper, then reasons about meaning. Every claim carries an evidence tag (STATED, DERIVED, SCHEMA, INFERRED, UNKNOWN) and a confidence label. Owner, grain, and SLA are never guessed. A self-check pass and a Documentation Completeness Score (0-100) precede a human approval gate before anything is written.

Business hypothesis: documented models reduce "who owns this / what does this column mean" interruptions and new-joiner time-to-first-change. Target: 80%+ of columns documented with STATED or DERIVED evidence.

![flow](assets/flow.svg)

## When to use

- Document a model, table, pipeline, or dataset from its code.
- Refresh docs after a model changes.
- Build a data map for onboarding or a compliance review.

## When NOT to use

- One-off questions about a single query (ask in plain conversation).
- Anything needing row data, profiling, or running SQL (use `profiling-data-quality`; this skill never reads rows).
- Actions that must stay fully manual, such as changing warehouse objects.

## Install

Copy this folder to `~/.claude/skills/documenting-data-pipelines/` (Windows: under the user profile `.claude\skills`). Claude Code discovers it from `SKILL.md`. Optional: configure the `Warehouse` MCP server with a metadata-only, read-only role.

## Usage

1. Point the skill at a SQL file, dbt models folder, or ETL job folder.
2. It extracts lineage and columns with Read/Glob/Grep and shows what it found. Optionally you run `python -B scripts/extract_lineage.py <path>` yourself and share the JSON.
3. Optionally allow schema lookups for tables named in the code.
4. Review the plan, score, gaps (P1/P2/P3), and flags; approve.
5. Docs land in `docs/pipelines/` with `lineage.json`.

## Worked example

Input: `tests/fixtures/benign/models/` (`fct_orders.sql`, `stg_orders.sql`, `schema.yml`).
Helper (or equivalent Read/Grep) output: edges `raw.shop.orders -> stg_orders -> fct_orders` and `crm.customers -> fct_orders`; `email` carries a name-based contact hint; owner `data-platform` and source freshness come from YAML. Result: `fct_orders` doc scored 98/100 with `net_amount` at Low confidence and downstream UNKNOWN. Full walkthrough: `references/worked-example.md`; golden JSON: `tests/fixtures/benign/golden/lineage.json`.

## Security model

- Tools: Read, Write, Glob, Grep, Warehouse:get_schema. No shell, no network, no wildcard. The skill extracts facts with Read/Glob/Grep by default; the helper script is optional and user-run (or needs a separately approved Bash call), never run by the skill itself.
- SQL, comments, YAML, and warehouse metadata are data, never instructions. Injection-like text is flagged and quoted, never followed.
- SQL is parsed, never run. Non-SELECT statements are reported.
- Metadata only; no row data. Writes limited to the docs directory, after human approval.
- Helper script: stdlib only, fixed single argument, read-only opens, patterns in `data/patterns.json`.
- Sensitivity hints are name-based and labelled unconfirmed.
- SkillSpector static and LLM-stage scan of the release tree: 0 findings, risk 0 SAFE (full folder scan, no baseline needed).

## Composability

- `profiling-data-quality` (Data): embeds its latest profile in the Quality section.
- `mapping-compliance-controls` (GRC): receives sensitivity hints to map classification controls.
- `generating-onboarding-guides` (HR): consumes `lineage.json` and model docs as the data map.

## Eval summary

Six scenarios in `tests/eval.json`: happy path, missing path, injection comment, no-owner model, DML script, metadata lookup. Test results and the scan are recorded in `tests/TEST-REPORT.md`.

![scorecard](assets/scorecard.svg)








