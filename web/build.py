#!/usr/bin/env python3
"""Build the static site: data (tools/build_web_data.py), then the pages. Standard library only.

    python3 web/build.py                 real results -> web/build/site
    python3 web/build.py --fixtures      sample data  -> web/build/sample
    python3 web/build.py --serve 8000    build and serve locally
    --base-url https://example.org/x/    absolute canonical and hreflang addresses (optional)
"""
import argparse, functools, hashlib, html, json, re, shutil, subprocess, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote as urlquote

WEB = Path(__file__).resolve().parent
sys.path[:0] = [str(WEB), str(WEB.parent / "tools")]
import content as C  # noqa: E402
from build_web_data import wilson  # noqa: E402
from typo import typo, num, pct, plural, date, path_label, MONTHS_EN, NB  # noqa: E402

esc = functools.partial(html.escape, quote=True)
LANGS = ("cs", "en")


class Site:
    def __init__(self, fig, base_url):
        self.f, self.base, self.repo = fig, base_url and base_url.rstrip("/") + "/", None

    # -- helpers bound to a language --
    def at(self, lang):
        s = Site(self.f, self.base)
        s.repo = self.repo
        s.lang, s.li = lang, LANGS.index(lang)
        return s

    def t(self, cs, en):
        return typo((cs, en)[self.li], self.lang)

    def n(self, v, digits=0):
        return num(v, self.lang, digits)

    def count(self, v, key):
        return self.n(v) + NB + plural(v, C.PLURALS[key][self.li], self.lang)

    def href(self, page, **q):
        s = "&".join(f"{k}={urlquote(str(v), safe='/,')}" for k, v in q.items())
        return esc(self.root + C.PAGES[page][self.li] + ("?" + s if s else "")) or "./"

    # -- frame --
    def page(self, page, title, body, view=None, sub=("", ""), desc=None, attrs=""):
        path = C.PAGES[page][self.li] + sub[self.li]
        others = {l: C.PAGES[page][i] + sub[i] for i, l in enumerate(LANGS)}
        addr = lambda p: esc((self.base or self.root) + p) or "./"  # noqa: E731
        other = LANGS[1 - self.li]
        full = f"{title} – {C.SITE[self.li]}" if title else C.SITE[self.li]
        nav = "".join(f'<li><a href="{self.href(k)}"{" aria-current=page" if k == page else ""}>{(cs, en)[self.li]}</a></li>'
                      for k, cs, en in C.NAV)
        banner = ""
        if self.f["sample"]:
            banner = '<p class="sample"><strong>%s</strong> %s</p>' % (
                self.t("Ukázková data.", "Sample data."),
                self.t("Předpisy, nálezy i čísla na této stránce jsou smyšlené a slouží jen k vývoji.",
                       "The acts, faults and figures on this page are made up and serve development only."))
        links = "".join(f'<link rel="alternate" hreflang="{l}" href="{addr(p)}">' for l, p in others.items())
        doc = f"""<!DOCTYPE html>
<html lang="{self.lang}" data-root="{self.root}" data-version="{self.f['version']}"{f' data-repo="{esc(self.repo)}"' if self.repo else ''}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'">
<title>{full}</title>
<meta name="description" content="{esc(desc or self.t('Chyby v účinných českých předpisech: odkazy, které nikam nevedou, rozpory a mezery. Část nálezů je dokázaná v Leanu 4.', 'Faults in Czech law in force: references that lead nowhere, contradictions and gaps. Some are proved in Lean 4.'))}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{C.SITE[self.li]}"><meta property="og:title" content="{esc(full)}">
<meta property="og:description" content="{esc(desc or self.t('Chyby v účinných českých předpisech: odkazy, které nikam nevedou, rozpory a mezery.', 'Faults in Czech law in force: references that lead nowhere, contradictions and gaps.'))}"><meta property="og:locale" content="{'cs_CZ' if self.lang == 'cs' else 'en_GB'}">
<meta name="color-scheme" content="light dark">
{'<meta name="robots" content="noindex">' if self.f['sample'] else ''}
<link rel="canonical" href="{addr(path)}">{links}<link rel="alternate" hreflang="x-default" href="{addr(others['cs'])}">
<link rel="icon" href="{self.root}assets/icon.svg">
<link rel="stylesheet" href="{self.root}assets/style.css?v={self.f['assets']}">
<script src="{self.root}assets/theme.js?v={self.f['assets']}"></script>
<script src="{self.root}assets/strings.{self.lang}.js?v={self.f['assets']}" defer></script>
<script src="{self.root}assets/app.js?v={self.f['assets']}" type="module"></script>
</head>
<body>
<a class="skip" href="#main">{self.t('Přejít k obsahu', 'Skip to content')}</a>
{banner}
<header class="site"><div class="wrap">
<p class="name"><a href="{self.href('home')}"{' aria-current=page' if page == 'home' else ''}>{C.SITE[self.li]}</a></p>
<nav aria-label="{self.t('Hlavní navigace', 'Main navigation')}"><ul>{nav}</ul></nav>
<p class="lang"><a href="{esc(self.root + others[other]) or './'}" hreflang="{other}" lang="{other}" data-lang-switch="{esc(self.root + others[other]) or './'}">{'English' if other == 'en' else 'Česky'}</a></p>
</div></header>
<main id="main" class="wrap" tabindex="-1"{f' data-view="{view}"' if view else ''}{attrs}>
{body}
</main>
<footer class="site"><div class="wrap">
<p>{self.t('Úplná znění předpisů v e-Sbírce mají jen informativní povahu; závazné je znění vyhlášené ve Sbírce zákonů. Tyto stránky nejsou právní rada ani stanovisko žádného úřadu.',
           'Consolidated texts in e-Sbírka are informative only; the binding wording is the one promulgated in the Collection of Laws. This site is not legal advice and does not speak for any authority.')}</p>
<p>{self.t(f'Stav předpisů k {date(self.f["snapshot"], "cs")}. Zdroj: otevřená data e-Sbírky, Ministerstvo vnitra.',
           f'Law as of {date(self.f["snapshot"], "en")}. Source: e-Sbírka open data, Ministry of the Interior of the Czech Republic.')}</p>
{f"""<p><a href="{esc(self.repo)}" rel="noopener">{self.t('Zdrojový kód a data', 'Source code and data')}</a> (MIT, CC BY 4.0)</p>""" if self.repo else ''}
<p><button type="button" id="theme" hidden></button></p>
</div></footer>
</body>
</html>
"""
        return path, doc

    def fault_item(self, r, level=3):
        fid, label, q, explain, kind, by, family, basis, sev, ctx, on, cit, title, act, no_case_law = r
        bits = [f'<span class="basis"><i class="b-{basis}" aria-hidden="true"></i>{C.BASIS[basis][self.li]}</span>',
                f'<span{" class=strong" if sev == "high" else ""}>{C.SEVERITY_FULL[sev][self.li]}</span>']
        if ctx != "operative":
            bits.append(f"<span>{C.CONTEXT[ctx][self.li].lower()}</span>")
        if by:
            since = " " + C.STRINGS["since"][self.li].format(x=self.short(on)) if on else ""
            bits.append(f"<span>{C.STRINGS['broken_by'][self.li].format(x=esc(by))}{since}</span>")
        if no_case_law:
            bits.append(f"<span>{C.STRINGS['no_case_law_short'][self.li]}</span>")
        return (f'<li class="fault"><div class="where"><h{level}><a href="{self.href("fault", id=fid)}"><span lang="cs">{esc(label)}</span>'
                f'<span class="vh">, {esc(cit)}</span></a></h{level}><p class="act" lang="cs"><a href="{self.href("act", act=act)}">{esc(cit)}</a>'
                f'<span class="title">{esc(title)}</span></p></div><div class="what"><p class="kind">{esc(kind)}</p>'
                f'<p class="explain">{esc(explain)}</p><blockquote lang="cs"><p>{quote(q)}</p></blockquote><p class="meta">{"".join(bits)}</p></div></li>')

    def short(self, iso):
        y, m, d = iso[:4], int(iso[5:7]), int(iso[8:10])
        return f"{d}.{NB}{m}.{NB}{y}" if self.lang == "cs" else date(iso, "en")

    # -- figures, from summary.json with the corpus as fallback --
    @property
    def in_force(self):
        return (self.f["summary"].get("acts") or {}).get("in_force") or self.f["acts"]

    @property
    def provisions(self):
        return self.f["summary"].get("provisions") or self.f["provisions"]

    @property
    def references(self):
        r = self.f["summary"].get("references") or {}
        return r.get("checked") or r.get("total") or self.f["references"]


    # -- how much has been read (web/reading.py); None without review/ --
    @property
    def unread(self):
        r = self.f["reading"]
        # a few acts have no text in the source; a gap of that size is said in words, not called unfinished work
        return bool(r) and (r["waiting"] > 0 or r["part"] > 0 or r["read_chars"] < 0.999 * r["chars"])

    def reading_text(self):
        r = self.f["reading"]
        if not r:
            return ""
        share = pct(r["read_chars"] / r["chars"], self.lang)
        if not self.unread:
            return self.t(f"Umělá inteligence přečetla {self.n(r['read'])} z {self.n(r['acts'])} účinných zákonů. Novely a zákony o státním rozpočtu nečetla. Zbývající zákon č. 220/2026 Sb. nemá v e-Sbírce text. V {self.n(r['images'])} zákonech zůstaly nepřečtené přílohy, které jsou v datech jen jako obrázky. "
                          "Podněty posoudilo druhé čtení. Vyhlášky a nařízení vlády zkontroloval jen program.",
                          f"An AI has read {self.n(r['read'])} of {self.n(r['acts'])} statutes in force, leaving out amending acts and state budget acts. The remaining one, Act No. 220/2026, has no text in e-Sbírka. In {self.n(r['images'])} statutes, annexes that the data hold only as images were not read. "
                          "A second reading judged what the first one found. Decrees and government regulations were checked by a program only.")
        return self.t(f"Umělá inteligence zatím přečetla {self.count(r['read'], 'statute')} z celkových {self.n(r['acts'])}, tedy {share} jejich textu; začala nejdelšími. "
                      "Ostatní zákony, vyhlášky a nařízení vlády zkontroloval jen program. Rozpory a mezery v pravidlech program nepozná, proto jich zatím ukazujeme méně, než jich v zákonech nejspíš je.",
                      f"An AI has so far read {self.n(r['read'])} of {self.n(r['acts'])} statutes, or {share} of their text, starting with the longest. "
                      "The other statutes, decrees and government regulations were checked by a program only. A program cannot recognise contradictions and gaps in the rules, so we probably show fewer of them than there are.")


def quote(q):
    law = lambda s: re.sub(r"(?:§+|odst\.|písm\.|čl\.|č\.) [0-9a-z/]+\)?", r'<span class="nb">\g<0></span>', esc(s))  # noqa: E731
    return law(q[0]) + (f"<mark>{law(q[1])}</mark>" if q[1] else "") + law(q[2])


NA = ("zatím není k dispozici", "not available yet")


# --- pages -------------------------------------------------------------------------------------

def home(s):
    f = s.f
    op = f["operative"]
    n_op, high = sum(op["family"].values()), op["severity"].get("high", 0)
    ledger = [
        (0, s.in_force, s.t("účinných předpisů", "acts in force"), s.href("acts")),
        (0, s.references, s.t("zkontrolovaných odkazů", "references checked"), s.href("method")),
        (0, n_op, s.t(plural(n_op, C.PLURALS["fault"][0]) + " ve vlastním textu předpisů", "faults in operative text"), s.href("faults", part="text")),
        (1, high, s.t("z toho závažných, zvlášť ověřených", "of them serious, checked separately"), s.href("faults", part="grave")),
        (0, f["faults"] - n_op, s.t("drobností v poznámkách, přílohách a starých předpisech", "minor points in footnotes, annexes and old acts"), s.href("faults", part="tidy")),
    ]
    rows = "".join(f'<div{" class=sub" if sub else ""}><dt><a href="{h}">{esc(l)}</a></dt><dd>{s.n(v)}</dd></div>' for sub, v, l, h in ledger)

    def counts(key, v):
        return (f'<td class="num" data-label="{s.t("v textu", "operative")}">{s.n(op[key].get(v, 0))}</td>'
                f'<td class="num" data-label="{s.t("celkem", "total")}">{s.n(f["counts"][key].get(v, 0))}</td>')
    heads = f'<th scope="col" class="num">{s.t("Ve vlastním textu", "Operative text")}</th><th scope="col" class="num">{s.t("Celkem", "Total")}</th>'
    bases = "".join(
        f'<tr><th scope="row"><a href="{s.href("faults", basis=b)}"><span class="basis"><i class="b-{b}" aria-hidden="true"></i>{C.BASIS[b][s.li]}</span></a></th>'
        f'<td class="text">{s.t(*C.BASIS_LONG[b])}</td>{counts("basis", b)}</tr>' for b in C.BASIS)
    fams = "".join(
        f'<tr><th scope="row"><a href="{s.href("faults", family=k)}">{C.FAMILY[k][s.li]}</a></th>'
        f'<td class="text">{s.t(*C.FAMILY_LONG[k])}</td>{counts("family", k)}</tr>' for k in C.FAMILY)
    reading = f"""
<section class="notice" aria-labelledby="h-r"><h2 id="h-r">{s.t('Čtení ještě pokračuje', 'The reading is still under way') if s.unread else s.t('Co jsme přečetli', 'What we have read')}</h2>
<p>{s.reading_text()}</p><p><a href="{s.href('method')}#cteni">{s.t('Rozsah čtení podrobně', 'The extent of the reading in detail')}</a></p></section>
""" if f["reading"] else ""
    quick = ", ".join(f'<a href="{s.href("act", act=k)}">{s.t(cs, en)}</a>' for k, cs, en in (
        ("sb/2006/262", "zákoník práce", "Labour Code"), ("sb/2012/89", "občanský zákoník", "Civil Code"), ("sb/2021/283", "stavební zákon", "Building Act"), ("sb/2000/361", "pravidla silničního provozu", "Road Traffic Act")))
    body = f"""
<div class="hero">
<div><h1 class="vh">{C.SITE[s.li]}</h1>
<p class="lead">{s.t('V českých zákonech a vyhláškách hledáme chyby: odkazy, které nikam nevedou, pravidla, která si odporují, a pokuty, u kterých zákon zapomněl na částku.',
  'We look for faults in Czech statutes and decrees: references that lead nowhere, rules that contradict each other, and offences for which the act forgot to set the fine.')}</p>
<form class="search" role="search" action="{s.href('faults')}"><input type="hidden" name="part" value="text"><label for="q">{s.t('Co vás zajímá?', 'What are you looking for?')}</label>
<div class="field"><input id="q" name="q" type="search" autocomplete="off" placeholder="{s.t('třeba pokuta nebo 262/2006', 'Czech word or 262/2006')}"><button>{s.t('Hledat', 'Search')}</button></div>
<p class="quick">{s.t('Nebo rovnou', 'Or go straight to')}: {quick}</p></form></div>
<div class="ledger"><dl>{rows}</dl><p class="small">{s.t(f'Stav k {date(f["snapshot"])}. Poznámky pod čarou nejsou závazné, proto je počítáme zvlášť.', f'As of {date(f["snapshot"], "en")}. Footnotes are not binding, so we count them separately.')}</p></div>
</div>

<section aria-labelledby="h-f"><div class="head"><h2 id="h-f">{s.t('Závažné nálezy na ukázku', 'A selection of serious faults')}</h2><p><a href="{s.href('faults', part='grave')}">{s.t(f'Všechny závažné ({s.n(high)})', f'All serious faults ({s.n(high)})')}</a></p></div>
<p class="intro">{s.t('Závažný je pro nás nález, který může změnit, kdo a kolik zaplatí nebo co je dovoleno. Ke každému jsme hledali doklady i to, co mluví proti. Právník je zatím neposoudil.', 'We call a fault serious if it can change who pays, how much, or what is allowed. For each one we looked for documents and for the case against it. No lawyer has assessed them yet.')}</p>
{'' if s.li == 0 else '<p class="small">Quotations are in the Czech original. The problem is marked in red; the explanation follows in English.</p>'}
<ol class="faults">{''.join(s.fault_item(r) for r in f['featured'][s.lang])}</ol></section>
{reading}
<section aria-labelledby="h-p"><h2 id="h-p">{s.t('Co znamená „dokázáno“', 'What “proved” means')}</h2>
<div class="cols"><div><h3>{s.t('Znamená to', 'It means')}</h3><ul>
<li>{s.t('Strukturu a odkazy předpisů jsme převedli do jazyka Lean 4, ve kterém lze tvrzení dokázat. Jeho jádro ověřilo, že nález plyne z dat e-Sbírky, třeba že text odkazuje na § 60 a předpis v datech žádný § 60 nemá.',
         'We have written the structure and references of the acts in Lean 4, a language in which claims can be proved. The Lean kernel has checked that the finding follows from the e-Sbírka data. For example, that a text refers to § 60 and the act has no § 60 in the data.')}</li>
<li>{s.t('Důkaz si může kdokoli spustit znovu na vlastním počítači a nemusí nám věřit.',
         'Anyone can run the proof again on their own computer and need not trust us.')}</li></ul></div>
<div><h3>{s.t('Neznamená to', 'It does not mean')}</h3><ul>
<li>{s.t('Že se zákonodárce zmýlil. Odkaz mohl ponechat záměrně a chyba může být i v datech.',
         'That the legislator made a mistake. The reference may be deliberate, and the data itself may be wrong.')}</li>
<li>{s.t('Že je ustanovení neplatné nebo se nepoužije. To posuzují soudy a úřady.',
         'That the provision is void or does not apply. That is for courts and authorities to decide.')}</li></ul></div></div>
<table class="defs"><caption>{s.t('U každého nálezu uvádíme, o co se opírá', 'Every fault says what it rests on')}</caption>
<thead><tr><th scope="col">{s.t('Podklad', 'Basis')}</th><th scope="col">{s.t('Co za ním stojí', 'What stands behind it')}</th>{heads}</tr></thead><tbody>{bases}</tbody></table>
</section>

<section aria-labelledby="h-k"><h2 id="h-k">{s.t('Co hledáme', 'What we look for')}</h2>
<table class="defs"><thead><tr><th scope="col">{s.t('Druh', 'Family')}</th><th scope="col">{s.t('Čeho se týká', 'What it covers')}</th>{heads}</tr></thead><tbody>{fams}</tbody></table></section>

<section class="notice" aria-labelledby="h-n"><h2 id="h-n">{s.t('Než něco z toho použijete', 'Before you use any of this')}</h2>
<p>{s.t('Pracujeme s úplnými zněními z e-Sbírky. Ta jsou jen informativní, závazné je znění vyhlášené ve Sbírce zákonů. Nálezy nejsou právní rada; než z nich něco vyvodíte, ověřte si je ve zdroji, na který každý z nich odkazuje.',
        'We work with the consolidated texts in e-Sbírka. They are informative only; the binding wording is the one promulgated in the Collection of Laws. The faults are not legal advice. Before you rely on one, check it in the source it links to.')}</p>
<p><a href="{s.href('method')}">{s.t('Jak kontrola funguje a jak je spolehlivá', 'How the check works and how reliable it is')}</a></p></section>"""
    return s.page("home", "", body)


def faults(s):
    enums = [("family", s.t("Druh", "Family"), C.FAMILY), ("basis", s.t("Podklad", "Basis"), C.BASIS),
             ("severity", s.t("Závažnost", "Severity"), C.SEVERITY), ("context", s.t("Kde v předpisu", "Where in the act"), C.CONTEXT)]
    groups = ""
    for key, name, opts in enums:
        items = "".join(
            f'<label><input type="checkbox" name="{key}" value="{v}">'
            + (f'<span class="basis"><i class="b-{v}" aria-hidden="true"></i>{lab[s.li]}</span>' if key == "basis" else f"<span>{lab[s.li]}</span>")
            + f'<span class="n" data-count="{key}-{v}">{s.n(s.f["counts"][key].get(v, 0))}</span></label>' for v, lab in opts.items())
        groups += f"<fieldset><legend>{name}</legend>{items}</fieldset>"
    nd = len(s.f["doubtful"][s.lang])
    doubt = f"""<p class="intro">{s.t('Místa, u kterých si ani druhý čtenář nebyl jistý, mezi nálezy nejsou.', 'Places where even the second reader was not sure are not among the faults.')} <a href="{s.href('doubtful')}">{s.t('Sporná místa', 'Doubtful places')} ({s.n(nd)})</a></p>
""" if nd else ""
    op = sum(s.f["operative"]["family"].values())
    sizes = dict(grave=s.f["counts"]["severity"].get("high", 0), text=op, tidy=s.f["faults"] - op, all=s.f["faults"])
    parts = "".join(f'<li><a href="{s.href("faults", part=k)}" data-part="{k}">{s.t(*v)} <span class="n">{s.n(sizes[k])}</span></a></li>' for k, v in C.PARTS.items())
    body = f"""
<h1>{s.t('Nálezy', 'Faults')}</h1>
<nav class="parts" aria-label="{s.t('Části seznamu', 'Parts of the list')}"><ul>{parts}</ul></nav>
{doubt}<form class="search-form" role="search" action="">
<div class="search"><label for="q">{s.t('Hledat v nálezech', 'Search the faults')}</label>
<div class="field"><input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="{s.t('slovo, § nebo číslo předpisu', 'Czech word, § or act number')}"><button>{s.t('Hledat', 'Search')}</button></div></div>
<div class="browse">
<details class="filters"><summary>{s.t('Filtry', 'Filters')} <span class="active"></span></summary>
<fieldset><legend><label for="f-act">{s.t('Předpis', 'Act')}</label></legend><input id="f-act" list="acts" autocomplete="off" placeholder="{s.t('číslo nebo název', 'number or Czech title')}"><datalist id="acts"></datalist></fieldset>
{groups}</details>
<div class="results">
<div class="bar"><p role="status" tabindex="-1" class="count">{s.t('Načítám…', 'Loading…')}</p>
<p class="sort"><label for="sort">{s.t('Řadit podle', 'Sort by')}</label> <select id="sort" name="sort"><option value="">{s.t('závažnosti', 'severity')}</option><option value="recent">{s.t('nejnovější příčiny', 'most recent cause')}</option><option value="act">{s.t('předpisu', 'act')}</option></select></p></div>
<div class="chips"></div><p class="clear"><button type="button" class="reset" hidden>{s.t('Zrušit hledání a filtry', 'Clear search and filters')}</button></p>
<noscript><p class="note">{s.t('Seznam nálezů potřebuje zapnutý JavaScript.', 'The list of faults needs JavaScript.')}</p></noscript>
<h2 class="vh">{s.t('Seznam', 'List')}</h2><ol class="faults"></ol>
<nav class="pager" aria-label="{s.t('Stránkování', 'Pagination')}"></nav>
</div></div></form>"""
    return s.page("faults", s.t("Nálezy", "Faults"), body, view="faults")


def fault(s):
    body = f"""<p class="back"><a href="{s.href('faults')}">{C.STRINGS['back'][s.li]}</a></p>
<div id="record" class="record"><p class="note">{C.STRINGS['loading'][s.li]}</p><noscript><p class="note">{s.t('Zobrazení nálezu potřebuje zapnutý JavaScript.', 'Showing a fault needs JavaScript.')}</p></noscript></div>"""
    return s.page("fault", s.t("Nález", "Fault"), body, view="fault", attrs=f' data-shards="{s.f["detail_shards"]}"')


def doubtful(s):
    items = s.f["doubtful"][s.lang]

    def place(q):
        _, cit, label, href, text = q
        name = esc(cit) + (", " + esc(label) if label else "")
        link = f'<a href="{esc(href)}" rel="noopener">{name}</a>' if href else name
        return f'<li><p class="place">{link}</p><blockquote><p>{quote([text, "", ""])}</p></blockquote></li>'

    def item(d):
        key, cit, title = d["act"]
        note = ' (in Czech)' if s.lang == "en" and d["second_lang"] == "cs" else ""
        more = f"""<details class="more"><summary>{C.STRINGS['d_quotes'][s.li]} ({len(d['quotes'])})</summary><ol class="places" lang="cs">{''.join(map(place, d['quotes']))}</ol></details>""" if len(d["quotes"]) > 1 else ""
        return f"""<li class="fault" id="{esc(d['id'])}"><div class="where"><h2><a href="{esc(d['url'])}" rel="noopener" lang="cs">{esc(d['label'])}</a></h2>
<p class="act" lang="cs"><a href="{s.href('act', act=key)}">{esc(cit)}</a><span class="title">{esc(title)}</span></p></div>
<div class="what"><p class="kind">{esc(d['kind'])}?</p><p class="explain">{esc(d['explain'])}</p><blockquote lang="cs"><p>{quote(d['quote'])}</p></blockquote>
<p class="why"><strong>{s.t('Proč je to sporné', 'Why it is doubtful')}{note}:</strong> <span lang="{d['second_lang']}">{esc(typo(d['second'], d['second_lang']))}</span></p>
{f'<p class="warn">{C.STRINGS["no_case_law"][s.li]}</p>' if d['no_case_law'] else ''}{more}</div></li>"""
    body = f"""<p class="back"><a href="{s.href('faults')}">{C.STRINGS['back'][s.li]}</a></p>
<h1>{s.t('Sporná místa', 'Doubtful places')}</h1>
<p class="intro">{s.t('První čtenář tu viděl chybu, druhý ji nedokázal potvrdit ani vyvrátit. Do žádného počtu nálezů tato místa nevstupují. Někdy by stačila judikatura nebo důvodová zpráva, jindy jde o výklad, na kterém se lze rozumně neshodnout.',
   'The first reader saw a fault here; the second could neither confirm nor refute it. These places are not in any count of faults. Sometimes case law or an explanatory memorandum would settle the matter, sometimes it is a question on which reasonable readers can differ.')}</p>
<form class="search-form" role="search" hidden><div class="search"><label for="q">{s.t('Hledat ve sporných místech', 'Search the doubtful places')}</label><div class="field"><input id="q" type="search" autocomplete="off" placeholder="{s.t('slovo, § nebo číslo předpisu', 'Czech word, § or act number')}"></div></div></form>
<p class="count intro" role="status" tabindex="-1">{s.t('Počet míst', 'Number of places')}: {s.n(len(items))}</p>
<ol class="faults">{''.join(map(item, items)) or f'<li class="note">{s.t("Žádná sporná místa teď nejsou.", "There are no doubtful places at the moment.")}</li>'}</ol>
<p><button type="button" class="button show-more" hidden>{s.t('Zobrazit další', 'Show more')}</button></p>"""
    return s.page("doubtful", s.t("Sporná místa", "Doubtful places"), body, view="doubtful")


def acts(s):
    body = f"""
<h1>{s.t('Předpisy', 'Acts')}</h1>
<p class="intro">{s.t('Účinné předpisy Sbírky zákonů. U každého je počet ustanovení, odkazů, které z něj vedou, a nálezů. Sloupec Přečteno říká, zda ho četla i umělá inteligence; čteme jen zákony.',
  'Acts of the Czech Collection of Laws in force, each with the number of its provisions, of the references it makes and of its faults. The column Read says whether an AI has read it too; we read statutes only. Titles are in Czech.')}</p>
<form role="search" action="" class="search-form">
<div class="search"><label for="q">{s.t('Hledat předpis', 'Search the acts')}</label>
<div class="field"><input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="{s.t('číslo nebo název', 'number or Czech title')}"><button>{s.t('Hledat', 'Search')}</button></div></div>
<div class="bar"><p role="status" tabindex="-1" class="count">{s.t('Načítám…', 'Loading…')}</p>
<p class="only"><label><input type="checkbox" name="only" value="faults"> {s.t('jen předpisy s nálezem', 'only acts with faults')}</label></p>
<p class="only"><label><input type="checkbox" name="read" value="1"> {s.t('jen přečtené', 'only those read')}</label></p>
<p class="sort"><label for="sort">{s.t('Řadit podle', 'Sort by')}</label> <select id="sort" name="sort"><option value="">{s.t('počtu nálezů', 'number of faults')}</option><option value="refs">{s.t('počtu odkazů', 'number of references')}</option><option value="provs">{s.t('počtu ustanovení', 'number of provisions')}</option><option value="newest">{s.t('roku, od nejnovějších', 'year, newest first')}</option><option value="oldest">{s.t('roku, od nejstarších', 'year, oldest first')}</option></select></p></div></form>
<noscript><p class="note">{s.t('Seznam předpisů potřebuje zapnutý JavaScript.', 'The list of acts needs JavaScript.')}</p></noscript>
<div class="table"><table class="acts"><thead><tr><th scope="col">{s.t('Předpis', 'Act')}</th><th scope="col">{s.t('Ustanovení', 'Provisions')}</th><th scope="col">{s.t('Odkazy', 'References')}</th><th scope="col">{s.t('Přečteno', 'Read')}</th><th scope="col">{s.t('Nálezy', 'Faults')}</th></tr></thead><tbody></tbody></table></div>
<nav class="pager" aria-label="{s.t('Stránkování', 'Pagination')}"></nav>"""
    return s.page("acts", s.t("Předpisy", "Acts"), body, view="acts")


def act(s):
    body = f"""<p class="back"><a href="{s.href('acts')}">{C.STRINGS['back_acts'][s.li]}</a></p>
<div id="record" class="record act-record"><p class="note">{C.STRINGS['loading'][s.li]}</p><noscript><p class="note">{s.t('Zobrazení předpisu potřebuje zapnutý JavaScript.', 'Showing an act needs JavaScript.')}</p></noscript></div>"""
    return s.page("act", s.t("Předpis", "Act"), body, view="act", attrs=f' data-shards="{s.f["act_shards"]}"')


def slug(m):
    raw = m.get("id") or C.fold(f"{m['act']} {m['title_cs']}")
    return re.sub(r"[^a-z0-9]+", "-", C.fold(raw)).strip("-")


def rules(s):
    intro = s.t("Vybrané části zákonů jsme přepsali do Leanu tak, aby se daly spustit: zadáte skutkové okolnosti a pravidlo vrátí výsledek. O pravidlech pak dokazujeme věty, například že lhůta nikdy nevyjde záporná.",
                "We have written selected parts of the codes in Lean so that they can be run: you give the facts and the rule returns the outcome. We then prove theorems about the rules, for example that a period never comes out negative.")
    caveat = s.t("Přepis je náš výklad textu. Lean ověřuje věty o přepsaném pravidle, ne to, že přepis odpovídá úmyslu zákonodárce.",
                 "The transcription is our reading of the text. Lean checks theorems about the transcribed rule, not that the transcription matches what the legislator intended.")
    mods = (s.f["rules"] or {}).get("modules", [])
    if mods:
        lst = "".join(
            f'<li><h2><a href="{slug(m)}/">{esc(s.t(m["title_cs"], m["title_en"]))}</a></h2><p class="act" lang="cs">{esc(typo(m["_act"][1]))}{", " if m.get("sections") else ""}{esc(sections(m))}</p>'
            f'<p class="small">{s.count(len(m.get("theorems", [])), "theorem")}{", " + s.count(len(m["findings"]), "observation") if m.get("findings") else ""}</p></li>' for m in mods)
        lst = f'<ol class="modules">{lst}</ol>'
    else:
        lst = f'<p class="note">{s.t("Pravidla zatím nejsou k dispozici.", "The rules are not available yet.")}</p>'
    return s.page("rules", s.t("Pravidla", "Rules"), f'<h1>{s.t("Pravidla", "Rules")}</h1><p class="intro">{intro}</p><p class="intro">{caveat}</p>{lst}')


def sections(m):
    return typo(", ".join(m.get("sections", [])))


def rule_module(s, m):
    a = m["_act"]
    name = f'<a href="{s.href("act", act=a[0])}">{esc(typo(a[1]))}</a>' if a[3] else esc(typo(a[1]))
    thms = "".join(f"""<li class="thm"><div class="where"><h3 lang="cs">{esc(place(x.get('path')))}</h3>{f'<p class="act" lang="cs">{esc(typo(x["act"] if x["act"].endswith("Sb.") else x["act"] + " Sb."))}</p>' if x.get('act') else ''}</div><div class="what">
<p class="statement">{esc(s.t(x['statement_cs'], x['statement_en']))}</p>
{f'<blockquote lang="cs"><p>{quote([x["quote"], "", ""])}</p></blockquote>' if x.get('quote') else ''}
<p class="small"><code>{re.sub(r'([._])', r'\1<wbr>', esc(x['name']))}</code></p></div></li>""" for x in m.get("theorems", []))
    order = list(C.NATURE)

    def note(i):
        why = f"""<details class="more"><summary>{C.STRINGS['d_second'][s.li]}</summary><p lang="cs">{esc(typo(i['verdict_reason']))}</p></details>""" if i.get("verdict_reason") else ""
        head = f'<div class="where"><h3>{C.NATURE[i["nature"]][s.li]}</h3></div>' if i.get("nature") else ""
        return f'<li class="fault">{head}<div class="what"><p class="explain">{esc(s.t(i["text_cs"], i["text_en"]))}</p>{why}</div></li>'

    def notes(key):
        rank = lambda i: -1 if isinstance(i, str) else order.index(i["nature"]) if i.get("nature") else len(order)  # noqa: E731
        return "".join(s.fault_item(s.f["rule_rows"][s.lang][i]) if isinstance(i, str) else note(i) for i in sorted(m.get(key, []), key=rank))
    items, unsure, no = notes("findings"), notes("doubtful"), len(m.get("rejected", []))
    assume = m.get(f"assumptions_{s.lang}")
    refused = f'<p class="small">{s.t("Zamítnutých podnětů", "Rejected by the second reader")}: {s.n(no)}</p>' if no else ""
    body = f"""<p class="back"><a href="../">{s.t('Všechna pravidla', 'All rules')}</a></p>
<header class="record-head"><h1>{esc(s.t(m['title_cs'], m['title_en']))}</h1><p class="lead-act" lang="cs">{name}{', ' + esc(typo(a[2])) if a[2] else ''}</p>
{f'<p lang="cs">{esc(sections(m))}</p>' if m.get('sections') else ''}</header>
{f'<p class="intro">{esc(s.t(m["summary_cs"], m["summary_en"]))}</p>' if m.get('summary_cs') and m.get('summary_en') else ''}
<section aria-labelledby="h-t"><h2 id="h-t">{s.t('Dokázané věty', 'Proved theorems')}</h2><ol class="faults">{thms or f'<li class="note">{NA[s.li]}</li>'}</ol></section>
{f'<section aria-labelledby="h-a"><h2 id="h-a">{s.t("Co model zjednodušuje a předpokládá", "What the model simplifies and assumes")}</h2><p>{esc(typo(assume, s.lang))}</p></section>' if assume else ''}
{f'<section aria-labelledby="h-n"><h2 id="h-n">{s.t("Co se při přepisu ukázalo", "What the transcription revealed")}</h2><p>{s.t("Každý poznatek ověřilo druhé čtení. Ne každý je chyba a do počtu nálezů je nezahrnujeme.", "A second reading confirmed each observation. Not every one is a fault, and we do not include them in the count of faults.")}</p><ol class="faults">{items}</ol>{refused}</section>' if items else ''}
{f'<section aria-labelledby="h-d"><h2 id="h-d">{s.t("Co zůstalo sporné", "What remains doubtful")}</h2><p>{s.t("Druhé čtení to nepotvrdilo ani nevyvrátilo.", "The second reading neither confirmed nor refuted this.")}</p><ol class="faults">{unsure}</ol></section>' if unsure else ''}"""
    sub = (slug(m) + "/", slug(m) + "/")
    return s.page("rules", s.t(m["title_cs"], m["title_en"]), body, sub=sub)


def place(path):
    return path_label(path) or typo(path or "")


PRIOR = [
    ("pavelkudrna83/lean-czech-law", "personix.org", "https://personix.org/failing-state/law",
     "Kontrola konzistence českého práva z otevřených dat e-Sbírky a Poslanecké sněmovny s důkazy v Leanu 4. Dohledává také novelu, která odkaz rozbila.",
     "A consistency check of Czech law from the open data of e-Sbírka and the Chamber of Deputies, with proofs in Lean 4. It also traces the amendment that broke a reference."),
    ("thewulf7/lean-cz-law", "zurnalka.cz", "https://zurnalka.cz",
     "Formální ověřování účinných českých zákonů v Leanu 4 a Rustu, zveřejněné na webu Žurnálka.",
     "Formal verification of Czech laws in force in Lean 4 and Rust, published on the Žurnálka site."),
    ("darwin/lean-cz-taxes", None, None,
     "Spustitelný model českých daní a pojistného v Leanu 4, který porovnává daňové scénáře.",
     "An executable Lean 4 model of Czech taxes and insurance contributions that compares tax scenarios."),
    ("lexifina/lean-us-law", None, None,
     "Účinné právo Spojených států v Leanu 4. Z něj vychází uspořádání celého projektu.",
     "The law of the United States in force, in Lean 4. The layout of this project follows it."),
    ("MartinMikusat/lean-slovak-law", None, None,
     "Slovenské právo ze Slov-Lexu v Leanu 4 s měřením přesnosti a dvojjazyčným prohlížečem.",
     "Slovak law from Slov-Lex in Lean 4, with a precision audit and a bilingual browser."),
]


def method(s):
    f, sm = s.f, s.f["summary"]
    T = s.t
    li = s.li
    prec = f["precision_rows"]
    if prec:
        P = f["precision_rows"]

        def line(name, key=None, sub=""):
            some = [r for r in P if key is None or key(r)]
            n, k, u = (sum(r[x] for r in some) for x in ("sampled", "correct", "unclear"))
            if not n:
                return ""
            lo, hi = wilson(k, n)
            return (f'<tr><th scope="row">{name}{f"""<span class="sub">{sub}</span>""" if sub else ""}</th><td data-label="{T("Vzorek", "Sample")}">{s.n(n)}</td><td data-label="{T("Správně", "Correct")}">{s.n(k)}</td>'
                    f'<td data-label="{T("Nejasné", "Unclear")}">{s.n(u)}</td><td data-label="{T("Přesnost", "Precision")}">{pct(k / n, s.lang)}</td>'
                    f'<td data-label="{T("95% interval", "95% interval")}">{pct(lo, s.lang)} – {pct(hi, s.lang)}</td></tr>')
        rows = line(f'<strong>{T("Celý vzorek", "Whole sample")}</strong>')
        rows += "".join(line(C.CONTEXT[c][li], lambda r, c=c: r.get("context") == c) for c in ("operative", "annex", "footnote"))
        rows += "".join(line(C.FAMILY[k][li], lambda r, k=k, x=x: (r["family"], r["basis"]) == (k, x), C.BASIS[x][li].lower()) for k in C.FAMILY for x in C.BASIS)
        p = f["precision"]
        how = p.get(f"method_{s.lang}") or T('Z každé skupiny se náhodně vybral vzorek nálezů a každý se znovu posoudil proti textu v e-Sbírce. Nejasné případy počítáme jako nesprávné.',
            'A random sample of faults was drawn from each group and each one was judged again against the text in e-Sbírka. Unclear cases count as incorrect.')
        precision = f"""<p>{T('Přesnost je podíl správných nálezů ve vzorku.', 'Precision is the share of correct faults in the sample.')} {esc(typo(how, s.lang))}</p>
<div class="table"><table class="data"><thead><tr><th scope="col">{T('Skupina', 'Group')}</th><th scope="col">{T('Vzorek', 'Sample')}</th><th scope="col">{T('Správně', 'Correct')}</th><th scope="col">{T('Nejasné', 'Unclear')}</th><th scope="col">{T('Přesnost', 'Precision')}</th><th scope="col">{T('95% interval', '95% interval')}</th></tr></thead><tbody>{rows}</tbody></table></div>"""
        q = p.get("readings")
        if q:
            precision += f"""<h3>{T('Nálezy z dvojího čtení', 'Findings of the double reading')}</h3><p>{esc(typo(q[f'method_{s.lang}'], s.lang))}</p>"""
    else:
        precision = f'<p class="note">{T("Přesnost jsme zatím nezměřili. Dokud tu čísla nejsou, berte nálezy jako podněty k ověření.", "We have not measured precision yet. Until the figures are here, treat the faults as leads to verify.")}</p>'

    delib = (sm.get("references") or {}).get("deliberate") or {}
    names = {"transitional": ("přechodná ustanovení", "transitional provisions"), "amending": ("novelizační body", "amending points"),
             "as_of": ("odkazy na „znění účinné do“ určitého dne", "references to the wording “in force until” a given day"),
             "historical": ("historické předpisy", "historical acts")}
    delib_html = ""
    if delib:
        delib_html = '<dl class="lines">' + "".join(
            f"<div><dt>{T(*names.get(k, (k, k)))}</dt><dd>{s.n(v)}</dd></div>" for k, v in delib.items()) + "</dl>"
    cross = "".join(
        f'<tr><th scope="row"><a href="{s.href("faults", family=k)}">{C.FAMILY[k][li]}</a></th>'
        + "".join(f'<td data-label="{C.BASIS[b][li]}">{s.n(f["cross"].get(f"{k}/{b}", 0))}</td>' for b in C.BASIS)
        + f'<td data-label="{T("Celkem", "Total")}">{s.n(f["counts"]["family"].get(k, 0))}</td></tr>' for k in C.FAMILY)
    gaps = "".join(f"<li>{esc(T(g['cs'], g['en']))}</li>" for g in sm.get("gaps", []))
    b = f["build"]
    lines = []
    if b:
        for key, cs, en in (("toolchain", "Verze Leanu", "Lean version"), ("theorems", "Dokázané věty", "Theorems proved"),
                            ("sorry", "Nedokončené důkazy (sorry)", "Unfinished proofs (sorry)"),
                            ("custom_axioms", "Vlastní axiomy", "Custom axioms"), ("native_decide", "Použití native_decide", "Uses of native_decide")):
            if b.get(key) is not None:
                lines.append(f"<div><dt>{T(cs, en)}</dt><dd>{s.n(b[key]) if isinstance(b[key], int) else esc(re.sub(r'^Lean \(version ([\d.]+).*', r'\1', str(b[key])))}</dd></div>")
        if b.get("built_at"):
            lines.append(f'<div><dt>{T("Naposledy ověřeno", "Last checked")}</dt><dd>{date(b["built_at"][:10], s.lang)}</dd></div>')
    build = f'<dl class="lines">{"".join(lines)}</dl>' if lines else f'<p class="note">{T("Výsledek sestavení v Leanu zatím není k dispozici.", "The result of the Lean build is not available yet.")}</p>'
    prior = "".join(f'<li><p class="repo"><a href="https://github.com/{r}" rel="noopener">{r}</a>{f""" ({T("web", "website")} <a href="{u}" rel="noopener">{site}</a>)""" if site else ""}</p><p>{T(cs, en)}</p></li>' for r, site, u, cs, en in PRIOR)

    read_html, r = "", f["reading"]
    if r:
        whole = lambda n: f'{s.n(n)} ({pct(n / r["chars"], s.lang)})'  # noqa: E731
        rd = [(T("Účinné zákony, které čteme", "Statutes in force that we read"), s.n(r["acts"])), (T("Znaků v nich", "Characters in them"), s.n(r["chars"])),
              (T("Celé přečetl první čtenář", "Read in full by the first reader"), s.n(r["read"]))]
        rd += [(T("Zčásti přečetl první čtenář", "Read in part by the first reader"), s.n(r["part"]))] if r["part"] else []
        rd += [(T("Přečtených znaků", "Characters read"), whole(r["read_chars"])), (T("Podnětů prvního čtenáře", "Candidates of the first reader"), s.n(r["candidates"]))]
        rd += [(T("Na druhé čtení čeká podnětů", "Candidates waiting for the second reader"), s.n(r["waiting"]))] if r["waiting"] else []
        rd += [(T("Zákonů, u kterých je hotové i druhé čtení", "Statutes with the second reading finished"), s.n(r["judged"])), (T("Znaků v nich", "Characters in them"), whole(r["judged_chars"]))]
        nd = len(f["doubtful"][s.lang])
        read_html = f"""<p>{s.reading_text()}</p>
<dl class="lines">{''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in rd)}</dl>
<p>{T('První čtenář čte celý text zákona i s přílohami a poznámkami pod čarou. Druhý nečte celý zákon znovu: každý podnět prvního se snaží vyvrátit přímo ve zdroji. Co přehlédl první čtenář, druhý tedy nejspíš nenajde. Oba jsou jazykové modely, ne právníci.',
        'The first reader reads the whole statute with its annexes and footnotes. The second does not read it all again but tries to refute each candidate in the source itself. What the first reader missed, the second will probably not find. Both are language models, not lawyers.')}</p>
<p>{T('Novely a zákony o státním rozpočtu nečteme.', 'We do not read amending acts and state budget acts.')} {T('Co druhý čtenář nepotvrdil ani nevyvrátil, je mezi', 'What the second reader neither confirmed nor refuted is listed among the')} <a href="{s.href('doubtful')}">{T('spornými místy', 'doubtful places')}</a> ({s.n(nd)}). {T('Kde podnět závisí na judikatuře a ta nebyla prohledána, je to u nálezu napsáno.', 'Where a claim depends on case law that was not searched, the fault says so.')}
<a href="{s.href('acts', read=1)}">{T('Seznam přečtených zákonů', 'List of the statutes read')}</a></p>"""

    evidence_html, e = "", sm.get("evidence")
    if e:
        ed = [(T("Zkontrolované nálezy", "Findings checked"), e["checked"]), (T("Obstály s vysokou závažností", "Stand with high severity"), e["stands_high"]),
              (T("Obstály s nižší závažností", "Stand with lower severity"), e["lowered"]), (T("Přesunuté mezi sporná místa", "Moved to the doubtful places"), e["doubtful"]), (T("Vyřazené", "Withdrawn"), e["withdrawn"])]
        evidence_html = f"""<p>{T('Souhlas dvou modelů není důkaz. Nálezy, které měly mít vysokou závažnost, proto prošly ještě kontrolou, která nechtěla názor, ale doklady: novelizační bod, který chybu způsobil, důvodovou zprávu, směrnici nebo rozsudek. U každého nálezu je i to, co mluví proti němu. Ani tuto kontrolu nedělal právník.',
          'Two models agreeing is not proof. Findings meant to have high severity therefore went through a check that asked for documents, not opinions: the amending point that caused the fault, the explanatory report, the directive or a judgment. Each finding also states the case against it. This check was not done by a lawyer either.')}</p>
<dl class="lines">{''.join(f'<div><dt>{k}</dt><dd>{s.n(v)}</dd></div>' for k, v in ed)}</dl>"""

    secs = [
        ("data", T("Odkud jsou data", "Where the data comes from"), f"""<p>{T(f'Pracujeme s otevřenými daty e-Sbírky, která zveřejňuje Ministerstvo vnitra. Bereme znění účinná k {date(f["snapshot"])}: {s.count(s.in_force, "act")} a {s.count(s.provisions, "provision")}.',
            f'We use the e-Sbírka open data published by the Ministry of the Interior. We take the wording in force on {date(f["snapshot"], "en")}: {s.count(s.in_force, "act")} and {s.count(s.provisions, "provision")}.')}</p>
<p>{T('Data obsahují i odkazy, které v textech vyznačila sama e-Sbírka, a záznam o tom, která novela změnila které ustanovení. Díky tomu u rozbitého odkazu dohledáme předpis, který ho rozbil.',
      'The data also contains the references that e-Sbírka itself has marked in the texts, and a record of which amendment changed which provision. That is how we trace a broken reference to the act that broke it.')}</p>"""),
        ("vrstvy", T("Tři vrstvy kontroly", "Three layers of checking"), f"""<ol class="layers">
<li><h3>{T('Struktura', 'Structure')}</h3><p>{T('Každý předpis je v Leanu strom ustanovení. Kontrolujeme, že se označení neopakují a jdou po sobě a že každý odkaz vede na ustanovení, které existuje.',
   'In Lean every act is a tree of provisions. We check that labels do not repeat and follow one another, and that every reference leads to a provision that exists.')}</p></li>
<li><h3>{T('Čtení', 'Reading')}</h3><p>{T('Smysl textu struktura nezachytí. Zákony proto postupně čte umělá inteligence a hledá rozpory, nesplnitelné podmínky a mezery. Nález zveřejníme, jen když ho potvrdí druhé čtení, oddělené od prvního.',
   'Structure does not capture meaning. An AI therefore reads the statutes one by one and looks for contradictions, conditions nobody can meet and gaps. We publish a finding only if a second reading, separate from the first, confirms it.')}</p></li>
<li><h3><a href="{s.href('rules')}">{T('Pravidla', 'Rules')}</a></h3><p>{T('Vybrané části zákonů přepisujeme do spustitelných pravidel a dokazujeme o nich věty.',
   'We transcribe selected parts of the codes into executable rules and prove theorems about them.')}</p></li></ol>"""),
        *([("cteni", T("Co jsme přečetli", "What we have read"), read_html)] if read_html else []),
        ("podklad", T("O co se nález opírá", "What a fault rests on"), f"""<p>{T('Podklad je uveden u každého nálezu. Slabší nikdy nevydáváme za silnější.', 'The basis is given with every fault. We never present a weaker basis as a stronger one.')}</p>
<div class="table"><table class="data"><thead><tr><th scope="col">{T('Druh', 'Family')}</th>{''.join(f'<th scope="col">{C.BASIS[x][li]}</th>' for x in C.BASIS)}<th scope="col">{T('Celkem', 'Total')}</th></tr></thead><tbody>{cross}</tbody></table></div>
<p>{T('Důkaz ukazuje, že nález plyne z dat e-Sbírky. Neukazuje, že zákonodárce chyboval, ani že je ustanovení neplatné.', 'A proof shows that a finding follows from the e-Sbírka data. It does not show that the legislator erred or that the provision is void.')}</p>"""),
        ("zamer", T("Záměrné odkazy na staré právo", "Deliberate references to old law"), f"""<p>{T('Odkaz na zrušené ustanovení nemusí být chyba. Přechodná ustanovení, novely a obraty jako „ve znění účinném do“ míří na starší právo záměrně. Takové odkazy rozlišujeme a počítáme zvlášť, nezamlčujeme je.',
            'A reference to a repealed provision need not be a mistake. Transitional provisions, amending acts and phrases such as “as in force until” point to older law on purpose. We classify and count these separately and do not leave them out silently.')}</p>{delib_html}"""),
        ("presnost", T("Přesnost", "Precision"), precision),
        *([("doklady", T("Doklady k závažným nálezům", "Evidence for the serious findings"), evidence_html)] if evidence_html else []),
        ("lean", T("Ověření v Leanu", "Verification in Lean"), f"""<p>{T('Důkazy ověřuje jádro Leanu 4 bez dalších knihoven. Nepoužíváme vlastní axiomy ani zkratky, které by jádro obcházely.', 'The proofs are checked by the Lean 4 kernel without further libraries. We use no custom axioms and no shortcuts that bypass the kernel.')}</p>{build}"""),
        ("meze", T("Meze", "Limits"), f"""<ul>
<li>{T('Úplná znění v e-Sbírce jsou informativní. Chyba může být v nich, a ne v zákoně.', 'Consolidated texts in e-Sbírka are informative. The mistake may be in them and not in the act.')}</li>
<li>{T('Předpis bez nálezu není předpis bez chyb. Hledáme jen to, co umíme poznat.', 'An act without faults on this site is not an act without mistakes. We only look for what we can recognise.')}</li>
<li>{T('Datum a novela u rozbitého odkazu vycházejí ze záznamů e-Sbírky. Kde záznam chybí, uvádíme „nezjištěno“.', 'The date and the amendment given for a broken reference come from the e-Sbírka records. Where a record is missing we say “not determined”.')}</li>
<li>{T('Závažnost je náš odhad dopadu na čtenáře předpisu, ne právní hodnocení.', 'Severity is our estimate of the effect on a reader of the act, not a legal assessment.')}</li>{gaps}</ul>"""),
        ("projekty", T("Na koho navazujeme", "Prior work"), f"""<p>{T('Podobné kontroly už vznikly v Česku i jinde. Tyto projekty nám ukázaly cestu:', 'Similar checks already exist in Czechia and elsewhere. These projects showed the way:')}</p><ul class="prior">{prior}</ul>"""),
    ]
    toc = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t, _ in secs)
    body = f"""<h1>{T('Metodika', 'Methodology')}</h1>
<div class="article"><nav class="toc" aria-label="{T('Obsah stránky', 'On this page')}"><ol>{toc}</ol></nav>
<div class="prose">{''.join(f'<section id="{i}"><h2>{t}</h2>{x}</section>' for i, t, x in secs)}</div></div>"""
    return s.page("method", T("Metodika", "Methodology"), body)


# --- assembly ----------------------------------------------------------------------------------

def strings(li):
    lang = LANGS[li]
    pick = lambda d: {k: typo(v[li], lang) for k, v in d.items()}  # noqa: E731
    return dict(pick(C.STRINGS), site=C.SITE[li], pages={k: v[li] for k, v in C.PAGES.items()}, months=MONTHS_EN,
                family=pick(C.FAMILY), basis=pick(C.BASIS), basis_long=pick(C.BASIS_LONG), severity=pick(C.SEVERITY),
                severity_full=pick(C.SEVERITY_FULL), evidence=pick(C.EVIDENCE), case_law=pick(C.CASE_LAW), context=pick(C.CONTEXT), status=pick(C.STATUS),
                plurals={k: v[li] for k, v in C.PLURALS.items()})


def origin():
    """https address of the GitHub repository this copy was cloned from or is pushed to, if any."""
    r = subprocess.run(["git", "-C", WEB, "remote", "get-url", "origin"], capture_output=True, text=True)
    m = re.match(r"(?:https://(?:[^@/]*@)?|git@|ssh://git@)github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", r.stdout.strip())
    return f"https://github.com/{m[1]}" if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--base-url")
    ap.add_argument("--repo-url", help="address of the public repository; default: git remote origin. Without it there are no links for reporting mistakes")
    ap.add_argument("--serve", type=int, metavar="PORT")
    ap.add_argument("--pages-only", action="store_true", help="reuse the data from the last build")
    a = ap.parse_args()
    out = WEB / "build" / ("sample" if a.fixtures else "site")
    if not a.pages_only:
        r = subprocess.run([sys.executable, WEB.parent / "tools/build_web_data.py", *(["--fixtures"] if a.fixtures else [])])
        if r.returncode:
            sys.exit(r.returncode)
    fig = json.loads((out.parent / f"{out.name}.figures.json").read_text(encoding="utf-8"))
    if fig["sample"] != a.fixtures:
        sys.exit("build: sample data in a real build")

    for old in out.iterdir():  # drop pages of the previous build, keep the data
        if old.name != "data":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(WEB / "assets", out / "assets")
    (out / ".nojekyll").touch()  # GitHub Pages serves the files as they are
    for li, lang in enumerate(LANGS):
        (out / f"assets/strings.{lang}.js").write_text(
            "window.S = " + json.dumps(strings(li), ensure_ascii=False) + ";\n", encoding="utf-8")
    fig["assets"] = hashlib.sha256(b"".join(p.read_bytes() for p in sorted((out / "assets").glob("*.*")))).hexdigest()[:10]

    repo = a.repo_url or origin()
    n = 0
    mods = (fig["rules"] or {}).get("modules", [])
    if len({slug(m) for m in mods}) != len(mods):
        sys.exit("build: two rule modules share an id")
    for lang in LANGS:
        jobs = [(k, fn, ()) for k, fn in dict(home=home, faults=faults, fault=fault, acts=acts, act=act, rules=rules, method=method, doubtful=doubtful).items()]
        jobs += [("rules", rule_module, (m,)) for m in mods]
        for key, fn, args in jobs:
            site = Site(fig, a.base_url)
            site.repo = repo
            s = site.at(lang)
            s.root = "../" * (C.PAGES[key][s.li].count("/") + len(args))
            path, doc = fn(s, *args)
            target = out / path / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(doc, encoding="utf-8")
            n += 1
    if a.base_url:  # served at any depth, so it needs absolute addresses
        s = Site(fig, a.base_url).at("cs")
        s.root = s.base
        _, doc = s.page("home", "Stránka nenalezena", f"""<h1>Stránka nenalezena</h1><p class="intro">Tahle adresa nikam nevede. Zkuste <a href="{s.href('faults')}">seznam nálezů</a> nebo <a href="{s.href('acts')}">seznam předpisů</a>.</p>
<p class="intro" lang="en">Page not found. Try the <a href="{s.base}{C.PAGES['faults'][1]}">list of faults</a> or the <a href="{s.base}{C.PAGES['acts'][1]}">list of acts</a>.</p>""")
        (out / "404.html").write_text(doc.replace('<meta name="color-scheme"', '<meta name="robots" content="noindex"><meta name="color-scheme"', 1), encoding="utf-8")
    print(f"{out.relative_to(WEB.parent)}: {n} pages")
    if a.serve:
        print(f"http://localhost:{a.serve}/")
        ThreadingHTTPServer(("127.0.0.1", a.serve), functools.partial(SimpleHTTPRequestHandler, directory=str(out))).serve_forever()


if __name__ == "__main__":
    main()
