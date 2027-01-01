"""Scan one act: references (linked and unlinked), numbering, wording, outdated names.

`scan(law, act)` returns plain dictionaries: fault candidates, text references that e-Sbirka did not link, and counters.
Everything that is not certain is counted under `skip:*`, not reported.
"""
import collections
import json
import os
import re

import cite
import old_texts
import wording
from cite import cite_key, segs_key
from lawdb import DEAD, ROOT, version_date

ROW = collections.namedtuple("ROW", "id parent ord path anchor kind label text ftype section eff num")
REF = collections.namedtuple("REF", "id src tgt_act tgt_path tgt_prov rtype citation odkaz tgt_eli how")
REVIEWED = json.load(open(os.path.join(ROOT, "tools/reviewed.json"), encoding="utf-8"))
WANTED = {"INTUSTAN", "JINEUSTAN", "JINYPRED"}

# ---------------------------------------------------------------- context

H_TRANS = re.compile(r"přechodn", re.I)
H_REPEAL = re.compile(r"zrušovac|zrušen[íéý]\b|zrušuj", re.I)
H_AMEND = re.compile(r"^(?:změna|změny|novela)\b.*\b(?:zákon|vyhlášk|nařízen|řádu|předpis)", re.I)
T_AS_OF = re.compile(r"(?:ve|v) znění (?:\w+ ){0,2}(?:účinn|platn)\w+\s+(?:(?:ke?|do|před|přede|od|v|ve)\b)|v(?:e)? znění (?:účinném|platném)|účinn\w+ (?:do|před|přede) (?:dn|\d)|ve znění platném", re.I)
T_TRANS = re.compile(
    r"\bdosavadní\w*|\bdosud\b|\bpřede?\s+(?:dnem\s+)?(?:nabytí\w*\s+)?účinnost\w*|\bpřed (?:nabytím|účinností)|\bpřede dnem\b|\b(?:do|ke|ode|od) dne nabytí účinnosti|"
    r"\bdnem (?:nabytí )?účinnosti|\bke dni (?:nabytí )?účinnosti|\bdříve(?:jš\w+)?\b|\bpůvodní\w*|\bbývalé\w*|\bzanik\w+|\bzánik\w*|\bpřecház\w+ (?:na|z)\b|\bpřešl\w+|\bpo dobu\b.{0,40}\bod účinnosti|"
    r"\bdnem \d+\. ?\w+ \d{4}|\bpřed(?:e dnem)? \d+\. ?\w+ (?:19|20)\d\d|\bdo \d+\. ?\w+ (?:19|20)\d\d|\bdo konce roku \d{4}|\bpoprvé\b|\bnaposledy\b|\bpřed rokem\b|"
    r"\bzahájen\w+ (?:před|podle)|\bvydan\w+ (?:před|podle|na základě)|\b(?:byl|byla|bylo|byli|byly)\b[^.;]{0,60}\bpodle\b|\bpodle\b[^.;]{0,120}\b(?:byl|byla|bylo|byli|byly|vznikl\w*|nabyl\w*)\b|"
    r"\bkter\w+ (?:byl|byla|bylo|byli|byly)\b|\buzavřen\w+ podle|\bpřiznan\w+|\bschválen\w+ podle|\budělen\w+ podle|\bzřízen\w+ (?:podle|zákonem|usnesením)|\bpřípadech uvedených v dřívějších|\bpovažuj\w+ se\b", re.I)
T_REPEAL = re.compile(r"\bzrušuj\w+|\bse ruší\b|\bruší se\b|\bpozbýv\w+ platnosti|\bpozbýv\w+ účinnosti|\bzrušen[aoy]?\b|\bnepoužij\w+|\bnepoužívá", re.I)
T_AMEND = re.compile(r"(?:\bse (?:mění|doplňuj\w+)[^.;]{0,60}(?:takto|následovně)\s*:?\s*$)|\bse mění a doplňuje|\bmění se a doplňuje|\bse nahrazuj\w+ (?:slov|text|číslo)|\bvkládá se\b|\bse vkládá\b|\bzní:\s*$|\bse zrušuj\w+ slova", re.I)
L_REPEAL = re.compile(r"(?:neplatí tyto|zrušuj\w+ se|se zrušuj\w+|ruší se|se ruší|pozbýv\w+ (?:platnosti|účinnosti))[^.;]{0,300}$", re.I)
T_WORDS = re.compile(r"\bse dosavadní\w* [^.;]{0,60}označuj|\bdosavadní\w* [^.;]{0,60}\bse označuj|\bslov\w*\s*„[^“]*“.{0,80}\b(?:vkláda|nahrazu|zrušu|doplňu)\w+|\b(?:vkláda|nahrazu|zrušu|doplňu)\w+.{0,60}\bslov\w*\s*„", re.S)
T_PAST = re.compile(r"\bv letech (?:19|20)\d\d|\bv roce (?:19|20)\d\d|\bza rok (?:19|20)\d\d|\bpro rok (?:19|20)\d\d|\bna rok (?:19|20)\d\d|\bv obdob\w+ (?:od|let|roku|před)|\bod \d+\. ?\w+ 19\d\d|\bdo \d+\. ?\w+ 19\d\d", re.I)

A_YEAR = re.compile(r"\b(?:pro|v|na|za|do|od)\s+(?:rok\w*|let\w*|období|škol\w+ rok\w*|prvním? pololetí|konce roku|kalendářní\w* rok\w*|roce)\D{0,25}((?:19|20)\d\d)|\b(?:roku|roce|let|letech|rok)\s+((?:19|20)\d\d)|(?:pololetí|čtvrtletí|období)\D{0,12}((?:19|20)\d\d)|dne \d+\. ?\w+ ((?:19|20)\d\d)", re.I)
A_ONCE = re.compile(r"rehabilitac|odčinění|restituc|zmírnění (?:následků|některých)|odškodn|úpravě vlastnických vztahů k|transformac|privatizac|převodu? majetku státu|o podmínkách převodu|mimořádn\w+ odměn|převedení specializac|státní\w* rozpočt\w* (?:republiky |české )?.{0,60}(?:19|20)\d\d|dluhopisov\w+ program|vyhlášen\w* voleb|o prodloužení|(?<! a )o zrušení\b|kter\w+ se (?:zrušuj|ruší)\w*|o některých opatřeních souvisejících se zrušením|"
                    r"(?<! a )(?:o jednorázov|o přechodu |o převodu |o zániku |o rozdělení)|o nabytí účinnosti|o přechodn|o zvýšení (?:důchod|starob|invalid|příplat|částek)|o úpravě náhrady za ztrátu|(?<! a )(?<!, )o změn|(?<! a )o opatřeních souvisejících|poskytnutí (?:jednorázov|mimořádn)|povodní|povodněmi", re.I)


def act_is_historical(a, snapshot):
    """Acts that spoke once, about a time that is over, or that have not been touched since the end of communist rule."""
    title = a.title or ""
    if a.citation in REVIEWED["one_off_acts"]:
        return "one-off (read)"
    years = [int(next(g for g in m.groups() if g)) for m in A_YEAR.finditer(title)]
    if years and max(years) < int(snapshot[:4]) - 1:
        return "past period"
    if A_ONCE.search(title):
        return "one-off"
    if (a.valid_from or "") < "1990-01-01" and version_date(a.version_eli) < "1993-01-01":
        return "unamended since before 1993"
    return None


def contexts(a, rows, snapshot):
    """{row id: context} from sections, headings and official blocks."""
    base = {"norma": "operative", "zaver": "transitional", "novela": "amending", "ppc": "footnote", "prilohy": "annex",
            "prefix": "historical", "postfix": "historical"}
    past = act_is_historical(a, snapshot) if a.role == "normative" else "other"
    ctx, group = {}, {}
    for r in rows:
        c = ctx.get(r.parent) or base.get(r.section, "operative")
        g = group.get(r.parent)
        if g and c in ("operative", "annex"):
            c = g
        text = r.text or ""
        if r.ftype and r.ftype.startswith("Nadpis") and len(text) < 300 and r.section != "prilohy":
            new = "transitional" if H_TRANS.search(text) else "amending" if H_REPEAL.search(text) or H_AMEND.search(text) else None
            if r.ftype == "Nadpis_nad":
                group[r.parent] = new
            elif new and ctx.get(r.parent) in ("operative", "amending", None):
                ctx[r.parent] = new
                c = new
        elif r.ftype == "Block_Prechodne_Ustanoveni_Nov":
            c = "transitional"
        elif r.ftype in ("Block_Zrusovaci_Ustanoveni", "Block_Citace"):
            c = "amending"
        elif r.ftype == "Block_Ucinnostni_Ustanoveni":
            c = "transitional"
        elif c in ("operative", "annex") and len(text) < 1500 and (r.kind != "frag" and T_AMEND.search(text[-400:]) or L_REPEAL.search(text[-420:])):
            c = "amending"
        ctx[r.id] = c
    if past:
        for k in ctx:
            ctx[k] = "historical"
    return ctx, past


def local_context(ctx, sentence):
    """Refine the context of a unit by the words of the sentence. as_of/past are deliberate uses of old law."""
    if ctx in ("operative", "annex", "footnote", "unused"):
        if ctx == "unused":
            return ctx
        if T_AS_OF.search(sentence):
            return "as_of"
        if T_REPEAL.search(sentence) or T_WORDS.search(sentence):
            return "amending"
        if T_TRANS.search(sentence):
            return "transitional"
        if T_PAST.search(sentence):
            return "historical"
    return ctx


# ---------------------------------------------------------------- references

IN_TITLE = re.compile(r"(?:\b(?:kter\w+|jímž|jimiž|jíž) se (?:mění|doplňuj\w+|zrušuj\w+|provád\w+|upravuj\w+|vyhlašuj\w+|vydáv\w+|stanov\w+)|\bo změně|\ba o změně|\bo změnách|\bk provedení|\bo doplnění|\ba doplnění|\ba (?:některé )?další (?:souvisejíc\w+ )?zákony)\b[^;]{0,400}$", re.I)
CHAIN = re.compile(r"\b(?:ve znění|v znění|změněn\w*|doplněn\w*|pozměněn\w*|novelizovan\w*)\b((?:(?!ve znění)[^;„“])*)$", re.I)
CHAIN_WORD = re.compile(r"\s+|[,()§.]|\d+/\d{2,4}|\[pozn[^\]]*\]|č\.|čl\.|Sb|m\. s|Ú\. l|\b(?:zákon\w*|zákonn\w+|opatření\w*|nařízení\w*|vlády|vládní\w*|vyhláš\w+|a|i|ve|v|znění|nálezu|nálezem|nálezů|Ústavního|soudu|vyhlášen\w+|pod|předpis\w*|pozdějších|předsednictva|České|národní|rady|Federálního|shromáždění|"
                        r"ČNR|Senátu|ústavní\w*|dekret\w*|sdělení\w*|usnesení|Poslanecké|sněmovny|Parlamentu|I+|úplného|redakční\w*|oprav\w*|tiskov\w*|chyb\w*|odst|písm|ministerstva|Ministerstva|\w+)\b", re.I)
GENERIC = re.compile(r"upravujíc|zvláštní|jin(?:ý|ého|ém|ých|ému)\b|předpis|uveden|prováděc|příslušn|\btent|\btoho|\btéto|\btomuto|\btéhož|\bnímž|\bkter", re.I)
BARE = {("zákon",), ("vyhlášk",), ("nařízen",), ("řád",), ("dekret",), ("ústavn", "zákon"), ("nařízen", "vlád"), ("vyhlášc",), ("zákonem",), ("zákoník",), ("předpis",), ("nařízením",)}


FOREIGN_UNIT = re.compile(r"\b(?:kapitol|oddíl|příloh|příloz|tabul|článk|čl\.|směrnic|hlav[aouy]\b|část[ií]? )", re.I)


def in_chain(before):
    m = CHAIN.search(before)
    if not m:
        return False
    rest = m[1]
    # only act names may stand between "ve znění" and the reference
    return not re.search(r"\b(?:podle|podl|se|je|jsou|nebo|v souladu|jde|§)\b", rest) and "§" not in rest


def is_name_of(key, act):
    """Do the words name this act in full: its title, or the short title in brackets? Links sometimes cover only
    the beginning of a name ("zákon o správě" + "voleb")."""
    names = [act.title_cit or "", act.title_short or "", *re.findall(r"\(([^()]+)\)", act.title or "")]
    for n in names:
        k = cite.stem(re.sub(r"\s+(?:a o změně|a o změnách|a o doplnění)\b.*", "", n))
        if k and (key == k or key[1:] == k or key == k[1:]):
            return True
    return False


def same_name(law, text, target, but=None):
    """Is there an act in force with the name used in the text, other than the target?"""
    key = cite.stem(re.sub(r"\b(?:č\.\s*\S+\s*(?:Sb\.)?,?)", "", text))
    for k in (key, key[1:] if key and key[0] in ("zákon", "vyhlášk", "nařízen") else key):
        for n in range(len(k), 1 if len(k) > 1 else 0, -1):
            if law.names.get(k[:n], set()) - {but}:
                return True
    return bool(law.names.get(cite.stem(target.title_cit or ""), set()) - {but})


def abbreviations(law, a, rows, links_of, refs):
    """{stem of a name: act id} for names this act defines, '(dále jen „vodní zákon“)', and names e-Sbirka linked."""
    found = collections.defaultdict(set)
    for r in rows:
        for x in refs.get(r.id, ()):
            if x.rtype == "JINYPRED" and x.tgt_act and x.citation and not re.search(r"\d", x.citation):
                k = cite.stem(re.sub("<[^>]*>", "", x.citation))
                if k and re.search(cite.ACT_WORD, x.citation, re.I) and not GENERIC.search(x.citation):
                    found[k].add(x.tgt_act)
        if not r.text or "dále" not in r.text:
            continue
        text, _ = links_of(r)
        for m in re.finditer(r"\((?:dále|v dalším textu)\s+(?:též\s+)?(?:jen|jako|pouze)?\s*„([^“”]{3,80})[“”]", text):
            k = cite.stem(m[1])
            if not k or not re.search(cite.ACT_WORD, m[1], re.I):
                continue
            a0, _ = cite.clause(text, m.start(), m.start())
            chunk = text[max(a0, m.start() - 900):m.start()]
            named = set()
            for x in cite.NUMBERED.finditer(chunk):
                if not in_chain(chunk[:x.start()]) and not IN_TITLE.search(chunk[:x.start()][-300:]):
                    named.add(law.by_citation.get(cite.act_number(x)))
            if len(k) > 1:
                named = {i for i in named if i and set(k) <= set(cite.stem((law.acts[i].title or "") + " zákon vyhláška nařízení"))}
            if len(named) == 1 and None not in named:
                found[k] |= named
            elif named and k not in found:
                found[k] |= {None, 0}
    return {k: next(iter(v)) for k, v in found.items() if len(v) == 1 and None not in v}


def scan(law, act_id):
    a = law.acts[act_id]
    db, snap = law.db, law.snapshot
    rows = [ROW(*r) for r in db.execute("select id, parent_id, ord, path, anchor, kind, label, text, ftype, section, eff_from, num from prov "
                                        "where act_id=? order by ord", (act_id,))]
    refs = collections.defaultdict(list)
    for r in db.execute("select id, src_prov, tgt_act, tgt_path, tgt_prov, rtype, citation, odkaz_id, tgt_eli, how from ref "
                        "where src_act=? and origin='official' order by id", (act_id,)):
        refs[r[1]].append(REF(*r))
    ctx, past = contexts(a, rows, snap)
    count = collections.Counter()
    out, text_refs = [], []
    rendered = {}

    def links_of(r):
        if r.id not in rendered:
            rendered[r.id] = cite.render(r.text)
        return rendered[r.id]

    byid = {r.id: r for r in rows}
    # a footnote takes the context of the units that use it
    users = collections.defaultdict(list)
    for src, group in refs.items():
        for x in group:
            if x.rtype == "POZNAMKA" and x.tgt_prov in byid and src in byid:
                users[x.tgt_prov].append(src)
    for r in rows:
        if r.section == "ppc" and r.kind == "ppc" and ctx[r.id] == "footnote":
            seen = set()
            for src in users.get(r.id, ()):
                text, links = links_of(byid[src])
                spots = [l for l in links if l.text == f"[pozn. {(r.num or '').strip()}]"]
                for l in spots or [None]:
                    a0, b0 = cite.clause(text, l.start, l.end) if l else (0, len(text))
                    seen.add(local_context(ctx[src], text[a0:b0]))
            if not seen:
                ctx[r.id] = "unused"
            elif not seen & {"operative", "annex", "footnote"}:
                ctx[r.id] = sorted(seen)[0]
    own = act_id
    abbr = abbreviations(law, a, rows, links_of, refs) if a.role != "amending" else {}
    s = Refs(law, a, rows, byid, ctx, refs, links_of, abbr, count, out, text_refs)
    for r in rows:
        if not r.text:
            continue
        if r.eff and r.eff > snap:
            count["skip:unit not yet effective"] += 1
            continue
        s.unit(r)
    s.finish()
    if a.role != "other":
        codes = {law.acts[f["target_act"]].citation for f in out if f["kind"] == "repealed_act" and f["context"] != "footnote"}
        wording.scan(law, a, rows, ctx, links_of, out, count, past, codes)
        numbering(law, a, rows, ctx, out, count)
    return dict(act=own, faults=out, refs=text_refs, count=count, past=past)


class Refs:
    def __init__(self, law, a, rows, byid, ctx, refs, links_of, abbr, count, out, text_refs):
        self.__dict__.update(law=law, a=a, rows=rows, byid=byid, ctx=ctx, refs=refs, links_of=links_of, abbr=abbr,
                             count=count, out=out, text_refs=text_refs)
        self.repealed = {}
        self.seen = set()
        self.last_act = None

    # -- helpers

    def base(self, r):
        return cite_key("/".join(x for x in r.path.split("/") if not x.startswith("frag")))

    def full_key(self, r, segs):
        """Citation key of a relative citation, completed from the place where it stands."""
        key = segs_key(segs)
        lvl = cite.LEVEL[segs[0][0]]
        if segs[0][0] in ("par", "cl", "priloha"):
            return key
        base = [s for s in self.base(r) if s.partition("_")[0] in cite.LEVEL and
                (cite.LEVEL[s.partition("_")[0]] < lvl)]
        return tuple(base) + key

    def emit(self, r, kind, quote, highlight, **kw):
        self.out.append(dict(family=kw.pop("family", "reference"), kind=kind, src=r.id, path=r.path, anchor=r.anchor, label=self.label(r), quote=quote,
                             highlight=highlight, **kw))

    def label(self, r):
        return unit_label(r, self.byid)

    def own_kind(self, word):
        """Does "tohoto nařízení" mean this act? Not in a statute, where it is a regulation of the EU."""
        kind = self.a.kind
        return word.startswith({"ZAKON": "zákon", "VYHLASKA": "vyhláš", "NARIZVLA": "nařízen", "NARIZENI": "nařízen", "DEKRET": "dekret"}.get(
            kind.replace("UST", ""), "zákon"))

    # -- one provision

    def unit(self, r):
        rows = [x for x in self.refs.get(r.id, ()) if x.rtype in WANTED]
        for x in self.refs.get(r.id, ()):
            self.count["official"] += 1
            if x.rtype not in WANTED or x.tgt_act is None:
                self.count["official outside the check (footnote marks, EU, foreign)"] += 1
        ctx = self.ctx[r.id]
        parse_text = self.a.role != "amending" and r.section in ("norma", "prilohy", "ppc", "zaver") and r.kind not in ("par", "cl", "priloha") \
            and not (r.ftype or "").startswith(("Nadpis", "Hlavicka")) and (ctx != "amending" or self.a.role == "normative")
        if not rows and not (parse_text and cite._UNIT.search(r.text) or parse_text and "/" in r.text):
            return
        if not rows and "<table" in r.text and len(r.text) > 60000:
            self.count["skip:very long table"] += 1
            return
        text, links = self.links_of(r)
        by_link = self.match(rows, links)
        done = set()
        problems = {}
        if rows or cite._UNIT.search(text):
            for ch in cite.parse(text):
                self.chain(r, ctx, text, links, by_link, ch, done, problems, parse_text)
        for x in rows:
            if x.tgt_act is None:
                continue
            t = self.law.acts[x.tgt_act]
            if t.status == "in_force":
                self.count["checked"] += 1
                if x.tgt_path and x.tgt_prov is None and x.id not in done:
                    self.unparsed(r, ctx, text, links, by_link, x, problems)
            elif t.status in ("repealed", "not_yet"):
                self.count["checked"] += 1
        for i, l in enumerate(links):
            for x in by_link.get(i, ())[:1]:
                if x.tgt_act and self.law.acts[x.tgt_act].status in ("repealed", "not_yet"):
                    self.old_act(r, ctx, text, l, x)
        if parse_text:
            self.numbered_acts(r, ctx, text, links)
        for p in problems.values():
            self.out.append(p)

    def match(self, rows, links):
        """{link index: official rows}. The rows of one link share an odkaz id and carry its text."""
        groups = collections.OrderedDict()
        for x in rows:
            groups.setdefault(x.odkaz, []).append(x)
        left = list(groups.items())
        out = {}
        import esb
        clean = {k: esb.clean(g[0].citation) for k, g in left}
        for exact in (True, False):
            for i, l in enumerate(links):
                if i in out:
                    continue
                for j, (k, g) in enumerate(left):
                    c = clean[k]
                    if k == l.odkaz or (c == l.text if exact else c and (l.text.startswith(c) or c.startswith(l.text) and len(l.text) > 3)):
                        out[i] = g
                        del left[j]
                        break
        self.count["official rows without a place in the text"] += sum(len(g) for _, g in left)
        return out

    def chain(self, r, ctx, text, links, by_link, ch, done, problems, parse_text):
        law = self.law
        what, value = cite.qualifier(text, ch.end, self.abbr)
        chain_act = None
        if self.continues(r, text, ch):
            self.count["skip:continues the citation in the line above"] += 1
            for i, l in enumerate(links):
                if l.start < ch.end and ch.start < l.end:
                    done.update(x.id for x in by_link.get(i, ()))
            return
        for c in ch.cites:
            idx = next((i for i, l in enumerate(links) if l.start < c.end and c.start < l.end and not l.text.startswith("[pozn")), None)
            lost = idx is not None and parse_text and not by_link.get(idx)
            if lost:
                self.count["link whose target e-Sbirka took out, read as text"] += 1
                idx = None
            if idx is not None:
                rows = [x for x in by_link.get(idx, ()) if x.tgt_path is not None]
                if not rows or rows[0].tgt_act is None:
                    self.count["skip:link without a target" if not rows else "skip:foreign target"] += 1
                    continue
                named = value if what in ("act", "abbr") else None
                if what == "act":
                    named = law.by_citation.get(value, 0)
                elif what is None or what == "other":
                    after = next((i for i, l in enumerate(links) if ch.end <= l.start <= ch.end + 2), None)
                    extra = by_link.get(after, ()) if after is not None else ()
                    if len(extra) == 1 and extra[0].tgt_path == "":
                        named = extra[0].tgt_act
                    elif what == "other" and rows[0].tgt_act == self.a.id:
                        named = 0
                if named is not None and named != rows[0].tgt_act:
                    self.count["skip:link and text name different acts"] += 1
                    done.update(x.id for x in rows)
                    continue
                t = law.acts[rows[0].tgt_act]
                if what in ("other", "abbr") and t.id != self.a.id and rows[0].tgt_prov is None:
                    phrase = text[ch.end:ch.end + 60].split(",")[0]
                    if not re.search(r"\d", phrase) and same_name(law, phrase, t, t.id):
                        self.count["skip:another act in force has the same name"] += 1
                        done.update(x.id for x in rows)
                        continue
                self.linked(r, ctx, text, links[idx], c, rows, done, problems)
                chain_act = rows[0].tgt_act
                continue
            if not parse_text or ctx == "amending":
                continue
            self.count["text citations"] += 1
            tgt, rel = None, c.segs[0][0] not in ("par", "cl", "priloha")
            a, b = cite.clause(text, ch.start, ch.end)
            before, rest = text[a:ch.start], text[ch.end:b]
            if what == "self":
                if self.own_kind(value):
                    tgt = self.a.id
            elif what == "act":
                tgt = law.by_citation.get(value)
                if tgt is None:
                    self.count["text: act not in the catalogue"] += 1
                    continue
            elif what == "abbr":
                tgt = value
            elif what == "same":
                tgt = chain_act
            elif what is None and lost and chain_act:       # "§ 17 odst. 2 písm. b), d) a f)": the others still lead somewhere
                tgt = chain_act
            elif what is None and (r.section in ("norma", "zaver") or rel):
                other = lambda x: cite.OTHER_ACT.search(re.sub(cite.SELF.pattern, " ", x, flags=re.I))
                if not other(rest) and (rel or not other(before[-90:])):
                    tgt = self.a.id
            if c.segs[0][0] in ("pism", "bod") or text[ch.start - 1:ch.start] in ("„", "»") or \
                    c.segs[0][0] == "cl" and tgt == self.a.id and not any(k.startswith("cl_") for k in law.units(tgt).below):
                tgt = None                          # letters may continue a list that began in the lines above
            if rel and (chain_act not in (None, self.a.id) or cite._UNIT.search(before) or FOREIGN_UNIT.search(before + " " + rest)
                        or c.segs[0][0] != "odst" and what is None and cite._UNIT.search(rest)):
                tgt = None
            if tgt is None:
                self.count["text: act not certain"] += 1
                continue
            self.unlinked(r, ctx, text, c, tgt, what, problems, lost)

    def continues(self, r, text, ch):
        """Is it the end of a citation begun in the line above? "Za prestupek podle odstavce 1 / a) pism. c) lze ulozit pokutu":
        the letter belongs to paragraph 1 there, although the link of e-Sbirka may lead to the paragraph it stands in."""
        up = self.byid.get(r.parent)
        return up is not None and ch.cites[0].segs[0][0] in ("pism", "bod") and cite.opens_item(text, ch.start) and \
            cite.ends_with_unit(self.links_of(up)[0])

    # -- a citation that e-Sbirka linked

    def linked(self, r, ctx, text, link, c, rows, done, problems):
        law, last = self.law, "_".join(c.segs[-1])
        t = law.acts[rows[0].tgt_act]
        row = next((x for x in rows if cite_key(x.tgt_path)[-1:] == (last,)), None)
        for x in rows:
            if x is row or len(rows) == 1 or c.ranged:
                done.add(x.id)
        if t.status != "in_force":
            return
        units = law.units(t.id)
        explicit = c.segs[0][0] in ("par", "cl", "priloha")
        if not explicit and t.id == self.a.id and (row or rows[0]).tgt_prov is None:
            here, linked = self.full_key(r, c.segs), cite_key((row or rows[0]).tgt_path)
            if linked and here in units and here not in units.dead and len(here) > len(linked) and here[0] == linked[0] and set(linked) <= set(here):
                self.count["valid"] += 1                  # "podle písmene a)" stands in the same paragraph; the link is older than the paragraphs
                return
        shape = lambda k: tuple(s.partition("_")[0] for s in k)
        r0 = cite_key((row or rows[0]).tgt_path)
        if not r0:
            return
        pars = [i for i, s in enumerate(r0) if s.startswith("par_")]
        if len(pars) > 1 and explicit:                   # malformed source path "par_69/par_74"
            r0 = r0[pars[-1]:]
        if explicit:
            full = segs_key(c.segs)
        elif len(r0) >= len(c.segs) and shape(r0[-len(c.segs):]) == shape(segs_key(c.segs)):
            full = r0[:-len(c.segs)] + segs_key(c.segs)
        else:
            self.count["skip:link and text differ"] += 1
            return
        if full == r0 or full in (r0[1:], ) and r0[0].startswith(("cl_", "priloha_")):
            if row is not None and row.tgt_prov is not None:
                if row.how == "ancestor":
                    return
                if r0 in units.dead:
                    return self.missing(r, ctx, text, c, t, r0, "placeholder", problems)
                self.count["valid"] += 1
                return self.stale(r, ctx, text, c, t, r0, row, problems)
            if r0 in units and r0 not in units.dead:
                self.count["valid"] += 1
                return
            return self.missing(r, ctx, text, c, t, r0, None, problems)
        resolved = (row or rows[0]).tgt_prov is not None
        inside_annex = r0[0].startswith("priloha_") and (len(full) > 1 or r.section == "prilohy") or r.section == "prilohy" and not full[0].startswith("par_")
        if len(rows) > 1 or shape(full) != shape(r0) or inside_annex:
            if full in units and full not in units.dead or row is not None and resolved:
                self.count["valid"] += 1
            elif inside_annex:
                self.count["skip:inside an annex"] += 1
            elif explicit or len(rows) > 1:
                if c.ranged == "from" and len(rows) > 1 and shape(full) != shape(r0):
                    return
                return self.missing(r, ctx, text, c, t, full, None, problems)
            else:
                self.count["skip:link and text differ"] += 1
            return
        # one link, one target, another number: did e-Sbirka follow the unit through a renumbering?
        x, h = rows[0], law.history(t.id)
        now = x.tgt_prov is not None and version_date(x.tgt_eli) == version_date(t.version_eli)
        for date in h.dates:
            new, novel = h.step(full, date)
            if new == full:
                continue
            path = h.follow(full, prev(date))
            # the same must follow from the day the citing words were written, else the link itself was set too late
            written = max(self.source_dates(r))
            since = h.follow(full, written) if written >= date else path
            # a link kept from an older version names the number of that time; the unit may have moved on since
            leads = lambda p: bool(p) and (p[-1][2] == r0 if now else r0 in [q[2] for q in p])
            if since is not None and written >= date and not leads(since):
                self.count["skip:link and history disagree"] += 1
                if full not in units:
                    self.missing(r, ctx, text, c, t, full, None, problems)
                return
            begin = h.follow(full, self.source_dates(r)[0])
            if begin is not None and not leads(begin):
                self.count["skip:link and history disagree"] += 1
                if full not in units:
                    self.missing(r, ctx, text, c, t, full, None, problems)
                return
            if leads(path):
                return self.moved(r, ctx, text, c, t, full, path, problems, tracked=now)
        if full not in units and row is None:
            return self.missing(r, ctx, text, c, t, full, None, problems)
        self.count["skip:link and text differ, no renumbering found"] += 1

    def stale(self, r, ctx, text, c, t, key, row, problems):
        """The link was made for an older version of the target; the unit has been renumbered since."""
        v = version_date(row.tgt_eli)
        if not v or v == version_date(t.version_eli):
            return
        h = self.law.history(t.id)
        path = h.follow(key, v)
        if not path or path[-1][2] == key:
            return
        self.moved(r, ctx, text, c, t, key, path, problems)

    def source_dates(self, r):
        """(first day of the citing unit, last day it was amended)"""
        k = self.base(r)
        h = self.law.history(self.a.id)
        first = h.first.get(k) or self.a.valid_from or ""
        return max(first, ""), h.last_change(k) if k else ""

    def moved(self, r, ctx, text, c, t, key, path, problems, tracked=False):
        date, novel, _ = path[0]
        first, changed = self.source_dates(r)
        if first >= date:
            self.count["skip:cited after the renumbering"] += 1
            return
        if changed >= date:
            self.count["skip:amended after the renumbering"] += 1
            return
        new = path[-1][2]
        units = self.law.units(t.id)
        if self.law.history(t.id).rewritten(new, path[-1][0]):
            if key not in units:
                return self.missing(r, ctx, text, c, t, key, None, problems)
            new = self.successor(r, text, c, t, key)
            if new is None:
                self.count["skip:renumbered, then the whole section was written anew"] += 1
                return
        a, b = cite.clause(text, c.start, c.end)
        here, there = fit(text[a:b], self.law.text(t.id, key)), fit(text[a:b], self.law.text(t.id, new))
        if key in units and here > there + (tracked and 1 or 0):
            self.count["skip:renumbered, but the text fits the unit now under that number"] += 1
            return
        if new not in units or new in units.dead:
            return self.missing(r, ctx, text, c, t, key, None, problems) if key not in units else None
        self.problem(r, ctx, text, c, t, key, "moved_target", problems, new_key=new, broken_by=novel, broken_on=date,
                     proved=key not in units and units.near(key)[0] is None)

    def successor(self, r, text, c, t, key):
        """In a section written anew only the words tell where the cited rule went: the one unit beside `key` whose own words
        ("přírodní stanoviště v zájmu Evropských společenství") the citing sentence repeats."""
        a, b = cite.clause(text, c.start, c.end)
        runs = sorted(((longest_run(text[a:b], self.law.text(t.id, k)), k) for k in self.law.units(t.id).below[key[0]] if len(k) == len(key) and k[:-1] == key[:-1]), reverse=True)
        if runs and runs[0][0] >= 4 and runs[0][1] != key and (len(runs) == 1 or runs[0][0] > runs[1][0]):
            return runs[0][1]
        return None

    # -- not there

    def missing(self, r, ctx, text, c, t, key, why, problems):
        law = self.law
        units, h = law.units(t.id), law.history(t.id)
        if why != "placeholder":
            if key in units:
                self.count["valid"] += 1
                return
            if c.ranged and key in h.last and False:
                return
            if re.match(r".{0,60}\b(?:část\w*|hlav\w+|oddíl\w*)\s+(?:\w+[áéý]\w*|[IVX]+)", text[c.end:c.end + 110]) or re.match(r"\s+\d", text[c.end:]):
                self.count["skip:numbering by parts, or a misprint in the citation"] += 1
                return
            if len(key) == 2 and key[1].startswith("odst_") and not text[c.start:c.end].lstrip().startswith(("odst", "§", "(")) \
                    and ("par_" + key[1][5:],) in units:
                self.count["skip:list may continue with sections"] += 1       # "§ 11 odst. 4 a 15"
                return
            if key[0].startswith("priloha_") and not any(k.startswith("priloha_") for k in units.below):
                self.count["skip:the act has no annexes in the data"] += 1       # published separately
                return
            if t.role == "other" or t.coll != "sb":
                self.count["skip:target is a treaty or a notice"] += 1
                return
            if any(law.printed_inside(t.id, key[:n]) for n in range(2, len(key) + 1) if key[:n] not in units and key[:n - 1] in units):
                self.count["skip:designation printed inside a table"] += 1
                return
            near, other = units.near(key)
            if near == "skipped":
                choices, other = other, other[0]
            if near == "unnumbered":
                self.count["skip:paragraph without a number"] += 1
                return
            if near:
                # "§ 5 písm. a)" where the letter is in § 5 odst. 1
                if key in h.last and near == "skipped":
                    date, novel = h.remover(key)
                    return self.problem(r, ctx, text, c, t, key, "incomplete_citation", problems, new_key=other, broken_by=novel, broken_on=date, near=near, choices=choices)
                return self.problem(r, ctx, text, c, t, key, "incomplete_citation", problems, new_key=other, near=near, choices=choices if near == "skipped" else None)
            if any(key[:len(k)] == k for k in units.dead):
                key = next(k for k in units.dead if key[:len(k)] == k)
                why = "placeholder"
        first, _ = self.source_dates(r)
        if "" < (h.last.get(key) or "") < (t.valid_from or "") and why != "placeholder":
            self.count["skip:target takes effect later than the rest of its act"] += 1       # printed, never yet in force
            return
        if key in h.last or why == "placeholder":
            date, novel = h.remover(key)
            path = h.follow(key, prev(prev(h.last[key]) or "")) or [] if key in h.last and h.last[key] else []
            path = [p for p in path if p[0] >= (date or "9")][:]
            a, b = cite.clause(text, c.start, c.end)
            if path and path[0][0] == date and path[-1][2] in units and path[-1][2] not in units.dead and why != "placeholder" \
                    and (len(set(content_words(text[a:b]))) < 5 or fit(text[a:b], law.text(t.id, path[-1][2])) > 0):
                kw = dict(new_key=path[-1][2], broken_by=path[0][1], broken_on=date)
                if first >= date:
                    kw.update(broken_by=None, broken_on=None, gone_on=date)
                return self.problem(r, ctx, text, c, t, key, "moved_target", problems, proved=True, **kw)
            kw = dict(broken_by=novel, broken_on=date)
            if date and first >= date:
                kw = dict(gone_on=date)
            elif novel is None:
                kw = dict(gone_on=date)
            return self.problem(r, ctx, text, c, t, key, "repealed_target", problems, proved=True, placeholder=why == "placeholder", **kw)
        future = law.db.execute("select min(first_seen) from future_prov where act_id=? and anchor=?", (t.id, "-".join(key))).fetchone()[0]
        if future:
            return self.problem(r, ctx, text, c, t, key, "future_target", problems, proved=True, starts=future)
        parent = key[:-1]
        self.problem(r, ctx, text, c, t, key, "missing_target", problems, proved=True, parent=len(parent) and parent in units)

    def problem(self, r, ctx, text, c, t, key, kind, problems, proved=False, **kw):
        a, b = cite.clause(text, c.start, c.end)
        local = local_context(ctx, text[a:b])
        gone = kw.get("broken_on") or kw.get("gone_on")
        if "formulářov" in (self.a.title or "") and gone and gone > (self.a.valid_from or "9"):
            local = "transitional"                      # tax forms for a past period follow the law of that period
        self.count["problem:" + local] += 1
        if local not in ("operative", "annex", "footnote"):
            self.count["deliberate:" + local] += 1
            return
        if f"{self.a.citation} -> {t.citation} {key[0]}" in REVIEWED["provisions_cited_on_purpose"]:
            self.count["deliberate:transitional"] += 1
            return
        if kind in ("repealed_target", "moved_target", "incomplete_citation") and not kw.get("placeholder"):
            found = self.verify(r, text, c, t, key, kind, proved, kw)
            if found is None:
                return
            kind, proved, kw = found
        k = (t.id, key[:1], kind, kind == "moved_target" and kw.get("new_key") is None)
        if k in problems:
            p = problems[k]
            if key not in p["keys"]:
                p["keys"].append(key)
                p["news"].append(kw.get("new_key"))
                same = all(p.get(x) == kw.get(x) for x in ("broken_by", "broken_on", "gone_on"))
                if not same:                            # no common story: say only that they are not there
                    p.update(broken_by=None, broken_on=None, gone_on=None)
                for x in ("removed", "lost_on", "present", "late", "replaced_on"):
                    if p.get(x) != kw.get(x):
                        p[x] = None
            return
        path = "/".join(key)
        problems[k] = dict(family="reference", kind=kind, src=r.id, path=r.path, anchor=r.anchor, label=self.label(r), quote=text,
                           context=local, **spot(text, c.start, c.end), target_act=t.id, target_path=path, keys=[key],
                           news=[kw.pop("new_key", None)], proved=proved, **kw)

    def verify(self, r, text, c, t, key, kind, proved, kw):
        """Compare the texts of all versions: what did the unit say when the citation was written, and where is that text today?
        Returns (kind, proved, details) of the finding, None when the text meant still has the number cited."""
        law, units, h, past, own = self.law, self.law.units(t.id), self.law.history(t.id), self.law.past(t.id), self.law.past(self.a.id)
        present, alone = key in units and key not in units.dead, units.near(key)[0] is None
        kw = dict(kw, present=present)
        if past is None:
            self.count["unverified: old texts not loaded"] += 1
            return kind, proved, kw
        a = max(0, c.start - 30)
        while a > 0 and not text[a - 1].isspace():
            a -= 1
        n = own.written(text[a:c.end], r.text) if own else None
        n, valid = past.start(key, max(own.versions[n].start if n is not None else self.source_dates(r)[0], self.as_amended(text, c, t, key)))
        if n is None:
            self.count["unverified: no version has the unit"] += 1
            return kind, proved, kw
        if kind == "incomplete_citation" and not valid:
            return kind, proved, kw                         # the unit had gone before the citation was written
        meant = past.track(key, n, h)
        last = max(m for m in range(len(past.versions)) if past.text(key, m) is not None)
        end = past.track(key, last, h) if not present else None   # what became of the unit that had this number last
        day = past.versions[last + 1].start if not present and last + 1 < len(past.versions) else None
        lives = meant.state == "here" and meant.key in units and meant.key not in units.dead
        if lives and meant.key == key:
            self.count["skip:the text meant still has the number cited"] += 1
            return None
        if kind == "incomplete_citation" and lives and key[:len(meant.key)] == meant.key:
            return kind, proved, kw                         # "§ 11 odst. 1" is now the whole § 11: the explanation says so
        if lives and meant.key != key and not meant.reworded and not meant.replaced:
            date = self.left(key, meant)
            novel = self.mover(h, key, date)
            new = dict(new_key=meant.key, present=present, late=not valid, **(dict(broken_by=novel, broken_on=date) if novel and valid else dict(gone_on=date)))
            self.count["successor verified by its text"] += 1
            return "moved_target", not present and alone, new
        if kind == "incomplete_citation" and (end is None or meant.state != "gone" and any(
                old_texts.same(past.text(key, n), past.text(k, len(past.versions) - 1) or ()) for k in kw.get("choices") or [kw["new_key"]])):
            return kind, proved, kw                         # a reader finds the same rule one level away
        self.count["no successor: " + (meant.state if meant.state != "here" else "worded anew")] += 1
        lost = meant.date if meant.state == "gone" and not meant.replaced else None
        if present:
            if meant.replaced and meant.steps:
                return "moved_target", False, dict(gone_on=self.left(key, meant), replaced_on=meant.replaced, present=True)
            if lost is None and not (meant.steps and meant.reworded):
                return kind, proved, dict(kw, unsure=True)
            date = self.left(key, meant) if meant.steps else lost
            return ("moved_target" if meant.steps else "repealed_target"), False, dict(gone_on=date, lost_on=lost, present=True)
        if kind != "repealed_target":
            novel = self.mover(h, key, day)
            kw = dict(broken_by=novel, broken_on=day) if novel and valid else dict(gone_on=day)
        elif not valid and day:
            kw = dict(gone_on=day, late=True)
        kw.pop("new_key", None)
        on = kw.get("broken_on") or kw.get("gone_on")
        removed = end is not None and end.state == "gone" and end.date == on
        return "repealed_target", alone, dict(kw, removed=removed, present=False, lost_on=lost if lost and lost != on else None)

    def as_amended(self, text, c, t, key):
        """Day from which the target is as the citation names it: "zákona č. 325/1999 Sb., …, ve znění zákona č. 427/2010 Sb." means
        the wording after that amendment, even where it took effect later than the citing act. "" when it did not touch the cited section."""
        after = re.split(r"§|;|\bčl\.", text[c.end:c.end + 900])[0]
        at = after.find(t.citation.replace(" Sb.", ""))
        m = at >= 0 and re.search(r"ve znění (?=zákon|nařízení|vyhlášky|č\.)", after[at:])
        if not m:
            return ""
        days = []
        for cit in re.findall(r"\b\d+/\d{4}", after[at + m.end():]):
            novel = self.law.by_citation.get(cit + " Sb.")
            for day, *paths in self.law.db.execute("select distinct effective_from, src_path, tgt_path from amend where tgt_act=? and novel_act=?", (t.id, novel)):
                if day and day <= self.law.snapshot and any((self.law.history(t.id).unit(p) or ())[:1] == key[:1] for p in paths):
                    days.append(day)
        return max(days, default="")

    @staticmethod
    def left(key, track):
        """The last day on which the text gave up the number cited."""
        was, out = [key] + [k for _, k in track.steps], None
        for (date, new), old in zip(track.steps, was):
            if old == key:
                out = date
        return out

    @staticmethod
    def mover(h, key, date):
        """The one act that touched the unit, or the unit around it, on that day."""
        for n in range(len(key), 0, -1):
            acts = {x[2] for x in h.removed.get(date, ()) if x[0] == key[:n]}
            if acts:
                return acts.pop() if len(acts) == 1 else None
        return None

    def unparsed(self, r, ctx, text, links, by_link, x, problems):
        """Links to parts, titles and chapters, and link texts the parser does not read."""
        i = next((i for i, g in by_link.items() if x in g), None)
        key = cite_key(x.tgt_path)
        a, b = cite.clause(text, links[i].start, links[i].end) if i is not None else (0, len(text))
        local = local_context(ctx, text[a:b])
        if local in ("operative", "annex", "footnote"):
            self.count["skip:dead link the parser cannot read"] += 1
        else:
            self.count["deliberate:" + local] += 1

    # -- a citation without a link

    def unlinked(self, r, ctx, text, c, tgt, what, problems, lost=False):
        law, t = self.law, self.law.acts[tgt]
        if t.status != "in_force" or t.territory == "SR":
            self.count["text: target act not in force"] += 1
            return
        units = law.units(t.id)
        key = self.full_key(r, c.segs) if tgt == self.a.id else segs_key(c.segs)
        rel = c.segs[0][0] not in ("par", "cl", "priloha")
        if rel and tgt != self.a.id:
            self.count["text: act not certain"] += 1
            return
        if r.section == "prilohy" and tgt == self.a.id and not rel:
            scope = tuple(s for s in self.base(r)[:1] if s.startswith("priloha"))
            if scope and scope + key in units:
                key = scope + key
        if c.segs[0][0] == "priloha" and key not in units:
            if ("priloha_0",) in units or len(key) > 1:
                self.count["text: annex numbering not certain"] += 1
                return
        if key in units and key not in units.dead:
            paths = units.keys[key]
            inn = [p for p in paths if p.split("/")[0] == "norma"] or paths
            a, b = cite.clause(text, c.start, c.end)
            if self.a.role == "other" and what != "act" or local_context(ctx, text[a:b]) == "amending" or T_WORDS.search(text[a:b]):
                self.count["text: rulings, notices and amending words are not loaded"] += 1
            elif len(inn) == 1:
                self.count["text: valid"] += 1
                self.text_refs.append((r.id, self.a.id, t.id, inn[0], text[c.start:c.end]))
            else:
                self.count["text: several units fit"] += 1
            return
        if what in ("self", "act", "abbr") or (what is None and r.section == "norma"):
            if rel and (r.section != "norma" or len(key) == len(segs_key(c.segs)) or key[0].startswith("cl_")):
                self.count["text: base of a relative citation not certain"] += 1
                return
            if what is None and any(key in law.units(i) for i in set(self.abbr.values()) if i != t.id and law.acts[i].status == "in_force"):
                self.count["text: may mean the implemented act"] += 1
                return
            before = set(problems)
            self.missing(r, ctx, text, c, t, key, None, problems)
            for k in set(problems) - before:
                problems[k].update(origin="text", lost_link=lost)
        else:
            self.count["text: not found, act not certain"] += 1

    # -- whole acts

    def old_act(self, r, ctx, text, link, x):
        t = self.law.acts[x.tgt_act]
        before = text[:link.start]
        name = link.text
        if any(i == r.id and link.start <= at < link.end for i, at in self.seen):
            return
        m = re.search(r"(\d+)/(\d{2,4})", name)
        if in_chain(before[-3000:]):
            self.count["old act: amendment listed after 've znění'"] += 1
            return
        if IN_TITLE.search(before[-500:]):
            self.count["old act: inside the title of another act"] += 1
            return
        if not m and cite.parse(name):
            # "§ 5 odst. 1" + "zákona": the words after it name the act
            what, value = cite.qualifier(text, link.end, self.abbr)
            if what != "act" or value != t.citation:
                return
            m = cite.NUMBERED.search(text, link.end)
            name = text[link.start:m.end()]
            self.seen.add((r.id, m.start(1)))
        if not m:
            key = cite.stem(name)
            if GENERIC.search(name) or key in BARE or len(key) < 2:
                self.count["old act: general words"] += 1
                return
            if not re.search(cite.ACT_WORD, name, re.I) and (
                    not re.search(r"(?:zákon|vyhlášk|vyhlášc|nařízení\w* vlád)\w*\s*$", before, re.I) or re.search(r"\b(?:tohoto|této|tomto|tento|tato)\s+\w+\s*$", before, re.I)) \
                    or re.match(r"\s+(?:o|ve|při|pro)\s+(?!znění)[a-zá-ž]", text[link.end:]):
                self.count["old act: name not certain"] += 1
                return
            if same_name(self.law, name, t) or t.citation == "140/1961 Sb.":     # "trestní zákon" is a term defined in 40/2009
                self.count["old act: an act in force has the same name"] += 1
                return
            if not is_name_of(key, t):
                self.count["old act: name not certain"] += 1
                return
        a, b = cite.clause(text, link.start, link.end)
        local = local_context(ctx, text[a:b])
        self.count["problem:" + local] += 1
        if local not in ("operative", "annex", "footnote"):
            self.count["deliberate:" + local] += 1
            return
        if f"{self.a.citation} -> {t.citation}" in REVIEWED["old_acts_cited_on_purpose"] and local != "footnote":
            self.count["deliberate:historical"] += 1
            return
        k = (t.id, local)
        if k in self.repealed:
            self.repealed[k]["occurrences"] += 1
            return
        self.repealed[k] = dict(family="reference", kind="repealed_act" if t.status == "repealed" else "future_act", src=r.id, path=r.path, anchor=r.anchor,
                                label=self.label(r), quote=text, highlight=name, hl=link.start, context=local, target_act=t.id, target_path=None, occurrences=1,
                                proved=True, by_number=bool(m), cited_after=(self.source_dates(r)[0] >= (t.repealed_on or "9")))

    def finish(self):
        self.out.extend(self.repealed.values())

    def numbered_acts(self, r, ctx, text, links):
        """Acts cited by number: is there such an act, and does it have the title the text gives it?"""
        for m in cite.NUMBERED.finditer(text):
            if len(m[2]) != 4 or m[3] not in ("Sb.",) and m[3] is not None:
                continue
            cit = cite.act_number(m)
            linked = next((l for l in links if l.start < m.end() and m.start(1) < l.end), None)
            tgt = self.law.by_citation.get(cit)
            if tgt is None:
                if m[3] is None or linked or not 1945 <= int(m[2]) <= int(self.law.snapshot[:4]) or re.search(r"\b(?:NR|SR|Slovensk|SNR|Z\. z)", text[m.end():m.end() + 60] + m[0]):
                    self.count["text: number not of the Collection of Laws"] += 1
                    continue
                title = re.match(r",?\s+((?:o|kter(?:ým|ou) se)\s+[^,;.()\[]{12,160})", text[m.end():])
                self.act_fault(r, ctx, text, m, "missing_act", target_cit=cit, proved=True, meant=self.law.meant(cit, set(content_words(title[1]))) if title else None)
                continue
            t = self.law.acts[tgt]
            if not linked:
                if t.status == "in_force" and ctx != "amending" and m[3]:
                    self.text_refs.append((r.id, self.a.id, tgt, "", text[m.start():m.end()]))
                    self.count["text: whole act"] += 1
            title = re.match(r",?\s+(o\s+[^,;.()\[]{12,160})", text[m.end():])
            if title and (r.id, cit) not in self.seen and ctx not in ("historical", "amending") and t.title and not in_chain(text[:m.start()][-2000:]):
                x, y = set(content_words(title[1])), set(content_words(t.title + " " + (t.title_cit or "")))
                if len(x) >= 2 and not x & y:
                    meant = self.law.meant(cit, x)
                    if meant is None:
                        self.count["skip:title does not fit, intended act not found"] += 1
                        continue
                    self.seen.add((r.id, cit))
                    self.act_fault(r, ctx, text, m, "wrong_act_number", target_act=tgt, meant=meant, end=m.end() + title.end())

    def act_fault(self, r, ctx, text, m, kind, target_act=None, target_cit=None, proved=False, end=None, **kw):
        a, b = cite.clause(text, m.start(), m.end())
        local = local_context(ctx, text[a:b])
        if kind == "wrong_act_number" and local in ("transitional", "as_of"):
            local = ctx
        self.count["problem:" + local] += 1
        if local not in ("operative", "annex", "footnote") and (kind != "wrong_act_number" or ctx == "historical" or local == "unused"):
            self.count["deliberate:" + local] += 1
            return
        if local == "as_of":
            local = "transitional"
        self.out.append(dict(family="reference", kind=kind, src=r.id, path=r.path, anchor=r.anchor, label=self.label(r), quote=text,
                             highlight=text[m.start():end or m.end()], hl=m.start(), context=local, target_act=target_act, target_cit=target_cit, target_path=None,
                             proved=proved, **kw))


STOP = {"zákon", "kter", "změn", "někter", "dalš", "souvisejíc", "předpis", "české", "česk", "republik", "vlád", "ministerstv", "stanov", "provád", "doplněn", "zněn",
        "pozdějš", "vyhlášk", "nařízen", "mění", "doplňuj", "provádějí", "ustanoven", "souvislost", "národn", "rad", "federáln", "podrobnost", "sbírk", "úprav", "opatřen", "oblast"}


def fit(sentence, target):
    """How many content words of the citing sentence occur in a unit."""
    return len(set(content_words(re.sub(r"<[^>]*>", " ", sentence))) & set(content_words(re.sub(r"<[^>]*>", " ", target[:900])[:500])))


def longest_run(sentence, target):
    """The longest run of words that both texts have in common."""
    x, y = (re.findall(r"\w+", re.sub(r"<[^>]*>", " ", z).lower()) for z in (sentence, target))
    best, row = 0, [0] * (len(y) + 1)
    for w in x:
        row = [0] + [row[j] + 1 if w == v else 0 for j, v in enumerate(y)]
        best = max(best, max(row))
    return best


def content_words(s):
    return [w[:5] for w in cite.stem(s) if len(w) > 3 and w not in STOP]


def spot(text, a, b):
    """The faulty words, widened until they are the first such words in the text."""
    m = None
    for m in cite._UNIT.finditer(text, max(0, a - 90), b):       # "2" in "§ 32 odst. 1 a 2" -> "odst. 1 a 2"
        if m.start() <= a:
            last = m.start()
    if re.match(r"[\d(]|[a-z]{1,2}\)", text[a:b]) and m:
        a = min(a, last) if "last" in locals() else a
    while a > 0 and text.find(text[a:b]) != a and b - a < 200:
        a -= 1
        while a > 0 and not text[a - 1].isspace():
            a -= 1
    return dict(highlight=text[a:b], hl=a)


def prev(date):
    import datetime
    try:
        return (datetime.date.fromisoformat(date) - datetime.timedelta(1)).isoformat()
    except (TypeError, ValueError):
        return ""


def unit_label(r, byid):
    x = r
    while x is not None and not x.label:
        x = byid.get(x.parent)
    lab = x.label if x is not None else None
    if r.section == "ppc":
        m = re.match(r"poznamkypodcarou/ppc_([^/:]+)", r.path)
        return f"pozn. pod čarou č. {m[1]}" if m else "poznámka pod čarou"
    if r.section == "prefix":
        return "úvodní ustanovení"
    lab = re.sub(r"\s+", " ", lab).strip() if lab else None
    return re.sub(r"^§ \S+ (?=§ )", "", lab) if lab else None      # malformed source path "§ 41b § 43"


# ---------------------------------------------------------------- numbering

KIND_NUM = {"par", "cl", "odst", "pism", "bod"}
LETTERS = "abcdefghijklmnopqrstuvwxyz"


def split_num(kind, n):
    """Sortable value of a designation: (number, letters)."""
    m = re.fullmatch(r"(\d+)([a-z]*)", n or "")
    return (int(m[1]), m[2]) if m else None


def printed(r):
    """The designation as printed, e.g. '1.1.' where the path only says bod_1."""
    m = re.match(r"<var>(.*?)</var>|\s*(\(?\w+(?:\.\w+)*[.)]?)", r.text or "")
    return re.sub(r"<[^>]*>|[\s().]*$", "", (m[1] or m[2]) if m else "").strip("( ")


def in_quotes(rows, first, r):
    """Does r stand inside a quotation („…“) that was opened after `first`?"""
    between = "".join(x.text or "" for x in rows if first.ord <= x.ord < r.ord)
    return between.count("„") > between.count("“") + between.count("”")


def numbering(law, a, rows, ctx, out, count):
    gaps = []
    kids = collections.defaultdict(list)
    byid = {r.id: r for r in rows}
    for r in rows:
        if r.kind in KIND_NUM and r.section in ("norma",):
            head, _, last = r.path.rpartition("/")
            kids[head, r.kind].append((last, r))
    hist, twice = None, set()
    for (head, kind), group in kids.items():
        seen = {}
        for last, r in group:
            if r.eff and r.eff > law.snapshot:            # the wording of a later date, filed beside the present one
                count["skip:unit not yet effective"] += 1
                continue
            name = re.sub(r":\d+$", "", last.partition("_")[2])
            if name in seen:
                first = seen[name]
                if printed(first) != printed(r):
                    count["same path, other number printed"] += 1
                    continue
                if in_quotes(rows, first, r):
                    count["skip:designation in the quoted wording of another act"] += 1
                    continue
                if (head, kind) in twice:
                    continue
                twice.add((head, kind))
                out.append(dict(family="numbering", kind="duplicate", src=r.id, path=r.path, anchor=r.anchor, label=unit_label(r, byid), text=r.text, other=first.path,
                                other_text=first.text, context=ctx[r.id], target_act=a.id, target_path=first.path, proved=True, unit=kind, between=r.parent == first.parent,
                                parents=(r.parent, first.parent)))
            else:
                seen[name] = r
        order = [re.sub(r":\d+$", "", last.partition("_")[2]) for last, _ in group]
        if any(":" in last for last, _ in group):
            continue
        if kind == "pism":
            prevs = [LETTERS.index(x) if len(x) == 1 and x in LETTERS else None for x in order]
        else:
            prevs = [split_num(kind, x)[0] if split_num(kind, x) else None for x in order]
        for i in range(1, len(group)):
            if kind == "pism" and set(LETTERS[(prevs[i - 1] or 0) + 1:prevs[i] or 0]) <= set("qwxy"):
                continue                                  # q, w, x and y are customarily left out
            p, q = prevs[i - 1], prevs[i]
            if p is None or q is None or q <= p + 1:
                continue
            if hist is None:
                hist = law.history(a.id)
            gone = [LETTERS[n] if kind == "pism" else str(n) for n in range(p + 1, q)]
            r = group[i - 1][1]
            for g in gone:
                key = cite_key(f"{head}/{kind}_{g}")
                if key in law.units(a.id):
                    count["skip:unit filed elsewhere in the act"] += 1       # § 128 of Act 86/1937 is filed under § 127
                    continue
                if law.printed_inside(a.id, key):
                    count["skip:designation printed, but not a unit in the data"] += 1
                    continue
                if law.db.execute("select 1 from future_prov where act_id=? and path=?", (a.id, f"{head}/{kind}_{g}")).fetchone():
                    continue
                if f"{a.citation} {head}/{kind}_{g}" in REVIEWED["numbers_left_out_on_purpose"]:
                    count["skip:gap explained in reviewed.json"] += 1
                    continue
                if key in hist.first or key in hist.last or key in hist.touched:
                    count["gap explained by history"] += 1
                    continue
                gaps.append(dict(family="numbering", kind="numbering_gap", src=r.id, path=r.path, anchor=r.anchor, label=unit_label(r, byid), text=r.text,
                                before=r.path, after=group[i][1].path, after_text=group[i][1].text, missing=f"{kind}_{g}", context=ctx[r.id], target_act=a.id,
                                target_path=f"{head}/{kind}_{g}", proved=True, unit=kind, run=len(gone)))
                break
    if len(gaps) > 2:                                     # the history of such an act is incomplete in the data
        count["gaps in acts with incomplete history"] += len(gaps)
    else:
        out.extend(gaps)
