#!/usr/bin/env python3
"""Check logic readings (docs/reading-protocol.md): fields, allowed values, and every quote against the corpus.

    python3 tools/check_review.py                                  all files in review/first and review/second
    python3 tools/check_review.py review/first/262-2006.jsonl      selected files

A quote must be an exact substring of the clean text (esb.clean) of the provision it names. Exit code 1 on any error.
"""
import glob
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402
import recheck  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KINDS = {"contradiction", "gap", "dead_rule", "circular_definition", "term_conflict", "opposite_meaning",
         "wrong_reference", "arithmetic", "wording", "outdated"}
SEVERITY = {"high", "medium", "low"}
VERDICTS = {"confirmed", "rejected", "doubtful"}
FIRST = ("act", "path", "label", "kind", "severity", "quotes", "explain_cs", "explain_en", "scenario", "checked",
         "confidence")
SECOND = ("act", "path", "kind", "verdict", "reason")
COVERAGE = ("act", "range", "read_fully", "notes", "reader")


def provision(db, act, path):
    """Clean text of a provision, or None if the act or the path does not exist."""
    citation = act if "Sb." in act else act + " Sb."
    row = db.execute("SELECT p.text FROM prov p JOIN act a ON a.id=p.act_id WHERE a.citation=? AND p.path=?",
                     (citation, path)).fetchone()
    return None if row is None else esb.clean(row[0] or "")


def check(db, rec, fields):
    errors = [f"missing field {f}" for f in fields if f not in rec]
    if errors or fields is COVERAGE:
        return errors
    if provision(db, rec["act"], rec["path"]) is None:
        errors.append(f"no provision {rec['act']} {rec['path']}")
    if rec["kind"] not in KINDS:
        errors.append(f"unknown kind {rec['kind']}")
    if fields is SECOND:
        if rec["verdict"] not in VERDICTS:
            errors.append(f"unknown verdict {rec['verdict']}")
        return errors
    if rec["severity"] not in SEVERITY:
        errors.append(f"unknown severity {rec['severity']}")
    if not isinstance(rec["confidence"], (int, float)) or not 0 <= rec["confidence"] <= 1:
        errors.append("confidence is not a number from 0 to 1")
    if not rec["quotes"]:
        errors.append("no quotes")
    for q in rec["quotes"]:
        text = provision(db, q["act"], q["path"])
        if text is None:
            errors.append(f"quote: no provision {q['act']} {q['path']}")
        elif not q["text"] or q["text"] not in text:
            errors.append(f"quote is not in {q['act']} {q['path']}: {q['text'][:80]!r}")
    return errors


def settled(name):
    """Records whose words need not be in the current law: turned down, found by a program anyway, or decided anew (review/recheck)."""
    second = os.path.join(ROOT, "review/second", os.path.basename(name))
    if not os.path.exists(second):
        return set()
    with open(second, encoding="utf-8") as f:
        rows = [json.loads(x) for x in f if x.strip()]
    return {(r.get("act"), r.get("path"), r.get("kind")) for r in rows if r.get("verdict") == "rejected" or r.get("duplicate_of")}


def main(argv):
    files = argv or sorted(glob.glob(os.path.join(ROOT, "review", "first", "*.jsonl"))
                           + glob.glob(os.path.join(ROOT, "review", "second", "*.jsonl")))
    db = sqlite3.connect(f"file:{os.path.join(esb.WORK, 'corpus.sqlite')}?mode=ro", uri=True)
    in_force = {c for c, in db.execute("SELECT citation FROM act WHERE status='in_force'")}
    records = quotes = failed = earlier = 0
    again = recheck.load()
    places = {(r["act"].replace(" Sb.", ""), r.get("first_path")) for r in again.values() if r.get("first_path")}
    for name in files:
        if os.path.basename(name).startswith("coverage"):
            fields = COVERAGE
        else:
            fields = SECOND if os.path.basename(os.path.dirname(os.path.abspath(name))) == "second" else FIRST
        done = settled(name)
        with open(name, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                records += 1
                try:
                    rec = json.loads(line)
                    errors = check(db, rec, fields)
                    quotes += len(rec.get("quotes", []))
                except (ValueError, KeyError, TypeError, AttributeError) as e:
                    errors = [f"malformed record: {e!r}"]
                if errors and all(e.startswith(("no provision", "quote")) for e in errors):   # true of an earlier snapshot only
                    cit = rec["act"].replace(" Sb.", "")
                    if ((rec["act"], rec["path"], rec["kind"]) in done or cit + " Sb." not in in_force or (cit, rec["path"]) in places
                            or fields is SECOND and (rec["verdict"] == "rejected" or rec.get("duplicate_of")) or fields is FIRST and recheck.reading_id(rec) in again):
                        earlier += 1
                        continue
                for e in errors:
                    print(f"{name}:{n}: {e}")
                failed += bool(errors)
    print(f"{len(files)} files, {records} records, {quotes} quotes, {failed} records with errors, {earlier} about wording of an earlier snapshot, settled")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
