#!/usr/bin/env python3
"""Measure the corpus: writes results/data-stats.json and refreshes the tables in docs/data-notes.md."""
import collections
import json
import os
import re
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402

CR = "a.status='in_force' AND a.territory='CR'"
NOTES = os.path.join(esb.ROOT, "docs", "data-notes.md")
QUERIES = [
    ("acts_by_status", "Acts by collection, territory and status",
     "SELECT coll, territory, status, count(*) FROM act GROUP BY 1,2,3 ORDER BY 1,2,3",
     ["collection", "territory", "status", "acts"]),
    ("in_force_by_role", "Czech acts in force by collection and role",
     f"SELECT coll, role, count(*) FROM act a WHERE {CR} GROUP BY 1,2 ORDER BY 1,2", ["collection", "role", "acts"]),
    ("in_force_by_nature", "Collection of Laws, Czech acts in force: class, official nature, role",
     f"SELECT class, nature, role, count(*) FROM act a WHERE {CR} AND coll='sb' GROUP BY 1,2,3 ORDER BY 4 DESC",
     ["class", "nature", "role", "acts"]),
    ("in_force_by_kind", "Collection of Laws, normative acts in force by kind",
     f"SELECT kind, count(*) FROM act a WHERE {CR} AND coll='sb' AND role='normative' GROUP BY 1 ORDER BY 2 DESC",
     ["kind", "acts"]),
    ("gaps", "Acts in force without a usable text",
     "SELECT gap, count(*), group_concat(citation, ', ') FROM act WHERE gap IS NOT NULL GROUP BY 1", ["reason", "acts", "which"]),
    ("body", "Czech acts in force by the parts their text has",
     "SELECT CASE WHEN n+o+p>0 THEN 'has norma, novela or annexes' ELSE 'title, notice and signature only' END, role, count(*) "
     "FROM (SELECT a.role, max(section='norma') n, max(section='novela') o, max(section IN ('prilohy','other')) p "
     f"FROM act a JOIN prov ON act_id=a.id WHERE {CR} GROUP BY a.id) GROUP BY 1,2 ORDER BY 1,2", ["text", "role", "acts"]),
    ("versions", "Versions by state", "SELECT state, count(*) FROM version GROUP BY 1 ORDER BY 2 DESC", ["state", "versions"]),
    ("sections", "Provisions by section", "SELECT section, count(*) FROM prov GROUP BY 1 ORDER BY 2 DESC", ["section", "rows"]),
    ("kinds", "Provisions by kind", "SELECT kind, count(*) FROM prov GROUP BY 1 ORDER BY 2 DESC", ["kind", "rows"]),
    ("refs", "Official references: type and resolution",
     "SELECT rtype, CASE WHEN tgt_prov IS NOT NULL THEN how WHEN tgt_eli IS NULL THEN 'link has no target' "
     "WHEN tgt_act IS NULL THEN 'outside the catalogue (EU)' WHEN tgt_path='' THEN 'whole act' "
     "WHEN t.status<>'in_force' THEN 'provision of an act not in force' "
     "WHEN t.doc_id IS NULL OR t.territory<>'CR' THEN 'target text not loaded' "
     "ELSE 'NOT IN THE VERSION IN FORCE' END AS result, count(*) FROM ref r LEFT JOIN act t ON t.id=r.tgt_act "
     "GROUP BY 1,2 ORDER BY 3 DESC", ["type", "result", "references"]),
    ("amend", "Consolidation links by instruction",
     "SELECT instr, count(*), sum(src_path IS NOT NULL), sum(tgt_path IS NOT NULL) FROM amend GROUP BY 1 ORDER BY 2 DESC",
     ["instruction", "links", "with old text", "with new text"]),
    ("history", "Provision history",
     "SELECT 'old_prov rows', count(*) FROM old_prov UNION ALL SELECT 'old_prov acts', count(DISTINCT act_id) FROM old_prov "
     "UNION ALL SELECT 'future_prov rows', count(*) FROM future_prov "
     "UNION ALL SELECT 'provisions in loaded texts with later effect', count(*) FROM prov, meta WHERE key='snapshot_date' AND eff_from>value",
     ["what", "count"]),
    ("tracing", "Cited units gone from the version in force: does dump 007 name the amendment that removed them?",
     "WITH g AS (SELECT DISTINCT r.tgt_act act, r.tgt_path path, date(o.last_seen,'+1 day') d FROM ref r "
     "JOIN act t ON t.id=r.tgt_act JOIN old_prov o ON o.act_id=r.tgt_act AND o.path=r.tgt_path "
     "WHERE r.tgt_prov IS NULL AND t.doc_id IS NOT NULL AND t.territory='CR'), "
     "h AS (SELECT CASE WHEN EXISTS(SELECT 1 FROM amend m WHERE m.tgt_act=act AND m.effective_from=d AND m.src_path=path) "
     "THEN 'yes, link names the unit' WHEN EXISTS(SELECT 1 FROM amend m WHERE m.tgt_act=act AND m.effective_from=d AND "
     "(m.src_path LIKE path||'/%' OR path LIKE m.src_path||'/%')) THEN 'yes, link names an enclosing or inner unit' "
     "WHEN EXISTS(SELECT 1 FROM amend m WHERE m.tgt_act=act AND m.effective_from=d) THEN 'only the act was amended that day' "
     "ELSE 'no' END a FROM g) SELECT a, count(*) FROM h GROUP BY 1 ORDER BY 2 DESC", ["answer", "units"]),
    ("ingest", "Ingest counters", "SELECT substr(key,6), CAST(value AS INT) FROM meta WHERE key LIKE 'stat.%'", ["counter", "value"]),
]


def markup(db):
    """Count tags, entities and irregular characters over all texts."""
    tags, other = collections.Counter(), collections.Counter()
    tag, entity = re.compile(r"<([A-Za-z][\w-]*)"), re.compile(r"&#?\w+;")
    for text, kind in db.execute("SELECT text, kind FROM prov WHERE text IS NOT NULL"):
        if "<" in text:
            tags.update(tag.findall(text))
        if "&" in text:
            other.update(entity.findall(text))
        other["no-break space"] += text.count("\xa0")
        other["zero-width space"] += text.count("\u200b")
        other["soft hyphen"] += text.count("\xad")
        if kind != "ppc" and "<sup>" in text:
            other["footnote markers"] += len(esb._FOOTNOTE.findall(text))
    math = sum(n for t, n in tags.items() if re.fullmatch(r"m[a-z]+|none", t))
    rows = [[t, n] for t, n in tags.most_common() if not re.fullmatch(r"m[a-z]+|none", t)]
    return rows + [["all MathML tags", math]], [[k, n] for k, n in other.most_common()]


def table(title, head, rows):
    lines = [f"### {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    show = lambda v: "" if v is None else f"{v:,}" if isinstance(v, int) else str(v)
    return "\n".join(lines + ["| " + " | ".join(map(show, r)) + " |" for r in rows]) + "\n"


def main():
    db = sqlite3.connect(f"file:{os.path.join(esb.WORK, 'corpus.sqlite')}?mode=ro", uri=True)
    snapshot = db.execute("SELECT value FROM meta WHERE key='snapshot_date'").fetchone()[0]
    data, parts = {"snapshot_date": snapshot}, [f"Snapshot {snapshot}. Generated by `python3 tools/data_stats.py`; do not edit.\n"]
    for key, title, sql, head in QUERIES:
        rows = [list(r) for r in db.execute(sql)]
        data[key] = [dict(zip(head, r)) for r in rows]
        parts.append(table(title, head, rows))
    tags, other = markup(db)
    for key, title, head, rows in (("tags", "Markup in texts: opening tags", ["tag", "count"], tags),
                                   ("characters", "Entities, special characters, footnotes", ["what", "count"], other)):
        data[key] = [dict(zip(head, r)) for r in rows]
        parts.append(table(title, head, rows))
    out = os.path.join(esb.ROOT, "results", "data-stats.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(NOTES) as f:
        notes = f.read()
    start, end = "<!-- stats:begin -->\n", "<!-- stats:end -->"
    head, _, rest = notes.partition(start)
    with open(NOTES, "w") as f:
        f.write(head + start + "\n".join(parts) + end + rest.partition(end)[2])


if __name__ == "__main__":
    main()
