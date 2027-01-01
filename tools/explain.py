"""Czech and English explanations of faults, one template per kind."""
import re

from cite import label as cite_label
from wording import OUTDATED

MONTHS = "ledna února března dubna května června července srpna září října listopadu prosince".split()
MONTHS_EN = "January February March April May June July August September October November December".split()
# nominative, genitive, accusative, "tohoto předpisu", "v tomto předpise", English
NAMES = {
    "ZAKON": ("zákon", "zákona", "zákon", "tohoto zákona", "v tomto zákoně", "Act"),
    "ZAKONUST": ("ústavní zákon", "ústavního zákona", "ústavní zákon", "tohoto ústavního zákona", "v tomto ústavním zákoně", "Constitutional Act"),
    "VYHLASKA": ("vyhláška", "vyhlášky", "vyhlášku", "této vyhlášky", "v této vyhlášce", "Decree"),
    "NARIZVLA": ("nařízení vlády", "nařízení vlády", "nařízení vlády", "tohoto nařízení", "v tomto nařízení", "Government Regulation"),
    "DEKRET": ("dekret", "dekretu", "dekret", "tohoto dekretu", "v tomto dekretu", "Presidential Decree"),
}
OTHER = ("předpis", "předpisu", "předpis", "tohoto předpisu", "v tomto předpise", "Act")

KINDS = {
    "missing_target": ("Odkaz na neexistující ustanovení", "Reference to a provision that does not exist"),
    "repealed_target": ("Odkaz na zrušené ustanovení", "Reference to a provision that is gone"),
    "moved_target": ("Odkaz na přečíslované ustanovení", "Reference to a renumbered provision"),
    "future_target": ("Odkaz na ustanovení, které ještě neplatí", "Reference to a provision not yet in effect"),
    "incomplete_citation": ("Nepřesný odkaz", "Imprecise reference"),
    "repealed_act": ("Odkaz na zrušený předpis", "Reference to a repealed act"),
    "future_act": ("Odkaz na předpis, který ještě není účinný", "Reference to an act not yet in force"),
    "missing_act": ("Číslo předpisu, který neexistuje", "Number of an act that does not exist"),
    "wrong_act_number": ("Chybné číslo předpisu", "Wrong act number"),
    "duplicate": ("Dvě ustanovení se stejným označením", "Two provisions with the same designation"),
    "numbering_gap": ("Přeskočené číslo nebo písmeno", "Skipped number or letter"),
    "doubled_word": ("Zdvojené slovo", "Doubled word"),
    "impossible_date": ("Datum, které neexistuje", "Date that does not exist"),
    "reversed_range": ("Obrácené rozpětí", "Reversed range"),
    "abolished_authority": ("Úřad, který už neexistuje", "Authority that no longer exists"),
    "abolished_state": ("Stát nebo společenství, které už neexistuje", "State or community that no longer exists"),
    "abolished_currency": ("Měna, která už neplatí", "Currency no longer in use"),
    "repealed_code_name": ("Zrušený zákon uvedený jménem", "Repealed code cited by name"),
    # from the readings, docs/reading-protocol.md
    "contradiction": ("Rozpor dvou pravidel", "Two rules that contradict each other"),
    "gap": ("Mezera v pravidlech", "Gap in the rules"),
    "dead_rule": ("Pravidlo, které nelze použít", "Rule that can never apply"),
    "circular_definition": ("Definice kruhem", "Circular definition"),
    "term_conflict": ("Pojem vymezený dvakrát různě", "Term defined twice in different ways"),
    "opposite_meaning": ("Text říká opak zamýšleného", "Text says the opposite of what is meant"),
    "wrong_reference": ("Odkaz na nesprávné ustanovení", "Reference to the wrong provision"),
    "arithmetic": ("Chyba ve výpočtu nebo počtu", "Arithmetic or counting error"),
    "wording": ("Chyba ve formulaci", "Wording error"),
    "outdated": ("Zastaralé ustanovení", "Outdated provision"),
}


def names(act):
    return NAMES.get(act.kind, NAMES["ZAKON"] if act.kind.startswith("ZAKON") else NAMES["DEKRET"] if act.kind.startswith("DEKRET") else OTHER)


def day(date, lang):
    y, m, d = (int(x) for x in date.split("-"))
    return f"{d}. {MONTHS[m - 1]} {y}" if lang == "cs" else f"{d} {MONTHS_EN[m - 1]} {y}"


def cs(key, case="nom"):
    """'§ 5 odst. 2'; only 'příloha' and 'část' decline, the rest are abbreviations."""
    s = cite_label(key) if not isinstance(key, str) else key
    if case == "acc":
        s = s.replace("příloha", "přílohu").replace("položka", "položku").replace("část ", "část ")
    if case == "loc":
        s = s.replace("příloha", "příloze").replace("položka", "položce")
    return s


def en(key):
    """'Section 5(1)(f) point 2'"""
    s = cite_label(key) if not isinstance(key, str) else key
    s = re.sub(r"(§ \w+|čl\. \w+)((?: odst\. \w+)?)((?: písm\. \w+\))?)",
               lambda m: m[1] + re.sub(r" odst\. (\w+)", r"(\1)", m[2]) + re.sub(r" písm\. (\w+)\)", r"(\1)", m[3]), s)
    for a, b in (("§ ", "Section "), ("čl. ", "Article "), ("Čl. ", "Article "), ("odst. ", "paragraph "), ("písm. ", "letter "), ("bod ", "point "), ("příloha č. ", "Annex "), ("Příloha č. ", "Annex "),
                 ("příloha", "the Annex"), ("Příloha", "Annex"), ("část ", "Part "), ("Část ", "Part "), ("hlava ", "Title "), ("položka ", "item ")):
        s = s.replace(a, b)
    return s


def short_list(keys, name, word):
    """'§ 2 odst. 2 písm. c), f) a g)' instead of repeating the common part."""
    groups = []
    for k in keys:
        if groups and len(k) > 1 and groups[-1][0][:-1] == k[:-1] and groups[-1][0][-1].partition("_")[0] == k[-1].partition("_")[0]:
            groups[-1].append(k)
        else:
            groups.append([k])
    out = []
    for g in groups:
        rest = [re.sub(r":\d+$", "", k[-1].partition("_")[2]) + (")" if k[-1].startswith("pism_") else "") for k in g[1:]]
        if name is en and rest:
            if len(g[0]) > 1 and g[0][-1].startswith(("pism_", "odst_")) and "point" not in en(g[0]):
                rest = ["(" + x.rstrip(")") + ")" for x in rest]
        first = name(g[0]) if name is en else cs(g[0], "acc" if name is not cs else "nom")
        out.append(first if not rest else ", ".join([first, *rest[:-1]]) + f" {word} " + rest[-1])
    return listed(out, word)


def acc(key):
    return cs(key, "acc")


def listed(items, word):
    items = list(dict.fromkeys(items))
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + f" {word} " + items[-1]


def short_title(act, limit=110):
    t = re.sub(r"\s+", " ", act.title_cit or act.title or "").strip()
    return t if len(t) <= limit else t[:limit].rsplit(" ", 1)[0].rstrip(",;") + " …"


def named(act, case, lang):
    n = names(act)
    return f"{n[case]} č. {act.citation}" if lang == "cs" else f"{n[5]} No. {act.citation}"


def titled(act, case):
    t = short_title(act)
    m = re.match(r"(?:Ústavní zákon|Zákon|Vyhláška|Nařízení vlády)\s+", t)
    t = t[m.end():] if m else t
    sep = ", " if re.match(r"o |kter|jímž|k ", t) else " – "
    return named(act, case, "cs") + (sep + t if t else "")


def plural(n, one, few, many):
    return f"{n} {one if n == 1 else few if n < 5 else many}"


def amender(act):
    """What changed the law: an amendment or a ruling of the Constitutional Court. (nominative, its verb ending, "removed by …")"""
    if act.kind == "NALEZ":
        return f"nález Ústavního soudu č. {act.citation}", "", f"Constitutional Court ruling No. {act.citation}"
    return f"novela č. {act.citation}", "a", f"amendment No. {act.citation}"


def reference(f, acts):
    kind, src = f["kind"], acts[f["act_id"]]
    tgt = acts.get(f.get("target_act"))
    own = tgt is not None and tgt.id == src.id
    keys = f.get("keys") or []
    if tgt is not None:
        of_cs = names(tgt)[3] if own else named(tgt, 1, "cs")
        of_en = "of this act" if own else f"of {named(tgt, 0, 'en')}"
        in_cs = names(tgt)[4] if own else {"zákon": "v zákoně", "vyhláška": "ve vyhlášce", "nařízení vlády": "v nařízení vlády", "dekret": "v dekretu", "ústavní zákon": "v ústavním zákoně"}.get(
            names(tgt)[0], "v předpise") + f" č. {tgt.citation}"
    if keys:
        what_cs = short_list(keys, acc, "a")
        what_en = short_list(keys, en, "and")
        many = len(keys) > 1
        head_cs = f"Text odkazuje na {what_cs} {of_cs}."
        head_en = f"The text refers to {what_en} {of_en}."
    by = acts.get(f.get("broken_by"))
    on = f.get("broken_on")

    if kind == "missing_target":
        c = "Taková ustanovení" if many else "Takové ustanovení"
        up = keys[0][:-1]
        more_cs = more_en = ""
        if f.get("parent") and up and not many:
            more_cs = f" {cs(up)[0].upper() + cs(up)[1:]} tam je, ale bez této části."
            more_en = f" {en(up)[0].upper() + en(up)[1:]} is there, but without this part."
        return (f"{head_cs} {c} v účinném znění {'nejsou' if many else 'není'} a e-Sbírka {'je' if many else 'ho'} nevede ani ve starších zněních.{more_cs}",
                f"{head_en} {'They are' if many else 'It is'} not in the text in force, and e-Sbírka does not list {'them' if many else 'it'} in earlier versions either.{more_en}")
    if kind == "repealed_target":
        if f.get("placeholder"):
            a, b = "Z tohoto ustanovení zbylo jen označení a slovo „zrušeno“.", "Only its number and the word “repealed” are left."
            if by and on:
                who, _, who_en = amender(by)
                a = f"{a} " + (f"Zrušil ho {who}" if by.kind == "NALEZ" else f"Zrušila je novela provedená předpisem č. {by.citation}") + f" s účinností od {day(on, 'cs')}."
                b = f"{b} It was repealed by {who_en if by.kind == 'NALEZ' else named(by, 0, 'en')} with effect from {day(on, 'en')}."
            return f"{head_cs} {a}", f"{head_en} {b}"
        w = "tato ustanovení nejsou" if many else "toto ustanovení není"
        lost, gone = f.get("lost_on"), f.get("gone_on")
        if f.get("present"):                                 # the number was given to another rule
            return (f"{head_cs} Ustanovení, na které text mířil, ale od {day(lost, 'cs')} neplatí. Pod tímto číslem je dnes jiné ustanovení.",
                    f"{head_en} But the provision meant has been gone since {day(lost, 'en')}. Another provision now stands under that number.")
        more_cs = more_en = ""
        if lost:
            later = lost > (on or gone or "9")                # it lived on under another number for a while
            more_cs = f" Pravidlo, na které text mířil, {'dostalo jiné označení a ' if later else ''}neplatí od {day(lost, 'cs')}."
            more_en = f" The rule that was meant {'got another number and ' if later else ''}has been gone since {day(lost, 'en')}."
        if by and on:
            who, a, who_en = amender(by)
            if f.get("removed"):
                return (f"{head_cs} Od {day(on, 'cs')} tam {w}: odstranil{a} {'je' if many else 'ho'} {who}. Odkaz v textu zůstal.{more_cs}",
                        f"{head_en} {'They have' if many else 'It has'} been gone since {day(on, 'en')}, removed by {who_en}. The reference stayed in the text.{more_en}")
            return (f"{head_cs} Od {day(on, 'cs')} tam {w}. {who[0].upper() + who[1:]} toto místo změnil{a}, odkaz v textu zůstal.{more_cs}",
                    f"{head_en} {'They have' if many else 'It has'} not been there since {day(on, 'en')}, when {who_en} changed this place. The reference stayed in the text.{more_en}")
        if gone:
            return (f"{head_cs} Od {day(gone, 'cs')} tam {w}, odkaz v textu přesto je.{more_cs}",
                    f"{head_en} {'They have' if many else 'It has'} {'been gone' if f.get('removed', True) else 'not been there'} since {day(gone, 'en')}, yet the text {'' if f.get('late') else 'still '}refers to {'them' if many else 'it'}.{more_en}")
        return f"{head_cs} V účinném znění tam {w}.", f"{head_en} {'They are' if many else 'It is'} not in the text in force."
    if kind == "moved_target":
        news = [k for k in f.get("news") or [] if k]
        rest_cs = rest_en = ""
        if f.get("present", not f["proved"]):
            rest_cs, rest_en = "Pod číslem uvedeným v textu je dnes jiné ustanovení.", "Another provision now stands under the number given in the text."
        elif f.get("present", False) is not None:
            rest_cs, rest_en = "Pod číslem uvedeným v textu už žádné ustanovení není.", "Nothing is left under the number given in the text."
        gone = on or f.get("gone_on")
        if not news and f.get("replaced_on"):                # the number was given to another rule, which was then renumbered
            return (f"{head_cs} Toto místo ale od {day(f['replaced_on'], 'cs')} dostalo jiný obsah a později se číslování změnilo. {rest_cs}",
                    f"{head_en} But that place was given different content from {day(f['replaced_on'], 'en')}, and the numbering changed later. {rest_en}")
        if not news:                                         # renumbered, and then the words were replaced or repealed
            lost = f.get("lost_on")
            since_cs, since_en = (f"od {day(gone, 'cs')} " if gone else ""), (f" from {day(gone, 'en')}" if gone else "")
            end_cs, end_en = (f"od {day(lost, 'cs')} neplatí", f"has been gone since {day(lost, 'en')}") if lost else ("dostalo podstatně jiné znění", "has substantially different wording today")
            return (f"{head_cs} Ustanovení, na které text mířil, však bylo {since_cs}přečíslováno a {end_cs}. {rest_cs}",
                    f"{head_en} But the provision meant was renumbered{since_en} and {end_en}. {rest_en}")
        to_cs, to_en = short_list(news, cs, "a"), short_list(news, en, "and")
        if by and on:
            return (f"{head_cs} Novela č. {by.citation} ale ustanovení od {day(on, 'cs')} přečíslovala a tento obsah má dnes označení {to_cs}. {rest_cs}",
                    f"{head_en} Amendment No. {by.citation} renumbered the provisions from {day(on, 'en')}, and this content is now {to_en}. {rest_en}")
        if f.get("late") and gone and not f.get("present"):  # the citing words are younger: say what is certain
            return (f"{head_cs} Od {day(gone, 'cs')} tam ale {'taková ustanovení nejsou' if many else 'takové ustanovení není'}. Obsah, který {'tato označení měla' if many else 'toto označení mělo'} předtím, má dnes označení {to_cs}.",
                    f"{head_en} But {'they have' if many else 'it has'} not been there since {day(gone, 'en')}. The content that had {'these numbers' if many else 'this number'} before is now {to_en}.")
        since_cs = f" (od {day(gone, 'cs')})" if gone else ""
        since_en = f" (since {day(gone, 'en')})" if gone else ""
        return (f"{head_cs} Ustanovení však bylo přečíslováno a dnes má označení {to_cs}{since_cs}. {rest_cs}",
                f"{head_en} The provision has been renumbered and is now {to_en}{since_en}. {rest_en}")
    if kind == "future_target":
        d = f["starts"]
        if d > "2900":                                   # e-Sbírka's way to say that the day is not known yet
            return (f"{head_cs} Toto ustanovení ještě neplatí a den, od kterého platit začne, zatím není stanoven.", f"{head_en} That provision is not in effect yet, and no date has been set for it.")
        return f"{head_cs} Toto ustanovení začne platit až {day(d, 'cs')}.", f"{head_en} That provision takes effect only on {day(d, 'en')}."
    if kind == "incomplete_citation":
        news = [k for k in f.get("news") or [] if k]
        if f.get("near") == "extra":
            up = cs([s for s in keys[0]][:next(i for i, s in enumerate(keys[0]) if s.startswith("odst_"))])
            return (f"{head_cs} {up[0].upper() + up[1:]} se ale na číslované odstavce nedělí. Čtenář ho najde, označení však nesedí.",
                    f"{head_en} But {en(up)} has no numbered paragraphs. A reader can find it, yet the citation does not fit.")
        to_cs, to_en = short_list(news, cs, "a"), short_list(news, en, "and")
        choices = f.get("choices") or []
        if len(choices) > 1 and not many:
            return (f"{head_cs} Přesně takto označené ustanovení tam není; v odkazu chybí jeden stupeň. Stejné označení se přitom opakuje na více místech ({short_list(choices[:6], cs, 'a')}), takže není zřejmé, které je míněno.",
                    f"{head_en} Nothing there has exactly this designation; one level is missing from the citation. The same designation occurs in several places ({short_list(choices[:6], en, 'and')}), so it is not clear which one is meant.")
        why_cs = f" Odstavce {in_cs} přidala novela č. {by.citation} s účinností od {day(on, 'cs')}." if by and on else ""
        why_en = f" The paragraphs were introduced by amendment No. {by.citation} from {day(on, 'en')}." if by and on else ""
        return (f"{head_cs} Přesně takto označené ustanovení tam není; v odkazu chybí jeden stupeň. Nejbližší je {to_cs}.{why_cs}",
                f"{head_en} Nothing there has exactly this designation; one level is missing from the citation. The closest is {to_en}.{why_en}")
    if kind in ("repealed_act", "future_act"):
        n = f.get("occurrences", 1)
        g = {"zákon": ("Tento zákon byl zrušen", "nabude"), "vyhláška": ("Tato vyhláška byla zrušena", "nabude"), "nařízení vlády": ("Toto nařízení bylo zrušeno", "nabude")}.get(names(tgt)[0], ("Tento předpis byl zrušen", "nabude"))[0]
        if kind == "future_act":
            return (f"Text odkazuje na {titled(tgt, 2)}. Předpis ještě není účinný.", f"The text refers to {named(tgt, 0, 'en')}, which is not yet in force.")
        where = {"footnote": ("Poznámka pod čarou odkazuje na", "The footnote refers to")}.get(f["context"], ("Text odkazuje na", "The text refers to"))
        tail_cs = tail_en = ""
        if n > 1:
            tail_cs = f" V předpise jsou takové odkazy celkem {plural(n, '', '', '').strip()}." if n < 5 else f" V předpise je takových odkazů celkem {n}."
            tail_en = f" The act contains {n} such references."
        return (f"{where[0]} {titled(tgt, 2)}. {g} a od {day(tgt.repealed_on, 'cs')} už neplatí.{tail_cs}",
                f"{where[1]} {named(tgt, 0, 'en')}. It has been repealed and no longer applies since {day(tgt.repealed_on, 'en')}.{tail_en}")
    if kind == "missing_act":
        m = acts.get(f.get("meant"))
        return (f"Text uvádí předpis č. {f['target_cit']}. Ve Sbírce zákonů takový předpis není." + (f" Podle názvu jde nejspíš o {titled(m, 2)}." if m else ""),
                f"The text cites No. {f['target_cit']}. The Collection of Laws has no such act." + (f" Judging by the title, {named(m, 0, 'en')} is probably meant." if m else ""))
    if kind == "wrong_act_number":
        m = acts[f["meant"]]
        return (f"Text uvádí číslo {tgt.citation}, pod ním ale vyšel jiný předpis: {titled(tgt, 0)}. Název uvedený v textu patří předpisu č. {m.citation}.",
                f"The text gives the number {tgt.citation}, which belongs to a different act. The title given in the text belongs to No. {m.citation}.")
    raise KeyError(kind)


def quoted(s, n=70):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(" ,;:") + " …"


def other(f, acts):
    kind = f["kind"]
    if kind == "duplicate":
        lab = f["label"]
        a, b = quoted(f["other_text"]), quoted(f["quote"])
        if f.get("lists"):
            return (f"V jednom ustanovení jsou dva seznamy a oba začínají stejným označením. „{lab}“ proto může znamenat dvě různá místa: „{a}“ a „{b}“.",
                    f"One provision contains two lists that use the same designations, so “{en(lab)}” can mean two different places.")
        return (f"Označení {lab} mají dvě různá ustanovení: „{a}“ a „{b}“. Odkaz na ně není jednoznačný.",
                f"Two different provisions carry the designation {en(lab)}. A reference to it is ambiguous.")
    if kind == "numbering_gap":
        miss = f["missing_label"]
        return (f"Po ustanovení {f['label']} následuje rovnou {f['after_label']}. Označení {miss} chybí a e-Sbírka ho nevede ani ve starších zněních, nejde tedy o zrušené ustanovení.",
                f"{en(f['label'])[0].upper() + en(f['label'])[1:]} is followed directly by {en(f['after_label'])}. {en(miss)[0].upper() + en(miss)[1:]} is missing, and e-Sbírka does not list it in earlier versions, so it was not repealed.")
    if kind == "doubled_word":
        w = f["word"]
        return f"Slovo „{w}“ je v textu dvakrát za sebou.", f"The word “{w}” (Czech) appears twice in a row."
    if kind == "impossible_date":
        return f"Datum „{f['word']}“ v kalendáři není.", "The calendar has no such date: " + f["word"] + "."
    if kind == "reversed_range":
        return f"Rozpětí „{f['word']}“ jde od vyššího označení k nižšímu.", "The range runs from the higher designation to the lower one."
    o = next(x for x in OUTDATED if x[0] == f["name"])
    _, _, _, last, succ_cs, succ_en, name_cs, name_en, source = o
    n = f.get("occurrences", 1)
    end_cs, end_en = day(last, "cs"), day(last, "en")
    tail_cs = f" V předpise je takových míst celkem {n}." if n > 4 else f" V předpise jsou taková místa celkem {n}." if n > 1 else ""
    tail_en = f" The act has {n} such places." if n > 1 else ""
    src = f" (č. {source})" if source else ""
    src_en = f" (No. {source})" if source else ""
    if kind == "abolished_authority":
        plural_name = name_cs[0].islower() and name_cs.split()[0] in ("okresní", "federální", "národní", "finanční", "celní") or name_cs == "okresní správy sociálního zabezpečení"
        verb = "skončily" if plural_name else "skončil" if name_cs.startswith("Pozemkový") else "skončilo"
        return (f"Text počítá s úřadem, který už neexistuje: {name_cs} {verb} {end_cs}{src}. Dnes v této oblasti působí {succ_cs}.{tail_cs}",
                f"The text relies on an authority that no longer exists: {name_en} ceased on {end_en}{src_en}. Today the field is covered by {succ_en}.{tail_en}")
    if kind == "abolished_state":
        verb = "zanikla" if f["name"] == "ecb" else "přestala existovat"
        subj = "společenství, která už neexistují" if f["name"] == "es" else "státu, který už neexistuje"
        verb = "existovala do" if f["name"] == "es" else "existovala do"
        return (f"Text mluví o {'společenstvích, která už neexistují' if f['name'] == 'es' else 'státu, který už neexistuje'}: {name_cs} {verb} {end_cs}. Nahradila {'je' if f['name'] == 'es' else 'ji'} {succ_cs}.{tail_cs}",
                f"The text speaks of {'communities that no longer exist' if f['name'] == 'es' else 'a state that no longer exists'}: {name_en} existed until {end_en}. The successor is {succ_en}.{tail_en}")
    if kind == "abolished_currency":
        return (f"Částka je uvedena v korunách československých. Ty platily do {end_cs}, od měnové odluky se počítá v korunách českých (v poměru 1 : 1).{tail_cs}",
                f"The amount is given in Czechoslovak korunas, in use until {end_en}. Since the currency separation the Czech koruna applies (1:1).{tail_en}")
    return (f"Text se odvolává na {name_cs}. Ten platil do {end_cs}{src}; jeho látku dnes upravuje {succ_cs}.{tail_cs}",
            f"The text relies on {name_en}, in force until {end_en}{src_en}. The matter is now governed by {succ_en}.{tail_en}")


def explain(f, acts):
    return tuple(re.sub(r"(Sb|m\. s|…)\.\.", r"\1.", re.sub(r"…\.", "…", s)).strip() for s in (reference if f["family"] == "reference" else other)(f, acts))
