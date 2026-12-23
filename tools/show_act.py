#!/usr/bin/env python3
"""Print an act from the corpus as clean text with provision labels.

    python3 tools/show_act.py 262/2006              whole act (collection "Sb." is the default)
    python3 tools/show_act.py 262/2006 52           one section; also "§ 52", "čl. 5", "příloha 1", "par_52-pism_c"
    python3 tools/show_act.py "1/2000 Sb. m. s."    another collection
Options: --raw keeps the source markup, --refs lists official references, --list prints labels only.
"""
import argparse
import os
import re
import signal
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402

DB = os.path.join(esb.WORK, "corpus.sqlite")
CONTAINERS = ("prefix", "norma", "novela", "prilohy", "zaver", "postfix", "poznamkypodcarou")


def find_act(db, citation):
    citation = " ".join(citation.split())
    if not re.search(r"\s", citation):
        citation += " Sb."
    row = db.execute("SELECT * FROM act WHERE citation=?", (citation,)).fetchone()
    if row is None:
        raise SystemExit(f"act {citation} is not in the catalogue")
    return row


def anchor_from(query):
    """'§ 52 písm. c)' / '52' / 'čl. 5 odst. 1' / 'příloha č. 2' -> anchor such as 'par_52-pism_c'."""
    q = query.strip()
    if re.fullmatch(r"\w+_[\w:.*-]+", q):
        return q
    if re.fullmatch(r"\d+[a-z]*", q):
        return f"par_{q}"
    units = [("par", r"§\s*(\d+[a-z]*)"), ("cl", r"[čc]l(?:\.|ánek)\s*(\w+)"), ("pril", r"příloh\w+\s*(?:č\.)?\s*(\w+)"),
             ("odst", r"odst(?:\.|avec)\s*(\w+)"), ("pism", r"písm(?:\.|eno)\s*(\w+)"), ("bod", r"bod\w*\s*(\w+)")]
    found = sorted((m.start(), f"{kind}_{m[1]}") for kind, rx in units for m in re.finditer(rx, q, re.I))
    if not found:
        raise SystemExit(f"cannot read the provision '{query}'")
    return "-".join(name for _, name in found)


def select(db, act_id, query):
    """Provisions of the act in reading order, optionally only one unit with everything below it."""
    if not query:
        return db.execute("SELECT * FROM prov WHERE act_id=? ORDER BY ord", (act_id,)).fetchall()
    anchor = anchor_from(query)
    roots = db.execute("SELECT id FROM prov WHERE act_id=? AND anchor=? ORDER BY ord", (act_id, anchor)).fetchall()
    if not roots:   # e.g. the Charter 2/1993: its articles sit in an annex, anchor "prilohy-cl_36"
        roots = db.execute("SELECT id FROM prov WHERE act_id=? AND anchor LIKE ? ESCAPE '\\' ORDER BY ord",
                           (act_id, "%-" + anchor.replace("_", "\\_"))).fetchall()
    return [r for root in roots for r in db.execute(
        "WITH RECURSIVE t(id) AS (VALUES(?) UNION ALL SELECT p.id FROM prov p JOIN t ON p.parent_id=t.id) "
        "SELECT p.* FROM prov p JOIN t USING(id) ORDER BY ord", (root["id"],))]


def show(db, act, rows, raw=False, refs=False, only_labels=False):
    print(f"{act['citation']}  {act['title']}")
    print(f"{act['kind']}, {act['role']}, {act['status']}"
          + (f", version {act['version_eli']}" if act["version_eli"] else ""))
    if act["gap"]:
        print(f"NOTE: {act['gap']}")
    print()
    depth = {}
    for r in rows:
        depth[r["id"]] = level = depth.get(r["parent_id"], -1) + 1
        if r["kind"] in CONTAINERS and not r["text"]:
            continue
        if only_labels:
            if r["label"]:
                print(f"{r['label']}\t{r['path']}")
            continue
        text = r["text"] if raw else esb.clean(r["text"])
        label = f"[{r['label'].strip()}] " if r["label"] else ""
        if r["eff_from"] and r["eff_from"] > act["snapshot"]:
            label += f"(effective from {r['eff_from']}) "
        pad = "  " * max(level - 1, 0)
        print(pad + (label + (text or "")).replace("\n", "\n" + pad + "    "))
        if refs:
            for x in db.execute("SELECT r.*, t.citation AS act FROM ref r LEFT JOIN act t ON t.id=r.tgt_act "
                                "WHERE src_prov=? ORDER BY r.id", (r["id"],)):
                state = x["how"] or ("whole act" if x["tgt_path"] == "" else "NOT IN FORCE VERSION")
                print(f"{pad}      -> {esb.clean(x['citation'])!r}: {x['act'] or x['tgt_eli']} {x['tgt_path'] or ''} [{state}]")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("act")
    p.add_argument("provision", nargs="*")
    p.add_argument("--raw", action="store_true")
    p.add_argument("--refs", action="store_true")
    p.add_argument("--list", action="store_true")
    p.add_argument("--db", default=DB)
    args = p.parse_args()
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)   # quiet when piped into head
    db = sqlite3.connect(f"file:{args.db}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    act = dict(find_act(db, args.act))
    act["snapshot"] = db.execute("SELECT value FROM meta WHERE key='snapshot_date'").fetchone()[0]
    query = " ".join(args.provision)
    rows = select(db, act["id"], query)
    if not rows:
        why = f"no provision {query}" if act["doc_id"] and query else f"no text loaded (status {act['status']})"
        raise SystemExit(f"{act['citation']} {act['title']}: {why}")
    show(db, act, rows, args.raw, args.refs, args.list)


if __name__ == "__main__":
    main()
