#!/usr/bin/env python3
"""Fill the figures and examples between the markers of README.md and README.en.md from results/ and review/.

    python3 tools/update_readme.py            rewrite both files
    python3 tools/update_readme.py --check    fail if they are out of date
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "web"), str(ROOT / "tools")]
import content as C  # noqa: E402
import reading  # noqa: E402
from build_web_data import load_faults, pick_featured, wilson  # noqa: E402
from typo import date, num, pct  # noqa: E402

EXAMPLES = 4


def load(name):
    return json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))


def undigitised(u, n, lang):
    """Warning about acts already in force whose text e-Sbírka has not published as data yet."""
    k, a = len(u["acts"]), u["amending"]
    if not k:
        return ""
    return (f"Dalším omezením je zpoždění dat: {n(k)} účinných předpisů z posledních týdnů (z toho {n(a)} novel) e-Sbírka ještě nemá jako text, takže jejich změny tu chybí." if lang == "cs"
            else f"The data also lag behind: for {n(k)} acts in force from recent weeks ({n(a)} of them amendments) e-Sbírka has no text yet, so their changes are missing here.")


def unread(r, n, lang):
    """Statutes without a text in e-Sbírka and annexes stored as pictures only."""
    a = reading.unread_text(r["unread"], lang)
    b = (f"V {n(r['images'])} zákonech zůstaly nepřečtené přílohy, které jsou v datech jen jako obrázky." if lang == "cs"
         else f"In {n(r['images'])} statutes, annexes that the data hold only as images were not read.")
    return f"{a} {b}".strip()


def numbers(lang, summary, faults, read):
    t = lambda cs, en: cs if lang == "cs" else en  # noqa: E731
    n = lambda v: num(v, lang)  # noqa: E731
    f, r, p, rules, build = summary["faults"], read["total"], load("precision.json"), load("rules.json")["modules"], load("build.json")
    operative = [x for x in faults if x["context"] == "operative"]
    high = sum(x["severity"] == "high" for x in operative)
    basis = lambda b: sum(x["basis"] == b for x in operative)  # noqa: E731
    lo, hi = wilson(p["correct"], p["sampled"])
    rows = [
        (t("Účinné předpisy", "Acts in force"), n(summary["acts"]["in_force"])),
        (t("Zkontrolované odkazy", "References checked"), n(summary["references"]["checked"])),
        (t("**Nálezy ve vlastním textu předpisů**", "**Faults in operative text**"), f"**{n(len(operative))}**"),
        (t("z toho s vysokou závažností", "of them of high severity"), n(high)),
        (t("ve vlastním textu: dokázané / strojová kontrola / dvojí čtení AI", "in operative text: proved / mechanical check / double AI reading"),
         " / ".join(n(basis(b)) for b in C.BASIS)),
        (t("Všechny nálezy, i v přílohách a poznámkách pod čarou", "All faults, with annexes and footnotes"), n(f["total"])),
        (t("Sporná místa, mezi nálezy je nepočítáme", "Doubtful places, not counted as faults"), n(summary.get("doubtful", 0))),
        (t("Správné nálezy v náhodném vzorku (bez dvojího čtení)", "Correct faults in a random sample (without double reading)"),
         f"{n(p['correct'])} / {n(p['sampled'])} ({pct(p['correct'] / p['sampled'], lang)}, {t('95% interval', '95% interval')} {pct(lo, lang)} – {pct(hi, lang)})"),
        (t("Přesnost nálezů z dvojího čtení AI", "Precision of the double AI reading"), t("nezměřena, viz [metodika](docs/methodology.cs.md)", "not measured, see [methodology](docs/methodology.en.md)")),
        (t("Zákony přečtené umělou inteligencí", "Statutes read by an AI"),
         f"{n(r['read'])} / {n(r['acts'])} ({pct(r['read_chars'] / r['chars'], lang)} {t('textu', 'of the text')})"),
        (t("Zákony se spustitelnými pravidly", "Codes with executable rules"), n(len(rules))),
        (t("Věty ověřené jádrem Leanu", "Theorems checked by the Lean kernel"), n(build["theorems"])),
    ]
    return [t(f"Stav k {date(summary['snapshot_date'])}. ", f"As of {date(summary['snapshot_date'], 'en')}. ")
            + t("Čísla doplňuje `tools/update_readme.py`.", "Filled in by `tools/update_readme.py`."), "",
            "| | |", "|---|---:|", *(f"| {a} | {b} |" for a, b in rows),
            "", " ".join(x for x in (unread(r, n, lang), undigitised(summary["undigitised"], n, lang)) if x)]


def examples(lang, summary, faults):
    kinds, out = summary["kinds"], []
    picked = pick_featured(faults, summary.get("featured"))
    # The last example is a proved one, so that both kinds of evidence are represented.
    proved = [f for f in picked if f["basis"] == "proved"][:1]
    for f in [x for x in picked if x not in proved][:EXAMPLES - len(proved)] + proved:
        quote = (f.get("highlight") if f["basis"] == "reading" else None) or f["quote"]
        out += [f"**[{f['label']}, {f['act']}]({f['url']})** ({kinds[f['kind']][lang]}; {C.BASIS[f['basis']][lang == 'en'].replace('Dvojí', 'dvojí').replace('Dok', 'dok').replace('Double', 'double').replace('Proved', 'proved')})",
                "", "> " + " ".join(quote.split()), "", f[f"explain_{lang}"], ""]
    return out[:-1]


def fill(text, name, lines):
    a, b = f"<!-- {name}:begin -->\n", f"<!-- {name}:end -->"
    i, j = text.index(a) + len(a), text.index(b)
    return text[:i] + "\n".join(lines) + "\n" + text[j:]


def main():
    summary, faults, read = load("summary.json"), load_faults(ROOT / "results/faults.jsonl", False), reading.coverage()
    if summary["faults"]["total"] != len(faults):
        sys.exit("summary.json and faults.jsonl disagree, run tools/summarize.py")
    stale = []
    for lang, name in (("cs", "README.md"), ("en", "README.en.md")):
        path = ROOT / name
        old = path.read_text(encoding="utf-8")
        new = fill(fill(old, "numbers", numbers(lang, summary, faults, read)), "examples", examples(lang, summary, faults))
        if new != old:
            stale.append(name)
            if "--check" not in sys.argv:
                path.write_text(new, encoding="utf-8")
    if stale and "--check" in sys.argv:
        sys.exit(f"out of date: {', '.join(stale)}; run tools/update_readme.py")
    print("updated: " + ", ".join(stale) if stale else "README is up to date")


if __name__ == "__main__":
    main()
