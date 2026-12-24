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
5. Přečíslování hlásíme, jen když odkazující ustanovení od té doby nikdo neměnil a když text neodpovídá lépe tomu, co je pod číslem dnes.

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
odkazující text, cílový předpis a jeho historii. Dva vzorky posloužily k opravě pravidel. Zveřejněné číslo pochází ze třetího. Nejasné případy
počítáme jako chybné. Verdikty s důvody jsou v `review/precision-sample.jsonl`.

Posuzovatel vidí stejná data jako program, a může tak přehlédnout stejnou chybu. Stalo se to: písmeno i) vedou data často jako
prostý text a my jsme je považovali za chybějící. Odhalila to až pozdější kontrola celého seznamu. Pravidlo jsme opravili a verdikty ve vzorcích
změnili na chybné.

**Nálezy z dvojího čtení** takto změřené nemáme. Třetí model sice souhlasil téměř se vším ve vzorku, při kontrole ale schválil i většinu tvrzení,
která druhý čtenář zamítl. Jeho souhlas proto nevydáváme za přesnost. Verdikty jsou v `review/precision-readings.jsonl`. Tyto nálezy berte jako
podněty, které má ověřit právník.

<!-- numbers:begin -->
Stav k 23. prosince 2026. Čísla doplňuje `tools/summarize.py`, ručně je neměňte.

| | |
|---|---|
| Zkontrolované odkazy | 950 772 |
| z toho přečtené z textu | 1 936 |
| Nejisté odkazy, nehlásíme | 32 490 |
| Záměrné odkazy na staré právo | 49 692 |
| Nálezy v textu a přílohách | 2 665 |
| Všechny nálezy včetně poznámek pod čarou | 5 422 |
| Správných ve vzorku | 204 / 215 (94,9 %; 95% interval 91,1 %–97,1 %) |
| Dvojí čtení: třetí model souhlasil (není to přesnost) | 119 / 120 |
| Kontrola: týž postup schválil i dříve zamítnutá tvrzení | 13 / 18 |

| Druh | text a přílohy | celkem |
|---|---|---|
| Odkaz na nesprávné ustanovení | 646 | 664 |
| Chyba ve formulaci | 555 | 557 |
| Odkaz na zrušené ustanovení | 254 | 515 |
| Odkaz na přečíslované ustanovení | 243 | 399 |
| Zastaralé ustanovení | 182 | 200 |
| Mezera v pravidlech | 127 | 128 |
| Pravidlo, které nelze použít | 98 | 101 |
| Odkaz na zrušený předpis | 96 | 2 253 |
| Rozpor dvou pravidel | 80 | 81 |
| Text říká opak zamýšleného | 68 | 68 |
| Odkaz na neexistující ustanovení | 56 | 68 |
| Nepřesný odkaz | 54 | 142 |
| Úřad, který už neexistuje | 47 | 47 |
| Dvě ustanovení se stejným označením | 37 | 46 |
| Pojem vymezený dvakrát různě | 29 | 29 |
| Stát nebo společenství, které už neexistuje | 22 | 22 |
| Zdvojené slovo | 20 | 20 |
| Přeskočené číslo nebo písmeno | 14 | 19 |
| Odkaz na ustanovení, které ještě neplatí | 9 | 9 |
| Chyba ve výpočtu nebo počtu | 8 | 8 |
| Definice kruhem | 8 | 8 |
| Měna, která už neplatí | 5 | 5 |
| Zrušený zákon uvedený jménem | 5 | 5 |
| Chybné číslo předpisu | 1 | 19 |
| Číslo předpisu, který neexistuje | 1 | 7 |
| Odkaz na předpis, který ještě není účinný | 0 | 1 |
| Datum, které neexistuje | 0 | 1 |
<!-- numbers:end -->

## Doklady k závažným nálezům

Souhlas dvou modelů není důkaz. Nálezy, které měly mít vysokou závažnost, proto prošly ještě jednou kontrolou, která nechtěla názor, ale doklady: novelizační bod,
který chybu způsobil, důvodovou zprávu, směrnici, rozsudek. Každou citaci z předpisů ověřil program znak po znaku. Ke každému nálezu je sepsáno i to, co mluví proti němu.

<!-- evidence:begin -->
| | |
|---|---|
| Zkontrolované nálezy | 63 |
| Obstály s vysokou závažností | 29 |
| z toho doložené jiným dokumentem než samotným ustanovením | 28 |
| Obstály, ale závažnost jsme snížili | 22 |
| Přesunuté mezi sporná místa | 1 |
| Vyřazené | 11 |
<!-- evidence:end -->

Kontrola našla i chyby v našem programu. Data e-Sbírky například zařazují § 42b zákona č. 13/1997 Sb. pod § 41b, program ho proto pokládal za chybějící, a covidový zákon
č. 94/2021 Sb. odkazuje na svá prošlá ustanovení záměrně. Obě příčiny jsme opravili v celém seznamu. Ani tuto kontrolu nedělal právník. Protokoly jsou v `review/high/`.

## Co neumíme

- Kolik chyb nám uniklo, nevíme.
- Odkaz na existující ustanovení považujeme za správný, i když už může obsahovat něco jiného, pokud to data nedokládají.
- Odkazy na právo EU a na mezinárodní smlouvy nekontrolujeme, odkazy uvnitř příloh jen zčásti.
- Některá ustanovení vedou data e-Sbírky špatně zařazená nebo bez označení. Část takových případů rozpoznáme, ale ne všechny.
- Závažnost je náš odhad, ne právní hodnocení.
