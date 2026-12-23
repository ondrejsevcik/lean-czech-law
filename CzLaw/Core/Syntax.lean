import Lean
import CzLaw.Core.Corpus
import CzLaw.Core.Fault

/-! # Notation for the generated files

The generated files hold acts as an outline that reads like the law itself:

    czech_act a2006_262 r#"
    eli sb/2006/262
    citation 262/2006 Sb.
    title Zákon zákoník práce
    …
    body
    norma 6660600
     cast_2 6661000
      § 52 6661131
       c) 6661137
    "#

One line is one provision: designation, then the e-Sbírka fragment id, then `x` if only the
placeholder "zrušen" is left. Indentation is nesting. `§ 52` = `par_52`, `(1)` = `odst_1`,
`c)` = `pism_c`, `4.` = `bod_4`; other kinds are written as in e-Sbírka (`cast_2`, `priloha_1`).
`:2` marks the second provision with the same designation.

These commands only *build* terms. They are not trusted: the resulting definitions are ordinary data,
and every theorem is checked by the kernel, which evaluates the checkers itself. -/

namespace CzLaw.Syntax
open Lean Elab Command

/-! ## Steps -/

def rawKinds : List (String × Kind) :=
  [("norma", .norma), ("novela", .novela), ("prilohy", .prilohy), ("prefix", .prefix),
   ("postfix", .postfix), ("zaver", .zaver), ("poznamkypodcarou", .poznamkypodcarou),
   ("cast", .cast), ("hlava", .hlava), ("dil", .dil), ("oddil", .oddil), ("pododdil", .pododdil),
   ("frag", .frag), ("par", .par), ("cl", .cl), ("odst", .odst), ("pism", .pism), ("bod", .bod),
   ("priloha", .priloha), ("pol", .pol), ("ppc", .ppc),
   ("other", .other)]

/-- Splits off an occurrence number `:n`. -/
def splitOccurrence (s : String) : String × Nat :=
  match (s.splitOn ":").reverse with
  | o :: l :: ls => match o.toNat? with
    | some n => (":".intercalate (l :: ls).reverse, n)
    | none => (s, 0)
  | _ => (s, 0)

def parseStep (s : String) : Except String Step := do
  let mk (k : Kind) (l : String) : Except String Step := do
    let (l, o) := splitOccurrence l
    unless o < 4096 do throw s!"occurrence number too large: {s}"
    if l.any (· == '\x00') then throw "NUL in label"
    return ⟨k, l, o⟩
  if s.isEmpty then throw "empty step"
  let cs := s.toList
  if s.startsWith "§ " then return ← mk .par (s.drop 2).toString
  match s.splitOn "_" with
  | [k] =>
    let (k', _) := splitOccurrence k
    if let some kind := rawKinds.lookup k' then
      return ← mk kind (k.drop k'.length).toString
  | k :: rest =>
    if let some kind := rawKinds.lookup k then return ← mk kind ("_".intercalate rest)
  | [] => pure ()
  let last := cs.getLast?
  let init := String.ofList cs.dropLast
  if cs.head? == some '(' && last == some ')' then return ← mk .odst (init.drop 1).toString
  if last == some ')' then return ← mk .pism init
  if last == some '.' then return ← mk .bod init
  mk .other s

def showStep (s : Step) : String :=
  let l := if s.occurrence == 0 then s.label else s!"{s.label}:{s.occurrence}"
  match s.kind with
  | .par => s!"§ {l}"
  | .odst => s!"({l})"
  | .pism => s!"{l})"
  | .bod => s!"{l}."
  | .other => if s.label.isEmpty then s!"other_{l}" else l
  | k => (rawKinds.find? (·.2 == k)).elim "" (·.1) ++ (if s.label.isEmpty then l else "_" ++ l)

/-- Inverse of `Step.code`, for display. -/
def decodeStep (code : Nat) : Step := Id.run do
  let d := desig code
  let kind := match (rawKinds.find? (·.2.code == d % 64)) with
    | some k => k.2
    | none => .other
  let mut n := d / 64
  let mut bytes : List UInt8 := []
  while n > 0 do
    bytes := n.toUInt8 :: bytes
    n := n / 256
  return ⟨kind, (String.fromUTF8? ⟨bytes.toArray⟩).getD "?", code % 4096⟩

def parsePath (s : String) : Except String (List Step) :=
  if s.isEmpty then return [] else (s.splitOn "/").mapM parseStep

/-! ## Terms -/

def natE (n : Nat) : Expr := .lit (.natVal n)
def strE (s : String) : Expr := .lit (.strVal s)
def natListE (l : List Nat) : Expr :=
  l.foldr (fun n e => mkApp3 (.const ``List.cons [0]) (.const ``Nat []) (natE n) e)
    (.app (.const ``List.nil [0]) (.const ``Nat []))
def listE (ty : Expr) (l : List Expr) : Expr :=
  l.foldr (fun n e => mkApp3 (.const ``List.cons [0]) ty n e) (.app (.const ``List.nil [0]) ty)
def statusE : Status → Expr
  | .inForce => .const ``Status.inForce []
  | .repealed => .const ``Status.repealed []
  | .notYet => .const ``Status.notYet []
def trueE : Expr := .const ``Bool.true []
/-- `rfl : true = true`; the kernel has to find that the checker evaluates to `true`. -/
def reflTrue : Expr := mkApp2 (.const ``Eq.refl [1]) (.const ``Bool []) trueE

def parseStatus : String → Except String Status
  | "in_force" => .ok .inForce
  | "repealed" => .ok .repealed
  | "not_yet" => .ok .notYet
  | s => .error s!"unknown status {s}"

/-- A line of the outline. -/
structure Line where
  depth : Nat
  code : Nat
  info : Nat
  deriving Inhabited

def parseLine (s : String) : Except String Line := do
  let body := s.trimAsciiStart.toString
  let depth := s.length - body.length
  let (body, dead) := if body.endsWith " x" then ((body.dropEnd 2).toString, 1) else (body, 0)
  let words := body.splitOn " "
  let some frag := words.getLast?.bind (·.toNat?) | throw s!"no fragment id: {s}"
  let step ← parseStep (" ".intercalate words.dropLast)
  return ⟨depth, step.code, 2 * frag + dead⟩

partial def balanced (a : Array (Nat × Nat × Expr)) (lo hi : Nat) : Expr :=
  if lo ≥ hi then .const ``Forest.leaf [] else
    let m := (lo + hi) / 2
    let (k, i, c) := a[m]!
    mkApp5 (.const ``Forest.node []) (balanced a lo m) (natE k) (natE i) c (balanced a (m + 1) hi)

/-- Builds the sibling group that starts at line `i` with the given depth. -/
partial def buildGroup (ls : Array Line) (i depth : Nat) : Except String (Expr × Nat) := do
  let mut i := i
  let mut boxes : Array (Nat × Nat × Expr) := #[]
  let mut nodes : Array (Nat × Nat × Expr) := #[]
  while i < ls.size && ls[i]!.depth ≥ depth do
    let l := ls[i]!
    if l.depth > depth then throw s!"bad indentation at line {i} of the body"
    let (c, j) ← buildGroup ls (i + 1) (depth + 1)
    if isLayout (desig l.code) then boxes := boxes.push (l.code, l.info, c)
    else nodes := nodes.push (l.code, l.info, c)
    i := j
  let lt := fun (a b : Nat × Nat × Expr) => a.1.blt b.1
  nodes := nodes.qsort lt
  boxes := boxes.qsort lt
  let e := balanced nodes 0 nodes.size
  return (boxes.foldr (fun (k, i, c) r =>
    mkApp4 (.const ``Forest.box []) (natE k) (natE i) c r) e, i)

def kindE (k : Kind) : Expr :=
  .const (``Kind ++ Name.mkSimple ((rawKinds.find? (·.2 == k)).elim "other" (·.1))) []
def stepE (s : Step) : Expr :=
  mkApp3 (.const ``Step.mk []) (kindE s.kind) (strE s.label) (natE s.occurrence)

/-! ## Commands -/

def liftE (x : Except String α) : CommandElabM α :=
  match x with
  | .ok a => return a
  | .error e => throwError e

def lines (s : String) : List String := (s.splitOn "\n").filter (!·.isEmpty)

/-- Adds data without compiling it; Lean then treats it as noncomputable. -/
def define (n : Name) (type value : Expr) : CommandElabM Unit := do
  liftCoreM <| addDecl <| .defnDecl
    { name := n, levelParams := [], type, value, hints := .abbrev, safety := .safe }
  modifyEnv (addNoncomputable · n)

def prove (n : Name) (type value : Expr) : CommandElabM Unit :=
  liftCoreM <| addDecl <| .thmDecl { name := n, levelParams := [], type, value }

def catalogueE : Expr := .const `CzLaw.catalogue []

/-- `czech_catalogue r#"…"#`: lines `eli status [date]`. -/
elab "czech_catalogue " s:str : command => do
  let mut es : Array (Nat × Status × Nat) := #[]
  for l in lines s.getString do
    match l.splitOn " " with
    | [e, st, d] => es := es.push (strCode e, ← liftE (parseStatus st), d.toNat!)
    | [e, st] => es := es.push (strCode e, ← liftE (parseStatus st), 0)
    | _ => throwError "bad catalogue line {l}"
  es := es.qsort (fun a b => a.1 < b.1)
  let rec go (fuel lo hi : Nat) : Expr :=
    match fuel with
    | 0 => .const ``Catalogue.leaf []
    | fuel + 1 =>
      if lo ≥ hi then .const ``Catalogue.leaf [] else
        let m := (lo + hi) / 2
        let (k, st, d) := es[m]!
        mkApp5 (.const ``Catalogue.node []) (go fuel lo m) (natE k) (statusE st) (natE d)
          (go fuel (m + 1) hi)
  define `CzLaw.catalogue (.const ``Catalogue []) (go 64 0 es.size)
  let chk := mkApp3 (.const ``Catalogue.ordered []) catalogueE (natE 0) (.const ``maxCode [])
  prove `CzLaw.catalogue_ordered (mkApp3 (.const ``Eq [1]) (.const ``Bool []) chk trueE) reflTrue

/-- `czech_act name r#"…"#` defines the act `name` and proves `name.wellFormed`. -/
elab "czech_act " n:ident s:str : command => do
  let name := `CzLaw ++ n.getId
  let mut fields : Std.HashMap String String := {}
  let mut body : Array Line := #[]
  let mut inBody := false
  for l in lines s.getString do
    if inBody then
      match parseLine l with
      | .ok l => body := body.push l
      | .error e => throwErrorAt s "{n.getId}: {e}"
    else if l == "body" then inBody := true
    else
      let w := l.splitOn " "
      fields := fields.insert w.head! (" ".intercalate w.tail)
  let get (k : String) : CommandElabM String :=
    match fields[k]? with
    | some v => return v
    | none => throwErrorAt s "{n.getId}: field {k} is missing"
  let (tree, _) ← liftE (buildGroup body 0 0)
  let eli ← get "eli"
  let act := mkAppN (.const ``Act.mk []) #[strE eli, natE (strCode eli), strE (← get "citation"),
    strE (← get "title"), strE (← get "kind"), statusE (← liftE (parseStatus (← get "status"))),
    strE (← get "from"), strE (← get "version"), tree]
  define name (.const ``Act []) act
  let a : Expr := .const name []
  prove (name ++ `wellFormed) (mkApp2 (.const ``Act.WellFormed []) catalogueE a)
    (mkApp3 (.const ``Iff.mp [])
      (mkApp3 (.const ``Eq [1]) (.const ``Bool []) (mkApp2 (.const ``Act.check []) catalogueE a) trueE)
      (mkApp2 (.const ``Act.WellFormed []) catalogueE a)
      (mkApp5 (.const ``Act.check_iff []) catalogueE (natE 0) (.const ``maxCode [])
        (.const `CzLaw.catalogue_ordered []) a) |>.app reflTrue)

/-! ### References -/

/-- Raw view of a `Forest` term. -/
inductive View where
  | leaf
  | node (l : Expr) (k : Nat) (c r : Expr)
  | box (k : Nat) (c r : Expr)

def view (e : Expr) : View :=
  match e with
  | .app (.app (.app (.app (.app (.const ``Forest.node _) l) (.lit (.natVal k))) _) c) r => .node l k c r
  | .app (.app (.app (.app (.const ``Forest.box _) (.lit (.natVal k))) _) c) r => .box k c r
  | _ => .leaf

/-- All readings of the first step of a citation: path to the provision and what is under it. -/
partial def firstStep (d : Nat) (e : Expr) (pre : List Nat) (acc : Array (List Nat × Expr)) :
    Array (List Nat × Expr) :=
  match view e with
  | .leaf => acc
  | .node l k c r =>
    if d < desig k then firstStep d l pre acc
    else if desig k < d then firstStep d r pre acc
    else firstStep d r pre (firstStep d l pre (acc.push ((k :: pre).reverse, c)))
  | .box k c r => firstStep d r pre (firstStep d c (k :: pre) acc)

abbrev Cache := Std.HashMap (Name × Nat) (Array (List Nat × Expr))

/-- Readings of a citation without layout steps. The occurrence number must match, too. -/
partial def readings (code : List Nat) (e : Expr) : Array (List Nat) := Id.run do
  match code with
  | [] => return #[[]]
  | s :: rest =>
    let mut out := #[]
    for (p, c) in firstStep (desig s) e [] #[] do
      if p.getLast! == s then
        for q in readings rest c do out := out.push (p ++ q)
    return out

def bodyOf (env : Environment) (act : Name) : Option Expr :=
  match env.find? act with
  | some (.defnInfo d) => some d.value.appArg!
  | _ => none

/-- Path of codes for a written path: literally if it names layout steps, otherwise the only
provision that can be cited like this, and if there are several, the one without layout steps. -/
def resolve (cache : Cache) (act : Name) (path : String) : CommandElabM (List Nat × Cache) := do
  let steps ← liftE (parsePath path)
  let codes := steps.map Step.code
  if steps.isEmpty || steps.any (fun s => s.kind.code < 16) then return (codes, cache)
  let first := codes.head!
  let some body := bodyOf (← getEnv) act | throwError "unknown act {act}"
  let (cands, cache) := match cache[(act, first)]? with
    | some c => (c, cache)
    | none =>
      let c : Array (List Nat × Expr) := firstStep (desig first) body [] #[]
      let c := c.filter fun (x : List Nat × Expr) => x.1.getLast! == first
      (c, cache.insert (act, first) c)
  let found := cands.flatMap fun (p, c) => (readings codes.tail c).map (p ++ ·)
  match found with
  | #[p] => return (p, cache)
  | _ =>
    if found.contains codes then return (codes, cache)
    throwError "{act}: '{path}' has {found.size} readings"

/-- `czech_refs name r#"…"#` defines `name.refs`, the resolved references of the act `name`, and proves
`name.refs_valid : AllValid name.refs`. Long lists are split into `name.refs_1`, `name.refs_2` …. A line with a path is the citing provision (`/` = the act
as a whole), a line `> act path` a reference from it (`> .` = the same act). -/
elab "czech_refs " n:ident part:(num)? s:str : command => do
  let name := `CzLaw ++ n.getId
  let env ← getEnv
  let src : Expr := .const name []
  let mut cache : Cache := {}
  let mut srcPath := natListE []
  let mut refs : Array Expr := #[]
  for l in lines s.getString do
    if l.startsWith "> " then
      let l := (l.drop 2).toString
      let act := (l.takeWhile (· != ' ')).toString
      let path := (l.drop (act.length + 1)).toString
      let tgt := if act == "." then name else `CzLaw ++ Name.mkSimple act
      unless env.contains tgt do throwError "unknown act {act}"
      let (p, c) ← resolve cache tgt path
      cache := c
      refs := refs.push (mkApp4 (.const ``Ref.mk []) src srcPath (.const tgt []) (natListE p))
    else
      let (p, c) ← resolve cache name (if l == "/" then "" else l)
      cache := c
      srcPath := natListE p
  let refTy : Expr := .const ``Ref []
  let part := part.elim "" fun k => s!"_{k.getNat}"
  let refsName := name ++ Name.mkSimple s!"refs{part}"
  define refsName (.app (.const ``List [0]) refTy) (listE refTy refs.toList)
  let rs : Expr := .const refsName []
  prove (name ++ Name.mkSimple s!"refs_valid{part}") (.app (.const ``AllValid []) rs)
    (mkApp2 (.const ``checkRefs_sound []) rs reflTrue)

/-- Proves `check = true` by letting the kernel, and only the kernel, evaluate `check`. -/
elab "kernel_true" : term <= expected => do
  let expected ← instantiateMVars expected
  return mkApp2 (.const ``id [0]) expected reflTrue

/-- `path% "norma/§ 5/(1)"` is the list of steps `[⟨.norma, "", 0⟩, .par "5", .odst "1"]`. -/
elab "path% " s:str : term => do
  match parsePath s.getString with
  | .error e => throwErrorAt s e
  | .ok steps => return listE (.const ``Step []) (steps.map stepE)

/-- `step% "o:2)"` is a single step. -/
elab "step% " s:str : term => do
  match parseStep s.getString with
  | .error e => throwErrorAt s e
  | .ok s => return stepE s

/-! ### The whole corpus -/

/-- Constants of the environment with the given type. -/
def constantsOf (env : Environment) (ty : Expr) : Array Name :=
  env.constants.fold (init := #[]) fun acc n i =>
    if i.isDefinition && i.type == ty then acc.push n else acc

partial def treeE (leaf : Expr) (node : Expr → Expr → Expr → Expr) (a : Array Expr) (lo hi : Nat) :
    Expr :=
  if lo ≥ hi then leaf else
    let m := (lo + hi) / 2
    node (treeE leaf node a lo m) a[m]! (treeE leaf node a (m + 1) hi)

/-- Proof of `All P tree` from the proofs for its elements, following the shape of the tree. -/
partial def allE (all : Expr → Expr) (prop : Name → Expr) (proof : Name → Expr) (sub : Nat → Nat → Expr)
    (a : Array Name) (lo hi : Nat) : Expr :=
  if lo ≥ hi then .const ``True.intro [] else
    let m := (lo + hi) / 2
    let l := all (sub lo m)
    let r := all (sub (m + 1) hi)
    let and := mkApp2 (.const ``And [])
    mkApp4 (.const ``And.intro []) l (and (prop a[m]!) r) (allE all prop proof sub a lo m)
      (mkApp4 (.const ``And.intro []) (prop a[m]!) r (proof a[m]!)
        (allE all prop proof sub a (m + 1) hi))

/-- Collects all imported acts into `corpus` and proves that each is well-formed and that every act in
force according to the catalogue is there. -/
elab "czech_corpus" : command => do
  let env ← getEnv
  let mut keyed : Array (Nat × Name) := #[]
  for n in constantsOf env (.const ``Act []) do
    let some (.defnInfo d) := env.find? n | continue
    let .lit (.natVal k) := d.value.getAppArgs[1]! | throwError "{n} is not a literal act"
    keyed := keyed.push (k, n)
  keyed := keyed.qsort fun a b => a.1.blt b.1
  let names := keyed.map (·.2)
  let exprs := names.map fun n => Expr.const n []
  let tree := treeE (.const ``Corpus.leaf []) (mkApp3 (.const ``Corpus.node [])) exprs
  define `CzLaw.corpus (.const ``Corpus []) (tree 0 names.size)
  let wf : Expr := .app (.const ``Act.WellFormed []) catalogueE
  let all := mkApp2 (.const ``Corpus.All []) wf
  let corpusE : Expr := .const `CzLaw.corpus []
  prove `CzLaw.corpus_wellFormed (all corpusE)
    (allE all (fun n => .app wf (.const n [])) (fun n => .const (n ++ `wellFormed) []) tree names 0 names.size)
  let chk := mkApp2 (.const ``Catalogue.coveredBy []) corpusE catalogueE
  prove `CzLaw.corpus_covers (mkApp3 (.const ``Eq [1]) (.const ``Bool []) chk trueE) reflTrue
  logInfo m!"{names.size} acts"

/-- Collects all imported reference lists into `references` and proves them valid. -/
elab "czech_references" : command => do
  let env ← getEnv
  let names := (constantsOf env (.app (.const ``List [0]) (.const ``Ref []))).qsort Name.lt
  let exprs := names.map fun n => Expr.const n []
  let tree := treeE (.const ``References.leaf []) (mkApp3 (.const ``References.node [])) exprs
  define `CzLaw.references (.const ``References []) (tree 0 names.size)
  let all := fun t => Expr.app (.const ``References.AllValid []) t
  let proofName := fun (n : Name) =>
    n.getPrefix ++ Name.mkSimple (n.getString!.replace "refs" "refs_valid")
  prove `CzLaw.references_valid (all (.const `CzLaw.references []))
    (allE all (fun n => .app (.const ``AllValid []) (.const n [])) (fun n => .const (proofName n) [])
      tree names 0 names.size)
  logInfo m!"{names.size} reference lists"

end CzLaw.Syntax
