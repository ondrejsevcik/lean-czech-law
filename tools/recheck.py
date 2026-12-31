#!/usr/bin/env python3
"""Findings of the double reading after a new snapshot: which must be looked at again, and what became of them.

    python3 tools/recheck.py plan OLD_DIR CHANGES_DIR     list findings touched by changed law -> CHANGES_DIR/recheck.jsonl
    python3 tools/recheck.py check                           check review/recheck/*.jsonl

The readings themselves (review/first, review/second) are never rewritten. A decision made for a later snapshot is one line in
review/recheck/<snapshot>.<batch>.jsonl: id, act, snapshot, verdict, fixed_by, reason, and when the wording or the place moved
also path, label, quotes, severity, explain_cs, explain_en (docs/reading-protocol.md, "Recheck after a new snapshot").
"""
import collections
import glob
import hashlib
import json
import os
import re
import sqlite3
import sys

import esb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERDICTS = {"stands", "fixed", "obsolete", "rejected", "doubtful"}
OVERRIDE = ("path", "label", "quotes", "severity", "explain_cs", "explain_en")


def squash(s):
    return re.sub(r"\s+", " ", re.sub(r"\s*\[pozn\. [^\]]*\]", "", s or "")).strip()


def own_quote(c):
    quotes = c.get("quotes") or []
    return next((q["text"] for q in quotes if q.get("path") == c["path"] and q.get("act", c["act"]) == c["act"]), quotes[0]["text"] if quotes else None)


def reading_id(c):
    """The id of a reading finding depends only on the first reading, so it survives a new snapshot."""
    cit = c["act"] if "Sb." in c["act"] else c["act"] + " Sb."
    number, year = cit.split(" ")[0].split("/")
    ident = "|".join((cit, c["path"], c["kind"], squash(own_quote(c))[:80]))
    return f"rea-{year}-{number}-{hashlib.sha256(ident.encode()).hexdigest()[:7]}"


def load(folder=None):
    """Latest decision per finding."""
    out = {}
    for name in sorted(glob.glob(os.path.join(folder or os.path.join(ROOT, "review/recheck"), "*.jsonl"))):
        with open(name, encoding="utf-8") as fh:
            for r in map(json.loads, filter(str.strip, fh)):
                if r["id"] not in out or out[r["id"]]["snapshot"] <= r["snapshot"]:
                    out[r["id"]] = r
    return out


def section(path):
    """The path of the section (par, cl) or annex a provision belongs to."""
    parts = path.split("/")
    for i, p in enumerate(parts):
        if re.match(r"(par|cl|pril)_", p):
            return "/".join(parts[:i + 1])
    return path


def number(path):
    m = re.search(r"(?:^|/)(?:par|cl)_(\w+)", path)
    return m[1] if m else None


def plan(old, folder):
    with open(os.path.join(folder, "changes.json"), encoding="utf-8") as fh:
        ch = json.load(fh)
    touched = {c: dict(paths=set(r["added"]) | set(r["altered"]) | set(r["removed"])) for c, r in ch["changed"].items()}
    for r in touched.values():
        r["sections"] = {section(p) for p in r["paths"]}
        r["numbers"] = {number(p) for p in r["paths"]} - {None}
    rows = []
    for name in ("faults.jsonl", "doubtful.jsonl"):
        with open(os.path.join(old, "results", name), encoding="utf-8") as fh:
            rows += [dict(json.loads(x), was=name[:-6]) for x in fh if x.strip()]
    out = []
    for f in rows:
        if not f["id"].startswith("rea-"):
            continue
        quotes = [(q.get("act", f["act"]), q["path"]) for q in f["quotes"]] + [(f["act"], f["path"])]
        cit = lambda a: a if "Sb." in a else a + " Sb."  # noqa: E731
        why = None
        if any(cit(a) in ch["ended"] for a, _ in quotes):
            why = "act ended"
        elif any(p in touched.get(cit(a), {}).get("paths", ()) for a, p in quotes):
            why = "quoted text changed"
        elif any(section(p) in touched.get(cit(a), {}).get("sections", ()) for a, p in quotes):
            why = "same section changed"
        elif cit(f["act"]) in touched and touched[cit(f["act"])]["numbers"] & set(re.findall(r"§+\s*(\d+[a-z]*)", " ".join((f["explain_cs"], f.get("second_reading") or "")))):
            why = "named section changed"
        else:
            named = {c + " Sb." for c in re.findall(r"\d+/\d{4}", " ".join((f["explain_cs"], f.get("second_reading") or "")))}
            if named & (ch["ended"].keys() | ch["began"].keys()):
                why = "names an act that began or ended"
        if why:
            out.append(dict(id=f["id"], why=why, was=f["was"], act=f["act"], path=f["path"], label=f["label"], kind=f["kind"], severity=f["severity"], explain_cs=f["explain_cs"], explain_en=f["explain_en"],
                            quotes=f["quotes"], second_reading=f.get("second_reading"), evidence_checked="evidence" in f))
    with open(os.path.join(folder, "recheck.jsonl"), "w", encoding="utf-8") as fh:
        fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
    print(len(out), collections.Counter(r["why"] for r in out), collections.Counter(r["severity"] for r in out))
    return out


def check():
    db = sqlite3.connect(f"file:{os.path.join(esb.WORK, 'corpus.sqlite')}?mode=ro", uri=True)
    from check_review import provision
    bad = n = 0
    for name in sorted(glob.glob(os.path.join(ROOT, "review/recheck/*.jsonl"))):
        with open(name, encoding="utf-8") as fh:
            for i, line in enumerate(filter(str.strip, fh), 1):
                n += 1
                r = json.loads(line)
                errors = [f"missing {k}" for k in ("id", "act", "snapshot", "verdict", "reason") if not r.get(k)]
                if r.get("verdict") not in VERDICTS:
                    errors.append(f"unknown verdict {r.get('verdict')}")
                if r.get("verdict") == "fixed" and not r.get("fixed_by"):
                    errors.append("fixed, but fixed_by is empty")
                if "path" in r and provision(db, r["act"], r["path"]) is None:
                    errors.append(f"no provision {r['path']}")
                for q in r.get("quotes") or []:
                    text = provision(db, q["act"], q["path"])
                    if text is None or not q["text"] or q["text"] not in text:
                        errors.append(f"quote is not in {q['act']} {q['path']}: {q['text'][:60]!r}")
                for e in errors:
                    print(f"{os.path.basename(name)}:{i}: {e}")
                bad += bool(errors)
    print(f"{n} rechecks, {bad} with errors")
    return bad


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "plan":
        plan(sys.argv[2], sys.argv[3])
    elif sys.argv[1:] == ["check"]:
        sys.exit(1 if check() else 0)
    else:
        sys.exit(__doc__)
