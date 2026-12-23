import CzLaw.Core.Codec
import CzLaw.Core.Checker

/-! # The checkers mean what they say

For every checker: `true` implies the proposition, and on well-formed trees also the converse, so a
"not found" is a proof that the act really has no such provision. -/

namespace CzLaw

theorem isLayout_eq_false {d : Nat} : isLayout d = false ↔ ¬ isLayout d = true := by simp

/-! ## Trees -/

namespace Forest

theorem mem_node {l k i c r p j} : (p, j) ∈ (node l k i c r).provisions ↔
    (p, j) ∈ l.provisions ∨ (p = [k] ∧ j = i) ∨ (∃ q, p = k :: q ∧ (q, j) ∈ c.provisions) ∨
    (p, j) ∈ r.provisions := by
  simp only [provisions, List.mem_append, List.mem_cons, List.mem_map, Prod.mk.injEq, Prod.exists]
  constructor
  · rintro ((h | ⟨h, h'⟩ | ⟨q, j', h, h1, h2⟩) | h)
    · exact .inl h
    · exact .inr (.inl ⟨h, h'⟩)
    · subst h2; exact .inr (.inr (.inl ⟨q, h1.symm, h⟩))
    · exact .inr (.inr (.inr h))
  · rintro (h | ⟨h, h'⟩ | ⟨q, h, h1⟩ | h)
    · exact .inl (.inl h)
    · exact .inl (.inr (.inl ⟨h, h'⟩))
    · exact .inl (.inr (.inr ⟨q, j, h1, h.symm, rfl⟩))
    · exact .inr h

theorem mem_box {k i c r p j} : (p, j) ∈ (box k i c r).provisions ↔
    (p = [k] ∧ j = i) ∨ (∃ q, p = k :: q ∧ (q, j) ∈ c.provisions) ∨ (p, j) ∈ r.provisions := by
  simp only [provisions, List.mem_append, List.mem_cons, List.mem_map, Prod.mk.injEq, Prod.exists]
  constructor
  · rintro ((⟨h, h'⟩ | ⟨q, j', h, h1, h2⟩) | h)
    · exact .inl ⟨h, h'⟩
    · subst h2; exact .inr (.inl ⟨q, h1.symm, h⟩)
    · exact .inr (.inr h)
  · rintro (⟨h, h'⟩ | ⟨q, h, h1⟩ | h)
    · exact .inl (.inl ⟨h, h'⟩)
    · exact .inl (.inr ⟨q, j, h1, h.symm, rfl⟩)
    · exact .inr h

/-- No provision has an empty path. -/
theorem nil_not_mem : ∀ (t : Forest) (j : Nat), ([], j) ∉ t.provisions
  | leaf, _ => by simp [provisions]
  | node l _ _ _ r, j => by
      rw [mem_node]; simp [nil_not_mem l j, nil_not_mem r j]
  | box _ _ _ r, j => by rw [mem_box]; simp [nil_not_mem r j]

theorem ordered_node {l k i c r top lo hi} (h : (node l k i c r).ordered top lo hi = true) :
    (cond top 0 lo) ≤ k ∧ k < hi ∧ isLayout (desig k) = false ∧
    l.ordered false (cond top 0 lo) k = true ∧
    r.ordered false k.succ hi = true ∧ c.ordered true 0 maxCode = true := by
  simp only [ordered] at h
  generalize cond top 0 lo = m at *
  simp only [Bool.cond_eq_ite] at h
  simpa [Nat.succ_le_iff] using h

theorem ordered_box {k i c r top lo hi} (h : (box k i c r).ordered top lo hi = true) :
    top = true ∧ lo ≤ k ∧ isLayout (desig k) = true ∧ c.ordered true 0 maxCode = true ∧
    r.ordered true k.succ maxCode = true := by
  simp only [ordered, Bool.cond_eq_ite] at h
  simpa using h

/-- In the search tree every first step lies within the bounds and is not layout. -/
theorem ordered_bounds : ∀ {t : Forest} {lo hi : Nat} {k : Nat} {p : List Nat} {j : Nat},
    t.ordered false lo hi = true → (k :: p, j) ∈ t.provisions →
    lo ≤ k ∧ k < hi ∧ isLayout (desig k) = false
  | leaf, _, _, _, _, _, _, hm => by simp [provisions] at hm
  | node l k' i c r, lo, hi, k, p, j, h, hm => by
      obtain ⟨h1, h2, h3, hl, hr, _⟩ := ordered_node h
      simp only [Bool.cond_false] at h1 hl
      rcases mem_node.mp hm with hm | ⟨e, _⟩ | ⟨q, e, _⟩ | hm
      · have := ordered_bounds hl hm
        exact ⟨this.1, by have := this.2.1; omega, this.2.2⟩
      · cases e; exact ⟨h1, h2, h3⟩
      · cases e; exact ⟨h1, h2, h3⟩
      · have := ordered_bounds hr hm
        exact ⟨by have := this.1; omega, this.2⟩
  | box _ _ _ _, _, _, _, _, _, h, _ => by simpa using (ordered_box h).1

/-- In a sibling group every layout step is at least `lo`. -/
theorem ordered_top : ∀ {t : Forest} {lo hi : Nat} {k : Nat} {p : List Nat} {j : Nat},
    t.ordered true lo hi = true → (k :: p, j) ∈ t.provisions → isLayout (desig k) = true → lo ≤ k
  | leaf, _, _, _, _, _, _, hm, _ => by simp [provisions] at hm
  | node l k' i c r, lo, hi, k, p, j, h, hm, hk => by
      obtain ⟨_, _, h3, hl, hr, _⟩ := ordered_node h
      rcases mem_node.mp hm with hm | ⟨e, _⟩ | ⟨q, e, _⟩ | hm
      · simp [(ordered_bounds hl hm).2.2] at hk
      · cases e; simp [h3] at hk
      · cases e; simp [h3] at hk
      · simp [(ordered_bounds hr hm).2.2] at hk
  | box k' i c r, lo, hi, k, p, j, h, hm, hk => by
      obtain ⟨_, h1, _, _, hr⟩ := ordered_box h
      rcases mem_box.mp hm with ⟨e, _⟩ | ⟨q, e, _⟩ | hm
      · cases e; exact h1
      · cases e; exact h1
      · have := ordered_top hr hm hk; omega

/-! ### Exact search -/

theorem find_sound : ∀ {t : Forest} {p : List Nat} {i : Nat}, t.find p = some i →
    (p, i) ∈ t.provisions
  | leaf, _, _, h => by simp [find] at h
  | node l k i' c r, p, i, h => by
      cases p with
      | nil => simp [find] at h
      | cons d q =>
        rw [mem_node]
        simp only [find, Bool.cond_eq_ite] at h
        split at h
        · rename_i e
          have e := Nat.eq_of_beq_eq_true e
          subst e
          cases q with
          | nil => simp at h; exact .inr (.inl ⟨rfl, h.symm⟩)
          | cons x xs => exact .inr (.inr (.inl ⟨_, rfl, find_sound h⟩))
        · split at h
          · exact .inl (find_sound h)
          · exact .inr (.inr (.inr (find_sound h)))
  | box k i' c r, p, i, h => by
      cases p with
      | nil => simp [find] at h
      | cons d q =>
        rw [mem_box]
        simp only [find, Bool.cond_eq_ite] at h
        split at h
        · rename_i e
          have e := Nat.eq_of_beq_eq_true e
          subst e
          cases q with
          | nil => simp at h; exact .inl ⟨rfl, h.symm⟩
          | cons x xs =>
            simp only at h
            split at h
            · rename_i j hj
              cases h
              exact .inr (.inl ⟨_, rfl, find_sound hj⟩)
            · exact .inr (.inr (find_sound h))
        · exact .inr (.inr (find_sound h))

/-- In an ordered tree the search finds every provision. -/
theorem find_complete : ∀ {t : Forest} {top lo hi} {p : List Nat} {i : Nat},
    t.ordered top lo hi = true → (p, i) ∈ t.provisions → t.find p = some i
  | leaf, _, _, _, _, _, _, hm => by simp [provisions] at hm
  | node l k i' c r, top, lo, hi, p, i, ho, hm => by
      obtain ⟨h1, h2, _, hl, hr, hc⟩ := ordered_node ho
      cases p with
      | nil => exact absurd hm (nil_not_mem _ _)
      | cons d q =>
        simp only [find, Bool.cond_eq_ite, Nat.beq_eq, Nat.ble_eq]
        rcases mem_node.mp hm with hm | ⟨e, rfl⟩ | ⟨q', e, hm⟩ | hm
        · have b := (ordered_bounds hl hm).2.1
          rw [ite_eq_right (by omega), ite_eq_left (by omega)]
          exact find_complete hl hm
        · cases e; simp
        · cases e
          rw [ite_eq_left rfl]
          cases q with
          | nil => exact absurd hm (nil_not_mem _ _)
          | cons x xs => exact find_complete hc hm
        · have b := (ordered_bounds hr hm).1
          rw [ite_eq_right (by omega), ite_eq_right (by omega)]
          exact find_complete hr hm
  | box k i' c r, top, lo, hi, p, i, ho, hm => by
      obtain ⟨_, _, hk, hc, hr⟩ := ordered_box ho
      cases p with
      | nil => exact absurd hm (nil_not_mem _ _)
      | cons d q =>
        simp only [find, Bool.cond_eq_ite, Nat.beq_eq]
        rcases mem_box.mp hm with ⟨e, rfl⟩ | ⟨q', e, hm⟩ | hm
        · cases e; simp
        · cases e
          rw [ite_eq_left rfl]
          cases q with
          | nil => exact absurd hm (nil_not_mem _ _)
          | cons x xs => simp [find_complete hc hm]
        · have : d ≠ k := fun e => by
            have := ordered_top hr hm (e ▸ hk)
            omega
          rw [ite_eq_right this]
          exact find_complete hr hm

theorem find_eq_none {t : Forest} {lo hi p} (ho : t.ordered true lo hi = true) :
    t.find p = none ↔ ∀ i, (p, i) ∉ t.provisions := by
  constructor
  · intro h i hm
    simp [find_complete ho hm] at h
  · intro h
    cases e : t.find p with
    | none => rfl
    | some i => exact absurd (find_sound e) (h i)

/-! ### Search by citation -/

theorem desig_mono {a b : Nat} (h : a ≤ b) : desig a ≤ desig b := Nat.div_le_div_right h

theorem reads_cons {k p c} (h : Reads (k :: p) c) :
    (∃ c', c = desig k :: c' ∧ Reads p c') ∨ (isLayout (desig k) = true ∧ Reads p c) := by
  cases h with
  | step h => exact .inl ⟨_, rfl, h⟩
  | skip h1 h2 => exact .inr ⟨h1, h2⟩

theorem reads_nil : Reads [] c ↔ c = [] :=
  ⟨fun h => by cases h; rfl, fun h => h ▸ .done⟩

private theorem citable_node {l k i ch r d q} : (node l k i ch r).citable (d :: q) = true ↔
    (d = desig k ∧ ((q = [] ∨ ch.citable q = true) ∨ l.citable (d :: q) = true ∨
      r.citable (d :: q) = true)) ∨
    (d < desig k ∧ l.citable (d :: q) = true) ∨ (desig k < d ∧ r.citable (d :: q) = true) := by
  simp only [citable, Bool.cond_eq_ite, Nat.beq_eq, Nat.ble_eq]
  rcases Nat.lt_trichotomy d (desig k) with h | h | h
  · rw [ite_eq_right (by omega), ite_eq_left (by omega)]
    simp [h, Nat.ne_of_lt h, Nat.lt_asymm h]
  · subst h; cases q <;> simp
  · rw [ite_eq_right (by omega), ite_eq_right (by omega)]
    simp [h, Nat.ne_of_gt h, Nat.lt_asymm h]

private theorem citable_box {k i ch r d q} : (box k i ch r).citable (d :: q) = true ↔
    (d = desig k ∧ (q = [] ∨ ch.citable q = true)) ∨ ch.citable (d :: q) = true ∨
      r.citable (d :: q) = true := by
  simp only [citable, Bool.cond_eq_ite, Nat.beq_eq]
  by_cases h : d = desig k <;> cases q <;> simp [h]

theorem citable_nil (t : Forest) : t.citable [] = false := by cases t <;> rfl

/-- `citable` finds exactly the citations of existing provisions. In particular an answer `false`
proves that the act has no provision that could be cited like this. -/
theorem citable_iff : ∀ {t : Forest} {top lo hi} {c : List Nat}, t.ordered top lo hi = true →
    c ≠ [] → (t.citable c = true ↔ ∃ p ∈ t.provisions, Reads p.1 c)
  | leaf, _, _, _, c, _, hc => by cases c <;> simp [citable, provisions]
  | node l k i ch r, top, lo, hi, c, ho, hc => by
      obtain ⟨_, _, hk, hl, hr, hch⟩ := ordered_node ho
      obtain ⟨d, q, rfl⟩ := List.exists_cons_of_ne_nil hc
      rw [citable_node, citable_iff hl hc, citable_iff hr hc]
      have down : (q = [] ∨ ch.citable q = true) ↔
          (q = [] ∨ ∃ p ∈ ch.provisions, Reads p.1 q) := by
        by_cases hq : q = []
        · simp [hq]
        · rw [citable_iff hch hq]
      rw [down]
      constructor
      · rintro (⟨e, (rfl | ⟨p, hp, h⟩) | ⟨p, hp, h⟩ | ⟨p, hp, h⟩⟩ | ⟨_, p, hp, h⟩ | ⟨_, p, hp, h⟩)
        · exact ⟨([k], i), mem_node.mpr (.inr (.inl ⟨rfl, rfl⟩)), e ▸ .step .done⟩
        · exact ⟨(k :: p.1, p.2), mem_node.mpr (.inr (.inr (.inl ⟨_, rfl, hp⟩))), e ▸ .step h⟩
        · exact ⟨p, mem_node.mpr (.inl hp), h⟩
        · exact ⟨p, mem_node.mpr (.inr (.inr (.inr hp))), h⟩
        · exact ⟨p, mem_node.mpr (.inl hp), h⟩
        · exact ⟨p, mem_node.mpr (.inr (.inr (.inr hp))), h⟩
      · rintro ⟨⟨p, j⟩, hm, h⟩
        cases p with
        | nil => exact absurd hm (nil_not_mem _ _)
        | cons a p =>
          have inner {t : Forest} {lo hi} (hb : t.ordered false lo hi = true)
              (hm : (a :: p, j) ∈ t.provisions) : d = desig a := by
            rcases reads_cons h with ⟨c', e, _⟩ | ⟨h1, _⟩
            · cases e; rfl
            · simp [(ordered_bounds hb hm).2.2] at h1
          rcases mem_node.mp hm with hm | ⟨e, _⟩ | ⟨p', e, hm⟩ | hm
          · have e := inner hl hm
            have : desig a ≤ desig k := desig_mono (Nat.le_of_lt (ordered_bounds hl hm).2.1)
            rcases Nat.lt_or_eq_of_le (e ▸ this) with h' | h'
            · exact .inr (.inl ⟨h', _, hm, h⟩)
            · exact .inl ⟨h', .inr (.inl ⟨_, hm, h⟩)⟩
          · cases e
            rcases reads_cons h with ⟨c', e, h2⟩ | ⟨h1, _⟩
            · cases e; exact .inl ⟨rfl, .inl (.inl (reads_nil.mp h2))⟩
            · simp [hk] at h1
          · cases e
            rcases reads_cons h with ⟨c', e, h2⟩ | ⟨h1, _⟩
            · cases e; exact .inl ⟨rfl, .inl (.inr ⟨_, hm, h2⟩)⟩
            · simp [hk] at h1
          · have e := inner hr hm
            have : desig k ≤ desig a := desig_mono (Nat.le_of_lt (ordered_bounds hr hm).1)
            rcases Nat.lt_or_eq_of_le (e ▸ this) with h' | h'
            · exact .inr (.inr ⟨h', _, hm, h⟩)
            · exact .inl ⟨h'.symm, .inr (.inr ⟨_, hm, h⟩)⟩
  | box k i ch r, top, lo, hi, c, ho, hc => by
      obtain ⟨_, _, hk, hch, hr⟩ := ordered_box ho
      obtain ⟨d, q, rfl⟩ := List.exists_cons_of_ne_nil hc
      rw [citable_box, citable_iff hch hc, citable_iff hr hc]
      have down : (q = [] ∨ ch.citable q = true) ↔
          (q = [] ∨ ∃ p ∈ ch.provisions, Reads p.1 q) := by
        by_cases hq : q = []
        · simp [hq]
        · rw [citable_iff hch hq]
      rw [down]
      constructor
      · rintro (⟨e, rfl | ⟨p, hp, h⟩⟩ | ⟨p, hp, h⟩ | ⟨p, hp, h⟩)
        · exact ⟨([k], i), mem_box.mpr (.inl ⟨rfl, rfl⟩), e ▸ .step .done⟩
        · exact ⟨(k :: p.1, p.2), mem_box.mpr (.inr (.inl ⟨_, rfl, hp⟩)), e ▸ .step h⟩
        · exact ⟨(k :: p.1, p.2), mem_box.mpr (.inr (.inl ⟨_, rfl, hp⟩)), .skip hk h⟩
        · exact ⟨p, mem_box.mpr (.inr (.inr hp)), h⟩
      · rintro ⟨⟨p, j⟩, hm, h⟩
        rcases mem_box.mp hm with ⟨e, _⟩ | ⟨p', e, hm'⟩ | hm
        · cases e
          rcases reads_cons h with ⟨c', e, h2⟩ | ⟨_, h2⟩
          · cases e; exact .inl ⟨rfl, .inl (reads_nil.mp h2)⟩
          · exact absurd (reads_nil.mp h2) (by simp)
        · cases e
          rcases reads_cons h with ⟨c', e, h2⟩ | ⟨_, h2⟩
          · cases e; exact .inl ⟨rfl, .inr ⟨(_, _), hm', h2⟩⟩
          · exact .inr (.inl ⟨(_, _), hm', h2⟩)
        · exact .inr (.inr ⟨_, hm, h⟩)

end Forest

/-! ## Catalogue -/

namespace Catalogue

theorem mem_node {l k s d r e} : e ∈ (node l k s d r).entries ↔
    e ∈ l.entries ∨ e = ⟨k, s, d⟩ ∨ e ∈ r.entries := by simp [entries]

theorem ordered_node {l k s d r lo hi} (h : (node l k s d r).ordered lo hi = true) :
    lo ≤ k ∧ k < hi ∧ l.ordered lo k = true ∧ r.ordered k.succ hi = true := by
  simp only [ordered, Bool.cond_eq_ite] at h
  simpa [Nat.succ_le_iff] using h

theorem ordered_bounds : ∀ {c : Catalogue} {lo hi e}, c.ordered lo hi = true → e ∈ c.entries →
    lo ≤ e.key ∧ e.key < hi
  | leaf, _, _, _, _, h => by simp [entries] at h
  | node l k s d r, lo, hi, e, ho, h => by
      obtain ⟨h1, h2, hl, hr⟩ := ordered_node ho
      rcases mem_node.mp h with h | rfl | h
      · have := ordered_bounds hl h; omega
      · exact ⟨h1, h2⟩
      · have := ordered_bounds hr h; omega

theorem find_sound : ∀ {c : Catalogue} {x s d}, c.find x = some (s, d) → ⟨x, s, d⟩ ∈ c.entries
  | leaf, _, _, _, h => by simp [find] at h
  | node l k s' d' r, x, s, d, h => by
      rw [mem_node]
      simp only [find, Bool.cond_eq_ite, Nat.beq_eq] at h
      split at h
      · rename_i e; cases h; subst e; exact .inr (.inl rfl)
      · split at h
        · exact .inl (find_sound h)
        · exact .inr (.inr (find_sound h))

theorem find_complete : ∀ {c : Catalogue} {lo hi e}, c.ordered lo hi = true → e ∈ c.entries →
    c.find e.key = some (e.status, e.date)
  | leaf, _, _, _, _, h => by simp [entries] at h
  | node l k s d r, lo, hi, e, ho, h => by
      obtain ⟨h1, h2, hl, hr⟩ := ordered_node ho
      simp only [find, Bool.cond_eq_ite, Nat.beq_eq, Nat.ble_eq]
      rcases mem_node.mp h with h | rfl | h
      · have := ordered_bounds hl h
        rw [ite_eq_right (by omega), ite_eq_left (by omega)]; exact find_complete hl h
      · simp
      · have := ordered_bounds hr h
        rw [ite_eq_right (by omega), ite_eq_right (by omega)]; exact find_complete hr h

/-- The search decides whether the catalogue lists an act. -/
theorem find_eq_none {c : Catalogue} {lo hi x} (ho : c.ordered lo hi = true) :
    c.find x = none ↔ ∀ e ∈ c.entries, e.key ≠ x := by
  constructor
  · rintro h e he rfl
    simp [find_complete ho he] at h
  · intro h
    cases e : c.find x with
    | none => rfl
    | some y => exact absurd rfl (h _ (find_sound (s := y.1) (d := y.2) e))

/-- In an ordered catalogue an act has one status only. -/
theorem entry_unique {c : Catalogue} {lo hi e f} (ho : c.ordered lo hi = true)
    (he : e ∈ c.entries) (hf : f ∈ c.entries) (h : e.key = f.key) : e = f := by
  have h1 := find_complete ho he
  have h2 := find_complete ho hf
  rw [h, h2] at h1
  cases e; cases f; simp_all

end Catalogue

theorem Status.code_injective {a b : Status} (h : a.code = b.code) : a = b := by
  cases a <;> cases b <;> first | rfl | (exact absurd h (by decide))

theorem Status.isInForce_iff {s : Status} : s.isInForce = true ↔ s = .inForce := by
  cases s <;> simp [isInForce]

theorem Catalogue.hasStatus_iff {c : Catalogue} {lo hi x s} (ho : c.ordered lo hi = true) :
    c.hasStatus x s = true ↔ ∃ d, ⟨x, s, d⟩ ∈ c.entries := by
  unfold hasStatus
  constructor
  · intro h
    split at h
    · simp at h
    · rename_i t d e
      have := Status.code_injective (Nat.eq_of_beq_eq_true h)
      exact ⟨d, this ▸ find_sound e⟩
  · rintro ⟨d, h⟩
    simp [find_complete ho h]

/-! ## Acts and references -/

/-- What is proved for every act of the corpus. -/
structure Act.WellFormed (c : Catalogue) (a : Act) : Prop where
  /-- the search tree is ordered, so searches are complete -/
  ordered : a.body.ordered true 0 maxCode = true
  /-- the key belongs to the identifier -/
  key : a.key = strCode a.eli
  /-- the catalogue lists the act with the same status -/
  listed : ∃ d, ⟨a.key, a.status, d⟩ ∈ c.entries

def Act.check (c : Catalogue) (a : Act) : Bool :=
  cond (a.body.ordered true 0 maxCode) (cond (Nat.beq a.key (strCode a.eli))
    (c.hasStatus a.key a.status) false) false

theorem Act.check_iff {c : Catalogue} {lo hi} (hc : c.ordered lo hi = true) {a : Act} :
    a.check c = true ↔ a.WellFormed c := by
  simp only [check, Bool.cond_eq_ite]
  constructor
  · intro h
    simp at h
    exact ⟨h.1, h.2.1, (Catalogue.hasStatus_iff hc).mp h.2.2⟩
  · intro h
    simp [h.ordered, ← h.key, (Catalogue.hasStatus_iff hc).mpr h.listed]

theorem Act.live_sound {a : Act} {p : List Nat} (h : a.live p = true) : a.Live p := by
  cases p with
  | nil => exact .inl rfl
  | cons d q =>
    simp only [live] at h
    split at h
    · simp at h
    · rename_i i e
      exact .inr ⟨i, Forest.find_sound e, by simpa using h⟩

theorem Act.live_iff {a : Act} (ho : a.body.ordered true 0 maxCode = true) {p : List Nat} :
    a.live p = true ↔ a.Live p := by
  refine ⟨live_sound, ?_⟩
  rintro (rfl | ⟨i, h, hi⟩)
  · rfl
  · cases p with
    | nil => rfl
    | cons d q => simp [live, Forest.find_complete ho h, hi]

/-- `Ref.check` accepts only valid references; no assumption about the acts is needed. -/
theorem Ref.check_sound {r : Ref} (h : r.check = true) : r.Valid := by
  simp only [check, Bool.cond_eq_ite] at h
  simp at h
  exact ⟨Act.live_sound h.1, Status.isInForce_iff.mp h.2.1, Act.live_sound h.2.2⟩

/-- For well-formed acts it accepts all of them: a rejection is a proof of a fault. -/
theorem Ref.check_iff {r : Ref} {c c' : Catalogue} (hs : r.src.WellFormed c)
    (ht : r.tgt.WellFormed c') : r.check = true ↔ r.Valid := by
  refine ⟨check_sound, fun ⟨h1, h2, h3⟩ => ?_⟩
  simp [check, (Act.live_iff hs.ordered).mpr h1, (Act.live_iff ht.ordered).mpr h3, h2,
    Status.isInForce]

/-- Every reference of the list is valid. -/
def AllValid (rs : List Ref) : Prop := ∀ r ∈ rs, r.Valid

theorem checkRefs_sound : ∀ {rs : List Ref}, checkRefs rs = true → AllValid rs
  | [], _, _, h => by simp at h
  | r :: rs, h, x, hx => by
      simp only [checkRefs, Bool.cond_eq_ite] at h
      simp at h
      rcases List.mem_cons.mp hx with rfl | hx
      · exact Ref.check_sound h.1
      · exact checkRefs_sound h.2 x hx

end CzLaw
