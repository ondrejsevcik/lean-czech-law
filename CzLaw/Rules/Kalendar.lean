/-!
# Kalendář: gregoriánský kalendář pro počítání lhůt a dob

Pomocný modul pro `ObcanskyZakonik` a `ZakonikPrace`. Obsahuje jen kalendářní aritmetiku a zákonné svátky;
pravidla o běhu lhůt jsou v modulech jednotlivých zákonů. Jen základní Lean, bez Mathlib.

Značky v komentářích kontroluje `tools/check_rule_quotes.py`: `Zdroj:` je ustanovení, `Text:` jeho doslovný
výňatek; `Pomocná definice` je výpočetní pomůcka, která sama žádné pravidlo nevyjadřuje.
-/

namespace CzLaw.Rules

/-- Pomocná definice: kalendářní datum (rok, měsíc 1–12, den 1–31). -/
structure Datum where
  rok : Nat
  mesic : Nat
  den : Nat
  deriving DecidableEq, Repr

namespace Datum

/-- Pomocná definice: přestupný rok gregoriánského kalendáře. -/
def prestupny (r : Nat) : Bool := r % 4 = 0 && (r % 100 ≠ 0 || r % 400 = 0)

/-- Pomocná definice: počet dnů měsíce. -/
def dnuVMesici (prest : Bool) : Nat → Nat
  | 1 => 31 | 2 => if prest then 29 else 28 | 3 => 31 | 4 => 30 | 5 => 31 | 6 => 30
  | 7 => 31 | 8 => 31 | 9 => 30 | 10 => 31 | 11 => 30 | 12 => 31 | _ => 0

/-- Pomocná definice: počet dnů roku před začátkem měsíce. -/
def dnuPredMesicem (prest : Bool) : Nat → Nat
  | 1 => 0 | 2 => 31 | m =>
    (match m with
      | 3 => 59 | 4 => 90 | 5 => 120 | 6 => 151 | 7 => 181 | 8 => 212
      | 9 => 243 | 10 => 273 | 11 => 304 | 12 => 334 | _ => 0) + if prest then 1 else 0

/-- Pomocná definice: počet dnů od počátku letopočtu před začátkem roku `r`. -/
def dnuPredRokem (r : Nat) : Nat := 365 * (r - 1) + (r - 1) / 4 - (r - 1) / 100 + (r - 1) / 400

/-- Pomocná definice: datum, které v kalendáři existuje. -/
def Platne (d : Datum) : Prop :=
  1 ≤ d.rok ∧ 1 ≤ d.mesic ∧ d.mesic ≤ 12 ∧ 1 ≤ d.den ∧ d.den ≤ dnuVMesici (prestupny d.rok) d.mesic

instance (d : Datum) : Decidable d.Platne := by unfold Platne; infer_instance

/-- Pomocná definice: pořadové číslo dne; 1. 1. roku 1 má číslo 1. -/
def poradi (d : Datum) : Nat := dnuPredRokem d.rok + dnuPredMesicem (prestupny d.rok) d.mesic + d.den

/-- Pomocná definice: den v týdnu, 0 = pondělí až 6 = neděle. -/
def denVTydnu (d : Datum) : Nat := (d.poradi + 6) % 7

/-- Pomocná definice: následující den. -/
def dalsi (d : Datum) : Datum :=
  if d.den < dnuVMesici (prestupny d.rok) d.mesic then { d with den := d.den + 1 }
  else if d.mesic < 12 then ⟨d.rok, d.mesic + 1, 1⟩
  else ⟨d.rok + 1, 1, 1⟩

/-- Pomocná definice: den o `n` dnů později. -/
def plusDnu (d : Datum) : Nat → Datum
  | 0 => d
  | n + 1 => (plusDnu d n).dalsi

/-- Den, který se o `n` měsíců později shoduje číslem; chybí-li, poslední den měsíce.

Zdroj: 89/2012 § 605 odst. 2
Text: „Konec lhůty nebo doby určené podle týdnů, měsíců nebo let připadá na den, který se pojmenováním nebo
číslem shoduje se dnem, na který připadá skutečnost, od níž se lhůta nebo doba počítá. Není-li takový den v
posledním měsíci, připadne konec lhůty nebo doby na poslední den měsíce.“ -/
def plusMesicu (d : Datum) (n : Nat) : Datum :=
  let k := d.mesic - 1 + n
  let r := d.rok + k / 12
  let m := k % 12 + 1
  ⟨r, m, min d.den (dnuVMesici (prestupny r) m)⟩

/-- Pomocná definice: totéž o `n` let. -/
def plusLet (d : Datum) (n : Nat) : Datum := d.plusMesicu (12 * n)

/-- Pomocná definice: velikonoční neděle (gregoriánský výpočet Meeusův, Jonesův a Butcherův). -/
def velikonocniNedele (r : Nat) : Datum :=
  let a := r % 19
  let b := r / 100
  let c := r % 100
  let h := (19 * a + b - b / 4 - (b - (b + 8) / 25 + 1) / 3 + 15) % 30
  let l := (32 + 2 * (b % 4) + 2 * (c / 4) - h - c % 4) % 7
  let m := (a + 11 * h + 22 * l) / 451
  let x := h + l + 114 - 7 * m
  ⟨r, x / 31, x % 31 + 1⟩

/-- Státní a ostatní svátky.

Zdroj: 245/2000 § 1
Text: „Dny 1. leden – Den obnovy samostatného českého státu, 8. květen – Den vítězství, 5. červenec – Den
slovanských věrozvěstů Cyrila a Metoděje, 6. červenec – Den upálení mistra Jana Husa, 28. září – Den české
státnosti, 28. říjen – Den vzniku samostatného československého státu a 17. listopad – Den boje za svobodu a
demokracii a Mezinárodní den studentstva se prohlašují za státní svátky České republiky“

Zdroj: 245/2000 § 2
Text: „Ostatními svátky jsou 1. leden - Nový rok, Velký pátek, Velikonoční pondělí, 1. květen - Svátek práce,
24. prosinec - Štědrý den, 25. prosinec - 1. svátek vánoční a 26. prosinec - 2. svátek vánoční“ -/
def svatek (d : Datum) : Bool :=
  [(1, 1), (5, 1), (5, 8), (7, 5), (7, 6), (9, 28), (10, 28), (11, 17), (12, 24), (12, 25), (12, 26)].contains
    (d.mesic, d.den) ||
  (let v := (velikonocniNedele d.rok).poradi
   d.poradi + 2 == v || d.poradi == v + 1)

/-- Pomocná definice: den, který není sobota, neděle ani svátek. -/
def pracovni (d : Datum) : Bool := d.denVTydnu < 5 && !d.svatek

/-- Pomocná definice: první pracovní den ode dne `d` včetně, hledaný nejvýše `n` dnů dopředu. -/
def prvniPracovni (d : Datum) : Nat → Datum
  | 0 => d
  | n + 1 => if d.pracovni then d else d.dalsi.prvniPracovni n

/-! ### Věty o kalendáři -/

theorem prestupny_iff (r : Nat) : prestupny r = true ↔ r % 4 = 0 ∧ (r % 100 ≠ 0 ∨ r % 400 = 0) := by
  simp [prestupny]

/-- Mezi začátky dvou po sobě jdoucích let je 365 dnů, v přestupném roce 366. -/
theorem dnuPredRokem_succ (r : Nat) (h : 1 ≤ r) :
    dnuPredRokem (r + 1) = dnuPredRokem r + 365 + (if prestupny r then 1 else 0) := by
  obtain ⟨q, rfl⟩ : ∃ q, r = q + 1 := ⟨r - 1, by omega⟩
  have e4 : (q + 1) / 4 = q / 4 + if (q + 1) % 4 = 0 then 1 else 0 := by split <;> omega
  have e100 : (q + 1) / 100 = q / 100 + if (q + 1) % 100 = 0 then 1 else 0 := by split <;> omega
  have e400 : (q + 1) / 400 = q / 400 + if (q + 1) % 400 = 0 then 1 else 0 := by split <;> omega
  have i1 : (q + 1) % 400 = 0 → (q + 1) % 100 = 0 := by omega
  have i2 : (q + 1) % 100 = 0 → (q + 1) % 4 = 0 := by omega
  have i3 : q / 100 ≤ q / 4 := by omega
  simp only [dnuPredRokem, Nat.add_sub_cancel, prestupny, e4, e100, e400]
  by_cases h4 : (q + 1) % 4 = 0 <;> by_cases h100 : (q + 1) % 100 = 0 <;> by_cases h400 : (q + 1) % 400 = 0 <;>
    simp_all <;> omega

theorem mesic_cases {m : Nat} (h1 : 1 ≤ m) (h2 : m ≤ 12) :
    m = 1 ∨ m = 2 ∨ m = 3 ∨ m = 4 ∨ m = 5 ∨ m = 6 ∨ m = 7 ∨ m = 8 ∨ m = 9 ∨ m = 10 ∨ m = 11 ∨ m = 12 := by
  omega

theorem dnuVMesici_pos (p : Bool) {m : Nat} (h1 : 1 ≤ m) (h2 : m ≤ 12) : 28 ≤ dnuVMesici p m := by
  rcases mesic_cases h1 h2 with h | h | h | h | h | h | h | h | h | h | h | h <;> subst h <;> cases p <;> decide

theorem dnuPredMesicem_succ (p : Bool) {m : Nat} (h1 : 1 ≤ m) (h2 : m < 12) :
    dnuPredMesicem p (m + 1) = dnuPredMesicem p m + dnuVMesici p m := by
  rcases mesic_cases h1 (Nat.le_of_lt h2) with h | h | h | h | h | h | h | h | h | h | h | h <;> subst h <;>
    cases p <;> first | rfl | omega

/-- Následující den existuje a má číslo o jednu vyšší. -/
theorem dalsi_platne {d : Datum} (h : d.Platne) : d.dalsi.Platne ∧ d.dalsi.poradi = d.poradi + 1 := by
  obtain ⟨r, m, x⟩ := d
  obtain ⟨h1, h2, h3, h4, h5⟩ := h
  simp only at h1 h2 h3 h4 h5
  unfold dalsi
  simp only
  split
  · exact ⟨⟨h1, h2, h3, by simp only; omega, by simp only; omega⟩, by simp only [poradi]; omega⟩
  · split
    · rename_i h6 h7
      have := dnuVMesici_pos (prestupny r) (m := m + 1) (by omega) (by omega)
      have := dnuPredMesicem_succ (prestupny r) h2 h7
      exact ⟨⟨h1, by simp only; omega, by simp only; omega, by simp only; omega, by simp only; omega⟩,
        by simp only [poradi]; omega⟩
    · have h6 : m = 12 := by omega
      subst h6
      have := dnuPredRokem_succ r h1
      refine ⟨⟨by simp only; omega, by simp only; omega, by simp only; omega, by simp only; omega, ?_⟩, ?_⟩
      · simp only [dnuVMesici]; omega
      · simp only [poradi, this]
        simp only [dnuVMesici] at *
        cases hp : prestupny r <;> simp [dnuPredMesicem] <;> omega

theorem plusDnu_platne {d : Datum} (h : d.Platne) (n : Nat) :
    (d.plusDnu n).Platne ∧ (d.plusDnu n).poradi = d.poradi + n := by
  induction n with
  | zero => exact ⟨h, rfl⟩
  | succ n ih =>
    have := dalsi_platne ih.1
    exact ⟨this.1, by simp only [plusDnu, this.2, ih.2]; omega⟩

theorem plusMesicu_platne {d : Datum} (h : d.Platne) (n : Nat) : (d.plusMesicu n).Platne := by
  obtain ⟨h1, h2, h3, h4, h5⟩ := h
  have hm : (d.mesic - 1 + n) % 12 < 12 := Nat.mod_lt _ (by decide)
  refine ⟨?_, ?_, ?_, ?_, ?_⟩ <;> simp only [plusMesicu]
  · omega
  · omega
  · omega
  · have := dnuVMesici_pos (prestupny (d.rok + (d.mesic - 1 + n) / 12))
      (m := (d.mesic - 1 + n) % 12 + 1) (by omega) (by omega)
    omega
  · exact Nat.min_le_right _ _

/-! ### Měsíce jako jedna řada: `t = 12 · rok + měsíc − 1` -/

/-- Pomocná definice: počet dnů před začátkem měsíce s pořadím `t`. -/
def zacatekMesice (t : Nat) : Nat := dnuPredRokem (t / 12) + dnuPredMesicem (prestupny (t / 12)) (t % 12 + 1)

/-- Pomocná definice: počet dnů měsíce s pořadím `t`. -/
def delkaMesice (t : Nat) : Nat := dnuVMesici (prestupny (t / 12)) (t % 12 + 1)

/-- Pomocná definice: pořadí měsíce, do kterého datum patří. -/
def rada (d : Datum) : Nat := 12 * d.rok + (d.mesic - 1)

theorem zacatekMesice_succ {t : Nat} (h : 12 ≤ t) :
    zacatekMesice (t + 1) = zacatekMesice t + delkaMesice t := by
  unfold zacatekMesice delkaMesice
  by_cases hm : t % 12 = 11
  · have e1 : (t + 1) / 12 = t / 12 + 1 := by omega
    have e2 : (t + 1) % 12 = 0 := by omega
    have := dnuPredRokem_succ (t / 12) (by omega)
    rw [e1, e2, hm, this]
    cases prestupny (t / 12) <;> simp [dnuPredMesicem, dnuVMesici]
  · have e1 : (t + 1) / 12 = t / 12 := by omega
    have e2 : (t + 1) % 12 = t % 12 + 1 := by omega
    have := dnuPredMesicem_succ (prestupny (t / 12)) (m := t % 12 + 1) (by omega) (by omega)
    rw [e1, e2, this]; omega

theorem delkaMesice_meze (t : Nat) : 28 ≤ delkaMesice t ∧ delkaMesice t ≤ 31 := by
  have h : t % 12 < 12 := Nat.mod_lt _ (by decide)
  unfold delkaMesice
  rcases mesic_cases (m := t % 12 + 1) (by omega) (by omega) with
      h | h | h | h | h | h | h | h | h | h | h | h <;> rw [h] <;>
    cases prestupny (t / 12) <;> decide

/-- Dva po sobě jdoucí měsíce mají dohromady 59 až 62 dnů. -/
theorem dva_mesice {t : Nat} (h : 12 ≤ t) :
    59 ≤ delkaMesice t + delkaMesice (t + 1) ∧ delkaMesice t + delkaMesice (t + 1) ≤ 62 := by
  have _ := h
  by_cases h1 : t % 12 = 1
  · have e : (t + 1) % 12 = 2 := by omega
    have e' : (t + 1) / 12 = t / 12 := by omega
    unfold delkaMesice; rw [e, h1, e']; cases prestupny (t / 12) <;> decide
  · by_cases h2 : t % 12 = 0
    · have e : (t + 1) % 12 = 1 := by omega
      have e' : (t + 1) / 12 = t / 12 := by omega
      unfold delkaMesice; rw [e, h2, e']; cases prestupny (t / 12) <;> decide
    · have hx : ∀ s, s % 12 ≠ 1 → 30 ≤ delkaMesice s := by
        intro s hs
        have h : s % 12 < 12 := Nat.mod_lt _ (by decide)
        unfold delkaMesice
        rcases mesic_cases (m := s % 12 + 1) (by omega) (by omega) with
            h | h | h | h | h | h | h | h | h | h | h | h <;> rw [h] <;>
          first | omega | (cases prestupny (s / 12) <;> decide)
      have := hx t h1
      have := hx (t + 1) (by omega)
      have := delkaMesice_meze t
      have := delkaMesice_meze (t + 1)
      omega

theorem zacatekMesice_mono {s t : Nat} (h : 12 ≤ s) (hst : s ≤ t) : zacatekMesice s ≤ zacatekMesice t := by
  induction t with
  | zero => omega
  | succ t ih =>
    by_cases e : s = t + 1
    · subst e; exact Nat.le_refl _
    · have := zacatekMesice_succ (t := t) (by omega)
      have := ih (by omega)
      omega

theorem poradi_rada {d : Datum} (h : d.Platne) :
    d.poradi = zacatekMesice d.rada + d.den ∧ 12 ≤ d.rada ∧ 1 ≤ d.den ∧ d.den ≤ delkaMesice d.rada := by
  obtain ⟨h1, h2, h3, h4, h5⟩ := h
  have e1 : (12 * d.rok + (d.mesic - 1)) / 12 = d.rok := by omega
  have e2 : (12 * d.rok + (d.mesic - 1)) % 12 + 1 = d.mesic := by omega
  refine ⟨?_, ?_, h4, ?_⟩
  · simp only [poradi, zacatekMesice, rada, e1, e2]
  · simp only [rada]; omega
  · simp only [delkaMesice, rada, e1, e2]; exact h5

theorem plusMesicu_rada {d : Datum} (h : d.Platne) (n : Nat) :
    (d.plusMesicu n).rada = d.rada + n ∧ (d.plusMesicu n).den = min d.den (delkaMesice (d.rada + n)) := by
  obtain ⟨h1, h2, h3, h4, h5⟩ := h
  have e1 : (12 * d.rok + (d.mesic - 1) + n) / 12 = d.rok + (d.mesic - 1 + n) / 12 := by omega
  have e2 : (12 * d.rok + (d.mesic - 1) + n) % 12 = (d.mesic - 1 + n) % 12 := by omega
  constructor
  · simp only [plusMesicu, rada]; omega
  · simp only [plusMesicu, delkaMesice, rada, e1, e2]

/-- Číslo dne, na který připadne konec doby určené podle měsíců. -/
theorem plusMesicu_poradi {d : Datum} (h : d.Platne) (n : Nat) :
    (d.plusMesicu n).poradi = zacatekMesice (d.rada + n) + min d.den (delkaMesice (d.rada + n)) := by
  have h1 := (poradi_rada (plusMesicu_platne h n)).1
  have h2 := plusMesicu_rada h n
  rw [h1, h2.1, h2.2]

/-- Kdo začne počítat později, neskončí nikdy dříve (může však skončit týž den). -/
theorem plusMesicu_mono {a b : Datum} (ha : a.Platne) (hb : b.Platne) (n : Nat)
    (hab : a.poradi ≤ b.poradi) : (a.plusMesicu n).poradi ≤ (b.plusMesicu n).poradi := by
  have pa := poradi_rada ha
  have pb := poradi_rada hb
  rw [plusMesicu_poradi ha, plusMesicu_poradi hb]
  by_cases h1 : a.rada = b.rada
  · rw [h1] at pa ⊢; omega
  · by_cases h2 : a.rada < b.rada
    · have := zacatekMesice_mono (s := a.rada + n + 1) (t := b.rada + n) (by omega) (by omega)
      have := zacatekMesice_succ (t := a.rada + n) (by omega)
      omega
    · have := zacatekMesice_mono (s := b.rada + 1) (t := a.rada) (by omega) (by omega)
      have := zacatekMesice_succ (t := b.rada) (by omega)
      omega

/-- Jeden měsíc je 28 až 31 dnů. -/
theorem plusMesicu_jeden {d : Datum} (h : d.Platne) :
    d.poradi + 28 ≤ (d.plusMesicu 1).poradi ∧ (d.plusMesicu 1).poradi ≤ d.poradi + 31 := by
  have p := poradi_rada h
  rw [plusMesicu_poradi h]
  have := zacatekMesice_succ (t := d.rada) (by omega)
  have := delkaMesice_meze d.rada
  have := delkaMesice_meze (d.rada + 1)
  omega

/-- Dva měsíce jsou 59 až 62 dnů. -/
theorem plusMesicu_dva {d : Datum} (h : d.Platne) :
    d.poradi + 59 ≤ (d.plusMesicu 2).poradi ∧ (d.plusMesicu 2).poradi ≤ d.poradi + 62 := by
  have p := poradi_rada h
  rw [plusMesicu_poradi h]
  have := zacatekMesice_succ (t := d.rada) (by omega)
  have h2 := zacatekMesice_succ (t := d.rada + 1) (by omega)
  have h3 := dva_mesice (t := d.rada) (by omega)
  have h4 := dva_mesice (t := d.rada + 1) (by omega)
  have := delkaMesice_meze d.rada
  simp only [Nat.add_assoc, Nat.reduceAdd] at *
  omega

/-- Rok od kteréhokoli data je 365 nebo 366 dnů. -/
theorem plusLet_jeden {d : Datum} (h : d.Platne) :
    d.poradi + 365 ≤ (d.plusLet 1).poradi ∧ (d.plusLet 1).poradi ≤ d.poradi + 366 := by
  have p := poradi_rada h
  have e : (d.plusLet 1).poradi = _ := plusMesicu_poradi h 12
  rw [e]
  have e1 : (d.rada + 12) / 12 = d.rada / 12 + 1 := by omega
  have e2 : (d.rada + 12) % 12 = d.rada % 12 := by omega
  have hr := dnuPredRokem_succ (d.rada / 12) (by omega)
  have hm : d.rada % 12 < 12 := Nat.mod_lt _ (by decide)
  have hp := prestupny_iff (d.rada / 12)
  have hq := prestupny_iff (d.rada / 12 + 1)
  have ex : ¬ (prestupny (d.rada / 12) = true ∧ prestupny (d.rada / 12 + 1) = true) := by
    rw [hp, hq]; omega
  simp only [zacatekMesice, delkaMesice, e1, e2] at p ⊢
  rw [hr]
  generalize dnuPredRokem (d.rada / 12) = y at *
  generalize d.den = x at *
  rcases mesic_cases (m := d.rada % 12 + 1) (by omega) (by omega) with
      h | h | h | h | h | h | h | h | h | h | h | h <;> rw [h] at p ⊢ <;>
    cases h1 : prestupny (d.rada / 12) <;> cases h2 : prestupny (d.rada / 12 + 1) <;>
    simp only [h1, h2, dnuPredMesicem, dnuVMesici, ite_true, ite_false, Bool.false_eq_true] at p ex ⊢ <;>
    first | omega | simp at ex

/-- Hledání pracovního dne nikdy nevede zpět. -/
theorem prvniPracovni_neklesa (n : Nat) : ∀ {d : Datum}, d.Platne → d.poradi ≤ (d.prvniPracovni n).poradi := by
  induction n with
  | zero => intro d _; exact Nat.le_refl _
  | succ n ih =>
    intro d h
    unfold prvniPracovni
    split
    · exact Nat.le_refl _
    · have := dalsi_platne h
      have := ih this.1
      omega

/-- Kontrola kalendáře na známých datech: 1. 1. 2026 je čtvrtek, 23. 12. 2026 středa. -/
theorem kontrola_dnu : denVTydnu ⟨2026, 1, 1⟩ = 3 ∧ denVTydnu ⟨2026, 12, 23⟩ = 2 ∧
    denVTydnu ⟨2000, 2, 29⟩ = 1 := by decide

/-- Kontrola velikonoc na známých datech. -/
theorem kontrola_velikonoc : velikonocniNedele 2024 = ⟨2024, 3, 31⟩ ∧ velikonocniNedele 2025 = ⟨2025, 4, 20⟩ ∧
    velikonocniNedele 2026 = ⟨2026, 4, 5⟩ ∧ velikonocniNedele 2027 = ⟨2027, 3, 28⟩ ∧
    velikonocniNedele 2038 = ⟨2038, 4, 25⟩ := by decide

end Datum
end CzLaw.Rules
