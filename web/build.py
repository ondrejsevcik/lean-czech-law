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
sys.path.insert(0, str(WEB))
import content as C  # noqa: E402
from typo import typo, num, pct, plural, date, path_label, MONTHS_EN, NB  # noqa: E402

esc = functools.partial(html.escape, quote=True)
LANGS = ("cs", "en")


class Site:
    def __init__(self, fig, base_url):
        self.f, self.base = fig, base_url and base_url.rstrip("/") + "/"

    # -- helpers bound to a language --
    def at(self, lang):
        s = Site(self.f, self.base)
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
<html lang="{self.lang}" data-root="{self.root}" data-version="{self.f['version']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'">
<title>{full}</title>
<meta name="description" content="{esc(desc or self.t('Předpisy Sbírky zákonů převedené do jazyka Lean 4 a chyby, které se v nich našly.', 'The Czech Collection of Laws written in Lean 4, and the faults found in it.'))}">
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
<p><button type="button" id="theme" hidden></button></p>
</div></footer>
</body>
</html>
"""
        return path, doc

    def fault_item(self, r, level=3):
        fid, label, q, explain, kind, by, family, basis, sev, ctx, on, cit, title, act = r
        bits = [f'<span class="basis"><i class="b-{basis}" aria-hidden="true"></i>{C.BASIS[basis][self.li]}</span>',
                f'<span{" class=strong" if sev == "high" else ""}>{C.SEVERITY_FULL[sev][self.li]}</span>']
        if ctx != "operative":
            bits.append(f"<span>{C.CONTEXT[ctx][self.li].lower()}</span>")
        if by:
            since = " " + C.STRINGS["since"][self.li].format(x=self.short(on)) if on else ""
            bits.append(f"<span>{C.STRINGS['broken_by'][self.li].format(x=esc(by))}{since}</span>")
        return (f'<li class="fault"><div class="where"><h{level}><a href="{self.href("fault", id=fid)}"><span lang="cs">{esc(label)}</span>'
                f'<span class="vh">, {esc(cit)}</span></a></h{level}><p class="act" lang="cs"><a href="{self.href("act", act=act)}">{esc(cit)}</a>'
                f'<span class="title">{esc(title)}</span></p></div><div class="what"><p class="kind">{esc(kind)}</p>'
                f'<blockquote lang="cs"><p>{quote(q)}</p></blockquote><p class="explain">{esc(explain)}</p><p class="meta">{"".join(bits)}</p></div></li>')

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


def quote(q):
    law = lambda s: re.sub(r"(?:§+|odst\.|písm\.|čl\.|č\.) [0-9a-z/]+\)?", r'<span class="nb">\g<0></span>', esc(s))  # noqa: E731
    return law(q[0]) + (f"<mark>{law(q[1])}</mark>" if q[1] else "") + law(q[2])


NA = ("zatím není k dispozici", "not available yet")


# --- pages -------------------------------------------------------------------------------------

def home(s):
    f = s.f
    proved = f["counts"]["basis"].get("proved", 0)
    ledger = [
        (s.in_force, s.t("účinných předpisů", "acts in force"), s.href("acts")),
        (s.provisions, s.t("ustanovení", "provisions"), s.href("acts", sort="provs")),
        (s.references, s.t("zkontrolovaných odkazů", "references checked"), s.href("method")),
        (f["faults"], s.t(plural(f["faults"], C.PLURALS["fault"][0]), "faults found"), s.href("faults")),
        (proved, s.t("z toho dokázaných v Leanu", "of them proved in Lean"), s.href("faults", basis="proved")),
    ]
    rows = "".join(f'<div{" class=sub" if i == 4 else ""}><dt><a href="{h}">{esc(l)}</a></dt><dd>{s.n(v)}</dd></div>' for i, (v, l, h) in enumerate(ledger))
    bases = "".join(
        f'<tr><th scope="row"><a href="{s.href("faults", basis=b)}"><span class="basis"><i class="b-{b}" aria-hidden="true"></i>{C.BASIS[b][s.li]}</span></a></th>'
        f'<td class="text">{s.t(*C.BASIS_LONG[b])}</td><td class="num">{s.n(f["counts"]["basis"].get(b, 0))}</td></tr>' for b in C.BASIS)
    fams = "".join(
        f'<tr><th scope="row"><a href="{s.href("faults", family=k)}">{C.FAMILY[k][s.li]}</a></th>'
        f'<td class="text">{s.t(*C.FAMILY_LONG[k])}</td><td class="num">{s.n(f["counts"]["family"].get(k, 0))}</td></tr>' for k in C.FAMILY)
    body = f"""
<div class="hero">
<h1 class="vh">{C.SITE[s.li]}</h1>
<p class="lead">{s.t('Účinné české předpisy jsme převedli do dokazovacího jazyka Lean 4 a prověřili v nich číslování, znění i odkazy. Zveřejňujeme místa, kde právo nesedí samo se sebou.',
  'We have written the Czech law in force in the proof language Lean 4 and checked its numbering, wording and references. We publish the places where the law does not fit together.')}</p>
<div class="ledger"><dl>{rows}</dl><p class="small">{s.t(f'Stav k {date(f["snapshot"])}', f'As of {date(f["snapshot"], "en")}')}</p></div>
</div>

<section aria-labelledby="h-f"><div class="head"><h2 id="h-f">{s.t('Vybrané nálezy', 'Selected faults')}</h2><p><a href="{s.href('faults')}">{s.t('Prohlédnout všechny nálezy', 'Browse all faults')}</a></p></div>
{'' if s.li == 0 else '<p class="small">Quotations are in the Czech original. The problem is marked in red; the explanation follows in English.</p>'}
<ol class="faults">{''.join(s.fault_item(r) for r in f['featured'][s.lang])}</ol></section>

<section aria-labelledby="h-p"><h2 id="h-p">{s.t('Co znamená „dokázáno“', 'What “proved” means')}</h2>
<div class="cols"><div><h3>{s.t('Znamená to', 'It means')}</h3><ul>
<li>{s.t('Jádro Leanu ověřilo, že nález plyne z dat e-Sbírky. Třeba že text odkazuje na § 60 a předpis v datech žádný § 60 nemá.',
         'The Lean kernel has checked that the finding follows from the e-Sbírka data. For example, that a text refers to § 60 and the act has no § 60 in the data.')}</li>
<li>{s.t('Důkaz si může kdokoli spustit znovu na vlastním počítači a nemusí nám věřit.',
         'Anyone can run the proof again on their own computer and need not trust us.')}</li></ul></div>
<div><h3>{s.t('Neznamená to', 'It does not mean')}</h3><ul>
<li>{s.t('Že se zákonodárce zmýlil. Odkaz mohl ponechat záměrně a chyba může být i v datech.',
         'That the legislator made a mistake. The reference may be deliberate, and the data itself may be wrong.')}</li>
<li>{s.t('Že je ustanovení neplatné nebo se nepoužije. To posuzují soudy a úřady.',
         'That the provision is void or does not apply. That is for courts and authorities to decide.')}</li></ul></div></div>
<table class="defs"><caption>{s.t('U každého nálezu uvádíme, jak ho víme', 'Every fault says how we know it')}</caption>
<thead><tr><th scope="col">{s.t('Podklad', 'Basis')}</th><th scope="col">{s.t('Co za ním stojí', 'What stands behind it')}</th><th scope="col" class="num">{s.t('Nálezů', 'Faults')}</th></tr></thead><tbody>{bases}</tbody></table>
</section>

<section aria-labelledby="h-k"><h2 id="h-k">{s.t('Co hledáme', 'What we look for')}</h2>
<table class="defs"><thead><tr><th scope="col">{s.t('Druh', 'Family')}</th><th scope="col">{s.t('Čeho se týká', 'What it covers')}</th><th scope="col" class="num">{s.t('Nálezů', 'Faults')}</th></tr></thead><tbody>{fams}</tbody></table></section>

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
    body = f"""
<h1>{s.t('Nálezy', 'Faults')}</h1>
<form class="search-form" role="search" action="">
<div class="search"><label for="q">{s.t('Hledat v nálezech', 'Search the faults')}</label>
<div class="field"><input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="{s.t('slova z textu, § nebo číslo předpisu', 'Czech words from the text, § or act number')}"><button>{s.t('Hledat', 'Search')}</button></div></div>
<div class="browse">
<details class="filters"><summary>{s.t('Filtry', 'Filters')} <span class="active"></span></summary>
<fieldset><legend><label for="f-act">{s.t('Předpis', 'Act')}</label></legend><input id="f-act" list="acts" autocomplete="off" placeholder="{s.t('číslo nebo název', 'number or Czech title')}"><datalist id="acts"></datalist></fieldset>
{groups}</details>
<div class="results">
<div class="bar"><p role="status" tabindex="-1" class="count">{s.t('Načítám…', 'Loading…')}</p>
<p class="sort"><label for="sort">{s.t('Řadit podle', 'Sort by')}</label> <select id="sort" name="sort"><option value="">{s.t('závažnosti', 'severity')}</option><option value="recent">{s.t('nejnovější příčiny', 'most recent cause')}</option><option value="act">{s.t('předpisu', 'act')}</option></select></p></div>
<div class="chips"></div><p class="clear"><button type="button" class="reset" hidden>{s.t('Zrušit hledání a filtry', 'Clear search and filters')}</button></p>
<noscript><p class="note">{s.t('Seznam nálezů potřebuje zapnutý JavaScript.', 'The list of faults needs JavaScript.')}</p></noscript>
<ol class="faults"></ol>
<nav class="pager" aria-label="{s.t('Stránkování', 'Pagination')}"></nav>
</div></div></form>"""
    return s.page("faults", s.t("Nálezy", "Faults"), body, view="faults")


def fault(s):
    body = f"""<p class="back"><a href="{s.href('faults')}">{C.STRINGS['back'][s.li]}</a></p>
<div id="record" class="record"><p class="note">{C.STRINGS['loading'][s.li]}</p><noscript><p class="note">{s.t('Zobrazení nálezu potřebuje zapnutý JavaScript.', 'Showing a fault needs JavaScript.')}</p></noscript></div>"""
    return s.page("fault", s.t("Nález", "Fault"), body, view="fault", attrs=f' data-shards="{s.f["detail_shards"]}"')


def acts(s):
    body = f"""
<h1>{s.t('Předpisy', 'Acts')}</h1>
<p class="intro">{s.t('Účinné předpisy Sbírky zákonů. U každého je počet ustanovení, odkazů, které z něj vedou, a nálezů.',
  'Acts of the Czech Collection of Laws in force, each with the number of its provisions, of the references it makes and of its faults. Titles are in Czech.')}</p>
<form role="search" action="" class="search-form">
<div class="search"><label for="q">{s.t('Hledat předpis', 'Search the acts')}</label>
<div class="field"><input id="q" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="{s.t('číslo nebo název', 'number or Czech title')}"><button>{s.t('Hledat', 'Search')}</button></div></div>
<div class="bar"><p role="status" tabindex="-1" class="count">{s.t('Načítám…', 'Loading…')}</p>
<p class="only"><label><input type="checkbox" name="only" value="faults"> {s.t('jen předpisy s nálezem', 'only acts with faults')}</label></p>
<p class="sort"><label for="sort">{s.t('Řadit podle', 'Sort by')}</label> <select id="sort" name="sort"><option value="">{s.t('počtu nálezů', 'number of faults')}</option><option value="refs">{s.t('počtu odkazů', 'number of references')}</option><option value="provs">{s.t('počtu ustanovení', 'number of provisions')}</option><option value="newest">{s.t('roku, od nejnovějších', 'year, newest first')}</option><option value="oldest">{s.t('roku, od nejstarších', 'year, oldest first')}</option></select></p></div></form>
<noscript><p class="note">{s.t('Seznam předpisů potřebuje zapnutý JavaScript.', 'The list of acts needs JavaScript.')}</p></noscript>
<div class="table"><table class="acts"><thead><tr><th scope="col">{s.t('Předpis', 'Act')}</th><th scope="col">{s.t('Ustanovení', 'Provisions')}</th><th scope="col">{s.t('Odkazy', 'References')}</th><th scope="col">{s.t('Nálezy', 'Faults')}</th></tr></thead><tbody></tbody></table></div>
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
            f'<p class="small">{s.count(len(m.get("theorems", [])), "theorem")}{", " + s.count(len(m["findings"]), "fault") if m.get("findings") else ""}</p></li>' for m in mods)
        lst = f'<ol class="modules">{lst}</ol>'
    else:
        lst = f'<p class="note">{s.t("Pravidla zatím nejsou k dispozici.", "The rules are not available yet.")}</p>'
    return s.page("rules", s.t("Pravidla", "Rules"), f'<h1>{s.t("Pravidla", "Rules")}</h1><p class="intro">{intro}</p><p class="intro">{caveat}</p>{lst}')


def sections(m):
    return typo(", ".join(m.get("sections", [])))


def rule_module(s, m):
    a = m["_act"]
    name = f'<a href="{s.href("act", act=a[0])}">{esc(typo(a[1]))}</a>' if a[3] else esc(typo(a[1]))
    thms = "".join(f"""<li class="thm"><div class="where"><h3 lang="cs">{esc(place(x.get('path')))}</h3></div><div class="what">
<p class="statement">{esc(s.t(x['statement_cs'], x['statement_en']))}</p>
{f'<blockquote lang="cs"><p>{quote([x["quote"], "", ""])}</p></blockquote>' if x.get('quote') else ''}
<p class="small"><code>{re.sub(r'([._])', r'\1<wbr>', esc(x['name']))}</code></p></div></li>""" for x in m.get("theorems", []))
    found = [i for i in m.get("findings", [])]
    items = "".join(s.fault_item(s.f["rule_rows"][s.lang][i]) if isinstance(i, str) else f'<li class="note">{esc(s.t(i["text_cs"], i["text_en"]))}</li>' for i in found)
    body = f"""<p class="back"><a href="../">{s.t('Všechna pravidla', 'All rules')}</a></p>
<header class="record-head"><h1>{esc(s.t(m['title_cs'], m['title_en']))}</h1><p class="lead-act" lang="cs">{name}{', ' + esc(typo(a[2])) if a[2] else ''}</p>
{f'<p lang="cs">{esc(sections(m))}</p>' if m.get('sections') else ''}</header>
{f'<p class="intro">{esc(s.t(m["summary_cs"], m["summary_en"]))}</p>' if m.get('summary_cs') and m.get('summary_en') else ''}
<section aria-labelledby="h-t"><h2 id="h-t">{s.t('Dokázané věty', 'Proved theorems')}</h2><ol class="faults">{thms or f'<li class="note">{NA[s.li]}</li>'}</ol></section>
{f'<section aria-labelledby="h-n"><h2 id="h-n">{s.t("Co se při přepisu ukázalo", "What the transcription revealed")}</h2><ol class="faults">{items}</ol></section>' if items else ''}"""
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
        rows = "".join(
            f'<tr><th scope="row">{C.FAMILY[r["family"]][li]}<span class="sub">{C.BASIS[r["basis"]][li].lower()}</span></th><td data-label="{T("Vzorek", "Sample")}">{s.n(r["sampled"])}</td><td data-label="{T("Správně", "Correct")}">{s.n(r["correct"])}</td>'
            f'<td data-label="{T("Nejasné", "Unclear")}">{s.n(r["unclear"])}</td><td data-label="{T("Přesnost", "Precision")}">{pct(r["rate"], s.lang) if r["rate"] is not None else "–"}</td>'
            f'<td data-label="{T("95% interval", "95% interval")}">{f"{pct(r["ci"][0], s.lang)} – {pct(r["ci"][1], s.lang)}" if r["ci"] else "–"}</td></tr>' for r in prec)
        p = f["precision"]
        how = p.get(f"method_{s.lang}")
        precision = f"""<p>{T('Z každé skupiny jsme náhodně vybrali vzorek nálezů a každý znovu posoudili proti textu v e-Sbírce. Přesnost je podíl správných nálezů ve vzorku; nejasné případy počítáme jako nesprávné.',
            'From each group we drew a random sample of faults and judged each one again against the text in e-Sbírka. Precision is the share of correct faults in the sample; unclear cases count as incorrect.')}{f' {esc(typo(how, s.lang))}' if how else ''}</p>
<div class="table"><table class="data"><thead><tr><th scope="col">{T('Skupina', 'Group')}</th><th scope="col">{T('Vzorek', 'Sample')}</th><th scope="col">{T('Správně', 'Correct')}</th><th scope="col">{T('Nejasné', 'Unclear')}</th><th scope="col">{T('Přesnost', 'Precision')}</th><th scope="col">{T('95% interval', '95% interval')}</th></tr></thead><tbody>{rows}</tbody></table></div>
{f'<p class="small">{T("Semínko náhodného výběru", "Random seed")}: <code>{esc(str(p["seed"]))}</code></p>' if p.get("seed") is not None else ''}"""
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
                lines.append(f"<div><dt>{T(cs, en)}</dt><dd>{s.n(b[key]) if isinstance(b[key], int) else esc(str(b[key]))}</dd></div>")
        if b.get("built_at"):
            lines.append(f'<div><dt>{T("Naposledy ověřeno", "Last checked")}</dt><dd>{date(b["built_at"][:10], s.lang)}</dd></div>')
    build = f'<dl class="lines">{"".join(lines)}</dl>' if lines else f'<p class="note">{T("Výsledek sestavení v Leanu zatím není k dispozici.", "The result of the Lean build is not available yet.")}</p>'
    prior = "".join(f'<li><p class="repo"><a href="https://github.com/{r}" rel="noopener">{r}</a>{f""" ({T("web", "website")} <a href="{u}" rel="noopener">{site}</a>)""" if site else ""}</p><p>{T(cs, en)}</p></li>' for r, site, u, cs, en in PRIOR)

    secs = [
        ("data", T("Odkud jsou data", "Where the data comes from"), f"""<p>{T(f'Pracujeme s otevřenými daty e-Sbírky, která zveřejňuje Ministerstvo vnitra. Bereme znění účinná k {date(f["snapshot"])}: {s.count(s.in_force, "act")} a {s.count(s.provisions, "provision")}.',
            f'We use the e-Sbírka open data published by the Ministry of the Interior. We take the wording in force on {date(f["snapshot"], "en")}: {s.count(s.in_force, "act")} and {s.count(s.provisions, "provision")}.')}</p>
<p>{T('Data obsahují i odkazy, které v textech vyznačila sama e-Sbírka, a záznam o tom, která novela změnila které ustanovení. Díky tomu u rozbitého odkazu dohledáme předpis, který ho rozbil.',
      'The data also contains the references that e-Sbírka itself has marked in the texts, and a record of which amendment changed which provision. That is how we trace a broken reference to the act that broke it.')}</p>"""),
        ("vrstvy", T("Tři vrstvy kontroly", "Three layers of checking"), f"""<ol class="layers">
<li><h3>{T('Struktura', 'Structure')}</h3><p>{T('Každý předpis je v Leanu strom ustanovení. Kontrolujeme, že se označení neopakují a jdou po sobě a že každý odkaz vede na ustanovení, které existuje.',
   'In Lean every act is a tree of provisions. We check that labels do not repeat and follow one another, and that every reference leads to a provision that exists.')}</p></li>
<li><h3>{T('Čtení', 'Reading')}</h3><p>{T('Smysl textu struktura nezachytí. Vybrané předpisy proto čte umělá inteligence a hledá rozpory, nesplnitelné podmínky a mezery. Nález zveřejníme, jen když ho potvrdí druhé čtení, které nezávisí na prvním.',
   'Structure does not capture meaning. An AI therefore reads selected acts and looks for contradictions, conditions nobody can meet and gaps. We publish a finding only if a second reading, independent of the first, confirms it.')}</p></li>
<li><h3><a href="{s.href('rules')}">{T('Pravidla', 'Rules')}</a></h3><p>{T('Vybrané části zákonů přepisujeme do spustitelných pravidel a dokazujeme o nich věty.',
   'We transcribe selected parts of the codes into executable rules and prove theorems about them.')}</p></li></ol>"""),
        ("podklad", T("Jak nález víme", "How we know a fault"), f"""<p>{T('U každého nálezu je uvedeno, na čem stojí. Slabší podklad nikdy nevydáváme za silnější.', 'Every fault says what it rests on. We never present a weaker basis as a stronger one.')}</p>
<div class="table"><table class="data"><thead><tr><th scope="col">{T('Druh', 'Family')}</th>{''.join(f'<th scope="col">{C.BASIS[x][li]}</th>' for x in C.BASIS)}<th scope="col">{T('Celkem', 'Total')}</th></tr></thead><tbody>{cross}</tbody></table></div>
<p>{T('Důkaz ukazuje, že nález plyne z dat e-Sbírky. Neukazuje, že zákonodárce chyboval, ani že je ustanovení neplatné.', 'A proof shows that a finding follows from the e-Sbírka data. It does not show that the legislator erred or that the provision is void.')}</p>"""),
        ("zamer", T("Záměrné odkazy na staré právo", "Deliberate references to old law"), f"""<p>{T('Odkaz na zrušené ustanovení nemusí být chyba. Přechodná ustanovení, novely a obraty jako „ve znění účinném do“ míří na starší právo záměrně. Takové odkazy rozlišujeme a počítáme zvlášť, nezamlčujeme je.',
            'A reference to a repealed provision need not be a mistake. Transitional provisions, amending acts and phrases such as “as in force until” point to older law on purpose. We classify and count these separately and do not leave them out silently.')}</p>{delib_html}"""),
        ("presnost", T("Přesnost", "Precision"), precision),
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
                severity_full=pick(C.SEVERITY_FULL), context=pick(C.CONTEXT), status=pick(C.STATUS),
                plurals={k: v[li] for k, v in C.PLURALS.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--base-url")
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
    for li, lang in enumerate(LANGS):
        (out / f"assets/strings.{lang}.js").write_text(
            "window.S = " + json.dumps(strings(li), ensure_ascii=False) + ";\n", encoding="utf-8")
    fig["assets"] = hashlib.sha256(b"".join(p.read_bytes() for p in sorted((out / "assets").glob("*.*")))).hexdigest()[:10]

    n = 0
    mods = (fig["rules"] or {}).get("modules", [])
    if len({slug(m) for m in mods}) != len(mods):
        sys.exit("build: two rule modules share an id")
    for lang in LANGS:
        jobs = [(k, fn, ()) for k, fn in dict(home=home, faults=faults, fault=fault, acts=acts, act=act, rules=rules, method=method).items()]
        jobs += [("rules", rule_module, (m,)) for m in mods]
        for key, fn, args in jobs:
            s = Site(fig, a.base_url).at(lang)
            s.root = "../" * (C.PAGES[key][s.li].count("/") + len(args))
            path, doc = fn(s, *args)
            target = out / path / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(doc, encoding="utf-8")
            n += 1
    print(f"{out.relative_to(WEB.parent)}: {n} pages")
    if a.serve:
        print(f"http://localhost:{a.serve}/")
        ThreadingHTTPServer(("127.0.0.1", a.serve), functools.partial(SimpleHTTPRequestHandler, directory=str(out))).serve_forever()


if __name__ == "__main__":
    main()
