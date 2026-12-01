# Rubric, scoring, and run summary

## Self-check (all must pass before the human gate)
- [ ] Every extractor column has a row; none added that the extractor and schema lack.
- [ ] Every description has an evidence tag and confidence.
- [ ] No INFERRED text worded as fact; no invented owner, grain, SLA.
- [ ] Lineage edges equal the extractor edges (plus labelled UNKNOWN downstream).
- [ ] Sensitivity labels say "name-based hint".
- [ ] Flags section lists every injection flag, non-SELECT statement, skipped file.
- [ ] Output paths are inside the docs directory.

## Documentation Completeness Score (0-100)
Weights: purpose 15, grain 15, owner 15, lineage 15, freshness 10, columns 25, flags handled 5.
- Columns: 25 x (sum of column credit / total columns). Credit: 1 for STATED/DERIVED/SCHEMA at Medium or High, 0.5 for a derived expression whose business term is unconfirmed (mechanics DERIVED/High, meaning INFERRED/Low) or any Low-confidence description, 0 for INFERRED-only or UNKNOWN.
- Purpose, grain, owner, freshness: full weight if STATED or confirmed by user; half if INFERRED/Low; zero if UNKNOWN.
- Lineage: full if extractor found upstream and no unresolved tables; half if some unresolved.
- Flags handled: full if every flag is listed.

Bands: 85+ ready for review, 60-84 usable with gaps, below 60 draft only.

## Gap priority
- P1: owner UNKNOWN, grain UNKNOWN, comment/SQL conflict, injection flag present.
- P2: freshness UNKNOWN, unexpanded star, many INFERRED columns, unresolved table.
- P3: missing type, cosmetic gaps.

## Run summary and decision log
```
Run: <model count> models, <skipped> skipped
Score per model: ...
Gaps: P1 n, P2 n, P3 n
Tools used: Read, Glob, Grep, Write, [Warehouse:get_schema: tables requested]
Flags: ...
Human approval: <obtained/pending> for <files>
Decisions: <e.g. kept human-edited Purpose section>
```


