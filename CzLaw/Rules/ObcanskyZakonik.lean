import CzLaw.Rules.Kalendar

/-!
# Občanský zákoník (zákon č. 89/2012 Sb.) jako spustitelná pravidla

Počítání času (§ 605 až 607), promlčení (§ 629 až 652), zákonná dědická posloupnost se všemi šesti třídami (§ 1635 až 1640),
povinný díl (§ 1642 až 1646), obnovení nájmu mlčky (§ 2230, 2285) a odstoupení spotřebitele od smlouvy (§ 1829).

Předpoklady modelu jsou u definic a v `results/rules/obcansky-zakonik.json`. Věta o modelu není právní rada.
Značky `Zdroj:` a `Text:` kontroluje `tools/check_rule_quotes.py`.
-/

namespace CzLaw.Rules.ObcanskyZakonik

open CzLaw.Rules

/-! ## 1. Počítání času (§ 605 až 607) -/

/-- Konec lhůty určené podle dnů.

Zdroj: 89/2012 § 605 odst. 1
Text: „Lhůta nebo doba určená podle dnů počíná dnem, který následuje po skutečnosti rozhodné pro její počátek.“ -/
def konecDny (skutecnost : Datum) (n : Nat) : Datum := skutecnost.plusDnu n

/-- Konec lhůty určené podle týdnů.

Zdroj: 89/2012 § 605 odst. 2
Text: „Konec lhůty nebo doby určené podle týdnů, měsíců nebo let připadá na den, který se pojmenováním nebo číslem shoduje se
dnem, na který připadá skutečnost, od níž se lhůta nebo doba počítá.“ -/
def konecTydny (skutecnost : Datum) (n : Nat) : Datum := skutecnost.plusDnu (7 * n)

/-- Konec lhůty na `n` měsíců a půl; část měsíce se počítá naposled.

Zdroj: 89/2012 § 606 odst. 1
Text: „Polovinou měsíce se rozumí patnáct dnů“

Zdroj: 89/2012 § 606 odst. 2
Text: „Je-li lhůta nebo doba určena na jeden nebo více měsíců a část měsíce, počítá se část měsíce naposled.“ -/
def konecMesiceAPul (skutecnost : Datum) (n : Nat) : Datum := (skutecnost.plusMesicu n).plusDnu 15

/-- Posun konce **lhůty** z volného dne. Pro dobu (např. výpovědní) zákon posun neuvádí.

Zdroj: 89/2012 § 607
Text: „Připadne-li poslední den lhůty na sobotu, neděli nebo svátek, je posledním dnem lhůty pracovní den nejblíže
následující.“ -/
def posledniDenLhuty (d : Datum) : Datum := d.prvniPracovni 10

/-- Lhůta podle týdnů končí opravdu na den téhož pojmenování. -/
theorem tydny_stejny_den {d : Datum} (h : d.Platne) (n : Nat) : (konecTydny d n).denVTydnu = d.denVTydnu := by
  have := (Datum.plusDnu_platne h (7 * n)).2
  simp only [konecTydny, Datum.denVTydnu, this]; omega

/-- Měsíce nelze sčítat po částech: 31. ledna a dva měsíce je 31. března, měsíc a měsíc 28. března. -/
theorem mesice_se_neskladaji :
    Datum.plusMesicu ⟨2027, 1, 31⟩ 2 = ⟨2027, 3, 31⟩ ∧
    (Datum.plusMesicu ⟨2027, 1, 31⟩ 1).plusMesicu 1 = ⟨2027, 3, 28⟩ := by decide

/-- Proč § 606 odst. 2 určuje pořadí: měsíc a půl od 15. ledna 2027 končí 2. března; kdyby se půlměsíc počítal první,
skončil by 28. února. -/
theorem poradi_casti_mesice :
    konecMesiceAPul ⟨2027, 1, 15⟩ 1 = ⟨2027, 3, 2⟩ ∧
    (Datum.plusDnu ⟨2027, 1, 15⟩ 15).plusMesicu 1 = ⟨2027, 2, 28⟩ := by decide

/-- Posun na pracovní den lhůtu nikdy nezkrátí. -/
theorem posun_nezkrati {d : Datum} (h : d.Platne) : d.poradi ≤ (posledniDenLhuty d).poradi :=
  Datum.prvniPracovni_neklesa 10 h

/-- Pomocná definice: všechny dny roku. -/
def dnyRoku (r : Nat) : List Datum := (List.range (if Datum.prestupny r then 366 else 365)).map (Datum.plusDnu ⟨r, 1, 1⟩)

/-- V letech 2026 až 2035 posune § 607 konec lhůty nejvýše o 5 dnů a vždy na skutečný pracovní den. -/
theorem posun_nejvyse_5 : ∀ r ∈ [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035], ∀ d ∈ dnyRoku r,
    (posledniDenLhuty d).pracovni = true ∧ (posledniDenLhuty d).poradi ≤ d.poradi + 5 := by decide +kernel

/-- Lhůta končící na Štědrý den 2026 (čtvrtek) skončí v pondělí 28. prosince; v roce 2031 (středa) až v pondělí 29. prosince,
tedy o plných 5 dnů později. -/
theorem posun_vanoce : posledniDenLhuty ⟨2026, 12, 24⟩ = ⟨2026, 12, 28⟩ ∧
    posledniDenLhuty ⟨2031, 12, 24⟩ = ⟨2031, 12, 29⟩ := by decide +kernel

/-! ## 2. Promlčení (§ 629 až 652) -/

/-- Pomocná definice: dřívější ze dvou dat. -/
def drivejsi (a b : Datum) : Datum := if a.poradi ≤ b.poradi then a else b

/-- Pomocná definice: pozdější ze dvou dat. -/
def pozdejsi (a b : Datum) : Datum := if a.poradi ≤ b.poradi then b else a

/-- Druh práva podle nejzazší (objektivní) promlčecí lhůty.

Zdroj: 89/2012 § 611
Text: „Promlčují se všechna majetková práva s výjimkou případů stanovených zákonem.“ -/
inductive Pravo where
  | obecne | skoda | skodaUmyslna | obohaceni | obohaceniUmyslne | vyrobek | ujmaNaZdravi
  deriving DecidableEq, Repr

/-- Nejzazší lhůta v letech; počítá se ode dne dospělosti, vzniku škody, obohacení nebo uvedení výrobku na trh. U újmy na
svobodě, životě a zdraví `none`: § 636 odst. 3 odstavce 1 a 2 vylučuje a předpokládáme, že se nepoužije ani § 629 odst. 2.

Zdroj: 89/2012 § 629 odst. 2
Text: „Majetkové právo se promlčí nejpozději uplynutím deseti let ode dne, kdy dospělo, ledaže zákon zvlášť stanoví jinou
promlčecí lhůtu.“

Zdroj: 89/2012 § 636 odst. 1
Text: „Právo na náhradu škody nebo jiné újmy se promlčí nejpozději za deset let ode dne, kdy škoda nebo újma vznikla.“

Zdroj: 89/2012 § 636 odst. 2
Text: „Byla-li škoda nebo újma způsobena úmyslně, promlčí se právo na její náhradu nejpozději za patnáct let ode dne, kdy
škoda nebo újma vznikla.“

Zdroj: 89/2012 § 636 odst. 3
Text: „Pro právo vzniklé z újmy na svobodě, životě nebo na zdraví se odstavce 1 a 2 nepoužijí.“

Zdroj: 89/2012 § 637
Text: „se promlčí nejpozději za deset let ode dne, kdy výrobce uvedl vadný výrobek na trh“

Zdroj: 89/2012 § 638 odst. 1
Text: „Právo na vydání bezdůvodného obohacení se promlčí nejpozději za deset let ode dne, kdy k bezdůvodnému obohacení došlo.“

Zdroj: 89/2012 § 638 odst. 2
Text: „Bylo-li bezdůvodné obohacení nabyto úmyslně, promlčí se právo na jeho vydání nejpozději za patnáct let“ -/
def nejzazsiLhuta : Pravo → Option Nat
  | .obecne | .skoda | .obohaceni | .vyrobek => some 10
  | .skodaUmyslna | .obohaceniUmyslne => some 15
  | .ujmaNaZdravi => none

/-- Poslední den promlčecí lhůty. `poznal` = den, kdy právo mohlo být uplatněno poprvé (věřitel se dozvěděl nebo mohl
dozvědět o rozhodných okolnostech), `vznik` = počátek nejzazší lhůty.

Zdroj: 89/2012 § 629 odst. 1
Text: „Promlčecí lhůta trvá tři roky.“

Zdroj: 89/2012 § 619 odst. 2
Text: „Právo může být uplatněno poprvé, pokud se oprávněná osoba dozvěděla o okolnostech rozhodných pro počátek běhu promlčecí
lhůty, anebo kdy se o nich dozvědět měla a mohla.“ -/
def konecPromlceni (p : Pravo) (poznal vznik : Datum) : Datum :=
  match nejzazsiLhuta p with
  | some n => drivejsi (poznal.plusLet 3) (vznik.plusLet n)
  | none => poznal.plusLet 3

/-- Promlčení nastane vždy do 3 let od vědomosti a do 10, resp. 15 let od vzniku; jen u újmy na zdraví, životě a
svobodě druhá mez chybí. -/
theorem promlceni_meze (p : Pravo) (poznal vznik : Datum) :
    (konecPromlceni p poznal vznik).poradi ≤ (poznal.plusLet 3).poradi ∧
    ∀ n, nejzazsiLhuta p = some n → (konecPromlceni p poznal vznik).poradi ≤ (vznik.plusLet n).poradi := by
  unfold konecPromlceni drivejsi
  cases h : nejzazsiLhuta p with
  | none => simp
  | some n =>
    refine ⟨by simp only; split <;> omega, ?_⟩
    intro m hm
    cases hm
    simp only; split <;> omega

/-- Kdo se o svém právu dozví později, nemá nikdy dřívější konec lhůty. -/
theorem promlceni_monotonni (p : Pravo) {a b : Datum} (vznik : Datum) (ha : a.Platne) (hb : b.Platne)
    (h : a.poradi ≤ b.poradi) : (konecPromlceni p a vznik).poradi ≤ (konecPromlceni p b vznik).poradi := by
  have : (a.plusLet 3).poradi ≤ (b.plusLet 3).poradi := Datum.plusMesicu_mono ha hb _ h
  unfold konecPromlceni drivejsi
  cases nejzazsiLhuta p with
  | none => exact this
  | some n => simp only; split <;> split <;> omega

/-- Kdo se o škodě dozví 9 a půl roku po jejím vzniku, má na žalobu půl roku; u úmyslné škody plné tři roky; po 16 letech už u
úmyslné škody nemá nic, ale u újmy na zdraví plné tři roky. -/
theorem promlceni_priklady :
    konecPromlceni .skoda ⟨2036, 7, 1⟩ ⟨2027, 1, 1⟩ = ⟨2037, 1, 1⟩ ∧
    konecPromlceni .skodaUmyslna ⟨2036, 7, 1⟩ ⟨2027, 1, 1⟩ = ⟨2039, 7, 1⟩ ∧
    (konecPromlceni .skodaUmyslna ⟨2043, 1, 1⟩ ⟨2027, 1, 1⟩).poradi < Datum.poradi ⟨2043, 1, 1⟩ ∧
    konecPromlceni .ujmaNaZdravi ⟨2043, 1, 1⟩ ⟨2027, 1, 1⟩ = ⟨2046, 1, 1⟩ := by decide

/-- Smí si strany ujednat lhůtu `n` let? `proSlabsi` = v neprospěch slabší strany, `chranene` = újma na svobodě, životě,
zdraví nebo úmyslné porušení, `zakonna` = zákonná lhůta.

Zdroj: 89/2012 § 630 odst. 1
Text: „nejméně však v trvání jednoho roku a nejdéle v trvání patnácti let“

Zdroj: 89/2012 § 630 odst. 2
Text: „Je-li kratší nebo delší lhůta ujednána v neprospěch slabší strany, nepřihlíží se k ujednání. Nepřihlíží se ani k ujednání
kratší promlčecí lhůty, jde-li o právo na plnění vyplývající z újmy na svobodě, životě nebo zdraví nebo o právo vzniklé z
úmyslného porušení povinnosti.“ -/
def ujednanaOk (n zakonna : Nat) (protiSlabsi chranene : Bool) : Bool :=
  1 ≤ n && n ≤ 15 && !protiSlabsi && !(chranene && n < zakonna)

/-- Konec lhůty po uznání dluhu; `splniDo` je doba plnění určená v uznání.

Zdroj: 89/2012 § 639
Text: „Uznal-li dlužník svůj dluh, promlčí se právo za deset let ode dne, kdy k uznání dluhu došlo. Určí-li však dlužník v uznání
i dobu, do které splní, promlčí se právo za deset let od posledního dne určené doby.“ -/
def konecPoUznani (uznano : Datum) (splniDo : Option Datum) : Datum := (splniDo.getD uznano).plusLet 10

/-- Proti běžné tříleté lhůtě uznání dluhu věřiteli vždy prospěje. -/
theorem uznani_prodluzi_beznou_lhutu {poznal uznano : Datum} (hp : poznal.Platne) (hu : uznano.Platne)
    (h : poznal.poradi ≤ uznano.poradi) : (poznal.plusLet 3).poradi < (konecPoUznani uznano none).poradi := by
  have h1 : (poznal.plusLet 3).poradi ≤ (uznano.plusLet 3).poradi := Datum.plusMesicu_mono hp hu _ h
  have p := Datum.poradi_rada hu
  have e1 : (uznano.plusLet 3).poradi = _ := Datum.plusMesicu_poradi hu 36
  have e2 : (uznano.plusLet 10).poradi = _ := Datum.plusMesicu_poradi hu 120
  have m := Datum.zacatekMesice_mono (s := uznano.rada + 37) (t := uznano.rada + 120) (by omega) (by omega)
  have s := Datum.zacatekMesice_succ (t := uznano.rada + 36) (by omega)
  have l := Datum.delkaMesice_meze (uznano.rada + 120)
  simp only [Nat.add_assoc, Nat.reduceAdd] at s
  simp only [konecPoUznani, Option.getD_none]
  omega

/-- Proti ujednané patnáctileté lhůtě ji však doslovné znění zkrátí: lhůta od 1. 1. 2026 by skončila 1. 1. 2041, po uznání
1. 1. 2027 skončí už 1. 1. 2037. -/
theorem uznani_muze_zkratit :
    ujednanaOk 15 3 false false = true ∧ Datum.plusLet ⟨2026, 1, 1⟩ 15 = ⟨2041, 1, 1⟩ ∧
    konecPoUznani ⟨2027, 1, 1⟩ none = ⟨2037, 1, 1⟩ := by decide

/-- Právo přiznané rozhodnutím.

Zdroj: 89/2012 § 640
Text: „Právo přiznané rozhodnutím orgánu veřejné moci se promlčí za deset let ode dne, kdy mělo být podle rozhodnutí plněno.“ -/
def konecPoRozhodnuti (plnitDo : Datum) : Datum := plnitDo.plusLet 10

/-- Uznání soudem přiznaného dluhu po dni splatnosti lhůtu nikdy nezkrátí. -/
theorem uznani_po_rozhodnuti {a b : Datum} (ha : a.Platne) (hb : b.Platne) (h : a.poradi ≤ b.poradi) :
    (konecPoRozhodnuti a).poradi ≤ (konecPoUznani b none).poradi := Datum.plusMesicu_mono ha hb _ h

/-- Konec lhůty po překážce (dohodnuté mimosoudní jednání, soudní řízení, hrozba, vyšší moc), která trvala ode dne `od` do dne před `znovu`:
zbytek lhůty doběhne, nejméně však šest měsíců ode dne, kdy začala znovu běžet.

Zdroj: 89/2012 § 647
Text: „počala-li promlčecí lhůta běžet již dříve, po dobu jednání neběží“

Zdroj: 89/2012 § 652
Text: „Pokračuje-li běh promlčecí lhůty po odpadnutí některé z překážek uvedených v § 646 až 651, neskončí promlčecí lhůta dříve
než za šest měsíců ode dne, kdy začala znovu běžet.“ -/
def konecPoPrekazce (puvodni od znovu : Datum) : Datum :=
  pozdejsi (znovu.plusDnu (puvodni.poradi - od.poradi)) (znovu.plusMesicu 6)

/-- Jediný den mimosoudního jednání, na němž se strany dohodly, v poslední den lhůty ji prodlouží
o šest měsíců; tentýž den na jejím začátku o den. -/
theorem prekazka_na_konci_a_na_zacatku :
    konecPoPrekazce ⟨2027, 6, 30⟩ ⟨2027, 6, 30⟩ ⟨2027, 7, 1⟩ = ⟨2028, 1, 1⟩ ∧
    konecPoPrekazce ⟨2027, 6, 30⟩ ⟨2026, 6, 30⟩ ⟨2026, 7, 1⟩ = ⟨2027, 7, 1⟩ := by decide +kernel

/-- Pojistné plnění: lhůta začíná až rok po pojistné události, u životního pojištění trvá deset let.

Zdroj: 89/2012 § 626
Text: „U práva na pojistné plnění počne promlčecí lhůta běžet za jeden rok od pojistné události.“

Zdroj: 89/2012 § 635 odst. 1
Text: „Jedná-li se o životní pojištění, promlčí se právo na pojistné plnění za deset let.“ -/
def konecPojistneho (udalost : Datum) (zivotni : Bool) : Datum :=
  (udalost.plusLet 1).plusLet (if zivotni then 10 else 3)

/-- Od pojistné události tak uplynou 4 roky, u životního pojištění 11 let. -/
theorem pojistne_priklad : konecPojistneho ⟨2026, 5, 10⟩ false = ⟨2030, 5, 10⟩ ∧
    konecPojistneho ⟨2026, 5, 10⟩ true = ⟨2037, 5, 10⟩ := by decide

/-! ## 3. Zákonná dědická posloupnost (§ 1635 až 1640) -/

/-- Postavení osoby vůči pozůstalosti. Zda na její místo nastupují potomci, říká `Stav.nastupujiDeti`.

Zdroj: 89/2012 § 1479
Text: „Kdo zemře před zůstavitelem, nebo současně s ním, nedědí.“

Zdroj: 89/2012 § 1486
Text: „Odmítne-li dědic dědictví, hledí se na něho, jako by dědictví nikdy nenabyl.“ -/
inductive Stav where
  | dedi | zemrel | odmitl | nezpusobily | vydeden | zreklSe
  deriving DecidableEq, Repr

/-- Nastupují děti na místo rodiče, který nedědí? U vyděděného (který zůstavitele přežil) a u toho, kdo se práva předem
zřekl, ne, není-li stanoveno či ujednáno jinak.

Zdroj: 89/2012 § 1635 odst. 2
Text: „Nedědí-li některé dítě, nabývají jeho dědický podíl stejným dílem jeho děti; totéž platí o vzdálenějších potomcích téhož
předka.“

Zdroj: 89/2012 § 1646 odst. 3
Text: „Přežije-li vyděděný potomek zůstavitele, nedědí ani potomci vyděděného potomka, ledaže zůstavitel projeví jinou vůli.“

Zdroj: 89/2012 § 1484 odst. 1
Text: „není-li jinak ujednáno, působí zřeknutí i proti potomkům“ -/
def Stav.nastupujiDeti : Stav → Bool
  | .zemrel | .odmitl | .nezpusobily => true
  | .dedi | .vydeden | .zreklSe => false

/-- Pomocná definice: osoba s číslem, stavem, údajem o nezletilosti a dětmi. -/
inductive Osoba where
  | mk (kdo : Nat) (stav : Stav) (nezletily : Bool) (deti : List Osoba)

mutual
/-- Pomocná definice: dědí osoba, nebo někdo místo ní? -/
def Osoba.kmen : Osoba → Bool
  | .mk _ s _ ds => s = .dedi || (s.nastupujiDeti && nekdo ds)
/-- Pomocná definice: dědí někdo ze seznamu nebo místo něj? -/
def nekdo : List Osoba → Bool
  | [] => false
  | o :: os => o.kmen || nekdo os
end

/-- Pomocná definice: počet kmenů, tedy dílů, na které se podíl dělí. -/
def pocetKmenu (os : List Osoba) : Nat := os.countP Osoba.kmen

mutual
/-- Rozdělení podílu `x`, který připadl na osobu. Nemá-li dítě, které nedědí, žádné nastupující potomky, nepočítá se.

Zdroj: 89/2012 § 1635 odst. 2
Text: „nabývají jeho dědický podíl stejným dílem jeho děti; totéž platí o vzdálenějších potomcích téhož předka“ -/
def Osoba.podily (x : Rat) : Osoba → List (Nat × Rat)
  | .mk k s _ ds =>
    if s = .dedi then [(k, x)] else if s.nastupujiDeti then podilyDeti (x / pocetKmenu ds) ds else []
/-- Každému kmeni podíl `x`.

Zdroj: 89/2012 § 1635 odst. 1
Text: „každý z nich stejným dílem“ -/
def podilyDeti (x : Rat) : List Osoba → List (Nat × Rat)
  | [] => []
  | o :: os => (if o.kmen then o.podily x else []) ++ podilyDeti x os
end

/-- Pomocná definice: součet podílů. -/
def soucet : List (Nat × Rat) → Rat
  | [] => 0
  | x :: xs => x.2 + soucet xs

/-- Pomocná definice: podíl jedné osoby (sečte se, dědí-li z více stran). -/
def podilOsoby (kdo : Nat) (ds : List (Nat × Rat)) : Rat := soucet (ds.filter (·.1 == kdo))

/-- Pomocná definice: `x` rovným dílem mezi osoby. -/
def rovnymDilem (x : Rat) (ks : List Nat) : List (Nat × Rat) := ks.map fun k => (k, x / ks.length)

/-- Příbuzní zůstavitele. Rodiče, prarodiče, praprarodiče a spolužijící osoby se uvádějí jen ti, kteří dědí.
Praprarodiče jsou čtyři dvojice: rodiče otcova otce, otcovy matky, matčina otce, matčiny matky.

Zdroj: 89/2012 § 1636 odst. 1
Text: „kteří žili se zůstavitelem nejméně po dobu jednoho roku před jeho smrtí ve společné domácnosti a kteří z tohoto důvodu
pečovali o společnou domácnost nebo byli odkázáni výživou na zůstavitele“

Zdroj: 89/2012 § 1639 odst. 1
Text: „Prarodičům zůstavitelova otce připadá polovina dědictví, prarodičům zůstavitelovy matky druhá polovina.“ -/
structure Rodina where
  manzel : Option Nat := none
  deti : List Osoba := []
  rodice : List Nat := []
  spoluzijici : List Nat := []
  sourozenci : List Osoba := []
  prarodice : List Nat := []
  otcovaA : List Nat := []
  otcovaB : List Nat := []
  matcinaA : List Nat := []
  matcinaB : List Nat := []
  detiPrarodicu : List Osoba := []

/-- Pomocná definice: osoba bez dětí v evidenci. -/
def Osoba.bezDeti : Osoba → Osoba
  | .mk k s n _ => .mk k s n []

/-- Ve třetí a šesté třídě nastupují jen děti, ne vzdálenější potomci.

Zdroj: 89/2012 § 1637 odst. 2
Text: „Nedědí-li některý ze sourozenců zůstavitele, nabývají jeho dědický podíl stejným dílem jeho děti.“

Zdroj: 89/2012 § 1640 odst. 2
Text: „Nedědí-li některé z dětí prarodičů zůstavitele, dědí jeho děti.“ -/
def Osoba.jenDeti : Osoba → Osoba
  | .mk k s n ds => .mk k s n (ds.map Osoba.bezDeti)

/-- Pomocná definice: děti osoby. -/
def Osoba.potomci : Osoba → List Osoba
  | .mk _ _ _ ds => ds

/-- Pomocná definice: číslo osoby, která sama dědí. -/
def Osoba.dedic : Osoba → Option Nat
  | .mk k s _ _ => if s = .dedi then some k else none

/-- Děti dětí sourozenců.

Zdroj: 89/2012 § 1640 odst. 1
Text: „dědí v šesté třídě děti dětí sourozenců zůstavitele a děti prarodičů zůstavitele, každý stejným dílem“ -/
def Rodina.prasynovci (r : Rodina) : List Nat :=
  ((r.sourozenci.flatMap Osoba.potomci).flatMap Osoba.potomci).filterMap Osoba.dedic

/-- Která třída dědí; 0 = žádná. Text o osobě, která se zůstavitelem jen žila, připouští dvě čtení: podle
`samaVeDruhe = true` otevře druhou třídu i sama (§ 1636 odst. 1), podle `false` přichází na řadu až ve třetí třídě vedle
sourozenců (§ 1637 odst. 1). Používáme druhé čtení.

Zdroj: 89/2012 § 1636 odst. 1
Text: „Nedědí-li zůstavitelovi potomci, dědí ve druhé třídě manžel, zůstavitelovi rodiče a dále ti, kteří žili se zůstavitelem“

Zdroj: 89/2012 § 1637 odst. 1
Text: „Nedědí-li manžel ani žádný z rodičů, dědí ve třetí třídě stejným dílem zůstavitelovi sourozenci a ti, kteří žili se
zůstavitelem“

Zdroj: 89/2012 § 1638
Text: „Nedědí-li žádný dědic ve třetí třídě, dědí ve čtvrté třídě stejným dílem prarodiče zůstavitele.“

Zdroj: 89/2012 § 1639 odst. 1
Text: „Nedědí-li žádný z dědiců čtvrté třídy, dědí v páté třídě jen prarodiče rodičů zůstavitele.“

Zdroj: 89/2012 § 1640 odst. 1
Text: „Nedědí-li žádný z dědiců páté třídy, dědí v šesté třídě“ -/
def Rodina.trida (r : Rodina) (samaVeDruhe : Bool := false) : Nat :=
  if nekdo r.deti then 1
  else if r.manzel.isSome || r.rodice.length ≠ 0 || (samaVeDruhe && r.spoluzijici.length ≠ 0) then 2
  else if nekdo (r.sourozenci.map Osoba.jenDeti) || r.spoluzijici.length ≠ 0 then 3
  else if r.prarodice.length ≠ 0 then 4
  else if r.otcovaA.length + r.otcovaB.length + r.matcinaA.length + r.matcinaB.length ≠ 0 then 5
  else if r.prasynovci.length ≠ 0 || nekdo (r.detiPrarodicu.map Osoba.jenDeti) then 6
  else 0

/-- První třída: `n` kmenů dětí a manžel.

Zdroj: 89/2012 § 1635 odst. 1
Text: „V první třídě dědiců dědí zůstavitelovy děti a jeho manžel, každý z nich stejným dílem.“ -/
def trida1 (r : Rodina) : List (Nat × Rat) :=
  let n := pocetKmenu r.deti
  match r.manzel with
  | none => podilyDeti (1 / n) r.deti
  | some m => (m, 1 / (n + 1)) :: podilyDeti (1 / (n + 1)) r.deti

/-- Druhá třída. Dědí-li s manželem `n` dalších osob, měl by rovným dílem 1/(n + 1), což pro n ≥ 1 není nikdy víc než
polovina; dostane tedy právě polovinu a ostatní se dělí o druhou.

Zdroj: 89/2012 § 1636 odst. 2
Text: „Dědici druhé třídy dědí stejným dílem, manžel však vždy nejméně polovinu pozůstalosti.“ -/
def trida2 (r : Rodina) : List (Nat × Rat) :=
  let ostatni := r.rodice ++ r.spoluzijici
  match r.manzel with
  | none => rovnymDilem 1 ostatni
  | some m => if ostatni.length = 0 then [(m, 1)] else (m, 1 / 2) :: rovnymDilem (1 / 2) ostatni

/-- Třetí třída.

Zdroj: 89/2012 § 1637 odst. 1
Text: „dědí ve třetí třídě stejným dílem zůstavitelovi sourozenci a ti, kteří žili se zůstavitelem nejméně po dobu jednoho roku“ -/
def trida3 (r : Rodina) : List (Nat × Rat) :=
  let s := r.sourozenci.map Osoba.jenDeti
  let n := pocetKmenu s + r.spoluzijici.length
  podilyDeti (1 / n) s ++ r.spoluzijici.map fun k => ((k, 1 / (n : Rat)) : Nat × Rat)

/-- Pomocná definice: `x` napůl mezi dvě skupiny; je-li jedna prázdná, připadne vše druhé. -/
def napul (x : Rat) (a b : Nat) (f g : Rat → List (Nat × Rat)) : List (Nat × Rat) :=
  if a = 0 then g x else if b = 0 then f x else f (x / 2) ++ g (x / 2)

/-- Pátá třída: napůl podle rodiče, pak podle dvojice, pak podle člena dvojice.

Zdroj: 89/2012 § 1639 odst. 1
Text: „Obě dvojice prarodičů se dělí rovným dílem o polovinu, která na ně připadá.“

Zdroj: 89/2012 § 1639 odst. 2
Text: „Nedědí-li jednotlivý člen dvojice, připadne uvolněná osmina druhému členu. Nedědí-li dvojice, připadne tato čtvrtina
druhé dvojici téže strany. Nedědí-li ani jedna dvojice téže strany, připadá dědictví dvojicím druhé strany ve stejném poměru, v
jakém se dělí o polovinu dědictví, která jim připadá přímo.“ -/
def trida5 (r : Rodina) : List (Nat × Rat) :=
  napul 1 (r.otcovaA.length + r.otcovaB.length) (r.matcinaA.length + r.matcinaB.length)
    (fun x => napul x r.otcovaA.length r.otcovaB.length (rovnymDilem · r.otcovaA) (rovnymDilem · r.otcovaB))
    (fun x => napul x r.matcinaA.length r.matcinaB.length (rovnymDilem · r.matcinaA) (rovnymDilem · r.matcinaB))

/-- Šestá třída. Zákon neříká, jaký podíl mají děti dítěte prarodičů, které nedědí; stejně jako v § 1637 odst. 2 je
necháváme dělit se o podíl svého rodiče.

Zdroj: 89/2012 § 1640 odst. 1
Text: „děti dětí sourozenců zůstavitele a děti prarodičů zůstavitele, každý stejným dílem“

Zdroj: 89/2012 § 1640 odst. 2
Text: „Nedědí-li některé z dětí prarodičů zůstavitele, dědí jeho děti.“ -/
def trida6 (r : Rodina) : List (Nat × Rat) :=
  let s := r.detiPrarodicu.map Osoba.jenDeti
  let n := pocetKmenu s + r.prasynovci.length
  podilyDeti (1 / n) s ++ r.prasynovci.map fun k => ((k, 1 / (n : Rat)) : Nat × Rat)

/-- Dědicové ze zákona a jejich podíly; prázdný seznam znamená odúmrť.

Zdroj: 89/2012 § 1634 odst. 1
Text: „Nedědí-li žádný dědic ani podle zákonné dědické posloupnosti, připadá dědictví státu“

Zdroj: 89/2012 § 1638
Text: „dědí ve čtvrté třídě stejným dílem prarodiče zůstavitele“ -/
def Rodina.dedicove (r : Rodina) (samaVeDruhe : Bool := false) : List (Nat × Rat) :=
  match r.trida samaVeDruhe with
  | 1 => trida1 r
  | 2 => trida2 r
  | 3 => trida3 r
  | 4 => rovnymDilem 1 r.prarodice
  | 5 => trida5 r
  | 6 => trida6 r
  | _ => []

/-! ### Součet podílů -/

theorem soucet_append (a b : List (Nat × Rat)) : soucet (a ++ b) = soucet a + soucet b := by
  induction a with
  | nil => simp only [List.nil_append, soucet]; grind
  | cons x xs ih => simp only [List.cons_append, soucet, ih]; grind

theorem kladne {n : Nat} (h : n ≠ 0) : (n : Rat) ≠ 0 := by
  have : (0 : Rat) < n := by exact_mod_cast Nat.pos_of_ne_zero h
  grind

theorem soucet_map (y : Rat) (ks : List Nat) : soucet (ks.map fun k => (k, y)) = ks.length * y := by
  induction ks with
  | nil => simp only [List.map_nil, soucet, List.length_nil]; grind
  | cons k ks ih => simp only [List.map_cons, soucet, ih, List.length_cons]; push_cast; grind

theorem soucet_rovnym_dilem (x : Rat) (ks : List Nat) (h : ks.length ≠ 0) : soucet (rovnymDilem x ks) = x := by
  have := kladne h
  unfold rovnymDilem
  rw [soucet_map]; grind

theorem nekdo_pocet (os : List Osoba) : nekdo os = true ↔ pocetKmenu os ≠ 0 := by
  induction os with
  | nil => simp [nekdo, pocetKmenu]
  | cons o os ih =>
    simp only [nekdo, pocetKmenu, List.countP_cons, Bool.or_eq_true] at *
    cases o.kmen <;> simp_all

mutual
theorem soucet_osoba (x : Rat) : ∀ o : Osoba, o.kmen = true → soucet (o.podily x) = x
  | .mk k s n ds, h => by
    unfold Osoba.podily
    by_cases h1 : s = .dedi
    · simp only [h1, ite_true, soucet]; grind
    · simp only [Osoba.kmen, h1, decide_false, Bool.false_or, Bool.and_eq_true] at h
      have h2 := kladne ((nekdo_pocet ds).1 h.2)
      simp only [h1, h.1, ite_true, ite_false]
      rw [soucet_deti]; grind
/-- Rozdělí-li se každému kmeni `x`, rozdělí se dohromady přesně počet kmenů krát `x`. -/
theorem soucet_deti (x : Rat) : ∀ os : List Osoba, soucet (podilyDeti x os) = pocetKmenu os * x
  | [] => by simp only [podilyDeti, soucet, pocetKmenu, List.countP_nil]; grind
  | o :: os => by
    simp only [podilyDeti, soucet_append, soucet_deti x os, pocetKmenu, List.countP_cons]
    cases h : o.kmen
    · simp only [Bool.false_eq_true, ite_false, soucet]; push_cast; grind
    · simp only [ite_true, soucet_osoba x o h]; push_cast; grind
end

theorem soucet_napul (x : Rat) (a b : Nat) (f g : Rat → List (Nat × Rat)) (h : a + b ≠ 0)
    (hf : ∀ y, a ≠ 0 → soucet (f y) = y) (hg : ∀ y, b ≠ 0 → soucet (g y) = y) : soucet (napul x a b f g) = x := by
  unfold napul
  split
  · exact hg x (by omega)
  · split
    · exact hf x (by omega)
    · rw [soucet_append, hf _ (by omega), hg _ (by omega)]; grind

/-- **Podíly zákonných dědiců dávají vždy dohromady celou pozůstalost**, v každé třídě a pro každou rodinu, ať je kdokoli
vyděděn, odmítne nebo zemřel; při obou čteních § 1636 a 1637. Jedinou výjimkou je odúmrť, kdy nedědí nikdo. -/
theorem podily_davaji_celek (r : Rodina) (c : Bool) :
    (r.trida c ≠ 0 → soucet (r.dedicove c) = 1) ∧ (r.trida c = 0 → r.dedicove c = []) := by
  have half : (1 : Rat) / 2 + 1 / 2 = 1 := by grind
  unfold Rodina.dedicove Rodina.trida
  split
  · rename_i h1
    have hn := kladne ((nekdo_pocet r.deti).1 h1)
    refine ⟨fun _ => ?_, by simp⟩
    simp only [trida1]
    have hn1 := kladne (Nat.succ_ne_zero (pocetKmenu r.deti))
    push_cast at hn1
    split
    · rw [soucet_deti]; grind
    · simp only [soucet, soucet_deti]; grind
  split
  · rename_i _ h2
    refine ⟨fun _ => ?_, by simp⟩
    simp only [trida2]
    split
    · rename_i hm
      apply soucet_rovnym_dilem
      have : r.rodice.length ≠ 0 ∨ r.spoluzijici.length ≠ 0 := by
        cases c <;> simp [hm] at h2 <;> grind
      simp only [List.length_append]; omega
    · split
      · simp only [soucet]; grind
      · rename_i h3
        simp only [soucet, soucet_rovnym_dilem _ _ h3]; exact half
  split
  · rename_i _ _ h3
    refine ⟨fun _ => ?_, by simp⟩
    simp only [trida3, soucet_append, soucet_deti, soucet_map]
    rw [Bool.or_eq_true, nekdo_pocet, decide_eq_true_eq] at h3
    have := kladne (n := pocetKmenu (r.sourozenci.map Osoba.jenDeti) + r.spoluzijici.length) (by omega)
    push_cast at this ⊢; grind
  split
  · rename_i h4
    exact ⟨fun _ => soucet_rovnym_dilem _ _ h4, by simp⟩
  split
  · rename_i h5
    refine ⟨fun _ => ?_, by simp⟩
    unfold trida5
    apply soucet_napul _ _ _ _ _ (by omega) <;> intro y hy <;>
      apply soucet_napul _ _ _ _ _ hy <;> intro z hz <;> exact soucet_rovnym_dilem _ _ hz
  split
  · rename_i h6
    refine ⟨fun _ => ?_, by simp⟩
    simp only [trida6, soucet_append, soucet_deti, soucet_map]
    rw [Bool.or_eq_true, nekdo_pocet, decide_eq_true_eq] at h6
    have := kladne (n := pocetKmenu (r.detiPrarodicu.map Osoba.jenDeti) + r.prasynovci.length) (by omega)
    push_cast at this ⊢; grind
  · exact ⟨fun h => absurd rfl h, fun _ => rfl⟩

/-! ### Manžel -/

/-- Pomocná definice: podíl pozůstalého manžela. -/
def Rodina.podilManzela (r : Rodina) : Rat :=
  if nekdo r.deti then 1 / (pocetKmenu r.deti + 1)
  else if (r.rodice ++ r.spoluzijici).length = 0 then 1 else 1 / 2

/-- Pozůstalý manžel vždy dědí, a to v první nebo druhé třídě; sourozenci a vzdálenější příbuzní vedle něj nedědí nikdy. -/
theorem manzel_vzdy_dedi (r : Rodina) (m : Nat) (h : r.manzel = some m) (c : Bool) :
    (m, r.podilManzela) ∈ r.dedicove c ∧ r.trida c ≤ 2 := by
  unfold Rodina.podilManzela Rodina.dedicove Rodina.trida
  by_cases h1 : nekdo r.deti = true
  · simp [h1, trida1, h]
  · simp only [h1, h, Option.isSome_some, Bool.true_or, ite_true, Bool.false_eq_true, ite_false, trida2]
    split <;> simp

/-- Manžel má aspoň polovinu, právě když se vedle něj dědí nejvýše na jeden kmen dětí. Dvě děti stačí, aby měl třetinu. -/
theorem manzel_aspon_polovina (r : Rodina) : 1 / 2 ≤ r.podilManzela ↔ pocetKmenu r.deti ≤ 1 := by
  have hk := nekdo_pocet r.deti
  unfold Rodina.podilManzela
  by_cases h1 : nekdo r.deti = true
  · have h2 := hk.1 h1
    simp only [h1, ite_true]
    by_cases h3 : pocetKmenu r.deti = 1
    · simp only [h3]; decide +kernel
    · have h4 : (2 : Rat) ≤ pocetKmenu r.deti := by exact_mod_cast (show 2 ≤ pocetKmenu r.deti by omega)
      have h5 : (1 : Rat) / (pocetKmenu r.deti + 1) < 1 / 2 := by
        rw [Rat.div_lt_iff (by grind)]; grind
      constructor
      · intro h; grind
      · intro h; omega
  · have h2 : pocetKmenu r.deti = 0 := by
      rcases Nat.eq_zero_or_pos (pocetKmenu r.deti) with h | h
      · exact h
      · exact absurd (hk.2 (by omega)) h1
    simp only [h1, h2, Bool.false_eq_true, ite_false]
    refine ⟨fun _ => by omega, fun _ => ?_⟩
    split <;> decide +kernel

/-- Pomocná definice: bezdětná osoba ve stavu `s`. -/
def clovek (k : Nat) (s : Stav) (nezletily : Bool := false) (deti : List Osoba := []) : Osoba := .mk k s nezletily deti

/-- Odmítnutí, z něhož má mít prospěch pozůstalý rodič, nemusí vyjít. Manžel (0), dvě děti (1, 2), žijící
rodiče zůstavitele (3, 4): odmítne-li jedno dítě, má manžel polovinu; odmítnou-li obě, má také jen polovinu a zbytek připadne prarodičům dětí. -/
theorem odmitnuti_vsech_deti :
    Rodina.dedicove { manzel := some 0, deti := [clovek 1 .dedi, clovek 2 .dedi], rodice := [3, 4] } =
      [(0, 1/3), (1, 1/3), (2, 1/3)] ∧
    Rodina.dedicove { manzel := some 0, deti := [clovek 1 .dedi, clovek 2 .odmitl], rodice := [3, 4] } =
      [(0, 1/2), (1, 1/2)] ∧
    Rodina.dedicove { manzel := some 0, deti := [clovek 1 .odmitl, clovek 2 .odmitl], rodice := [3, 4] } =
      [(0, 1/2), (3, 1/4), (4, 1/4)] := by decide +kernel

/-- Odmítne-li dítě, které má samo děti, manželovi se nic nezmění: podíl přejde na vnuky. Vyděděné dítě podíl svým dětem
nepředá. -/
theorem odmitnuti_s_vnuky :
    Rodina.dedicove { manzel := some 0, deti := [clovek 1 .dedi, clovek 2 .odmitl false [clovek 5 .dedi, clovek 6 .dedi]] } =
      [(0, 1/3), (1, 1/3), (5, 1/6), (6, 1/6)] ∧
    Rodina.dedicove { manzel := some 0, deti := [clovek 1 .dedi, clovek 2 .vydeden false [clovek 5 .dedi, clovek 6 .dedi]] } =
      [(0, 1/2), (1, 1/2)] := by decide +kernel

/-! ### Mezery a nejasnosti v textu tříd -/

/-- Osoba, která se zůstavitelem jen žila (1), a jeho sourozenec (2), bez manžela a rodičů: podle § 1637 dědí každý půl, podle
samotného znění § 1636 odst. 1 by osoba spolužijící dědila vše ve druhé třídě. -/
theorem spoluzijici_dve_cteni :
    Rodina.dedicove { spoluzijici := [1], sourozenci := [clovek 2 .dedi] } = [(2, 1/2), (1, 1/2)] ∧
    Rodina.dedicove { spoluzijici := [1], sourozenci := [clovek 2 .dedi] } (samaVeDruhe := true) = [(1, 1)] := by
  decide +kernel

/-- Obě čtení se liší jen tehdy, když nedědí potomek, manžel ani rodič a zůstavitel s někým žil. -/
theorem spoluzijici_kdy_se_lisi (r : Rodina) (h : r.trida true ≠ r.trida false) :
    nekdo r.deti = false ∧ r.manzel = none ∧ r.rodice = [] ∧ r.spoluzijici ≠ [] := by
  unfold Rodina.trida at h
  by_cases h1 : nekdo r.deti = true
  · simp [h1] at h
  · cases hm : r.manzel <;> cases hr : r.rodice <;> cases hs : r.spoluzijici <;> simp_all

/-- Šestá třída „po hlavách“: jiné možné čtení, podle něhož by každý, kdo v ní dědí, měl stejný díl.

Zdroj: 89/2012 § 1640 odst. 1
Text: „každý stejným dílem“ -/
def trida6PoHlavach (r : Rodina) : List (Nat × Rat) := rovnymDilem 1 ((trida6 r).map (·.1))

/-- Strýc (1) dědí, druhý strýc zemřel a má tři děti (3, 4, 5). Podle kmenů má strýc polovinu a bratranci po šestině, po
hlavách každý čtvrtinu. § 1640 odst. 2 mezi tím nerozhoduje, na rozdíl od § 1635 odst. 2 a § 1637 odst. 2. -/
theorem sesta_trida_dve_cteni :
    let r : Rodina := { detiPrarodicu := [clovek 1 .dedi, clovek 2 .zemrel false [clovek 3 .dedi, clovek 4 .dedi, clovek 5 .dedi]] }
    r.dedicove = [(1, 1/2), (3, 1/6), (4, 1/6), (5, 1/6)] ∧
    trida6PoHlavach r = [(1, 1/4), (3, 1/4), (4, 1/4), (5, 1/4)] := by decide +kernel

/-- Vnuk sourozence dědí až v šesté třídě: jediná žijící prababička (9) ho vyloučí, zatímco syn téhož sourozence by dědil. -/
theorem vnuk_sourozence_az_v_seste :
    Rodina.dedicove { sourozenci := [clovek 1 .zemrel false [clovek 2 .zemrel false [clovek 3 .dedi]]], otcovaA := [9] } = [(9, 1)] ∧
    Rodina.dedicove { sourozenci := [clovek 1 .zemrel false [clovek 2 .zemrel false [clovek 3 .dedi]]] } = [(3, 1)] ∧
    Rodina.dedicove { sourozenci := [clovek 1 .zemrel false [clovek 2 .dedi]], otcovaA := [9] } = [(2, 1)] := by
  decide +kernel

/-- Pátá třída: osm praprarodičů po osmině; přežije-li z otcovy strany jen jeden, má celou polovinu. -/
theorem pata_trida_priklady :
    Rodina.dedicove { otcovaA := [1, 2], otcovaB := [3, 4], matcinaA := [5, 6], matcinaB := [7, 8] } =
      [(1, 1/8), (2, 1/8), (3, 1/8), (4, 1/8), (5, 1/8), (6, 1/8), (7, 1/8), (8, 1/8)] ∧
    Rodina.dedicove { otcovaB := [3], matcinaA := [5, 6], matcinaB := [7] } =
      [(3, 1/2), (5, 1/8), (6, 1/8), (7, 1/4)] := by decide +kernel

/-! ## 4. Povinný díl (§ 1642 až 1646) -/

/-- Jaká část zákonného podílu je povinný díl.

Zdroj: 89/2012 § 1643 odst. 2
Text: „Je-li nepominutelný dědic nezletilý, musí se mu dostat alespoň tolik, kolik činí tři čtvrtiny jeho zákonného dědického
podílu. Je-li nepominutelný dědic zletilý, musí se mu dostat alespoň tolik, kolik činí čtvrtina jeho zákonného dědického
podílu.“ -/
def castPovinna (nezletily : Bool) : Rat := if nezletily then 3 / 4 else 1 / 4

mutual
/-- Počítá se osoba nebo její kmen při výpočtu povinných dílů ostatních? Kdo dědictví odmítl, v § 1645 uveden není.

Zdroj: 89/2012 § 1645
Text: „Kdo se zřekl dědictví nebo povinného dílu, kdo je nezpůsobilý dědit nebo kdo byl zůstavitelem vyděděn, právo na povinný díl
nemá, ale při výpočtu povinných dílů ostatních dědiců se k němu hledí právě tak, jako by z dědického práva nebyl vyloučen.“ -/
def Osoba.kmenPD : Osoba → Bool
  | .mk _ s _ ds => match s with
    | .dedi | .nezpusobily | .vydeden | .zreklSe => true
    | .zemrel | .odmitl => nekdoPD ds
/-- Pomocná definice: počítá se někdo ze seznamu? -/
def nekdoPD : List Osoba → Bool
  | [] => false
  | o :: os => o.kmenPD || nekdoPD os
end

/-- Pomocná definice: počet kmenů pro výpočet povinných dílů. -/
def pocetPD (os : List Osoba) : Nat := os.countP Osoba.kmenPD

mutual
/-- Povinné díly v kmeni, jehož zákonný podíl je `x`.

Zdroj: 89/2012 § 1643 odst. 1
Text: „Nepominutelnými dědici jsou děti zůstavitele a nedědí-li, pak jsou jimi jejich potomci.“ -/
def Osoba.povinne (x : Rat) : Osoba → List (Nat × Rat)
  | .mk k s n ds =>
    if s = .dedi then [(k, castPovinna n * x)]
    else if s.nastupujiDeti then povinneDeti (x / pocetPD ds) ds else []
/-- Pomocná definice: totéž pro všechny kmeny. -/
def povinneDeti (x : Rat) : List Osoba → List (Nat × Rat)
  | [] => []
  | o :: os => (if o.kmenPD then o.povinne x else []) ++ povinneDeti x os
end

/-- Povinné díly všech nepominutelných dědiců jako část čisté pozůstalosti. Dědí-li ze zákona i manžel, počítá se do jmenovatele.

Zdroj: 89/2012 § 1642
Text: „Nepominutelnému dědici náleží z pozůstalosti povinný díl.“ -/
def Rodina.povinneDily (r : Rodina) : List (Nat × Rat) :=
  povinneDeti (1 / (pocetPD r.deti + (if r.manzel.isSome then 1 else 0) : Nat)) r.deti

theorem deleno_nezaporne {x : Rat} (h : 0 ≤ x) (n : Nat) : 0 ≤ x / n ∧ n * (x / n) ≤ x := by
  by_cases hn : n = 0
  · subst hn; constructor <;> (simp only [Rat.natCast_ofNat]; grind)
  · have h1 : (0 : Rat) < n := by exact_mod_cast Nat.pos_of_ne_zero hn
    have e : n * (x / n) = x := by grind
    refine ⟨?_, by rw [e]; exact Rat.le_refl⟩
    rcases Rat.le_total (a := 0) (b := x / n) with h2 | h2
    · exact h2
    · rw [Rat.div_def] at *
      exact Rat.mul_nonneg h (Rat.le_of_lt (Rat.inv_pos.2 h1))

mutual
theorem povinne_osoba (x : Rat) (hx : 0 ≤ x) : ∀ o : Osoba, soucet (o.povinne x) ≤ 3 / 4 * x
  | .mk k s n ds => by
    unfold Osoba.povinne
    split
    · cases n <;> simp only [soucet, castPovinna, ite_true, ite_false, Bool.false_eq_true] <;> grind
    · split
      · have h := deleno_nezaporne hx (pocetPD ds)
        have := povinne_deti (x / pocetPD ds) h.1 ds
        grind
      · simp only [soucet]; grind
theorem povinne_deti (x : Rat) (hx : 0 ≤ x) : ∀ os : List Osoba,
    soucet (povinneDeti x os) ≤ 3 / 4 * (pocetPD os * x)
  | [] => by simp only [povinneDeti, soucet, pocetPD, List.countP_nil]; grind
  | o :: os => by
    have a := povinne_osoba x hx o
    have b := povinne_deti x hx os
    simp only [povinneDeti, soucet_append, pocetPD, List.countP_cons] at *
    cases h : o.kmenPD
    · simp only [Bool.false_eq_true, ite_false, soucet]; push_cast; grind
    · simp only [ite_true]; push_cast; grind
end

/-- **Zůstavitel může vždy volně rozhodnout nejméně o čtvrtině pozůstalosti**: součet všech povinných dílů nepřesáhne tři
čtvrtiny, ať má dětí kolik chce a jakkoli starých. -/
theorem volna_ctvrtina (r : Rodina) : soucet r.povinneDily ≤ 3 / 4 := by
  unfold Rodina.povinneDily
  generalize hc : (if r.manzel.isSome then 1 else 0 : Nat) = c
  have h1 := deleno_nezaporne (x := 1) (by decide +kernel) (pocetPD r.deti + c)
  have h2 := povinne_deti _ h1.1 r.deti
  have h3 : (0 : Rat) ≤ c := Rat.natCast_nonneg
  have h4 := Rat.mul_nonneg h3 h1.1
  push_cast at *
  grind

/-- Meze se dosahuje: jediné nezletilé dítě bez manžela má nárok na 3/4, zletilé na 1/4. Dovršením 18 let klesne nárok na
třetinu ze dne na den. -/
theorem osmnacte_narozeniny :
    Rodina.povinneDily { deti := [clovek 1 .dedi true] } = [(1, 3/4)] ∧
    Rodina.povinneDily { deti := [clovek 1 .dedi false] } = [(1, 1/4)] ∧
    Rodina.povinneDily { manzel := some 0, deti := [clovek 1 .dedi true, clovek 2 .dedi true] } = [(1, 1/4), (2, 1/4)] := by
  decide +kernel

mutual
theorem kmen_do_PD : ∀ o : Osoba, o.kmen = true → o.kmenPD = true
  | .mk k s n ds, h => by
    cases s <;> simp_all [Osoba.kmen, Osoba.kmenPD, Stav.nastupujiDeti]
    all_goals exact nekdo_do_PD ds h
theorem nekdo_do_PD : ∀ os : List Osoba, nekdo os = true → nekdoPD os = true
  | [], h => by simp [nekdo] at h
  | o :: os, h => by
    simp only [nekdo, nekdoPD, Bool.or_eq_true] at *
    rcases h with h | h
    · exact Or.inl (kmen_do_PD o h)
    · exact Or.inr (nekdo_do_PD os h)
end

/-- Pro povinný díl se kmenů počítá vždy aspoň tolik jako pro dědění ze zákona; vydědění jednoho dítěte tedy povinný díl
druhého nezvýší. -/
theorem vydedeni_nezvysi_povinny_dil (os : List Osoba) : pocetKmenu os ≤ pocetPD os :=
  List.countP_mono_left fun o _ h => kmen_do_PD o h

/-- Dvě zletilé děti, jedno nedědí. Je-li vyděděné, má druhé povinný díl 1/8; jestliže odmítlo, 1/4. Přitom ze
zákona by druhé dítě v obou případech dědilo vše. -/
theorem vydeden_a_odmitl_se_lisi :
    Rodina.povinneDily { deti := [clovek 1 .dedi, clovek 2 .vydeden] } = [(1, 1/8)] ∧
    Rodina.povinneDily { deti := [clovek 1 .dedi, clovek 2 .odmitl] } = [(1, 1/4)] ∧
    Rodina.dedicove { deti := [clovek 1 .dedi, clovek 2 .vydeden] } = [(1, 1)] ∧
    Rodina.dedicove { deti := [clovek 1 .dedi, clovek 2 .odmitl] } = [(1, 1)] := by decide +kernel

/-! ## 5. Nájem obnovený mlčky (§ 2230, 2285) -/

/-- Na jak dlouho se nájem věci obnoví, užívá-li ji nájemce dál a pronajímatel mlčí. Délky v měsících; `none` = zákon
případ neupravuje.

Zdroj: 89/2012 § 2230 odst. 1
Text: „Byla-li původně nájemní doba delší než jeden rok, platí, že nyní byla uzavřena na jeden rok; byla-li kratší než jeden rok,
platí, že nyní byla uzavřena na tuto dobu.“ -/
def obnoveniNajmu (puvodne : Nat) : Option Nat :=
  if 12 < puvodne then some 12 else if puvodne < 12 then some puvodne else none

/-- Totéž u nájmu bytu.

Zdroj: 89/2012 § 2285
Text: „platí, že je nájem znovu ujednán na tutéž dobu, na jakou byl ujednán dříve, nejvýše ale na dobu dvou let“ -/
def obnoveniNajmuBytu (puvodne : Nat) : Nat := min puvodne 24

/-- Jediná délka, na kterou § 2230 odst. 1 nemyslí, je právě jeden rok. -/
theorem najem_presne_na_rok (n : Nat) : obnoveniNajmu n = none ↔ n = 12 := by
  unfold obnoveniNajmu; split <;> (try split) <;> simp <;> omega

/-- Kdyby se u jednoho roku použila kterákoli ze sousedních větví, vyšlo by totéž: jeden rok. Mezera je proto neškodná. -/
theorem najem_mezera_neskodna (n m : Nat) (h : obnoveniNajmu n = some m) : m = min n 12 ∧ min 12 12 = 12 := by
  unfold obnoveniNajmu at h
  split at h
  · cases h; omega
  · split at h
    · cases h; omega
    · contradiction

/-- Byt se obnoví nejméně na tak dlouho jako jiná věc a u dob nad jeden rok na déle. -/
theorem byt_a_jina_vec (n m : Nat) (h : obnoveniNajmu n = some m) :
    m ≤ obnoveniNajmuBytu n ∧ (12 < n → m < obnoveniNajmuBytu n) := by
  have := (najem_mezera_neskodna n m h).1
  unfold obnoveniNajmuBytu; omega

/-! ## 6. Odstoupení spotřebitele od smlouvy (§ 1829) -/

/-- Konec lhůty pro odstoupení. `den` = uzavření smlouvy nebo převzetí zboží, `pouceni` = den, kdy spotřebitel obdržel poučení
(`none` = nikdy). Poučení po uplynutí roku od `den` zákon neupravuje; lhůta pak zůstává, jak byla. Posun podle § 607 se
použije až na výsledek.

Zdroj: 89/2012 § 1829 odst. 1
Text: „končí lhůta uplynutím čtrnácti dnů ode dne uzavření smlouvy“

Zdroj: 89/2012 § 1829 odst. 4
Text: „může od smlouvy odstoupit do jednoho roku ode dne uplynutí lhůty podle odstavce 1, 2 nebo 3. V případě, že podnikatel
poučil spotřebitele o právu odstoupit od smlouvy do jednoho roku ode dne uvedeného v odstavci 1, 2 nebo 3, skončí lhůta pro
odstoupení uplynutím čtrnácti dnů ode dne, kdy spotřebitel obdržel poučení.“ -/
def konecOdstoupeni (den : Datum) (pouceni : Option Datum) : Datum :=
  let bezPouceni := (den.plusDnu 14).plusLet 1
  match pouceni with
  | none => bezPouceni
  | some p =>
    if p.poradi ≤ den.poradi then den.plusDnu 14
    else if p.poradi ≤ (den.plusLet 1).poradi then p.plusDnu 14
    else bezPouceni

/-- Bez poučení trvá lhůta 379 až 380 dnů, s včasným poučením 14 dnů. -/
theorem odstoupeni_meze {den : Datum} (h : den.Platne) :
    den.poradi + 379 ≤ (konecOdstoupeni den none).poradi ∧ (konecOdstoupeni den none).poradi ≤ den.poradi + 380 ∧
    (konecOdstoupeni den (some den)).poradi = den.poradi + 14 := by
  have p := Datum.plusDnu_platne h 14
  have := Datum.plusLet_jeden p.1
  simp only [konecOdstoupeni, Nat.le_refl, ite_true]
  omega

/-- Dodatečné poučení může lhůtu prodloužit proti úplnému mlčení nejvýše o jeden den. -/
theorem pozdni_pouceni_nejvys_o_den {den p : Datum} (h : den.Platne) (hp : p.Platne) :
    (konecOdstoupeni den (some p)).poradi ≤ (konecOdstoupeni den none).poradi + 1 := by
  have a := Datum.plusDnu_platne h 14
  have := Datum.plusLet_jeden a.1
  have := Datum.plusLet_jeden h
  have := (Datum.plusDnu_platne hp 14).2
  simp only [konecOdstoupeni]
  split
  · omega
  · split <;> omega

/-- Ten den se skutečně může přidat, a to kvůli přestupnému roku: převzetí 20. 2. 2028 bez poučení dá konec 5. 3. 2029, poučení
v poslední možný den 20. 2. 2029 konec 6. 3. 2029. Poučení o den později už nemá vlastní pravidlo. -/
theorem pozdni_pouceni_priklad :
    konecOdstoupeni ⟨2028, 2, 20⟩ none = ⟨2029, 3, 5⟩ ∧
    konecOdstoupeni ⟨2028, 2, 20⟩ (some ⟨2029, 2, 20⟩) = ⟨2029, 3, 6⟩ ∧
    konecOdstoupeni ⟨2028, 2, 20⟩ (some ⟨2029, 2, 21⟩) = ⟨2029, 3, 5⟩ := by decide

end CzLaw.Rules.ObcanskyZakonik
