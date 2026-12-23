import CzLaw.Core.Model

/-! # Checkers

Boolean functions the kernel can evaluate in logarithmic time. Nothing here is trusted: `Sound.lean`
proves what a result of `true` or `false` means. They use `Nat.beq`, `Nat.ble` and `cond` directly,
because the kernel evaluates these on number literals without unfolding type class instances. -/

namespace CzLaw

/-- Bound for all codes in a tree; only limits what `ordered` accepts. -/
def maxCode : Nat := 2 ^ 2048

/-- Tree well-formed for searching. At the beginning of a sibling group (`top`) stands the chain of
layout provisions, codes strictly increasing from `lo`; all other siblings form a search tree with
codes strictly increasing, `lo ≤ code < hi`. So no two provisions share a path. -/
def Forest.ordered : Forest → (top : Bool) → (lo hi : Nat) → Bool
  | .leaf, _, _, _ => true
  | .node l k _ c r, top, lo, hi =>
      cond (Nat.ble (cond top 0 lo) k) (cond (Nat.ble k.succ hi) (cond (isLayout (desig k)) false
        (cond (l.ordered false (cond top 0 lo) k) (cond (r.ordered false k.succ hi)
          (c.ordered true 0 maxCode) false) false)) false) false
  | .box k _ c r, top, lo, _ =>
      cond top (cond (Nat.ble lo k) (cond (isLayout (desig k)) (cond (c.ordered true 0 maxCode)
        (r.ordered true k.succ maxCode) false) false) false) false

/-- `info` of the provision with exactly this path, if there is one. -/
def Forest.find : Forest → List Nat → Option Nat
  | .leaf, _ => none
  | .node l k i c r, p =>
      match p with
      | [] => none
      | d :: q =>
        cond (Nat.beq d k)
          (match q with
            | [] => some i
            | _ :: _ => c.find q)
          (cond (Nat.ble d k) (l.find p) (r.find p))
  | .box k i c r, p =>
      match p with
      | [] => none
      | d :: q =>
        cond (Nat.beq d k)
          (match (match q with
            | [] => some i
            | _ :: _ => c.find q) with
            | some j => some j
            | none => r.find p)
          (r.find p)

/-- Can some provision be cited like this? `cite` holds designations. Layout provisions are passed
through, the rest is searched by binary search; on equal designation both sides are searched too,
because duplicates sit there. -/
def Forest.citable : Forest → List Nat → Bool
  | .leaf, _ => false
  | .node l k _ c r, p =>
      match p with
      | [] => false
      | d :: q =>
        cond (Nat.beq d (desig k))
          (cond (match q with
            | [] => true
            | _ :: _ => c.citable q) true (cond (l.citable p) true (r.citable p)))
          (cond (Nat.ble d (desig k)) (l.citable p) (r.citable p))
  | .box k _ c r, p =>
      match p with
      | [] => false
      | d :: q =>
        cond (cond (Nat.beq d (desig k))
            (match q with
              | [] => true
              | _ :: _ => c.citable q) false) true
          (cond (c.citable p) true (r.citable p))

def Status.isInForce : Status → Bool
  | .inForce => true
  | _ => false

/-- Is the path empty, or that of a provision which is not a "zrušen" placeholder? -/
def Act.live (a : Act) (p : List Nat) : Bool :=
  match p with
  | [] => true
  | _ :: _ =>
    match a.body.find p with
    | none => false
    | some i => Nat.beq (i % 2) 0

def Ref.check (r : Ref) : Bool :=
  cond (r.src.live r.srcPath) (cond r.tgt.status.isInForce (r.tgt.live r.tgtPath) false) false

def checkRefs : List Ref → Bool
  | [] => true
  | r :: rs => cond r.check (checkRefs rs) false

/-- Keys strictly increasing, `lo ≤ key < hi`. -/
def Catalogue.ordered : Catalogue → (lo hi : Nat) → Bool
  | .leaf, _, _ => true
  | .node l k _ _ r, lo, hi =>
      cond (Nat.ble lo k) (cond (Nat.ble k.succ hi)
        (cond (l.ordered lo k) (r.ordered k.succ hi) false) false) false

def Catalogue.find : Catalogue → Nat → Option (Status × Nat)
  | .leaf, _ => none
  | .node l k s d r, x =>
      cond (Nat.beq x k) (some (s, d)) (cond (Nat.ble x k) (l.find x) (r.find x))

def Status.code : Status → Nat
  | .inForce => 0 | .repealed => 1 | .notYet => 2

/-- Does the catalogue list `key` with this status? -/
def Catalogue.hasStatus (c : Catalogue) (key : Nat) (s : Status) : Bool :=
  match c.find key with
  | none => false
  | some (t, _) => Nat.beq t.code s.code

end CzLaw
