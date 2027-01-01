# How we look for faults

We scan every Czech act of the Collection of Laws in force on the day of the data. Texts and references come from the open data of
e-Sbírka, the official electronic collection. Its consolidated wording is informative; only the promulgated text is binding. Every
finding quotes the words of the act and links to e-Sbírka.

## What a finding rests on

- **Proved.** The claim follows from the data and the Lean kernel has checked it. Example: no provision of the whole act can be cited this way.
- **Program check.** A program found it; there is no Lean proof.
- **Two readings.** An AI read the text and a second reading, separate but by the same kind of model, confirmed the finding.

A proof says that the finding follows from e-Sbírka's data. It does not say that the legislator made a mistake.

## References

1. e-Sbírka marks most references and names the act each one leads to. We take the act from there, but read the number of the provision
   from the words themselves, because the two can differ.
2. References that e-Sbírka did not mark are read by our own parser: “§ 52 odst. 1 písm. c)”, ranges, lists, articles, points, annexes, and
   “paragraph 2” without a section. The hard part is knowing which act is meant. We accept only clear cases: a number, “this act”, an
   abbreviation the act itself defines, or a sentence that mentions no other act. Everything else is counted as uncertain and not reported.
3. The target is looked up in the version in force. If it is not there, its history decides:
   - no version ever had it: *provision that does not exist*;
   - it was there and is gone: *provision that is gone*;
   - an amendment renumbered it: *renumbered provision*. We report this also when something else now stands under the old number.
4. The amendment and its date are given only when the consolidation data point to exactly one act and the citing words are older than it.
5. For a renumbered provision we follow its text through all versions of the act from the day the citation was written. Where the texts do not prove
   a successor or a removal, the finding says only that the number no longer leads to the provision meant.
6. A renumbering is reported only if nobody has amended the citing provision since, and if the words do not fit better what stands under the number today.

A **repealed act** is reported once per citing act, with the number of places. We do not report amendments listed after “as amended by”, acts
named inside the title of another act, general descriptions (“the act governing …”), or names that an act in force also bears.

## Numbering, words, outdated names

- Two provisions with the same designation; a number or letter left out that no amendment explains. The letters q, w, x and y are
  customarily omitted in Czech lists and are not reported.
- Doubled words are reported only for words that cannot stand twice in a row. Czech definitions often repeat a noun correctly.
- Dates that the calendar does not have, and ranges that run backwards.
- Abolished authorities, a former state and a former currency are found with a short hand-made list with dates (`tools/wording.py`).

## Deliberate references to old law

Transitional provisions, amending acts, repealing clauses, “as in force until”, one-off acts whose task ended long ago, court rulings, notices
and treaties cite old law correctly. We recognise them by headings, position and the words of the sentence. They are counted separately and
are not faults. Several dozen cases were classified this way only after reading; the list with reasons is `tools/reviewed.json`.

**Footnotes** are not binding and go out of date in large numbers. We count them, but apart from the text proper and the annexes.

## How precise it is

A program draws the sample at random, separately from each group of findings. Each finding is judged by a language model (AI), **not by a lawyer**,
who reads the citing text, the target act and its history. Three samples served to improve the rules; the published figure comes from
the fourth, drawn on the data of 1 January 2027. What it showed was then corrected in the whole list; the figure stays as measured.
Unclear cases count as wrong. Verdicts and reasons are in `review/precision-sample.jsonl`.

The judge sees the same data as the program and can miss the same mistake. This happened: the data often file the letter i) as plain text, and we took
it for missing. Only a later check of the whole list showed it. The rule was corrected and the verdicts in the samples were changed to wrong.

**New state of the law.** When the data move to a later day, every finding of the double reading whose quoted words, section or named sections were
touched is checked again; changed and new statutes are read. Decisions are in `review/recheck/`, a summary in [changes](changes.en.md).

**Findings of the double reading** have no such figure. A third model agreed with almost everything in a sample, but in a control it also approved most
of the claims that the second reader had rejected. We therefore do not present its agreement as precision. The verdicts are in
`review/precision-readings.jsonl`. Treat these findings as leads for a lawyer to verify.

<!-- numbers:begin -->
As of 1 January 2027. Generated by `tools/summarize.py`; do not edit.

| | |
|---|---|
| References checked | 952,389 |
| of these read from plain text | 2,417 |
| Uncertain citations, not reported | 33,441 |
| Deliberate references to old law | 50,439 |
| Findings in the text and annexes | 2,666 |
| All findings including footnotes | 5,427 |
| Correct in the sample | 201 / 215 (93.5%; 95% interval 89.4%–96.1%) |
| Double reading: a third model agreed (not a precision figure) | 119 / 120 |
| Control: the same procedure also approved claims rejected earlier | 13 / 18 |

| Kind | text and annexes | total |
|---|---|---|
| Reference to the wrong provision | 637 | 656 |
| Wording error | 575 | 578 |
| Reference to a renumbered provision | 318 | 554 |
| Reference to a provision that is gone | 190 | 449 |
| Outdated provision | 182 | 201 |
| Gap in the rules | 134 | 135 |
| Rule that can never apply | 102 | 106 |
| Reference to a repealed act | 98 | 2,256 |
| Two rules that contradict each other | 83 | 85 |
| Text says the opposite of what is meant | 67 | 67 |
| Reference to a provision that does not exist | 54 | 65 |
| Authority that no longer exists | 46 | 46 |
| Two provisions with the same designation | 35 | 42 |
| Term defined twice in different ways | 29 | 29 |
| Imprecise reference | 26 | 42 |
| State or community that no longer exists | 22 | 22 |
| Doubled word | 19 | 19 |
| Skipped number or letter | 12 | 15 |
| Reference to a provision not yet in effect | 11 | 11 |
| Arithmetic or counting error | 8 | 8 |
| Circular definition | 7 | 7 |
| Currency no longer in use | 5 | 5 |
| Repealed code cited by name | 5 | 5 |
| Number of an act that does not exist | 1 | 7 |
| Wrong act number | 0 | 17 |
<!-- numbers:end -->

## Evidence for the serious findings

Two models agreeing is not proof. Findings meant to have high severity therefore went through one more check, which asked for documents and not for opinions: the amending
point that caused the fault, the explanatory report, the directive, the judgment. A program compared every quotation from the acts character by character. Each finding also
states the case against it.

<!-- evidence:begin -->
| | |
|---|---|
| Findings checked | 69 |
| Stand with high severity | 30 |
| of these shown by a document other than the provision itself | 29 |
| Stand, but with lower severity | 25 |
| Moved to the doubtful places | 2 |
| Withdrawn | 12 |
<!-- evidence:end -->

The check also found mistakes in our program. The e-Sbírka data, for example, file § 42b of Act No. 13/1997 under § 41b, so the program took it for missing, and the COVID act
No. 94/2021 refers to its own expired provisions on purpose. Both causes were corrected for the whole list. This check was not done by a lawyer either. The records are in `review/high/`.

## What we cannot do

- We do not know how many faults we missed.
- A reference to an existing provision counts as correct even if the provision may now say something else, unless the data show it.
- References to EU law and to treaties are not checked; references inside annexes only in part.
- e-Sbírka's data misplace some provisions or leave them without a designation. We recognise some of these cases, not all.
- Severity is our estimate, not a legal assessment.
