#!/usr/bin/env python3
"""Compare two corpora built from different snapshots: acts that began, ended or changed, and every changed provision.

    python3 tools/compare_corpora.py OLD.sqlite NEW.sqlite --out DIR

Writes DIR/changes.json (acts and paths) and, for each statute with changed wording, DIR/diff/<number>-<year>.txt for the
readers: old and new clean text of every changed provision with the path, unchanged neighbours left out. Texts are compared
without markup, so a new link number in e-Sbírka is not a change.
"""
import argparse
import collections
import json
import os
import sqlite3

import esb

STATUTE = ("ZAKON", "ZAKONUST")


def acts(db):
    return {c: dict(id=i, title=t, kind=k, role=r, chars=0, version=v) for i, c, t, k, r, v in db.execute(
        "select id, citation, title, kind, role, version_eli from act where coll='sb' and status='in_force' and territory<>'SR'")}


def text(db, act_id):
    return {p: (label, esb.clean(t or "")) for p, label, t in db.execute("select path, label, text from prov where act_id=? order by ord", (act_id,))}


def raw(db, act_id):
    return db.execute("select path, text from prov where act_id=? order by ord", (act_id,)).fetchall()


def compare(old, new):
    a, b = acts(old), acts(new)
    changed = {}
    for c in sorted(a.keys() & b.keys()):
        if a[c]["version"] == b[c]["version"] and raw(old, a[c]["id"]) == raw(new, b[c]["id"]):
            continue                                        # e-Sbírka sometimes corrects a text without a new version
        x, y = text(old, a[c]["id"]), text(new, b[c]["id"])
        d = [p for p in y if p not in x or x[p][1] != y[p][1]]
        gone = [p for p in x if p not in y]
        if d or gone:
            changed[c] = dict(b[c], added=[p for p in d if p not in x], altered=[p for p in d if p in x], removed=gone,
                              new_chars=sum(len(y[p][1]) for p in d), texts=(x, y))
    began = {c: b[c] for c in b.keys() - a.keys()}
    for c, r in began.items():
        r["chars"] = sum(len(t) for _, t in text(new, r["id"]).values())
    return began, {c: a[c] for c in a.keys() - b.keys()}, changed


def show(c, r):
    x, y = r["texts"]
    out = [f"{c}  {r['title']}", f"added {len(r['added'])}, altered {len(r['altered'])}, removed {len(r['removed'])} provisions", ""]
    touched = set(r["added"]) | set(r["altered"])
    for p, (label, t) in y.items():
        if p in r["altered"]:
            out += [f"~ {p}", f"   OLD {x[p][1]}", f"   NEW {t}"]
        elif p in touched and t:
            out += [f"+ {p}", f"   {t}"]
    if r["removed"]:
        out += ["", "REMOVED (old text)"] + [f"- {p}  {x[p][1][:400]}" for p in r["removed"] if x[p][1]]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old"), ap.add_argument("new"), ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ro = lambda p: sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    began, ended, changed = compare(ro(a.old), ro(a.new))
    os.makedirs(os.path.join(a.out, "diff"), exist_ok=True)
    for c, r in changed.items():
        if r["kind"] in STATUTE:
            n, y = c.replace(" Sb.", "").split("/")
            with open(os.path.join(a.out, "diff", f"{n}-{y}.txt"), "w", encoding="utf-8") as fh:
                fh.write(show(c, r))
        r.pop("texts")
    with open(os.path.join(a.out, "changes.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(began=began, ended=ended, changed=changed), fh, ensure_ascii=False, indent=1)
    kinds = lambda d: dict(collections.Counter(("statute" if r["kind"] in STATUTE else "other") + "/" + r["role"] for r in d.values()))
    print("began", len(began), kinds(began), "ended", len(ended), kinds(ended), "changed", len(changed), kinds(changed))
    st = [r for r in changed.values() if r["kind"] in STATUTE]
    print("changed statutes: characters of new wording", sum(r["new_chars"] for r in st), "new statutes:", [(c, r["title"][:60], r["role"], r["chars"]) for c, r in began.items() if r["kind"] in STATUTE])
    print("ended statutes:", [(c, r["title"][:60]) for c, r in ended.items() if r["kind"] in STATUTE])
    print("most changed:", sorted(((r["new_chars"], c) for c, r in changed.items() if r["kind"] in STATUTE), reverse=True)[:25])


if __name__ == "__main__":
    main()
