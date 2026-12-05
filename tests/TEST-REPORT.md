# Test report: documenting-data-pipelines

Date: 2026-11-28. Command: `python -B tests/run_tests.py` (unittest, stdlib).

Result: 49 tests run, 49 passed, 0 failed.

Coverage: positive (golden lineage JSON, edges, derived columns, config/YAML/sensitivity hints, determinism, CTE handling); negative (missing path fails closed with exit 2, no args, empty directory, input untouched); edge (binary, non-UTF-8, oversized, unicode, empty file, unaliased expressions, single-file target, file cap); injection (directive in SQL comment and YAML flagged not followed, DML reported not run); guard (no forbidden APIs, read-only opens, no bytecode cache); frontmatter and hygiene (name, description, allowed-tools exact, owner, size, referenced files exist, no hidden characters or forbidden strings, static SVGs, pattern validity); worked-example checklist assertions; eval.json schema (6 scenarios); reviewer-fix regressions (multiline DML, hooks, quoted names, per-model owners, unsupported file type, case-insensitive patterns without flags, SVG labels, helper user-run statement).

Malicious-style inputs (injection, DML, binary) are built at test time in temp directories; no such fixtures are committed.

## SkillSpector static scan
Command: scan_skill.py on the full skill folder, static mode, no baseline (the earlier runs below).
First run: 7 findings (test file string fragments, importlib loader use, eval wording, unlinked path in SKILL.md). All fixed in the code or wording, not baselined.
Intermediate run after fixes: 1 MEDIUM (wording in SKILL.md), reworded. Final run: findings 0, suppressed 0, risk 0 SAFE, completeness complete.
LLM stage: complete (SkillSpector 2.13.8, static and LLM re-scan of the release tree, 20 of 20 files): 0 findings, risk 0 SAFE.



