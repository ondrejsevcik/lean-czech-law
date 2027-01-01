#!/usr/bin/env python3
"""Find faults in all acts of the Collection of Laws in force and write results/faults.jsonl.

    python3 tools/find_faults.py                    scan, merge readings, write results, load text references
    python3 tools/find_faults.py --act 262/2006     scan one act and print its faults (nothing is written)
    python3 tools/find_faults.py --apply-lean-map   after gen_lean.py: take over theorem names, drop refuted claims

Text references (ref.origin='text') are replaced on every run. The rules are described in docs/methodology.en.md.
"""
import argparse
import collections
import hashlib
import json
import multiprocessing
import os
import re
import sqlite3
import sys
import time

import cite
import esb
import explain
import fault_scan
import lawdb
import old_texts
import recheck

ROOT = lawdb.ROOT
OUT = os.path.join(ROOT, "results")
LAW = None
CHECK = {"missing_target": "missing_provision", "repealed_target": "missing_provision", "moved_target": "missing_provision", "future_target": "missing_provision",
         "repealed_act": "repealed_act", "future_act": "future_act", "missing_act": "missing_act", "duplicate": "duplicate", "numbering_gap": "numbering_gap"}
GONE = ("repealed_target", "moved_target", "incomplete_citation")
PENALTY = re.compile(r"přestup|pokut|Kč, jde-li|trestn|sankc|odejm|propadn", re.I)
HEADING = re.compile(r"^\W*[Kk]e?\s+(?:§|čl)")


def work(act_id):
    global READY
    if not globals().get("READY"):
        LAW.reopen()
        READY = True
    try:
        return fault_scan.scan(LAW, act_id)
    except Exception as e:
        raise RuntimeError(f"{LAW.acts[act_id].citation}: {type(e).__name__}: {e}") from e


def severity(f):
    kind, context = f["kind"], f["context"]
    if context in ("footnote", "historical", "transitional", "amending") or kind in ("incomplete_citation", "numbering_gap", "doubled_word", "impossible_date", "abolished_state", "reversed_range"):
        return "low"
    if kind == "duplicate":
        return "low" if f.get("lists") else "medium"
    if HEADING.match(f["quote"]) or context == "annex":
        return "low"
    if f["family"] == "reference" and kind in ("missing_target", "repealed_target", "moved_target", "future_target") and PENALTY.search(f["quote"]):
        return "high"
    return "medium"


def window(text, at, length, limit=1500):
    """A verbatim piece of a very long text around the fault."""
    if len(text) <= limit * 2:
        return text
    a, b = max(0, at - limit // 2), min(len(text), at + length + limit // 2)
    while a > 0 and not text[a - 1].isspace():
        a -= 1
    while b < len(text) and not text[b].isspace():
        b += 1
    return text[a:b].strip()


def finish(law, f):
    """Turn a candidate of the scanner into a published record."""
    acts, a = law.acts, law.acts[f["act_id"]]
    if f["family"] == "numbering":
        f["quote"] = esb.clean(f["text"]) or f["label"]
        if f["kind"] == "duplicate":
            f["other_text"] = esb.clean(f["other_text"]) or f["label"]
            f["lists"] = not f["between"]
            same = f["quote"] == f["other_text"] and f["unit"] in ("par", "cl")
            if same:                                         # headings only: show what stands below
                f["quote"], f["other_text"] = below(law, a.id, f["path"]) or f["quote"], below(law, a.id, f["other"]) or f["other_text"]
                f["whole"] = True
        else:
            up = re.sub(r"\s*\S+$", "", f["label"]) if f["unit"] == "odst" else None
            key = cite.cite_key(f["target_path"])
            f["missing_label"], f["after_label"] = cite.label(key), cite.label(cite.cite_key(f["after"]))
        m = re.match(r"[\s(§]*[\w.]+[.)]?", f["quote"])
        f["highlight"], f["hl"] = (m[0].strip(), f["quote"].find(m[0].strip())) if m and not f.get("whole") else ("", 0)
    cs, en = explain.explain(f, acts)
    quote = window(f["quote"], f.get("hl") or 0, len(f["highlight"] or ""))
    tgt = acts.get(f.get("target_act"))
    by = acts.get(f.get("broken_by"))
    path = "" if f["path"].startswith("prefix") else f["path"]

    def ident(kind, place):
        words = "|".join(str(x) for x in (a.citation, f["path"], kind, tgt.citation if tgt else f.get("target_cit"), place, f.get("context")))
        return f"{f['family'][:3]}-{a.year}-{a.number}-{hashlib.sha256(words.encode()).hexdigest()[:7]}"
    out = dict(id=ident(f["kind"], f.get("target_path") or f.get("name") or f.get("word")), family=f["family"], kind=f["kind"],
               basis="proved" if f["proved"] else "mechanical", status="open", act=a.citation, act_title=a.title, path=f["path"], label=f["label"], quote=quote,
               highlight=f["highlight"] if f["highlight"] and f["highlight"] in quote else None, target_act=tgt.citation if tgt and f["family"] == "reference" else f.get("target_cit"),
               target_path=f.get("target_path") if f["family"] == "reference" else None, broken_by=by.citation if by else None, broken_on=f.get("broken_on") if by else None,
               context=f["context"], severity=severity(f), explain_cs=cs, explain_en=en, lean=None, url=law.url(a, f["anchor"]))
    if f.get("keys") and len(f["keys"]) > 1:
        out["more_targets"] = ["/".join(k) for k in f["keys"][1:]]
    if f.get("news") and any(f["news"]):
        out["now_at"] = ["/".join(k) for k in f["news"] if k]
    if f.get("occurrences", 1) > 1:
        out["occurrences"] = f["occurrences"]
    if f.get("gone_on"):
        out["gone_on"] = f["gone_on"]
    if f.get("meant"):
        out["meant_act"] = acts[f["meant"]].citation
    if f.get("origin") == "text":
        out["read_from"] = "text"
    if f["kind"] in GONE:                    # the ids the same citation has when it is judged differently; not published
        out["other_ids"] = [ident(kind, "/".join(key)) for key in f["keys"] for kind in GONE]
    if f.get("lost_link"):
        out["lost_link"] = True              # only for told_by_reading; not published
    if f["proved"]:
        proof = {"check": "repealed_provision" if f.get("placeholder") else CHECK[f["kind"]]}
        if f["kind"] == "duplicate":
            proof["other"] = f["other"]
        if f["kind"] == "numbering_gap":
            proof.update(missing=f["missing"], before=f["before"], after=f["after"])
        out["proof"] = proof
    return out


def below(law, act_id, path):
    """First real text under a unit that itself is only a heading."""
    for text, p, ftype in law.db.execute("select text, path, ftype from prov where act_id=? and text is not null order by ord", (act_id,)):
        if p.startswith(path + "/") and not (ftype or "").startswith("Nadpis"):
            return esb.clean(text)
    return None


# ---------------------------------------------------------------- text references

def load_text_refs(law, results):
    db = sqlite3.connect(lawdb.DB, timeout=120)
    ids = {}
    rows = []
    start = db.execute("select coalesce(max(id), 0) from ref where origin='official'").fetchone()[0]
    for r in results:
        for src, src_act, tgt, path, text in r["refs"]:
            if path:
                if (tgt, path) not in ids:
                    ids[tgt, path] = law.db.execute("select id from prov where act_id=? and path=?", (tgt, path)).fetchone()[0]
                prov = ids[tgt, path]
            else:
                prov = None
            rows.append((src, src_act, tgt, path, prov, "TEXT", text, int(src_act != tgt), 1, "text", law.acts[tgt].version_eli, "path" if prov else None))
    rows = sorted(set(rows), key=lambda r: (r[0], r[2], r[3], r[6]))
    with db:
        db.execute("delete from ref where origin='text'")
        db.executemany("insert into ref(id, src_prov, src_act, tgt_act, tgt_path, tgt_prov, rtype, citation, is_external, is_static, origin, tgt_eli, how) "
                       "values (?,?,?,?,?,?,?,?,?,?,?,?,?)", [(start + i, *r) for i, r in enumerate(rows, 1)])
    db.close()
    return len(rows)


# ---------------------------------------------------------------- readings

def readings(law):
    """Confirmed findings of the two readings (docs/reading-protocol.md) and the doubtful ones."""
    first_dir, second_dir = os.path.join(ROOT, "review/first"), os.path.join(ROOT, "review/second")
    good, doubtful, stats, decided = [], [], collections.Counter(), recheck.load()

    def lines(path):
        with open(path, encoding="utf-8") as fh:
            for n, line in enumerate(fh, 1):
                if line.strip():
                    try:
                        yield json.loads(line)
                    except ValueError:
                        stats["unreadable lines"] += 1
                        print(f"warning: {path}:{n} is not JSON", file=sys.stderr)
    for name in sorted(os.listdir(first_dir)) if os.path.isdir(first_dir) else []:
        if not name.endswith(".jsonl") or name.startswith("coverage"):
            continue
        candidates = list(lines(os.path.join(first_dir, name)))
        stats["candidates"] += len(candidates)
        other = os.path.join(second_dir, name)
        verdicts = list(lines(other)) if os.path.exists(other) else []
        left = collections.defaultdict(list)
        for v in verdicts:
            left[v.get("act"), v.get("path"), v.get("kind")].append(v)
        for c in candidates:
            pile = left[c.get("act"), c.get("path"), c.get("kind")]
            if not pile:
                stats["waiting for the second reading"] += 1
                continue
            v = pile.pop(0)
            stats[v.get("verdict", "no verdict")] += 1
            if v.get("verdict") not in ("confirmed", "doubtful"):
                continue
            if v.get("duplicate_of"):  # the program had already found it
                stats["already found by program"] += 1
                continue
            again, ident = decided.get(recheck.reading_id(c)), recheck.reading_id(c)
            if again:                  # decided anew for a later snapshot (review/recheck)
                stats[f"recheck: {again['verdict']}"] += 1
                if again["verdict"] not in ("stands", "doubtful"):
                    continue
                if any(k in again for k in ("path", "quotes")):
                    c = {k: x for k, x in c.items() if k != "label" or "path" not in again}
                c = dict(c, **{k: again[k] for k in recheck.OVERRIDE if again.get(k)})
                v = dict(v, verdict="confirmed" if again["verdict"] == "stands" else "doubtful",
                         **{f"corrected_{k}": again[k] for k in ("severity", "explain_cs", "explain_en") if again.get(k)}, **({"reason": again["reason"]} if again["verdict"] == "doubtful" else {}))
            if law.by_citation.get(cit(c["act"])) is None or law.acts[law.by_citation[cit(c["act"])]].status != "in_force":
                stats["act no longer in force"] += 1
                continue
            rec = reading_record(law, c, v, ident)
            if rec is None:
                stats["quote not found in the act"] += 1
                continue
            (good if v["verdict"] == "confirmed" else doubtful).append(rec)
    return good, doubtful, stats


def cit(act):
    return act if "Sb." in act else act + " Sb."


FAMILY = {"wrong_reference": "reference", "wording": "wording", "outdated": "outdated"}
NORMAL = {"high", "medium", "low"}


def public_note(note):
    """The second reader's reason without the sentences that only speak about files of this repository."""
    parts = re.split(r"(?<=[.!?)])\s+(?=[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ§„])", note or "")
    kept = [p for p in parts if not re.search(r"faults\.jsonl|results/|review/|tools/|DUPLICITA|\b(?:ref|rea)-\d{4}-", p)]
    return " ".join(kept) or None


def reading_record(law, c, v, ident):
    act_id = law.by_citation.get(c["act"]) or law.by_citation.get(c["act"] + " Sb.")
    if act_id is None:
        return None
    a = law.acts[act_id]
    row = law.db.execute("select text, anchor, section, label, parent_id from prov where act_id=? and path=?", (act_id, c["path"])).fetchone()
    if row is None:
        return None
    anchor, up = row[1], row[4]
    while not anchor and up:                            # a place without its own anchor opens at the nearest one above
        anchor, up = law.db.execute("select anchor, parent_id from prov where id=?", (up,)).fetchone()
    squash, quotes, own = recheck.squash, c.get("quotes") or [], recheck.own_quote(c)
    full = esb.clean(row[0])
    if not own or squash(own) not in squash(full) and not any(squash(q["text"]) for q in quotes):
        return None
    quote = full if len(full) <= 3000 and squash(own) in squash(full) else own
    sev = v.get("corrected_severity") or c.get("severity")
    second = next((q for q in quotes if q.get("path") != c["path"]), None)
    kind = v.get("corrected_kind") or c["kind"]
    unsearched = False in (c.get("case_law_checked"), v.get("case_law_checked"))
    return dict(id=ident, family=FAMILY.get(kind, "logic"), kind=kind, basis="reading", status="open",
                act=a.citation, act_title=a.title, path=c["path"], label=c.get("label") or row[3], quote=quote, highlight=own if own in quote and own != quote else None,
                target_act=(second or {}).get("act"), target_path=(second or {}).get("path"), broken_by=None, broken_on=None,
                context={"prilohy": "annex", "ppc": "footnote", "novela": "amending"}.get(row[2], "operative"), severity=sev if sev in NORMAL else "medium",
                explain_cs=v.get("corrected_explain_cs") or c["explain_cs"], explain_en=v.get("corrected_explain_en") or c["explain_en"], lean=None, url=law.url(a, anchor),
                quotes=quotes, second_reading=public_note(v.get("reason")), case_law_checked=False if unsearched else None)


def told_by_reading(law, f, good):
    """Does a confirmed reading of the same place already name the unit that is gone?"""
    key, units = cite.cite_key(f["target_path"]), law.units(law.by_citation[f["target_act"]])
    gone = next((s for n, s in enumerate(key, 1) if key[:n] not in units), key[-1]).partition("_")
    rx = re.compile(rf"(?<!\w){gone[2]}\)" if gone[0] == "pism" else rf"(?<!\w){gone[2]}(?!\w)")
    return any(g["act"] == f["act"] and (g["path"] + "/").startswith(f["path"] + "/") | (f["path"] + "/").startswith(g["path"] + "/") and rx.search(g["explain_cs"]) for g in good)


# ---------------------------------------------------------------- evidence check of the high findings

def apply_evidence(faults, doubtful, folder=None):
    """Take over review/high/*.jsonl: final severity, explanation, effect and documents; move doubtful ones, drop withdrawn ones."""
    folder = folder or os.path.join(ROOT, "review/high")
    checks = {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if name.endswith(".jsonl"):
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                checks.update((r["id"], r) for r in map(json.loads, filter(str.strip, fh)))
    keep, moved, stats = [], [], collections.Counter()
    have = {f["id"] for f in faults}
    for f in faults:                         # a citation checked before keeps its id and its evidence when the program now says "renumbered", not "gone"
        old = next((i for i in f.pop("other_ids", ()) if i in checks and i not in have), None)
        if old and f["id"] not in checks:
            have.add(old)
            f["id"] = old
    for f in faults:
        c = checks.pop(f["id"], None)
        if c is None:
            keep.append(f)
            continue
        stats[c["verdict"]] += 1
        if c["verdict"] == "withdrawn":
            continue
        f.update(severity=c["severity"], explain_cs=c["explain_cs"], explain_en=c["explain_en"], effect_cs=c["effect_cs"], effect_en=c["effect_en"], grade=c["grade"],
                 evidence=c["evidence"], against=c["against"], fix=c["fix"], case_law=c["case_law"], case_law_checked=True)
        if c["verdict"] == "doubtful":
            f.update(basis="mechanical" if f["basis"] == "proved" else f["basis"], second_reading=c["against"], quotes=f.get("quotes") or [])
            moved.append(f)
        else:
            keep.append(f)
    if checks:
        stats["finding is gone"] = len(checks)
    return keep, doubtful + moved, stats


# ---------------------------------------------------------------- output

def write_jsonl(path, rows):
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def apply_lean_map(law):
    path = os.path.join(OUT, "faults.jsonl")
    faults = [json.loads(x) for x in open(path, encoding="utf-8")]
    mapping = json.load(open(os.path.join(OUT, "lean_map.json"), encoding="utf-8"))
    out, dropped = [], []
    for f in faults:
        if f["basis"] == "proved":
            if f["id"] in mapping["theorems"]:
                f["lean"] = mapping["theorems"][f["id"]]
            else:
                why = mapping["not_proved"].get(f["id"], "not in lean_map.json; run tools/gen_lean.py")
                if re.search(r"can be cited|in the catalogue|exists|same provision|not a 'zrušen'", why) and f["kind"] not in ("moved_target",):
                    dropped.append(dict(id=f["id"], act=f["act"], path=f["path"], kind=f["kind"], why=why))
                    continue
                f["basis"], f["lean"] = "mechanical", None
        out.append(f)
    write_jsonl(path, out)
    write_jsonl(os.path.join(OUT, "refuted-by-lean.jsonl"), dropped)
    print(f"{sum(f['basis'] == 'proved' for f in out)} proved, {len(dropped)} dropped because Lean refuted them")
    for d in dropped[:15]:
        print("  ", d)


def main():
    global LAW
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--act")
    ap.add_argument("--jobs", type=int, default=7)
    ap.add_argument("--no-refs", action="store_true", help="do not touch the ref table")
    ap.add_argument("--apply-lean-map", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    LAW = law = lawdb.Law()
    if not args.apply_lean_map and law.old is None:
        old_texts.build(law.db, workers=args.jobs)
        law.old = old_texts.OldTexts()
    if args.apply_lean_map:
        return apply_lean_map(law)
    if args.act:
        act_id = law.by_citation[args.act if args.act.endswith("Sb.") else args.act + " Sb."]
        r = fault_scan.scan(law, act_id)
        for f in r["faults"]:
            f["act_id"] = act_id
            f = finish(law, f)
            print(f["id"], f["kind"], f["context"], f["label"], "|", f["highlight"], "\n   ", f["explain_cs"], "\n   ", f["explain_en"])
        return print(dict(r["count"]))
    ids = sorted(i for i, a in law.acts.items() if a.status == "in_force" and a.coll == "sb" and a.territory != "SR")
    law.db.close()
    with multiprocessing.get_context("fork").Pool(args.jobs) as pool:
        results = pool.map(work, ids, chunksize=20)
    law.reopen()
    count = collections.Counter()
    faults, seen = [], {}
    for r in results:
        count.update(r["count"])
        for f in r["faults"]:
            f["act_id"] = r["act"]
            rec = finish(law, f)
            if rec["id"] in seen:
                continue
            seen[rec["id"]] = 1
            faults.append(rec)
    good, doubtful, reading_stats = readings(law)
    # a target that e-Sbirka no longer links is often found by a reading too, and that says more
    faults = [f for f in faults if not (f.pop("lost_link", False) and told_by_reading(law, f, good))]
    # a reading that found what a program already reports adds nothing
    faults += [r for r in good if r["id"] not in seen]
    faults, doubtful, evidence_stats = apply_evidence(faults, doubtful)
    write_jsonl(os.path.join(OUT, "faults.jsonl"), faults)
    write_jsonl(os.path.join(OUT, "doubtful.jsonl"), doubtful)
    n = 0 if args.no_refs else load_text_refs(law, results)
    stats = dict(snapshot_date=law.snapshot, acts_scanned=len(ids), acts_historical=dict(collections.Counter(r["past"] for r in results if r["past"] and r["past"] != "other")),
                 text_references_loaded=n, readings=dict(reading_stats), evidence_check=dict(evidence_stats), counters=dict(sorted(count.items())))
    with open(os.path.join(OUT, "scan-stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"{len(faults)} faults, {n} text references, {time.time() - t0:.0f} s")
    for k, v in collections.Counter((f["family"], f["kind"], f["context"]) for f in faults).most_common():
        print(f"{v:6} {' / '.join(k)}")


if __name__ == "__main__":
    main()
