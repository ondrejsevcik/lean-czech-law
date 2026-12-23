import CzLaw.Core.Sound

/-! # Faults

Each proposition says what is wrong in terms of the acts themselves; each `…_of_check` theorem turns a
cheap kernel computation into a proof of it. Paths and citations are written with `Step`s, so a
theorem can be read without knowing the number coding. -/

namespace CzLaw

/-- `src` in force contains a provision `srcPath` (empty: the act as a whole). -/
def Act.Speaks (a : Act) (path : List Step) : Prop :=
  a.status = .inForce ∧ (path = [] ∨ a.Has path)

/-- `src`, in force, contains the provision `srcPath`; the act `tgt` is in force too; but no
provision of `tgt` can be cited as `cite`, even if every part, title or division is passed over. -/
structure MissingProvision (src : Act) (srcPath : List Step) (tgt : Act) (cite : List Step) : Prop where
  source : src.Speaks srcPath
  target : tgt.status = .inForce
  missing : ¬ tgt.Citable cite

/-- `src` refers to a provision of which e-Sbírka keeps only the placeholder "zrušen". -/
structure RepealedProvision (src : Act) (srcPath : List Step) (tgt : Act) (tgtPath : List Step) :
    Prop where
  source : src.Speaks srcPath
  target : tgt.status = .inForce
  /-- `info` is odd: repealed -/
  placeholder : ∃ info, tgt.At (tgtPath.map Step.code) info ∧ info % 2 = 1

/-- `src`, in force, contains `srcPath`; the act `eli` stands in the catalogue as repealed,
`date` being its first day without force (`YYYYMMDD`, 0 if e-Sbírka gives none). It has no other entry. -/
structure RepealedAct (c : Catalogue) (src : Act) (srcPath : List Step) (eli : String) (date : Nat) :
    Prop where
  source : src.Speaks srcPath
  listed : ⟨strCode eli, .repealed, date⟩ ∈ c.entries
  only : ∀ e ∈ c.entries, e.key = strCode eli → e = ⟨strCode eli, .repealed, date⟩

/-- The same for an act that is not yet in force; `date` is its first day of force. -/
structure FutureAct (c : Catalogue) (src : Act) (srcPath : List Step) (eli : String) (date : Nat) :
    Prop where
  source : src.Speaks srcPath
  listed : ⟨strCode eli, .notYet, date⟩ ∈ c.entries
  only : ∀ e ∈ c.entries, e.key = strCode eli → e = ⟨strCode eli, .notYet, date⟩

/-- `src`, in force, contains `srcPath`; the catalogue has no act `eli` at all. -/
structure MissingAct (c : Catalogue) (src : Act) (srcPath : List Step) (eli : String) : Prop where
  source : src.Speaks srcPath
  missing : ∀ e ∈ c.entries, e.key ≠ strCode eli

/-- Two different provisions of an act in force stand directly under the same `parent` and bear the
same designation, e.g. two `písm. o)`. -/
structure DuplicateSiblings (a : Act) (parent : List Step) (s t : Step) : Prop where
  inForce : a.status = .inForce
  different : s ≠ t
  same : s.kind = t.kind ∧ s.label = t.label
  first : a.Has (parent ++ [s])
  second : a.Has (parent ++ [t])

/-- Two different provisions of an act in force can both be cited as `cite`, e.g. a `§ 5` in two
parts of the act. -/
structure AmbiguousCitation (a : Act) (p q : List Step) (cite : List Step) : Prop where
  inForce : a.status = .inForce
  different : p ≠ q
  first : a.Has p ∧ Reads (p.map Step.code) (cite.map Step.designation)
  second : a.Has q ∧ Reads (q.map Step.code) (cite.map Step.designation)

/-- The numbering under `parent` jumps: `before` and `after` exist, and no provision directly under
`parent` bears the designation `gap`. That `gap` is due between the two is for the reader to see. -/
structure NumberingGap (a : Act) (parent : List Step) (before gap after : Step) : Prop where
  inForce : a.status = .inForce
  first : a.Has (parent ++ [before])
  second : a.Has (parent ++ [after])
  missing : ∀ x info, desig x = gap.designation → ¬ a.At (parent.map Step.code ++ [x]) info

/-! ## Checks -/

def Act.speaks (a : Act) (path : List Step) : Bool :=
  a.status.isInForce && (match path with
    | [] => true
    | _ :: _ => (a.body.find (path.map Step.code)).isSome)

theorem Act.has_of_find {a : Act} {p : List Step}
    (h : (a.body.find (p.map Step.code)).isSome = true) : a.Has p := by
  obtain ⟨i, h⟩ := Option.isSome_iff_exists.mp h
  exact ⟨i, Forest.find_sound h⟩

theorem Act.speaks_sound {a : Act} {p : List Step} (h : a.speaks p = true) : a.Speaks p := by
  simp only [speaks, Bool.and_eq_true] at h
  refine ⟨Status.isInForce_iff.mp h.1, ?_⟩
  cases p with
  | nil => exact .inl rfl
  | cons s p => exact .inr (has_of_find h.2)

theorem missingProvision_of_check {c : Catalogue} {src tgt : Act} {srcPath cite : List Step}
    (wf : tgt.WellFormed c)
    (h : (src.speaks srcPath && tgt.status.isInForce && !cite.isEmpty &&
      !tgt.body.citable (cite.map Step.designation)) = true) :
    MissingProvision src srcPath tgt cite := by
  simp only [Bool.and_eq_true, Bool.not_eq_true'] at h
  obtain ⟨⟨⟨h1, h2⟩, h3⟩, h4⟩ := h
  refine ⟨Act.speaks_sound h1, Status.isInForce_iff.mp h2, fun hc => ?_⟩
  have := (Forest.citable_iff wf.ordered (by cases cite <;> simp_all)).mpr hc
  simp [h4] at this

theorem repealedProvision_of_check {src tgt : Act} {srcPath tgtPath : List Step}
    (h : (src.speaks srcPath && tgt.status.isInForce &&
      (match tgt.body.find (tgtPath.map Step.code) with
        | none => false
        | some i => Nat.beq (i % 2) 1)) = true) :
    RepealedProvision src srcPath tgt tgtPath := by
  simp only [Bool.and_eq_true] at h
  refine ⟨Act.speaks_sound h.1.1, Status.isInForce_iff.mp h.1.2, ?_⟩
  have h := h.2
  split at h
  · simp at h
  · rename_i i e
    exact ⟨i, Forest.find_sound e, Nat.eq_of_beq_eq_true h⟩

private theorem listed_of_find {c : Catalogue} {lo hi x s d} (hc : c.ordered lo hi = true)
    (h : c.find x = some (s, d)) :
    ⟨x, s, d⟩ ∈ c.entries ∧ ∀ e ∈ c.entries, e.key = x → e = ⟨x, s, d⟩ :=
  ⟨Catalogue.find_sound h, fun _ he hx => Catalogue.entry_unique hc he (Catalogue.find_sound h) hx⟩

def Catalogue.lists (c : Catalogue) (eli : String) (s : Status) (date : Nat) : Bool :=
  match c.find (strCode eli) with
  | none => false
  | some (t, d) => Nat.beq t.code s.code && Nat.beq d date

private theorem find_of_lists {c : Catalogue} {eli s date} (h : c.lists eli s date = true) :
    c.find (strCode eli) = some (s, date) := by
  unfold Catalogue.lists at h
  split at h
  · simp at h
  · rename_i t d e
    simp only [Bool.and_eq_true] at h
    rw [e, Status.code_injective (Nat.eq_of_beq_eq_true h.1), Nat.eq_of_beq_eq_true h.2]

theorem repealedAct_of_check {c : Catalogue} {lo hi} (hc : c.ordered lo hi = true) {src : Act}
    {srcPath : List Step} {eli : String} {date : Nat}
    (h : (src.speaks srcPath && c.lists eli .repealed date) = true) :
    RepealedAct c src srcPath eli date := by
  simp only [Bool.and_eq_true] at h
  have := listed_of_find hc (find_of_lists h.2)
  exact ⟨Act.speaks_sound h.1, this.1, this.2⟩

theorem futureAct_of_check {c : Catalogue} {lo hi} (hc : c.ordered lo hi = true) {src : Act}
    {srcPath : List Step} {eli : String} {date : Nat}
    (h : (src.speaks srcPath && c.lists eli .notYet date) = true) :
    FutureAct c src srcPath eli date := by
  simp only [Bool.and_eq_true] at h
  have := listed_of_find hc (find_of_lists h.2)
  exact ⟨Act.speaks_sound h.1, this.1, this.2⟩

theorem missingAct_of_check {c : Catalogue} {lo hi} (hc : c.ordered lo hi = true) {src : Act}
    {srcPath : List Step} {eli : String}
    (h : (src.speaks srcPath && (c.find (strCode eli)).isNone) = true) :
    MissingAct c src srcPath eli := by
  simp only [Bool.and_eq_true, Option.isNone_iff_eq_none] at h
  exact ⟨Act.speaks_sound h.1, (Catalogue.find_eq_none hc).mp h.2⟩

theorem duplicateSiblings_of_check {a : Act} {parent : List Step} {s t : Step}
    (h : (a.status.isInForce && Nat.beq s.kind.code t.kind.code && s.label == t.label &&
      !Nat.beq s.occurrence t.occurrence && (a.body.find ((parent ++ [s]).map Step.code)).isSome &&
      (a.body.find ((parent ++ [t]).map Step.code)).isSome) = true) :
    DuplicateSiblings a parent s t := by
  simp only [Bool.and_eq_true, Bool.not_eq_true', beq_iff_eq] at h
  obtain ⟨⟨⟨⟨⟨h1, h2⟩, h3⟩, h4⟩, h5⟩, h6⟩ := h
  refine ⟨Status.isInForce_iff.mp h1, ?_, ⟨Kind.code_injective (Nat.eq_of_beq_eq_true h2), h3⟩,
    Act.has_of_find h5, Act.has_of_find h6⟩
  rintro rfl
  simp at h4

/-- Decides `Reads`. -/
def reads : List Nat → List Nat → Bool
  | [], [] => true
  | [], _ :: _ => false
  | k :: p, [] => isLayout (desig k) && reads p []
  | k :: p, d :: q => (Nat.beq d (desig k) && reads p q) || (isLayout (desig k) && reads p (d :: q))

theorem reads_sound : ∀ {p q : List Nat}, reads p q = true → Reads p q
  | [], [], _ => .done
  | [], _ :: _, h => by simp [reads] at h
  | k :: p, [], h => by
      simp only [reads, Bool.and_eq_true] at h
      exact .skip h.1 (reads_sound h.2)
  | k :: p, d :: q, h => by
      simp only [reads, Bool.and_eq_true, Bool.or_eq_true] at h
      rcases h with h | h
      · rw [Nat.eq_of_beq_eq_true h.1]; exact .step (reads_sound h.2)
      · exact .skip h.1 (reads_sound h.2)

theorem ambiguousCitation_of_check {a : Act} {p q cite : List Step}
    (h : (a.status.isInForce && decide (p ≠ q) &&
      (a.body.find (p.map Step.code)).isSome && (a.body.find (q.map Step.code)).isSome &&
      reads (p.map Step.code) (cite.map Step.designation) &&
      reads (q.map Step.code) (cite.map Step.designation)) = true) :
    AmbiguousCitation a p q cite := by
  simp only [Bool.and_eq_true, decide_eq_true_eq] at h
  obtain ⟨⟨⟨⟨⟨h1, h2⟩, h3⟩, h4⟩, h5⟩, h6⟩ := h
  exact ⟨Status.isInForce_iff.mp h1, h2, ⟨Act.has_of_find h3, reads_sound h5⟩,
    ⟨Act.has_of_find h4, reads_sound h6⟩⟩

/-- Is there a provision directly in this sibling group with designation `d`? -/
def Forest.hasDesig : Forest → Nat → Bool
  | .leaf, _ => false
  | .node l k _ _ r, d => Nat.beq (desig k) d || l.hasDesig d || r.hasDesig d
  | .box k _ _ r, d => Nat.beq (desig k) d || r.hasDesig d

/-- Sibling group under a path. -/
def Forest.group : Forest → List Nat → Option Forest
  | t, [] => some t
  | .leaf, _ :: _ => none
  | .node l k _ c r, d :: q =>
      cond (Nat.beq d k) (c.group q) (cond (Nat.ble d k) (l.group (d :: q)) (r.group (d :: q)))
  | .box k _ c r, d :: q => cond (Nat.beq d k) (c.group q) (r.group (d :: q))

namespace Forest

theorem hasDesig_complete : ∀ {t : Forest} {x p i}, (x :: p, i) ∈ t.provisions →
    t.hasDesig (desig x) = true
  | leaf, _, _, _, h => by simp [provisions] at h
  | node l k i' c r, x, p, i, h => by
      simp only [hasDesig, Bool.or_eq_true]
      rcases mem_node.mp h with h | ⟨e, _⟩ | ⟨q, e, _⟩ | h
      · exact .inl (.inr (hasDesig_complete h))
      · cases e; simp
      · cases e; simp
      · exact .inr (hasDesig_complete h)
  | box k i' c r, x, p, i, h => by
      simp only [hasDesig, Bool.or_eq_true]
      rcases mem_box.mp h with ⟨e, _⟩ | ⟨q, e, _⟩ | h
      · cases e; simp
      · cases e; simp
      · exact .inr (hasDesig_complete h)

/-- Everything under a path is in the group found for that path. -/
theorem group_complete : ∀ {t : Forest} {top lo hi} {path : List Nat} {x p i},
    t.ordered top lo hi = true → (path ++ x :: p, i) ∈ t.provisions →
    ∃ g, t.group path = some g ∧ (x :: p, i) ∈ g.provisions
  | t, _, _, _, [], _, _, _, _, h => ⟨t, by cases t <;> rfl, h⟩
  | leaf, _, _, _, _ :: _, _, _, _, _, h => by simp [provisions] at h
  | node l k i' c r, top, lo, hi, d :: q, x, p, i, ho, h => by
      obtain ⟨_, _, _, hl, hr, hc⟩ := ordered_node ho
      simp only [group, Bool.cond_eq_ite, Nat.beq_eq, Nat.ble_eq]
      rcases mem_node.mp h with h | ⟨e, _⟩ | ⟨q', e, h⟩ | h
      · have b := (ordered_bounds hl h).2.1
        rw [ite_eq_right (by omega), ite_eq_left (by omega)]
        exact group_complete hl h
      · simp at e
      · cases e
        rw [ite_eq_left rfl]
        exact group_complete hc h
      · have b := (ordered_bounds hr h).1
        rw [ite_eq_right (by omega), ite_eq_right (by omega)]
        exact group_complete hr h
  | box k i' c r, top, lo, hi, d :: q, x, p, i, ho, h => by
      obtain ⟨_, _, hk, hc, hr⟩ := ordered_box ho
      simp only [group, Bool.cond_eq_ite, Nat.beq_eq]
      rcases mem_box.mp h with ⟨e, _⟩ | ⟨q', e, h⟩ | h
      · simp at e
      · cases e
        rw [ite_eq_left rfl]
        exact group_complete hc h
      · have : d ≠ k := fun e => by
          have := ordered_top hr h (e ▸ hk)
          omega
        rw [ite_eq_right this]
        exact group_complete hr h

end Forest

theorem numberingGap_of_check {c : Catalogue} {a : Act} {parent : List Step}
    {before gap after : Step} (wf : a.WellFormed c)
    (h : (a.status.isInForce && (a.body.find ((parent ++ [before]).map Step.code)).isSome &&
      (a.body.find ((parent ++ [after]).map Step.code)).isSome &&
      (match a.body.group (parent.map Step.code) with
        | none => false
        | some g => !g.hasDesig gap.designation)) = true) :
    NumberingGap a parent before gap after := by
  simp only [Bool.and_eq_true] at h
  obtain ⟨⟨⟨h1, h2⟩, h3⟩, h4⟩ := h
  refine ⟨Status.isInForce_iff.mp h1, Act.has_of_find h2, Act.has_of_find h3, ?_⟩
  intro x info e hx
  obtain ⟨g, hg, hx⟩ := Forest.group_complete wf.ordered hx
  rw [hg, ← e] at h4
  simp [Forest.hasDesig_complete hx] at h4

end CzLaw
