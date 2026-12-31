#!/usr/bin/env python3
"""Check review/high/*.jsonl (docs/reading-protocol.md, evidence check) against the corpus and the list of findings.
Records of findings that a later snapshot fixed or made obsolete (review/recheck) are history and only counted.

    python3 tools/check_high.py             all files
    python3 tools/check_high.py --missing   also list high findings that have no evidence check yet
"""
import glob
import json
import os
import sqlite3
import sys

import esb
import recheck
from check_review import provision

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED = {"verdict": {"stands", "doubtful", "withdrawn"}, "grade": {"document", "text", "interpretation"}, "severity": {"high", "medium", "low"},
           "case_law": {"settles", "touches", "none_found"}}
TYPES = {"amendment", "earlier_text", "current_text", "future_text", "report", "eu_law", "case_law", "commentary", "authority"}
NEEDED = ("id", "act", "evidence", "searched", "against", "fix", "explain_cs", "explain_en", "effect_cs", "effect_en", *ALLOWED)


def problems(rec, find):
    """`find(act, path)` returns the clean text of a provision or None."""
    out = [f"missing field {k}" for k in NEEDED if k not in rec]
    if out:
        return out
    out += [f"{k}: {rec[k]!r}" for k, v in ALLOWED.items() if rec[k] not in v]
    out += [f"empty {k}" for k in ("explain_cs", "explain_en", "effect_cs", "effect_en", "against", "searched") if not rec[k]]
    if rec["verdict"] == "stands" and not rec["evidence"]:
        out.append("stands without evidence")
    if rec["grade"] == "document" and not any(e.get("type") != "current_text" for e in rec["evidence"]):
        out.append("grade document, but the only evidence is the provision itself")
    for e in rec["evidence"]:
        if e.get("type") not in TYPES:
            out.append(f"unknown evidence type {e.get('type')!r}")
        if not all(e.get(k) for k in ("quote", "shows_cs", "shows_en")):
            out.append("evidence without quote or shows_cs/shows_en")
        elif e.get("path"):
            text = find(e.get("act"), e["path"])
            if text is None:
                out.append(f"evidence: no provision {e.get('act')} {e['path']}")
            elif e["quote"] not in text:
                out.append(f"evidence quote is not in {e['act']} {e['path']}: {e['quote'][:80]!r}")
        elif e.get("type") in ("amendment", "current_text") and not e.get("source") or not str(e.get("source", "")).startswith("https://"):
            out.append("evidence needs act and path, or an https source")
    if rec["fix"] is not None and not {"act", "from", "note"} <= set(rec["fix"]):
        out.append("fix needs act, from and note")
    return out


def main(argv):
    db = sqlite3.connect(f"file:{os.path.join(esb.WORK, 'corpus.sqlite')}?mode=ro", uri=True)
    with open(os.path.join(ROOT, "results/faults.jsonl"), encoding="utf-8") as fh:
        known = {f["id"]: f for f in map(json.loads, fh)}
    seen, bad, past = {}, 0, 0
    settled = {i for i, r in recheck.load().items() if r["verdict"] in ("fixed", "obsolete")}
    for name in sorted(glob.glob(os.path.join(ROOT, "review/high/*.jsonl"))):
        with open(name, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                try:
                    rec = json.loads(line)
                    errors = [] if rec["id"] in settled else problems(rec, lambda a, p: provision(db, a, p))
                    past += rec["id"] in settled
                except (ValueError, TypeError, KeyError, AttributeError) as e:
                    rec, errors = {}, [f"malformed: {e!r}"]
                if rec.get("id") in seen:
                    errors.append(f"second record for {rec['id']}")
                seen[rec.get("id")] = rec
                if rec.get("id") not in known and rec.get("id") not in settled and rec.get("verdict") == "stands":
                    errors.append(f"{rec.get('id')} is not among the findings")
                for e in errors:
                    print(f"{os.path.basename(name)}:{n}: {e}")
                bad += bool(errors)
    print(f"{len(seen)} records, {bad} with errors, {past} fixed or obsolete since")
    left = sorted(i for i, f in known.items() if f["severity"] == "high" and i not in seen and i not in settled)
    if left:
        print(f"{len(left)} high findings without an evidence check")
        if "--missing" in argv:
            print("\n".join(left))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
