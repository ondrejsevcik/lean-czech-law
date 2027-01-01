"""Read-only view of data/work/corpus.sqlite for the fault stage: acts, units in force, their history, amendments."""
import collections
import datetime
import functools
import os
import re
import sqlite3

import old_texts
from cite import cite_key, stem

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data/work/corpus.sqlite")
DEAD = re.compile(r"\(?\s*(?:zrušen[aoy]?|vypuštěn[aoy]?)\s*\)?\.?", re.I)
Act = collections.namedtuple("Act", "id eli citation year number title kind status role version_eli coll title_cit title_short "
                             "repealed_on valid_from version_from never_effective territory nature")


def next_day(date):
    try:
        return (datetime.date.fromisoformat(date) + datetime.timedelta(1)).isoformat()
    except (TypeError, ValueError):
        return None


def distance(a, b):
    """Edit distance of two short strings."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        new = [i]
        for j, y in enumerate(b, 1):
            new.append(min(new[-1] + 1, row[j] + 1, row[j - 1] + (x != y)))
        row = new
    return row[-1]


def version_date(eli):
    """'eli/cz/sb/2005/435/2009-01-01' -> '2009-01-01'; the promulgated text ('0000-00-00') -> '' """
    d = (eli or "").rpartition("/")[2]
    return d if re.fullmatch(r"\d{4}-\d\d-\d\d", d) and d > "0001" else ""


def named(key):
    """The key and, where e-Sbirka files a section under another one ("par_2/par_7") or under the letter of a heading ("pism_a/par_4"),
    also the key it is cited by."""
    kinds = [s.partition("_")[0] for s in key]
    over = lambda i: {kinds[i]} if kinds[0] == "priloha" else {kinds[i], "odst", "pism", "bod"}
    inner = max((i for i in range(1, len(key)) if kinds[i] in ("par", "cl") and over(i) & set(kinds[:i])), default=0)
    return [k for k in (key, key[inner:] if inner else ()) if k]


class History:
    """What happened to the units of one act. Units are named by their citation key (see cite.cite_key)."""

    def __init__(self, db, act_id, snapshot):
        self.snapshot = snapshot
        self.first, self.last = {}, {}
        for path, first, last in db.execute("select path, first_seen, last_seen from old_prov where act_id=?", (act_id,)):
            for k in named(cite_key(path)):
                self.first[k] = min(first or "9", self.first.get(k, "9"))
                self.last[k] = max(last or "", self.last.get(k, ""))
        self.moves = collections.defaultdict(dict)       # date -> {old key: (new key, amending act)}
        self.removed = collections.defaultdict(list)     # date -> [(key, instruction, amending act)]
        self.lost = collections.defaultdict(set)         # date -> keys whose old text has no counterpart in the new version
        self.changed = {}                                # key -> last date its text was touched
        clash = set()
        self.touched = set()                             # every unit any amendment names
        self.anew = collections.defaultdict(set)         # section or article -> dates on which it was written anew as a whole ("§ 20 zní")
        for date, instr, novel, src, tgt in db.execute(
                "select effective_from, instr, novel_act, src_path, tgt_path from amend where tgt_act=?", (act_id,)):
            a, b = self.unit(src), self.unit(tgt)
            self.touched.update((*named(a), *named(b)))
            if date and a and a == b and instr == "UPRAVUJE" and a[-1].startswith(("par_", "cl_")) and "/frag" not in src + tgt:
                self.anew[a].add(date)
            if not date or date > snapshot:
                continue
            if a:
                self.removed[date].append((a, instr, novel))
                if not b:
                    self.lost[date].add(a)
            if b and date > self.changed.get(b, ""):
                self.changed[b] = date
            if a and b and a != b and not (src or "").rpartition("/")[2].startswith("frag") \
                    and not (tgt or "").rpartition("/")[2].startswith("frag"):
                old = self.moves[date].get(a)
                if old and old[0] != b:
                    clash.add((date, a))
                self.moves[date][a] = (b, novel)
        for date, a in clash:                            # split into two units: no single successor
            self.moves[date].pop(a, None)
        self.dates = sorted(d for d, m in self.moves.items() if m)

    @staticmethod
    def unit(path):
        return cite_key("/".join(s for s in (path or "").split("/") if not s.startswith("frag")))

    def step(self, key, date):
        """The key after the renumbering on that date: (key, amending act or None)."""
        table = self.moves[date]
        for n in range(len(key), 0, -1):
            hit = table.get(key[:n])
            if hit:
                return hit[0] + key[n:], hit[1]
        return key, None

    def follow(self, key, after):
        """Follow renumberings later than a date: [(date, amending act, new key), ...].
        None when the unit was rewritten on the way and the data does not say what became of it."""
        out = []
        for date in sorted({*self.dates, *self.lost}):
            if date > after:
                if key in self.lost[date] and key not in self.moves[date]:
                    return None
                new, novel = self.step(key, date)
                if new != key:
                    out.append((date, novel, new))
                    key = new
        return out

    def rewritten(self, key, after):
        """Was the section around the unit written anew after that date? Its paragraphs then have no known successor."""
        return any(after < d <= self.snapshot for n in range(1, len(key)) for d in self.anew.get(key[:n], ()))

    def remover(self, key):
        """(date, amending act) that ended a unit which is gone, or (date, None) when the data does not say."""
        last = self.last.get(key)
        date = next_day(last) if last else None
        if not date:
            return None, None
        rows = [r for r in self.removed.get(date, ()) if r[0][:len(key)] == key or key[:len(r[0])] == r[0]]
        exact = {r[2] for r in rows if r[0] == key}
        above = {r[2] for r in rows if len(r[0]) < len(key) and r[1] == "ZRUSCAST"}
        inner = {r[2] for r in rows if len(r[0]) > len(key) and r[1] == "ZRUSCAST"}
        for group in (exact, above, inner):
            if len(group) == 1:
                return date, group.pop()
            if group:
                return date, None
        return date, None

    def last_change(self, key):
        """Last date on which the unit, something in it, or a unit around it was amended."""
        return max((d for k, d in self.changed.items() if k[:len(key)] == key or key[:len(k)] == k), default="")


class Units:
    """Units of one act in the version in force."""

    def __init__(self, db, act_id):
        self.keys = collections.defaultdict(list)
        self.dead = set()
        self.loose = collections.Counter()               # unnumbered paragraphs directly under a unit
        self.below = collections.defaultdict(set)        # first element -> keys
        annex = {}                                       # path of an annex -> the number printed on it
        for path, kind, ftype, text in db.execute(
                "select path, kind, ftype, case when length(text) < 60 or kind = 'priloha' then text else 'x' end from prov where act_id=? order by ord", (act_id,)):
            if kind == "frag":
                if ftype and ftype.startswith(("Odstavec", "Obecny", "Pokracovani")):
                    self.loose[cite_key(path.rpartition("/")[0])] += 1
                continue
            k = cite_key(path)
            if k:
                self.keys[k].append(path)
                self.below[k[0]].add(k)
                if k[0].startswith("cl_") and len(k) > 1 and k[1].startswith("par_"):
                    self.keys[k[1:]].append(path)        # old acts: "čl. I § 48", cited as "§ 48"
                    self.below[k[1]].add(k[1:])
                for cited in named(k)[1:]:               # e-Sbirka files § 42b of Act 13/1997 under § 41b; it is cited as "§ 42b"
                    self.keys[cited].append(path)
                    self.below[cited[0]].add(cited)
                if kind == "priloha":
                    m = re.search(r"Příloha\s+č\.\s*(\d+[a-z]?)", re.sub("<[^>]*>", "", text or ""))
                    if m and k == (path.split("/")[-1].partition(":")[0],) and k[0] != f"priloha_{m[1]}":
                        annex[path] = f"priloha_{m[1]}"
                if k[0].startswith("priloha_") and len(k) > 1 and k[1].startswith("cl_"):
                    self.keys[k[1:]].append(path)        # a treaty or rules in an annex, cited by their articles
                    self.below[k[1]].add(k[1:])
                if kind == "priloha" and len(k) > 1:     # an annex filed by mistake under the one before it
                    self.keys[k[-1:]].append(path)
                    self.below[k[-1]].add(k[-1:])
                if path.startswith("prilohy/priloha_"):
                    printed = annex.get("/".join(path.split("/")[:2]))
                    if printed:                          # e-Sbirka calls it priloha_0:3, the text "Příloha č. 3"
                        alias = (printed,) + k[1:]
                        self.keys[alias].append(path)
                        self.below[alias[0]].add(alias)
                if text and DEAD.fullmatch(re.sub(r"^<var>.*?</var>|<[^>]*>", "", text).strip()):
                    self.dead.add(k)

    def __contains__(self, key):
        return key in self.keys

    def near(self, key):
        """Why a citation that finds nothing may still be understood: ('skipped', key) when it leaves out a level,
        ('extra', key) when it names a level the unit does not have, ('unnumbered', key) for paragraphs without numbers."""
        top = self.below.get(key[0], ())
        if len(key) > 1 and any(len(k) == len(key) + 1 and k[-1] == key[-1] and k[:len(key) - 1] == key[:-1] and
                                k[-2].startswith("pism_") and key[-1].startswith("pism_") for k in top):
            return "unnumbered", key[:-1]                # e-Sbirka nests "zk)" under "z)"
        longer = [k for k in top if len(k) == len(key) + 1 and any(k[:i] + k[i + 1:] == key for i in range(1, len(k)))]
        if longer:
            return "skipped", sorted(longer)
        for i in range(1, len(key)):
            if key[i].startswith("odst_"):
                n = re.sub(r"\D", "", key[i])
                up = key[:i]
                if up in self.keys and not any(k[:i] == up and len(k) > i and k[i].startswith("odst_") for k in top):
                    if self.loose[up] >= max(2, int(n or 0)):
                        return "unnumbered", up
                    shorter = up + key[i + 1:]
                    if shorter in self.keys and n == "1":
                        return "extra", shorter
        return None, None


class Law:
    def __init__(self, path=DB):
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.db.execute("pragma mmap_size=3000000000")
        self.snapshot = self.db.execute("select value from meta where key='snapshot_date'").fetchone()[0]
        cols = ", ".join(Act._fields)
        self.acts = {r[0]: Act(*r) for r in self.db.execute(f"select {cols} from act")}
        self.by_citation = {}
        for a in self.acts.values():
            self.by_citation.setdefault(a.citation, a.id)
        # names of acts in force, to see whether "zákon o účetnictví" can mean a current act
        self.names = collections.defaultdict(set)
        for a in self.acts.values():
            if a.status == "in_force" and a.role == "normative":
                for t in (a.title_cit, a.title_short, a.title):
                    if t:
                        self.names[stem(re.sub(r"^\W*(?:zákon|vyhláška|nařízení vlády)\s+(?:č\.\s*\S+\s+Sb\.,?\s*)?", "", t, flags=re.I))].add(a.id)
                        first = re.match(r"((?:Zákon |zákon )?o [^,()]+?) a (?!o )", t)      # "o zbraních a střelivu", said "o zbraních"
                        if first and a.kind == "ZAKON":
                            self.names[stem(re.sub(r"^[Zz]ákon ", "", first[1]))].add(a.id)
                        short = re.sub(r"\s+(?:a o změn|a o doplněn|a změn|a o některých|\().*", "", t)
                        self.names[stem(re.sub(r"^\W*(?:zákon|vyhláška|nařízení vlády)\s+(?:č\.\s*\S+\s+Sb\.,?\s*)?", "", short, flags=re.I))].add(a.id)
                for m in re.finditer(r"\(((?:\w+ ){0,3}\w*(?:zákon|řád|zákoník))\)", a.title or ""):
                    self.names[stem(m[1])].add(a.id)
        self.history = functools.lru_cache(400)(lambda i: History(self.db, i, self.snapshot))
        self.units = functools.lru_cache(400)(lambda i: Units(self.db, i))
        self.old = old_texts.OldTexts() if old_texts.fresh(self.db) else None

        self.numbers = collections.defaultdict(list)     # "262" -> acts with that number, for misprints
        for a in self.acts.values():
            if a.coll == "sb" and a.year:
                self.numbers[a.year].append(a)
                self.numbers[a.number].append(a)

    def meant(self, citation, words):
        """The act a misprinted number probably stands for: same year or same number, one or two digits off, and a
        title with the words the text gives. None unless exactly one act fits best."""
        from fault_scan import content_words
        num, _, year = citation.partition("/")
        year = int(year[:4])
        best = []
        for a in {a.id: a for a in self.numbers.get(year, []) + self.numbers.get(num, [])}.values():
            if a.citation == citation or a.year != year and abs(a.year - year) > 12 and str(a.year)[2:] != str(year)[2:]:
                continue
            if a.year == year and distance(a.number, num) > 1 and sorted(a.number) != sorted(num):
                continue
            hit = len(words & set(content_words((a.title or "") + " " + (a.title_cit or ""))))
            if hit >= 2 and hit >= 0.6 * len(words):
                best.append((hit, a.id))
        best.sort(reverse=True)
        return best[0][1] if best and (len(best) == 1 or best[0][0] > best[1][0]) else None

    def past(self, act_id):
        """All versions of an act (old_texts.Past), None when they are not loaded."""
        return self.old.act(act_id) if self.old else None

    def text(self, act_id, key):
        """Raw text of a unit with everything below it."""
        paths = self.units(act_id).keys.get(key)
        if not paths:
            return ""
        return " ".join(r[0] or "" for r in self.db.execute("select text from prov where act_id=? and (path=? or path between ? and ?)",
                                                            (act_id, paths[0], paths[0] + "/", paths[0] + "0")))

    def printed_inside(self, act_id, key):
        """Is the designation printed in the text of the unit above although e-Sbirka made no unit of it (tables)?"""
        kind, _, n = key[-1].partition("_")
        rx = {"pism": rf"(?:^|[>|\n;,:]\s*){n}\)", "odst": rf"(?:^|[>|\n“”.]\s*)\({n}\)", "bod": rf"(?:^|[>|\n]\s*){n}\.(?!\d)"}.get(kind)
        up = key[:-1]
        paths = self.units(act_id).keys.get(up)
        if not rx or not paths:
            return False
        rows = self.db.execute("select path, kind, text from prov where act_id=? and (path=? or path between ? and ?)", (act_id, paths[0], paths[0] + "/", paths[0] + "0"))
        return any(re.search(rx, (text or "").strip()) for path, k, text in rows if k == "frag" and History.unit(path) == History.unit(paths[0]) or path == paths[0])

    def reopen(self, path=DB):
        """A forked worker needs its own connection."""
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.db.execute("pragma mmap_size=3000000000")
        if self.old:
            self.old.db = None

    def url(self, act, anchor=None):
        v = (act.version_eli or act.eli).replace("eli/cz/", "", 1)
        return f"https://e-sbirka.gov.cz/{v}" + (f"#{anchor}" if anchor else "")
