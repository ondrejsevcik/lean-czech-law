"""Mechanical checks of wording (doubled words, impossible dates, reversed ranges) and of names that no longer exist.

Only patterns that proved reliable on the whole corpus are kept. Nouns are often doubled correctly in definitions
("ochranné zařízení zařízení bránící …"), so only words that cannot stand twice in a row are reported.
"""
import re

import cite

# --- doubled words
FUNCTION = {"podle", "a", "na", "do", "v", "ve", "o", "u", "je", "že", "z", "ze", "k", "ke", "pro", "od", "při", "nebo", "kde", "by", "jsou", "za", "před", "mezi",
            "bez", "ale", "aby", "jako", "než", "pokud", "který", "která", "které", "kterého", "kterým", "dále", "též", "také", "však", "i",
            "vydáno", "společně", "soudu", "bodů", "bodu", "odstavce", "písmene"}
ADJECTIVE = re.compile(r"\w{4,}(?:ního|ního|ných|ních|ším|ších|dním|ským|ského|ckého|ckým|ních)$")
TWICE = re.compile(r"(?<![\w.,;:–\-|/=^_+*])([^\W\d_]+) \1(?![\w\-|/=^_+*]|\.\w| ?[=|])")
COURT = re.compile(r"\b(?:odevzdán\w*|předán\w*|návrh\w*|žádost\w*|oznámen\w*)\b[^.;,]{0,60}\b[Ss]oud(?:ce|ců|kyně|kyň) (?:\w+ho ){1,2}soudu$")   # "k odevzdání soudce Ústavního soudu soudu"

# --- dates
DAYS = dict(ledna=31, února=29, března=31, dubna=30, května=31, června=30, července=31, srpna=31, září=30, října=31, listopadu=30, prosince=31)
DATE = re.compile(r"(?<![\d.])(\d{1,2})\. ?(" + "|".join(DAYS) + r")(?: (\d{4}))?")

# --- names out of use: (id, regex, not when this matches the same clause, last day, successor cs, en, name cs, en, source)
OUTDATED = [
    ("mds", r"[Mm]inisterstv\w+ dopravy a spojů", None, "2002-12-31", "Ministerstvo dopravy", "the Ministry of Transport", "Ministerstvo dopravy a spojů", "the Ministry of Transport and Communications", "517/2002 Sb."),
    ("minf", r"[Mm]inisterstv\w+ informatiky", None, "2007-05-31", "především Ministerstvo vnitra a Ministerstvo průmyslu a obchodu", "mainly the Ministry of the Interior and the Ministry of Industry and Trade", "Ministerstvo informatiky", "the Ministry of Informatics", "110/2007 Sb."),
    ("mhpr", r"[Mm]inisterstv\w+ pro hospodářskou politiku a rozvoj", None, "1992-10-31", "jiná ministerstva", "other ministries", "ministerstvo pro hospodářskou politiku a rozvoj", "the Ministry for Economic Policy and Development", "474/1992 Sb."),
    ("ovu", r"\b[Oo]kresní(?:ho|mu|m|ch|mi)? úřad\w*", r"\bbyl[aiy]?\b|zrušen|ukončení činnosti|bývalý|dřívějš", "2002-12-31", "obecní úřady obcí s rozšířenou působností a krajské úřady", "municipal authorities with extended powers and regional authorities", "okresní úřady", "district authorities", "320/2002 Sb."),
    ("pf", r"\bPozemkov(?:ý|ého|ému|ém|ým) fond\w*", r"zrušen|zánik", "2012-12-31", "Státní pozemkový úřad", "the State Land Office", "Pozemkový fond České republiky", "the Land Fund of the Czech Republic", "503/2012 Sb."),
    ("celr", r"\bcelní(?:ho|mu|m)? ředitelstv\w*", r"[Gg]enerální", "2012-12-31", "celní úřady a Generální ředitelství cel", "customs offices and the General Directorate of Customs", "celní ředitelství", "customs directorates", "17/2012 Sb."),
    ("finr", r"\bfinanční(?:ho|mu|m|ch)? ředitelstv\w*", r"[Gg]enerální|[Oo]dvolací", "2012-12-31", "Odvolací finanční ředitelství a finanční úřady", "the Appellate Financial Directorate and tax offices", "finanční ředitelství", "regional financial directorates", "456/2011 Sb."),
    ("ossz", r"\b[Oo]kresní\w* správ\w+ sociálního zabezpečení", r"\bbyl[aiy]?\b", "2023-12-31", "územní správy sociálního zabezpečení", "territorial social security administrations", "okresní správy sociálního zabezpečení", "district social security administrations", "412/2023 Sb."),
    ("fed", r"\b[Ff]ederální(?:ho|mu|m)? (?:ministerstv\w+|statistick\w+ úřad\w*|úřad\w*)(?: [a-zá-ž]+){0,3}", r"výnos|\bbyl[aiy]?\b|vyhlášk\w+ [Ff]eder|příslušník|zařazen|působící", "1992-12-31", "české orgány", "Czech authorities", "federální ministerstva a úřady", "federal ministries and offices", "542/1992 Sb."),
    ("nv", r"\b(?:místní|městsk|okresní|krajsk|obvodní)\w* národní\w* výbor\w*|\bnárodní(?:ho|mu|m|ch|mi)? výbor(?:u|ů|em|y|ům)?\b", r"zemské národní|předsed|Vlastník|zánik|býval|v období", "1990-11-24", "obecní úřady a další správní úřady", "municipal and other administrative authorities", "národní výbory", "national committees", "294/1990 Sb."),
    ("ecb", r"\b(?:Česk\w+ a Slovensk\w+ Federativní\w* [Rr]epubli\w+|ČSFR)\b", r"zákon\w* (?:č|České a)|Vlastník|\bbyl[aiy]?\b|Ústavního soudu|Kancelář|vyhlášk|nařízení|Řád|vláda ČSFR", "1992-12-31", "Česká republika", "the Czech Republic", "Česká a Slovenská Federativní Republika", "the Czech and Slovak Federative Republic", "542/1992 Sb."),
    ("kcs", r"\bKčs\b|\bkorun\w* českosloven\w+", r"\bbyl[aiy]?\b|účet|kurs", "1993-02-07", "koruna česká", "the Czech koruna", "koruna československá (Kčs)", "the Czechoslovak koruna (Kčs)", "60/1993 Sb."),
    ("es", r"(?:člensk\w+ stát\w*|států|rozpočt\w+|fond\w*|území|program\w*) Evropsk(?:ých|ého) společenství|\bv Evropském společenství", r"[Ss]mlouv|č\. ?\d|klasifikac|bývalé|rezident|infrastruktur|usazení", "2009-11-30", "Evropská unie", "the European Union", "Evropská společenství", "the European Communities", None),
    ("obz", r"\bobchodní\w* zákoník\w*", r"č\. ?\d|\bbyl[aiy]?\b|vzniklá", "2013-12-31", "občanský zákoník a zákon o obchodních korporacích", "the Civil Code and the Business Corporations Act", "obchodní zákoník", "the Commercial Code", "513/1991 Sb."),
    ("prest", r"\bzákon\w* o přestupcích\b", r"č\. ?\d|některých", "2017-06-30", "zákon o odpovědnosti za přestupky a řízení o nich", "the Act on Liability for Offences", "zákon o přestupcích", "the Offences Act", "200/1990 Sb."),
]
OUTDATED = [(k, re.compile(rx), re.compile(no) if no else None, *rest) for k, rx, no, *rest in OUTDATED]
SELF_SOURCE = {"272/1996 Sb.", "320/2002 Sb.", "298/1990 Sb.", "288/1990 Sb."}   # acts about these very bodies


def scan(law, a, rows, ctx, links_of, out, count, past, codes=()):
    from fault_scan import REVIEWED, local_context, unit_label
    byid = {r.id: r for r in rows}
    named = {}
    for r in rows:
        if not r.text or len(r.text) < 8 or r.section == "postfix" or (r.eff and r.eff > law.snapshot):
            continue
        context = ctx[r.id]
        plain = None

        def emit(family, kind, text, a0, b0, where, **kw):
            f = dict(family=family, kind=kind, src=r.id, path=r.path, anchor=r.anchor, label=unit_label(r, byid), quote=text, highlight=text[a0:b0], hl=a0,
                     context=where, target_act=None, target_path=None, proved=False, **kw)
            out.append(f)
            return f

        if a.role == "normative" and context not in ("historical", "amending") or r.section == "prefix" and a.role == "normative":
            plain = links_of(r)[0]
            for m in TWICE.finditer(plain):
                w = m[1].lower()
                if w == "soudu" and COURT.search(plain[:m.end(1)]):
                    continue
                if (w in FUNCTION or ADJECTIVE.match(w)) and "math" not in r.text and not (len(w) == 1 and re.match(r"\s*(?:[a-z]\b|pro výpočet|\))", plain[m.end():])):
                    emit("wording", "doubled_word", plain, m.start(), m.end(), "operative" if r.section == "prefix" else context if context != "unused" else "footnote", word=m[1])
            for m in DATE.finditer(plain):
                d, y = int(m[1]), int(m[3] or 0)
                leap = y % 4 == 0 and (y % 100 or y % 400 == 0)
                if d == 0 or d > DAYS[m[2]] or m[2] == "února" and d == 29 and y and not leap:
                    emit("wording", "impossible_date", plain, m.start(), m.end(), "footnote" if context == "unused" else context, word=m[0])
            if r.section in ("norma", "ppc"):
                for ch in cite.parse(plain):
                    for x, y in zip(ch.cites, ch.cites[1:]):
                        if x.ranged == "from" and y.ranged == "to" and x.segs[:-1] == y.segs[:-1] and order(x.segs[-1][1]) >= order(y.segs[-1][1]):
                            emit("wording", "reversed_range", plain, x.start, y.end, "footnote" if context == "unused" else context, word=plain[x.start:y.end])
        if a.role != "normative" or past or context not in ("operative", "annex") or r.section not in ("norma", "prilohy") or a.citation in SELF_SOURCE:
            continue
        plain = plain if plain is not None else links_of(r)[0]
        for key, rx, no, last, *rest in OUTDATED:
            if rest[-1] in codes:
                continue                                  # already reported as a reference to that act
            for m in rx.finditer(plain):
                x, y = cite.clause(plain, m.start(), m.end())
                part = plain[x:y]
                if no and no.search(part) or local_context(context, part) != context or a.valid_from and key != "es" and a.valid_from < "1990-01-01" and key == "fed":
                    count[f"outdated name in an innocent place: {key}"] += 1
                    continue
                if f"{a.citation}: {key}" in REVIEWED["old_names_used_on_purpose"]:
                    count["deliberate:historical"] += 1
                    continue
                if key in named:
                    named[key]["occurrences"] += 1
                else:
                    named[key] = emit("outdated", "abolished_currency" if key == "kcs" else "repealed_code_name" if key in ("obz", "prest") else
                                      "abolished_state" if key in ("ecb", "es") else "abolished_authority", plain, m.start(), m.end(), context, name=key, occurrences=1)


def order(n):
    m = re.fullmatch(r"(\d+)([a-z]*)", n)
    return (int(m[1]), len(m[2]), m[2]) if m else (0, len(n), n)
