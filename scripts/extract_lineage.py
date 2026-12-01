#!/usr/bin/env python3
"""Deterministic metadata extractor for SQL / dbt model files.

Usage: python -B extract_lineage.py <file-or-directory>
Prints one JSON document to stdout. Read-only: SQL text is parsed as data and
never run; no network access, no child programs. Exit codes: 0 ok, 2 bad input.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PATTERNS = os.path.join(HERE, "..", "data", "patterns.json")


def load_patterns():
    with open(PATTERNS, "r", encoding="utf-8") as fh:
        return json.load(fh)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def read_text(path, limit):
    """Return (text, problem). problem is a short label when unreadable."""
    try:
        if os.path.getsize(path) > limit:
            return None, "too_large"
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError:
        return None, "unreadable"
    if b"\x00" in raw:
        return None, "binary"
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError:
        return None, "not_utf8"


def strip_comments(text, pats):
    for p in pats["comment_patterns"]:
        text = re.sub(p, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)
    return text


def split_top(text, sep=","):
    parts, depth, cur, quote = [], 0, [], None
    for ch in text:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        elif ch == sep and depth == 0:
            parts.append("".join(cur))
            cur = []
            continue
        cur.append(ch)
    parts.append("".join(cur))
    return parts


def final_select_list(sql):
    """Text between the last depth-0 SELECT and its depth-0 FROM."""
    depth, sel, frm = 0, None, None
    for m in re.finditer(r"\(|\)|\bselect\b|\bfrom\b", sql, flags=re.I):
        tok = m.group(0).lower()
        if tok == "(":
            depth += 1
        elif tok == ")":
            depth -= 1
        elif depth == 0 and tok == "select":
            sel, frm = m.end(), None
        elif depth == 0 and tok == "from" and sel is not None and frm is None:
            frm = m.start()
    if sel is None:
        return ""
    return sql[sel:frm] if frm is not None else sql[sel:]


def parse_columns(select_text):
    cols = []
    for raw in split_top(select_text):
        expr = " ".join(raw.split())
        expr = re.sub(r"^(distinct)\s+", "", expr, flags=re.I)
        if not expr:
            continue
        m = re.match(r"(?is)^(.*\S)\s+as\s+[\"`]?(\w+)[\"`]?$", expr)
        if m:
            name, body = m.group(2), m.group(1)
            derived = not re.fullmatch(r"[\w\.]+", body)
        elif re.fullmatch(r"(?:\w+\.)?\*", expr):
            name, derived = "*", False
        elif re.fullmatch(r"[\w\.]+", expr):
            name, derived = expr.split(".")[-1], False
        else:
            name, derived = None, True
        cols.append({"name": name, "expr": expr[:160], "derived": derived})
    return cols


def parse_sql(path, text, pats):
    cleaned = strip_comments(text, pats)
    cfg = {}
    cm = re.search(pats["config_pattern"], cleaned, flags=re.S)
    if cm:
        for key in pats["config_keys"]:
            km = re.search(key + r"\s*=\s*(\[[^\]]*\]|['\"][^'\"]*['\"])", cm.group(1))
            if km:
                cfg[key] = km.group(1).strip("'\"")
    refs = sorted(set(re.findall(pats["ref_pattern"], cleaned)))
    sources = sorted({a + "." + b for a, b in re.findall(pats["source_pattern"], cleaned)})
    sql = re.sub(pats["ref_pattern"], lambda m: m.group(1), cleaned)
    sql = re.sub(pats["source_pattern"], lambda m: m.group(1) + "." + m.group(2), sql)
    sql = re.sub(pats["jinja_block_pattern"], " ", sql, flags=re.S)
    ctes = sorted({c for c in re.findall(pats["cte_pattern"], sql, flags=re.I)})
    skip = {c.lower() for c in ctes} | set(pats["not_table_words"])
    names = [re.sub(r"[\"`]", "", t) for t in re.findall(pats["table_ref_pattern"], sql, flags=re.I)]
    tables = sorted({n for n in names if n and n.lower() not in skip})
    stmts = {s.lower() for s in re.findall(pats["statement_pattern"], sql, flags=re.I)}
    for hook in ("pre_hook", "post_hook"):
        stmts.update(s.lower() for s in re.findall(pats["statement_pattern"], cfg.get(hook, ""), flags=re.I))
    stmts = sorted(stmts)
    cols = parse_columns(final_select_list(sql))
    return {
        "file": path, "kind": "sql", "model": os.path.splitext(os.path.basename(path))[0],
        "config": cfg, "refs": refs, "sources": sources, "tables": tables, "ctes": ctes,
        "columns": cols, "non_select_statements": stmts,
    }


def parse_yaml(path, text, pats):
    names = re.findall(r"(?m)^\s*-\s*name\s*:\s*([\w\.\-]+)", text)
    owners, stack = {}, []
    for line in text.splitlines():
        nm = re.match(r"^(\s*)-\s*name\s*:\s*([\w\.\-]+)", line)
        if nm:
            indent = len(nm.group(1)) + 2
            while stack and stack[-1][0] >= indent:
                stack.pop()
            stack.append((indent, nm.group(2)))
            continue
        om = re.match(r"^(\s*)owner\s*:\s*(.+?)\s*$", line)
        if om:
            cur = len(om.group(1))
            while stack and stack[-1][0] > cur:
                stack.pop()
            owners[stack[-1][1] if stack else ""] = om.group(2).strip("'\"")
    return {
        "file": path, "kind": "yaml", "names": names,
        "description_count": len(re.findall(r"(?m)^\s*description\s*:\s*\S", text)),
        "freshness_keys": sorted(k for k in pats["yaml_freshness_keys"] if re.search(k + r"\s*:", text)),
        "owners": owners,
    }


def scan_flags(text, pats):
    hits = []
    for p in pats["injection_patterns"]:
        for m in re.finditer(p, text, flags=re.I):
            hits.append({"line": line_of(text, m.start()), "pattern": p})
    return sorted(hits, key=lambda h: (h["line"], h["pattern"]))


def pii_hints(columns, pats):
    out = []
    for c in columns:
        n = (c["name"] or "").lower()
        for hint, cls in pats["pii_column_hints"].items():
            if hint in n:
                out.append({"column": c["name"], "class": cls, "basis": "name_only"})
                break
    return out


def collect(target, pats):
    if os.path.isfile(target):
        return [target], False
    found = []
    for root, dirs, files in os.walk(target):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for f in sorted(files):
            ext = os.path.splitext(f)[1].lower()
            if ext in pats["extensions"]["sql"] + pats["extensions"]["yaml"]:
                found.append(os.path.join(root, f))
    cap = pats["limits"]["max_files"]
    return found[:cap], len(found) > cap


def build(target):
    pats = load_patterns()
    if not target or not os.path.exists(target):
        return None, "input path does not exist"
    if os.path.isfile(target):
        ext = os.path.splitext(target)[1].lower()
        if ext not in pats["extensions"]["sql"] + pats["extensions"]["yaml"]:
            return None, "unsupported file type (expected .sql, .yml, .yaml)"
    files, truncated = collect(target, pats)
    base = target if os.path.isdir(target) else os.path.dirname(target)
    models, skipped = [], []
    for path in files:
        rel = os.path.relpath(path, base).replace(os.sep, "/")
        text, problem = read_text(path, pats["limits"]["max_file_bytes"])
        if problem:
            skipped.append({"file": rel, "reason": problem})
            continue
        ext = os.path.splitext(path)[1].lower()
        rec = parse_yaml(rel, text, pats) if ext in pats["extensions"]["yaml"] else parse_sql(rel, text, pats)
        rec["injection_flags"] = scan_flags(text, pats)
        if rec["kind"] == "sql":
            rec["pii_hints"] = pii_hints(rec["columns"], pats)
        models.append(rec)
    edges = []
    for m in models:
        if m["kind"] == "sql":
            for up in m["refs"] + m["sources"] + [t for t in m["tables"] if t not in m["refs"]]:
                edges.append({"from": up, "to": m["model"]})
    edges = sorted({(e["from"], e["to"]) for e in edges})
    result = {
        "files": models, "skipped": sorted(skipped, key=lambda s: s["file"]),
        "edges": [{"from": a, "to": b} for a, b in edges],
        "truncated": truncated,
    }
    return result, None


def main(argv):
    if len(argv) != 2:
        sys.stderr.write("usage: extract_lineage.py <file-or-directory>\n")
        return 2
    result, err = build(argv[1])
    if err:
        sys.stderr.write("error: " + err + "\n")
        return 2
    sys.stdout.write(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))


