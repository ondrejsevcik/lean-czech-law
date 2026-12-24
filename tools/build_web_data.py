#!/usr/bin/env python3
"""Turn results/ and data/work/corpus.sqlite into sharded JSON for the static site.

    python3 tools/build_web_data.py              real data -> web/build/site/data
    python3 tools/build_web_data.py --fixtures   sample data -> web/build/sample/data

A real build refuses anything marked as sample data. Input shapes: web/README.md.
Normally run through web/build.py, which calls this script and then renders the pages.
"""
import argparse, collections, hashlib, json, math, re, shutil, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "web"))
from typo import typo, path_label  # noqa: E402
import content  # noqa: E402
import reading  # noqa: E402

READ_CODE = {"none": 1, "part": 2, "all": 3}   # 0: not a statute, nobody plans to read it
ROW_SHARD, SEARCH_SHARD, PER_DETAIL, ACT_SHARDS = 50, 5000, 100, 256
FAMILIES = ["logic", "reference", "numbering", "wording", "outdated"]
BASES = ["proved", "mechanical", "reading"]
SEVERITIES = ["high", "medium", "low"]
CONTEXTS = ["operative", "annex", "footnote", "transitional", "amending", "historical"]
ENUMS = {"family": FAMILIES, "basis": BASES, "severity": SEVERITIES, "context": CONTEXTS}
REQUIRED = ["id", "family", "kind", "basis", "act", "quote", "severity", "context", "url"]


def die(msg):
    sys.exit(f"build_web_data: {msg}")


def warn(msg):
    print(f"warning: {msg}", file=sys.stderr)


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def clip(title, limit=200):
    """Some titles run to a thousand characters. Lists get a cut version, the act's own page the whole."""
    return title if len(title) <= limit else title[:limit].rsplit(" ", 1)[0].rstrip(" ,;") + " …"


def fnv(s):
    """FNV-1a, 32 bit, over UTF-8. app.js computes the same to find a shard."""
    h = 0x811C9DC5
    for b in s.encode():
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def is_sample(obj):
    return isinstance(obj, dict) and bool(obj.get("sample"))


# --- highlighting ------------------------------------------------------------------------------

_SEG_RX = {"par": r"§+\s*{}(?![0-9a-z])", "cl": r"[Čč]l(?:\.|án\w+)\s*{}(?![0-9a-z])",
           "odst": r"(?:odst\.|odstav\w+)\s*{}(?!\d)", "pism": r"(?:písm\.|písmen\w*)\s*{}\)?",
           "bod": r"bod\w{{0,2}}\s*{}(?!\d)", "priloha": r"[Pp]říloh\w+\s*(?:č\.\s*)?{}(?!\d)"}
_CIT = re.compile(r"(\d+)/(\d{4})")
_TWICE = re.compile(r"(?<!\w)(\w+)[\s,]+\1(?!\w)", re.I)


def highlight(f):
    """Locate the faulty words inside the quote: (start, end), or None when we cannot tell.
    A producer can name them exactly in the optional field `highlight`."""
    q = f["quote"]
    hl = f.get("highlight")
    if hl:
        i = q.find(hl)
        return (i, i + len(hl)) if i >= 0 else None
    if f["family"] == "wording":
        m = _TWICE.search(q)
        return m.span() if m else None
    segs = [s.split("_", 1) for s in (f.get("target_path") or "").split("/") if "_" in s]
    rx = [_SEG_RX[k].format(re.escape(v)) for k, v in segs if k in _SEG_RX]
    for lo in range(len(rx)):            # drop leading parts: the quote may say only "odst. 2"
        for hi in range(len(rx), lo, -1):  # prefer the most specific match
            m = re.search(r"\s*(?:,\s*)?".join(rx[lo:hi]), q)
            if m and (hi == len(rx) or lo == 0):
                return m.span()
    if f["family"] in ("reference", "outdated"):
        m = _CIT.search(f.get("target_act") or "")
        if m:
            m = re.search(rf"(?:č\.\s*)?(?<!\d){m[1]}/{m[2]}(?:\s*Sb\.(?:\s*m\.\s*s\.)?)?", q)
            if m:
                return m.span()
    return None


def split_quote(f, limit=None):
    """[before, problem, after]; with a limit, a window around the problem with ellipses."""
    q, span = f["quote"], f["_span"]
    a, b = span or (0, 0)
    if not limit or len(q) <= limit:
        return [q[:a], q[a:b], q[b:]] if span else [q, "", ""]
    b = min(b, a + limit)
    lo = max(0, min(a - (limit - (b - a)) // 2, len(q) - limit))
    hi = min(len(q), lo + limit)
    if lo:
        sp = q.find(" ", lo, max(a, lo + 1)); lo = sp + 1 if sp >= 0 else lo
    if hi < len(q):
        sp = q.rfind(" ", b, hi); hi = sp if sp > 0 else hi
    pre, post = ("… " if lo else ""), (" …" if hi < len(q) else "")
    return [pre + q[lo:a], q[a:b], q[b:hi] + post] if span else [pre + q[lo:hi] + post, "", ""]


# --- input -------------------------------------------------------------------------------------

def load_json(path, required, sample):
    if not path.exists():
        if required:
            die(f"missing {path}. For development use --fixtures.")
        warn(f"{path.name} is missing; the site will say that the figures are not available yet")
        return None
    obj = json.loads(path.read_text(encoding="utf-8"))
    if is_sample(obj) != sample:
        die(f"{path} is {'' if is_sample(obj) else 'not '}marked as sample data; refusing to mix it in")
    return obj


def load_faults(path, sample):
    if not path.exists():
        die(f"missing {path}. For development use --fixtures.")
    out, seen = [], set()
    with path.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            f = json.loads(line)
            where = f"{path.name}:{n}"
            for k in REQUIRED:
                if not f.get(k):
                    die(f"{where}: empty field {k!r}")
            for k, allowed in ENUMS.items():
                if f[k] not in allowed:
                    die(f"{where}: {k}={f[k]!r} is not one of {allowed}")
            if (f["id"].startswith("SAMPLE-") or is_sample(f)) != sample:
                die(f"{where}: sample and real records must not mix ({f['id']})")
            if f["id"] in seen:
                die(f"{where}: duplicate id {f['id']}")
            if f["basis"] == "proved" and not f.get("lean"):
                die(f"{where}: basis 'proved' without a Lean theorem name")
            if not f["url"].startswith("https://"):
                die(f"{where}: url is not https")
            seen.add(f["id"])
            out.append(f)
    return out


def act_key(eli, citation):
    m = re.search(r"cz/(\w+/\d+/[^/]+)", eli or "")
    return m[1] if m else re.sub(r"[^\w/.-]+", "-", citation or "?")


def load_acts(path, sample):
    if not path.exists():
        die(f"missing {path}. For development use --fixtures.")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    meta = dict(db.execute("SELECT key, value FROM meta"))
    if (meta.get("sample") == "1") != sample:
        die(f"{path}: sample marker does not match the build mode")
    provs = dict(db.execute("SELECT act_id, count(*) FROM prov "
                           "WHERE kind IN ('par','cl','odst','pism','bod','pol') GROUP BY act_id"))
    refs = dict(db.execute("SELECT src_act, count(*) FROM ref GROUP BY src_act"))
    inrefs = dict(db.execute("SELECT tgt_act, count(*) FROM ref WHERE src_act <> tgt_act GROUP BY tgt_act"))
    acts = []
    have = {r[1] for r in db.execute("PRAGMA table_info(act)")}
    extra = "coll, territory" if "coll" in have else "'sb', 'CR'"
    for i, eli, cit, year, number, title, kind, vf, vt, status, role, veli, coll, terr in db.execute(
            f"SELECT id, eli, citation, year, number, title, kind, valid_from, valid_to, status, role, version_eli, {extra} FROM act"):
        m = re.match(r"\d+", number or "")
        acts.append(dict(id=i, key=act_key(eli, cit), citation=cit or "", title=content.act_title(title) or "", kind=kind or "",
                         valid_from=vf, valid_to=vt, status=status, role=role, version=veli, eli=eli,
                         listed=status == "in_force" and coll == "sb" and terr != "SR" and role != "other",
                         provs=provs.get(i, 0), refs=refs.get(i, 0), inrefs=inrefs.get(i, 0),
                         order=(year or 0, int(m[0]) if m else 0, number or "")))
    db.close()
    return meta, acts


class ActIndex:
    """Find an act by id-independent names: citation with or without 'Sb.', or an ELI."""

    def __init__(self, acts):
        self.by = {}
        for a in sorted(acts, key=lambda a: a["status"] != "in_force"):
            for n in (a["citation"], a["citation"].replace(" Sb.", "") if a["citation"].endswith(" Sb.") else None,
                      a["key"], a["eli"]):
                if n:
                    self.by.setdefault(n.replace("\u00a0", " "), a)

    def find(self, name):
        if not name:
            return None
        name = str(name).replace("\u00a0", " ").strip()
        return self.by.get(name) or self.by.get(re.sub(r"^\D*č\.\s*", "", name)) or self.by.get(act_key(name, name))


# --- figures -----------------------------------------------------------------------------------

def wilson(k, n, z=1.96):
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c, r = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [max(0, (c - r) / d), min(1, (c + r) / d)]


def precision_rows(p):
    rows = []
    for r in (p or {}).get("strata", []):
        n, k, u = r["sampled"], r["correct"], r.get("unclear", 0)
        if k + u > n:
            die(f"precision.json: correct + unclear > sampled in {r}")
        rows.append(dict(r, unclear=u, rate=k / n if n else None, ci=wilson(k, n)))
    return rows


def check_summary(summary, counts, total):
    """Docs and web must show the same numbers: compare summary.json with faults.jsonl."""
    s = summary.get("faults")
    if not isinstance(s, dict):
        return warn("summary.json has no 'faults' object; counts are taken from faults.jsonl only")
    if s.get("total", total) != total:
        die(f"summary.json says {s['total']} faults, faults.jsonl has {total}. Regenerate results.")
    for k, c in counts.items():
        given = s.get(f"by_{k}")
        if given is not None and {a: b for a, b in given.items() if b} != dict(c):
            die(f"summary.json faults.by_{k} does not match faults.jsonl. Regenerate results.")


def pick_featured(faults, wanted, n=8):
    """The home page leads with content.LEAD (chosen by hand for readers without legal training), graver ones first;
    where those are gone, with summary.json "featured"; without either, with an automatic choice."""
    by = {f["id"]: f for f in faults}
    missing = [i for i in wanted or [] if i not in by]
    if missing:
        die(f"summary.json featured ids not in faults.jsonl: {missing}")
    lead = [i for i in content.LEAD if i in by]
    if wanted and len(lead) < len(content.LEAD):
        warn(f"faults named in content.LEAD are gone: {[i for i in content.LEAD if i not in by]}")
    if lead or wanted:
        rest = sorted((i for i in wanted or [] if i not in lead), key=lambda i: SEVERITIES.index(by[i]["severity"]))
        return sorted((by[i] for i in (lead + rest)[:n]), key=lambda f: SEVERITIES.index(f["severity"]))
    # Otherwise: severe faults in operative text with a visible problem, in the acts others cite most;
    # one per act and at most two per kind.
    def score(f):
        a = f["_act"]
        return (f["severity"] != "high", f["context"] != "operative", f["_span"] is None,
                -math.log2(1 + a["inrefs"]) - (2 if f["family"] == "logic" else 0), len(f["quote"]), f["id"])
    out, used, kinds = [], set(), collections.Counter()
    for f in sorted((f for f in faults if len(f["quote"]) < 420), key=score):
        if f["_act"]["key"] in used or kinds[f["kind"]] >= 2:
            continue
        used.add(f["_act"]["key"]); kinds[f["kind"]] += 1; out.append(f)
        if len(out) == n:
            break
    return out


# --- readings ----------------------------------------------------------------------------------

def reader_lang(s):
    """The second reader writes in Czech or in English; Czech is full of diacritics."""
    marks = len(re.findall("[ěščřžýáíéúůďťň]", (s or "").lower()))
    return "cs" if marks > len(s or "") * .02 else "en"


class Places:
    """Label and e-Sbírka address of a quoted provision."""

    def __init__(self, corpus, index):
        self.db, self.index = sqlite3.connect(f"file:{corpus}?mode=ro", uri=True), index

    def anchor(self, act, path):
        while path and "/" in path:                      # an unnumbered paragraph has no anchor of its own
            hit = self.db.execute("SELECT anchor FROM prov WHERE path = ? AND act_id = ?", (path, act["id"])).fetchone()
            if hit and hit[0]:
                return hit[0]
            path = path.rpartition("/")[0]
        return None

    def __call__(self, q, taken):
        act = self.index.find(q["act"])
        if not act:
            return ["", typo(q["act"]), typo(path_label(q["path"])), None, q["text"]]
        base, a = content.esbirka_url(act), self.anchor(act, q["path"])
        return [act["key"] if act["key"] in taken else "", typo(act["citation"]), path_label(q["path"]),
                base and base + (f"#{a}" if a else ""), q["text"]]


# --- main --------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", action="store_true", help="use the generated sample data in web/fixtures/out")
    ap.add_argument("--results", type=Path)
    ap.add_argument("--corpus", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    sample = a.fixtures
    fx = ROOT / "web/fixtures"
    results = a.results or (fx / "out" if sample else ROOT / "results")
    corpus = a.corpus or (fx / "out/corpus.sqlite" if sample else ROOT / "data/work/corpus.sqlite")
    out = a.out or ROOT / "web/build" / ("sample" if sample else "site")
    if not sample:
        for p in (results, corpus):
            if fx in p.resolve().parents or p.resolve() == fx:
                die("a real build must not read web/fixtures")

    summary = load_json(results / "summary.json", True, sample)
    precision = load_json(results / "precision.json", False, sample)
    build = load_json(results / "build.json", False, sample)
    if build and build.get("ok") is not True:
        die("build.json does not say ok: true; the site must not claim proofs that did not check")
    rules = load_json(results / "rules.json", False, sample)
    faults = load_faults(results / "faults.jsonl", sample)
    doubtful = load_faults(results / "doubtful.jsonl", sample) if (results / "doubtful.jsonl").exists() else []
    both = {f["id"] for f in faults} & {f["id"] for f in doubtful}
    if both:
        die(f"counted as faults and doubtful at once: {sorted(both)[:5]}")
    meta, acts = load_acts(corpus, sample)
    index = ActIndex(acts)

    # Kind names come from summary.json "kinds" first, then from web/content.py.
    kinds = {**content.KINDS, **{k: (v["cs"], v["en"]) for k, v in (summary.get("kinds") or {}).items()}}
    unknown = sorted({f["kind"] for f in faults + doubtful} - set(kinds))
    if unknown:
        warn(f"no Czech/English name for kinds {unknown}; add them to summary.json 'kinds'")

    strangers = {}

    def resolve(name, title=""):
        act = index.find(name)
        if act or not name:
            return act
        if name not in strangers:
            strangers[name] = dict(key=act_key(None, name), citation=name, title=title or "", kind="", status="unknown",
                                   role="", version=None, eli=None, listed=False, valid_from=None, valid_to=None, provs=0, refs=0,
                                   inrefs=0, order=(0, 0, name))
        return strangers[name]

    for f in faults + doubtful:
        f["_act"] = resolve(f["act"], f.get("act_title"))
        f["_tact"] = resolve(f.get("target_act"))
        f["_broke"] = resolve(f.get("broken_by"))
        f["_span"] = highlight(f)
    markup = [f["id"] for f in faults if re.search(r"</?[a-z]+[ >/]", f["quote"])]
    if markup:
        warn(f"{len(markup)} quotes contain markup, which readers will see as text, e.g. {markup[:3]}")
    lost = sorted({f["act"] for f in faults if f["act"] in strangers})
    if lost:
        warn(f"{len(lost)} acts with faults are not in the corpus, e.g. {lost[:3]}")

    counts = {k: collections.Counter(f[k] for f in faults) for k in (*ENUMS, "kind")}
    check_summary(summary, counts, len(faults))

    def natural(s):
        return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d+)", s or "") if x]
    faults.sort(key=lambda f: (SEVERITIES.index(f["severity"]), CONTEXTS.index(f["context"]), FAMILIES.index(f["family"]),
                               f["_act"]["order"], natural(f.get("path")), f["id"]))

    doubtful.sort(key=lambda f: (SEVERITIES.index(f["severity"]), f["_act"]["order"], natural(f.get("path")), f["id"]))
    read = reading.coverage() if not sample and (ROOT / "review/batches.json").exists() else None

    def read_state(act):
        a = read and read["acts"].get(act["citation"].replace(" Sb.", ""))
        return a and [READ_CODE[a["state"]], int(a["judged"]), a["candidates"]] or [0, 0, 0]

    data = out / "data"
    shutil.rmtree(data, ignore_errors=True)

    # Acts that get a page: Czech acts of the Collection of Laws in force (the same set summary.json counts), or the subject of a fault.
    with_faults = collections.defaultdict(list)
    broke = collections.Counter(f["_broke"]["key"] for f in faults if f["_broke"])
    for i, f in enumerate(faults):
        with_faults[f["_act"]["key"]].append(i)
    doubts = collections.defaultdict(list)
    for f in doubtful:
        doubts[f["_act"]["key"]].append([f["id"], typo(f.get("label") or path_label(f.get("path")))])
    pages, taken = [], set()
    for act in sorted([*acts, *strangers.values()], key=lambda x: (x["status"] != "in_force", x["order"])):
        if (act["listed"] or act["key"] in with_faults or act["key"] in doubts) and act["key"] not in taken:
            taken.add(act["key"]); pages.append(act)
    pages.sort(key=lambda x: x["order"])

    def target_text(f):
        t = path_label(f.get("target_path"))
        c = f["_tact"]["citation"] if f["_tact"] and f["_tact"] is not f["_act"] else ""
        return typo(" ".join(x for x in (t, c) if x)) or None

    def label(f):
        return typo(f.get("label") or path_label(f.get("path")) or f.get("path") or "")

    def kind(f, li):
        k = kinds.get(f["kind"])
        return typo(k[li], ("cs", "en")[li]) if k else f["kind"].replace("_", " ")

    def explain(f, lang):
        return typo(f.get(f"explain_{lang}") or "", lang)

    def row(f, li, lang):
        b = f["_broke"]
        return [f["id"], label(f), split_quote(f, 260), explain(f, lang), kind(f, li),
                typo(b["citation"]) if b else None, f["family"], f["basis"], f["severity"], f["context"],
                f.get("broken_on"), typo(f["_act"]["citation"]), typo(clip(f["_act"]["title"])), f["_act"]["key"],
                int(f.get("case_law_checked") is False)]

    nick = lambda x: content.NICKNAMES.get(x["citation"].replace(" Sb.", ""), "")  # noqa: E731
    # 1. Columns for filtering and sorting, loaded once.
    used = {}
    for f in faults:
        for act in (f["_act"], f["_broke"]):
            if act:
                used[act["key"]] = act
    order = sorted(used.values(), key=lambda x: x["order"])
    pos = {x["key"]: i for i, x in enumerate(order)}
    col = lambda k: "".join(str(ENUMS[k].index(f[k])) for f in faults)  # noqa: E731
    dump(data / "faults.json", dict(
        n=len(faults), row=ROW_SHARD, search=SEARCH_SHARD, enums=ENUMS, cols={k: col(k) for k in ENUMS},
        acts=[[x["key"], typo(x["citation"]), typo(clip(x["title"])), int(x["key"] in taken), nick(x)] for x in order],
        act=[pos[f["_act"]["key"]] for f in faults], broke=[pos[f["_broke"]["key"]] if f["_broke"] else -1 for f in faults],
        on=[int((f.get("broken_on") or "0").replace("-", "")[:8] or 0) for f in faults]))
    # 2. Search text, loaded when someone searches.
    for s in range(0, len(faults), SEARCH_SHARD):
        dump(data / f"q/{s // SEARCH_SHARD}.json", [content.fold(" ".join(filter(None, (
            f["id"], label(f), f["quote"], target_text(f), f.get("broken_by"), f.get("lean"), kind(f, 0), kind(f, 1),
            *((f.get("explain_cs"), f.get("explain_en")) if f["basis"] == "reading" else ())))))
            for f in faults[s:s + SEARCH_SHARD]])
    # 3. Rows for display, per language.
    for li, lang in enumerate(("cs", "en")):
        rows = [row(f, li, lang) for f in faults]
        for s in range(0, len(rows), ROW_SHARD):
            dump(data / f"r/{lang}/{s // ROW_SHARD}.json", rows[s:s + ROW_SHARD])
        shards = collections.defaultdict(dict)
        for act in pages:
            shards[fnv(act["key"]) % ACT_SHARDS][act["key"]] = dict(
                citation=typo(act["citation"]), title=typo(act["title"]), status=act["status"], role=act["role"],
                valid_from=act["valid_from"], valid_to=act["valid_to"], provs=act["provs"], refs=act["refs"],
                inrefs=act["inrefs"], broke=broke[act["key"]], read=read_state(act), doubts=doubts[act["key"]], url=content.esbirka_url(act),
                rows=[rows[i] for i in sorted(with_faults[act["key"]], key=lambda i: natural(faults[i].get("path")))])
        for h, shard in shards.items():
            dump(data / f"a/{lang}/{h}.json", shard)
    # 4. Full records, found by a hash of the id.
    nd = max(1, math.ceil(len(faults) / PER_DETAIL))
    shards = collections.defaultdict(dict)
    places = Places(corpus, index)
    for f in faults + doubtful:
        f["_quotes"] = [places(q, taken) for q in f.get("quotes") or []]

    def evidence(e):
        if e.get("path"):
            _, cit, where, href, _ = places(dict(act=e["act"], path=e["path"], text=""), taken)
            name = ", ".join(x for x in (cit, where) if x)
        else:
            href, name = e["source"], re.sub(r"^https://(?:www\.)?([^/]+).*", r"\1", e["source"])
        return [e["type"], name, href, e["quote"], typo(e["shows_cs"]), typo(e["shows_en"], "en")]
    for i, f in enumerate(faults):
        shards[fnv(f["id"]) % nd][f["id"]] = dict(
            {k: f.get(k) for k in ("family", "basis", "severity", "context", "status", "path", "lean", "url", "broken_on")},
            label=label(f), quote=split_quote(f), kind=[kind(f, 0), kind(f, 1)], explain=[explain(f, "cs"), explain(f, "en")],
            target=path_label(f.get("target_path")) or None, act=[f["_act"]["key"], typo(f["_act"]["citation"]), typo(f["_act"]["title"])],
            tact=[f["_tact"]["key"], typo(f["_tact"]["citation"]), typo(f["_tact"]["title"]),
                  int(f["_tact"]["key"] in taken)] if f["_tact"] else None,
            broke=[f["_broke"]["key"], typo(f["_broke"]["citation"]), typo(f["_broke"]["title"])] if f["_broke"] else None,
            **(dict(effect=[typo(f["effect_cs"]), typo(f["effect_en"], "en")], against=f["against"], case_law=f["case_law"],
                    fix=f["fix"] and [typo(str(f["fix"]["act"])), f["fix"]["from"], f["fix"]["note"]],
                    evidence=[evidence(e) for e in f["evidence"]]) if f.get("evidence") else {}),
            **(dict(quotes=f["_quotes"], second=None if f.get("evidence") else f.get("second_reading"), second_lang=reader_lang(f.get("second_reading")),
                    no_case_law=f.get("case_law_checked") is False) if f["basis"] == "reading" else {}))
    for h, shard in shards.items():
        dump(data / f"d/{h}.json", shard)
    # 5. Acts.
    dump(data / "acts.json", [[x["key"], typo(x["citation"]), typo(clip(x["title"])), x["provs"], x["refs"],
                               len(with_faults[x["key"]]), {"amending": 1, "other": 2}.get(x["role"], 0), read_state(x)[0], read_state(x)[1], nick(x)] for x in pages])

    # Figures for the pages rendered by web/build.py (not published itself).
    featured = pick_featured(faults, summary.get("featured"))
    by_id = {f["id"]: f for f in faults}
    linked = {i for m in (rules or {}).get("modules", []) for i in m.get("findings", []) if isinstance(i, str)}
    absent = sorted(linked - set(by_id))
    if absent:
        die(f"rules.json findings not in faults.jsonl: {absent[:5]}")
    for m in (rules or {}).get("modules", []):
        act = index.find(m["act"])
        m["_act"] = [act["key"], act["citation"], act["title"], int(act["key"] in taken)] if act else [None, m["act"], "", 0]
    in_force = [x for x in acts if x["listed"]]
    operative = [f for f in faults if f["context"] == "operative"]

    def doubt(f, lang, li):
        return dict(id=f["id"], label=label(f), quote=split_quote(f, 600), kind=kind(f, li), explain=explain(f, lang), url=f["url"],
                    act=[f["_act"]["key"], typo(f["_act"]["citation"]), typo(clip(f["_act"]["title"]))], quotes=f["_quotes"],
                    second=f.get("second_reading"), second_lang=reader_lang(f.get("second_reading")),
                    no_case_law=f.get("case_law_checked") is False)
    figures = dict(
        sample=sample, snapshot=summary.get("snapshot_date") or meta.get("snapshot_date"), summary=summary,
        counts=counts, cross={f"{x}/{y}": n for (x, y), n in
                              collections.Counter((f["family"], f["basis"]) for f in faults).items()},
        operative={k: collections.Counter(f[k] for f in operative) for k in ENUMS}, reading=read and read["total"],
        doubtful={"cs": [doubt(f, "cs", 0) for f in doubtful], "en": [doubt(f, "en", 1) for f in doubtful]},
        faults=len(faults), acts=len(in_force), provisions=sum(x["provs"] for x in in_force),
        references=sum(x["refs"] for x in in_force), acts_with_faults=len(with_faults), highlighted=sum(bool(f["_span"]) for f in faults),
        precision=precision, precision_rows=precision_rows(precision), build=build, rules=rules, meta=meta,
        grave={"cs": [row(f, 0, "cs") for f in faults if f["severity"] == "high"], "en": [row(f, 1, "en") for f in faults if f["severity"] == "high"]},
        featured={"cs": [row(f, 0, "cs") for f in featured], "en": [row(f, 1, "en") for f in featured]},
        rule_rows={"cs": {i: row(by_id[i], 0, "cs") for i in linked}, "en": {i: row(by_id[i], 1, "en") for i in linked}},
        detail_shards=nd, act_shards=ACT_SHARDS)
    digest = hashlib.sha256()
    for p in ("faults.jsonl", "summary.json", "doubtful.jsonl"):
        if (results / p).exists():
            digest.update((results / p).read_bytes())
    digest.update(json.dumps(figures["reading"], sort_keys=True).encode())
    figures["version"] = digest.hexdigest()[:10]
    dump(out.parent / f"{out.name}.figures.json", figures)
    print(f"{out.relative_to(ROOT) if ROOT in out.parents else out}: {len(faults)} faults, {len(pages)} acts, "
          f"problem located in {figures['highlighted']} quotes{' [SAMPLE DATA]' if sample else ''}")


if __name__ == "__main__":
    main()
