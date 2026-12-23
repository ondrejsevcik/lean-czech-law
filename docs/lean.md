# The Lean part: what is proved, what is trusted

Core Lean 4 only (no Mathlib). Counts, build time and memory are in `results/build.json` and
`results/lean_gen.json`.

## How an act looks

`CzLaw/Data/Sb2006_*.lean` contains the Labour Code as an outline:

    czech_act a2006_262 r#"
    eli sb/2006/262
    …
    norma 6660605
     cast_2 6660997
      …
         § 52 6661131
          a) 6661135

One line is one provision with its e-Sbírka fragment id. `(1)` is a subsection (`odst.`), `c)` a letter,
`4.` a point; `:2` marks the second provision with the same designation; `x` marks one of which only the word
"zrušen" (repealed) is left. The text itself is not in Lean: the fragment id leads to it, and it changes
whenever the text changes. Paragraphs without a designation appear only if a reference points to them.

`#print CzLaw.a2006_262` shows the act as Lean data. Designations are stored as numbers;
`Step.code_injective` proves that different designations have different numbers, and
`#eval CzLaw.Syntax.showStep (CzLaw.Syntax.decodeStep n)` turns a number back.

## What is proved

| Theorem | Meaning |
|---|---|
| `every_act_in_force_is_formalized` | every act the catalogue lists as in force is in the corpus |
| `every_act_is_well_formed` | the identifier matches, the catalogue gives the same status, no two provisions share a path, and searching the act is complete |
| `every_resolved_reference_is_valid` | each reference in `CzLaw/Refs` stands in an existing provision and leads to an existing provision, not a "zrušen" placeholder, of an act in force |
| `Faults.fault_…` | one theorem per fault, see below |

Fault propositions (`CzLaw/Core/Fault.lean`), all about acts in force:

| Proposition | Meaning |
|---|---|
| `MissingProvision` | the citing provision exists, the target act is in force, and **no** provision of it can be cited this way, even if parts, titles and divisions are passed over |
| `RepealedProvision` | the target is only a "zrušen" placeholder |
| `RepealedAct`, `FutureAct` | the catalogue lists the target act as repealed or not yet in force, with this date and no other entry |
| `MissingAct` | the catalogue has no such act |
| `DuplicateSiblings` | two different provisions with the same designation directly under the same parent path |
| `AmbiguousCitation` | two different provisions in different places fit the same citation |
| `NumberingGap` | `before` and `after` exist directly under a parent, and no provision directly under that parent has the designation `gap` |

The propositions speak about `Forest.provisions` and `Catalogue.entries`, plain enumerations of the data. The
fast search functions are proved to agree with them in both directions (`Forest.find_complete`,
`Forest.citable_iff`, `Ref.check_iff`, `Catalogue.find_eq_none`). So "not found" is a theorem about the
whole act, not the word of a Python script.

## What is trusted

1. The Lean kernel and the axioms `propext`, `Quot.sound` and `Classical.choice`.
   `tools/audit_axioms.py` rejects everything else, including `sorry` and `native_decide`.
   `--recheck` replays all modules with `leanchecker`.
2. The data: e-Sbírka and the ingest into SQLite. `tools/gen_lean.py` copies the database into outlines and
   the commands in `CzLaw/Core/Syntax.lean` turn outlines into terms. A mistake there would give theorems about
   a wrong copy, not wrong proofs. `tools/audit_data.py` compares the compiled Lean terms with the
   database (every provision, reference and catalogue entry) through a second implementation of the coding.
   Titles, kinds of acts and dates of wordings are not compared, and no theorem uses them.
3. The reading of the text: which words are a reference and what they point to comes from e-Sbírka or
   our program. Lean proves that the target exists, not that the author meant it.
4. The snapshot date. "In force" is the status in the catalogue on that date.

A proved fault follows from the e-Sbírka data. It does not show that the legislator made a mistake, and the
consolidated wording of e-Sbírka is informative. References that no theorem covers (target abroad,
target act not in force, target not found) are counted in `results/lean_gen.json` under
`references_not_proved`; identical references from one provision are proved once.

A few e-Sbírka paths name a step that is not published as a provision (`implicit_provisions`). It appears with
fragment id 0. If a path contains such a step, `MissingProvision` can only become harder to prove.

## Commands

    python3 tools/gen_lean.py                  # regenerate everything from data/work/corpus.sqlite
    python3 tools/gen_lean.py --faults-only    # only the faults, after results/faults.jsonl changed
    python3 tools/build_lean.py                # build, audit, results/build.json; --clean for a full build
    python3 tools/audit_axioms.py              # audit alone
    python3 tools/audit_data.py                # compare the compiled Lean data with the database
    python3 -m unittest tools/tests/test_lean.py   # includes false claims the kernel must refuse

## Interface for the fault stage

`tools/gen_lean.py` reads the records of `results/faults.jsonl` with `basis: "proved"`. Besides `id`, `family`,
`act`, `path`, `label`, `quote`, `url` it needs a kind it knows, in `proof.check` or else in `kind`:

| Check | Fields |
|---|---|
| `missing_provision`, `repealed_provision` | `target_act`, `target_path` |
| `repealed_act`, `future_act`, `missing_act` | `target_act` |
| `duplicate` | `path` of one of the two; the other is found, or given in `proof.other` or `target_path` |
| `numbering_gap` | `proof.missing`, optionally `proof.before` (default `path`) and `proof.after` (default: next sibling) |

Acts may be given as `262/2006 Sb.` or as an ELI; paths are `prov.path` of the database (`norma/par_5/odst_1`).
An empty `path` means the act as a whole. `results/lean_map.json` answers with `theorems` (fault id ->
declaration) and `not_proved` (fault id -> reason). A record under `not_proved` must not keep the basis
`proved`; often it is a false finding, for example when the target exists in another part of the act.
