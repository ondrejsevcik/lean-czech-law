/-! # Criminal Code (trestní zákoník, 40/2009 Sb.) as executable rules

Wording in force on the snapshot date, i.e. after the amendment effective 1 January 2026.
Prison terms are counted in months, money in Czech crowns, fines and converted terms in days.
`Zdroj:` gives the act and the provision, `Text:` its words verbatim (checked by `tools/check_rule_quotes.py`);
"Pomocná definice" marks a definition without legal content of its own.

What the statute leaves to the court ("vzhledem k povaze a závažnosti …") is not computed: the rules
give the range within which the court decides. The assumptions are listed in `results/rules/trestni-zakonik.json`. -/

namespace CzLaw.Rules.CriminalCode

/-! ## Statutory ranges -/

/-- A statutory range of imprisonment in months. "Až na dvě léta" has the lower limit 0. Pomocná definice. -/
structure Range where
  lo : Nat
  hi : Nat
deriving DecidableEq, Repr

/-- `n` years in months. Pomocná definice. -/
abbrev yr (n : Nat) : Nat := 12 * n

/-- A range the Code could contain: not empty and at most twenty years.

Zdroj: 40/2009 § 55 odst. 1
Text: „Nepodmíněný trest odnětí svobody se ukládá nejvýše na dvacet let“ -/
def Range.Valid (r : Range) : Prop := r.lo ≤ r.hi ∧ r.hi ≤ yr 20

instance (r : Range) : Decidable r.Valid := inferInstanceAs (Decidable (_ ∧ _))

/-- Every different range of imprisonment in the special part (§ 140 to § 418), one example each.
Collected from the text by a program (755 occurrences, 40 different ranges); Lean does not prove that the
list is complete. Pomocná definice. -/
def ranges : List Range := [
  /- Zdroj: 40/2009 § 157 odst. 1
     Text: „odnětím svobody až na šest měsíců“ -/
  ⟨0, 6⟩,
  /- Zdroj: 40/2009 § 146a odst. 1
     Text: „odnětí svobody až na jeden rok“ -/
  ⟨0, 12⟩,
  /- Zdroj: 40/2009 § 147 odst. 1
     Text: „odnětím svobody až na dvě léta“ -/
  ⟨0, 24⟩,
  /- Zdroj: 40/2009 § 143 odst. 1
     Text: „odnětím svobody až na tři léta“ -/
  ⟨0, 36⟩,
  /- Zdroj: 40/2009 § 146a odst. 3
     Text: „odnětí svobody až na čtyři léta“ -/
  ⟨0, 48⟩,
  /- Zdroj: 40/2009 § 166 odst. 1
     Text: „odnětím svobody až na pět let“ -/
  ⟨0, 60⟩,
  /- Zdroj: 40/2009 § 358 odst. 2
     Text: „Odnětím svobody na šest měsíců až dvě léta“ -/
  ⟨6, 24⟩,
  /- Zdroj: 40/2009 § 146 odst. 1
     Text: „odnětím svobody na šest měsíců až tři léta“ -/
  ⟨6, 36⟩,
  /- Zdroj: 40/2009 § 147 odst. 2
     Text: „Odnětím svobody na šest měsíců až čtyři léta“ -/
  ⟨6, 48⟩,
  /- Zdroj: 40/2009 § 149 odst. 1
     Text: „odnětím svobody na šest měsíců až pět let“ -/
  ⟨6, 60⟩,
  /- Zdroj: 40/2009 § 325 odst. 2
     Text: „Odnětím svobody na šest měsíců až šest let“ -/
  ⟨6, 72⟩,
  /- Zdroj: 40/2009 § 288 odst. 2
     Text: „Odnětím svobody na jeden rok až tři léta“ -/
  ⟨12, 36⟩,
  /- Zdroj: 40/2009 § 243 odst. 2
     Text: „Odnětím svobody na jeden rok až čtyři léta“ -/
  ⟨12, 48⟩,
  /- Zdroj: 40/2009 § 146 odst. 2
     Text: „Odnětím svobody na jeden rok až pět let“ -/
  ⟨12, 60⟩,
  /- Zdroj: 40/2009 § 143 odst. 2
     Text: „Odnětím svobody na jeden rok až šest let“ -/
  ⟨12, 72⟩,
  /- Zdroj: 40/2009 § 187 odst. 1
     Text: „odnětím svobody na jeden rok až osm let“ -/
  ⟨12, 96⟩,
  /- Zdroj: 40/2009 § 319 odst. 1
     Text: „odnětím svobody na jeden rok až deset let“ -/
  ⟨12, 120⟩,
  /- Zdroj: 40/2009 § 266 odst. 2
     Text: „Odnětím svobody na dvě léta až pět let“ -/
  ⟨24, 60⟩,
  /- Zdroj: 40/2009 § 192 odst. 4
     Text: „Odnětím svobody na dvě léta až šest let“ -/
  ⟨24, 72⟩,
  /- Zdroj: 40/2009 § 143 odst. 3
     Text: „Odnětím svobody na dvě léta až osm let“ -/
  ⟨24, 96⟩,
  /- Zdroj: 40/2009 § 173 odst. 1
     Text: „odnětím svobody na dvě léta až deset let“ -/
  ⟨24, 120⟩,
  /- Zdroj: 40/2009 § 167 odst. 3
     Text: „Odnětím svobody na tři léta až osm let“ -/
  ⟨36, 96⟩,
  /- Zdroj: 40/2009 § 141 odst. 1
     Text: „odnětí svobody na tři léta až deset let“ -/
  ⟨36, 120⟩,
  /- Zdroj: 40/2009 § 185 odst. 2
     Text: „Odnětím svobody na tři léta až dvanáct let“ -/
  ⟨36, 144⟩,
  /- Zdroj: 40/2009 § 392 odst. 2
     Text: „Odnětím svobody na tři léta až dvacet let“ -/
  ⟨36, 240⟩,
  /- Zdroj: 40/2009 § 323 odst. 3
     Text: „Odnětím svobody na čtyři léta až dvanáct let“ -/
  ⟨48, 144⟩,
  /- Zdroj: 40/2009 § 146 odst. 4
     Text: „Odnětím svobody na pět až deset let“ -/
  ⟨60, 120⟩,
  /- Zdroj: 40/2009 § 144 odst. 3
     Text: „Odnětím svobody na pět až dvanáct let“ -/
  ⟨60, 144⟩,
  /- Zdroj: 40/2009 § 141 odst. 2
     Text: „Odnětím svobody na pět až patnáct let“ -/
  ⟨60, 180⟩,
  /- Zdroj: 40/2009 § 395 odst. 1
     Text: „odnětím svobody na pět až dvacet let“ -/
  ⟨60, 240⟩,
  /- Zdroj: 40/2009 § 233 odst. 4
     Text: „Odnětím svobody na osm až dvanáct let“ -/
  ⟨96, 144⟩,
  /- Zdroj: 40/2009 § 168 odst. 4
     Text: „Odnětím svobody na osm až patnáct let“ -/
  ⟨96, 180⟩,
  /- Zdroj: 40/2009 § 145 odst. 3
     Text: „Odnětím svobody na osm až šestnáct let“ -/
  ⟨96, 192⟩,
  /- Zdroj: 40/2009 § 149 odst. 4
     Text: „Odnětím svobody na osm až osmnáct let“ -/
  ⟨96, 216⟩,
  /- Zdroj: 40/2009 § 375 odst. 3
     Text: „Odnětím svobody na osm až dvacet let“ -/
  ⟨96, 240⟩,
  /- Zdroj: 40/2009 § 185a odst. 4
     Text: „Odnětím svobody na deset až šestnáct let“ -/
  ⟨120, 192⟩,
  /- Zdroj: 40/2009 § 140 odst. 1
     Text: „odnětím svobody na deset až osmnáct let“ -/
  ⟨120, 216⟩,
  /- Zdroj: 40/2009 § 314 odst. 3
     Text: „Odnětím svobody na deset až dvacet let“ -/
  ⟨120, 240⟩,
  /- Zdroj: 40/2009 § 140 odst. 2
     Text: „odnětím svobody na dvanáct až dvacet let“ -/
  ⟨144, 240⟩,
  /- Zdroj: 40/2009 § 140 odst. 3
     Text: „Odnětím svobody na patnáct až dvacet let“ -/
  ⟨180, 240⟩
]

/-- Every range of the special part is non-empty and ends at twenty years at most. -/
theorem ranges_valid : ∀ r ∈ ranges, r.Valid := by decide

/-! ## Classes of offences, § 14 -/

/-- The two forms of fault. Pomocná definice. -/
inductive Fault | intent | negligence
deriving DecidableEq, Repr

/-- What § 14 looks at: the range and the fault required. Pomocná definice. -/
structure Offence where
  range : Range
  fault : Fault
deriving DecidableEq, Repr

/-- Misdemeanour (přečin).

Zdroj: 40/2009 § 14 odst. 2
Text: „Přečiny jsou všechny nedbalostní trestné činy a ty úmyslné trestné činy, na něž trestní zákon stanoví
trest odnětí svobody s horní hranicí trestní sazby do pěti let.“ -/
def Offence.Precin (o : Offence) : Prop :=
  o.fault = .negligence ∨ (o.fault = .intent ∧ o.range.hi ≤ yr 5)

/-- Crime (zločin).

Zdroj: 40/2009 § 14 odst. 3
Text: „Zločiny jsou všechny trestné činy, které nejsou podle trestního zákona přečiny“ -/
def Offence.Zlocin (o : Offence) : Prop := ¬ o.Precin

/-- Particularly serious crime (zvlášť závažný zločin).

Zdroj: 40/2009 § 14 odst. 3
Text: „zvlášť závažnými zločiny jsou ty úmyslné trestné činy, na něž trestní zákon stanoví trest odnětí
svobody s horní hranicí trestní sazby nejméně deset let“ -/
def Offence.ZvlastZavazny (o : Offence) : Prop := o.fault = .intent ∧ yr 10 ≤ o.range.hi

instance (o : Offence) : Decidable o.Precin := inferInstanceAs (Decidable (_ ∨ _))
instance (o : Offence) : Decidable o.Zlocin := inferInstanceAs (Decidable (¬ _))
instance (o : Offence) : Decidable o.ZvlastZavazny := inferInstanceAs (Decidable (_ ∧ _))

/-- The two classes of § 14(1), "zločin" divided once more by § 14(3).

Zdroj: 40/2009 § 14 odst. 1
Text: „Trestné činy se dělí na přečiny a zločiny.“ -/
inductive OffenceClass | precin | zlocin | zvlastZavazny
deriving DecidableEq, Repr

/-- The classification as a program. Pomocná definice. -/
def Offence.classify (o : Offence) : OffenceClass :=
  match o.fault with
  | .negligence => .precin
  | .intent => if o.range.hi ≤ yr 5 then .precin else if o.range.hi < yr 10 then .zlocin else .zvlastZavazny

/-- § 14(3) calls the third class a kind of "zločin", and so it is: none is also a "přečin". -/
theorem particularly_serious_is_crime (o : Offence) (h : o.ZvlastZavazny) : o.Zlocin := by
  simp only [Offence.ZvlastZavazny, Offence.Zlocin, Offence.Precin, yr] at *
  rcases h with ⟨h, h'⟩; simp [h]; omega

/-- Every offence is in exactly one of the three classes, and the program finds it. -/
theorem classify_correct (o : Offence) :
    (o.classify = .precin ↔ o.Precin) ∧
    (o.classify = .zlocin ↔ o.Zlocin ∧ ¬ o.ZvlastZavazny) ∧
    (o.classify = .zvlastZavazny ↔ o.ZvlastZavazny) := by
  rcases o with ⟨⟨lo, hi⟩, f⟩
  cases f
  · simp only [Offence.classify, Offence.Precin, Offence.Zlocin, Offence.ZvlastZavazny, yr]
    split
    · simp; omega
    · split <;> simp <;> omega
  · simp [Offence.classify, Offence.Precin, Offence.Zlocin, Offence.ZvlastZavazny]

/-- For intentional offences the class can only rise with the upper limit. -/
theorem class_boundaries (lo : Nat) :
    Offence.classify ⟨⟨lo, 60⟩, .intent⟩ = .precin ∧ Offence.classify ⟨⟨lo, 61⟩, .intent⟩ = .zlocin ∧
    Offence.classify ⟨⟨lo, 119⟩, .intent⟩ = .zlocin ∧
    Offence.classify ⟨⟨lo, 120⟩, .intent⟩ = .zvlastZavazny := by
  simp [Offence.classify, yr]

/-- Nuclear material (§ 282(2)), committed through gross negligence.

Zdroj: 40/2009 § 282 odst. 2
Text: „Kdo bez povolení, byť i z hrubé nedbalosti, vyrobí, doveze, vyveze, proveze, přechovává anebo jinému
obstará zvláštní štěpný materiál nebo předměty určené k jeho výrobě, bude potrestán odnětím svobody na osm až
patnáct let.“ -/
def nuclearNegligence : Offence := ⟨⟨yr 8, yr 15⟩, .negligence⟩

/-- House arrest is open for misdemeanours only, whatever their range.

Zdroj: 40/2009 § 60 odst. 1
Text: „Soud může uložit trest domácího vězení až na dvě léta, odsuzuje-li pachatele přečinu“ -/
def Offence.HouseArrestOpen (o : Offence) : Prop := o.Precin

instance (o : Offence) : Decidable o.HouseArrestOpen := inferInstanceAs (Decidable (_ ∨ _))

/-- An offence with a range of 8 to 15 years can be a "přečin", the mildest class, with house arrest
open, because § 14(2) takes all negligent offences regardless of their range. The same act done
intentionally is in the gravest class. -/
theorem negligent_offence_with_fifteen_years_is_misdemeanour :
    nuclearNegligence.classify = .precin ∧ nuclearNegligence.HouseArrestOpen ∧
    ({ nuclearNegligence with fault := .intent } : Offence).classify = .zvlastZavazny := by decide

/-! ## Damage, § 138, and the property offences that use it -/

/-- The degrees of § 138(1). Pomocná definice. -/
inductive Damage | belowThreshold | notInsignificant | notSmall | larger | considerable | greatExtent
deriving DecidableEq, Repr

/-- Their order. Pomocná definice. -/
def Damage.rank : Damage → Nat
  | .belowThreshold => 0 | .notInsignificant => 1 | .notSmall => 2
  | .larger => 3 | .considerable => 4 | .greatExtent => 5

/-- The highest statutory degree of damage reached by an amount in crowns.

Zdroj: 40/2009 § 138 odst. 1 písm. a)
Text: „škodou nikoli nepatrnou škoda dosahující částky nejméně 10 000 Kč“

Zdroj: 40/2009 § 138 odst. 1 písm. b)
Text: „škodou nikoli malou škoda dosahující částky nejméně 50 000 Kč“

Zdroj: 40/2009 § 138 odst. 1 písm. c)
Text: „větší škodou škoda dosahující částky nejméně 100 000 Kč“

Zdroj: 40/2009 § 138 odst. 1 písm. d)
Text: „značnou škodou škoda dosahující částky nejméně 1 000 000 Kč“

Zdroj: 40/2009 § 138 odst. 1 písm. e)
Text: „škodou velkého rozsahu škoda dosahující částky nejméně 10 000 000 Kč“ -/
def damage (czk : Nat) : Damage :=
  if 10000000 ≤ czk then .greatExtent
  else if 1000000 ≤ czk then .considerable
  else if 100000 ≤ czk then .larger
  else if 50000 ≤ czk then .notSmall
  else if 10000 ≤ czk then .notInsignificant
  else .belowThreshold

/-- A larger amount never gives a lower degree. -/
theorem damage_mono {a b : Nat} (h : a ≤ b) : (damage a).rank ≤ (damage b).rank := by
  unfold damage
  repeat' split
  all_goals simp only [Damage.rank]
  all_goals omega

/-- Embezzlement (§ 206) and fraud (§ 209) by the amount of damage alone; `none`: not an offence.
Theft (§ 205) has the same ranges but is also punishable below the threshold in the cases of
§ 205(1)(b) to (f), e.g. burglary.

Zdroj: 40/2009 § 209 odst. 1
Text: „způsobí tak na cizím majetku škodu nikoli nepatrnou, bude potrestán odnětím svobody až na dvě léta“

Zdroj: 40/2009 § 209 odst. 2
Text: „Odnětím svobody na jeden rok až pět let bude pachatel potrestán, způsobí-li činem uvedeným v odstavci 1
větší škodu.“

Zdroj: 40/2009 § 209 odst. 3
Text: „Odnětím svobody na dvě léta až osm let bude pachatel potrestán“

Zdroj: 40/2009 § 209 odst. 3 písm. d)
Text: „způsobí-li takovým činem značnou škodu“

Zdroj: 40/2009 § 209 odst. 4
Text: „Odnětím svobody na pět až deset let bude pachatel potrestán“

Zdroj: 40/2009 § 209 odst. 4 písm. a)
Text: „způsobí-li činem uvedeným v odstavci 1 škodu velkého rozsahu“ -/
def fraudRange (czk : Nat) : Option Range :=
  match damage czk with
  | .belowThreshold => none
  | .notInsignificant | .notSmall => some ⟨0, yr 2⟩
  | .larger => some ⟨yr 1, yr 5⟩
  | .considerable => some ⟨yr 2, yr 8⟩
  | .greatExtent => some ⟨yr 5, yr 10⟩

/-- The table written out in crowns. -/
theorem fraudRange_eq (czk : Nat) : fraudRange czk =
    if 10000000 ≤ czk then some ⟨yr 5, yr 10⟩ else if 1000000 ≤ czk then some ⟨yr 2, yr 8⟩
    else if 100000 ≤ czk then some ⟨yr 1, yr 5⟩ else if 10000 ≤ czk then some ⟨0, yr 2⟩ else none := by
  unfold fraudRange damage
  by_cases h1 : 10000000 ≤ czk
  · simp [h1]
  by_cases h2 : 1000000 ≤ czk
  · simp [h1, h2]
  by_cases h3 : 100000 ≤ czk
  · simp [h1, h2, h3]
  by_cases h4 : 50000 ≤ czk
  · have : 10000 ≤ czk := by omega
    simp [h1, h2, h3, h4, this]
  by_cases h5 : 10000 ≤ czk <;> simp [h1, h2, h3, h4, h5]

/-- Fraud is an offence exactly from 10 000 crowns. -/
theorem fraud_iff (czk : Nat) : (fraudRange czk).isSome ↔ 10000 ≤ czk := by
  rw [fraudRange_eq]; repeat' split
  all_goals simp
  all_goals omega

/-- The class of a fraud by damage: "přečin" below 1 000 000, "zločin" below 10 000 000, then
"zvlášť závažný zločin". The step at 100 000 raises the range but not the class. -/
theorem fraud_class (czk : Nat) (r : Range) (h : fraudRange czk = some r) :
    Offence.classify ⟨r, .intent⟩ =
      if czk < 1000000 then .precin else if czk < 10000000 then .zlocin else .zvlastZavazny := by
  rw [fraudRange_eq] at h
  repeat' split at h
  all_goals first | contradiction | (injection h with h; subst h; simp only [Offence.classify, yr])
  all_goals repeat' split
  all_goals first | rfl | (exfalso; omega)

/-- One crown at each threshold. -/
theorem fraud_cliffs :
    fraudRange 9999 = none ∧ fraudRange 10000 = some ⟨0, 24⟩ ∧
    fraudRange 99999 = some ⟨0, 24⟩ ∧ fraudRange 100000 = some ⟨12, 60⟩ ∧
    fraudRange 999999 = some ⟨12, 60⟩ ∧ fraudRange 1000000 = some ⟨24, 96⟩ ∧
    fraudRange 9999999 = some ⟨24, 96⟩ ∧ fraudRange 10000000 = some ⟨60, 120⟩ := by decide

/-! ## Raising the range: repeat offenders (§ 59) and organised crime (§ 108) -/

/-- The upper limit raised by a third.

Zdroj: 40/2009 § 59 odst. 1
Text: „jejíž horní hranice se zvyšuje o jednu třetinu“ -/
def raise (hi : Nat) : Nat := hi * 4 / 3

/-- The upper half of the range whose upper limit was raised by a third. A repeat offender may get it
(§ 59), an offender acting for an organised criminal group must (§ 108, unless § 58 applies).

Zdroj: 40/2009 § 59 odst. 1
Text: „může soud uložit trest v horní polovině trestní sazby odnětí svobody stanovené v trestním zákoně, jejíž
horní hranice se zvyšuje o jednu třetinu“

Zdroj: 40/2009 § 108 odst. 1
Text: „Takovému pachateli soud uloží trest odnětí svobody v horní polovině takto stanovené trestní sazby
odnětí svobody“ -/
def Range.upperHalf (r : Range) : Range := ⟨(r.lo + raise r.hi) / 2, raise r.hi⟩

/-- The arithmetic in whole months is exact for every range of the Code. -/
theorem upperHalf_exact : ∀ r ∈ ranges, 3 ∣ r.hi * 4 ∧ 2 ∣ (r.lo + raise r.hi) := by decide

/-- The raised range is never empty, starts no lower than the original one, and contains no
prison term above 26 years and 8 months. -/
theorem upperHalf_valid (r : Range) (h : r.Valid) :
    r.upperHalf.lo ≤ r.upperHalf.hi ∧ r.lo ≤ r.upperHalf.lo ∧ r.upperHalf.hi ≤ 26 * 12 + 8 := by
  simp only [Range.Valid, Range.upperHalf, raise, yr] at *; omega

/-- § 59(2) lets the raised limit exceed twenty years. That happens exactly for upper limits above 15 years.

Zdroj: 40/2009 § 59 odst. 2
Text: „Horní hranice trestní sazby trestu odnětí svobody může po zvýšení podle odstavce 1 převyšovat dvacet
let.“ -/
theorem raised_above_twenty_iff (hi : Nat) : yr 20 < raise hi ↔ yr 15 < hi := by
  simp only [raise, yr]; omega

/-- The raised range lies entirely above the ordinary one exactly when the lower limit is over
two thirds of the upper limit … -/
theorem upperHalf_jumps_iff (r : Range) (h3 : 3 ∣ r.hi) (h2 : 2 ∣ (r.lo + raise r.hi)) :
    r.hi < r.upperHalf.lo ↔ 2 * r.hi < 3 * r.lo := by
  simp only [Range.upperHalf, raise] at *; omega

/-- … and in the whole Code this is true only of 15 to 20 years (aggravated murder, treason, terror).
There the lowest term becomes 20 years and 10 months, above the maximum for a first offender. -/
theorem only_fifteen_to_twenty_jumps :
    (∀ r ∈ ranges, r.hi < r.upperHalf.lo ↔ r = ⟨yr 15, yr 20⟩) ∧
    (⟨yr 15, yr 20⟩ : Range).upperHalf = ⟨20 * 12 + 10, 26 * 12 + 8⟩ := by decide

/-- For 8 to 12 years the raised range starts exactly where the ordinary one ends. -/
example : (⟨yr 8, yr 12⟩ : Range).upperHalf = ⟨yr 12, yr 16⟩ := by decide

/-- Robbery (§ 173(1), 2 to 10 years) by a repeat offender: 7 years 8 months to 13 years 4 months. -/
example : (⟨yr 2, yr 10⟩ : Range).upperHalf = ⟨92, 160⟩ := by decide

/-- § 59 and § 108 together raise 20 years to 35 and a half. The thirty-year cap of § 59(2) and § 108(2)
speaks only of the exceptional sentence, so its words do not stop this.

Zdroj: 40/2009 § 108 odst. 2
Text: „Při ukládání výjimečného trestu odnětí svobody nad dvacet až do třiceti let nesmí horní hranice
převyšovat třicet let.“ -/
theorem both_raises_exceed_thirty_years : raise (raise (yr 20)) = 35 * 12 + 6 := by decide

/-! ## Several offences, § 43 -/

/-- The cap of § 43(1): the raised upper limit stays at twenty years.

Zdroj: 40/2009 § 43 odst. 1
Text: „horní hranice trestní sazby odnětí svobody však nesmí ani po tomto zvýšení převyšovat dvacet let“ -/
def raiseCapped (hi : Nat) : Nat := min (raise hi) (yr 20)

/-- The highest lower limit. Pomocná definice. -/
def maxLo : List Range → Nat
  | [] => 0
  | r :: rs => max r.lo (maxLo rs)

/-- The highest upper limit. Pomocná definice. -/
def maxHi : List Range → Nat
  | [] => 0
  | r :: rs => max r.hi (maxHi rs)

/-- The range for an aggregate sentence. `larger`: there is a "vícečinný souběh většího počtu trestných
činů" and the court uses the option to raise the limit.

Zdroj: 40/2009 § 43 odst. 1
Text: „uloží mu úhrnný trest podle toho ustanovení, které se vztahuje na trestný čin z nich nejpřísněji
trestný“

Zdroj: 40/2009 § 43 odst. 1
Text: „jde-li o vícečinný souběh většího počtu trestných činů, může soud pachateli uložit trest odnětí svobody
v rámci trestní sazby, jejíž horní hranice se zvyšuje o jednu třetinu“

Zdroj: 40/2009 § 43 odst. 1
Text: „Jsou-li dolní hranice trestních sazeb odnětí svobody různé, je dolní hranicí úhrnného trestu nejvyšší z
nich.“ -/
def aggregate (larger : Bool) (rs : List Range) : Range :=
  ⟨maxLo rs, if larger then raiseCapped (maxHi rs) else maxHi rs⟩

theorem maxLo_le_maxHi (rs : List Range) (h : ∀ r ∈ rs, r.Valid) :
    maxLo rs ≤ maxHi rs ∧ maxHi rs ≤ yr 20 := by
  induction rs with
  | nil => simp [maxLo, maxHi]
  | cons r rs ih =>
    have := ih fun x hx => h x (List.mem_cons_of_mem _ hx)
    have hr := h r List.mem_cons_self
    simp only [Range.Valid, maxLo, maxHi] at *; omega

theorem le_maxHi {r : Range} {rs : List Range} (h : r ∈ rs) : r.hi ≤ maxHi rs := by
  induction rs with
  | nil => cases h
  | cons a rs ih =>
    rcases List.mem_cons.mp h with h | h
    · subst h; simp only [maxHi]; omega
    · have := ih h; simp only [maxHi]; omega

/-- Taking the lower limit from one offence and the upper limit from another never gives an empty
range, the raised limit never passes twenty years, and no single offence would allow more. -/
theorem aggregate_valid (larger : Bool) (rs : List Range) (h : ∀ r ∈ rs, r.Valid) :
    (aggregate larger rs).Valid ∧ ∀ r ∈ rs, r.hi ≤ (aggregate larger rs).hi := by
  have h1 := maxLo_le_maxHi rs h
  have h2 : ∀ r ∈ rs, r.hi ≤ maxHi rs := fun r hr => le_maxHi hr
  cases larger <;> simp only [aggregate, Range.Valid, raiseCapped, raise, yr] at *
  · exact ⟨by simp; omega, by simpa using h2⟩
  · refine ⟨by simp; omega, fun r hr => ?_⟩
    have := h2 r hr; simp; omega

/-- The option to raise the limit is worth nothing if the gravest offence already allows twenty years. -/
theorem aggregate_raise_void_at_twenty : raiseCapped (yr 20) = yr 20 := by decide

/-- The option helps exactly below twenty years. -/
theorem aggregate_raise_helps_iff (hi : Nat) (h0 : 3 ≤ hi) (h : hi ≤ yr 20) :
    hi < raiseCapped hi ↔ hi < yr 20 := by
  simp only [raiseCapped, raise, yr] at *; omega

/-- Three frauds of 200 000 crowns: at most 6 years 8 months together, not 3 × 5 = 15 years. -/
example : aggregate true [⟨12, 60⟩, ⟨12, 60⟩, ⟨12, 60⟩] = ⟨12, 80⟩ := by decide

/-- If a repeat offender is sentenced for several crimes, the result depends on the order of § 43 and
§ 59, and the Code gives no order. The two orders differ exactly from an upper limit of twelve years
(among the limits used in the Code). -/
theorem order_of_raises_matters :
    ∀ r ∈ ranges, raiseCapped (raise r.hi) ≠ raise (raiseCapped r.hi) ↔ yr 12 ≤ r.hi := by decide

/-- Upper limit 12 years: 20 years if § 59 goes first, 21 years 4 months if § 43 does. -/
example : raiseCapped (raise (yr 12)) = yr 20 ∧ raise (raiseCapped (yr 12)) = 21 * 12 + 4 := by decide

/-- A cumulative sentence (souhrnný trest) uses the range of § 43(1) and may not be milder than the
earlier one.

Zdroj: 40/2009 § 43 odst. 2
Text: „Souhrnný trest nesmí být mírnější než trest uložený rozsudkem dřívějším.“ -/
def CumulativeAllowed (r : Range) (earlier term : Nat) : Prop := r.lo ≤ term ∧ term ≤ r.hi ∧ earlier ≤ term

/-- A cumulative sentence is possible exactly if the earlier sentence is not above the upper limit. After an
earlier sentence of over twenty years under § 59 or § 108, no sentence within the cap of § 43(1) satisfies
§ 43(2), unless § 59 or § 108 is applied again. -/
theorem cumulative_possible_iff (r : Range) (h : r.Valid) (earlier : Nat) :
    (∃ term, CumulativeAllowed r earlier term) ↔ earlier ≤ r.hi := by
  constructor
  · rintro ⟨t, h1, h2, h3⟩; omega
  · intro h'; exact ⟨r.hi, h.1, Nat.le_refl _, h'⟩

/-! ## Reduction below the lower limit, § 58 -/

/-- The lowest term after a reduction under § 58(1) to (4). Reductions under § 40(2) and § 58(6) to (9)
are not bound by it.

Zdroj: 40/2009 § 58 odst. 5 písm. a)
Text: „pod pět let, činí-li dolní hranice trestní sazby odnětí svobody alespoň dvanáct let“

Zdroj: 40/2009 § 58 odst. 5 písm. b)
Text: „pod tři léta, činí-li dolní hranice trestní sazby odnětí svobody alespoň osm let“

Zdroj: 40/2009 § 58 odst. 5 písm. c)
Text: „pod jeden rok, činí-li dolní hranice trestní sazby odnětí svobody alespoň pět let“ -/
def reducedFloor (lo : Nat) : Nat :=
  if yr 12 ≤ lo then yr 5 else if yr 8 ≤ lo then yr 3 else if yr 5 ≤ lo then yr 1 else 0

/-- The reduction always lowers a positive lower limit, and a graver offence never has a lower floor. -/
theorem reducedFloor_lt (lo : Nat) (h : 0 < lo) : reducedFloor lo < lo := by
  unfold reducedFloor yr; repeat' split
  all_goals omega

theorem reducedFloor_mono {a b : Nat} (h : a ≤ b) : reducedFloor a ≤ reducedFloor b := by
  unfold reducedFloor yr; repeat' split
  all_goals omega

/-! ## Suspended sentence, § 81 to § 83 -/

/-- Only terms up to three years can be suspended.

Zdroj: 40/2009 § 81 odst. 1
Text: „Soud může podmíněně odložit výkon trestu odnětí svobody nepřevyšujícího tři léta“ -/
def Suspendable (term : Nat) : Prop := term ≤ yr 3

/-- Within the statutory range a suspended sentence is open up to a lower limit of three years. -/
theorem suspendable_in_range_iff (r : Range) (h : r.Valid) :
    (∃ t, r.lo ≤ t ∧ t ≤ r.hi ∧ Suspendable t) ↔ r.lo ≤ yr 3 := by
  constructor
  · rintro ⟨t, h1, _, h3⟩; exact Nat.le_trans h1 h3
  · intro h'; exact ⟨r.lo, Nat.le_refl _, h.1, h'⟩

/-- With a reduction under § 58(1) to (4), e.g. after a plea of guilt, it is open for every offence with
a lower limit below twelve years. The limit is hit exactly: the floor for 8 to 12 years is three years. -/
theorem suspendable_after_reduction_iff (r : Range) (h : r.Valid) :
    (∃ t, reducedFloor r.lo ≤ t ∧ t ≤ r.hi ∧ Suspendable t) ↔ r.lo < yr 12 := by
  simp only [Range.Valid, Suspendable, reducedFloor, yr] at *
  constructor
  · rintro ⟨t, h1, h2, h3⟩
    split at h1 <;> omega
  · intro h'
    refine ⟨if 96 ≤ r.lo then 36 else if 60 ≤ r.lo then 12 else 0, ?_, ?_, ?_⟩ <;>
      repeat' split
    all_goals omega

/-- So the text does not rule out a suspended sentence for murder under § 140(1) (10 to 18 years), but does
for premeditated murder under § 140(2) (12 to 20 years).

Zdroj: 40/2009 § 140 odst. 1
Text: „Kdo jiného úmyslně usmrtí, bude potrestán odnětím svobody na deset až osmnáct let.“

Zdroj: 40/2009 § 140 odst. 2
Text: „bude potrestán odnětím svobody na dvanáct až dvacet let“ -/
theorem murder_suspension :
    (∃ t, reducedFloor (yr 10) ≤ t ∧ t ≤ yr 18 ∧ Suspendable t) ∧
    ¬ ∃ t, reducedFloor (yr 12) ≤ t ∧ t ≤ yr 20 ∧ Suspendable t :=
  ⟨(suspendable_after_reduction_iff ⟨yr 10, yr 18⟩ (by decide)).mpr (by decide),
   fun h => absurd ((suspendable_after_reduction_iff ⟨yr 12, yr 20⟩ (by decide)).mp h) (by decide)⟩

/-- The probation period: one to five years, not shorter than the suspended term.

Zdroj: 40/2009 § 82 odst. 1
Text: „Při podmíněném odsouzení stanoví soud zkušební dobu na jeden rok až pět let, nikoliv však na dobu
kratší, než je délka podmíněně odloženého trestu odnětí svobody“ -/
def Probation (term period : Nat) : Prop := yr 1 ≤ period ∧ period ≤ yr 5 ∧ term ≤ period

/-- For every suspendable term there is a lawful probation period; the court always has at least two
years to choose from (`p` and `p + 24` are both lawful). -/
theorem probation_exists (term : Nat) (h : Suspendable term) :
    ∃ p, Probation term p ∧ Probation term (p + 24) := by
  refine ⟨max 12 term, ?_⟩
  simp only [Suspendable, Probation, yr] at *; omega

/-- An extension under § 83(1)(b): at most two years more, never past five years in total.

Zdroj: 40/2009 § 83 odst. 1 písm. b)
Text: „přiměřeně prodloužit zkušební dobu, ne však o více než dvě léta, přičemž nesmí překročit horní hranici
zkušební doby stanovené v § 82 odst. 1“ -/
def longestExtension (period : Nat) : Nat := min (period + yr 2) (yr 5) - period

/-- A probation period set at five years cannot be extended; up to three years the full two are available. -/
theorem extension_cliff (p : Nat) (h : p ≤ yr 5) :
    (longestExtension p = 0 ↔ p = yr 5) ∧ (longestExtension p = yr 2 ↔ p ≤ yr 3) := by
  simp only [longestExtension, yr] at *; omega

/-! ## Fines, community service and house arrest, and what they turn into -/

/-- An upper limit in days: a year counts 365, a month 30.

Zdroj: 40/2009 § 68 odst. 6
Text: „v případech, kdy je stanovena v měsících, rozumí součin počtu měsíců a čísla 30, a v případech, kdy je
stanovena v letech, součin počtu let a čísla 365“ -/
def limitDays (months : Nat) : Nat := if months % 12 = 0 then months / 12 * 365 else months * 30

/-- A fine of `rates` daily rates of `czk` crowns next to `prison` days of imprisonment.

Zdroj: 40/2009 § 68 odst. 1
Text: „Peněžitý trest se ukládá v denních sazbách a činí nejméně 20 denních sazeb a nejvíce tolik denních
sazeb, kolik odpovídá horní hranici trestní sazby trestu odnětí svobody stanovené ve dnech za pachatelem
spáchaný trestný čin.“

Zdroj: 40/2009 § 68 odst. 2
Text: „Denní sazba činí nejméně 100 Kč a nejvíce 50 000 Kč.“

Zdroj: 40/2009 § 68 odst. 3
Text: „Počet denních sazeb nesmí však ani spolu s uloženým trestem odnětí svobody a náhradním trestem odnětí
svobody za trest domácího vězení přesahovat horní hranici trestní sazby trestu odnětí svobody.“ -/
def FineAllowed (hi prison rates czk : Nat) : Prop :=
  20 ≤ rates ∧ rates + prison ≤ limitDays hi ∧ 100 ≤ czk ∧ czk ≤ 50000

/-- A fine fits next to a prison term exactly if twenty days remain below the upper limit. The maximum
prison term therefore excludes any fine. -/
theorem fine_beside_prison_iff (hi prison : Nat) :
    (∃ rates czk, FineAllowed hi prison rates czk) ↔ prison + 20 ≤ limitDays hi := by
  constructor
  · rintro ⟨r, c, h1, h2, _⟩; omega
  · intro h; exact ⟨20, 100, by omega, by omega, by omega, by omega⟩

/-- An unpaid daily rate becomes one day in prison.

Zdroj: 40/2009 § 69 odst. 2
Text: „každá zcela nezaplacená částka odpovídající jedné denní sazbě se počítá za jeden den odnětí svobody“ -/
def fineToPrison (unpaidRates : Nat) : Nat := unpaidRates

/-- Even if nothing is paid, prison and converted fine together stay within the upper limit. -/
theorem converted_fine_within_limit (hi prison rates czk unpaid : Nat)
    (h : FineAllowed hi prison rates czk) (hu : unpaid ≤ rates) :
    prison + fineToPrison unpaid ≤ limitDays hi := by
  simp only [FineAllowed, fineToPrison] at *; omega

/-- The largest fine for an offence with the upper limit `hi`. Pomocná definice. -/
def maxFine (hi : Nat) : Nat := limitDays hi * 50000

/-- Fines run from 2 000 crowns to the limit given by the offence. -/
theorem fine_amount (hi prison rates czk : Nat) (h : FineAllowed hi prison rates czk) :
    2000 ≤ rates * czk ∧ rates * czk ≤ maxFine hi := by
  obtain ⟨h1, h2, h3, h4⟩ := h
  constructor
  · exact Nat.mul_le_mul (m₁ := 100) h1 h3
  · exact Nat.mul_le_mul (by omega) h4

/-- Two years: at most 36.5 million crowns; ten years: 182.5 million; twenty years: 365 million. -/
example : maxFine (yr 2) = 36500000 ∧ maxFine (yr 10) = 182500000 ∧ maxFine (yr 20) = 365000000 := by decide

/-- Community service: 50 to 300 hours.

Zdroj: 40/2009 § 63 odst. 1
Text: „Trest obecně prospěšných prací může soud uložit ve výměře od 50 do 300 hodin.“ -/
def ServiceHours (h : Nat) : Prop := 50 ≤ h ∧ h ≤ 300

/-- Days in prison for the unserved minutes: every begun hour counts as a day.

Zdroj: 40/2009 § 65 odst. 3
Text: „každá i jen započatá hodina nevykonaného trestu obecně prospěšných prací se počítá za jeden den odnětí
svobody“ -/
def serviceToPrison (unservedMinutes : Nat) : Nat := (unservedMinutes + 59) / 60

/-- One missing minute costs a day, one missing hour too. -/
example : serviceToPrison 0 = 0 ∧ serviceToPrison 1 = 1 ∧ serviceToPrison 60 = 1 ∧ serviceToPrison 61 = 2 := by
  decide

/-- **No cap.** § 65(3) does not limit the converted term by the range of the offence, as § 61(1) does for
house arrest and § 68(3) for fines. Among the ranges of the Code the limit can be exceeded exactly
where the upper limit is six months: over 180 hours unserved give more prison than the offence allows. -/
theorem converted_service_exceeds_limit :
    (∀ r ∈ ranges, limitDays r.hi < serviceToPrison (300 * 60) ↔ r.hi = 6) ∧
    ∀ h, limitDays 6 < serviceToPrison (h * 60) ↔ 180 < h := by
  refine ⟨by decide, fun h => ?_⟩
  have : limitDays 6 = 180 := by decide
  rw [this, serviceToPrison]; omega

/-- The offence of growing cannabis for own use allows six months; 300 hours turn into 300 days.

Zdroj: 40/2009 § 285 odst. 1
Text: „Kdo neoprávněně pro vlastní potřebu pěstuje, sklízí nebo zpracovává více než 5 rostlin z rodu konopí,
nejde-li o rostlinu konopí obsahující nejvýše 1 % látek ze skupiny tetrahydrokanabinolů, bude potrestán
odnětím svobody až na šest měsíců“ -/
example : ServiceHours 300 ∧ serviceToPrison (300 * 60) = 300 ∧ limitDays 6 = 180 := by
  simp [ServiceHours, serviceToPrison, limitDays]

/-- The longest substitute term for house arrest: one year, never above the upper limit of the offence;
half of it if the offender failed after serving half of the house arrest.

Zdroj: 40/2009 § 61 odst. 1
Text: „náhradní trest odnětí svobody až na jeden rok; náhradní trest odnětí svobody nesmí přesahovat horní
hranici trestní sazby trestu odnětí svobody“

Zdroj: 40/2009 § 61 odst. 2
Text: „soud délku náhradního trestu odnětí svobody stanovenou podle odstavce 1 zkrátí na polovinu“ -/
def maxHouseArrestSubstitute (hi : Nat) (halfServed : Bool) : Nat :=
  if halfServed then min (yr 1) hi / 2 else min (yr 1) hi

theorem house_arrest_substitute_within_limit (hi : Nat) (b : Bool) :
    maxHouseArrestSubstitute hi b ≤ hi ∧ maxHouseArrestSubstitute hi b ≤ yr 1 := by
  cases b <;> simp only [maxHouseArrestSubstitute, yr] <;> simp <;> omega

/-! ## Which penalties exclude each other, § 53(1) -/

/-- The penalties named in the third sentence of § 53(1). Pomocná definice. -/
inductive Penalty | prison | houseArrest | service | allProperty | fine | residenceBan | expulsion
deriving DecidableEq, Repr

/-- Pairs of penalties that may not be imposed together.

Zdroj: 40/2009 § 53 odst. 1
Text: „Nelze však uložit domácí vězení vedle odnětí svobody a obecně prospěšných prací, obecně prospěšné práce
vedle odnětí svobody, peněžitý trest vedle propadnutí celého majetku a zákaz pobytu vedle vyhoštění.“ -/
def excludes : Penalty → Penalty → Bool
  | .houseArrest, .prison | .prison, .houseArrest | .houseArrest, .service | .service, .houseArrest
  | .service, .prison | .prison, .service | .fine, .allProperty | .allProperty, .fine
  | .residenceBan, .expulsion | .expulsion, .residenceBan => true
  | _, _ => false

/-- The seven penalties named there split into three groups (prison, house arrest, service; fine,
forfeiture of all property; residence ban, expulsion), of which one can be chosen each: two
penalties exclude each other iff they are different members of the same group. -/
theorem excludes_iff_same_group :
    let group : Penalty → Nat := fun
      | .prison | .houseArrest | .service => 0
      | .fine | .allProperty => 1
      | .residenceBan | .expulsion => 2
    ∀ a b, excludes a b = true ↔ a ≠ b ∧ group a = group b := by
  intro group a b; cases a <;> cases b <;> simp [excludes, group]

/-! ## Limitation of prosecution, § 34, and of execution, § 94 -/

/-- Years after which prosecution is barred. `thirty`: the Code allows an exceptional sentence, or the
offence is murder or was committed in a privatisation project.

Zdroj: 40/2009 § 34 odst. 1 písm. a)
Text: „třicet let, jde-li o trestný čin, za který trestní zákon dovoluje uložení výjimečného trestu, trestný
čin vraždy (§ 140)“

Zdroj: 40/2009 § 34 odst. 1 písm. b)
Text: „patnáct let, činí-li horní hranice trestní sazby odnětí svobody nejméně deset let“

Zdroj: 40/2009 § 34 odst. 1 písm. c)
Text: „deset let, činí-li horní hranice trestní sazby odnětí svobody nejméně pět let“

Zdroj: 40/2009 § 34 odst. 1 písm. d)
Text: „pět let, činí-li horní hranice trestní sazby odnětí svobody nejméně tři léta“

Zdroj: 40/2009 § 34 odst. 1 písm. e)
Text: „tři léta u ostatních trestných činů“ -/
def prosecutionLimit (thirty : Bool) (hi : Nat) : Nat :=
  if thirty then 30 else if yr 10 ≤ hi then 15 else if yr 5 ≤ hi then 10 else if yr 3 ≤ hi then 5 else 3

/-- A graver offence is never barred sooner. -/
theorem prosecutionLimit_mono {a b : Bool} {h h' : Nat} (hab : a = true → b = true) (hh : h ≤ h') :
    prosecutionLimit a h ≤ prosecutionLimit b h' := by
  unfold prosecutionLimit yr
  cases a <;> cases b <;> simp at hab ⊢ <;> repeat' split
  all_goals omega

/-- The period at least covers the maximum sentence exactly for upper limits up to 15 years. Above that,
unless letter a) applies, an offence is barred sooner than its longest sentence would end: robbery
causing death (§ 173(4), 10 to 18 years) after 15 years. -/
theorem prosecutionLimit_covers_sentence_iff (hi : Nat) :
    hi ≤ yr (prosecutionLimit false hi) ↔ hi ≤ yr 15 := by
  simp only [prosecutionLimit, yr]; repeat' split
  all_goals simp_all
  all_goals omega

/-- By the amount of a fraud: 3 years, from 100 000 crowns 10 years, from 10 000 000 crowns 15 years.
The step at 1 000 000 changes the range and the class but not the period. -/
theorem fraud_limitation (czk : Nat) (r : Range) (h : fraudRange czk = some r) :
    prosecutionLimit false r.hi = if czk < 100000 then 3 else if czk < 10000000 then 10 else 15 := by
  rw [fraudRange_eq] at h
  repeat' split at h
  all_goals first | contradiction | (injection h with h; subst h; simp only [prosecutionLimit, yr])
  all_goals repeat' split
  all_goals first | rfl | (exfalso; omega) | simp_all

/-- What was imposed. An "exceptional" sentence is over 20 up to 30 years, or life (§ 54). Pomocná definice. -/
inductive Sentence
  | exceptional
  | prison (months : Nat)
  | other

/-- Years after which a sentence can no longer be carried out.

Zdroj: 40/2009 § 94 odst. 1 písm. a)
Text: „třicet let, jde-li o odsouzení k výjimečnému trestu“

Zdroj: 40/2009 § 94 odst. 1 písm. b)
Text: „dvacet let, jde-li o odsouzení k trestu odnětí svobody převyšujícímu deset let“

Zdroj: 40/2009 § 94 odst. 1 písm. c)
Text: „deset let, jde-li o odsouzení k trestu odnětí svobody nejméně na pět let“

Zdroj: 40/2009 § 94 odst. 1 písm. d)
Text: „pět let při odsouzení k jinému trestu“ -/
def executionLimit : Sentence → Nat
  | .exceptional => 30
  | .prison m => if yr 10 < m then 20 else if yr 5 ≤ m then 10 else 5
  | .other => 5

/-- Unlike prosecution, execution is never barred sooner than the sentence itself lasts, up to twenty years.
Longer ordinary sentences (§ 59, § 108) break this. -/
theorem executionLimit_covers_sentence_iff (m : Nat) :
    m ≤ yr (executionLimit (.prison m)) ↔ m ≤ yr 20 := by
  simp only [executionLimit, yr]; repeat' split
  all_goals omega

theorem executionLimit_mono {a b : Nat} (h : a ≤ b) :
    executionLimit (.prison a) ≤ executionLimit (.prison b) := by
  simp only [executionLimit, yr]; repeat' split
  all_goals omega

/-- Exactly ten years: 10; one month more: 20. For prosecution the ten years are already in the upper class. -/
example : executionLimit (.prison 120) = 10 ∧ executionLimit (.prison 121) = 20 ∧
    prosecutionLimit false 120 = 15 ∧ prosecutionLimit false 119 = 10 := by decide

/-- The same term of 25 years: 30 years if it counts as exceptional, 20 years if it was imposed under
§ 59 or § 108. § 54(1) defines every term over 20 up to 30 years as exceptional, § 55(1) lists both
separately.

Zdroj: 40/2009 § 54 odst. 1
Text: „Výjimečným trestem se rozumí jednak trest odnětí svobody nad dvacet až do třiceti let, jednak trest
odnětí svobody na doživotí.“

Zdroj: 40/2009 § 55 odst. 1
Text: „jestliže nejde o mimořádné zvýšení trestu odnětí svobody (§ 59), ukládání trestu odnětí svobody
pachateli trestného činu spáchaného ve prospěch organizované zločinecké skupiny (§ 108) nebo o výjimečný trest
(§ 54)“ -/
theorem same_term_two_limits :
    executionLimit .exceptional = 30 ∧ executionLimit (.prison (yr 25)) = 20 := by decide

/-! ## Conditional release, § 88(2) -/

/-- The part to be served. Pomocná definice. -/
inductive ReleaseGroup | third | half | twoThirds
deriving DecidableEq, Repr

/-- Months to serve before release is possible, rounded up to whole months.

Zdroj: 40/2009 § 88 odst. 2 písm. a)
Text: „polovina uloženého“

Zdroj: 40/2009 § 88 odst. 2 písm. b)
Text: „třetina uloženého“

Zdroj: 40/2009 § 88 odst. 2 písm. c)
Text: „dvě třetiny uloženého“ -/
def toServe : ReleaseGroup → Nat → Nat
  | .third, m => (m + 2) / 3
  | .half, m => (m + 1) / 2
  | .twoThirds, m => (2 * m + 2) / 3

/-- A life sentence.

Zdroj: 40/2009 § 88 odst. 2 písm. d)
Text: „dvacet let, jde-li o pachatele odsouzeného k trestu odnětí svobody na doživotí“ -/
def toServeLife : Nat := yr 20

/-- The groups are ordered as expected, and all end before the sentence does. -/
theorem toServe_order (m : Nat) :
    toServe .third m ≤ toServe .half m ∧ toServe .half m ≤ toServe .twoThirds m ∧
    toServe .twoThirds m ≤ m := by
  simp only [toServe]; omega

/-- An exceptional sentence of 30 years and a life sentence allow release after the same 20 years. -/
theorem thirty_years_equals_life : toServe .twoThirds (yr 30) = toServeLife := by decide

/-- The provisions of the drug offences for which § 88(2)(c) demands two thirds: section and subsection.

Zdroj: 40/2009 § 88 odst. 2 písm. c)
Text: „neoprávněné výroby a jiného nakládání s omamnými nebo psychotropními látkami, s rostlinami nebo houbami
je obsahujícími nebo s jedy podle § 283 odst. 4“ -/
def drugProvisionsTwoThirds : List (String × Nat) := [("283", 4)]

/-- An offender not in the list and not entitled to a third serves a half (§ 283 and § 283a stand in
title VII of the special part, which excludes the third for the gravest class). Pomocná definice. -/
def drugReleaseGroup (sec : String) (sub : Nat) : ReleaseGroup :=
  if (sec, sub) ∈ drugProvisionsTwoThirds then .twoThirds else .half

/-- **Omission.** § 283(4) and the new § 283a(8) punish the same result (a death) with the same 8 to 18
years, but only the first is in the list: for 18 years, release is possible after 12 years or after 9.

Zdroj: 40/2009 § 283 odst. 4
Text: „Odnětím svobody na osm až osmnáct let nebo propadnutím majetku bude pachatel potrestán“

Zdroj: 40/2009 § 283a odst. 8
Text: „Odnětím svobody na osm až osmnáct let nebo propadnutím majetku bude pachatel potrestán“ -/
theorem release_list_misses_cannabis :
    toServe (drugReleaseGroup "283" 4) (yr 18) = yr 12 ∧
    toServe (drugReleaseGroup "283a" 8) (yr 18) = yr 9 := by decide

/-! ## Trade in drugs (§ 283) and in cannabis (§ 283a, new since 2026) -/

/-- How much; each degree includes the ones before. The amounts are not in the Code. Pomocná definice. -/
inductive Scale | any | aboveSmall | larger | considerable | great
deriving DecidableEq, Repr

/-- To whom the drug was given; a child is a person under 18 (§ 126). Pomocná definice. -/
inductive Victim | noChild | child15to17 | under15
deriving DecidableEq, Repr

/-- What the act caused. Pomocná definice. -/
inductive Harm | noHarm | serious | severalOrDeath
deriving DecidableEq, Repr

/-- Intended gain. Pomocná definice. -/
inductive Gain | noGain | considerable | great
deriving DecidableEq, Repr

/-- The degrees as numbers. Pomocná definice. -/
def Scale.n : Scale → Nat | .any => 0 | .aboveSmall => 1 | .larger => 2 | .considerable => 3 | .great => 4

/-- The facts § 283 and § 283a ask about. Pomocná definice. -/
structure Deal where
  scale : Scale
  victim : Victim
  harm : Harm
  gain : Gain
  /-- member of an organised group -/
  group : Bool
  /-- convicted or punished for such an act in the last three years -/
  again : Bool
  /-- with an organised group active in several states -/
  international : Bool
deriving DecidableEq, Repr

/-- The strictest range of § 283 that fits.

Zdroj: 40/2009 § 283 odst. 1
Text: „bude potrestán odnětím svobody na jeden rok až pět let“

Zdroj: 40/2009 § 283 odst. 2
Text: „Odnětím svobody na dvě léta až deset let nebo propadnutím majetku bude pachatel potrestán, spáchá-li
čin uvedený v odstavci 1“

Zdroj: 40/2009 § 283 odst. 2 písm. c)
Text: „ve značném rozsahu“

Zdroj: 40/2009 § 283 odst. 2 písm. d)
Text: „ve větším rozsahu vůči dítěti nebo v množství větším než malém vůči dítěti mladšímu patnácti let“

Zdroj: 40/2009 § 283 odst. 3
Text: „Odnětím svobody na pět až dvanáct let nebo propadnutím majetku bude pachatel potrestán“

Zdroj: 40/2009 § 283 odst. 3 písm. d)
Text: „spáchá-li takový čin ve větším rozsahu vůči dítěti mladšímu patnácti let“

Zdroj: 40/2009 § 283 odst. 4 písm. c)
Text: „spáchá-li takový čin ve spojení s organizovanou skupinou působící ve více státech“ -/
def drugRange (d : Deal) : Range :=
  if d.harm = .severalOrDeath ∨ d.gain = .great ∨ d.international then ⟨yr 8, yr 18⟩
  else if d.harm = .serious ∨ d.gain = .considerable ∨ 4 ≤ d.scale.n ∨ (2 ≤ d.scale.n ∧ d.victim = .under15) then
    ⟨yr 5, yr 12⟩
  else if d.group ∨ d.again ∨ 3 ≤ d.scale.n ∨ (2 ≤ d.scale.n ∧ d.victim ≠ .noChild) ∨
      (1 ≤ d.scale.n ∧ d.victim = .under15) then ⟨yr 2, yr 10⟩
  else ⟨yr 1, yr 5⟩

/-- The two readings of § 283a(6)(a), "ve větším rozsahu vůči dítěti nebo vůči dítěti mladšímu patnácti
let": `anyAmount` takes "vůči dítěti mladšímu patnácti let" alone, `largerOnly` ties both to "ve větším
rozsahu". Pomocná definice. -/
inductive Reading | anyAmount | largerOnly
deriving DecidableEq, Repr

/-- The strictest range of § 283a that fits.

Zdroj: 40/2009 § 283a odst. 1
Text: „bude potrestán odnětím svobody až na jeden rok“

Zdroj: 40/2009 § 283a odst. 2
Text: „Odnětím svobody až na dvě léta bude pachatel potrestán, spáchá-li čin uvedený v odstavci 1 ve větším
rozsahu.“

Zdroj: 40/2009 § 283a odst. 3
Text: „Odnětím svobody až na tři léta bude pachatel potrestán, spáchá-li čin uvedený v odstavci 1“

Zdroj: 40/2009 § 283a odst. 4
Text: „Odnětím svobody až na pět let bude pachatel potrestán, spáchá-li čin uvedený v odstavci 1“

Zdroj: 40/2009 § 283a odst. 5
Text: „Odnětím svobody na dvě léta až osm let nebo propadnutím majetku bude pachatel potrestán, spáchá-li čin
uvedený v odstavci 1“

Zdroj: 40/2009 § 283a odst. 6
Text: „Odnětím svobody na pět až deset let nebo propadnutím majetku bude pachatel potrestán, spáchá-li čin
uvedený v odstavci 1“

Zdroj: 40/2009 § 283a odst. 6 písm. a)
Text: „ve větším rozsahu vůči dítěti nebo vůči dítěti mladšímu patnácti let“

Zdroj: 40/2009 § 283a odst. 7
Text: „Odnětím svobody na pět až dvanáct let nebo propadnutím majetku bude pachatel potrestán“

Zdroj: 40/2009 § 283a odst. 7 písm. b)
Text: „spáchá-li takový čin ve větším rozsahu vůči dítěti mladšímu patnácti let“

Zdroj: 40/2009 § 283a odst. 8 písm. b)
Text: „spáchá-li čin uvedený v odstavci 1 ve spojení s organizovanou skupinou působící ve více státech v
úmyslu získat značný prospěch pro sebe nebo pro jiného“ -/
def cannabisRange (rd : Reading) (d : Deal) : Range :=
  if d.harm = .severalOrDeath ∨ (d.international ∧ d.gain ≠ .noGain) then ⟨yr 8, yr 18⟩
  else if d.harm = .serious ∨ (2 ≤ d.scale.n ∧ d.victim = .under15) then ⟨yr 5, yr 12⟩
  else if (2 ≤ d.scale.n ∧ d.victim ≠ .noChild) ∨ (rd = .anyAmount ∧ d.victim = .under15) ∨ d.gain = .great then
    ⟨yr 5, yr 10⟩
  else if d.gain = .considerable ∨ d.international then ⟨yr 2, yr 8⟩
  else if 4 ≤ d.scale.n ∨ d.victim ≠ .noChild then ⟨0, yr 5⟩
  else if d.group ∨ d.again ∨ 3 ≤ d.scale.n then ⟨0, yr 3⟩
  else if 2 ≤ d.scale.n then ⟨0, yr 2⟩
  else ⟨0, yr 1⟩

/-- **Inversion.** § 283a is meant as the milder rule, yet there are deals for which its lower limit is
higher than that of § 283 for the same deal with any other drug. This describes all of them:
no harm, gain or international group, and either a child of 15 to 17 with a "larger" or "considerable"
scale, or (reading `anyAmount`) a child under 15 with less than a "larger" scale. -/
theorem cannabis_stricter_iff (rd : Reading) (d : Deal) :
    (drugRange d).lo < (cannabisRange rd d).lo ↔
      d.harm = .noHarm ∧ d.gain = .noGain ∧ d.international = false ∧
      ((d.victim = .child15to17 ∧ (d.scale = .larger ∨ d.scale = .considerable)) ∨
       (rd = .anyAmount ∧ d.victim = .under15 ∧ (d.scale = .any ∨ d.scale = .aboveSmall))) := by
  rcases d with ⟨s, v, h, g, gr, ag, i⟩
  cases rd <;> cases s <;> cases v <;> cases h <;> cases g <;> cases gr <;> cases ag <;> cases i <;> decide +kernel

/-- Sold to a child of 16 on a "larger" scale: methamphetamine 2 to 10 years, cannabis 5 to 10. With
cannabis the suspended sentence is then closed unless § 58 applies. -/
theorem cannabis_to_child_example (rd : Reading) :
    let d : Deal := ⟨.larger, .child15to17, .noHarm, .noGain, false, false, false⟩
    drugRange d = ⟨yr 2, yr 10⟩ ∧ cannabisRange rd d = ⟨yr 5, yr 10⟩ := by
  cases rd <;> decide

/-- A small amount given to a child under 15: 1 to 5 years for any other drug, 5 to 10 years for cannabis
under the reading `anyAmount`, up to 5 years under the other. -/
theorem cannabis_small_amount_under15 :
    let d : Deal := ⟨.any, .under15, .noHarm, .noGain, false, false, false⟩
    drugRange d = ⟨yr 1, yr 5⟩ ∧ cannabisRange .anyAmount d = ⟨yr 5, yr 10⟩ ∧
    cannabisRange .largerOnly d = ⟨0, yr 5⟩ := by decide

/-- § 283a(6)(a) without its second alternative. Pomocná definice. -/
def cannabisRangeWithoutAlternative (d : Deal) : Range :=
  if d.harm = .severalOrDeath ∨ (d.international ∧ d.gain ≠ .noGain) then ⟨yr 8, yr 18⟩
  else if d.harm = .serious ∨ (2 ≤ d.scale.n ∧ d.victim = .under15) then ⟨yr 5, yr 12⟩
  else if (2 ≤ d.scale.n ∧ d.victim = .child15to17) ∨ d.gain = .great then ⟨yr 5, yr 10⟩
  else if d.gain = .considerable ∨ d.international then ⟨yr 2, yr 8⟩
  else if 4 ≤ d.scale.n ∨ d.victim ≠ .noChild then ⟨0, yr 5⟩
  else if d.group ∨ d.again ∨ 3 ≤ d.scale.n then ⟨0, yr 3⟩
  else if 2 ≤ d.scale.n then ⟨0, yr 2⟩
  else ⟨0, yr 1⟩

/-- Under the other reading the words "nebo vůči dítěti mladšímu patnácti let" do nothing: letter (7)(b)
covers the same case with a stricter range. So one reading inverts the scale of penalties, the other
leaves part of the text without effect. -/
theorem second_alternative_void (d : Deal) :
    cannabisRange .largerOnly d = cannabisRangeWithoutAlternative d := by
  rcases d with ⟨s, v, h, g, gr, ag, i⟩
  cases s <;> cases v <;> cases h <;> cases g <;> cases gr <;> cases ag <;> cases i <;> decide +kernel

/-- Trade in cannabis on a "great" scale among adults, without intended considerable gain, stays a
"přečin"; for other drugs it is in the gravest class. -/
theorem great_scale_classes (rd : Reading) :
    let d : Deal := ⟨.great, .noChild, .noHarm, .noGain, false, false, false⟩
    Offence.classify ⟨cannabisRange rd d, .intent⟩ = .precin ∧
    Offence.classify ⟨drugRange d, .intent⟩ = .zvlastZavazny := by
  cases rd <;> decide

/-! ## Cannabis for own use, § 285 -/

/-- Level by a limit and its tenfold and hundredfold: 0 not covered by § 285, 1 up to six months, 2 up to three
years, 3 six months to five years. "Větším než" excludes the limit itself. Pomocná definice. -/
def level (limit amount : Nat) : Nat :=
  if limit * 100 < amount then 3 else if limit * 10 < amount then 2 else if limit < amount then 1 else 0

/-- Growing plants and keeping cannabis at home and elsewhere, in grams.

Zdroj: 40/2009 § 285 odst. 1
Text: „více než 5 rostlin z rodu konopí“

Zdroj: 40/2009 § 285 odst. 2 písm. a)
Text: „v celkovém množství větším než 200 g ve svém obydlí“

Zdroj: 40/2009 § 285 odst. 2 písm. b)
Text: „v celkovém množství větším než 50 g mimo své obydlí“

Zdroj: 40/2009 § 285 odst. 4 písm. a)
Text: „spáchá-li čin uvedený v odstavci 1 v množství větším než 50 rostlin“

Zdroj: 40/2009 § 285 odst. 4 písm. b)
Text: „spáchá-li čin uvedený v odstavci 2 písm. a) v celkovém množství větším než 2 000 g“

Zdroj: 40/2009 § 285 odst. 4 písm. c)
Text: „spáchá-li čin uvedený v odstavci 2 písm. b) v celkovém množství větším než 500 g“

Zdroj: 40/2009 § 285 odst. 5 písm. a)
Text: „spáchá-li čin uvedený v odstavci 1 v množství větším než 500 rostlin“

Zdroj: 40/2009 § 285 odst. 5 písm. b)
Text: „spáchá-li čin uvedený v odstavci 2 písm. a) v celkovém množství větším než 20 000 g“

Zdroj: 40/2009 § 285 odst. 5 písm. c)
Text: „spáchá-li čin uvedený v odstavci 2 písm. b) v celkovém množství větším než 5 000 g“ -/
def ownUseLevel (plants home outside : Nat) : Nat :=
  max (level 5 plants) (max (level 200 home) (level 50 outside))

theorem level_mono (l : Nat) {a b : Nat} (h : a ≤ b) : level l a ≤ level l b := by
  unfold level; repeat' split
  all_goals omega

/-- § 285 does not apply exactly up to 5 plants, 200 g at home and 50 g elsewhere, all at once. -/
theorem ownUse_free_iff (p h o : Nat) : ownUseLevel p h o = 0 ↔ p ≤ 5 ∧ h ≤ 200 ∧ o ≤ 50 := by
  have key : ∀ l a, level l a = 0 ↔ a ≤ l := by
    intro l a; unfold level; repeat' split
    all_goals simp
    all_goals omega
  simp only [ownUseLevel, Nat.max_eq_zero_iff, key]

/-- The places are not added up: 2 000 g at home and 500 g elsewhere stay on the lowest level, 501 g
elsewhere alone does not. -/
example : ownUseLevel 0 2000 500 = 1 ∧ ownUseLevel 0 0 501 = 2 ∧ ownUseLevel 6 0 0 = 1 ∧
    ownUseLevel 5 200 50 = 0 := by decide

/-- The highest prison term by the words of § 284(1) and § 285 for cannabis kept at home, § 285 being the special rule
wherever it applies, i.e. above 200 g. `small`: the "malé
množství" in grams, which the Code leaves to case law. § 284(1) does not exempt cannabis.

Zdroj: 40/2009 § 284 odst. 1
Text: „Kdo neoprávněně pro vlastní potřebu přechovává omamnou nebo psychotropní látku nebo jed v množství větším
než malém, bude potrestán odnětím svobody až na dvě léta“

Zdroj: 40/2009 § 285 odst. 2
Text: „Stejně bude potrestán, kdo neoprávněně pro vlastní potřebu přechovává omamnou látku konopí“ -/
def homePossessionMax (small grams : Nat) : Nat :=
  if grams ≤ 200 then (if small < grams then yr 2 else 0)
  else if grams ≤ 2000 then 6 else if grams ≤ 20000 then yr 3 else yr 5

/-- **Inversion, read literally.** Whatever amount up to 200 g counts as small: just above it, unlawful
possession falls under § 284 with up to two years, while 201 g fall under § 285 with up to six months. -/
theorem home_possession_inversion (small g : Nat) (h : small < g) (h' : g ≤ 200) :
    homePossessionMax small g = 24 ∧ homePossessionMax small 201 = 6 := by
  simp [homePossessionMax, yr, h, h']

/-! ## Age, § 25, and juveniles (218/2003 Sb.) -/

/-- Child, juvenile, adult. Pomocná definice. -/
inductive AgeStatus | child | juvenile | adult
deriving DecidableEq, Repr

/-- Status by completed years at the time of the act.

Zdroj: 40/2009 § 25
Text: „Kdo v době spáchání činu nedovršil patnáctý rok svého věku, není trestně odpovědný.“

Zdroj: 218/2003 § 2 odst. 1 písm. c)
Text: „mladistvým ten, kdo v době spáchání provinění dovršil patnáctý rok a nepřekročil osmnáctý rok svého
věku“ -/
def ageStatus (completedYears : Nat) : AgeStatus :=
  if completedYears < 15 then .child else if completedYears < 18 then .juvenile else .adult

/-- The range for a juvenile.

Zdroj: 218/2003 § 31 odst. 1
Text: „Trestní sazby odnětí svobody stanovené v trestním zákoníku se u mladistvých snižují na polovinu,
přičemž však horní hranice trestní sazby nesmí převyšovat pět let a dolní hranice jeden rok.“ -/
def Range.juvenile (r : Range) : Range := ⟨min (r.lo / 2) (yr 1), min (r.hi / 2) (yr 5)⟩

/-- Halving and capping both limits never empties the range; the lower limit is always open to suspension. -/
theorem juvenile_valid (r : Range) (h : r.Valid) :
    r.juvenile.Valid ∧ r.juvenile.lo ≤ yr 1 ∧ r.juvenile.hi ≤ yr 5 := by
  simp only [Range.Valid, Range.juvenile, yr] at *; omega

/-- The caps make all ranges with a lower limit from two and an upper limit from ten years equal: robbery (2 to 10) and
aggravated murder (15 to 20) both become 1 to 5 years (apart from the special rule of § 31(3)). -/
theorem juvenile_flattening :
    ∀ r ∈ ranges, r.juvenile = ⟨yr 1, yr 5⟩ ↔ yr 2 ≤ r.lo ∧ yr 10 ≤ r.hi := by decide

/-- Limitation for juveniles.

Zdroj: 218/2003 § 8 odst. 1 písm. a)
Text: „deset let, jde-li o provinění, na které trestní zákoník stanoví výjimečný trest“

Zdroj: 218/2003 § 8 odst. 1 písm. b)
Text: „pět let, činí-li horní hranice trestní sazby odnětí svobody nejméně deset let“

Zdroj: 218/2003 § 8 odst. 1 písm. c)
Text: „tři léta u ostatních provinění“ -/
def juvenileProsecutionLimit (exceptional : Bool) (hi : Nat) : Nat :=
  if exceptional then 10 else if yr 10 ≤ hi then 5 else 3

/-- § 8(1)(b) must mean the unhalved range of the Criminal Code. Read with the juvenile range, it would never
apply, because that range ends at five years. -/
theorem juvenile_limit_needs_unhalved_range (r : Range) :
    juvenileProsecutionLimit false r.juvenile.hi = 3 := by
  have : ¬ 120 ≤ min (r.hi / 2) 60 := by omega
  simp [juvenileProsecutionLimit, Range.juvenile, yr, this]

/-- A juvenile is never prosecuted longer than an adult. -/
theorem juvenileLimit_le (e : Bool) (hi : Nat) :
    juvenileProsecutionLimit e hi ≤ prosecutionLimit e hi := by
  unfold juvenileProsecutionLimit prosecutionLimit yr
  cases e <;> repeat' split
  all_goals simp_all
  all_goals omega

/-- By completed years; under § 139 a year is completed only after the birthday itself has passed. -/
example : ageStatus 14 = .child ∧ ageStatus 15 = .juvenile ∧ ageStatus 17 = .juvenile ∧ ageStatus 18 = .adult := by
  decide

end CzLaw.Rules.CriminalCode
