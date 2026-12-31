# Reading protocol for logic faults

Two independent readings. The first finds candidates; the second, by a different agent that sees only the
candidate and the law, tries to refute them. Only confirmed candidates become findings (`basis: reading`).

## Question
Read as meant by a careful Czech lawyer, does the text work? Kinds (`kind`):
- `contradiction`: two rules that apply to the same facts and cannot both be followed, with no conflict rule
  (lex specialis, "nestanoví-li jinak", later law, transitional provision) settling it.
- `gap`: branches meant to be exhaustive leave out a case (thresholds "méně než 5" / "více než 5").
- `dead_rule`: a condition that can never be met, or a rule that can never apply.
- `circular_definition`: a definition whose meaning depends on itself with no way out.
- `term_conflict`: one term defined twice, differently, where both apply; or a legislative abbreviation
  ("dále jen") used before or against its definition with a real effect.
- `opposite_meaning`: words that say the opposite of what the context plainly shows is meant.
- `wrong_reference`: the target exists but plainly cannot be the one meant (typical after renumbering).
- `arithmetic`: a figure that disagrees with its own sum, range, count or formula.
- `wording`: missing, wrong or duplicated word that leaves the sentence broken.
- `outdated`: law overtaken (abolished office, currency or act named as current; long-expired deadline worded as live).

## Not faults
Bad policy, vagueness, discretion, general clauses, deliberate overlap, things settled elsewhere in the act or by
general law, consolidation artefacts of e-Sbírka (say so when suspected), matters of taste, archaic wording,
and explicit ranking rules. When in doubt search the whole act and related acts before recording.

## Tools
`python3 tools/show_act.py 262/2006` (or with `52`) prints clean text; `data/work/corpus.sqlite` for lookups in any act.
Read the assigned text completely and in order. Do not sample or skim; state exactly what was not read.

## First reading: `review/first/<number>-<year>.jsonl`, one JSON object per line
`act, path` (= prov.path)`, label, kind, severity` (high: changes someone's rights or duties; medium: real defect that
interpretation can overcome; low: editorial)`, quotes: [{act, path, text}]` (verbatim, clean text, checked by program to be a
substring of the clean provision text)`, explain_cs, explain_en` (2–4 plain sentences, understandable to a non-lawyer)`,
scenario` (concrete facts showing the failure)`, checked` (what was looked up to rule out an innocent reading)`,
confidence` (0–1). Quality over count: zero findings is an acceptable result. A false claim costs more than a missed one.
Also append a line to `review/first/coverage.jsonl`: `{act, range, read_fully, notes, reader}`.

## Second reading: `review/second/<number>-<year>.jsonl`
For each candidate in order: `act, path, kind, verdict` (confirmed | rejected | doubtful)`, reason, corrected_severity,
corrected_explain_cs, corrected_explain_en`. The second reader reads the source itself, assumes the candidate is wrong, and
looks for the innocent reading: other sections, general rules, transitional provisions, case law it knows
(marked as from memory). `doubtful` is published separately and never counted as a finding.

## Batches
`review/batches.json` lists the acts per batch. A first reader of batch N reads every act and range listed there. When several
readers share one act, write to `review/first/<number>-<year>.b<N>.jsonl`; otherwise use the plain name. Second readings mirror the
file name. Coverage lines go to `review/first/coverage.b<N>.jsonl` so parallel readers never write the same file.
Printing with `show_act.py` into a file in your own scratch folder and paging through it with large pages keeps the reading cheap.
When a reference fault is already in `results/faults.jsonl`, do not record it again. Commit with
`git commit -m ... -- <your paths>` and retry if another agent holds the git lock.

## Lessons from the pilot (binding for first readers)
38 of 47 pilot candidates were confirmed. The others failed for these reasons, so before recording:
1. Search `results/faults.jsonl` for the same place; never record a duplicate.
2. For `contradiction` state both outcomes and why neither lex specialis nor lex posterior settles it. For `gap` follow the
   fallback route to its end (general acts, decrees) and show that it fails too.
3. For anything `high`, and for any `contradiction` or `gap`, make one web search for case law or commentary and record it in `checked`.
   Never put private data in a search.
4. For transitional rules check whether the event has already happened or the regulation has been issued.
5. Prove wrong references by history (`amend`, `old_prov`, dump 004, preambles of implementing regulations) where possible, and name the
   amendment that broke them.
6. No "never" or "no rule exists" unless searched for. State consequences no more strongly than the text supports.
7. `wording` only if the sentence is ungrammatical or misleads; anything obvious from context is `low`.
8. Keep temporary files in your own new folder outside the repository.

## Standing brief for a first reader of batch N
Follow this file and the honesty rules in `docs/DESIGN.md`. Start no subagents. Read batch N completely and in order. Validate with
`tools/check_review.py`, commit only your own files. Report in at most 5 lines: anything not read, number of candidates by severity,
the strongest one with its citation.

## Standing brief for a second reader
Follow "Second reading" and the honesty rules. Start no subagents. You get batch numbers; the candidates are in the files of the acts
in those batches. Assume each candidate is wrong and try to refute it from the law itself, its history and case law; reject what
a careful Czech lawyer would shrug off. Set `duplicate_of` when the fault is already in `results/faults.jsonl`. Correct severity and any inaccurate
or awkward Czech or English. Validate, commit only your own files. Report in at most 8 lines: confirmed / doubtful / rejected, patterns of failure.

## Readings without web search (from batch 32 on)
No web search was available for these batches. A direct page fetch of an official source (psp.cz, eur-lex.europa.eu,
nalus.usoud.cz, ministry sites) is allowed when it decides the matter. For every `high`, `contradiction` or `gap` without a case-law search, set
`case_law_checked: false` (first and second reader alike); the published finding says so. Second readers judge such claims more strictly:
if case law could plausibly settle the point, the verdict is `doubtful`.

## Evidence check of the high findings: `review/high/<batch>.jsonl`
Agreement between models is not evidence (see the control in `results/precision.json`). This stage therefore asks for documents,
not for opinions. One JSON line per finding of high severity, program findings included:

- `id`, `act`; `verdict`: `stands` (the claim is true and the text really fails), `doubtful` (a serious reading or practice saves the text,
  or the sources conflict), `withdrawn` (the claim is false or no careful lawyer would call it a fault)
- `grade`: `document` (a document outside the provision itself shows the slip: the amending point that moved or dropped the text, the
  explanatory report, the directive, a judgment, a later correction), `text` (the wording alone shows it), `interpretation` (it depends on a reading)
- `severity`: `high` only if the fault can change who is punished or paid, how much, or what is allowed; otherwise `medium` or `low`
- `evidence`: list of `{type, source, quote, shows_cs, shows_en}`. `type`: `amendment`, `earlier_text`, `current_text`, `future_text`, `report`, `eu_law`,
  `case_law`, `commentary`, `authority`. For `amendment` and `current_text` give `act` and `path` instead of `source`; the quote must be an exact substring
  of the clean text in the corpus. For everything else `source` is a URL that was really opened, and `quote` its exact words.
- `searched`: the queries and sites tried for case law and commentary, also those without a result
- `case_law`: `settles` | `touches` | `none_found`; `against`: the strongest argument against the finding, one or two sentences, in Czech
- `fix`: null, or `{act, from, note}` when a promulgated amendment or a pending bill repairs it
- `explain_cs`, `explain_en`: the final public explanation, 2 to 4 plain sentences, claiming nothing beyond the evidence
- `effect_cs`, `effect_en`: one sentence: who is affected, and what happens to them if the text is applied as written

`python3 tools/check_high.py` verifies the fields and every corpus quote.

## Recheck after a new snapshot: `review/recheck/<snapshot>.b<batch>.jsonl`
First and second readings are history and are never edited. When the law changes, `tools/compare_corpora.py` lists what changed and
`tools/recheck.py plan` lists the findings whose quoted text, section or named sections were touched. One line per listed finding:
- `id`, `act`, `snapshot`, `first_path` (the path given in the list), `reason` (what was compared, one or two sentences, Czech)
- `verdict`: `stands`; `fixed` (new law repaired it; `fixed_by` = citation of the amending act); `obsolete` (the provision is gone or was
  rewritten, so the question no longer arises; also with `fixed_by`); `rejected` (it was never right); `doubtful`
- for `stands` and `doubtful`, when the words, the place or the explanation no longer fit today's law: `path`, `label`, `quotes` (complete new list,
  exact), `severity`, `explain_cs`, `explain_en`. Leave out what did not change. An explanation must not call something future that has begun.
`python3 tools/recheck.py check` verifies the file.

## Batches of a new snapshot (from batch 167)
`review/batches.json` lists new acts under `acts` (read in full) and changed acts under `changed` (read every changed provision, with as much of the
rest of the act as is needed to judge it: definitions, cited sections, penalties for changed duties, transitional provisions). The changes are in
`data/work/changes/diff/<number>-<year>.txt` (`~` altered, `+` added, `-` removed). Ask above all: do references into and out of the changed
part still fit, do penalty lists still match the duties, are there leftovers of the old regime, does the transitional rule leave a hole.
Record only faults present in the law now in force. File names always carry the batch: `review/first/<number>-<year>.b<N>.jsonl`.
In the coverage line of a changed act write `range: "changes 2027-01-01"`.
