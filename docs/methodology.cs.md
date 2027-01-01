# Jak hledáme chyby

Procházíme všechny české předpisy Sbírky zákonů účinné ke dni, ke kterému jsou data. Text i odkazy pocházejí z otevřených dat
e-Sbírky. Úplné znění v e-Sbírce je informativní, závazný je text vyhlášený ve Sbírce zákonů. Každý nález cituje slova předpisu
doslova a vede do e-Sbírky.

## O co se nález opírá

- **Dokázáno.** Tvrzení plyne z dat a ověřilo ho jádro systému Lean. Například: v celém předpisu není ustanovení, které by šlo takto citovat.
- **Kontrola programem.** Tvrzení našel program, důkaz v Leanu k němu není.
- **Dvojí čtení.** Text přečetla umělá inteligence a druhé čtení, oddělené, ale týmž druhem modelu, nález potvrdilo.

Důkaz říká, že nález plyne z dat e-Sbírky. Neříká, že zákonodárce udělal chybu.

## Odkazy

1. e-Sbírka má většinu odkazů vyznačenou a u každého vede cílový předpis. Ten přebíráme. Číslo ustanovení ale čteme přímo z textu, protože
   se od cíle odkazu může lišit.
2. Odkazy, které e-Sbírka nevyznačila, čte náš program: „§ 52 odst. 1 písm. c)“, rozpětí, výčty, články, body, přílohy i „odstavec 2“ bez paragrafu.
   Nejtěžší je poznat, o který předpis jde. Bereme jen jasné případy: číslo předpisu, „tohoto zákona“, zkratku zavedenou slovy „dále jen“, nebo
   větu, ve které žádný jiný předpis není. Všechno ostatní jen počítáme jako nejisté a nehlásíme.
3. Cíl hledáme v účinném znění. Když tam není, rozhoduje historie:
   - v žádném znění nebyl: *neexistující ustanovení*;
   - byl a zmizel: *zrušené ustanovení*;
   - novela ho přečíslovala: *přečíslované ustanovení*. Hlásíme to i tehdy, když pod starým číslem dnes stojí něco jiného.
4. Novelu a datum uvádíme jen tehdy, když data o konsolidaci ukazují na jediný předpis a odkazující text je starší než ona.
5. U přečíslovaného ustanovení sledujeme jeho text všemi zněními předpisu ode dne, kdy odkaz vznikl. Když texty nedokazují nástupce ani zrušení,
   nález říká jen to, že číslo už nevede na ustanovení, které bylo míněno.
6. Přečíslování hlásíme, jen když odkazující ustanovení od té doby nikdo neměnil a když text neodpovídá lépe tomu, co je pod číslem dnes.

**Zrušený předpis** hlásíme jednou za předpis a uvádíme počet míst. Nehlásíme novely vyjmenované po „ve znění“, předpisy uvedené v názvu
jiného předpisu, obecné opisy („zákon upravující …“) a názvy, které má i dnes účinný předpis.

## Číslování, slova, zastaralé názvy

- Dvě různá ustanovení se stejným označením; přeskočené číslo nebo písmeno, které nevysvětluje žádná novela. Písmena q, w, x a y se
  běžně vynechávají, ta nehlásíme.
- Zdvojená slova hlásíme jen u slov, která dvakrát za sebou stát nemohou. Ve větě „ochranné zařízení zařízení bránící vzniku úrazů“ chyba není.
- Data, která v kalendáři nejsou, a rozpětí jdoucí pozpátku.
- Zrušené úřady, stát a měnu hledáme podle krátkého ručně sestaveného seznamu s daty (`tools/wording.py`).

## Záměrné odkazy na staré právo

Přechodná ustanovení, novely, zrušovací ustanovení, „ve znění účinném do“, jednorázové a dávno splněné předpisy, nálezy, sdělení a smlouvy
staré právo citují správně. Poznáváme je podle nadpisu, umístění a slov věty. Počítáme je zvlášť, mezi chyby nepatří. Několik desítek případů jsme takto
zařadili až po přečtení; seznam s důvody je v `tools/reviewed.json`.

**Poznámky pod čarou** nejsou závazné a zastarávají hromadně. Počítáme je, ale odděleně od samotného textu a příloh.

## Jak přesné to je

Vzorek vybírá program náhodně, zvlášť z každé skupiny nálezů. Každý nález posuzuje jazykový model (AI), **ne právník**. Čte
odkazující text, cílový předpis a jeho historii. Tři vzorky posloužily k opravě pravidel. Zveřejněné číslo pochází ze
čtvrtého, vylosovaného z dat k 1. lednu 2027. Co ukázal, jsme pak opravili v celém seznamu; číslo zůstává tak, jak vyšlo. Nejasné případy
počítáme jako chybné. Verdikty s důvody jsou v `review/precision-sample.jsonl`.

Posuzovatel vidí stejná data jako program, a může tak přehlédnout stejnou chybu. Stalo se to: písmeno i) vedou data často jako
prostý text a my jsme je považovali za chybějící. Odhalila to až pozdější kontrola celého seznamu. Pravidlo jsme opravili a verdikty ve vzorcích
změnili na chybné.

**Nový stav práva.** Když data posuneme k pozdějšímu dni, každý nález z dvojího čtení, jehož citovaných slov, paragrafu nebo zmíněných paragrafů se
změna dotkla, posoudíme znovu a přečteme nové a změněné zákony. Rozhodnutí jsou v `review/recheck/`, souhrn v [přehledu změn](changes.cs.md).

**Nálezy z dvojího čtení** takto změřené nemáme. Třetí model sice souhlasil téměř se vším ve vzorku, při kontrole ale schválil i většinu tvrzení,
která druhý čtenář zamítl. Jeho souhlas proto nevydáváme za přesnost. Verdikty jsou v `review/precision-readings.jsonl`. Tyto nálezy berte jako
podněty, které má ověřit právník.

<!-- numbers:begin -->
Stav k 1. ledna 2027. Čísla doplňuje `tools/summarize.py`, ručně je neměňte.

| | |
|---|---|
| Zkontrolované odkazy | 952 389 |
| z toho přečtené z textu | 2 417 |
| Nejisté odkazy, nehlásíme | 33 441 |
| Záměrné odkazy na staré právo | 50 439 |
| Nálezy v textu a přílohách | 2 666 |
| Všechny nálezy včetně poznámek pod čarou | 5 427 |
| Správných ve vzorku | 201 / 215 (93,5 %; 95% interval 89,4 %–96,1 %) |
| Dvojí čtení: třetí model souhlasil (není to přesnost) | 119 / 120 |
| Kontrola: týž postup schválil i dříve zamítnutá tvrzení | 13 / 18 |

| Druh | text a přílohy | celkem |
|---|---|---|
| Odkaz na nesprávné ustanovení | 637 | 656 |
| Chyba ve formulaci | 575 | 578 |
| Odkaz na přečíslované ustanovení | 318 | 554 |
| Odkaz na zrušené ustanovení | 190 | 449 |
| Zastaralé ustanovení | 182 | 201 |
| Mezera v pravidlech | 134 | 135 |
| Pravidlo, které nelze použít | 102 | 106 |
| Odkaz na zrušený předpis | 98 | 2 256 |
| Rozpor dvou pravidel | 83 | 85 |
| Text říká opak zamýšleného | 67 | 67 |
| Odkaz na neexistující ustanovení | 54 | 65 |
| Úřad, který už neexistuje | 46 | 46 |
| Dvě ustanovení se stejným označením | 35 | 42 |
| Pojem vymezený dvakrát různě | 29 | 29 |
| Nepřesný odkaz | 26 | 42 |
| Stát nebo společenství, které už neexistuje | 22 | 22 |
| Zdvojené slovo | 19 | 19 |
| Přeskočené číslo nebo písmeno | 12 | 15 |
| Odkaz na ustanovení, které ještě neplatí | 11 | 11 |
| Chyba ve výpočtu nebo počtu | 8 | 8 |
| Definice kruhem | 7 | 7 |
| Měna, která už neplatí | 5 | 5 |
| Zrušený zákon uvedený jménem | 5 | 5 |
| Číslo předpisu, který neexistuje | 1 | 7 |
| Chybné číslo předpisu | 0 | 17 |
<!-- numbers:end -->

## Doklady k závažným nálezům

Souhlas dvou modelů není důkaz. Nálezy, které měly mít vysokou závažnost, proto prošly ještě jednou kontrolou, která nechtěla názor, ale doklady: novelizační bod,
který chybu způsobil, důvodovou zprávu, směrnici, rozsudek. Každou citaci z předpisů ověřil program znak po znaku. Ke každému nálezu je sepsáno i to, co mluví proti němu.

<!-- evidence:begin -->
| | |
|---|---|
| Zkontrolované nálezy | 69 |
| Obstály s vysokou závažností | 30 |
| z toho doložené jiným dokumentem než samotným ustanovením | 29 |
| Obstály, ale závažnost jsme snížili | 25 |
| Přesunuté mezi sporná místa | 2 |
| Vyřazené | 12 |
<!-- evidence:end -->

Kontrola našla i chyby v našem programu. Data e-Sbírky například zařazují § 42b zákona č. 13/1997 Sb. pod § 41b, program ho proto pokládal za chybějící, a covidový zákon
č. 94/2021 Sb. odkazuje na svá prošlá ustanovení záměrně. Obě příčiny jsme opravili v celém seznamu. Ani tuto kontrolu nedělal právník. Protokoly jsou v `review/high/`.

## Co neumíme

- Kolik chyb nám uniklo, nevíme.
- Odkaz na existující ustanovení považujeme za správný, i když už může obsahovat něco jiného, pokud to data nedokládají.
- Odkazy na právo EU a na mezinárodní smlouvy nekontrolujeme, odkazy uvnitř příloh jen zčásti.
- Některá ustanovení vedou data e-Sbírky špatně zařazená nebo bez označení. Část takových případů rozpoznáme, ale ne všechny.
- Závažnost je náš odhad, ne právní hodnocení.
