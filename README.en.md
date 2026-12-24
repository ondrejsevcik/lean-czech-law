<img src="assets/icon.svg" width="64" height="64" alt="">

# Czech Law in Lean

[Česky](README.md)

We look for faults in Czech law in force: references that lead nowhere, rules that contradict each other, and offences for which
the act forgot to set the fine. The structure and references of all acts of the Collection of Laws in force are written here in the proof language
[Lean 4](https://lean-lang.org), so some of the faults are mathematically proved. Every fault quotes the act verbatim and links to e-Sbírka.

## Results

<!-- numbers:begin -->
As of 23 December 2026. Filled in by `tools/update_readme.py`.

| | |
|---|---:|
| Acts in force | 8,351 |
| References checked | 950,772 |
| **Faults in operative text** | **2,368** |
| of them of high severity | 63 |
| in operative text: proved / mechanical check / double AI reading | 388 / 257 / 1,723 |
| All faults, with annexes and footnotes | 5,440 |
| Doubtful places, not counted as faults | 153 |
| Correct faults in a random sample (without double reading) | 205 / 215 (95.3%, 95% interval 91.7% – 97.5%) |
| Precision of the double AI reading | not measured, see [methodology](docs/methodology.en.md) |
| Statutes read by an AI | 814 / 815 (100.0% of the text) |
| Codes with executable rules | 4 |
| Theorems checked by the Lean kernel | 59,690 |

The statute not read, No. 220/2026, has no text in e-Sbírka. In 9 statutes, annexes that the data hold only as images were not read.
<!-- numbers:end -->

Footnotes are not binding and go out of date in bulk, so we count them separately.

## Examples

Quotations are in the Czech original.

<!-- examples:begin -->
**[§ 16a odst. 2 písm. b), 48/1997 Sb.](https://e-sbirka.gov.cz/sb/1997/48/2026-11-01#par_16a-odst_2-pism_b)** (Outdated provision; double AI reading)

> vydaným orgánem pomoci v hmotné nouzi o dávce, která je mu poskytována podle jiného právního předpisu

The CZK 90 fee for emergency out-of-hours care is waived for people who prove they receive an 'assistance in material need' benefit. The main benefits of that kind, the living allowance and the housing supplement, were replaced from 1 October 2025 by the state social assistance benefit under Act No. 151/2025. The accompanying Act No. 152/2025 updated section 7(1)(f) but not section 16a. People on the new subsistence benefit are therefore not exempt on the wording of the Act; the exemption survives only for recipients of extraordinary immediate assistance.

**[§ 9 odst. 3, 114/1992 Sb.](https://e-sbirka.gov.cz/sb/1992/114/2026-12-01#par_9-odst_3)** (Rule that can never apply; double AI reading)

> Výši odvodů, podmínky pro jejich ukládání i případné prominutí stanoví zvláštní zákon.

Anyone who fells trees for construction and is not ordered to plant replacements must pay a levy to the municipality. Anyone who fells trees illegally must pay a levy to the State Environmental Fund. The amount and conditions are left to a special act. The Constitutional Court noted in its judgment No. 210/2005 Sb. that this act was missing, and we did not find one in today's legislation either. The levy therefore cannot be assessed.

**[§ 25 odst. 5 písm. b) a e), 201/2012 Sb.](https://e-sbirka.gov.cz/sb/2012/201/2026-01-01#par_25-odst_5-pism_e)** (Two rules that contradict each other; double AI reading)

> 50 000 Kč, jde-li o přestupek podle odstavce 1 písm. a), i), p) nebo v), nebo odstavce 2 písm. c)

For one and the same offence, using paints or varnishes with too much organic solvent, the act sets two different maximum fines: CZK 2,000,000 and CZK 50,000. Both apply at the same time and the act does not say which prevails; in case of doubt the lower one should be used. The higher amount was attached to this offence from 1 January 2026, apparently by mistake.

**[§ 10 odst. 2 písm. c), 94/2021 Sb.](https://e-sbirka.gov.cz/sb/2021/94/2025-07-01#par_10-odst_2-pism_c)** (Reference to a provision that is gone; proved)

> c) 100 000 Kč, jde-li o nedodržení mimořádného opatření podle § 2 odst. 2 písm. c), f), g), o), p), q), s) nebo t),

The text refers to Section 2(2)(c), (f), (g), (o), (p), (q), (s) and (t) of this act. They have been gone since 1 December 2022, yet the text still refers to them.
<!-- examples:end -->

## What a fault rests on

- **Proved.** The Lean kernel has checked that the fault follows from the e-Sbírka data, for example that the act has no such provision as the one cited.
- **Mechanical check.** A program found the fault by a fixed rule; there is no proof.
- **Double AI reading.** An AI read the statute and a second reading, separate but by the same kind of model, tried to refute the fault and failed. It is a view on what the text means, not a proof.

It is not proved that the legislator erred, that a provision is void, or that we have found everything. The e-Sbírka data may itself
contain a mistake. For the executable rules, Lean checks theorems about our transcription, not that the transcription matches the act.
No lawyer has assessed the faults, and they are not legal advice.

Details: [methodology](docs/methodology.en.md), [what exactly is proved](docs/lean.md),
[reading protocol](docs/reading-protocol.md), [description of the result files](results/SCHEMA.md).

## How to rebuild everything

You need Python 3, [Lean 4](https://lean-lang.org) (the version is set by `lean-toolchain`) and about 60 GB of disk space. No Python packages are needed.

```sh
# 1. e-Sbírka data; --snapshot is the day whose wording in force is taken
python3 tools/fetch.py
python3 tools/ingest.py --snapshot 2026-12-23

# 2. faults and proofs
python3 tools/find_faults.py && python3 tools/gen_lean.py && python3 tools/build_lean.py
python3 tools/find_faults.py --apply-lean-map
python3 tools/merge_rules.py && python3 tools/precision.py score && python3 tools/summarize.py

# 3. website and the figures in this file
python3 web/build.py --serve 8000
python3 tools/update_readme.py
```

This does not repeat the AI readings; their results are stored in `review/`. The proofs alone can be checked with `python3 tools/build_lean.py`
without downloading the data.

| Folder | Content |
|---|---|
| `CzLaw/` | acts, references, proofs of faults and executable rules in Lean |
| `results/` | faults and summary figures |
| `review/` | both readings with reasons, evidence for the grave findings and the samples |
| `tools/` | download, checks, generators |
| `web/` | bilingual website |

## Data

The source is the [e-Sbírka open data](https://opendata.eselpoint.gov.cz/datove-sady-esbirka/) published by the Czech Ministry of the Interior. Texts of
legislation are official works outside copyright under Czech law (§ 3(a) of Act No. 121/2000 Sb.). Consolidated texts in e-Sbírka are informative
only; the binding text is the one promulgated in the Collection of Laws. This project does not speak for any authority.

## Licence

The code (`CzLaw/`, `tools/`, `web/`) is under the [MIT licence](LICENSE). The findings, explanations and documentation (`results/`, `review/`, `docs/`) are
under [CC BY 4.0](LICENSE-DATA): share and adapt them, giving credit to “Czech Law in Lean” with a link. The texts of the acts are not ours and are not
protected by copyright. The fonts in `web/assets/fonts` are under the SIL OFL.

## Found a mistake?

Open an issue and give the ID of the finding. A finding that does not hold will be corrected or dropped. For lawyers willing to measure the precision of the
double reading there is a blind sample (in Czech), `review/lawyer/posudek.html`; just open it in a browser. Please do not look at `key.json` first.

## Prior work

- [pavelkudrna83/lean-czech-law](https://github.com/pavelkudrna83/lean-czech-law): a consistency check of Czech law with proofs in Lean that also traces the amendment that broke a reference
- [thewulf7/lean-cz-law](https://github.com/thewulf7/lean-cz-law): formal verification of Czech statutes in Lean and Rust
- [darwin/lean-cz-taxes](https://github.com/darwin/lean-cz-taxes): an executable model of Czech taxes and insurance contributions
- [lexifina/lean-us-law](https://github.com/lexifina/lean-us-law): the law of the United States in Lean, the model for the layout of this project
- [MartinMikusat/lean-slovak-law](https://github.com/MartinMikusat/lean-slovak-law): Slovak law in Lean

Created in [T3 Code](https://t3.codes).
