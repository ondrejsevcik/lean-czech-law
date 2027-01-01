"""Plain-text citations in Czech legal texts: reading them, and finding out which act they mean.

`render` turns e-Sbirka markup into the text of `esb.clean` plus the position of every link. `parse` returns
the cited units ("§ 52 odst. 1 písm. c) a d)" is two) with the words that follow, `qualifier` reads those words.
Nothing here guesses: when the text does not say which act is meant, the answer is None and the caller counts it.
"""
import re
from collections import namedtuple

import esb

LAYOUT = {"norma", "novela", "prilohy", "prefix", "postfix", "zaver", "poznamkypodcarou",
          "cast", "hlava", "dil", "oddil", "pododdil"}
LEVEL = {"priloha": 0, "par": 1, "cl": 1, "odst": 2, "pism": 3, "bod": 4}

_A = re.compile(r"<a\b[^>]*>|</a>")
_MARK = re.compile("([\ue000\ue001])")
Link = namedtuple("Link", "start end odkaz text")


def render(raw):
    """(clean text, links). Links that cannot be placed exactly are left out."""
    text = esb.clean(raw)
    if not raw or "<a" not in raw:
        return text, []
    ids = []

    def mark(m):
        if m[0] == "</a>":
            return "\ue001"
        n = re.search(r'data-odkaz-id="(\d+)"', m[0])
        ids.append(int(n[1]) if n else 0)
        return "\ue000"
    marked = esb.clean(_A.sub(mark, raw))
    links, i, opened, k = [], 0, None, 0
    n = len(text)
    for ch in marked:
        if ch == "\ue000":
            opened = i
        elif ch == "\ue001":
            if opened is not None:
                a, b = opened, i
                while a < b and text[a].isspace():
                    a += 1
                while b > a and text[b - 1].isspace():
                    b -= 1
                links.append(Link(a, b, ids[k] if k < len(ids) else 0, text[a:b]))
            opened, k = None, k + 1
        elif i < n and text[i] == ch:
            i += 1
        elif ch.isspace():
            continue                      # white space collapsed only in the unmarked text
        elif i < n and text[i].isspace() and i + 1 < n and text[i + 1] == ch:
            i += 2
        else:
            return text, []
    return text, links


# ---------------------------------------------------------------- units

_WORD = {
    "par": r"§{1,2}\s*", "cl": r"\b[ČčC][lL](?:\.|án(?:ek|ku|kem|ky|ků|cích|kům)\b)\s*",
    "odst": r"\b[Oo]dst(?:\.|av(?:ec|ce|ci|cem|ců|cích|cům)\b)\s*", "pism": r"\b[Pp]ísm(?:\.|en(?:o|a|e|em|u|ům|ech|y)?\b)\s*",
    "bod": r"\b[Bb]od(?:u|ě|em|y|ů|ech|ům)?\b\.?\s*", "priloha": r"\b[Pp]říloh?(?:a|y|u|e|ou|ách|ami|ám|ze)\s+č\.\s*"}
_UNIT = re.compile("|".join(f"(?P<{k}>{v})" for k, v in _WORD.items()))
_NUM = r"\d{1,4}(?:[a-z]{1,2})?(?![\w/]|[.,]\d|\)[a-z])"
_ITEM = {"par": re.compile(r"\d{1,4}(?:[a-z]{1,2}| [b-hjl-npqrtw-y](?=[ ,.;]|$))?(?![\w/]|[.,]\d)"), "odst": re.compile(r"\((\d{1,3}[a-z]{0,2})\)|(\d{1,3}(?:[a-z]{1,2})?)(?![\w/]|\.\d|\)[a-z])"),
         "pism": re.compile(r"([a-z]{1,2})\)|([a-z])(?=\s*(?:,|a|až|nebo)\s*(?:[a-z]{1,2}\)))"),
         "bod": re.compile(rf"({_NUM})(?:[.)](?!\d))?"), "cl": re.compile(rf"{_NUM}|[IVXL]+(?!\w)"),
         "priloha": re.compile(r"\d{1,4}[a-z]?(?![\w/])")}
_SEP = re.compile(r"\s*(?:,\s*(?:a|nebo|anebo|popřípadě|případně|resp\.)\s+(?:až\s+)?|,|\s(?:a|i|nebo|anebo|či|popřípadě|případně|jakož i|a/nebo|resp\.)\s)\s*")
_RANGE = re.compile(r"\s*(?:až|[-–—])\s*")
_JOIN = re.compile(r"\s*,?\s+(?:s výjimkou|kromě|vyjma)\s+(?=(?:ustanovení\s+)?(?:odst|pís|bod))(?:ustanovení\s+)?|\s*(?:,|;|\s(?:a|i|nebo|anebo|či|jakož i|a/nebo|jakož)\s)\s*(?:(?:nebo|a|i|popřípadě|případně|též|také|dále)\s+)?(?:(?:podle|dle|v|ve|z|ze|s|k|na|ustanovení)\s+){0,2}")
_TAIL = re.compile(r"(?:\s*,?\s*(?:(?:větě|věty|věta|větou|větu|vět)\s+(?:před středníkem|za středníkem|\w+)(?:\s+a\s+(?:druh|třet|čtvrt|pát|posledn)\w+)?"
                   r"|(?:část|části)\s+věty\s+(?:před|za|první|druhé|třetí)\s*\w*|a\s+(?:násl\.|následující\w*)|(?:návětí|úvodní část\w*)(?:\s+ustanovení)?))+")
_NOT_ITEM = re.compile(r"\s*(?:\d{3}\b|dn[íůey]|měsíc|let\b|rok|hodin|minut|Kč|korun|%|procent|osob|krát|m²|km|kg|cm|mm|týdn|pracovní|kalendářní|člen|x\b|[A-ZÁČĎÉÍŇÓŘŠŤÚŽ][a-zá-ž])")
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50}

Cite = namedtuple("Cite", "segs start end ranged")   # segs: (("par","52"),("odst","1"))
Chain = namedtuple("Chain", "cites start end")


def roman(s):
    total = 0
    for a, b in zip(s, s[1:] + " "):
        v = _ROMAN[a]
        total += -v if b in _ROMAN and _ROMAN[b] > v else v
    return total


def _items(text, pos, kind):
    """List of designations after a unit word: [(number, start, end, part of a range)], new position."""
    rx, out = _ITEM[kind], []
    m = rx.match(text, pos)
    while m:
        num = next((g for g in m.groups() if g), None) or m[0]
        num = re.sub(r"[\s()]", "", num)
        if kind == "cl" and num[0] in _ROMAN:
            num = str(roman(num))
        out.append([num, m.start(), m.end(), False])
        pos = m.end()
        r = _RANGE.match(text, pos)
        nxt = rx.match(text, r.end()) if r else None
        if nxt:
            out[-1][3] = "from"
            m = nxt
            continue
        if len(out) > 1 and out[-2][3] == "from" and not out[-1][3]:
            out[-1][3] = "to"
        s = _SEP.match(text, pos)
        nxt = rx.match(text, s.end()) if s else None
        if nxt and kind == "odst" and re.match(r"\s*odst", text[nxt.end():]):
            break                                       # "§ 28 odst. 6, 30e odst. 1": 30e is a section
        if not nxt or _NOT_ITEM.match(text, nxt.end()) or \
                (kind != "pism" and re.match(r"\s*\.\s*(?:led|úno|bře|dub|kvě|čer|srp|zář|říj|lis|pro)", text[nxt.end():nxt.end() + 8])):
            break
        if kind == "pism" and nxt[2]:
            pass
        m = nxt
    if len(out) > 1 and out[-2][3] == "from" and not out[-1][3]:
        out[-1][3] = "to"
    return out, pos


def parse(text):
    """All citations as chains; citations of one chain are joined by 'a', 'nebo', ',' and share a qualifier."""
    chains, pos = [], 0
    while True:
        m = _UNIT.search(text, pos)
        if not m:
            return chains
        if m.lastgroup == "odst" and re.search(r"\d[a-z]{0,2}\s*$", text[max(0, m.start() - 8):m.start()]):
            pos = m.end()                              # "30e odst. 1" without the section sign
            continue
        start, cites, ctx, end = m.start(), [], [], m.end()
        joined, sub = None, 0                      # sub: first citation of the running group
        while m:
            kind = m.lastgroup
            items, stop = _items(text, m.end(), kind)
            if not items:
                break
            lvl = LEVEL[kind]
            if joined is False and kind == "odst" and len(items) == 1 and ctx[0][0] in ("par", "cl") and ctx[-1][0] in ("pism", "bod") and "odst" not in [s[0] for s in ctx]:
                for i in range(sub, len(cites)):    # "§ 19 písm. a) až d) odst. 3"
                    c = cites[i]
                    cites[i] = c._replace(segs=c.segs[:1] + ((kind, items[0][0]),) + c.segs[1:])
                cites[-1] = cites[-1]._replace(end=stop)
                ctx = list(cites[-1].segs)
            elif joined is False and lvl < LEVEL[ctx[0][0]] and len(items) == 1:
                head = ((kind, items[0][0]),)       # "písmene a) odstavce 1"
                for i in range(sub, len(cites)):
                    c = cites[i]
                    cites[i] = c._replace(segs=head + c.segs, end=max(c.end, stop) if i == len(cites) - 1 else c.end)
                ctx = list(head) + ctx
            else:
                base, first = [s for s in ctx if LEVEL[s[0]] < lvl], m.start()
                if joined is False and kind == "pism" and ctx[-1][0] == "bod" and "pism" not in [s[0] for s in ctx]:
                    base = list(ctx)                # "bod 1 písm. b)": the order the text gives
                whole = re.match(r"odstav|písmen", m[0], re.I)
                if joined and whole and (whole[0].lower() == "odstav" or "podle" in text[end:m.start()]):
                    base = []                       # "§ 21 až 24 a odstavci 3": a paragraph of the citing section
                if joined is False and len(base) == len(ctx):
                    first = cites.pop().start       # "§ 5" + "odst. 1": the last citation gets longer
                else:
                    sub = len(cites)
                for n, (num, i, j, rng) in enumerate(items):
                    cites.append(Cite(tuple(base) + ((kind, num),), first if n == 0 else i, j, rng))
                ctx = list(cites[-1].segs)
            end = stop
            tail = _TAIL.match(text, stop)
            nxt = _UNIT.match(text, re.compile(r"\s*,?\s*").match(text, stop).end())
            joined = False
            if nxt and "," in text[stop:nxt.start()] and LEVEL[nxt.lastgroup] <= LEVEL[ctx[-1][0]]:
                joined = True
            if not nxt:
                j = _JOIN.match(text, tail.end() if tail else stop)
                nxt = _UNIT.match(text, j.end()) if j else None
                joined = True
            m = nxt
        if cites:
            t = _TAIL.match(text, end)
            chains.append(Chain(cites, start, t.end() if t else end))
        pos = max(end, start + 1)


# ---------------------------------------------------------------- which act

_END = re.compile(r"(?:ého|ému|ího|ímu|ými|ích|ími|ých|ým|ím|em|ech|ům|ou|ě|a|u|y|e|ů|í|é|á|ý)$")


def stem(phrase):
    out = []
    for w in re.findall(r"[^\W\d_]+|\d+/\d+", phrase.lower()):
        out.append(_END.sub("", w) if len(w) > 3 else w)
    return tuple(out)


ACT_WORD = (r"(?:ústavní(?:ho|m|mu)?\s+)?(?:zákon(?:a|u|em|ě|ů)?|zákonné(?:ho|m)?\s+opatření(?:\s+\w+){0,2}|nařízení(?:m)?(?:\s+vlády)?|vládní(?:ho|m)?\s+nařízení(?:m)?"
            r"|vyhlášk(?:a|y|ou|u)|vyhlášce|dekret(?:u|em)?|sdělení(?:m)?|usnesení|opatření(?:m)?|řád(?:u|em)?|zákoník(?:u|em)?)")
NUMBERED = re.compile(ACT_WORD + r"(?:\s+(?!č\.)[^\d„“().;]{1,70}?)??\s+č\.\s*(\d+)/(\d{2,4})\s*(Sb\. m\. s\.|Sb\. z\. a n\.|Sb\.|Ú\. l\.(?: I)?|z\. a n\.)?(?! (?:hl\. ?m|NR|SNR))", re.I)
SELF = re.compile(r"(?:tohoto|této|tomuto|tomto|tímto|touto)\s+(?:ústavní\w*\s+)?(zákon\w*|zákonn\w+|nařízení\w*|vyhláš\w+|vyhlášce|dekret\w*|řádu|zákoníku)", re.I)
SAME = re.compile(r"(?:téhož|téže|tohotéž|uveden\w+|citovan\w+|výše uveden\w+|zmíněn\w+|jmenovan\w+)\s+(?:zákon|nařízení|vyhláš|předpis|dekret)\w*", re.I)
# words that show that some other text may be meant; one of them in the clause makes a bare "§ 5" uncertain
OTHER_ACT = re.compile(r"\b(?:zákon(?:a|u|em|ě|ů|y|ech)?|zákoník\w*|vyhláš\w+|nařízení\w*|předpis\w*|smlouv\w*|smluv\w*|úmluv\w*|dohod\w*|protokol\w*|směrnic\w*|"
                       r"statut\w*|řád(?:u|em|ů|y|ech)?|listin\w*|dekret\w*|stanov\w*|rozhodnutí\w*|usnesení\w*|opatření\w*|pravid\w+|pravidel|sdělení|kodex\w*|"
                       r"aktu?|norm\w*|metodik\w*|podmínek|charty|výnos\w*|instrukc\w*|příloh\w*|oddíl\w*)\b", re.I)


def act_number(m):
    """'262/2006 Sb.' from a match of NUMBERED."""
    year = m[2] if len(m[2]) == 4 else "19" + m[2]
    tail = m[3] or "Sb."
    if tail in ("Sb. z. a n.", "z. a n."):
        tail = "Sb."
    return f"{m[1]}/{year} {tail}"


def qualifier(text, end, abbr):
    """What the words after a citation say about the act.

    ('act', '262/2006 Sb.') numbered; ('abbr', id) a name defined in the source act; ('self', None) "tohoto zákona";
    ('same', None) "téhož zákona"; ('other', words) something else follows; (None, None) nothing follows."""
    rest = text[end:end + 260]
    m = re.match(r"\s*(?:\[pozn\. [^\]]*\]\s*)*(?:ustanovení\s+)?(?:(?:k|ke)\s+(?=t[oé]))?", rest)
    note, rest = "[pozn." in m[0], rest[m.end():]
    m = SELF.match(rest)
    if m:
        return "self", m[1].lower()
    if SAME.match(rest):
        return "same", None
    m = NUMBERED.match(rest)
    if m:
        if m[3] is None or re.search(r"Evropsk|Společenství|Komise|\(E", m[0]):
            return "other", m[0]
        return "act", act_number(m)
    words = re.match(r"[^\W\d_]+(?: [^\W\d_]+){0,9}", rest)
    if words:
        key = stem(words[0])
        for n in range(min(len(key), 9), 0, -1):
            if key[:n] in abbr:
                nxt = key[n] if len(key) > n else ""
                if n == 1 and nxt in ("o", "česk", "národn", "federáln"):       # "zákona o ...": another act
                    break
                return "abbr", abbr[key[:n]]
    if note or OTHER_ACT.match(rest) or re.match(r"(?:\w+ ){1,3}(?:zákon|zákoník|řád)(?:u|a|em|ě)?\b|(?:zvláštní|jin|příslušn|platn|uveden|dosavadn|obecn|mezinárodn|přímo|prováděc|trestní|občansk|správní|celní|stavební|"
                                                r"ústavn|Listin|Evropsk|Úmluv|Smlouv|Dohod|obchodn|daňov|ČSN|EN\b|ISO|CLP|REACH|GDPR|hlavy|části|oddílu)", rest):
        return "other", rest[:40]
    return None, None


def clause(text, start, end):
    """The part of the sentence around a citation, bounded by a full stop or semicolon."""
    a = max((m.end() for m in re.finditer(r"(?<!\d)(?<!odst)(?<!písm)(?<!čl)(?<!č)(?<!Sb)(?<!Čl)[.;]\s+(?=[A-ZÁČĎÉÍŇÓŘŠŤÚŽ])|\n", text[:start])), default=0)
    m = re.compile(r"(?<!\d)(?<!odst)(?<!písm)(?<!čl)(?<!č)(?<!Sb)(?<!Čl)[.;](?:\s+(?=[A-ZÁČĎÉÍŇÓŘŠŤÚŽ])|$)|\n").search(text, end)
    return a, m.start() if m else len(text)


def opens_item(text, start):
    """Is there nothing but the item's own mark, "a)" or "1.", before this place?"""
    return re.fullmatch(r"\s*(?:\(?\w{1,3}[).])?\s*", text[:start]) is not None


def ends_with_unit(text):
    """Does a lead-in end with a citation of a section or a paragraph: "Za prestupek podle odstavce 1"?"""
    return re.search(r"(?:§|\bodst(?:\.|avc\w*)|\bčl(?:\.|ánk\w*))\s*\d+\w*\s*(?:lze(?: uložit)?|se uloží|uloží)?\s*[:,]?\s*$", text) is not None


def cite_key(path):
    """The way a unit is cited: path without layout levels and occurrence numbers."""
    return tuple(re.sub(r":\d+$", "", s) for s in path.split("/")
                 if re.sub(r":\d+$", "", s.partition("_")[0]) not in LAYOUT) if path else ()


def segs_key(segs):
    return tuple(f"{k}_{n}" for k, n in segs)


def label(key):
    """('par_5','odst_2') -> '§ 5 odst. 2'"""
    names = {"par": "§ {}", "cl": "čl. {}", "odst": "odst. {}", "pism": "písm. {})", "bod": "bod {}", "priloha": "příloha č. {}",
             "cast": "část {}", "hlava": "hlava {}", "dil": "díl {}", "oddil": "oddíl {}", "pododdil": "pododdíl {}", "ppc": "poznámka pod čarou č. {}",
             "pol": "položka {}"}
    out = []
    for s in key:
        k, _, n = s.partition("_")
        if k == "priloha" and n == "0":
            out.append("příloha")
        elif k in names:
            out.append(names[k].format(re.sub(r":\d+$", "", n)))
    return " ".join(out)
