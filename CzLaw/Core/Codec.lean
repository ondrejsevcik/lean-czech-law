import CzLaw.Core.Model

/-! # The number coding is faithful

Different steps have different codes, and different act identifiers have different keys. So a theorem
about codes is a theorem about designations, and "no provision has this code" cannot be true merely
because two labels were confused. -/

namespace CzLaw

theorem Kind.code_lt (k : Kind) : k.code < 64 := by cases k <;> decide

theorem Kind.code_injective {a b : Kind} (h : a.code = b.code) : a = b := by
  cases a <;> cases b <;> first | rfl | (exact absurd h (by decide))

/-- Layout is exactly the first group of kinds. -/
theorem isLayout_iff (s : Step) : isLayout s.designation = true ↔ s.kind.code < 16 := by
  have := s.kind.code_lt
  simp only [isLayout, Step.designation, Nat.blt_eq]
  omega

/-- Reversed digits; easier to reason about than the accumulator. -/
private def digits : List UInt8 → Nat
  | [] => 0
  | b :: bs => digits bs * 256 + b.toNat

private theorem bytesCode_eq (l : List UInt8) (m : List UInt8) :
    bytesCode l (digits m) = digits (l.reverse ++ m) := by
  induction l generalizing m with
  | nil => rfl
  | cons b bs ih =>
    have := ih (b :: m)
    simpa [bytesCode, digits] using this

private theorem digits_injective : ∀ {l m : List UInt8}, (∀ b ∈ l, b ≠ 0) → (∀ b ∈ m, b ≠ 0) →
    digits l = digits m → l = m
  | [], [], _, _, _ => rfl
  | [], b :: bs, _, hm, h => by
    have hb := hm b (by simp)
    have h2 := b.toNat_lt
    have : b.toNat ≠ 0 := fun e => hb (UInt8.toNat_inj.mp (by simpa using e))
    simp only [digits] at h; omega
  | b :: bs, [], hl, _, h => by
    have hb := hl b (by simp)
    have : b.toNat ≠ 0 := fun e => hb (UInt8.toNat_inj.mp (by simpa using e))
    simp only [digits] at h; omega
  | b :: bs, c :: cs, hl, hm, h => by
    have h1 := b.toNat_lt
    have h2 := c.toNat_lt
    simp only [digits] at h
    have e : b.toNat = c.toNat := by omega
    have e' : digits bs = digits cs := by omega
    rw [UInt8.toNat_inj.mp e, digits_injective (fun x hx => hl x (by simp [hx]))
      (fun x hx => hm x (by simp [hx])) e']

/-- No NUL byte. True for every label and identifier; the elaborator refuses others. -/
def Clean (s : String) : Prop := ∀ b ∈ s.toByteArray.data.toList, b ≠ 0

instance (s : String) : Decidable (Clean s) := inferInstanceAs (Decidable (∀ b ∈ _, _))

theorem strCode_injective {s t : String} (hs : Clean s) (ht : Clean t)
    (h : strCode s = strCode t) : s = t := by
  have key : ∀ l : List UInt8, bytesCode l 0 = digits l.reverse := fun l => by
    simpa [digits] using bytesCode_eq l []
  unfold strCode at h
  rw [key, key] at h
  have := digits_injective (by simpa [Clean] using hs) (by simpa [Clean] using ht) h
  have := List.reverse_inj.mp this
  exact String.toByteArray_inj.mp (ByteArray.ext (Array.toList_inj.mp this))

/-- Equal codes, equal steps. -/
theorem Step.code_injective {s t : Step} (hs : Clean s.label) (ht : Clean t.label)
    (os : s.occurrence < 4096) (ot : t.occurrence < 4096) (h : s.code = t.code) : s = t := by
  have h1 := s.kind.code_lt
  have h2 := t.kind.code_lt
  unfold Step.code Step.designation at h
  have a : strCode s.label = strCode t.label := by omega
  have b : s.kind.code = t.kind.code := by omega
  have c : s.occurrence = t.occurrence := by omega
  cases s; cases t
  simp_all only [Step.mk.injEq]
  exact ⟨Kind.code_injective b, strCode_injective hs ht a, trivial⟩

/-- The designation part of a code is the designation of the step. -/
theorem Step.desig_code (s : Step) (h : s.occurrence < 4096) : desig s.code = s.designation := by
  unfold desig Step.code; omega

end CzLaw
