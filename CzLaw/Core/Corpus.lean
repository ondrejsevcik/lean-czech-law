import CzLaw.Core.Sound

/-! # The corpus as a whole

Trees over all acts and over all reference lists, so that statements about thousands of generated
theorems have proofs of logarithmic depth. -/

namespace CzLaw

/-- All formalized acts, as a search tree by key. -/
inductive Corpus where
  | leaf
  | node (left : Corpus) (act : Act) (right : Corpus)

def Corpus.acts : Corpus → List Act
  | .leaf => []
  | .node l a r => l.acts ++ a :: r.acts

def Corpus.find : Corpus → Nat → Option Act
  | .leaf, _ => none
  | .node l a r, x => cond (Nat.beq x a.key) (some a) (cond (Nat.ble x a.key) (l.find x) (r.find x))

/-- Every act of the corpus has the property; shaped like the tree so that proofs stay shallow. -/
def Corpus.All (P : Act → Prop) : Corpus → Prop
  | .leaf => True
  | .node l a r => l.All P ∧ P a ∧ r.All P

theorem Corpus.All.mem {P : Act → Prop} : ∀ {c : Corpus}, c.All P → ∀ a ∈ c.acts, P a
  | .leaf, _, _, h => by simp [acts] at h
  | .node l b r, ⟨hl, hb, hr⟩, a, h => by
      simp only [acts, List.mem_append, List.mem_cons] at h
      rcases h with h | rfl | h
      · exact hl.mem a h
      · exact hb
      · exact hr.mem a h

theorem Corpus.find_sound : ∀ {c : Corpus} {x a}, c.find x = some a → a ∈ c.acts ∧ a.key = x
  | .leaf, _, _, h => by simp [find] at h
  | .node l b r, x, a, h => by
      simp only [acts, List.mem_append, List.mem_cons]
      simp only [find, Bool.cond_eq_ite, Nat.beq_eq] at h
      split at h
      · rename_i e; cases h; exact ⟨.inr (.inl rfl), e.symm⟩
      · split at h
        · have := find_sound h; exact ⟨.inl this.1, this.2⟩
        · have := find_sound h; exact ⟨.inr (.inr this.1), this.2⟩

/-- Every act the catalogue lists as in force is in the corpus. -/
def Catalogue.coveredBy (c : Corpus) : Catalogue → Bool
  | .leaf => true
  | .node l k s _ r =>
      cond (l.coveredBy c) (cond (cond s.isInForce (c.find k).isSome true) (r.coveredBy c) false) false

theorem Catalogue.coveredBy_sound {c : Corpus} : ∀ {t : Catalogue}, t.coveredBy c = true →
    ∀ e ∈ t.entries, e.status = .inForce → ∃ a ∈ c.acts, a.key = e.key
  | .leaf, _, _, h, _ => by simp [entries] at h
  | .node l k s d r, h, e, he, hs => by
      simp only [coveredBy, Bool.cond_eq_ite] at h
      simp at h
      obtain ⟨h1, h2, h3⟩ := h
      rcases Catalogue.mem_node.mp he with he | rfl | he
      · exact coveredBy_sound h1 e he hs
      · have := h2.resolve_left (by simp [Status.isInForce_iff.mpr hs])
        obtain ⟨a, ha⟩ := Option.isSome_iff_exists.mp this
        exact ⟨a, Corpus.find_sound ha⟩
      · exact coveredBy_sound h3 e he hs

/-- All reference lists, as a tree. -/
inductive References where
  | leaf
  | node (left : References) (refs : List Ref) (right : References)

def References.list : References → List Ref
  | .leaf => []
  | .node l rs r => l.list ++ rs ++ r.list

def References.AllValid : References → Prop
  | .leaf => True
  | .node l rs r => l.AllValid ∧ CzLaw.AllValid rs ∧ r.AllValid

theorem References.AllValid.mem : ∀ {t : References}, t.AllValid → ∀ r ∈ t.list, r.Valid
  | .leaf, _, _, h => by simp [list] at h
  | .node l rs r, ⟨hl, hs, hr⟩, x, h => by
      simp only [list, List.mem_append] at h
      rcases h with (h | h) | h
      · exact hl.mem x h
      · exact hs x h
      · exact hr.mem x h

end CzLaw
