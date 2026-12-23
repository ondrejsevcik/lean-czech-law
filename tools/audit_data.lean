import CzLaw.Corpus
import CzLaw.References
/-! Prints checksums of the Lean data for tools/audit_data.py. -/

open Lean Elab Command CzLaw CzLaw.Syntax

namespace CzLawAudit

def mix (h : UInt64) (n : Nat) : UInt64 := (h + n.toUInt64) * 1000003 + 7

/-- Sum over all provisions of a hash of path and info, and their number. -/
partial def walk (e : Expr) (pre : UInt64) (acc : UInt64 × Nat) : UInt64 × Nat :=
  match e with
  | .app (.app (.app (.app (.app (.const ``Forest.node _) l) (.lit (.natVal k))) (.lit (.natVal i))) c) r =>
    let h := mix pre k
    walk r pre (walk c h (walk l pre (acc.1 + mix h i, acc.2 + 1)))
  | .app (.app (.app (.app (.const ``Forest.box _) (.lit (.natVal k))) (.lit (.natVal i))) c) r =>
    let h := mix pre k
    walk r pre (walk c h (acc.1 + mix h i, acc.2 + 1))
  | _ => acc

partial def hashList (e : Expr) (h : UInt64) : UInt64 :=
  match e with
  | .app (.app (.app (.const ``List.cons _) _) (.lit (.natVal n))) r => hashList r (mix h n)
  | _ => h

partial def refsOf (e : Expr) (acc : Array (Name × UInt64)) : Array (Name × UInt64) :=
  match e with
  | .app (.app (.app (.const ``List.cons _) _)
      (.app (.app (.app (.app (.const ``Ref.mk _) (.const s _)) p) (.const t _)) q)) r =>
    refsOf r (acc.push (s, hashList q (mix (hashList p 1) (strCode t.toString))))
  | _ => acc

partial def catalogueOf (e : Expr) (acc : UInt64 × Nat) : UInt64 × Nat :=
  match e with
  | .app (.app (.app (.app (.app (.const ``Catalogue.node _) l) (.lit (.natVal k))) (.const s _))
      (.lit (.natVal d))) r =>
    let st := if s == ``Status.inForce then 0 else if s == ``Status.repealed then 1 else 2
    catalogueOf r (catalogueOf l (acc.1 + mix (mix (mix 1 k) st) d, acc.2 + 1))
  | _ => acc

run_cmd
  let env ← getEnv
  let str := fun (e : Expr) => match e with
    | .lit (.strVal s) => s
    | _ => "?"
  for n in constantsOf env (.const ``Act []) do
    let some (.defnInfo d) := env.find? n | continue
    let a := d.value.getAppArgs
    let (s, c) := walk a[8]! 1 (0, 0)
    IO.println s!"ACT {n} {str a[0]!} {s} {c} {str a[2]!}"
  let mut sums : Std.HashMap Name (UInt64 × Nat) := {}
  for n in constantsOf env (.app (.const ``List [0]) (.const ``Ref [])) do
    let some (.defnInfo d) := env.find? n | continue
    for (s, h) in refsOf d.value #[] do
      let (x, c) := sums.getD s (0, 0)
      sums := sums.insert s (x + h, c + 1)
  for (n, s, c) in sums do IO.println s!"REFS {n} {s} {c}"
  let some (.defnInfo d) := env.find? `CzLaw.catalogue | throwError "no catalogue"
  let (s, c) := catalogueOf d.value (0, 0)
  IO.println s!"CATALOGUE {s} {c}"

end CzLawAudit
