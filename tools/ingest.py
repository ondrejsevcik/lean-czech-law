#!/usr/bin/env python3
"""Build data/work/corpus.sqlite from the e-Sbirka dumps. Schema: docs/DESIGN.md.

    python3 tools/ingest.py [--snapshot 2027-01-01] [--workers 7] [--only 262/2006,89/2012] [--out PATH]

--only restricts provisions, references and old provisions to a few acts (the act catalogue stays full).
"""
import argparse
import collections
import gc
import hashlib
import json
import mmap
import multiprocessing
import multiprocessing.pool
import os
import re
import resource
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esb  # noqa: E402

DEFAULT_SNAPSHOT = "2027-01-01"
IRI = "esel-esb:"
SECTIONS = {"poznamkypodcarou": "ppc", "priloha": "prilohy"}
KNOWN_SECTIONS = {"prefix", "norma", "novela", "prilohy", "zaver", "postfix"}
# Units that only group others: a citation such as "§ 5 odst. 1" does not name them.
GROUPS = {"cast", "hlava", "dil", "oddil", "pododdil"}
STRUCTURAL = {"par", "odst", "pism", "bod", "cl", "priloha", "cast", "hlava", "dil", "oddil", "pododdil",
              "pol", "ppc"}

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE act(id INTEGER PRIMARY KEY, eli TEXT, citation TEXT, year INT, number TEXT, title TEXT,
    kind TEXT, subtype TEXT, territory TEXT, valid_from TEXT, valid_to TEXT, status TEXT, role TEXT,
    version_eli TEXT, doc_id INT,
    coll TEXT, class TEXT, title_cit TEXT, title_short TEXT, repealed_on TEXT, never_effective INT,
    version_from TEXT, version_to TEXT, gap TEXT, nature TEXT);
CREATE TABLE version(doc_id INTEGER PRIMARY KEY, act_id INT, eli TEXT, valid_from TEXT, valid_to TEXT,
    state TEXT);
CREATE TABLE prov(id INTEGER PRIMARY KEY, act_id INT, parent_id INT, ord INT, path TEXT, anchor TEXT,
    kind TEXT, label TEXT, text TEXT, frag_id INT, ftype TEXT, section TEXT, num TEXT, eff_from TEXT);
CREATE TABLE ref(id INTEGER PRIMARY KEY, src_prov INT, src_act INT, tgt_act INT, tgt_path TEXT, tgt_prov INT,
    rtype TEXT, citation TEXT, is_external INT, is_static INT, origin TEXT,
    odkaz_id INT, tgt_eli TEXT, how TEXT, needs_review INT, url TEXT);
CREATE TABLE amend(id INTEGER PRIMARY KEY, effective_from TEXT, instr TEXT, novel_act INT, novel_path TEXT,
    src_path TEXT, tgt_act INT, tgt_path TEXT, vazba_id INT);
CREATE TABLE old_prov(act_id INT, path TEXT, first_seen TEXT, last_seen TEXT, anchor TEXT);
CREATE TABLE future_prov(act_id INT, path TEXT, first_seen TEXT, anchor TEXT);
"""
INDEXES = """
CREATE UNIQUE INDEX act_eli ON act(eli);
CREATE INDEX act_citation ON act(citation);
CREATE INDEX act_status ON act(status, role);
CREATE INDEX version_act ON version(act_id);
CREATE UNIQUE INDEX prov_path ON prov(act_id, path);
CREATE INDEX prov_ord ON prov(act_id, ord);
CREATE INDEX prov_anchor ON prov(act_id, anchor);
CREATE INDEX prov_parent ON prov(parent_id);
CREATE INDEX ref_src ON ref(src_act, src_prov);
CREATE INDEX ref_src_prov ON ref(src_prov);
CREATE INDEX ref_tgt ON ref(tgt_act, tgt_prov);
CREATE INDEX ref_odkaz ON ref(odkaz_id);
CREATE INDEX amend_tgt ON amend(tgt_act, tgt_path);
CREATE INDEX amend_src ON amend(tgt_act, src_path);
CREATE INDEX amend_novel ON amend(novel_act);
CREATE INDEX old_path ON old_prov(act_id, path);
CREATE INDEX old_anchor ON old_prov(act_id, anchor);
CREATE INDEX future_path ON future_prov(act_id, path);
CREATE INDEX future_anchor ON future_prov(act_id, anchor);
"""


# ---------------------------------------------------------------- paths

def split_iri(iri):
    """'esel-esb:eli/cz/sb/2006/262/2026-01-01/dokument/norma/par_1' -> (act eli, version date, path)."""
    if iri.startswith(IRI):
        iri = iri[len(IRI):]
    head, _, path = iri.lstrip("/").partition("/dokument")
    act, _, version = head.rpartition("/")
    return act, version, path.lstrip("/")


def kind_of(segment):
    """'par_52a:2' -> 'par', 'prilohy:2' -> 'prilohy'; '' for the malformed segments such as '1a)'."""
    name = segment.partition(":")[0]
    head, sep, _ = name.partition("_")
    return head if sep or (head.isalpha() and len(head) > 3) else ""


def section_of(path):
    first = kind_of(path.partition("/")[0])
    return first if first in KNOWN_SECTIONS else SECTIONS.get(first, "other")


def anchor_of(path):
    """Citation anchor as e-Sbirka builds it: 'norma/cast_1/par_5/odst_1' -> 'par_5-odst_1'.

    None for containers and unnumbered fragments. Not unique when numbering restarts inside an act.
    """
    segs = path.split("/")
    first = kind_of(segs[0])
    if first in KNOWN_SECTIONS or first == "poznamkypodcarou":
        segs = segs[1:]
    if not segs or kind_of(segs[-1]) == "frag":
        return None
    fine = [s for s in segs if kind_of(s) not in GROUPS]
    out = ["pril" + s[7:] if s.startswith("priloha_") else s for s in (fine or segs)]
    if first == "prilohy" and not segs[0].startswith("priloha_"):
        out.insert(0, "prilohy")
    return "-".join(out)


def structural_path(path):
    """Nearest ancestor-or-self that is not an unnumbered fragment."""
    segs = path.split("/")
    while segs and kind_of(segs[-1]) == "frag":
        segs.pop()
    return "/".join(segs)


# ---------------------------------------------------------------- workers (one byte range each)

F = {k: esb.field(v) for k, v in {
    "v_eli": "znění-eli", "v_doc": "znění-dokument-id", "v_from": "znění-datum-účinnosti-od",
    "v_to": "znění-datum-účinnosti-do", "v_ends": "znění-je-zrušen", "v_never": "znění-nikdy-nebyl-účinný",
    "v_state": "cis-esb-stav-vyhlášení-aktu-položka", "v_meta": "metadata-id",
    "id": "znění-fragment-id", "eli": "znění-fragment-eli", "hier": "znění-fragment-hierarchie-hex",
    "tree": "znění-fragment-hierarchie",
    "cit": "znění-fragment-citace", "num": "znění-fragment-označení-uzlu",
    "eff": "znění-fragment-odlišná-účinnost", "frag": "fragment-id",
    "text": "fragment-text", "ftype": "cis-esb-typ-fragmentu-položka",
    "o_id": "odkaz-id", "o_cit": "odkaz-citace-cíl", "o_ext": "odkaz-je-externí",
    "o_stat": "odkaz-je-statický", "o_rev": "odkaz-vyžaduje-revizi",
    "o_type": "cis-esb-typ-vazba-odkazu-položka", "o_url": "odkaz-adresa-url", "iri": "iri",
    "k_id": "vazba-konsolidační-id", "k_from": "vazba-konsolidační-účinnost-od",
    "k_type": "cis-esb-typ-novelizační-instrukce-položka",
}.items()}
DOC = b"\n  " + F["v_doc"]            # the record's own document id, not a nested one
SRC = '\n  "znění-fragment-zdroj" : '.encode()
TGT = '\n  "znění-fragment-cíl" : '.encode()
NOVEL = '\n  "znění-fragment-novela" : '.encode()
TARGET_IRI = re.compile(rb'"iri" : "([^"]*)"')
NATURE = re.compile("cis-esb-druh-právního-aktu/položka/(\\w+)".encode())
CTX = {}


def init_worker(context):
    gc.disable()
    CTX.update(context)


def scan_versions(job):
    path, lo, hi = job
    keys = ("v_eli", "v_doc", "v_from", "v_to", "v_ends", "v_never", "v_state", "v_meta")
    out = []
    for r in esb.records(path, lo, hi):
        nature = NATURE.search(r)
        out.append((*(esb.get(r, F[k]) for k in keys), nature and nature[1].decode()))
    return out


def scan_fragments(job):
    """Full rows for documents in CTX['current']; path date ranges for CTX['old'] and CTX['future']."""
    path, lo, hi = job
    current, old, future = CTX["current"], CTX["old"], CTX["future"]
    rows, ranges, later, total, no_eli = [], {}, {}, 0, 0
    for r in esb.records(path, lo, hi):
        total += 1
        doc = int(esb.raw_value(r, DOC))
        if doc in current:
            eli = esb.get(r, F["eli"])
            no_eli += eli is None
            rows.append((doc, bytes.fromhex(esb.get(r, F["hier"])), eli and split_iri(eli)[2],
                         esb.get(r, F["frag"]), esb.get(r, F["cit"]), esb.get(r, F["num"]), esb.get(r, F["eff"]),
                         esb.get(r, F["tree"])))
        elif doc in old or doc in future:
            eli = esb.get(r, F["eli"])
            if eli is None:
                continue
            p = split_iri(eli)[2]
            if kind_of(p.rpartition("/")[2]) not in STRUCTURAL:
                continue
            if doc in old:
                act, start, end = old[doc]
                merge(ranges, (act, p), start, end)
            else:
                act, start = future[doc]
                if later.get((act, p), "9") > start:
                    later[act, p] = start
    return rows, ranges, later, total, no_eli


def merge(ranges, key, start, end):
    """Widen the first/last date of a provision; end '9999-12-31' means still in the last version."""
    seen = ranges.get(key)
    ranges[key] = (start, end) if seen is None else (min(seen[0], start), max(seen[1], end))


def scan_texts(job):
    path, lo, hi = job
    out = []
    with open(CTX["bitmap"], "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as bits:
        size = len(bits) * 8
        for r in esb.records(path, lo, hi):
            i = int(esb.raw_value(r, F["frag"]))
            if i < size and bits[i >> 3] >> (i & 7) & 1:
                out.append((i, sys.intern(esb.get(r, F["ftype"]) or ""), esb.get(r, F["text"])))
    return out


def scan_refs(job):
    path, lo, hi = job
    current, out = CTX["current"], []
    for r in esb.records(path, lo, hi):
        i = r.find(SRC)
        if i < 0 or int(esb.raw_value(r[i:], F["v_doc"]) or -1) not in current:
            continue
        doc = int(esb.raw_value(r[i:], F["v_doc"]))
        j = r.find(TGT)
        targets = [t.decode() for t in TARGET_IRI.findall(r[j:i] if i > j else r[j:])]
        out.append((esb.get(r, F["o_id"]), doc, split_iri(esb.get(r[i:], F["iri"]))[2],
                    esb.get(r, F["o_type"]), esb.get(r, F["o_cit"]), esb.get(r, F["o_ext"]),
                    esb.get(r, F["o_stat"]), esb.get(r, F["o_rev"]), esb.get(r, F["o_url"]), targets))
    return out


def scan_amendments(job):
    path, lo, hi = job
    out = []
    for r in esb.records(path, lo, hi):
        ends = []
        for key in (NOVEL, SRC, TGT):
            i = r.find(key) + len(key)
            ends.append(None if r.startswith(b"null", i) else split_iri(esb.get(r[i:], F["iri"])))
        out.append((esb.get(r, F["k_id"]), esb.get(r, F["k_from"]), esb.get(r, F["k_type"]), *ends))
    return out


def scan(workers, function, number, context=None):
    """Run a worker over every byte range of a dump and yield results in file order."""
    path = esb.unpacked(number)
    jobs = [(path, lo, hi) for lo, hi in esb.split_ranges(path)]
    with multiprocessing.Pool(workers, init_worker, (context or {},)) as pool:
        yield from pool.imap(function, jobs)


# ---------------------------------------------------------------- acts

def choose_versions(versions, metadata, snapshot):
    """Pick the version in force and the status of one act.

    versions: dicts with doc, date (from the ELI; '0000-00-00' = as promulgated), start, end, never, meta.
    Returns (status, version in force or None, metadata record, reason why no version was found).
    """
    dated = sorted((v for v in versions if v["date"] != "0000-00-00"), key=lambda v: v["date"])
    declared = [v for v in versions if v["date"] == "0000-00-00"]
    now = [v for v in dated if v["start"] <= snapshot and (v["end"] or "9999") >= snapshot]
    chosen = (now or [v for v in dated if v["start"] <= snapshot] or declared or dated)[-1]
    m = metadata[chosen["meta"]]
    start, end = m["metadata-datum-účinnosti-od"], m["metadata-datum-účinnosti-do"]
    repealed_on = m["metadata-datum-zrušení"]
    if (any(v["never"] for v in versions) or (end and end < snapshot)
            or (repealed_on and repealed_on <= snapshot)):
        return "repealed", None, m, None
    if start and start > snapshot:
        return "not_yet", None, m, None
    if now:
        return "in_force", now[-1], m, None
    if dated:
        # Metadata say the act applies but no dated version covers the snapshot day.
        ended = dated[-1]["end"] and dated[-1]["end"] < snapshot
        return ("repealed" if ended else "in_force"), None, m, "no version covers the snapshot date"
    return "in_force", declared[-1], m, None


PLACEHOLDER = "právě digitalizujeme"      # stands in for the text of acts promulgated days ago
LAW = r"(ústavn|zákon|vyhlášk|nařízen|vládn|dekret|předpis|směrnic|příloh|ustanoven|někter|část|§|nariaden|niektor|ustanoven)"
# The title opens with an amendment of legislation ("Zákon, kterým se mění zákon č. ..."), Czech or Slovak.
AMENDING_LEAD = re.compile(
    r"^[^,]*(,\s*|\s)(kter\w+|jím\w*|jíž|ktor\w+) (se|sa) (částečně |čiastočne |dále )?"
    r"(mění|doplňuj\w*|zrušuj\w*|ruší|pozměňuj\w*|mení|menia|dopĺňa\w*)"
    r"( a (doplňuj\w*|mění|zrušuj\w*|dopĺňa\w*))? \W*(\S+ ){0,2}?" + LAW, re.I)
AMENDING_WORD = re.compile(
    r"\b(mění|změn\w*|pozměňuj\w*|doplňuj\w*|doplněn\w*|zrušuj\w*|zrušen\w*|ruší|mení|menia|zmen\w*|dopĺňa\w*|zruš\w*)\b", re.I)
AMENDING_TEXT = re.compile(
    r"(se|sa) (dále )?(mění|doplňuj|zrušuj|ruší|vkládá|nahrazuj|vypouští|mení|dopĺňa)|(zrušuj|mění|doplňuj|vypouští)\w* se|"
    r"pozbýv|zní:|znějí:|prodlužuje se", re.I)


def role_of(act, sections, units, amending_units):
    """normative | amending | other, from the act class, title and structure (see docs/data-notes.md).

    units: numbered §/articles; amending_units: those whose subtree contains amending language.
    """
    if act["class"] != "PRAVPRED":
        return "other"
    title = act["title"] or ""
    if not sections & {"norma", "novela"}:      # provisions not loaded, or no body in the version in force
        return "amending" if act["nature"] == "CISTNOV" or AMENDING_LEAD.search(title) else "normative"
    if act["nature"] == "CISTNOV" or "norma" not in sections:
        # e-Sbirka files a few self-standing acts under "novela" (e.g. 260/2016, 565/2004).
        if AMENDING_WORD.search(title) or 2 * amending_units >= units:
            return "amending"
        return "normative"
    # Older amendments, and transitional articles of newer ones, are filed under "norma".
    if AMENDING_LEAD.search(title) and amending_units:
        return "amending"
    return "normative"


def build_acts(workers, snapshot, log):
    listed = {}
    for a in esb.load("002"):
        for v in a["právní-akt-znění"]:
            listed[v["znění-dokument-id"]] = a["akt-iri"]
    by_act, states = collections.defaultdict(list), collections.Counter()
    unlisted = []
    for part in scan(workers, scan_versions, "001"):
        for eli, doc, start, end, ends, never, state, meta, nature in part:
            states[state] += 1
            act, date, _ = split_iri(eli + "/dokument")
            v = {"doc": doc, "eli": eli.lstrip("/"), "date": date, "start": start, "end": end,
                 "never": never, "meta": meta, "state": state, "nature": nature}
            # 002 lists only the valid document of each version; 001 also keeps superseded and withdrawn ones.
            if doc in listed:
                by_act[act].append(v)
            else:
                unlisted.append((doc, act, v))
    metadata = {m["metadata-id"]: m for m in esb.load("006")}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corrections.json"), encoding="utf-8") as fh:
        corrections = json.load(fh)["repealed"]
    acts = []
    for a in esb.load("002"):
        eli = a["akt-iri"].removeprefix(IRI)
        status, version, m, gap = choose_versions(by_act[eli], metadata, snapshot)
        wrong = corrections.get(a["akt-citace"])
        wrong = wrong if wrong and status == "in_force" and wrong["from"] <= snapshot else None
        if wrong:
            log(f"correction: {a['akt-citace']} repealed on {wrong['from']} by {wrong['by']}")
            status, version, gap = "repealed", None, None
        start, end = m["metadata-datum-účinnosti-od"], m["metadata-datum-účinnosti-do"]
        acts.append({
            "eli": eli, "citation": a["akt-citace"], "year": a["akt-rok-předpisu"], "number": a["akt-číslo-předpisu"],
            "title": m["metadata-název"] or a["akt-název-vyhlášený"], "kind": m["cis-esb-druh-aktu-položka"],
            "subtype": m["cis-esb-podtyp-právní-akt-položka"], "territory": m["cis-esb-územní-platnost-položka"],
            "valid_from": start, "valid_to": end, "status": status, "role": None,
            "version_eli": version and version["eli"], "doc_id": version and version["doc"],
            "coll": a["akt-sbírka-kód"], "class": m["cis-esb-typ-právní-akt-položka"],
            "title_cit": m["metadata-název-citace"], "title_short": m["metadata-název-zkrácený"],
            "repealed_on": wrong["from"] if wrong else m["metadata-datum-zrušení"],
            "never_effective": int(any(v["never"] for v in by_act[eli])),
            "version_from": version and version["start"], "version_to": version and version["end"],
            "nature": next((v["nature"] for v in by_act[eli] if v["nature"]), None),
            "gap": gap, "versions": by_act[eli]})
    number_key = lambda s: (int(re.search(r"\d+", s)[0]), s)
    acts.sort(key=lambda a: (["sb", "sm", "ul0", "ul1"].index(a["coll"]), a["year"], number_key(a["number"])))
    for i, a in enumerate(acts, 1):
        a["id"] = i
    log(f"acts {len(acts)}, versions by state {dict(states)}")
    return acts, unlisted


# ---------------------------------------------------------------- main

class Builder:
    def __init__(self, args):
        self.args = args
        self.t0 = time.time()
        self.stats = collections.OrderedDict()

    def log(self, text):
        used = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30
        print(f"[{time.time() - self.t0:6.1f}s {used:4.1f}G] {text}", flush=True)

    def run(self):
        gc.disable()  # millions of long-lived tuples; the collector only costs time here
        args = self.args
        with multiprocessing.pool.ThreadPool(3) as pool:
            pool.map(esb.unpacked, ["003", "008", "004", "001", "007", "006", "002"])
        self.log("dumps unpacked")
        out = args.out
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = f"{out}.{os.getpid()}.part"
        self.db = sqlite3.connect(tmp)
        self.db.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA cache_size=-500000;" + SCHEMA)
        try:
            self.build()
            self.db.commit()
            self.db.close()
            os.replace(tmp, out)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        child = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 2**30
        self.log(f"written {out} ({os.path.getsize(out) / 2**20:.0f} MB); largest worker {child:.1f}G")

    def build(self):
        args, snapshot = self.args, self.args.snapshot
        self.acts, unlisted = build_acts(args.workers, snapshot, self.log)
        self.by_eli = {a["eli"]: a for a in self.acts}
        only = set(filter(None, (args.only or "").split(",")))
        self.current = {}
        for a in self.acts:
            wanted = not only or a["citation"].rpartition(" ")[0] in only or a["citation"] in only
            if a["doc_id"] and a["territory"] == "CR" and wanted:
                self.current[a["doc_id"]] = a
        self.log(f"documents to load: {len(self.current)}")
        refs = [r for part in scan(args.workers, scan_refs, "008", {"current": set(self.current)}) for r in part]
        self.log(f"references: {len(refs)}")
        self.load_versions(unlisted, refs)
        self.load_provisions()
        self.load_refs(refs)
        self.load_amendments()
        self.save_acts()
        self.save_meta()
        self.db.executescript(INDEXES + "ANALYZE;")
        self.log("indexes built")

    def load_versions(self, unlisted, refs):
        """Classify every version and decide whose provision history is needed."""
        snapshot = self.args.snapshot
        referenced = {split_iri(t)[0] for r in refs for t in r[9]}
        loaded = {a["id"] for a in self.current.values()}
        self.old, self.future, rows = {}, {}, []
        for a in self.acts:
            has_dates = any(v["date"] != "0000-00-00" for v in a["versions"])
            track = a["id"] in loaded or a["eli"] in referenced
            for v in a["versions"]:
                if v["doc"] == a["doc_id"]:
                    state = "current"
                elif v["date"] == "0000-00-00":
                    state = "declared"
                else:
                    state = "future" if v["start"] > snapshot else "old"
                rows.append((v["doc"], a["id"], v["eli"], v["start"], v["end"], state))
                if not track or v["doc"] in self.current:
                    continue
                if state == "future":
                    self.future[v["doc"]] = (a["id"], v["start"])
                elif state == "declared" and has_dates:
                    # Counts as history of its first day only: catches units dropped before taking effect.
                    self.old[v["doc"]] = (a["id"], v["start"], v["start"])
                else:
                    # Acts without loaded provisions (repealed, Slovak, pending): all versions are history.
                    end = v["end"] or (a["valid_to"] if a["status"] == "repealed" else None)
                    self.old[v["doc"]] = (a["id"], v["start"], end or "9999-12-31")
        for doc, eli, v in unlisted:
            rows.append((doc, self.by_eli[eli]["id"], v["eli"], v["start"], v["end"], "withdrawn:" + v["state"]))
        self.db.executemany("INSERT INTO version VALUES(?,?,?,?,?,?)", rows)

    def load_provisions(self):
        docs, ranges, later, wanted, total, no_eli = collections.defaultdict(list), {}, {}, set(), 0, 0
        context = {"current": set(self.current), "old": self.old, "future": self.future}
        for rows, part, fut, n, missing in scan(self.args.workers, scan_fragments, "003", context):
            total += n
            no_eli += missing
            for row in rows:
                docs[row[0]].append(row)
                wanted.add(row[3])
            for key, (start, end) in part.items():
                merge(ranges, key, start, end)
            for key, start in fut.items():
                later[key] = min(later.get(key, "9"), start)
        self.stats["fragments_in_dump"] = total
        self.stats["fragments_without_eli"] = no_eli
        self.log(f"fragments: {sum(map(len, docs.values()))} current of {total}; historic paths {len(ranges)}")

        self.db.executemany("INSERT INTO old_prov VALUES(?,?,?,?,?)",
                            ((a, p, s, None if e == "9999-12-31" else e, anchor_of(p))
                             for (a, p), (s, e) in sorted(ranges.items())))
        self.db.executemany("INSERT INTO future_prov VALUES(?,?,?,?)",
                            ((a, p, s, anchor_of(p)) for (a, p), s in sorted(later.items())))
        del ranges, later
        self.log("old_prov and future_prov written")

        bitmap = os.path.join(esb.WORK, f"wanted.{os.getpid()}.bits")
        bits = bytearray(max(wanted, default=0) // 8 + 1)
        for i in wanted:
            bits[i >> 3] |= 1 << (i & 7)
        with open(bitmap, "wb") as f:
            f.write(bits)
        try:
            texts = {i: (t, s) for part in scan(self.args.workers, scan_texts, "004", {"bitmap": bitmap})
                     for i, t, s in part}
        finally:
            os.unlink(bitmap)
        self.stats["fragments_without_text_record"] = len(wanted - texts.keys())
        self.log(f"texts: {len(texts)} of {len(wanted)} fragments")
        del wanted, bits

        self.paths, self.anchors = {}, {}
        self.stats.update(duplicate_paths=0, orphans=0)
        next_id = 1
        for act in sorted(self.current.values(), key=lambda a: a["id"]):
            rows, next_id = self.build_tree(act, docs.pop(act["doc_id"], []), texts, next_id)
            self.db.executemany("INSERT INTO prov VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        self.stats["prov"] = next_id - 1
        self.log(f"provisions: {next_id - 1}")

    def build_tree(self, act, rows, texts, next_id):
        """Order fragments by their hierarchy key and link each one to its parent."""
        rows.sort(key=lambda r: r[1])
        by_path, seen_anchor, out = {}, {}, []
        stack = []      # (hierarchy such as '/2/1/', id, path)
        sections, unit, units, amending = set(), None, set(), set()
        for _, _, path, frag, label, num, eff, tree in rows:
            if path == "":
                continue
            while stack and not tree.startswith(stack[-1][0]):
                stack.pop()
            parent = stack[-1] if stack else None
            if path is None:
                path = (parent[2] + "/" if parent else "") + f"frag_{frag}"
            if parent is None and "/" in path:
                self.stats["orphans"] += 1
            if path in by_path:
                self.stats["duplicate_paths"] += 1
                path = f"{path}~{frag}"
            section = section_of(path)
            anchor = anchor_of(path)
            ftype, text = texts.get(frag, (None, None))
            by_path[path] = next_id
            if anchor:
                seen_anchor[anchor] = None if anchor in seen_anchor else next_id
            sections.add(section)
            kind = kind_of(path.rpartition("/")[2]) or "other"
            if section in ("norma", "novela"):
                if kind in ("par", "cl"):
                    unit = path
                    units.add(unit)
                if text and AMENDING_TEXT.search(text):
                    amending.add(unit)
            out.append((next_id, act["id"], parent and parent[1], len(out) + 1, path, anchor, kind, label,
                        text, frag, ftype, section, num, eff))
            stack.append((tree, next_id, path))
            next_id += 1
        self.paths[act["id"]] = by_path
        self.anchors[act["id"]] = seen_anchor
        act["role"] = role_of(act, sections, len(units), len(amending))
        if not out:
            act["gap"] = "the version has no fragments in dump 003"
        elif any(r[8] and PLACEHOLDER in r[8] for r in out[:6]):
            act["gap"] = "text not digitised yet, e-Sbirka shows a placeholder"
        return out, next_id

    def resolve(self, act_id, path):
        """(provision id, how) of a target path in the version in force."""
        paths = self.paths.get(act_id)
        if not path or paths is None:
            return None, None
        if path in paths:
            return paths[path], "path"
        anchors = self.anchors[act_id]
        if kind_of(path.rpartition("/")[2]) == "frag":
            # Fragment ids change with every amendment; the numbered unit around it is what is cited.
            unit = structural_path(path)
            found = paths.get(unit) or anchors.get(anchor_of(unit) or "")
            return found, "ancestor" if found else None
        found = anchors.get(anchor_of(path) or "")
        return found, "anchor" if found else None

    def load_refs(self, refs):
        refs.sort()
        rows, lost, how_many = [], 0, collections.Counter()
        for odkaz, doc, src, rtype, citation, ext, static, review, url, targets in refs:
            act = self.current[doc]["id"]
            src_prov = self.paths[act].get(src)
            lost += src_prov is None
            for target in targets or [None]:
                tgt_act = tgt_path = tgt_prov = tgt_eli = how = None
                if target:
                    eli, version, tgt_path = split_iri(target)
                    tgt_eli = f"{eli}/{version}"
                    tgt = self.by_eli.get(eli)
                    if tgt:
                        tgt_act = tgt["id"]
                        tgt_prov, how = self.resolve(tgt_act, tgt_path)
                how_many[rtype, how] += 1
                rows.append((len(rows) + 1, src_prov, act, tgt_act, tgt_path, tgt_prov, rtype, citation,
                             int(ext), int(static), "official", odkaz, tgt_eli, how, int(review), url))
        self.db.executemany("INSERT INTO ref VALUES(" + ",".join("?" * 16) + ")", rows)
        self.stats["refs"] = len(rows)
        self.stats["refs_without_source_provision"] = lost
        self.log(f"references written: {len(rows)}, source provision unknown: {lost}")

    def load_amendments(self):
        rows = [r for part in scan(self.args.workers, scan_amendments, "007") for r in part]
        rows.sort(key=lambda r: r[:3])
        act_id = lambda end: self.by_eli[end[0]]["id"] if end and end[0] in self.by_eli else None
        self.db.executemany(
            "INSERT INTO amend VALUES(?,?,?,?,?,?,?,?,?)",
            ((n, start, instr, act_id(novel), novel and novel[2], src and src[2], act_id(tgt or src),
              tgt and tgt[2], vazba)
             for n, (vazba, start, instr, novel, src, tgt) in enumerate(rows, 1)))
        self.stats["amend"] = len(rows)
        self.log(f"amendment links: {len(rows)}")

    def save_acts(self):
        columns = [r[1] for r in self.db.execute("PRAGMA table_info(act)")]
        for a in self.acts:
            a["role"] = a["role"] or role_of(a, set(), 0, 0)
        self.db.executemany(f"INSERT INTO act VALUES({','.join('?' * len(columns))})",
                            ([a[c] for c in columns] for a in self.acts))

    def save_meta(self):
        meta = {"snapshot_date": self.args.snapshot, "only": self.args.only or "",
                "source": "https://opendata.eselpoint.gov.cz/datove-sady-esbirka/"}
        meta.update({f"stat.{k}": str(v) for k, v in self.stats.items()})
        manifest = os.path.join(esb.RAW, "manifest.json")
        known = json.load(open(manifest)) if os.path.exists(manifest) else {}
        with multiprocessing.pool.ThreadPool(4) as pool:
            for number, info in zip(NUMBERS, pool.map(file_info, NUMBERS)):
                extra = known.get(info["name"], {}).get("last_modified")
                if extra:
                    info["last_modified"] = extra
                meta[f"file.{number}"] = json.dumps(info)
        self.db.executemany("INSERT INTO meta VALUES(?,?)", meta.items())


NUMBERS = ["001", "002", "003", "004", "006", "007", "008"]


def file_info(number):
    path = esb.raw_path(number)
    with open(path, "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    return {"name": os.path.basename(path), "bytes": os.path.getsize(path), "sha256": digest}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--snapshot", default=DEFAULT_SNAPSHOT)
    p.add_argument("--workers", type=int, default=7)
    p.add_argument("--only")
    p.add_argument("--out", default=os.path.join(esb.WORK, "corpus.sqlite"))
    Builder(p.parse_args()).run()


if __name__ == "__main__":
    main()
