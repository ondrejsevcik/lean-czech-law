#!/usr/bin/env python3
"""Merge results/rules/*.json into results/rules.json, the input of the website (shape: web/README.md).

    python3 tools/merge_rules.py            write results/rules.json
    python3 tools/merge_rules.py --check    fail if results/rules.json is out of date

Every finding must carry the verdict of the second reader. `findings` of the merged file holds the confirmed ones only;
doubtful and rejected ones are kept apart in `doubtful` and `rejected`, so they are never counted as findings.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "results", "rules.json")
NATURES = {"drafting_error", "gap", "policy", "open_question"}
MODULE = ("id", "act", "title_cs", "title_en", "summary_cs", "summary_en", "sections", "theorems",
          "assumptions_cs", "assumptions_en")
THEOREM = ("name", "statement_cs", "statement_en", "quote", "path")
FINDING = ("verdict", "nature", "text_cs", "text_en", "verdict_reason")


def module(data, name):
    """One file -> one module, with the findings sorted by verdict. Raises ValueError on incomplete data."""
    def pick(record, keys, what):
        missing = [k for k in keys if not record.get(k)]
        if missing:
            raise ValueError(f"{name}: {what} lacks {', '.join(missing)}")
        return {k: record[k] for k in keys}
    out = pick(data, MODULE, "module")
    out["theorems"] = [pick(t, THEOREM, t.get("name", "a theorem")) | ({"act": t["act"]} if t.get("act") else {})
                       for t in data["theorems"]]
    groups = {"confirmed": [], "doubtful": [], "rejected": []}
    for place in ("findings", "rejected"):
        for f in data.get(place, []):
            f = pick(f, FINDING, f"a finding ({f.get('text_en', '')[:40]})")
            if f["nature"] not in NATURES or f["verdict"] not in groups:
                raise ValueError(f"{name}: unknown nature or verdict: {f['nature']}, {f['verdict']}")
            if (f["verdict"] == "rejected") != (place == "rejected"):
                raise ValueError(f"{name}: {f['verdict']} finding stands in `{place}`")
            groups[f["verdict"]].append(f)
    return out | {"findings": groups["confirmed"], "doubtful": groups["doubtful"], "rejected": groups["rejected"]}


def merge(paths):
    modules = []
    for path in sorted(paths):
        with open(path, encoding="utf-8") as f:
            modules.append(module(json.load(f), os.path.basename(path)))
    ids = [m["id"] for m in modules]
    if len(set(ids)) != len(ids):
        raise ValueError(f"module ids repeat: {ids}")
    return {"modules": modules}


def main():
    try:
        merged = merge(glob.glob(os.path.join(ROOT, "results", "rules", "*.json")))
    except ValueError as e:
        raise SystemExit(str(e))
    text = json.dumps(merged, ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv[1:]:
        with open(OUT, encoding="utf-8") as f:
            if f.read() != text:
                raise SystemExit("results/rules.json is out of date, run tools/merge_rules.py")
    else:
        with open(OUT, "w", encoding="utf-8") as f:
            f.write(text)
    for m in merged["modules"]:
        print(f"{m['id']}: {len(m['theorems'])} theorems, " +
              ", ".join(f"{len(m[k])} {k}" for k in ("findings", "doubtful", "rejected")))


if __name__ == "__main__":
    main()
