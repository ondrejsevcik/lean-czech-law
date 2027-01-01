#!/usr/bin/env python3
"""Texts of all versions of the acts in force, to see what a cited unit said when the citation was written and where that text went.

    python3 tools/old_texts.py          build data/work/old-texts.sqlite (about a minute; find_faults.py does it when needed)

corpus.sqlite holds only the wording of the snapshot day. A fragment keeps its id from version to version while its words stay the
same, so all versions together have only some 1.5 million fragments.
"""
import collections
import functools
import mmap
import multiprocessing
import os
import re
import sqlite3
import sys
import time

import cite
import esb

PATH = os.path.join(esb.WORK, "old-texts.sqlite")
HIER, TEXT = esb.field("znění-fragment-hierarchie-hex"), esb.field("fragment-text")
CTX = {}
Version = collections.namedtuple("Version", "start end")
Track = collections.namedtuple("Track", "state key steps date reworded replaced", defaults=(None,))
"""state: here (key = where the text stands today) | gone (date = first day without it) | unknown (date = where the trail ends);
steps: [(date, key from then on)]; reworded: the last day on which other words took the place
of the text under its new number. Words replaced under the number cited are another matter: the citation then means the new ones,
but they are not the rule it was written for, so from the day `replaced` on nothing is said about where "the rule meant" went."""


# ---------------------------------------------------------------- build

def stamp(corpus):
    """What the corpus was built from; the two files must agree."""
    return "|".join(str(r[0]) for r in corpus.execute("select value from meta where key in ('snapshot_date', 'only', 'file.003', 'file.004') order by key"))


def fresh(corpus, path=PATH):
    if not os.path.exists(path):
        return False
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return db.execute("select value from meta where key='stamp'").fetchone() == (stamp(corpus),)
    except sqlite3.Error:
        return False
    finally:
        db.close()


def scan_runs(job):
    import ingest
    docs, runs = CTX["docs"], {}
    for r in esb.records(*job):
        at = docs.get(int(esb.raw_value(r, ingest.DOC)))
        eli = at and esb.get(r, ingest.F["eli"])
        if not eli:
            continue
        key = (at[0], int(esb.raw_value(r, ingest.F["frag"])), ingest.split_iri(eli)[2])
        old = runs.get(key)
        runs[key] = (old[0] | 1 << at[1], old[1]) if old else (1 << at[1], esb.get(r, HIER))
    return runs


def scan_texts(job):
    import ingest
    out = []
    with open(CTX["bitmap"], "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as bits:
        for r in esb.records(*job):
            i = int(esb.raw_value(r, ingest.F["frag"]))
            if i < len(bits) * 8 and bits[i >> 3] >> (i & 7) & 1:
                out.append((i, esb.get(r, TEXT)))
    return out


def spread(function, number, workers):
    path = esb.unpacked(number)
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        yield from pool.imap(function, [(path, lo, hi) for lo, hi in esb.split_ranges(path)])


def build(corpus, path=PATH, workers=7):
    """`corpus`: an open connection to corpus.sqlite."""
    t0 = time.time()
    acts = collections.defaultdict(list)
    for act, doc, start, end, state in corpus.execute(
            "select v.act_id, v.doc_id, v.valid_from, v.valid_to, v.state from version v join act a on a.id = v.act_id "
            "where a.status = 'in_force' and a.coll = 'sb' and a.territory != 'SR' and a.role = 'normative' and v.state in ('old', 'current', 'declared')"):
        acts[act].append((start or "", state != "declared", end or "9999-12-31", doc))
    docs, versions = {}, []
    for act, vs in acts.items():
        if any(v[1] for v in vs):
            vs = [v for v in vs if v[1]]                     # the promulgated text only where no dated version exists
        for n, (start, _, end, doc) in enumerate(sorted(vs)):
            docs[doc] = act, n
            versions.append((act, n, start, end))
    CTX["docs"], runs = docs, {}
    for part in spread(scan_runs, "003", workers):
        for k, (bits, hier) in part.items():
            runs[k] = (runs[k][0] | bits, hier) if k in runs else (bits, hier)
    size = max((k[1] for k in runs), default=0) // 8 + 1
    bits = bytearray(size)
    for _, i, _ in runs:
        bits[i >> 3] |= 1 << (i & 7)
    tmp = f"{path}.{os.getpid()}"
    CTX["bitmap"] = tmp + ".bits"
    try:
        with open(CTX["bitmap"], "wb") as f:
            f.write(bits)
        db = sqlite3.connect(tmp)
        db.executescript("pragma journal_mode=off; pragma synchronous=off; create table meta(key text primary key, value text);"
                         "create table version(act_id int, n int, start text, end text); create table text(frag_id integer primary key, text text);"
                         "create table run(act_id int, hier text, path text, frag_id int, seen text);")
        db.executemany("insert into version values (?,?,?,?)", versions)
        db.executemany("insert into run values (?,?,?,?,?)", ((a, hier, p, i, format(b, "x")) for (a, i, p), (b, hier) in sorted(runs.items())))
        for part in spread(scan_texts, "004", workers):
            db.executemany("insert or replace into text values (?,?)", part)
        db.execute("insert into meta values ('stamp', ?)", (stamp(corpus),))
        db.executescript("create index run_act on run(act_id); create index version_act on version(act_id);")
        db.commit()
        db.close()
        os.replace(tmp, path)
    finally:
        for p in (tmp, CTX["bitmap"]):
            if os.path.exists(p):
                os.unlink(p)
    print(f"old texts: {len(versions)} versions, {len(runs)} fragments, {time.time() - t0:.0f} s", file=sys.stderr)


# ---------------------------------------------------------------- read

def words(text):
    """The words of a unit without its own number, footnote marks and markup."""
    text = re.sub(r"<var>.*?</var>|<sup>.*?</sup>\)?", " ", text or "", flags=re.S)
    return tuple(re.findall(r"\w+", re.sub(r"<[^>]*>", " ", text).lower()))


def plain(text):
    """Text for a search of phrases: no markup, one space between words."""
    return re.sub(r"\s+", " ", cite.render(text)[0]).strip()


def alike(a, b):
    """Share of common words of two units (None: no such unit), 0 to 1."""
    if a == b:
        return 1.0 if a else 0.0
    if not a or not b or min(len(a), len(b)) * 5 < max(len(a), len(b)):
        return 0.0
    return 2 * sum((collections.Counter(a) & collections.Counter(b)).values()) / (len(a) + len(b))


def pairs_alike(a, b):
    """Share of common pairs of neighbouring words; stricter than `alike` for long texts."""
    return alike(tuple(zip(a, a[1:])), tuple(zip(b, b[1:])))


def term(text):
    """The term a unit defines ("portálem veřejné správy informační systém …"), as the first two words in the instrumental; else None."""
    return text[:2] if text and len(text) > 4 and re.search(r"(?:em|[íý]m|ou|mi)$", text[0]) else None


def same(a, b):
    """Is it still the same rule after a renumbering? Alike, or about the same term ("statkovým hnojivem …")."""
    return alike(a, b) >= 0.35 or a[:2] == b[:2] or len(a) < 4


class Past:
    """All versions of one act. Units are named by their citation key, as in lawdb.History."""

    def __init__(self, versions, rows):
        """versions: [(start, end)] in order; rows: [(path, set of versions as a bit mask, text)] in reading order."""
        from lawdb import History, named
        self.versions = [Version(*v) for v in versions]
        self.sections = collections.defaultdict(list)          # first element of the key -> rows
        self.rows, self.words = [], []
        for path, seen, text in rows:
            section = path.partition("/")[0]
            whole = cite.cite_key(path) if section == "poznamkypodcarou" else History.unit(path)
            self.rows.append((whole, seen, text))
            self.words.append(None)                            # filled when asked for
            if section == "poznamkypodcarou":
                continue
            for k in named(whole):
                self.sections[k[0]].append((k, seen, text))
        self.units = functools.lru_cache(4000)(self._units)

    def at(self, date):
        """Number of the version in force on a day; the first one for an earlier day."""
        return max((n for n, v in enumerate(self.versions) if v.start <= date), default=0)

    def _units(self, top, n):
        """{key: words} of one section in one version."""
        out = collections.defaultdict(list)
        for k, seen, text in self.sections.get(top, ()):
            if seen >> n & 1:
                w = words(text)
                for i in range(1, len(k) + 1):
                    out[k[:i]] += w
        return {k: tuple(v) for k, v in out.items()}

    def text(self, key, n):
        """The words of a unit in version n, None when it is not there."""
        return self.units(key[0], n).get(key)

    def start(self, key, date):
        """(version in which the meaning of a citation written on that day is read, had the unit not gone by then?)
        A unit gone by then is read as it last was; one that came later, as it first was. (None, False) when no version has it."""
        n = self.at(date)
        if self.text(key, n) is not None:
            return n, True
        there = [m for m in range(len(self.versions)) if self.text(key, m) is not None]
        before = [m for m in there if m < n]
        return (before[-1] if before else there[0] if there else None), not before

    def track(self, key, n, history):
        """Follow the text of a unit from version n to the last one."""
        steps, now, reworded, replaced = [], self.text(key, n), None, None
        if now is None:
            return Track("unknown", None, steps, None, None)
        for m in range(n + 1, len(self.versions)):
            date, new = self.versions[m].start, self.units(key[0], m)
            there = new.get(key)
            if there == now:
                continue
            state, goes = self.step(key, now, there, m, date, history)
            if state != "here":
                if any(alike(now, self.text(key, k)) >= 0.9 for k in range(m + 1, len(self.versions))):
                    continue                               # a version with only a part of the act, or a repeal taken back
                return Track(state, None, steps, date, reworded, replaced)
            if goes != key:
                steps.append((date, goes))
                if not same(now, self.text(goes, m)):
                    reworded = date
            elif steps and alike(now, there) < (0.25 if len(now) >= 8 else 0.7):
                reworded = date
            elif not steps and len(now) >= 8 and now[:2] != there[:2] and alike(now, there) < 0.35 and pairs_alike(now, there) < 0.15:
                replaced = date
            key, now = goes, self.text(goes, m)
        return Track("here", key, steps, None, reworded, replaced)

    def step(self, key, now, there, m, date, history):
        """Where is the text `now` of unit `key` in version m? `there`: the text under the same number in that version."""
        dead = there is not None and (not there or len(there) < 3 and there[0].startswith(("zruš", "vypušt")))
        here = 0 if there is None or dead else alike(now, there)
        said, _ = history.step(key, date)
        if said != key:                                        # the consolidation data name the new number
            text = self.text(said, m)
            like = alike(now, text)
            other = bool(text) and like < 0.35 and len(now) >= 6 and now[:2] != text[:2] and alike(self.text(said, m - 1), text) >= 0.6
            if text and not other and (like >= 0.35 or like >= here or len(now) < 4):   # `other`: the rule that had this number before
                return "here", said
        rows = [r for r in history.removed.get(date, ()) if r[0] == key]
        left = any(r[1] == "ZRUSCAST" for r in rows) or any(r[1] == "ZRUSCAST" and len(r[0]) < len(key) and key[:len(r[0])] == r[0] for r in history.removed.get(date, ()))
        off = left or key in history.lost.get(date, ())       # the old unit is repealed, or has no counterpart of the same number
        if here >= 0.95 or here >= 0.5 and not off:
            return "here", key
        score, best = self.best(key, now, m)
        if best is not None and best != key and score >= (0.6 if here < 0.5 else 0.9) and score > here + 0.1:
            return "here", best
        if here >= 0.5:
            return "here", key
        if now[:2] != (there or ())[:2]:
            goes = self.defined(key, now, m)
            if goes:
                return "here", goes
        if left and score < 0.4 or there is None and score < 0.3 and len(now) >= 6:
            own = {r[1] for r in rows} == {"ZRUSCAST"}         # "odstavec 3 se zrušuje"
            return ("unknown" if self.term_elsewhere(now, m) or not own and len(now) >= 6 and self.elsewhere(key, now, m) else "gone"), None
        if there is not None and not dead and not off:
            return "here", key                                 # worded anew under the same number
        return "unknown", None

    def best(self, key, now, m):
        """The unit of version m whose text is closest: (likeness, key). None when an old neighbour fits that place as well,
        or two places fit equally."""
        kind, old, new = key[-1].partition("_")[0], self.units(key[0], m - 1), self.units(key[0], m)
        up = key[:-1]
        if up in new and not any(k[:-1] == up and k[-1].startswith(kind + "_") for k in new) and alike(now, new[up]) >= 0.5:
            return alike(now, new[up]), up                     # the last paragraph left loses its number: § 11 odst. 1 is now § 11
        score = sorted(((alike(now, t), k) for k, t in new.items() if k[-1].partition("_")[0] == kind), key=lambda x: (-x[0], abs(len(x[1]) - len(key)), x[1]))
        if (not score or score[0][0] < 0.6) and len(now) >= 6:  # the same words in another section
            for top in self.sections:
                if top != key[0]:
                    score += [(x, k) for k, t in self.fresh(top, kind, m) for x in [alike(now, t)]
                              if x >= 0.7 and (x >= 0.92 or len(k) < 2 or len(key) < 2 or alike(old.get(up), self.text(k[:-1], m)) >= 0.35)]
            score.sort(key=lambda x: -x[0])
        if not score or score[0][0] == 0:
            return 0, None
        top, place = score[0]
        if len(score) > 1 and score[1][0] > top - 0.05 and len(score[1][1]) == len(place):
            return top, None
        text = self.text(place, m)
        if len(key) == 1 and now[:2] != text[:2] and pairs_alike(now, text) < 0.75:
            return top, None                               # two whole sections share many words without being the same rule
        if place in old and old[place][:5] == text[:5] and now[:3] != text[:3]:
            return top, None                               # the unit that had this number before, now with the closing words of the list
        rival = max((alike(t, text) for k, t in old.items() if k != key and k[-1].partition("_")[0] == kind and len(k) == len(key)), default=0)
        return (top, None) if rival > top + 0.02 else (top, place)

    def elsewhere(self, key, now, m):
        """Did something similar, or a definition of the same term, appear elsewhere on that day? Then the unit cannot be called repealed."""
        return self.term_elsewhere(now, m) or any(alike(now, t) >= 0.5 for top in self.sections if top != key[0] for _, t in self.fresh(top, key[-1].partition("_")[0], m))

    def term_elsewhere(self, now, m):
        return term(now) is not None and any(t[:2] == now[:2] for top in self.sections for kind in ("odst", "pism") for _, t in self.fresh(top, kind, m))

    def defined(self, key, now, m):
        """The unit beside `key` that begins with the same three words ("příležitostná osobní silniční doprava …") and shares some of
        the rest: a definition worded anew and moved. None when there are more of them."""
        kind, old, new = key[-1].partition("_")[0], self.units(key[0], m - 1), self.units(key[0], m)
        place = lambda units: [k for k, t in units.items() if k[:-1] == key[:-1] and k[-1].startswith(kind + "_") and t[:3] == now[:3]]
        found = place(new)
        return found[0] if len(now) >= 6 and len(found) == 1 and place(old) == [key] and alike(now, new[found[0]]) >= 0.3 else None

    def fresh(self, top, kind, m):
        """Units of a section whose text was not there, under that number, in the version before."""
        if top.partition("_")[0] not in ("par", "cl", "priloha"):
            return
        was = self.units(top, m - 1)
        for k, t in self.units(top, m).items():
            if k[-1].partition("_")[0] == kind and was.get(k) != t and alike(was.get(k), t) < 0.5:
                yield k, t

    def written(self, phrase, whole):
        """Number of the first version in which a provision like `whole` contains the phrase; None when there is none.
        A version where a provision still closer to `whole` lacks the phrase does not count: that one is the citing provision."""
        phrase, whole, first = re.sub(r"\s+", " ", phrase).strip(), words(whole), None
        rare = max(re.findall(r"\w+", phrase) or [""], key=len)
        for i, (_, seen, text) in enumerate(self.rows):
            n = (seen & -seen).bit_length() - 1
            if (first is None or n < first) and rare in (text or ""):
                like = alike(self.row_words(i), whole)
                if like < 0.5 or phrase not in plain(text):
                    continue
                if like < 0.9:
                    for j, (_, other, t) in enumerate(self.rows):
                        if other & seen and alike(self.row_words(j), whole) > like + 0.02 and phrase not in plain(t):
                            seen &= ~other
                    if not seen:
                        continue
                    n = (seen & -seen).bit_length() - 1
                first = n if first is None else min(first, n)
        return first

    def row_words(self, i):
        if self.words[i] is None:
            self.words[i] = words(self.rows[i][2])
        return self.words[i]


class OldTexts:
    def __init__(self, path=PATH):
        self.path, self.db = path, None
        self.act = functools.lru_cache(60)(self._act)

    def open(self):
        self.db = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)

    def _act(self, act_id):
        """Past of an act, or None when its versions are not loaded."""
        if self.db is None:
            self.open()
        versions = self.db.execute("select start, end from version where act_id=? order by n", (act_id,)).fetchall()
        if not versions:
            return None
        rows = self.db.execute("select path, seen, text from run left join text using(frag_id) where act_id=? order by hier", (act_id,))
        return Past(versions, [(p, int(seen, 16), t) for p, seen, t in rows])


if __name__ == "__main__":
    import lawdb
    build(sqlite3.connect(f"file:{lawdb.DB}?mode=ro", uri=True))
