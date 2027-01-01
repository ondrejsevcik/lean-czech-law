#!/usr/bin/env python3
"""Measure precision on a seeded random sample, stratified by family x basis x context.

    python3 tools/precision.py draw --round first --seed 11 --size 210    choose faults, print what a judge needs
    python3 tools/precision.py score --round fresh                        verdicts -> results/precision.json
    python3 tools/precision.py readings --seed 5 --size 120 --out DIR     findings of the double reading, for a third, blind judge

Verdicts live in review/precision-sample.jsonl, one line per judged fault: round, seed, id, family, kind, basis,
context, act, path, verdict (correct | wrong | unclear), reason, judge. The judge is an AI model, not a lawyer.
"""
import argparse
import collections
import json
import math
import os
import random
import re

import cite
import esb
import lawdb

ROOT = lawdb.ROOT
FAULTS = os.path.join(ROOT, "results/faults.jsonl")
SAMPLE = os.path.join(ROOT, "review/precision-sample.jsonl")
READINGS = os.path.join(ROOT, "review/precision-readings.jsonl")
WEIGHT = {"operative": 3.0, "annex": 1.5}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def key(f):
    return f["family"], f["basis"], f["context"]


def allocate(sizes, total, least=6):
    """Every stratum gets a few; the rest goes by square root of size, operative text counting triple."""
    n = {k: min(v, least) for k, v in sizes.items()}
    while sum(n.values()) < min(total, sum(sizes.values())):
        k = max((k for k in sizes if n[k] < sizes[k]), key=lambda k: math.sqrt(sizes[k]) * WEIGHT.get(k[2], 1) / (n[k] + 1))
        n[k] += 1
    return n


def draw(round_name, seed, size):
    # readings are judged by their own second reading, not here
    faults = [f for f in load(FAULTS) if f["basis"] != "reading"]
    judged = {(r["round"], r["id"]) for r in load(SAMPLE)} if os.path.exists(SAMPLE) else set()
    earlier = {i for r, i in judged if r != round_name}
    groups = collections.defaultdict(list)
    for f in sorted(faults, key=lambda f: f["id"]):
        groups[key(f)].append(f)
    n = allocate({k: len(v) for k, v in groups.items()}, size)
    rng = random.Random(seed)
    out = []
    for k in sorted(groups):
        out += rng.sample(groups[k], n[k])
    return out, {k: len(v) for k, v in groups.items()}, earlier


def evidence(law, f):
    """The citing words, what the target looks like today and what is known of its past."""
    q, h = f["quote"], f["highlight"] or ""
    i = max(0, q.find(h))
    lines = [f"[{f['id']}] {f['kind']} {f['context']} {f['severity']} | {f['act']} {f['label']} | {f['act_title'][:70]}",
             "   …" + q[max(0, i - 170):i].replace("\n", " / ") + "⟦" + h + "⟧" + q[i + len(h):i + len(h) + 110].replace("\n", " / ")]
    t = law.by_citation.get(f.get("target_act") or "")
    if f["family"] == "reference" and t and f.get("target_path"):
        k = cite.cite_key(f["target_path"])
        units, hist = law.units(t), law.history(t)
        up = k
        while up and up not in units:
            up = up[:-1]
        kids = [x[-1] for x in units.keys if len(x) == len(up) + 1 and x[:len(up)] == up][:28]
        def words(x, n=90):
            p = units.keys.get(x)
            r = law.db.execute("select text from prov where act_id=? and path=?", (t, p[0])).fetchone() if p else None
            return esb.clean(r[0])[:n].replace("\n", " ") if r else None
        lines.append(f"   -> {f['target_act']} {law.acts[t].title[:60]} | {cite.label(k)} old {hist.first.get(k)}..{hist.last.get(k)} | there: {cite.label(up) or '-'} {words(up, 60) if up else ''} has {kids}")
        for x in f.get("now_at", [])[:1]:
            lines.append(f"      now {x}: {words(tuple(x.split('/')))} | under old number: {words(k)}")
    lines.append("   = " + f["explain_cs"][:330])
    return "\n".join(lines)


def wilson(k, n, z=1.96):
    if not n:
        return None
    p, d = k / n, 1 + z * z / n
    c, r = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round(max(0, (c - r) / d), 6), round(min(1, (c + r) / d), 6)]


def score(round_name):
    rows = [r for r in load(SAMPLE) if r["round"] == round_name]
    population = collections.Counter(key(f) for f in load(FAULTS) if f["basis"] != "reading")
    strata = collections.defaultdict(collections.Counter)
    kinds = collections.defaultdict(collections.Counter)
    for r in rows:
        strata[key(r)][r["verdict"]] += 1
        kinds[r["kind"]][r["verdict"]] += 1
    # share of correct findings in the whole published list: strata weighted by size
    total = sum(population[k] for k in strata)
    weighted = sum(population[k] * c["correct"] / sum(c.values()) for k, c in strata.items()) / total if total else None

    def table(groups, names):
        return [dict(zip(names, k if isinstance(k, tuple) else (k,)), sampled=sum(c.values()), correct=c["correct"], unclear=c["unclear"], interval=wilson(c["correct"], sum(c.values())))
                for k, c in sorted(groups.items())]
    out = [dict(r, population=population[r["family"], r["basis"], r["context"]]) for r in table(strata, ("family", "basis", "context"))]
    return dict(rows=out, by_kind=table(kinds, ("kind",)), sampled=len(rows), correct=sum(c["correct"] for c in strata.values()), unclear=sum(c["unclear"] for c in strata.values()),
                weighted=round(weighted, 4) if weighted is not None else None, seed=rows[0]["seed"] if rows else None)


def draw_readings(seed, size, out, parts):
    """A plain random sample of the confirmed reading findings, and apart from it all those of high severity.
    The judge sees the claim, not who confirmed it, why, or how severe it was held to be."""
    faults = sorted((f for f in load(FAULTS) if f["basis"] == "reading"), key=lambda f: f["id"])
    rng = random.Random(seed)
    sample = rng.sample(faults, size)
    ids = {f["id"] for f in sample}
    chosen = sample + [f for f in faults if f["severity"] == "high" and f["id"] not in ids]
    rng.shuffle(chosen)
    show = ("id", "act", "act_title", "label", "path", "kind", "highlight", "quote", "quotes", "target_act", "target_path", "explain_cs", "url")
    os.makedirs(out, exist_ok=True)
    for i in range(parts):
        with open(os.path.join(out, f"judge-{i + 1}.jsonl"), "w", encoding="utf-8") as fh:
            for f in chosen[i::parts]:
                fh.write(json.dumps({k: f.get(k) for k in show}, ensure_ascii=False) + "\n")
    with open(os.path.join(out, "key.json"), "w", encoding="utf-8") as fh:
        json.dump(dict(seed=seed, population=len(faults), sample=sorted(ids), high=sorted(f["id"] for f in faults if f["severity"] == "high")), fh, indent=1)
    print(f"{len(chosen)} findings: {size} drawn from {len(faults)}, the rest are the other high ones")


def score_readings():
    """Third judgement of the double reading, with a control: how many claims the second reader had turned down does the same judge approve?"""
    if not os.path.exists(READINGS):
        return None
    rows = load(READINGS)

    def tally(some):
        c = collections.Counter(r["verdict"] for r in some)
        return dict(sampled=sum(c.values()), agreed=c["correct"], unclear=c["unclear"], disagreed=c["wrong"])
    drawn = [r for r in rows if r["group"] == "sample"]
    control = {k: tally([r for r in rows if r["group"] == "control" and r["second_reading"] == k]) for k in ("confirmed", "doubtful", "rejected")}
    d, x = tally(drawn), control["rejected"]
    seed, size = drawn[0]["seed"], drawn[0]["population"]
    return dict(d, seed=seed, population=size, control=control, judge="AI model (Claude), not a lawyer",
                method_cs=f"Náhodný vzorek {d['sampled']} z {size} nálezů dvojího čtení (semeno {seed}) posoudil třetí jazykový model (AI), nikoli právník, který neviděl předchozí hodnocení. Souhlasil s {d['agreed']}. Není to ale míra přesnosti: "
                          f"při kontrole tentýž postup schválil i {x['agreed']} z {x['sampled']} tvrzení, která druhý čtenář zamítl. Model tedy souhlasí příliš snadno. Skutečnou přesnost nálezů z dvojího čtení neznáme a měl by ji změřit právník.",
                method_en=f"A random sample of {d['sampled']} of the {size} findings of the double reading (seed {seed}) was judged by a third language model (AI), not a lawyer, which did not see the earlier verdicts. It agreed with {d['agreed']}. This is not a "
                          f"measure of precision: in a control, the same procedure also approved {x['agreed']} of {x['sampled']} claims that the second reader had rejected. The model agrees too easily. The true precision of the double reading is unknown "
                          "and should be measured by a lawyer.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=["draw", "score", "readings"])
    ap.add_argument("--round", default="2027")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--size", type=int, default=210)
    ap.add_argument("--out", default="")
    ap.add_argument("--parts", type=int, default=4)
    args = ap.parse_args()
    if args.action == "readings":
        return draw_readings(args.seed, args.size, args.out or ap.error("--out is needed"), args.parts)
    if args.action == "draw":
        law = lawdb.Law()
        chosen, sizes, earlier = draw(args.round, args.seed, args.size)
        for f in chosen:
            print(evidence(law, f) if f["id"] not in earlier else f"[{f['id']}] {f['kind']} {f['context']} {f['severity']} | {f['act']} {f['label']} | (judged before)")
        return
    r = score(args.round)
    tuning = [(x, score(x)) for x in ("first", "second", "fresh") if x != args.round]
    n, k = r["sampled"], r["correct"]
    out = dict(seed=r["seed"], sampled=n, correct=k, unclear=r["unclear"], interval=wilson(k, n), weighted_estimate=r["weighted"],
               judge="AI model (Claude), not a lawyer",
               method_cs=f"Náhodný vzorek {n} nálezů, vrstvený podle druhu, podkladu a místa v předpise (semeno {r['seed']}). Vznikl na datech k 1. lednu 2027, poté co jsme pravidla opravili podle tří předchozích vzorků. Každý nález posoudil jazykový model (AI), nikoli "
                         "právník: přečetl odkazující text, cílový předpis a jeho historii. Nejasné případy počítáme jako chybné. Chyby, které posouzení a pozdější kontrola celého seznamu odhalily, jsme ze seznamu odstranili, číslo ale zůstává "
                         "takové, jaké vyšlo ve vzorku. Nálezy z dvojího čtení ve vzorku nejsou. Přesnost neříká nic o chybách, které program nenašel.",
               method_en=f"A random sample of {n} findings, stratified by family, basis and place in the act (seed {r['seed']}), drawn on the data of 1 January 2027, after the rules had been corrected with the help of three earlier samples. Each finding was judged by a language model "
                         "(AI), not a lawyer, who read the citing text, the target act and its history. Unclear cases count as wrong. Errors found by the judging and by a later check of the whole list were removed from the list, but the figure stays "
                         "as measured in the sample. Findings from the two readings are not in the sample. Precision says nothing about faults the program missed.",
               strata=r["rows"], by_kind=r["by_kind"])
    out["readings"] = score_readings()
    out["tuning_samples"] = [dict(round=x, seed=t["seed"], sampled=t["sampled"], correct=t["correct"], unclear=t["unclear"], interval=wilson(t["correct"], t["sampled"]), by_kind=t["by_kind"],
                                  note="used to improve the rules; not a measure of the published list") for x, t in tuning if t["sampled"]]
    with open(os.path.join(ROOT, "results/precision.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"{args.round}: {k}/{n} correct, {r['unclear']} unclear, 95% {wilson(k, n)}, weighted {r['weighted']}")
    for x in r["rows"] + r["by_kind"]:
        print("  ", x)


if __name__ == "__main__":
    main()
