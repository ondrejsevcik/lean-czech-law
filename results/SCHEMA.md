# Files in `results/`

| File | Written by | Content |
|---|---|---|
| `faults.jsonl` | `tools/find_faults.py` | one fault per line |
| `doubtful.jsonl` | same | findings of the readings that the second reader neither confirmed nor rejected; not counted |
| `scan-stats.json` | same | counters of the scan: what was checked, what was skipped and why |
| `refuted-by-lean.jsonl` | `find_faults.py --apply-lean-map` | claims that Lean could not prove because the data contradict them; empty when all is well |
| `summary.json` | `tools/summarize.py` | figures, names of kinds, featured faults, known gaps |
| `precision.json` | `tools/precision.py score` | measured precision; the verdicts are in `review/precision-sample.jsonl` |
| `lean_map.json`, `lean_gen.json`, `build.json` | Lean stage | see `docs/lean.md` |

Order of a full run:

    python3 tools/find_faults.py && python3 tools/gen_lean.py && python3 tools/build_lean.py
    python3 tools/find_faults.py --apply-lean-map && python3 tools/precision.py score && python3 tools/summarize.py

## `faults.jsonl`

| Field | Meaning |
|---|---|
| `id` | stable: family, act and a hash of act, path, kind, target and context |
| `family` | `reference`, `numbering`, `wording`, `logic`, `outdated` |
| `kind` | see below; names in both languages in `summary.json` under `kinds` |
| `basis` | `proved` (theorem in `lean`), `mechanical` (program check), `reading` (AI reading confirmed by a second reader) |
| `status` | `open` |
| `act`, `act_title`, `path`, `label` | the provision with the fault; `path` is `prov.path` in the corpus |
| `quote`, `highlight` | its words, without markup; very long tables are cut to the part around the fault. `highlight` is the faulty part |
| `target_act`, `target_path` | what the words refer to; the path leaves out parts, titles and chapters |
| `more_targets` | further units of the same section cited in the same provision and gone as well |
| `now_at` | where the content is today (`moved_target`), or the nearest unit (`incomplete_citation`) |
| `broken_by`, `broken_on` | the amendment that broke the reference and its effective date; empty unless the consolidation data name exactly one |
| `gone_on` | first day without the unit, when the amendment is not known or the citing words are younger |
| `meant_act` | the act whose title the text gives (`wrong_act_number`, `missing_act`) |
| `occurrences` | how often the same thing occurs in the act; it is reported once, at the first place |
| `read_from` | `text` when e-Sbírka has no link there and our parser read the citation |
| `context` | `operative`, `annex`, `footnote`, `transitional`, `amending`, `historical` |
| `severity` | `high`, `medium`, `low`; our estimate |
| `explain_cs`, `explain_en`, `url`, `lean`, `proof` | explanation, link to e-Sbírka, theorem, hints for the Lean generator |
| `quotes`, `second_reading` | readings only: all quoted places and the reason given by the second reader |
| `case_law_checked` | readings only: `false` when a claim that case law could settle was made without a case-law search |
| `evidence`, `grade`, `against`, `fix`, `effect_cs`, `effect_en`, `case_law` | only findings that went through the evidence check (`review/high/`, see `docs/reading-protocol.md`): documents with exact quotes, what kind of proof they are, the strongest counter-argument, a known repair, the practical effect, what the search for case law found |

### Kinds

| Kind | Claim |
|---|---|
| `missing_target` | the cited unit is in no version of the act that e-Sbírka lists |
| `repealed_target` | it existed and is gone |
| `moved_target` | an amendment renumbered it; the text still gives the old number |
| `future_target` | it is not in effect yet |
| `incomplete_citation` | one level is missing or superfluous; a reader can find the place |
| `repealed_act`, `repealed_code_name` | the act is cited as current but is repealed |
| `missing_act`, `wrong_act_number` | no act has this number, or it belongs to another act than the title says |
| `duplicate`, `numbering_gap` | two provisions with one designation; a designation left out |
| `doubled_word`, `impossible_date`, `reversed_range` | mechanical errors of wording |
| `abolished_authority`, `abolished_state`, `abolished_currency` | something that no longer exists is named as current |
| `contradiction`, `gap`, `dead_rule`, … | logic faults, `docs/reading-protocol.md` |

## Severity
`high`: a reference that leads nowhere inside a rule on offences or penalties. `medium`: the same in other operative text, a
repealed act or an abolished body in operative text, two provisions with one designation. `low`: footnotes, annexes, notes that only
name the enabling clause, imprecise citations, numbering and wording. Readings carry the grade given by the readers. The evidence check has the last word: only what it left as `high` is published as high.
