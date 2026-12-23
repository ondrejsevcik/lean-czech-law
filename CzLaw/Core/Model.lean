/-!
# Model of the Collection of Laws

An act is a tree of provisions, as e-Sbírka publishes it: parts and titles contain sections, a section
contains subsections, a subsection contains points. Every provision carries

* a *step*: its kind (`§`, `odst.`, `písm.` …), its label (`"52"`, `"c"`) and an occurrence number
  that e-Sbírka adds when two siblings carry the same designation (`pism_o:2`);
* the e-Sbírka *fragment id*, which leads to the source text. The text itself stays outside Lean.

Steps are stored as natural numbers (`Step.code`), because the kernel compares numbers much faster
than strings. `Step.code_injective` (in `Codec.lean`) shows that nothing is lost by this.
-/

namespace CzLaw

/-- Kind of a provision; names follow the path segments of e-Sbírka. -/
inductive Kind where
  -- layout: not part of a citation, so a citation may pass over it
  | norma | novela | prilohy | prefix | postfix | zaver | poznamkypodcarou
  | cast | hlava | dil | oddil | pododdil
  -- provisions that a citation has to name
  | par | cl | odst | pism | bod | priloha | pol | ppc | other
  -- a paragraph of text without a designation; never contains other provisions
  | frag
  deriving DecidableEq, Repr, Inhabited

/-- Number of a kind. Kinds below 16 are layout. -/
def Kind.code : Kind → Nat
  | .norma => 0 | .novela => 1 | .prilohy => 2 | .prefix => 3 | .postfix => 4 | .zaver => 5
  | .poznamkypodcarou => 6 | .cast => 7 | .hlava => 8 | .dil => 9 | .oddil => 10
  | .pododdil => 11
  | .par => 16 | .cl => 17 | .odst => 18 | .pism => 19 | .bod => 20 | .priloha => 21
  | .pol => 22 | .ppc => 23 | .other => 24 | .frag => 25

/-- One step of a path, e.g. `§ 52` or the second `písm. o)` of the same subsection. -/
structure Step where
  kind : Kind
  label : String
  occurrence : Nat := 0
  deriving DecidableEq, Repr, Inhabited

namespace Step
/-- `§ 52` -/ abbrev par (l : String) : Step := ⟨.par, l, 0⟩
/-- `čl. 3` -/ abbrev cl (l : String) : Step := ⟨.cl, l, 0⟩
/-- `odst. 1` -/ abbrev odst (l : String) : Step := ⟨.odst, l, 0⟩
/-- `písm. c)` -/ abbrev pism (l : String) : Step := ⟨.pism, l, 0⟩
/-- `bod 4` -/ abbrev bod (l : String) : Step := ⟨.bod, l, 0⟩
/-- `příloha 2` -/ abbrev priloha (l : String) : Step := ⟨.priloha, l, 0⟩
end Step

/-- Bytes read as digits in base 256. -/
def bytesCode : List UInt8 → Nat → Nat
  | [], acc => acc
  | b :: bs, acc => bytesCode bs (acc * 256 + b.toNat)

/-- A string as a number: its UTF-8 bytes in base 256. -/
def strCode (s : String) : Nat := bytesCode s.toByteArray.data.toList 0

/-- Designation without occurrence number: what a citation can name. -/
def Step.designation (s : Step) : Nat := strCode s.label * 64 + s.kind.code

/-- The number stored in the trees. -/
def Step.code (s : Step) : Nat := s.designation * 4096 + s.occurrence

/-- Designation part of a stored code. -/
def desig (code : Nat) : Nat := code / 4096

/-- Is this designation mere layout (part, title, division …), which a citation may omit? -/
def isLayout (designation : Nat) : Bool := Nat.blt (designation % 64) 16

/-- Provision tree. Siblings are arranged for searching, not in the order of the text:
first the layout provisions as a chain (`box`), then all others as a binary search tree (`node`).
`info` is `2 * fragment id`, plus 1 if only the placeholder "zrušen" (repealed) is left. -/
inductive Forest where
  | leaf
  | node (left : Forest) (code info : Nat) (children right : Forest)
  | box (code info : Nat) (children rest : Forest)

/-- All provisions of a tree: full path of codes from the root, and `info`.
This naive enumeration is the *meaning* of a tree; the checkers are proved against it. -/
def Forest.provisions : Forest → List (List Nat × Nat)
  | .leaf => []
  | .node l k i c r =>
      l.provisions ++ (([k], i) :: c.provisions.map (fun p => (k :: p.1, p.2))) ++ r.provisions
  | .box k i c r =>
      ([k], i) :: c.provisions.map (fun p => (k :: p.1, p.2)) ++ r.provisions

/-- `Reads path cite`: the provision at `path` can be cited as `cite`. Both name the same
designations in the same order, except that layout steps of the path may be left out:
`část 2 / hlava 4 / § 52 / písm. c)` reads as `§ 52 písm. c)`. -/
inductive Reads : List Nat → List Nat → Prop
  | done : Reads [] []
  | step {k p q} : Reads p q → Reads (k :: p) (desig k :: q)
  | skip {k p q} : isLayout (desig k) = true → Reads p q → Reads (k :: p) q

inductive Status where
  | inForce | repealed | notYet
  deriving DecidableEq, Repr, Inhabited

/-- An act of the collection in the wording in force on the snapshot date. -/
structure Act where
  /-- e-Sbírka identifier without the common prefix `eli/cz/`, e.g. `sb/2006/262` -/
  eli : String
  /-- `strCode eli`, checked in `Act.WellFormed` -/
  key : Nat
  citation : String
  title : String
  kind : String
  status : Status
  /-- first day of force, `YYYY-MM-DD` -/
  validFrom : String
  /-- first day of the consolidated wording used here -/
  versionFrom : String
  body : Forest

/-- The act contains a provision with exactly this path of codes and this `info`. -/
def Act.At (a : Act) (path : List Nat) (info : Nat) : Prop := (path, info) ∈ a.body.provisions

/-- The path leads to an existing provision which is not a mere "zrušen" placeholder.
The empty path means the act as a whole. -/
def Act.Live (a : Act) (path : List Nat) : Prop :=
  path = [] ∨ ∃ info, a.At path info ∧ info % 2 = 0

/-- The act contains a provision with this path. -/
def Act.Has (a : Act) (path : List Step) : Prop := ∃ info, a.At (path.map Step.code) info

/-- Some provision of the act can be cited like this. -/
def Act.Citable (a : Act) (cite : List Step) : Prop :=
  ∃ p ∈ a.body.provisions, Reads p.1 (cite.map Step.designation)

/-- Catalogue of all acts, in force or not: a search tree by `key`.
`date` is the first day without force as `YYYYMMDD` for a repealed act (0 if unknown),
and the first day of force for an act not yet in force. -/
inductive Catalogue where
  | leaf
  | node (left : Catalogue) (key : Nat) (status : Status) (date : Nat) (right : Catalogue)

structure Entry where
  key : Nat
  status : Status
  date : Nat
  deriving DecidableEq, Repr

def Catalogue.entries : Catalogue → List Entry
  | .leaf => []
  | .node l k s d r => l.entries ++ ⟨k, s, d⟩ :: r.entries

/-- A reference from a provision of `src` to a provision of `tgt` (paths as codes; `[]` = whole act). -/
structure Ref where
  src : Act
  srcPath : List Nat
  tgt : Act
  tgtPath : List Nat

/-- A valid reference: it stands in an existing live provision, and its target exists, is not a
"zrušen" placeholder, and belongs to an act in force. -/
def Ref.Valid (r : Ref) : Prop :=
  r.src.Live r.srcPath ∧ r.tgt.status = .inForce ∧ r.tgt.Live r.tgtPath

end CzLaw
