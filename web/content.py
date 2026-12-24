"""Labels and interface strings, always as (Czech, English). Numbers never appear here."""
import re
import unicodedata

SITE = ("České právo v Leanu", "Czech Law in Lean")

# slug per page: (Czech path, English path)
PAGES = {
    "home": ("", "en/"),
    "faults": ("nalezy/", "en/faults/"),
    "fault": ("nalez/", "en/fault/"),
    "acts": ("predpisy/", "en/acts/"),
    "act": ("predpis/", "en/act/"),
    "rules": ("pravidla/", "en/rules/"),
    "method": ("metodika/", "en/methodology/"),
    "doubtful": ("sporna-mista/", "en/doubtful/"),
}
NAV = [("faults", "Nálezy", "Faults"), ("acts", "Předpisy", "Acts"),
       ("rules", "Pravidla", "Rules"), ("method", "Metodika", "Methodology")]

# Faults the home page and README lead with: grave, in operative text, and clear to a reader without legal training.
# Chosen by hand; each went through the evidence check. Ids that disappear are replaced from summary.json.
LEAD = [
    "rea-1997-48-36c9692",   # fee for emergency care: the exemption names a benefit that was replaced
    "ref-1997-49-1279fd4",   # flying without a licence: the top fine moved to it by a renumbering slip
    "rea-2012-201-3ba79e2",  # two offences dropped out of the list of fines, against the government's own draft
    "rea-2009-40-e4c8625",   # the milder crime is never time-barred, the graver one is
    "rea-1992-114-7197069",  # levy for felling trees: the act setting its amount was never passed
    "rea-2000-258-18c11a5",  # no protective equipment: one offence, two maximum fines
    "rea-2011-427-1705252",  # the fine is said to stand in a subsection that has no amount
    "ref-2000-458-7cc6d24",  # a proved one
]

FAMILY = {
    "logic": ("Logika", "Logic"),
    "reference": ("Odkazy", "References"),
    "numbering": ("Číslování", "Numbering"),
    "wording": ("Text", "Wording"),
    "outdated": ("Zastaralé", "Outdated"),
}
FAMILY_LONG = {
    "logic": ("Ustanovení, která si odporují, podmínky, které nelze splnit, a případy, na které předpis zapomněl.",
              "Provisions that contradict each other, conditions nobody can meet, and cases the act leaves out."),
    "reference": ("Odkazy na ustanovení nebo předpis, který neexistuje, byl zrušen nebo dostal jiné číslo.",
                  "References to a provision or act that does not exist, was repealed or was renumbered."),
    "numbering": ("Dvě ustanovení se stejným označením, vynechaná písmena a přeházené pořadí.",
                  "Two provisions with the same label, skipped letters and labels out of order."),
    "wording": ("Zdvojená slova, neukončené věty a zbytky po novelách.",
                "Doubled words, unfinished sentences and leftovers of amendments."),
    "outdated": ("Názvy úřadů, předpisů a pojmů, které už právo nezná.",
                 "Names of authorities, acts and concepts the law no longer knows."),
}
BASIS = {
    "proved": ("Dokázáno", "Proved"),
    "mechanical": ("Strojová kontrola", "Mechanical check"),
    "reading": ("Dvojí čtení AI", "Double AI reading"),
}
BASIS_LONG = {
    "proved": ("Jádro Leanu ověřilo větu, podle které nález plyne z dat e-Sbírky. Neplyne z ní, že se zákonodárce zmýlil.",
               "The Lean kernel checked a theorem that the finding follows from the e-Sbírka data. It does not follow that the legislator erred."),
    "mechanical": ("Nález vyhledal program podle pevného pravidla. Formální důkaz k němu není.",
                   "A program found it by a fixed rule. There is no formal proof."),
    "reading": ("Text přečetla umělá inteligence a nález potvrdilo druhé, oddělené čtení týmž druhem modelu. Je to názor na smysl textu, ne důkaz.",
                "An AI read the text and a second, separate reading by the same kind of model confirmed the finding. It is a view on what the text means, not a proof."),
}
SEVERITY = {"high": ("Vysoká", "High"), "medium": ("Střední", "Medium"), "low": ("Nízká", "Low")}
SEVERITY_FULL = {"high": ("vysoká závažnost", "high severity"), "medium": ("střední závažnost", "medium severity"),
                 "low": ("nízká závažnost", "low severity")}
CONTEXT = {
    "operative": ("Vlastní text", "Operative text"),
    "annex": ("Příloha", "Annex"),
    "footnote": ("Poznámka pod čarou", "Footnote"),
    "transitional": ("Přechodné ustanovení", "Transitional provision"),
    "amending": ("Novelizační bod", "Amending point"),
    "historical": ("Historický předpis", "Historical act"),
}
STATUS = {"open": ("Trvá", "Open"), "confirmed": ("Potvrzeno", "Confirmed"), "fixed": ("Opraveno", "Fixed")}

# What the transcription into rules showed (results/rules.json, "nature"); in this order.
NATURE = {
    "drafting_error": ("Zřejmá chyba v textu", "Apparent drafting error"),
    "gap": ("Mezera v textu", "Gap in the text"),
    "open_question": ("Otevřená otázka", "Open question"),
    "policy": ("Volba zákonodárce, ne chyba", "A choice of the legislator, not a fault"),
}

# Fallback names of fault kinds; results/summary.json "kinds" overrides them.
KINDS = {}

# Documents behind the findings that went through the evidence check (review/high).
EVIDENCE = {
    "amendment": ("Novelizační bod", "Amending point"), "earlier_text": ("Dřívější znění", "Earlier wording"), "current_text": ("Platné znění", "Current wording"),
    "future_text": ("Budoucí znění", "Future wording"), "report": ("Důvodová zpráva nebo sněmovní tisk", "Explanatory report or parliamentary print"),
    "eu_law": ("Právo EU", "EU law"), "case_law": ("Judikatura", "Case law"), "commentary": ("Odborný text", "Commentary"), "authority": ("Vyjádření úřadu", "Statement of an authority"),
}
CASE_LAW = {
    "settles": ("Judikatura otázku řeší.", "Case law settles the question."),
    "touches": ("Našli jsme jen judikaturu, která se otázky dotýká, ale neřeší ji.", "We found only case law that touches on the question without settling it."),
    "none_found": ("Judikaturu k této otázce jsme hledali, ale nenašli. Neznamená to, že žádná není.", "We searched for case law on this question and found none. That does not mean there is none."),
}

# Parts of the list of faults; app.js filters by the same keys.
PARTS = {
    "grave": ("Závažné", "Serious"),
    "text": ("V textu předpisů", "In the text of acts"),
    "tidy": ("Drobnosti", "Minor"),
    "all": ("Všechno", "Everything"),
}

STRINGS = {
    "report": ("Nahlásit, že je nález špatně", "Report that this finding is wrong"),
    "not_found": ("Nenalezeno", "Not found"),
    "back_list": ("Zpět na seznam", "Back to the list"),
    "elsewhere": ("Jinde v seznamu: {n}.", "Elsewhere in the list: {n}."),
    "shown_of": ("Zobrazeno {a} z {n}", "Showing {a} of {n}"),
    "d_effect": ("Co to znamená v praxi", "What it means in practice"),
    "d_evidence": ("Doklady", "Evidence"),
    "d_against": ("Co mluví proti", "The case against"),
    "against_lang": ("", "The note is written in Czech."),
    "d_fix": ("Oprava", "Repair"),
    "loading": ("Načítám…", "Loading…"),
    "searching": ("Prohledávám texty…", "Searching the texts…"),
    "error": ("Data se nepodařilo načíst. Zkontrolujte připojení a zkuste stránku načíst znovu.",
              "The data could not be loaded. Check your connection and reload the page."),
    "none_faults": ("Těmto podmínkám neodpovídá žádný nález. Zkuste některý filtr zrušit.",
                    "No fault matches these conditions. Try removing a filter."),
    "none_acts": ("Žádný předpis neodpovídá hledání.", "No act matches the search."),
    "range": ("{a}–{b} z {n}", "{a}–{b} of {n}"),
    "prev": ("Předchozí", "Previous"),
    "next": ("Další", "Next"),
    "page_of": ("Strana {a} z {n}", "Page {a} of {n}"),
    "pager": ("Stránkování", "Pagination"),
    "remove": ("Zrušit filtr", "Remove filter"),
    "in_act": ("Předpis: {x}", "Act: {x}"),
    "broken_filter": ("Způsobila novela: {x}", "Caused by: {x}"),
    "broken_by": ("rozbil předpis {x}", "broken by {x}"),
    "since": ("od {x}", "since {x}"),
    "no_id": ("V adrese chybí označení nálezu.", "The address does not name a fault."),
    "no_fault": ("Nález {x} v datech není. Mohl být opraven nebo vyřazen při novém sestavení.",
                 "There is no fault {x} in the data. It may have been fixed or dropped in a newer build."),
    "no_act": ("Předpis {x} mezi účinnými předpisy není.", "Act {x} is not among the acts in force."),
    "back": ("Všechny nálezy", "All faults"),
    "back_acts": ("Všechny předpisy", "All acts"),
    "d_quote": ("Znění podle e-Sbírky", "Wording in e-Sbírka, in the Czech original"),
    "d_explain": ("V čem je problém", "What is wrong"),
    "d_quotes": ("Citovaná místa", "Quoted provisions, in the Czech original"),
    "d_second": ("Poznámka druhého čtenáře", "The second reader’s note"),
    "second_lang": ("", "The note is written in Czech."),
    "no_case_law": ("Judikatura k tomuto místu nebyla prohledána. Soudy mohly otázku už vyřešit.",
                    "Case law on this provision was not searched. The courts may have settled the question already."),
    "no_case_law_short": ("judikatura neprohledána", "case law not searched"),
    "d_facts": ("Údaje o nálezu", "Details"),
    "d_act": ("Předpis", "Act"),
    "d_place": ("Ustanovení", "Provision"),
    "d_target": ("Odkazuje na", "Refers to"),
    "d_broken": ("Rozbila novela", "Broken by"),
    "d_family": ("Druh", "Family"),
    "d_severity": ("Závažnost", "Severity"),
    "d_context": ("Kde v předpisu", "Where in the act"),
    "d_basis": ("O co se nález opírá", "What it rests on"),
    "d_status": ("Stav", "Status"),
    "d_lean": ("Věta v Leanu", "Lean theorem"),
    "d_id": ("Označení", "Identifier"),
    "effective": ("účinnost {x}", "effective {x}"),
    "unknown_break": ("Nezjištěno", "Not determined"),
    "source": ("Otevřít v e-Sbírce", "Open in e-Sbírka"),
    "copy": ("Kopírovat", "Copy"),
    "copied": ("Zkopírováno", "Copied"),
    "no_mark": ("Místo problému se v citaci nepodařilo přesně určit, proto není vyznačené.",
                "The exact place of the problem could not be located in the quote, so it is not marked."),
    "a_provs": ("Ustanovení", "Provisions"),
    "a_refs": ("Odkazy", "References"),
    "a_inrefs": ("Odkazuje sem", "Cited here"),
    "a_faults": ("Nálezy", "Faults"),
    "a_act": ("Předpis", "Act"),
    "a_amending": ("novela", "amending act"),
    "a_other": ("jiný dokument", "other document"),
    "a_caused": ("Tento předpis svými změnami způsobil {n} v účinných předpisech.",
                 "Amendments made by this act caused {n} in acts in force."),
    "a_none": ("V tomto předpisu jsme nic nenašli. Neznamená to, že v něm žádná chyba není.",
               "We found nothing in this act. That does not mean it has no faults."),
    "a_reading": ("Čtení umělou inteligencí", "AI reading"),
    "read_yes": ("Přečteno celé.", "Read in full."),
    "read_clean": ("Přečteno, bez nálezu.", "Read, nothing found."),
    "read_clean_more": ("Umělá inteligence přečetla celý předpis a čtením nevznikl žádný potvrzený nález.",
                        "An AI read the whole act and the reading led to no confirmed fault."),
    "read_counts": ("Potvrzených nálezů ze čtení: {n}.", "Confirmed faults from the reading: {n}."),
    "read_wait": ("Přečteno prvním čtenářem. Druhé čtení ještě není hotové, proto tu jeho výsledky mohou chybět.",
                  "Read by the first reader. The second reading is not finished, so its results may be missing here."),
    "read_part": ("Přečteno zčásti, zbytek textu ještě čeká.", "Read in part; the rest of the text is still to come."),
    "read_no": ("Zatím nepřečteno. Odkazy, číslování a slova zkontroloval jen program.",
                "Not read yet. Only a program has checked its references, numbering and wording."),
    "read_never": ("Čteme jen zákony. Tento předpis zkontroloval jen program.",
                   "We read statutes only. This act was checked by a program alone."),
    "a_doubts": ("Sporná místa, která mezi nálezy nepočítáme:", "Doubtful places, not counted as faults:"),
    "c_read": ("Přečteno", "Read"),
    "c_read_0": ("–", "–"), "c_read_1": ("zatím ne", "not yet"), "c_read_2": ("zčásti", "in part"), "c_read_3": ("celé", "in full"),
    "read_clean_tag": ("přečteno, bez nálezu", "read, nothing found"),
    "a_filter": ("Filtrovat nálezy tohoto předpisu", "Filter the faults of this act"),
    "a_not_in_force": ("Předpis není mezi účinnými předpisy v datech.", "The act is not among the acts in force in the data."),
    "a_since": ("Účinnost od {x}", "In force since {x}"),
    "theme_auto": ("Vzhled: podle systému", "Theme: system"),
    "theme_light": ("Vzhled: světlý", "Theme: light"),
    "theme_dark": ("Vzhled: tmavý", "Theme: dark"),
}
PLURALS = {
    "fault": (("nález", "nálezy", "nálezů"), ("fault", "faults")),
    "act": (("předpis", "předpisy", "předpisů"), ("act", "acts")),
    "provision": (("ustanovení", "ustanovení", "ustanovení"), ("provision", "provisions")),
    "reference": (("odkaz", "odkazy", "odkazů"), ("reference", "references")),
    "theorem": (("věta", "věty", "vět"), ("theorem", "theorems")),
    "statute": (("zákon", "zákony", "zákonů"), ("statute", "statutes")),
    "observation": (("poznatek", "poznatky", "poznatků"), ("observation", "observations")),
}


# What people call an act when they look for it; searched together with its title.
NICKNAMES = {
    "235/2004": "zákon o DPH", "586/1992": "zákon o daních z příjmů daň z příjmu", "89/2012": "OZ NOZ", "90/2012": "ZOK zákon o obchodních korporacích", "262/2006": "ZP pracovní právo",
    "40/2009": "TZ", "99/1963": "OSŘ", "141/1961": "trestní řád TŘ", "500/2004": "SŘ", "361/2000": "silniční zákon pravidla silničního provozu", "13/1997": "silniční zákon",
    "455/1991": "živnostenský zákon", "2/1993": "Listina základních práv a svobod LZPS", "1/1993": "Ústava ČR", "187/2006": "nemocenská", "155/1995": "důchody", "117/1995": "přídavek na dítě rodičovský příspěvek",
    "134/2016": "ZZVZ veřejné zakázky", "182/2006": "insolvence oddlužení", "106/1999": "stošestka informační zákon", "48/1997": "zdravotní pojištění", "326/1999": "cizinecký zákon", "561/2004": "školský zákon",
}


def act_title(title):
    """The data call the Labour Code "Zákon zákoník práce"; people do not."""
    m = re.match(r"Zákon ((?!o |kter)(?:\w+ ){0,2}(?:zákoník|řád|zákon)\b.*)", title or "", re.S)
    return m[1][0].upper() + m[1][1:] if m else title


def fold(s):
    """Lower case, no diacritics, single plain spaces. Must match fold() in assets/app.js."""
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if not "\u0300" <= c <= "\u036f")).strip()


def esbirka_url(act):
    m = re.search(r"(\w+)/(\d+)/([^/]+)$", act["key"])
    v = re.search(r"/(\d{4}-\d\d-\d\d)", act.get("version") or "")
    version = "/" + v[1] if v else ""
    return f"https://e-sbirka.gov.cz/{m[0]}{version}" if m else None
