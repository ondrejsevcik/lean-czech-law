#!/usr/bin/env python3
"""Blind sample for a lawyer: how many findings of the double AI reading are right?

    python3 tools/lawyer_sample.py draw --seed 20261224     review/lawyer/posudek.html (send this) and key.json (do not show)
    python3 tools/lawyer_sample.py score answers.json       results/lawyer.json

The sample mixes published findings with claims the second reader had turned down; the page does not say which is which.
Items come in blocks, each a random sample by itself, so any number of finished blocks gives a valid estimate.
"""
import argparse
import collections
import json
import os
import random
import sys

import lawdb
from precision import load, wilson

sys.path.insert(0, os.path.join(lawdb.ROOT, "web"))
from typo import path_label  # noqa: E402

ROOT = lawdb.ROOT
OUT = os.path.join(ROOT, "review/lawyer")
BLOCKS, FINDINGS, CONTROLS = 5, 30, 6      # per block: 30 published findings and 6 rejected claims
VERDICTS = ("correct", "wrong", "unclear")


def rejected(law):
    """Claims of the first reader that the second one rejected as untrue, not as a duplicate of a program finding."""
    out = []
    for name in sorted(os.listdir(os.path.join(ROOT, "review/first"))):
        other = os.path.join(ROOT, "review/second", name)
        if name.startswith("coverage") or not os.path.exists(other):
            continue
        verdicts = collections.defaultdict(list)
        for v in load(other):
            verdicts[v["act"], v["path"], v["kind"]].append(v)
        for c in load(os.path.join(ROOT, "review/first", name)):
            pile = verdicts[c["act"], c["path"], c["kind"]]
            v = pile.pop(0) if pile else {}
            if v.get("verdict") == "rejected" and not v.get("duplicate_of"):
                act = law.acts[law.by_citation.get(c["act"]) or law.by_citation[c["act"] + " Sb."]]
                row = law.db.execute("select anchor, text from prov where act_id=? and path=?", (law.by_citation[act.citation], c["path"])).fetchone()
                out.append(dict(id=f"no-{act.year}-{act.number}-{len(out)}", act=act.citation, act_title=act.title, label=c["label"], kind=c["kind"],
                                quote=c["quotes"][0]["text"], quotes=c["quotes"], explain_cs=c["explain_cs"], url=law.url(act, row[0] if row else None)))
    return out


def draw(seed):
    law = lawdb.Law()
    findings = sorted((f for f in load(os.path.join(ROOT, "results/faults.jsonl")) if f["basis"] == "reading"), key=lambda f: f["id"])
    controls = rejected(law)
    rng = random.Random(seed)
    some, other = rng.sample(findings, BLOCKS * FINDINGS), rng.sample(controls, BLOCKS * CONTROLS)
    items, key = [], []
    for b in range(BLOCKS):
        block = [("finding", f) for f in some[b * FINDINGS:(b + 1) * FINDINGS]] + [("control", c) for c in other[b * CONTROLS:(b + 1) * CONTROLS]]
        rng.shuffle(block)
        for group, f in block:
            n = len(items) + 1
            places = [(q["act"].replace(" Sb.", "") + " Sb. " + path_label(q["path"]), q["text"]) for q in f.get("quotes") or []] or [(f["act"], f["quote"])]
            items.append(dict(n=n, block=b + 1, act=f["act"], title=f["act_title"], label=f["label"], url=f["url"], explain=f["explain_cs"], places=places[:6]))
            key.append(dict(n=n, block=b + 1, group=group, id=f["id"]))
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "key.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(seed=seed, population=len(findings), controls=len(controls), items=key), fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    with open(os.path.join(ROOT, "tools/lawyer_sample.html"), encoding="utf-8") as fh:
        page = fh.read()
    with open(os.path.join(OUT, "posudek.html"), "w", encoding="utf-8") as fh:
        fh.write(page.replace("/*DATA*/null", json.dumps(dict(seed=seed, blocks=BLOCKS, items=items), ensure_ascii=False).replace("</", "<\\/")))
    print(f"{len(items)} items in {BLOCKS} blocks: {BLOCKS * FINDINGS} of {len(findings)} findings, {BLOCKS * CONTROLS} of {len(controls)} rejected claims")


def score(answers, key):
    """Only blocks answered in full count; a half-done block could be a biased choice."""
    if answers["seed"] != key["seed"]:
        raise SystemExit("the answers belong to another sample")
    given = {a["n"]: a["verdict"] for a in answers["answers"] if a["verdict"] in VERDICTS}
    blocks = collections.defaultdict(list)
    for k in key["items"]:
        blocks[k["block"]].append(k)
    done = [b for b, ks in blocks.items() if all(k["n"] in given for k in ks)]

    def tally(group):
        c = collections.Counter(given[k["n"]] for b in done for k in blocks[b] if k["group"] == group)
        n = sum(c.values())
        return dict(judged=n, **{v: c[v] for v in VERDICTS}, interval=wilson(c["correct"], n))
    return dict(seed=key["seed"], population=key["population"], blocks_done=len(done), judge=answers.get("qualification") or "not stated", findings=tally("finding"),
                rejected_claims=tally("control"), note="unclear counts as wrong in the interval")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["draw", "score"])
    ap.add_argument("answers", nargs="?")
    ap.add_argument("--seed", type=int, default=20261224)
    a = ap.parse_args()
    if a.action == "draw":
        return draw(a.seed)
    if not a.answers:
        ap.error("score needs the file with the answers")
    with open(a.answers, encoding="utf-8") as fh, open(os.path.join(OUT, "key.json"), encoding="utf-8") as kh:
        r = score(json.load(fh), json.load(kh))
    if not r["blocks_done"]:
        sys.exit("no block is finished yet")
    with open(os.path.join(ROOT, "results/lawyer.json"), "w", encoding="utf-8") as fh:
        json.dump(r, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
