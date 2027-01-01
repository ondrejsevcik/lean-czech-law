<img src="assets/icon.svg" width="64" height="64" alt="">

# Czech Law in Lean

[Česky](README.md)

We look for faults in Czech law in force: references that lead nowhere, rules that contradict each other, and offences for which
the act forgot to set the fine. The structure and references of all acts of the Collection of Laws in force are written here in the proof language
[Lean 4](https://lean-lang.org), so some of the faults are mathematically proved. Every fault quotes the act verbatim and links to e-Sbírka.

## Results

<!-- numbers:begin -->
As of 1 January 2027. Filled in by `tools/update_readme.py`.

| | |
|---|---:|
| Acts in force | 8,419 |
| References checked | 952,389 |
| **Faults in operative text** | **2,368** |
| of them of high severity | 29 |
| in operative text: proved / mechanical check / double AI reading | 375 / 249 / 1,744 |
| All faults, with annexes and footnotes | 5,427 |
| Doubtful places, not counted as faults | 162 |
| Correct faults in a random sample (without double reading) | 201 / 215 (93.5%, 95% interval 89.4% – 96.1%) |
| Precision of the double AI reading | not measured, see [methodology](docs/methodology.en.md) |
| Statutes read by an AI | 826 / 828 (100.0% of the text) |
| Codes with executable rules | 4 |
| Theorems checked by the Lean kernel | 59,767 |

The statutes not read, Nos. 220/2026 and 272/2026, have no text in e-Sbírka yet. In 9 statutes, annexes that the data hold only as images were not read. The data also lag behind: for 39 acts in force from recent weeks (24 of them amendments) e-Sbírka has no text yet, so their changes are missing here.
<!-- numbers:end -->

Footnotes are not binding and go out of date in bulk, so we count them separately.

## Examples

Quotations are in the Czech original.

<!-- examples:begin -->
**[§ 16a odst. 2 písm. b), 48/1997 Sb.](https://e-sbirka.gov.cz/sb/1997/48/2026-11-01#par_16a-odst_2-pism_b)** (Outdated provision; double AI reading)

> vydaným orgánem pomoci v hmotné nouzi o dávce, která je mu poskytována podle jiného právního předpisu

The CZK 90 fee for out-of-hours care is waived for people who prove a material-need benefit. From October 2025, however, the living allowance and the housing supplement were gradually replaced by state social assistance, which is not a material-need benefit. The accompanying act dealt with this elsewhere in the Health Insurance Act, but not for the fee. On the wording, the exemption is left only for recipients of one-off emergency assistance; we found no official guidance for recipients of the new benefit.

**[§ 92 odst. 4 písm. e), 49/1997 Sb.](https://e-sbirka.gov.cz/sb/1997/49/2027-01-01#par_92-odst_4-pism_e)** (Reference to a renumbered provision; Mechanical check)

> e) od 100 000 Kč do 5 000 000 Kč, jde-li o přestupek podle odstavce 1 písm. k) nebo m) nebo odstavce 3 písm. d).

The heaviest fine, CZK 100,000 to 5,000,000, is tied to letters (k) and (m). These used to mean disobeying an order of the Ministry, and running air transport or an airport without a permit. Amendment No. 152/2023 Sb. shifted the letters by mistake from 1 July 2023. Letters (k) and (m) now mean flying a sport aircraft without a pilot licence and disobeying the airport operator, for which the maximum had been CZK 300,000.

**[§ 25 odst. 5 písm. b) a c), 201/2012 Sb.](https://e-sbirka.gov.cz/sb/2012/201/2027-01-01#par_25-odst_5-pism_b)** (Gap in the rules; double AI reading)

> podle odstavce 2 písm. c) nebo h)

The act makes it an offence for an importer or supplier not to label a paint or varnish, and for a firm to work without a required authorisation, for example to measure emissions. But since 1 January 2026 these two offences are missing from the list of fines. Before that the maximum was CZK 500,000 and CZK 2,000,000. According to the government's comparative text attached to the bill, the brackets were meant to stay; the text of amendment No. 42/2025 Sb. has different letters. What remains is the general cap of CZK 1,000.

**[§ 91 odst. 17 písm. d), 458/2000 Sb.](https://e-sbirka.gov.cz/sb/2000/458/2027-01-01#par_91-odst_17-pism_d)** (Reference to a provision that does not exist; proved)

> d) 3 000 000 Kč, jde-li o přestupek uvedený v odstavci 3 písm. t), odstavci 4 písm. zc), odstavci 13 nebo 15.

The act sets a fine of up to CZK 3,000,000 for the offence in paragraph 4(zc), but there is no such letter. Members of parliament proposed it for breaches of the EU rules on access to electricity metering data. In the final Act No. 87/2025 Sb. this offence received letter (za), but the reference in the list of fines was not changed. By the text only the higher level for the whole of paragraph 4 therefore applies to it: up to CZK 50,000,000 or 1 % of net turnover.
<!-- examples:end -->

## What a fault rests on

- **Proved.** The Lean kernel has checked that the fault follows from the e-Sbírka data, for example that the act has no such provision as the one cited.
- **Mechanical check.** A program found the fault by a fixed rule; there is no proof.
- **Double AI reading.** An AI read the statute and a second reading, separate but by the same kind of model, tried to refute the fault and failed. It is a view on what the text means, not a proof.

It is not proved that the legislator erred, that a provision is void, or that we have found everything. The e-Sbírka data may itself
contain a mistake. For the executable rules, Lean checks theorems about our transcription, not that the transcription matches the act.
No lawyer has assessed the faults, and they are not legal advice.

Details: [methodology](docs/methodology.en.md), [what changed on 1 January 2027](docs/changes.en.md), [what exactly is proved](docs/lean.md),
[reading protocol](docs/reading-protocol.md), [description of the result files](results/SCHEMA.md),
[instructions for AI agents](AGENTS.md).

## How to rebuild everything

You need Python 3, [Lean 4](https://lean-lang.org) (the version is set by `lean-toolchain`) and about 60 GB of disk space. No Python packages are needed.

```sh
# 1. e-Sbírka data; --snapshot is the day whose wording in force is taken
python3 tools/fetch.py
python3 tools/ingest.py --snapshot 2027-01-01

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
| `review/` | both readings with reasons, evidence for the serious findings and the samples |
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
