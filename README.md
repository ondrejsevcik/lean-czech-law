<img src="assets/icon.svg" width="64" height="64" alt="">

# České právo v Leanu

[English](README.en.md)

Hledáme chyby v účinných českých předpisech: odkazy, které nikam nevedou, pravidla, která si odporují, a pokuty, u kterých
zákon zapomněl na částku. Strukturu a odkazy všech účinných předpisů Sbírky zákonů jsme převedli do dokazovacího jazyka
[Lean 4](https://lean-lang.org), takže část nálezů je matematicky dokázaná. Každý nález cituje předpis doslova a odkazuje do e-Sbírky.

## Výsledky

<!-- numbers:begin -->
Stav k 23. prosince 2026. Čísla doplňuje `tools/update_readme.py`.

| | |
|---|---:|
| Účinné předpisy | 8 351 |
| Zkontrolované odkazy | 950 772 |
| **Nálezy ve vlastním textu předpisů** | **2 368** |
| z toho s vysokou závažností | 63 |
| ve vlastním textu: dokázané / strojová kontrola / dvojí čtení AI | 388 / 257 / 1 723 |
| Všechny nálezy, i v přílohách a poznámkách pod čarou | 5 440 |
| Sporná místa, mezi nálezy je nepočítáme | 153 |
| Správné nálezy v náhodném vzorku (bez dvojího čtení) | 205 / 215 (95,3 %, 95% interval 91,7 % – 97,5 %) |
| Přesnost nálezů z dvojího čtení AI | nezměřena, viz [metodika](docs/methodology.cs.md) |
| Zákony přečtené umělou inteligencí | 814 / 815 (100,0 % textu) |
| Zákony se spustitelnými pravidly | 4 |
| Věty ověřené jádrem Leanu | 59 690 |

Nepřečtený zákon č. 220/2026 Sb. nemá v e-Sbírce text. V 9 zákonech zůstaly nepřečtené přílohy, které jsou v datech jen jako obrázky.
<!-- numbers:end -->

Poznámky pod čarou nejsou závazné a zastarávají hromadně, proto je počítáme zvlášť.

## Příklady

<!-- examples:begin -->
**[§ 16a odst. 2 písm. b), 48/1997 Sb.](https://e-sbirka.gov.cz/sb/1997/48/2026-11-01#par_16a-odst_2-pism_b)** (Zastaralé ustanovení; dvojí čtení AI)

> vydaným orgánem pomoci v hmotné nouzi o dávce, která je mu poskytována podle jiného právního předpisu

Poplatek 90 Kč za pohotovost neplatí ten, kdo doloží dávku pomoci v hmotné nouzi. Příspěvek na živobytí a doplatek na bydlení, kterých se to hlavně týkalo, však od 1. října 2025 nahradila dávka státní sociální pomoci podle zákona č. 151/2025 Sb. Doprovodný zákon č. 152/2025 Sb. to v § 7 odst. 1 písm. f) promítl, v § 16a ne. Kdo pobírá novou dávku na živobytí, tak podle slov zákona osvobozen není; výjimka zbyla jen pro příjemce mimořádné okamžité pomoci.

**[§ 9 odst. 3, 114/1992 Sb.](https://e-sbirka.gov.cz/sb/1992/114/2026-12-01#par_9-odst_3)** (Pravidlo, které nelze použít; dvojí čtení AI)

> Výši odvodů, podmínky pro jejich ukládání i případné prominutí stanoví zvláštní zákon.

Kdo kácí stromy kvůli stavbě a nedostane příkaz k náhradní výsadbě, má podle zákona zaplatit odvod obci. Kdo kácí načerno, má zaplatit odvod Státnímu fondu životního prostředí. Výši odvodu a podmínky má ale určit zvláštní zákon. Že chybí, konstatoval už Ústavní soud v nálezu č. 210/2005 Sb., a nenašli jsme ho ani v dnešních předpisech. Odvod proto nelze vyměřit.

**[§ 25 odst. 5 písm. b) a e), 201/2012 Sb.](https://e-sbirka.gov.cz/sb/2012/201/2026-01-01#par_25-odst_5-pism_e)** (Rozpor dvou pravidel; dvojí čtení AI)

> 50 000 Kč, jde-li o přestupek podle odstavce 1 písm. a), i), p) nebo v), nebo odstavce 2 písm. c)

Za tentýž přestupek, použití barev nebo laků s příliš vysokým obsahem organických látek, stanoví zákon dvě různé horní hranice pokuty: 2 000 000 Kč a 50 000 Kč. Obě platí současně a zákon neříká, která má přednost; v pochybnostech by se měla použít nižší. Vyšší částka se k tomuto přestupku dostala od 1. ledna 2026 zřejmě omylem.

**[§ 10 odst. 2 písm. c), 94/2021 Sb.](https://e-sbirka.gov.cz/sb/2021/94/2025-07-01#par_10-odst_2-pism_c)** (Odkaz na zrušené ustanovení; dokázáno)

> c) 100 000 Kč, jde-li o nedodržení mimořádného opatření podle § 2 odst. 2 písm. c), f), g), o), p), q), s) nebo t),

Text odkazuje na § 2 odst. 2 písm. c), f), g), o), p), q), s) a t) tohoto zákona. Od 1. prosince 2022 tam tato ustanovení nejsou, odkaz v textu přesto je.
<!-- examples:end -->

## O co se nález opírá

- **Dokázáno.** Jádro Leanu ověřilo, že nález plyne z dat e-Sbírky, například že předpis citované ustanovení nemá.
- **Strojová kontrola.** Nález našel program podle pevného pravidla, důkaz k němu není.
- **Dvojí čtení AI.** Zákon přečetla umělá inteligence a druhé čtení, oddělené, ale týmž druhem modelu, se nález neúspěšně pokusilo vyvrátit. Je to názor na smysl textu, ne důkaz.

Dokázané není, že zákonodárce chyboval, že je ustanovení neplatné ani že jsme našli všechno. Data e-Sbírky mohou sama obsahovat
chybu. U spustitelných pravidel Lean ověřuje věty o našem přepisu, ne to, že přepis odpovídá zákonu. Nálezy neposuzoval
právník a nejsou právní radou.

Podrobnosti: [metodika](docs/methodology.cs.md), [co přesně je dokázáno](docs/lean.md) (anglicky),
[postup čtení](docs/reading-protocol.md) (anglicky), [popis souborů s výsledky](results/SCHEMA.md) (anglicky).

## Jak si vše sestavit znovu

Potřebujete Python 3, [Lean 4](https://lean-lang.org) (verzi určuje `lean-toolchain`) a asi 60 GB místa na disku. Knihovny pro Python nejsou potřeba.

```sh
# 1. data e-Sbírky; --snapshot je den, ke kterému se bere účinné znění
python3 tools/fetch.py
python3 tools/ingest.py --snapshot 2026-12-23

# 2. nálezy a důkazy
python3 tools/find_faults.py && python3 tools/gen_lean.py && python3 tools/build_lean.py
python3 tools/find_faults.py --apply-lean-map
python3 tools/merge_rules.py && python3 tools/precision.py score && python3 tools/summarize.py

# 3. web a čísla v tomto souboru
python3 web/build.py --serve 8000
python3 tools/update_readme.py
```

Čtení umělou inteligencí se tím neopakuje, jeho výsledky jsou uložené v `review/`. Důkazy samotné ověří `python3 tools/build_lean.py`
i bez stahování dat.

| Složka | Obsah |
|---|---|
| `CzLaw/` | předpisy, odkazy, důkazy nálezů a spustitelná pravidla v Leanu |
| `results/` | nálezy a souhrnná čísla |
| `review/` | obě čtení s důvody, doklady k závažným nálezům a vzorky k posouzení |
| `tools/` | stažení dat, kontroly, generování |
| `web/` | dvojjazyčný web |

## Data

Zdrojem jsou [otevřená data e-Sbírky](https://opendata.eselpoint.gov.cz/datove-sady-esbirka/), která zveřejňuje Ministerstvo vnitra. Texty právních
předpisů jsou úřední díla, na která se autorské právo nevztahuje (§ 3 písm. a) zákona č. 121/2000 Sb.). Úplná znění v e-Sbírce jsou jen informativní,
závazný je text vyhlášený ve Sbírce zákonů. Tento projekt nemluví za žádný úřad.

## Licence

Kód (`CzLaw/`, `tools/`, `web/`) je pod licencí [MIT](LICENSE). Nálezy, vysvětlení a dokumentace (`results/`, `review/`, `docs/`) jsou pod licencí
[CC BY 4.0](LICENSE-DATA): můžete je šířit i upravovat, když uvedete „České právo v Leanu“ a odkaz. Texty zákonů nám nepatří a autorské právo se na ně
nevztahuje. Písma ve `web/assets/fonts` mají licenci SIL OFL.

## Našli jste chybu?

Založte hlášení (Issue) a uveďte označení nálezu. Nález, který neobstojí, opravíme nebo vyřadíme. Právníkům, kteří by chtěli změřit přesnost
nálezů z dvojího čtení, je určený slepý vzorek `review/lawyer/posudek.html`; stačí ho otevřít v prohlížeči. Do souboru `key.json` se před posouzením nedívejte.

## Na koho navazujeme

- [pavelkudrna83/lean-czech-law](https://github.com/pavelkudrna83/lean-czech-law): kontrola konzistence českého práva s důkazy v Leanu, dohledává i novelu, která odkaz rozbila
- [thewulf7/lean-cz-law](https://github.com/thewulf7/lean-cz-law): formální ověřování českých zákonů v Leanu a Rustu
- [darwin/lean-cz-taxes](https://github.com/darwin/lean-cz-taxes): spustitelný model českých daní a pojistného
- [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law): právo Spojených států v Leanu, předloha uspořádání tohoto projektu
- [MartinMikusat/lean-slovak-law](https://github.com/MartinMikusat/lean-slovak-law): slovenské právo v Leanu

Vytvořeno v [T3 Code](https://t3.codes).
