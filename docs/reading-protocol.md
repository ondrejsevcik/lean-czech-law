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
