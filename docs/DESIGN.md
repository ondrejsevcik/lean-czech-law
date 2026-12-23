# Design contract

Internal spec for contributors and agents. Public docs are Czech first (`README.md`) with an English
mirror (`README.en.md`). Code, identifiers, commit messages and this file are in English.

## Goal
All acts of the Czech Sbírka zákonů in force on the snapshot date, as Lean 4 data; every reference
checked; faults traced to the amendment that caused them; logic faults found by reading and confirmed
by an independent second reading; executable rules for selected codes; Czech/English static website.

## Honesty rules (binding)
1. Each finding has `basis`: `proved` (Lean kernel theorem from the data), `mechanical` (program check),
   `reading` (AI reading, confirmed by a second independent reader). Never upgrade a basis.
2. A proof shows that a finding follows from e-Sbírka data, not that the legislator erred. Say so publicly.
3. Every finding quotes the source words verbatim and carries a link to e-Sbírka.
4. Deliberate references to old law (transitional provisions, amending points, "ve znění účinném do",
   historical acts) are classified and counted, never silently dropped.
5. Report measured precision on a seeded random sample. Report failures and gaps.
6. No `sorry`, no custom `axiom`, no `native_decide`.
7. Numbers in docs and web come from generated JSON, never typed by hand.
8. Consolidated wording in e-Sbírka is informative; say so.

## Prior art (credit it; do not copy unlicensed code)
lexifina/lean-us-law (CC0), MartinMikusat/lean-slovak-law (no licence: ideas only),
pavelkudrna83/lean-czech-law (MIT), thewulf7/lean-cz-law (no licence: ideas only), darwin/lean-cz-taxes.

## Data
Source: https://opendata.eselpoint.gov.cz/datove-sady-esbirka/ -> `data/raw/*.json.gz` (gitignored).
Files are pretty-printed JSON `{"položky":[ {...}, ... ]}` with one key per line, records split by `},` at column 0.
- 002 acts and their versions; 006 act metadata (in force, repeal, type, territory CR/SR);
  001 versions (effective from/to, `znění-je-zrušen`); 003 fragments per version (tree, ELI path, pointer to
  fragment id, reference ids); 004 fragment texts and fragment types (by fragment id);
  007 consolidation links (which amending fragment changed which fragment, with instruction codes);
  008 references (source fragment, target fragment/anchor, type, citation text). 013–045 are codebooks.
- ELI path example: `eli/cz/sb/2006/262/2026-01-01/dokument/norma/cast_4/par_20/odst_1/pism_a`.
- Never `json.load` 001/003/004/008. Stream. Restrict early to the version in force at the snapshot date.
- `data/work/corpus.sqlite` (gitignored) is the ONLY interface between ingest and later stages:

      meta(key TEXT PRIMARY KEY, value TEXT)            -- snapshot_date, source file dates + sha256
      act(id INTEGER PRIMARY KEY, eli TEXT, citation TEXT, year INT, number TEXT, title TEXT,
          kind TEXT, subtype TEXT, territory TEXT, valid_from TEXT, valid_to TEXT,
          status TEXT,       -- in_force | repealed | not_yet
          role TEXT,         -- normative | amending | other
          version_eli TEXT, doc_id INT)                 -- version in force at snapshot; NULL if none
      prov(id INTEGER PRIMARY KEY, act_id INT, parent_id INT, ord INT, path TEXT, anchor TEXT,
          kind TEXT,         -- par, odst, pism, bod, cl, cast, hlava, dil, oddil, priloha, frag, ...
          label TEXT, text TEXT, frag_id INT, ftype TEXT, section TEXT) -- norma|prilohy|novela|prefix|postfix
      ref(id INTEGER PRIMARY KEY, src_prov INT, src_act INT, tgt_act INT, tgt_path TEXT, tgt_prov INT,
          rtype TEXT, citation TEXT, is_external INT, is_static INT, origin TEXT) -- origin: official | text
      amend(id INTEGER PRIMARY KEY, effective_from TEXT, instr TEXT, novel_act INT, novel_path TEXT,
          src_path TEXT, tgt_act INT, tgt_path TEXT)
      old_prov(act_id INT, path TEXT, first_seen TEXT, last_seen TEXT) -- structural provisions of earlier versions

  Additions made by the ingest (details: `docs/data-notes.md`):

      act       + coll (sb|sm|ul0|ul1), class (PRAVPRED|DALSIAKT|MEZINAKT), title_cit, title_short, repealed_on,
                  never_effective, version_from, version_to, gap (why there is no usable text; NULL = fine),
                  nature (NOPRAKT new | CISTNOV pure amendment | SMISNOV mixed)
      prov      + num (bare number), eff_from (own effective date); section also has: ppc (footnotes), zaver, other
      ref       + odkaz_id (= data-odkaz-id in the text; several rows for a range), tgt_eli (act + version cited),
                  how (path | anchor | ancestor; NULL iff tgt_prov is NULL), needs_review, url
      amend     + vazba_id; tgt_act comes from src_path when a repeal has no target
      old_prov  + anchor; also holds groups (cast, hlava, dil, oddil), pol, ppc, and acts that are only referred to
      version(doc_id, act_id, eli, valid_from, valid_to, state) -- current|old|future|declared|withdrawn:*
      future_prov(act_id, path, first_seen, anchor)             -- units of versions not yet in force

  `path` omits the leading `dokument/`; `''` is the whole act. `anchor` is the e-Sbírka form `par_52-pism_c`, not unique.
  `prov` covers Czech acts in force in all collections; filter `coll='sb'` for the Collection of Laws.
  `tools/esb.py: clean()` strips markup from `prov.text`.

  `tools/show_act.py 262/2006 [§]` prints clean readable text of an act with provision labels.

## Layout and ownership
    tools/           Python 3 stdlib (a small Rust helper is allowed if streaming is too slow)
    CzLaw/Core/      hand-written Lean: structure, index, checker, soundness and completeness theorems
    CzLaw/Data/      generated act shards          CzLaw/Refs/    generated reference checks
    CzLaw/Faults/    generated fault theorems      CzLaw/Rules/   hand-written executable rules
    results/         faults.jsonl/.csv, summary.json, precision.json, SCHEMA.md
    review/          logic readings: first and second readings with reasons
    web/             static bilingual site
    docs/            methodology (cs, en)

## Fault record (`results/faults.jsonl`)
`id, family, kind, basis, status, act, act_title, path, label, quote, target_act, target_path, broken_by`
(citation of the amending act)`, broken_on, context` (operative | transitional | footnote | amending | historical |
annex)`, severity` (high | medium | low)`, explain_cs, explain_en, lean, url`.
Families: `reference`, `numbering`, `wording`, `logic`, `outdated`.

## Engineering
- Machine: 10 cores, 32 GB RAM, shared by several agents. Keep peak memory below ~12 GB per job and leave cores free.
- Make scripts fast: use parallel workers. Checks and tests should take about a minute at most. Run independent parts in parallel.
- Lean toolchain: `leanprover/lean4:v4.35.0`, core only, no Mathlib. Shard generated files; no exponential elaboration.
- Tests: `python3 -m unittest discover tools/tests`.
- Commits: Conventional Commits, small, only your own paths (`git add <paths>`; never `git add -A`). Never push.
- Never delete or overwrite another owner's files.
