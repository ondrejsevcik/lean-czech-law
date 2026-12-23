"""Czech typography, plural forms, numbers, dates and provision labels. Standard library only."""
import functools
import re

NB = "\u00a0"
MONTHS_CS = "ledna února března dubna května června července srpna září října listopadu prosince".split()
MONTHS_EN = "January February March April May June July August September October November December".split()

_RULES = [(re.compile(p), r) for p, r in [
    (r"(§+)[ ]+", r"\1" + NB),
    (r"(?<![\w<])(odst|písm|čl|č|sv|str|roč|hl|příl|tis|mil|mld|tzv|sec|art|para)\.[ ]+(?=\S)", r"\1." + NB),
    (r"(?<!\w)([Bb]od(?:u|y|ů|ě|em)?|[Čč]ást(?:i|í)?|[Hh]lav(?:a|y|ě|u)|[Pp]říloh(?:a|y|e|u)) (?=[\dIVX])", r"\1" + NB),
    (r"(?<=\d) (?=(?:Sb\.|Kč|%|MB))", NB),
    (r"Sb\. m\. s\.", f"Sb.{NB}m.{NB}s."),
    (r"(?<!\d)(\d{1,2})\. (?=(?:\d|" + "|".join(MONTHS_CS) + r"))", r"\1." + NB),
    (r"\be-(?=Sbír)", "e-\u2060"),  # word joiner: no line break inside the name
    (r"(Lean) (?=4)", r"\1" + NB),
]]
# Single-letter prepositions and conjunctions must not end a line. "<a href" is markup, not a word.
_SINGLE = re.compile(r"(?<![\w<&/])([KkSsVvZzOoUuAaIi]) (?=\S)")


@functools.lru_cache(maxsize=200_000)
def typo(s, lang="cs"):
    if not s:
        return s or ""
    for rx, rep in _RULES:
        s = rx.sub(rep, s)
    if lang == "cs":
        s = _SINGLE.sub(r"\1" + NB, s)
        s = _SINGLE.sub(r"\1" + NB, s)  # adjacent ones: "a v tom"
        s = s.replace(" – ", NB + "– ")
    return s


def num(n, lang="cs", digits=0):
    s = f"{n:,.{digits}f}"
    if lang == "cs":
        s = s.replace(",", NB).replace(".", ",")
    return s


def pct(x, lang="cs"):
    v = num(100 * x, lang, 1)
    return v + (NB if lang == "cs" else "") + "%"


def plural(n, forms, lang="cs"):
    """forms: cs (1 nález, 2 nálezy, 5 nálezů); en (fault, faults)."""
    if lang == "en":
        return forms[0] if n == 1 else forms[-1]
    return forms[0] if n == 1 else forms[1] if 2 <= n <= 4 else forms[2]


def date(iso, lang="cs"):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", iso or "")
    if not m:
        return iso or ""
    y, mo, d = map(int, m.groups())
    if not 1 <= mo <= 12:
        return iso
    return f"{d}.{NB}{MONTHS_CS[mo-1]} {y}" if lang == "cs" else f"{d}{NB}{MONTHS_EN[mo-1]} {y}"


_SEG = {"par": "§ {}", "cl": "čl. {}", "odst": "odst. {}", "pism": "písm. {})", "bod": "bod {}",
        "priloha": "příloha č. {}", "cast": "část {}", "hlava": "hlava {}", "dil": "díl {}", "oddil": "oddíl {}",
        "pol": "položka {}", "ppc": "pozn. pod čarou č. {}"}


def path_label(path):
    """'…/cast_4/par_20/odst_1/pism_a' -> '§ 20 odst. 1 písm. a)'. Unknown segments are ignored."""
    segs = [s.split("_", 1) for s in (path or "").split("/") if "_" in s]
    segs = [(k, v.split(":")[0].replace("_", " ")) for k, v in segs if k in _SEG]
    if any(k in ("par", "cl") for k, _ in segs):
        i = next(i for i, (k, _) in enumerate(segs) if k in ("par", "cl"))
        segs = [s for s in segs[:i] if s[0] == "priloha"] + segs[i:]
    return typo(" ".join("příloha" if (k, v) == ("priloha", "0") else _SEG[k].format(v) for k, v in segs))
