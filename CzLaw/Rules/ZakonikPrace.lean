import CzLaw.Rules.Kalendar

/-!
# Zákoník práce (zákon č. 262/2006 Sb.) jako spustitelná pravidla

Stav ke dni, z něhož je korpus (viz `results/build.json`); včetně změn výpovědní a zkušební
doby z roku 2025. Modelují se jen pravidla, která něco počítají. Co se zjednodušilo, říká `results/rules/zakonik-prace.json`
(`assumptions_cs`) a komentáře u definic. Věta o modelu není právní rada.

Značky `Zdroj:` a `Text:` kontroluje `tools/check_rule_quotes.py`.
-/

namespace CzLaw.Rules.ZakonikPrace

open CzLaw.Rules

/-! ## 1. Výpověď a výpovědní doba (§ 50 až 54) -/

/-- Důvody výpovědi dané zaměstnavatelem. Písmeno g) má dvě části: důvod, pro který by šlo pracovní poměr
zrušit okamžitě, a jiné porušení povinnosti.

Zdroj: 262/2006 § 52
Text: „Zaměstnavatel může dát zaměstnanci výpověď jen z těchto důvodů:“

Zdroj: 262/2006 § 52 písm. g)
Text: „jsou-li u zaměstnance dány důvody, pro které by s ním zaměstnavatel mohl okamžitě zrušit pracovní poměr, nebo
pro závažné porušení povinnosti vyplývající z právních předpisů vztahujících se k zaměstnancem vykonávané práci“ -/
inductive Duvod where
  | pismA | pismB | pismC | pismD | pismE | pismF
  | pismG (okamzite : Bool)
  | pismH
  deriving DecidableEq, Repr

/-- Kdo dává výpověď a proč.

Zdroj: 262/2006 § 50 odst. 3
Text: „Zaměstnanec může dát zaměstnavateli výpověď z jakéhokoli důvodu nebo bez uvedení důvodu.“ -/
inductive Vypoved where
  | zamestnavatele (d : Duvod)
  | zamestnance
  deriving DecidableEq, Repr

/-- Nejkratší výpovědní doba v měsících. Výpověď při přechodu práv (§ 51a) má vlastní pravidlo níže.

Zdroj: 262/2006 § 51 odst. 2
Text: „Výpovědní doba činí nejméně 2 měsíce, s výjimkou výpovědi dané“

Zdroj: 262/2006 § 51 odst. 2 písm. a)
Text: „zaměstnanci z důvodu uvedeného v § 52 písm. f) až h), kde činí výpovědní doba nejméně 1 měsíc“ -/
def vypovedniDoba : Vypoved → Nat
  | .zamestnavatele .pismF => 1
  | .zamestnavatele (.pismG _) => 1
  | .zamestnavatele .pismH => 1
  | .zamestnavatele _ => 2
  | .zamestnance => 2

/-- Dohoda o délce výpovědní doby (v měsících) smí zákonnou dobu jen prodloužit.

Zdroj: 262/2006 § 51 odst. 3
Text: „Písemnou dohodou mezi zaměstnavatelem a zaměstnancem lze prodloužit výpovědní dobu nebo změnit její běh.“ -/
def dohodaODelceOk (v : Vypoved) (mesicu : Nat) : Bool := vypovedniDoba v ≤ mesicu

/-- Poslední den výpovědní doby v délce `n` měsíců.

Zdroj: 262/2006 § 51 odst. 1
Text: „Výpovědní doba začíná dnem, v němž byla výpověď doručena druhé smluvní straně, a končí dnem, který se s tímto dnem
číslem shoduje; není-li takový den v posledním měsíci, připadne konec výpovědní doby na poslední den měsíce.“ -/
def konecVypovedniDoby (dorucena : Datum) (n : Nat) : Datum := dorucena.plusMesicu n

/-- Pomocná definice: kolik kalendářních dnů výpovědní doba trvá, včetně dne doručení i posledního dne. -/
def dnuVypovedniDoby (dorucena : Datum) (n : Nat) : Nat :=
  (konecVypovedniDoby dorucena n).poradi + 1 - dorucena.poradi

/-- Poslední den patnáctidenní výpovědní doby; den doručení je prvním z patnácti dnů.

Zdroj: 262/2006 § 51a odst. 2 písm. b)
Text: „pracovní poměr skončí uplynutím výpovědní doby, která činí 15 dnů a začíná dnem, v němž byla výpověď doručena
zaměstnavateli“

Zdroj: 262/2006 § 77 odst. 5 písm. b)
Text: „výpovědí danou z jakéhokoli důvodu nebo bez uvedení důvodu s patnáctidenní výpovědní dobou, která začíná dnem, v
němž byla výpověď doručena druhé smluvní straně“ -/
def konecPatnactidenni (dorucena : Datum) : Datum := dorucena.plusDnu 14

/-- Zákonná výpovědní doba je vždy 1 nebo 2 měsíce; kratší je právě u písmen f), g) a h). -/
theorem vypovedni_doba_1_nebo_2 (v : Vypoved) :
    (vypovedniDoba v = 1 ∨ vypovedniDoba v = 2) ∧
    (vypovedniDoba v = 1 ↔ v = .zamestnavatele .pismF ∨ (∃ o, v = .zamestnavatele (.pismG o)) ∨ v = .zamestnavatele .pismH) := by
  rcases v with d | _
  · cases d <;> simp [vypovedniDoba]
  · simp [vypovedniDoba]

/-- Dvouměsíční výpovědní doba trvá podle data doručení 60 až 63 dnů, jednoměsíční 29 až 32 dnů. -/
theorem vypovedni_doba_ve_dnech {d : Datum} (h : d.Platne) :
    (60 ≤ dnuVypovedniDoby d 2 ∧ dnuVypovedniDoby d 2 ≤ 63) ∧
    (29 ≤ dnuVypovedniDoby d 1 ∧ dnuVypovedniDoby d 1 ≤ 32) := by
  have := Datum.plusMesicu_dva h
  have := Datum.plusMesicu_jeden h
  unfold dnuVypovedniDoby konecVypovedniDoby
  omega

/-- Všechny čtyři krajní hodnoty skutečně nastávají. -/
theorem vypovedni_doba_krajni_hodnoty :
    dnuVypovedniDoby ⟨2026, 12, 31⟩ 2 = 60 ∧ dnuVypovedniDoby ⟨2026, 7, 1⟩ 2 = 63 ∧
    dnuVypovedniDoby ⟨2027, 1, 31⟩ 1 = 29 ∧ dnuVypovedniDoby ⟨2027, 1, 1⟩ 1 = 32 := by decide

/-- Sjednat lze libovolně dlouhou výpovědní dobu, § 51 horní mez nemá; pod dva měsíce výpověď zaměstnance zkrátit nelze. -/
theorem sjednana_doba_bez_horni_meze (v : Vypoved) (n : Nat) :
    dohodaODelceOk v (2 + n) = true ∧ (n = 0 ∨ dohodaODelceOk .zamestnance (2 - n) = false) := by
  have := (vypovedni_doba_1_nebo_2 v).1
  constructor
  · simp only [dohodaODelceOk, decide_eq_true_eq]; omega
  · rcases Nat.eq_zero_or_pos n with h0 | h0
    · exact Or.inl h0
    · exact Or.inr (decide_eq_false (by show ¬ 2 ≤ 2 - n; omega))

/-- Později doručená výpověď nikdy neskončí dříve. -/
theorem pozdejsi_doruceni_neskonci_drive {a b : Datum} (ha : a.Platne) (hb : b.Platne) (n : Nat)
    (hab : a.poradi ≤ b.poradi) :
    (konecVypovedniDoby a n).poradi ≤ (konecVypovedniDoby b n).poradi := Datum.plusMesicu_mono ha hb n hab

/-- Výpovědi doručené 28., 29., 30. i 31. prosince 2026 skončí týž den, 28. února 2027. -/
theorem ctyri_doruceni_jeden_konec :
    konecVypovedniDoby ⟨2026, 12, 28⟩ 2 = ⟨2027, 2, 28⟩ ∧ konecVypovedniDoby ⟨2026, 12, 29⟩ 2 = ⟨2027, 2, 28⟩ ∧
    konecVypovedniDoby ⟨2026, 12, 30⟩ 2 = ⟨2027, 2, 28⟩ ∧ konecVypovedniDoby ⟨2026, 12, 31⟩ 2 = ⟨2027, 2, 28⟩ := by
  decide

/-- Patnáctidenní doba má i s dnem doručení přesně 15 dnů. Doba podle měsíců má o den víc než
odpovídající počet kalendářních měsíců: od 1. července do 1. září je to červenec, srpen a ještě jeden den. -/
theorem den_navic {d : Datum} (h : d.Platne) :
    (konecPatnactidenni d).poradi + 1 - d.poradi = 15 ∧
    dnuVypovedniDoby ⟨2026, 7, 1⟩ 2 = 31 + 31 + 1 := by
  have := (Datum.plusDnu_platne h 14).2
  refine ⟨?_, by decide⟩
  simp only [konecPatnactidenni]; omega

/-! ### Ochranná doba (§ 53, 54) -/

/-- Číslo posledního dne pracovního poměru, trvá-li ochranná doba ode dne `zac` do dne `kon` a výpověď byla dána před ní.

Zdroj: 262/2006 § 53 odst. 2
Text: „Byla-li dána zaměstnanci výpověď před počátkem ochranné doby tak, že by výpovědní doba měla uplynout v ochranné
době, ochranná doba se do výpovědní doby nezapočítává; pracovní poměr skončí teprve uplynutím zbývající části výpovědní
doby po skončení ochranné doby, ledaže zaměstnanec sdělí zaměstnavateli, že na prodloužení pracovního poměru netrvá.“ -/
def konecSOchrannouDobou (konecVD zac kon : Nat) (netrva : Bool) : Nat :=
  if zac ≤ konecVD ∧ konecVD ≤ kon ∧ netrva = false then kon + (konecVD + 1 - zac) else konecVD

/-- Ochranná doba, která skončí den před koncem výpovědní doby, nic neprodlouží. Trvá-li o jediný den déle,
posune konec o celou svou délku. -/
theorem ochranna_doba_skok (konecVD zac : Nat) (h : zac < konecVD) :
    konecSOchrannouDobou konecVD zac (konecVD - 1) false = konecVD ∧
    konecSOchrannouDobou konecVD zac konecVD false = konecVD + (konecVD + 1 - zac) := by
  unfold konecSOchrannouDobou
  constructor
  · rw [ite_eq_right (by omega)]
  · rw [ite_eq_left ⟨by omega, by omega, rfl⟩]

/-- Příklad: padesátidenní nemoc uvnitř výpovědní doby nezmění nic; o den delší ji prodlouží o 51 dnů. -/
theorem ochranna_doba_priklad :
    konecSOchrannouDobou 100 50 99 false = 100 ∧ konecSOchrannouDobou 100 50 100 false = 151 := by decide

/-- Situace, ve které je zaměstnanec chráněn před výpovědí. Rodičovská dovolená je rozdělena podle toho, zda
spadá do doby, po kterou je žena oprávněna čerpat mateřskou dovolenou.

Zdroj: 262/2006 § 53 odst. 1
Text: „Zakazuje se dát zaměstnanci výpověď v ochranné době, to je“

Zdroj: 262/2006 § 53 odst. 1 písm. d)
Text: „v době, kdy je zaměstnankyně těhotná nebo kdy zaměstnankyně čerpá mateřskou dovolenou nebo kdy zaměstnanec čerpá
otcovskou dovolenou anebo kdy zaměstnankyně nebo zaměstnanec čerpají rodičovskou dovolenou“ -/
inductive Ochrana where
  | neschopnost | vojna | funkce | tehotenstvi | materska | otcovska | rodicovskaRana | rodicovskaPozdni
  | nocniPrace | pece
  deriving DecidableEq, Repr

/-- § 54 písm. a): dopadá výjimka ze zákazu? `vMiste` = zaměstnavatel se přemísťuje v mezích sjednaného místa výkonu práce.

Zdroj: 262/2006 § 54 písm. a)
Text: „pro organizační změny uvedené v § 52 písm. a) a b); to neplatí v případě organizačních změn uvedených v § 52 písm.
b), jestliže se zaměstnavatel přemísťuje v mezích místa (míst) výkonu práce, ve kterých má být práce podle pracovní
smlouvy vykonávána“ -/
def vyjimkaA (d : Duvod) (vMiste : Bool) : Bool := d = .pismA || (d = .pismB && !vMiste)

/-- Pomocná definice: těhotenství, mateřská, otcovská a raná část rodičovské dovolené. -/
def Ochrana.rodic : Ochrana → Bool
  | .tehotenstvi | .materska | .otcovska | .rodicovskaRana => true
  | _ => false

/-- § 54 písm. b).

Zdroj: 262/2006 § 54 písm. b)
Text: „pro organizační změny uvedené v § 52 písm. b); to neplatí v případě těhotné zaměstnankyně, zaměstnankyně, která
čerpá mateřskou dovolenou, zaměstnance, který čerpá otcovskou dovolenou, nebo zaměstnance v době, kdy čerpá rodičovskou
dovolenou do doby, po kterou je žena oprávněna čerpat mateřskou dovolenou“ -/
def vyjimkaB (d : Duvod) (o : Ochrana) : Bool := d = .pismB && !o.rodic

/-- § 54 písm. c).

Zdroj: 262/2006 § 54 písm. c)
Text: „z důvodu, pro který může zaměstnavatel okamžitě zrušit pracovní poměr, pokud nejde o zaměstnankyni na mateřské
dovolené, o zaměstnance na otcovské dovolené nebo o zaměstnance v době čerpání rodičovské dovolené do doby, po kterou je
žena oprávněna čerpat mateřskou dovolenou“ -/
def vyjimkaC (d : Duvod) (o : Ochrana) : Bool :=
  d = .pismG true && !(o = .materska || o = .otcovska || o = .rodicovskaRana)

/-- § 54 písm. d).

Zdroj: 262/2006 § 54 písm. d)
Text: „pro jiné porušení povinnosti vyplývající z právních předpisů vztahujících se k vykonávané práci [§ 52 písm. g)] nebo
porušení jiné povinnosti zaměstnance stanovené v § 301a zvlášť hrubým způsobem [§ 52 písm. h)]; to neplatí, jde-li o
těhotnou zaměstnankyni, zaměstnankyni čerpající mateřskou dovolenou, zaměstnance čerpajícího otcovskou dovolenou, nebo o
zaměstnance anebo zaměstnankyni, kteří čerpají rodičovskou dovolenou“ -/
def vyjimkaD (d : Duvod) (o : Ochrana) : Bool :=
  (d = .pismG false || d = .pismH) && !(o.rodic || o = .rodicovskaPozdni)

/-- Zákaz výpovědi v ochranné době při doslovném čtení: stačí, že dopadá kterékoli z písmen § 54.

Zdroj: 262/2006 § 54
Text: „Zákaz výpovědi podle § 53 se nevztahuje na výpověď danou zaměstnanci“ -/
def vypovedZakazana (d : Duvod) (o : Ochrana) (vMiste : Bool) : Bool :=
  !(vyjimkaA d vMiste || vyjimkaB d o || vyjimkaC d o || vyjimkaD d o)

/-- Obě pravidla o přemístění zaměstnavatele, § 54 písm. a) a b), si odporují ve dvou ze čtyř případů: při
přemístění mimo sjednané místo u těhotných a rodičů (podle a) výpověď možná, podle b) ne) a při přemístění v mezích
sjednaného místa u ostatních chráněných (podle a) ne, podle b) ano). -/
theorem premisteni_rozpor_a_b (o : Ochrana) (vMiste : Bool) :
    vyjimkaA .pismB vMiste ≠ vyjimkaB .pismB o ↔ o.rodic = !vMiste := by
  cases o <;> cases vMiste <;> decide

/-- Při doslovném čtení chrání zákaz při přemístění jen těhotné a rodiče, a to jen při přemístění v mezích
sjednaného místa: výhrada v písmenu b) nepomůže těhotné při přemístění jinam a výhrada v písmenu a) nemocnému vůbec. -/
theorem premisteni_doslovne (o : Ochrana) (vMiste : Bool) :
    vypovedZakazana .pismB o vMiste = (o.rodic && vMiste) := by
  cases o <;> cases vMiste <;> decide

/-- Zrušení zaměstnavatele (§ 52 písm. a) prolomí ochranu všech, včetně těhotných. -/
theorem zruseni_zamestnavatele_prolomi_vse (o : Ochrana) (m : Bool) : vypovedZakazana .pismA o m = false := by
  cases o <;> cases m <;> decide

/-- Zdravotní důvody a nesplňování předpokladů (§ 52 písm. c) až f) neprolomí ochranu nikdy. -/
theorem duvody_c_az_f_neprolomi (d : Duvod) (hd : d = .pismC ∨ d = .pismD ∨ d = .pismE ∨ d = .pismF) (o : Ochrana) (m : Bool) :
    vypovedZakazana d o m = true := by
  rcases hd with h | h | h | h <;> subst h <;> cases o <;> cases m <;> decide

/-- Koho nesmí zaměstnavatel propustit okamžitě.

Zdroj: 262/2006 § 55 odst. 2
Text: „Zaměstnavatel nesmí okamžitě zrušit pracovní poměr s těhotnou zaměstnankyní, zaměstnankyní na mateřské dovolené,
zaměstnancem na otcovské dovolené, zaměstnancem nebo zaměstnankyní, kteří čerpají rodičovskou dovolenou.“ -/
def okamziteZruseniZakazano (o : Ochrana) : Bool := o.rodic || o = .rodicovskaPozdni

/-- Pro nejtěžší porušení nelze těhotné zaměstnankyni zrušit pracovní poměr okamžitě, ale výpověď z téhož důvodu dát lze;
totéž platí v pozdější části rodičovské dovolené. Pro mírnější porušení naopak nelze dát ani výpověď. -/
theorem tehotna_okamzite_ne_vypovedi_ano (o : Ochrana) (m : Bool) :
    (okamziteZruseniZakazano o = true ∧ vypovedZakazana (.pismG true) o m = false) ↔
    (o = .tehotenstvi ∨ o = .rodicovskaPozdni) := by
  cases o <;> cases m <;> decide

/-! ## 2. Odstupné (§ 67, 68, 271ca) -/

/-- Pracovní poměr trval alespoň `n` let. `konec` je poslední den pracovního poměru, `zapocteno` počet dnů předchozího
pracovního poměru, který se připočítá podle § 67 odst. 2.

Zdroj: 262/2006 § 67 odst. 2
Text: „Za dobu trvání pracovního poměru se pro účely odstavce 1 považuje i doba trvání předchozího pracovního poměru u
téhož zaměstnavatele, pokud doba od jeho skončení do vzniku následujícího pracovního poměru nepřesáhla dobu 6 měsíců.“ -/
def trvalLet (n : Nat) (vznik konec : Datum) (zapocteno : Nat) : Bool :=
  (vznik.plusLet n).poradi ≤ konec.poradi + 1 + zapocteno

/-- Násobek podle § 67 odst. 1 písm. a) až c).

Zdroj: 262/2006 § 67 odst. 1 písm. a)
Text: „jednonásobku jeho průměrného výdělku, jestliže jeho pracovní poměr u zaměstnavatele trval méně než 1 rok“

Zdroj: 262/2006 § 67 odst. 1 písm. b)
Text: „dvojnásobku jeho průměrného výdělku, jestliže jeho pracovní poměr u zaměstnavatele trval alespoň 1 rok a méně než 2 roky“

Zdroj: 262/2006 § 67 odst. 1 písm. c)
Text: „trojnásobku jeho průměrného výdělku, jestliže jeho pracovní poměr u zaměstnavatele trval alespoň 2 roky“ -/
def nasobekPodleDoby (vznik konec : Datum) (zapocteno : Nat) : Nat :=
  if trvalLet 2 vznik konec zapocteno then 3 else if trvalLet 1 vznik konec zapocteno then 2 else 1

/-- Nejnižší odstupné v násobcích průměrného měsíčního výdělku. `konto` = rozvázání v době postupu podle § 86 odst. 4.
Písmeno d) čteme tak, že se k trojnásobku přičte ta z částek a) až c), která odpovídá délce pracovního poměru.

Zdroj: 262/2006 § 67 odst. 1
Text: „Zaměstnanci, u něhož dochází k rozvázání pracovního poměru výpovědí danou zaměstnavatelem z důvodů uvedených v § 52
písm. a) až c) nebo dohodou z týchž důvodů, přísluší od zaměstnavatele při skončení pracovního poměru odstupné ve výši
nejméně“

Zdroj: 262/2006 § 67 odst. 1 písm. d)
Text: „součtu trojnásobku jeho průměrného výdělku a částek uvedených v písmenech a) až c), jestliže dochází k rozvázání
pracovního poměru v době, kdy se na zaměstnance vztahuje v kontu pracovní doby postup podle § 86 odst. 4“

Zdroj: 262/2006 § 67 odst. 3
Text: „Zaměstnanci, u něhož dochází k rozvázání pracovního poměru výpovědí danou zaměstnavatelem z důvodu uvedeného v § 52
písm. e) nebo dohodou z téhož důvodu, přísluší od zaměstnavatele při skončení pracovního poměru odstupné ve výši nejméně
dvanáctinásobku průměrného výdělku.“ -/
def odstupne (duvod : Duvod) (konto : Bool) (vznik konec : Datum) (zapocteno : Nat) : Nat :=
  match duvod with
  | .pismA | .pismB | .pismC => (if konto then 3 else 0) + nasobekPodleDoby vznik konec zapocteno
  | .pismE => 12
  | _ => 0

/-- Jednorázová náhrada při zdravotním důvodu; `pracovni` = pracovní úraz, nemoc z povolání nebo ohrožení jí.

Zdroj: 262/2006 § 271ca odst. 1
Text: „dlouhodobě způsobilost konat dále dosavadní práci pro pracovní úraz, onemocnění nemocí z povolání nebo pro ohrožení
touto nemocí, přísluší při skončení pracovního poměru jednorázová náhrada ve výši dvanáctinásobku průměrného měsíčního
výdělku“ -/
def jednorazovaNahrada (duvod : Duvod) (pracovni : Bool) : Nat := if duvod = .pismD ∧ pracovni then 12 else 0

theorem nasobek_mezi_1_a_3 (v k : Datum) (z : Nat) : 1 ≤ nasobekPodleDoby v k z ∧ nasobekPodleDoby v k z ≤ 3 := by
  unfold nasobekPodleDoby; split <;> (try split) <;> omega

/-- Delší pracovní poměr nikdy nedá nižší odstupné; ani započtení předchozího poměru je nesníží. -/
theorem odstupne_monotonni (d : Duvod) (konto : Bool) (vznik k₁ k₂ : Datum) (z₁ z₂ : Nat)
    (h : k₁.poradi + z₁ ≤ k₂.poradi + z₂) :
    odstupne d konto vznik k₁ z₁ ≤ odstupne d konto vznik k₂ z₂ := by
  have key : nasobekPodleDoby vznik k₁ z₁ ≤ nasobekPodleDoby vznik k₂ z₂ := by
    have m : ∀ n, trvalLet n vznik k₁ z₁ = true → trvalLet n vznik k₂ z₂ = true := by
      intro n; simp only [trvalLet, decide_eq_true_eq]; omega
    have m1 := m 1; have m2 := m 2
    have hi := nasobek_mezi_1_a_3 vznik k₂ z₂
    unfold nasobekPodleDoby at *
    cases h2 : trvalLet 2 vznik k₁ z₁ <;> cases h1 : trvalLet 1 vznik k₁ z₁ <;> simp_all
    split <;> omega
  cases d <;> simp only [odstupne] <;> omega

/-- Možné výše odstupného: 0, 1, 2, 3, v kontu pracovní doby 4, 5, 6, a 12. Nic mezi 6 a 12. -/
theorem odstupne_mozne_vyse (d : Duvod) (konto : Bool) (v k : Datum) (z : Nat) :
    odstupne d konto v k z ≤ 6 ∨ odstupne d konto v k z = 12 := by
  have := nasobek_mezi_1_a_3 v k z
  cases d <;> cases konto <;> simp only [odstupne] <;> simp <;> omega

/-- Jediné skoky: v den, kdy se naplní první rok, stoupne odstupné z 1 na 2, v den naplnění druhého roku z 2 na 3. -/
theorem odstupne_skoky {vznik den_pred posledni : Datum} (h : vznik.Platne)
    (h1 : den_pred.poradi + 1 = posledni.poradi) :
    (posledni.poradi + 1 = (vznik.plusLet 1).poradi →
      nasobekPodleDoby vznik den_pred 0 = 1 ∧ nasobekPodleDoby vznik posledni 0 = 2) ∧
    (posledni.poradi + 1 = (vznik.plusLet 2).poradi →
      nasobekPodleDoby vznik den_pred 0 = 2 ∧ nasobekPodleDoby vznik posledni 0 = 3) := by
  have p := Datum.poradi_rada h
  have e1 : (vznik.plusLet 1).poradi = _ := Datum.plusMesicu_poradi h 12
  have e2 : (vznik.plusLet 2).poradi = _ := Datum.plusMesicu_poradi h 24
  have a := Datum.delkaMesice_meze (vznik.rada + 12)
  have b := Datum.delkaMesice_meze (vznik.rada + 13)
  have m := Datum.zacatekMesice_mono (s := vznik.rada + 14) (t := vznik.rada + 24) (by omega) (by omega)
  have s1 := Datum.zacatekMesice_succ (t := vznik.rada + 12) (by omega)
  have s2 := Datum.zacatekMesice_succ (t := vznik.rada + 13) (by omega)
  simp only [Nat.add_assoc, Nat.reduceAdd] at s1 s2
  unfold nasobekPodleDoby trvalLet
  constructor <;> intro h2 <;> constructor <;>
    repeat (first | rw [ite_eq_left (by simp only [decide_eq_true_eq]; omega)] | rw [ite_eq_right (by simp only [decide_eq_true_eq]; omega)])

/-- O výši odstupného rozhoduje i den doručení: nástup 1. 1. 2026, výpověď doručená 30. 10. 2026 dá jednonásobek,
doručená o den později dvojnásobek, protože s výpovědní dobou se naplní celý rok. -/
theorem odstupne_den_doruceni :
    odstupne .pismC false ⟨2026, 1, 1⟩ (konecVypovedniDoby ⟨2026, 10, 30⟩ 2) 0 = 1 ∧
    odstupne .pismC false ⟨2026, 1, 1⟩ (konecVypovedniDoby ⟨2026, 10, 31⟩ 2) 0 = 2 := by decide

/-- § 67 odst. 1 písm. d) doslova: „částek uvedených v písmenech a) až c)“ všech najednou by bylo 1 + 2 + 3. Od čtení,
které používáme, se to liší vždy, nejvíc u poměrů kratších než rok (9 proti 4).

Zdroj: 262/2006 § 67 odst. 1 písm. d)
Text: „součtu trojnásobku jeho průměrného výdělku a částek uvedených v písmenech a) až c)“ -/
def odstupneKontoDoslova : Nat := 3 + (1 + 2 + 3)

theorem konto_dve_cteni (v k : Datum) (z : Nat) :
    odstupne .pismC true v k z + 3 ≤ odstupneKontoDoslova ∧ odstupne .pismC true v k z ≤ 6 := by
  have := nasobek_mezi_1_a_3 v k z
  simp only [odstupne, odstupneKontoDoslova, ite_true]; omega

/-- Ztráta zdravotní způsobilosti: z pracovních příčin dvanáctinásobek (náhrada, ne odstupné), z jiných nic. -/
theorem zdravotni_duvod_vse_nebo_nic (konto : Bool) (v k : Datum) (z : Nat) :
    odstupne .pismD konto v k z + jednorazovaNahrada .pismD true = 12 ∧
    odstupne .pismD konto v k z + jednorazovaNahrada .pismD false = 0 := by
  cases konto <;> simp [odstupne, jednorazovaNahrada]

/-- Vrácení odstupného: z `celkem` dnů doby odpovídající `k` násobkům zbývá od nového nástupu (včetně) `zbyva` dnů;
vrací se poměr `zbyva / celkem`.

Zdroj: 262/2006 § 68 odst. 1
Text: „Bude-li zaměstnanec po skončení pracovního poměru konat práci u dosavadního zaměstnavatele v pracovním poměru nebo na
základě dohody o pracovní činnosti před uplynutím doby určené podle počtu násobků průměrných výdělků, z nichž byla
odvozena výše odstupného, je povinen tomuto zaměstnavateli vrátit odstupné nebo jeho poměrnou část.“

Zdroj: 262/2006 § 68 odst. 2
Text: „Poměrná část odstupného se stanoví podle počtu kalendářních dnů od nového nástupu do zaměstnání do uplynutí doby podle
odstavce 1.“ -/
def vraceniOdstupneho (konec : Datum) (k : Nat) (nastup : Datum) : Nat × Nat :=
  let limit := (konec.plusMesicu k).poradi
  (limit + 1 - nastup.poradi, limit - konec.poradi)

/-- Kdo se vrátí hned druhý den, vrací všechno; kdo se vrátí po uplynutí doby, nic; nikdo nevrací víc, než dostal. -/
theorem vraceni_meze (konec nastup : Datum) (k : Nat) (h : konec.poradi < nastup.poradi) :
    (vraceniOdstupneho konec k nastup).1 ≤ (vraceniOdstupneho konec k nastup).2 ∧
    (nastup.poradi = konec.poradi + 1 →
      (vraceniOdstupneho konec k nastup).1 = (vraceniOdstupneho konec k nastup).2) ∧
    ((konec.plusMesicu k).poradi < nastup.poradi → (vraceniOdstupneho konec k nastup).1 = 0) := by
  simp only [vraceniOdstupneho]; omega

/-- Příklad: trojnásobek při skončení 31. 12. 2026 a návratu 1. 3. 2027: vrací se 31 z 90 dílů. -/
theorem vraceni_priklad : vraceniOdstupneho ⟨2026, 12, 31⟩ 3 ⟨2027, 3, 1⟩ = (31, 90) := by decide

/-! ## 3. Hromadné propouštění (§ 62) -/

/-- Kolik výpovědí za 30 dnů už je hromadné propouštění; `none` = zaměstnavatel tak malý, že pravidlo neplatí. Deset
procent se zaokrouhluje nahoru, protože zákon žádá „nejméně“ tolik.

Zdroj: 262/2006 § 62 odst. 1 písm. a)
Text: „10 zaměstnancům u zaměstnavatele zaměstnávajícího od 20 do 100 zaměstnanců“

Zdroj: 262/2006 § 62 odst. 1 písm. b)
Text: „10 % zaměstnanců u zaměstnavatele zaměstnávajícího od 101 do 300 zaměstnanců“

Zdroj: 262/2006 § 62 odst. 1 písm. c)
Text: „30 zaměstnancům u zaměstnavatele zaměstnávajícího více než 300 zaměstnanců“ -/
def prahHromadneho (n : Nat) : Option Nat :=
  if n < 20 then none else if n ≤ 100 then some 10 else if n ≤ 300 then some ((n + 9) / 10) else some 30

/-- Práh s velikostí zaměstnavatele neklesá a na rozhraní pásem navazuje: 100 lidí 10, 101 lidí 11, 300 i 301 lidí 30. -/
theorem prah_neklesa {m n p q : Nat} (h : m ≤ n) (hm : prahHromadneho m = some p) (hn : prahHromadneho n = some q) :
    p ≤ q := by
  have key : ∀ n q, prahHromadneho n = some q →
      20 ≤ n ∧ ((n ≤ 100 ∧ q = 10) ∨ (100 < n ∧ n ≤ 300 ∧ q = (n + 9) / 10) ∨ (300 < n ∧ q = 30)) := by
    intro n q h
    unfold prahHromadneho at h
    by_cases h1 : n < 20 <;> by_cases h2 : n ≤ 100 <;> by_cases h3 : n ≤ 300 <;> simp [h1, h2, h3] at h <;> omega
  have := key m p hm
  have := key n q hn
  omega

/-- Zaměstnavatel s 19 zaměstnanci může propustit všechny a o hromadné propouštění nejde; s 20 stačí polovina. -/
theorem prah_priklady : prahHromadneho 19 = none ∧ prahHromadneho 20 = some 10 ∧ prahHromadneho 100 = some 10 ∧
    prahHromadneho 101 = some 11 ∧ prahHromadneho 300 = some 30 ∧ prahHromadneho 301 = some 30 := by decide

/-! ## 4. Zkušební doba (§ 35) -/

/-- Nejdelší sjednatelná zkušební doba v **polovinách měsíce**. `urcita` je sjednaná délka pracovního poměru na dobu
určitou v celých měsících; polovina `n` měsíců je tedy `n` polovin.

Zdroj: 262/2006 § 35 odst. 2 písm. a)
Text: „4 měsíce po sobě jdoucí ode dne vzniku pracovního poměru“

Zdroj: 262/2006 § 35 odst. 2 písm. b)
Text: „8 měsíců po sobě jdoucích ode dne vzniku pracovního poměru u vedoucího zaměstnance“

Zdroj: 262/2006 § 35 odst. 3
Text: „Zkušební doba nesmí být sjednána delší, než je polovina sjednané doby trvání pracovního poměru na dobu určitou.“ -/
def maxZkusebni (vedouci : Bool) (urcita : Option Nat) : Nat :=
  let zaklad := if vedouci then 16 else 8
  match urcita with
  | none => zaklad
  | some n => min zaklad n

/-- Polovina sjednané doby rozhoduje jen u poměrů kratších než 8 měsíců (u vedoucích kratších než 16 měsíců). -/
theorem polovina_rozhoduje (vedouci : Bool) (n : Nat) :
    maxZkusebni vedouci (some n) < maxZkusebni vedouci none ↔ n < (if vedouci then 16 else 8) := by
  cases vedouci <;> simp [maxZkusebni] <;> omega

/-- U sezónní práce na 5 měsíců nejvýše dva a půl měsíce, u roční smlouvy řadového zaměstnance 4 měsíce, u vedoucího 6. -/
theorem zkusebni_priklady : maxZkusebni false (some 5) = 5 ∧ maxZkusebni false (some 12) = 8 ∧
    maxZkusebni true (some 12) = 12 ∧ maxZkusebni true none = 16 := by decide

/-! ## 5. Řetězení pracovních poměrů na dobu určitou (§ 39) -/

/-- Pomocná definice: pracovní poměr na dobu určitou od měsíce `od` (včetně) do měsíce `do_` (už ne). -/
structure Pomer where
  od : Nat
  do_ : Nat
  deriving DecidableEq, Repr

/-- Zbytek řetězce. `prvni` je vznik prvního počítaného poměru, `posl` konec posledního, `pocet` kolik jich zatím je.
`nahrada` = náhrada za zaměstnance na mateřské, otcovské či rodičovské dovolené: počet opakování se neomezuje. Mezera
aspoň 36 měsíců od **bezprostředně** předchozího poměru začne počítat znovu.

Zdroj: 262/2006 § 39 odst. 2
Text: „Pracovní poměr na dobu určitou smí být sjednán nejdéle na 3 roky a mezi týmiž smluvními stranami může být opakován
nejvýše dvakrát; za opakování pracovního poměru na dobu určitou se považuje rovněž jeho prodloužení.“

Zdroj: 262/2006 § 39 odst. 2
Text: „může být pracovní poměr na dobu určitou sjednáván bez omezení počtu opakování podle věty první“

Zdroj: 262/2006 § 39 odst. 2
Text: „Celková doba trvání pracovních poměrů na dobu určitou podle vět první a druhé mezi týmiž smluvními stranami nesmí
přesáhnout 9 let ode dne vzniku prvního pracovního poměru na dobu určitou.“

Zdroj: 262/2006 § 39 odst. 2
Text: „Jestliže od skončení předchozího pracovního poměru na dobu určitou uplynula doba 3 let, k předchozímu pracovnímu
poměru na dobu určitou mezi týmiž smluvními stranami se nepřihlíží.“ -/
def pokracovaniOk (nahrada : Bool) (prvni posl pocet : Nat) : List Pomer → Bool
  | [] => true
  | p :: ps =>
    decide (posl ≤ p.od ∧ p.od < p.do_ ∧ p.do_ ≤ p.od + 36) &&
    if posl + 36 ≤ p.od then pokracovaniOk nahrada p.od p.do_ 1 ps
    else (nahrada || decide (pocet < 3)) && decide (p.do_ ≤ prvni + 108) &&
      pokracovaniOk nahrada prvni p.do_ (pocet + 1) ps

/-- Celý řetězec mezi týmiž stranami.

Zdroj: 262/2006 § 39 odst. 2
Text: „Pracovní poměr na dobu určitou smí být sjednán nejdéle na 3 roky“ -/
def retezecOk (nahrada : Bool) : List Pomer → Bool
  | [] => true
  | p :: ps => decide (p.od < p.do_ ∧ p.do_ ≤ p.od + 36) && pokracovaniOk nahrada p.od p.do_ 1 ps

/-- Pomocná definice: žádná mezera v řetězci nedosahuje tří let. -/
def bezTrileteMezery : List Pomer → Bool
  | p :: q :: ps => decide (q.od < p.do_ + 36) && bezTrileteMezery (q :: ps)
  | _ => true

/-- Pomocná definice: součet délek poměrů v měsících. -/
def odpracovano (ps : List Pomer) : Nat := (ps.map fun p => p.do_ - p.od).sum

theorem pokracovani_soucet (ps : List Pomer) : ∀ (p : Pomer) (prvni pocet : Nat),
    pokracovaniOk false prvni p.do_ pocet ps = true → bezTrileteMezery (p :: ps) = true → pocet ≤ 3 →
    pocet + ps.length ≤ 3 ∧ odpracovano ps ≤ 36 * ps.length := by
  induction ps with
  | nil => intro p prvni pocet _ _ h; exact ⟨by simpa using h, by simp [odpracovano]⟩
  | cons q qs ih =>
    intro p prvni pocet h1 h2 _
    simp only [bezTrileteMezery, Bool.and_eq_true, decide_eq_true_eq] at h2
    simp only [pokracovaniOk, Bool.and_eq_true, decide_eq_true_eq, ite_eq_right (show ¬ p.do_ + 36 ≤ q.od by omega),
      Bool.false_or] at h1
    have := ih q prvni (pocet + 1) h1.2.2 h2.2 (by omega)
    simp only [odpracovano, List.map_cons, List.sum_cons, List.length_cons] at *
    omega

/-- Bez náhrady za rodiče a bez tříleté mezery jsou v řetězci nejvýše 3 poměry a dohromady nepřesáhnou 9 let už
podle věty první. Devítiletý strop tedy věcně omezuje jen náhrady za rodiče a řetězce s mezerami. -/
theorem retezec_nejvyse_tri_a_devet_let (ps : List Pomer) (h : retezecOk false ps = true)
    (hm : bezTrileteMezery ps = true) : ps.length ≤ 3 ∧ odpracovano ps ≤ 108 := by
  cases ps with
  | nil => simp [odpracovano]
  | cons p ps =>
    simp only [retezecOk, Bool.and_eq_true, decide_eq_true_eq] at h
    have := pokracovani_soucet ps p p.od 1 h.2 hm (by omega)
    simp only [odpracovano, List.map_cons, List.sum_cons, List.length_cons] at *
    omega

/-- Tři tříleté poměry bez mezery projdou; s ročními mezerami ne, ačkoli počet i délky jsou stejné a odpracuje se
týchž 9 let: rozhoduje, že poslední končí 11 let od vzniku prvního. -/
theorem mezera_uskodi :
    retezecOk false [⟨0, 36⟩, ⟨36, 72⟩, ⟨72, 108⟩] = true ∧
    retezecOk false [⟨0, 36⟩, ⟨48, 84⟩, ⟨96, 132⟩] = false ∧
    odpracovano [⟨0, 36⟩, ⟨48, 84⟩, ⟨96, 132⟩] = 108 := by decide

/-- Náhrada za rodiče: devět ročních smluv projde, desátá už ne. -/
theorem nahrada_devet_let :
    retezecOk true ((List.range 9).map fun i => ⟨12 * i, 12 * i + 12⟩) = true ∧
    retezecOk true ((List.range 10).map fun i => ⟨12 * i, 12 * i + 12⟩) = false := by decide

/-- S tříletými přestávkami lze střídat tři roky práce a tři roky mezery bez konce (zde 10krát, 57 let). -/
theorem tri_roky_prace_tri_mezera :
    retezecOk false ((List.range 10).map fun i => ⟨72 * i, 72 * i + 36⟩) = true := by decide

/-- Druhé možné čtení poslední věty § 39 odst. 2: nepřihlíží se k **každému** dřívějšímu poměru, od jehož skončení uplynuly
3 roky, i když mezi ním a novým poměrem byly další. `drive` jsou dřívější poměry.

Zdroj: 262/2006 § 39 odst. 2
Text: „Jestliže od skončení předchozího pracovního poměru na dobu určitou uplynula doba 3 let, k předchozímu pracovnímu
poměru na dobu určitou mezi týmiž smluvními stranami se nepřihlíží.“ -/
def retezecKlouzave (drive : List Pomer) : List Pomer → Bool
  | [] => true
  | p :: ps =>
    let pocitane := drive.filter fun q => p.od < q.do_ + 36
    decide (p.od < p.do_ ∧ p.do_ ≤ p.od + 36) && decide (pocitane.length ≤ 2) &&
      pocitane.all (fun q => p.do_ ≤ q.od + 108) && retezecKlouzave (p :: drive) ps

/-- Při tomto čtení by deset samostatných tříletých smluv hned po sobě (30 let) prošlo a obě omezení by ztratila smysl;
při čtení, které používáme, neprojde už čtvrtá. -/
theorem klouzave_cteni_vyprazdni_limit :
    retezecKlouzave [] ((List.range 10).map fun i => ⟨36 * i, 36 * i + 36⟩) = true ∧
    retezecOk false ((List.range 4).map fun i => ⟨36 * i, 36 * i + 36⟩) = false := by decide

/-! ## 6. Pracovní doba, přestávky a odpočinek (§ 79 až 93). Časy v minutách. -/

/-- Pomocná definice: práce v rámci 24 hodin: první úsek nepřetržité práce a pak dvojice (přestávka, další úsek). -/
structure Vykon where
  prvni : Nat
  dalsi : List (Nat × Nat)
  deriving DecidableEq, Repr

/-- Pomocná definice: součet přestávek. -/
def Vykon.pauzy (v : Vykon) : Nat := (v.dalsi.map (·.1)).sum

/-- Odpracovaná doba bez přestávek.

Zdroj: 262/2006 § 88 odst. 4
Text: „Poskytnuté přestávky v práci na jídlo a oddech se nezapočítávají do pracovní doby.“ -/
def Vykon.prace (v : Vykon) : Nat := v.prvni + (v.dalsi.map (·.2)).sum

/-- Pomocná definice: doba od začátku do konce práce i s přestávkami. -/
def Vykon.rozpeti (v : Vykon) : Nat := v.prace + v.pauzy

/-- Přestávky dospělého zaměstnance u práce, kterou lze přerušit.

Zdroj: 262/2006 § 88 odst. 1
Text: „Zaměstnavatel je povinen poskytnout zaměstnanci nejdéle po 6 hodinách nepřetržité práce přestávku v práci na jídlo a
oddech v trvání nejméně 30 minut“ -/
def Vykon.prestavkyOk (v : Vykon) : Prop := v.prvni ≤ 360 ∧ ∀ x ∈ v.dalsi, 30 ≤ x.1 ∧ x.2 ≤ 360

instance (v : Vykon) : Decidable v.prestavkyOk := by unfold Vykon.prestavkyOk; infer_instance

/-- Nejdelší směna.

Zdroj: 262/2006 § 83 odst. 1
Text: „Délka směny nesmí přesáhnout 12 hodin.“ -/
def maxSmena : Nat := 12 * 60

/-- Nepřetržitý denní odpočinek dospělého: běžný, zkrácený podle § 90 odst. 2 a mimořádný podle odst. 3.

Zdroj: 262/2006 § 90 odst. 1
Text: „Zaměstnavatel je povinen zaměstnanci poskytnout nepřetržitý denní odpočinek v trvání alespoň 11 hodin během 24 hodin
po sobě jdoucích“

Zdroj: 262/2006 § 90 odst. 2
Text: „Odpočinek podle odstavce 1 může být zkrácen až na 8 hodin během 24 hodin po sobě jdoucích zaměstnanci staršímu 18 let“

Zdroj: 262/2006 § 90 odst. 3
Text: „může být odpočinek podle odstavce 1 zkrácen až na 6 hodin během 24 hodin po sobě jdoucích zaměstnanci staršímu 18 let“ -/
inductive Odpocinek where
  | bezny | zkraceny | mimoradny
  deriving DecidableEq, Repr

/-- Pomocná definice: délka odpočinku v minutách. -/
def Odpocinek.minut : Odpocinek → Nat
  | .bezny => 660 | .zkraceny => 480 | .mimoradny => 360

/-- Do 24 hodin od začátku práce se vejde i odpočinek.

Zdroj: 262/2006 § 90 odst. 1
Text: „v trvání alespoň 11 hodin během 24 hodin po sobě jdoucích“ -/
def Vykon.odpocinekOk (v : Vykon) (o : Odpocinek) : Prop := v.rozpeti + o.minut ≤ 24 * 60

instance (v : Vykon) (o : Odpocinek) : Decidable (v.odpocinekOk o) := by unfold Vykon.odpocinekOk; infer_instance

theorem vykon_odhad (v : Vykon) (h : v.prestavkyOk) :
    v.prace ≤ 360 + 360 * v.dalsi.length ∧ 30 * v.dalsi.length ≤ v.pauzy := by
  obtain ⟨p, xs⟩ := v
  obtain ⟨h1, h2⟩ := h
  simp only [Vykon.prace, Vykon.pauzy] at *
  suffices (xs.map (·.2)).sum ≤ 360 * xs.length ∧ 30 * xs.length ≤ (xs.map (·.1)).sum by omega
  clear h1
  induction xs with
  | nil => simp
  | cons x xs ih =>
    have := ih fun y hy => h2 y (List.mem_cons_of_mem _ hy)
    have := h2 x List.mem_cons_self
    simp only [List.map_cons, List.sum_cons, List.length_cons]
    omega

/-- Kdo má řádné přestávky a jedenáctihodinový odpočinek, nemůže za 24 hodin odpracovat víc než 12 hodin, ani přesčas.
Předpokladem jsou přestávky vcelku; rozdělené (§ 88 odst. 2) by mohly dát o půl hodiny víc.
Dvanáctihodinová mez směny (§ 83 odst. 1) tak u dospělých plyne už z § 88 a § 90 odst. 1. -/
theorem max_12_hodin (v : Vykon) (h : v.prestavkyOk) (o : v.odpocinekOk .bezny) : v.prace ≤ maxSmena := by
  have := vykon_odhad v h
  simp only [Vykon.odpocinekOk, Vykon.rozpeti, Odpocinek.minut, maxSmena] at *
  omega

/-- Totéž obráceně: práci delší než 12 hodin nelze s řádnými přestávkami odpracovat tak, aby porušila jen limit směny; vždy
chybí i plný denní odpočinek. -/
theorem nad_12_hodin_dve_poruseni (v : Vykon) (h : v.prestavkyOk) (d : maxSmena < v.prace) :
    ¬ v.odpocinekOk .bezny := fun o => Nat.not_lt.mpr (max_12_hodin v h o) d

/-- Se zkráceným odpočinkem nejvýše 15 hodin, při havárii nebo živelní události nejvýše 17 hodin. -/
theorem max_se_zkracenym_odpocinkem (v : Vykon) (h : v.prestavkyOk) :
    (v.odpocinekOk .zkraceny → v.prace ≤ 15 * 60) ∧ (v.odpocinekOk .mimoradny → v.prace ≤ 17 * 60) := by
  have := vykon_odhad v h
  simp only [Vykon.odpocinekOk, Vykon.rozpeti, Odpocinek.minut] at *
  omega

/-- Všechny tři meze (12, 15 a 17 hodin) jsou dosažitelné. -/
theorem meze_jsou_dosazitelne :
    (let v : Vykon := ⟨360, [(30, 360)]⟩
     v.prestavkyOk ∧ v.odpocinekOk .bezny ∧ v.prace = 12 * 60) ∧
    (let v : Vykon := ⟨360, [(30, 360), (30, 180)]⟩
     v.prestavkyOk ∧ v.odpocinekOk .zkraceny ∧ v.prace = 15 * 60) ∧
    (let v : Vykon := ⟨360, [(30, 360), (30, 300)]⟩
     v.prestavkyOk ∧ v.odpocinekOk .mimoradny ∧ v.prace = 17 * 60) := by decide

/-- Týden dospělého zaměstnance se všemi odpočinky v plné délce: mezi `n` výkony je `n - 1` denních odpočinků po 11 hodinách
a jeden z nich se prodlouží o 24 hodin na odpočinek v týdnu. Odpočinek po posledním výkonu může spadat až do dalšího
týdne, proto se do něj nepočítá.

Zdroj: 262/2006 § 92 odst. 1
Text: „Zaměstnavatel je povinen v rámci týdne zaměstnanci staršímu 18 let poskytnout nepřetržitý odpočinek v trvání alespoň
24 hodin spolu s nepřetržitým denním odpočinkem podle § 90 odst. 1, na který musí bezprostředně navazovat“

Zdroj: 262/2006 § 350a
Text: „Týdnem se pro účely tohoto zákona rozumí 7 po sobě následujících kalendářních dnů.“ -/
def tydenOk (vs : List Vykon) : Prop :=
  (∀ v ∈ vs, v.prestavkyOk ∧ v.odpocinekOk .bezny) ∧
  (vs.map Vykon.rozpeti).sum + 660 * (vs.length - 1) + 24 * 60 ≤ 7 * 24 * 60

instance (vs : List Vykon) : Decidable (tydenOk vs) := by unfold tydenOk; infer_instance

/-- V jednom týdnu lze s plnými odpočinky odpracovat nejvýše 75 hodin, včetně přesčasů; v nejvýše šesti výkonech 72. -/
theorem tyden_max_75 (vs : List Vykon) (h : tydenOk vs) :
    (vs.map Vykon.prace).sum ≤ 75 * 60 ∧ (vs.length ≤ 6 → (vs.map Vykon.prace).sum ≤ 72 * 60) := by
  obtain ⟨h1, h2⟩ := h
  -- `k` je počet výkonů s přestávkou
  have key : ∃ k, k ≤ vs.length ∧ (vs.map Vykon.prace).sum ≤ 360 * vs.length + 360 * k ∧
      (vs.map Vykon.prace).sum + 30 * k ≤ (vs.map Vykon.rozpeti).sum := by
    clear h2
    induction vs with
    | nil => exact ⟨0, by simp⟩
    | cons v vs ih =>
      obtain ⟨k, a1, a2, a3⟩ := ih fun w hw => h1 w (List.mem_cons_of_mem _ hw)
      have b := h1 v List.mem_cons_self
      have c := max_12_hodin v b.1 b.2
      have d := vykon_odhad v b.1
      by_cases e : v.dalsi.length = 0
      · refine ⟨k, ?_⟩
        simp only [List.map_cons, List.sum_cons, List.length_cons, Vykon.rozpeti] at *
        omega
      · refine ⟨k + 1, ?_⟩
        simp only [List.map_cons, List.sum_cons, List.length_cons, Vykon.rozpeti, maxSmena] at *
        omega
  obtain ⟨k, a1, a2, a3⟩ := key
  refine ⟨?_, fun h6 => by omega⟩
  by_cases h6 : vs.length ≤ 6
  · omega
  · by_cases h7 : vs.length = 7
    · by_cases hk : k ≤ 5 <;> omega
    · omega

/-- Oněch 75 hodin žádné pravidlo o odpočinku neporušuje: pět dvanáctihodinových výkonů, odpočinek v týdnu, pak ještě 6 a 9
hodin práce. -/
theorem tyden_75_existuje :
    let vs : List Vykon := List.replicate 5 ⟨360, [(30, 360)]⟩ ++ [⟨360, []⟩, ⟨360, [(30, 180)]⟩]
    tydenOk vs ∧ (vs.map Vykon.prace).sum = 75 * 60 := by decide

/-- Zkrácený týdenní odpočinek a období, za které se musí dorovnat: (týdny, hodiny).

Zdroj: 262/2006 § 92 odst. 4
Text: „aby zaměstnanci byl poskytnut za období 2 týdnů nepřetržitý odpočinek v týdnu v délce alespoň 70 hodin“

Zdroj: 262/2006 § 92 odst. 5 písm. a)
Text: „3 týdnů v délce alespoň 105 hodin“

Zdroj: 262/2006 § 92 odst. 5 písm. b)
Text: „6 týdnů v délce alespoň 210 hodin při sezónních pracích“

Zdroj: 262/2006 § 92 odst. 6
Text: „nepřetržitý odpočinek v týdnu za období 4 týdnů v délce alespoň 140 hodin“ -/
def dorovnaniTydennihoOdpocinku : List (Nat × Nat) := [(2, 70), (3, 105), (6, 210), (4, 140)]

/-- Všechny čtyři výjimky vycházejí v průměru přesně na 35 hodin týdně, tedy na 24 + 11 podle odstavce 1. -/
theorem tydenni_odpocinek_konzistentni : ∀ x ∈ dorovnaniTydennihoOdpocinku, x.2 = (24 + 11) * x.1 := by decide

/-! ### Práce přesčas (§ 93). Hodiny po týdnech. -/

/-- Nařízená práce přesčas v kalendářním roce.

Zdroj: 262/2006 § 93 odst. 2
Text: „Nařízená práce přesčas nesmí u zaměstnance činit více než 8 hodin v jednotlivých týdnech a 150 hodin v kalendářním
roce.“ -/
def narizenyOk (tydny : List Nat) : Prop := (∀ t ∈ tydny, t ≤ 8) ∧ tydny.sum ≤ 150

instance (t : List Nat) : Decidable (narizenyOk t) := by unfold narizenyOk; infer_instance

/-- Celkový rozsah práce přesčas (nařízené i dohodnuté) ve vyrovnávacím období; delší než 26 týdnů jen podle kolektivní smlouvy.
Práce, za kterou zaměstnanec dostal náhradní volno, se nepočítá (§ 93 odst. 5), a proto do seznamu nepatří.

Zdroj: 262/2006 § 93 odst. 4
Text: „Celkový rozsah práce přesčas nesmí činit v průměru více než 8 hodin týdně v období, které může činit nejvýše 26 týdnů po
sobě jdoucích. Jen kolektivní smlouva může vymezit toto období nejvýše na 52 týdnů po sobě jdoucích.“ -/
def celkovyOk (kolektivni : Bool) (obdobi : List Nat) : Prop :=
  obdobi.length ≤ (if kolektivni then 52 else 26) ∧ obdobi.sum ≤ 8 * obdobi.length

instance (k : Bool) (t : List Nat) : Decidable (celkovyOk k t) := by unfold celkovyOk; infer_instance

/-- Kdo dodrží limit nařízené práce přesčas, nemůže překročit celkový limit; ten působí jen na dohodnuté přesčasy. -/
theorem narizeny_nikdy_neprekroci_celkovy (t : List Nat) (h : narizenyOk t) : t.sum ≤ 8 * t.length := by
  obtain ⟨h, -⟩ := h
  induction t with
  | nil => simp
  | cons x xs ih =>
    have := ih fun y hy => h y (List.mem_cons_of_mem _ hy)
    have := h x List.mem_cons_self
    simp only [List.sum_cons, List.length_cons]; omega

/-- Nařídit osm hodin přesčas lze nejvýše v 18 týdnech roku. V devatenáctém zbývá jen 6 hodin. -/
theorem osm_hodin_nejvyse_18_tydnu (t : List Nat) (h : narizenyOk t) : t.count 8 ≤ 18 := by
  have key : ∀ t : List Nat, 8 * t.count 8 ≤ t.sum := by
    intro t
    induction t with
    | nil => simp
    | cons x xs ih =>
      simp only [List.count_cons, List.sum_cons]
      by_cases hx : x = 8 <;> simp [hx] <;> omega
  have := key t
  have := h.2
  omega

theorem devatenacty_tyden : narizenyOk (List.replicate 18 8 ++ [6]) ∧ ¬ narizenyOk (List.replicate 19 8) := by decide

/-- Dohodnuté přesčasy lze nakupit: šest po sobě jdoucích týdnů po 72 hodinách (40 + 32) limit za 26 týdnů neporuší;
sedmý už může mít jen 56 hodin. -/
theorem sest_tydnu_po_72 :
    celkovyOk false (List.replicate 6 32 ++ [16] ++ List.replicate 19 0) ∧ 40 + 32 = 72 := by decide

/-- Celkem nejvýše 416 hodin přesčas za 52 týdnů, ať je období jedno (kolektivní smlouva), nebo dvě po 26 týdnech. -/
theorem prescas_rok_max_416 (a b : List Nat) (ha : celkovyOk false a) (hb : celkovyOk false b) :
    (a ++ b).sum ≤ 416 ∧ ∀ c, celkovyOk true c → c.sum ≤ 416 := by
  unfold celkovyOk at *
  simp only [Bool.false_eq_true, ite_true, ite_false, List.sum_append] at *
  refine ⟨by omega, fun c hc => by omega⟩

/-! ## 7. Dovolená (§ 212 až 223, § 348) -/

/-- Právo na dovolenou za rok před zaokrouhlením, v **dvaapadesátinách minuty**. `T` je týdenní pracovní doba v minutách, `V`
výměra v týdnech, `w` počet celých odpracovaných (nebo za odpracované považovaných) týdenních pracovních dob.

Zdroj: 262/2006 § 213 odst. 1
Text: „přísluší dovolená za kalendářní rok v délce stanovené týdenní pracovní doby vynásobené výměrou dovolené“

Zdroj: 262/2006 § 213 odst. 3
Text: „konal u něho v příslušném kalendářním roce práci alespoň po dobu 4 týdnů v rozsahu stanovené týdenní pracovní doby nebo
kratší týdenní pracovní doby připadající na toto období, přísluší poměrná část dovolené“

Zdroj: 262/2006 § 213 odst. 4
Text: „Poměrná část dovolené činí za každou odpracovanou stanovenou týdenní pracovní dobu nebo kratší týdenní pracovní dobu v
příslušném kalendářním roce jednu dvaapadesátinu stanovené týdenní pracovní doby nebo kratší týdenní pracovní doby
vynásobenou výměrou dovolené“

Zdroj: 262/2006 § 213 odst. 5
Text: „prodlouží se délka dovolené vždy o jednu dvaapadesátinu dovolené za kalendářní rok za každou další odpracovanou
stanovenou týdenní pracovní dobu nebo kratší týdenní pracovní dobu“ -/
def dovolena52 (T V w : Nat) : Nat :=
  if w < 4 then 0
  else if w < 52 then w * (T * V)
  else 52 * (T * V) + (w - 52) * (T * V)

/-- Dovolená v celých hodinách.

Zdroj: 262/2006 § 216 odst. 5
Text: „Dovolená, na niž vzniklo právo v příslušném kalendářním roce, se zaokrouhluje na celé hodiny nahoru.“ -/
def dovolenaHodin (T V w : Nat) : Nat := (dovolena52 T V w + 3119) / 3120

/-- Výměra dovolené v týdnech.

Zdroj: 262/2006 § 212 odst. 1
Text: „Výměra dovolené činí nejméně 4 týdny v kalendářním roce.“

Zdroj: 262/2006 § 212 odst. 2
Text: „Výměra dovolené zaměstnanců zaměstnavatelů uvedených v § 109 odst. 3 činí 5 týdnů v kalendářním roce.“

Zdroj: 262/2006 § 212 odst. 3
Text: „Výměra dovolené pedagogických pracovníků [pozn. 47] a akademických pracovníků vysokých škol [pozn. 72] činí 8 týdnů v
kalendářním roce.“ -/
inductive Vymera where
  | zakladni | verejnySektor | pedagog
  deriving DecidableEq, Repr

/-- Pomocná definice: výměra v týdnech. -/
def Vymera.tydnu : Vymera → Nat
  | .zakladni => 4 | .verejnySektor => 5 | .pedagog => 8

/-- Tři pravidla (poměrná část, celý rok, práce navíc) dávají od čtvrtého týdne jeden vzorec bez skoků. -/
theorem dovolena_jeden_vzorec (T V w : Nat) (h : 4 ≤ w) : dovolena52 T V w = w * (T * V) := by
  unfold dovolena52
  rw [ite_eq_right (by omega)]
  split
  · rfl
  · rw [← Nat.add_mul]; congr 1; omega

/-- Víc odpracovaných týdnů nikdy neznamená kratší dovolenou. -/
theorem dovolena_monotonni (T V : Nat) {w₁ w₂ : Nat} (h : w₁ ≤ w₂) : dovolenaHodin T V w₁ ≤ dovolenaHodin T V w₂ := by
  have : dovolena52 T V w₁ ≤ dovolena52 T V w₂ := by
    by_cases h1 : 4 ≤ w₁
    · rw [dovolena_jeden_vzorec T V w₁ h1, dovolena_jeden_vzorec T V w₂ (by omega)]
      exact Nat.mul_le_mul_right _ h
    · unfold dovolena52; rw [ite_eq_left (show w₁ < 4 by omega)]; exact Nat.zero_le _
  unfold dovolenaHodin
  omega

/-- Příklady pro 40 hodin a 4 týdny: 3 týdny práce nic, 4 týdny 13 hodin, celý rok 160 hodin, 53 týdenních dob 164 hodin. -/
theorem dovolena_priklady : dovolenaHodin 2400 4 3 = 0 ∧ dovolenaHodin 2400 4 4 = 13 ∧ dovolenaHodin 2400 4 52 = 160 ∧
    dovolenaHodin 2400 4 53 = 164 ∧ dovolenaHodin 2250 5 52 = 188 ∧ dovolenaHodin 2400 8 52 = 320 := by decide

/-- Kolik týdnů se počítá za odpracované: `o` skutečně odpracovaných a `p` zameškaných z důvodů § 216 odst. 2 (nemoc,
karanténa, pozdější rodičovská dovolená, jiné důležité osobní překážky).

Zdroj: 262/2006 § 216 odst. 2
Text: „Jen do výše dvacetinásobku stanovené týdenní pracovní doby nebo dvacetinásobku kratší týdenní pracovní doby se pro účely
dovolené považuje za výkon práce doba zameškaná v témže kalendářním roce z důvodu“

Zdroj: 262/2006 § 216 odst. 3
Text: „pouze tehdy, jestliže zaměstnanec mimo dobu jejich trvání v kalendářním roce odpracoval alespoň dvanáctinásobek
stanovené týdenní pracovní doby nebo dvanáctinásobek kratší týdenní pracovní doby“ -/
def zapocteneTydny (o p : Nat) : Nat := if 12 ≤ o then o + min p 20 else o

/-- Skok u dvanáctého týdne: s 20 týdny nemoci dá 11 odpracovaných týdnů 34 hodin dovolené, 12 týdnů 99 hodin. Jediný
týden práce tak přidá 65 hodin dovolené, tedy víc, než kolik se za něj odpracovalo. -/
theorem dvanacty_tyden_skok :
    dovolenaHodin 2400 4 (zapocteneTydny 11 20) = 34 ∧ dovolenaHodin 2400 4 (zapocteneTydny 12 20) = 99 ∧
    99 - 34 = 65 := by decide

/-- Dlouhá nemoc nad 20 týdnů dovolenou už nezvyšuje. -/
theorem nemoc_nad_20_tydnu (T V o p : Nat) (h : 20 ≤ p) :
    dovolenaHodin T V (zapocteneTydny o p) = dovolenaHodin T V (zapocteneTydny o 20) := by
  simp only [zapocteneTydny, Nat.min_eq_right h, Nat.min_self]

/-- Krácení dovolené za neomluvenou absenci u poměru trvajícího celý rok, doslova: vždy se poskytnou alespoň 2 týdny.
Vše v hodinách, `T` = hodiny za týden.

Zdroj: 262/2006 § 223 odst. 1
Text: „Zaměstnavatel může dovolenou krátit jen za neomluveně zameškanou směnu, a to o počet neomluveně zameškaných hodin“

Zdroj: 262/2006 § 223 odst. 3
Text: „Při krácení dovolené musí být zaměstnanci, jehož pracovní poměr k témuž zaměstnavateli trval po celý kalendářní rok,
poskytnuta dovolená alespoň v délce 2 týdnů.“ -/
def kraceniDoslova (narok absence T : Nat) : Nat := max (narok - absence) (2 * T)

/-- Totéž s výkladem, že krácení nemůže dovolenou zvýšit.

Zdroj: 262/2006 § 223 odst. 3
Text: „poskytnuta dovolená alespoň v délce 2 týdnů“ -/
def kraceni (narok absence T : Nat) : Nat := max (narok - absence) (min narok (2 * T))

/-- Oba výklady se liší jen u nároku pod 2 týdny; doslovný by pak zaměstnanci za absenci dovolenou přidal. -/
theorem kraceni_dva_vyklady (n a T : Nat) :
    kraceni n a T ≤ n ∧ (kraceni n a T ≠ kraceniDoslova n a T ↔ n < 2 * T) := by
  unfold kraceni kraceniDoslova; omega

/-- Příklad: nárok 13 hodin a hodina neomluvené absence by doslova znamenaly 80 hodin dovolené. -/
theorem kraceni_priklad : kraceniDoslova 13 1 40 = 80 ∧ kraceni 13 1 40 = 13 ∧ kraceni 160 100 40 = 80 := by decide

/-! ## 8. Dohody o pracích konaných mimo pracovní poměr (§ 75 až 77) -/

/-- Dohoda o provedení práce: hodiny u jednoho zaměstnavatele po kalendářních letech, bez dob podle § 348 odst. 1, které se
nezapočítávají (§ 75 odst. 2 věta druhá).

Zdroj: 262/2006 § 75 odst. 1
Text: „Rozsah práce vykonávané na základě dohody o provedení práce nesmí být větší než 300 hodin v kalendářním roce.“

Zdroj: 262/2006 § 75 odst. 2
Text: „Do rozsahu práce podle odstavce 1 se započítává také doba práce konaná zaměstnancem pro zaměstnavatele v témže kalendářním
roce na základě jiné dohody o provedení práce.“ -/
def dppOk (hodinPoLetech : List Nat) : Bool := hodinPoLetech.all (· ≤ 300)

/-- Dohoda o pracovní činnosti: minuty po týdnech celé doby dohody, nejdéle 52 týdnů; `T` je stanovená týdenní pracovní doba.

Zdroj: 262/2006 § 76 odst. 2
Text: „Na základě dohody o pracovní činnosti není možné vykonávat práci v rozsahu překračujícím v průměru polovinu stanovené
týdenní pracovní doby.“

Zdroj: 262/2006 § 76 odst. 3
Text: „se posuzuje za celou dobu, na kterou byla dohoda o pracovní činnosti uzavřena, nejdéle však za období 52 týdnů“ -/
def dpcOk (T : Nat) (tydny : List Nat) : Bool := tydny.length ≤ 52 && 2 * tydny.sum ≤ T * tydny.length

/-- Limit 300 hodin je na kalendářní rok: v prosinci a lednu lze odpracovat 600 hodin. -/
theorem dpp_prelom_roku : dppOk [300, 300] = true ∧ dppOk [301] = false := by decide

/-- Dohoda o pracovní činnosti uzavřená na 52 týdnů dovolí půl roku pracovat na plných 40 hodin; dohoda uzavřená jen na
26 týdnů totéž nedovolí. Rozhoduje doba, na kterou byla dohoda uzavřena, ne to, kdy skutečně skončila. -/
theorem dpc_naraz_a_konec :
    dpcOk 2400 (List.replicate 26 2400 ++ List.replicate 26 0) = true ∧
    dpcOk 2400 (List.replicate 26 2400) = false := by decide

/-- Dohody nahrazují pracovní poměr jen zčásti: dohoda o pracovní činnosti nejvýše 1040 hodin za 52 týdnů při 40 hodinách. -/
theorem dpc_max_1040 (tydny : List Nat) (h : dpcOk 2400 tydny = true) : tydny.sum ≤ 1040 * 60 := by
  simp only [dpcOk, Bool.and_eq_true, decide_eq_true_eq] at h
  omega

/-- Týdenní pracovní doba pro dovolenou u obou dohod (v minutách).

Zdroj: 262/2006 § 77 odst. 8
Text: „platí, že pro účely dovolené činí délka týdenní pracovní doby 20 hodin týdně“ -/
def tydenDohody : Nat := 20 * 60

/-- Z dohody o provedení práce vznikne dovolená až od 80 odpracovaných hodin a z plných 300 hodin je to 24 hodin. -/
theorem dpp_dovolena (hodin : Nat) (h : hodin ≤ 300) :
    dovolenaHodin tydenDohody 4 (hodin / 20) ≤ 24 ∧
    (hodin < 80 → dovolenaHodin tydenDohody 4 (hodin / 20) = 0) ∧
    dovolenaHodin tydenDohody 4 (80 / 20) = 7 ∧ dovolenaHodin tydenDohody 4 (300 / 20) = 24 := by
  refine ⟨?_, fun h1 => ?_, by decide, by decide⟩
  · have := dovolena_monotonni tydenDohody 4 (w₁ := hodin / 20) (w₂ := 15) (by omega)
    have e : dovolenaHodin tydenDohody 4 15 = 24 := by decide
    omega
  · have h2 : hodin / 20 < 4 := by omega
    simp [dovolenaHodin, dovolena52, h2]

end CzLaw.Rules.ZakonikPrace
