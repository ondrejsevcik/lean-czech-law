/-! Axiom audit; run through tools/audit_axioms.py, which puts the imports of all modules in front.

Walks everything the project's declarations depend on, once, and fails if it meets an axiom other than
the three standard ones. `sorry` shows up as `sorryAx`, `native_decide` as `Lean.ofReduceBool`,
`Lean.trustCompiler` or an axiom of its own; a custom `axiom` under its name. -/

open Lean Elab Command

namespace CzLawAudit

def allowed : List Name := [`propext, `Classical.choice, `Quot.sound]

/-- Axioms reachable from `start`; `seen` is shared between calls. -/
partial def visit (env : Environment) (start : Name) (seen : NameSet) : NameSet × Array Name := Id.run do
  let mut seen := seen
  let mut todo := #[start]
  let mut axioms := #[]
  while h : todo.size > 0 do
    let n := todo[todo.size - 1]
    todo := todo.pop
    if seen.contains n then continue
    seen := seen.insert n
    let some info := env.find? n | continue
    if info matches .axiomInfo _ then axioms := axioms.push n
    let mut used := info.type.getUsedConstants
    if let some v := info.value? (allowOpaque := true) then used := used ++ v.getUsedConstants
    if let .inductInfo i := info then used := used ++ i.ctors.toArray
    for u in used do
      unless seen.contains u do todo := todo.push u
  return (seen, axioms)

run_cmd
  let env ← getEnv
  let mut seen : NameSet := {}
  let mut found : Array (Name × Name) := #[]
  let mut counts : Std.TreeMap String Nat := {}
  let bump := fun (m : Std.TreeMap String Nat) k => m.insert k (m.getD k 0 + 1)
  let mut mine : Array (Name × ConstantInfo) := #[]
  for (n, i) in env.constants.map₁.toList do
    let some idx := env.getModuleIdxFor? n | continue
    if env.header.moduleNames[idx]!.getRoot == `CzLaw then mine := mine.push (n, i)
  for (n, i) in mine do
    let (s, ax) := visit env n seen
    seen := s
    for a in ax do found := found.push (n, a)
    if i matches .thmInfo _ then
      counts := bump counts "theorems"
      let some idx := env.getModuleIdxFor? n | continue
      let area := (env.header.moduleNames[idx]!.components.getD 1 `Core).toString
      counts := bump counts s!"theorems_{area}"
    if i.isUnsafe && !(n.components.any (·.toString.startsWith "_")) then
      counts := bump counts "unsafe"
  let used := found.map (·.2)
  for a in allowed do
    if used.contains a then counts := bump counts s!"uses_{a}"
  let bad := found.filter fun (_, a) => !allowed.contains a
  let fields := counts.toList.map fun (k, v) => s!"\"{k}\": {v}"
  IO.println ("AUDIT {" ++ ", ".intercalate fields ++ "}")
  for (n, a) in bad do logError m!"{n} depends on the axiom {a}"

end CzLawAudit
