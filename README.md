<img src="assets/icon.svg" width="64" height="64" alt="">

# České právo v Leanu

[English](README.en.md)

Hledáme chyby v účinných českých předpisech: odkazy, které nikam nevedou, pravidla, která si odporují, a pokuty, u kterých
zákon zapomněl na částku. Strukturu a odkazy všech účinných předpisů Sbírky zákonů jsme převedli do dokazovacího jazyka
[Lean 4](https://lean-lang.org), takže část nálezů je matematicky dokázaná. Každý nález cituje předpis doslova a odkazuje do e-Sbírky.

## Výsledky

<!-- numbers:begin -->
Stav k 1. ledna 2027. Čísla doplňuje `tools/update_readme.py`.

| | |
|---|---:|
| Účinné předpisy | 8 419 |
| Zkontrolované odkazy | 952 389 |
| **Nálezy ve vlastním textu předpisů** | **2 368** |
| z toho s vysokou závažností | 29 |
| ve vlastním textu: dokázané / strojová kontrola / dvojí čtení AI | 375 / 249 / 1 744 |
| Všechny nálezy, i v přílohách a poznámkách pod čarou | 5 427 |
| Sporná místa, mezi nálezy je nepočítáme | 162 |
| Správné nálezy v náhodném vzorku (bez dvojího čtení) | 201 / 215 (93,5 %, 95% interval 89,4 % – 96,1 %) |
| Přesnost nálezů z dvojího čtení AI | nezměřena, viz [metodika](docs/methodology.cs.md) |
| Zákony přečtené umělou inteligencí | 826 / 828 (100,0 % textu) |
| Zákony se spustitelnými pravidly | 4 |
| Věty ověřené jádrem Leanu | 59 767 |

Nepřečtené zákony č. 220/2026 a 272/2026 Sb. zatím nemají v e-Sbírce text. V 9 zákonech zůstaly nepřečtené přílohy, které jsou v datech jen jako obrázky. Dalším omezením je zpoždění dat: 39 účinných předpisů z posledních týdnů (z toho 24 novel) e-Sbírka ještě nemá jako text, takže jejich změny tu chybí.
<!-- numbers:end -->

Poznámky pod čarou nejsou závazné a zastarávají hromadně, proto je počítáme zvlášť.

## Příklady

<!-- examples:begin -->
**[§ 16a odst. 2 písm. b), 48/1997 Sb.](https://e-sbirka.gov.cz/sb/1997/48/2026-11-01#par_16a-odst_2-pism_b)** (Zastaralé ustanovení; dvojí čtení AI)

> vydaným orgánem pomoci v hmotné nouzi o dávce, která je mu poskytována podle jiného právního předpisu

Poplatek 90 Kč za pohotovost neplatí ten, kdo doloží dávku pomoci v hmotné nouzi. Příspěvek na živobytí a doplatek na bydlení ale od října 2025 postupně nahradila dávka státní sociální pomoci, která mezi dávky v hmotné nouzi nepatří. Doprovodný zákon to v jiné části zákona o zdravotním pojištění upravil, u poplatku ne. Podle slov zákona tak výjimka zůstala jen příjemcům jednorázové mimořádné okamžité pomoci; úřední výklad pro příjemce nové dávky jsme nenašli.

**[§ 92 odst. 4 písm. e), 49/1997 Sb.](https://e-sbirka.gov.cz/sb/1997/49/2027-01-01#par_92-odst_4-pism_e)** (Odkaz na přečíslované ustanovení; Strojová kontrola)

> e) od 100 000 Kč do 5 000 000 Kč, jde-li o přestupek podle odstavce 1 písm. k) nebo m) nebo odstavce 3 písm. d).

Nejpřísnější pokuta od 100 000 do 5 000 000 Kč se váže na písmena k) a m). Ta dříve znamenala neuposlechnutí příkazu ministerstva a provozování letecké dopravy nebo letiště bez povolení. Novela č. 152/2023 Sb. písmena od 1. července 2023 omylem posunula. Pod písmeny k) a m) je dnes řízení sportovního létajícího zařízení bez pilotního průkazu a neuposlechnutí provozovatele letiště, za které předtím hrozilo nejvýše 300 000 Kč.

**[§ 25 odst. 5 písm. b) a c), 201/2012 Sb.](https://e-sbirka.gov.cz/sb/2012/201/2027-01-01#par_25-odst_5-pism_b)** (Mezera v pravidlech; dvojí čtení AI)

> podle odstavce 2 písm. c) nebo h)

Zákon označuje za přestupek, když dovozce či dodavatel neoznačí barvu nebo lak a když firma pracuje bez povinné autorizace, například měří emise. Od 1. ledna 2026 ale tyto dva přestupky chybějí ve výčtu pokut. Předtím za ně hrozilo až 500 000 Kč a 2 000 000 Kč. Podle vládního srovnávacího znění k návrhu měly sazby zůstat; v textu novely č. 42/2025 Sb. jsou však jiná písmena. Zbývá obecná hranice 1 000 Kč.

**[§ 91 odst. 17 písm. d), 458/2000 Sb.](https://e-sbirka.gov.cz/sb/2000/458/2027-01-01#par_91-odst_17-pism_d)** (Odkaz na neexistující ustanovení; dokázáno)

> d) 3 000 000 Kč, jde-li o přestupek uvedený v odstavci 3 písm. t), odstavci 4 písm. zc), odstavci 13 nebo 15.

Zákon stanoví pokutu do 3 000 000 Kč za přestupek podle odstavce 4 písm. zc), jenže takové písmeno neexistuje. Poslanci ho navrhli pro porušení evropských pravidel o přístupu k údajům z měření elektřiny. V konečném zákoně č. 87/2025 Sb. dostal tento přestupek písmeno za), ale odkaz u pokuty se nezměnil. Podle textu se proto na něj použije jen vyšší sazba, která platí pro celý odstavec 4: do 50 000 000 Kč nebo 1 % z čistého obratu.
<!-- examples:end -->

## O co se nález opírá

- **Dokázáno.** Jádro Leanu ověřilo, že nález plyne z dat e-Sbírky, například že předpis citované ustanovení nemá.
- **Strojová kontrola.** Nález našel program podle pevného pravidla, důkaz k němu není.
- **Dvojí čtení AI.** Zákon přečetla umělá inteligence a druhé čtení, oddělené, ale týmž druhem modelu, se nález neúspěšně pokusilo vyvrátit. Je to názor na smysl textu, ne důkaz.

Dokázané není, že zákonodárce chyboval, že je ustanovení neplatné ani že jsme našli všechno. Data e-Sbírky mohou sama obsahovat
chybu. U spustitelných pravidel Lean ověřuje věty o našem přepisu, ne to, že přepis odpovídá zákonu. Nálezy neposuzoval
právník a nejsou právní radou.

Podrobnosti: [metodika](docs/methodology.cs.md), [co se změnilo k 1. lednu 2027](docs/changes.cs.md), [co přesně je dokázáno](docs/lean.md) (anglicky),
[postup čtení](docs/reading-protocol.md) (anglicky), [popis souborů s výsledky](results/SCHEMA.md) (anglicky),
[pokyny pro AI agenty](AGENTS.md) (anglicky).

## Jak si vše sestavit znovu

Potřebujete Python 3, [Lean 4](https://lean-lang.org) (verzi určuje `lean-toolchain`) a asi 60 GB místa na disku. Knihovny pro Python nejsou potřeba.

```sh
# 1. data e-Sbírky; --snapshot je den, ke kterému se bere účinné znění
python3 tools/fetch.py
python3 tools/ingest.py --snapshot 2027-01-01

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
