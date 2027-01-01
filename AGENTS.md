# Instructions for agents

This repository looks for faults in Czech law in force: references that lead nowhere, rules that contradict each other, penalty lists
that forgot an offence. Structure and references of all acts are Lean 4 data, so part of the findings are proved. People read the
results on a Czech/English website and in the two README files.

Read this file first, then only what your task needs:

| Task | Read |
|---|---|
| Anything that touches findings or public claims | "Honesty rules" in [docs/DESIGN.md](docs/DESIGN.md) |
| Database tables and columns | [docs/DESIGN.md](docs/DESIGN.md), quirks of the source in [docs/data-notes.md](docs/data-notes.md) |
| Reading statutes, second reading, evidence check, recheck | [docs/reading-protocol.md](docs/reading-protocol.md) |
| How findings are made and measured | [docs/methodology.en.md](docs/methodology.en.md) |
| Lean: what is proved, what is trusted | [docs/lean.md](docs/lean.md) |
| Fields of the result files | [results/SCHEMA.md](results/SCHEMA.md) |
| Website and its inputs | [web/README.md](web/README.md) |

Every script in `tools/` explains itself in the comment at its top.

## Rules

1. A finding has a basis: `proved` (Lean theorem), `mechanical` (program rule) or `reading` (two AI readings). Never raise it.
2. A proof shows what follows from the e-Sbírka data. It does not show that the legislator erred. No lawyer has assessed the findings.
   Never write otherwise.
3. Quote the law verbatim, and check it against the corpus. Never cite a provision from memory.
4. Never type a figure by hand. Figures come from `results/`; the README blocks between `<!-- …:begin -->` and `<!-- …:end -->`
   are written by `tools/update_readme.py`.
5. No `sorry`, custom `axiom` or `native_decide` in Lean. Core Lean only, no Mathlib. In Python, the standard library only.
6. Readings in `review/first` and `review/second` are history. Do not edit them; record later decisions in `review/recheck/`.
7. The measured accuracy stays as measured. Fixing the errors a sample showed does not change its score; only a new sample does.
8. Do not open `review/lawyer/key.json` when you judge the blind sample, and do not show it to a judge.
9. No personal data, local paths, host names or secrets in files or commit messages.

## Generated files: change the source, not the output

| Output | Made by |
|---|---|
| `CzLaw/Data`, `CzLaw/Refs`, `CzLaw/Faults`, `CzLaw/Corpus.lean`, `CzLaw/References.lean`, `CzLaw.lean` | `tools/gen_lean.py` |
| `results/faults.jsonl`, `results/doubtful.jsonl` | `tools/find_faults.py` |
| `results/summary.json` | `tools/summarize.py` |
| `results/rules.json` | `tools/merge_rules.py` from `results/rules/*.json` |
| `docs/changes.*.md`, `results/changes.json` | `tools/changes_report.py` |
| tables in `docs/data-notes.md` | `tools/data_stats.py` |
| `web/build/` (not in git) | `web/build.py` |

Written by hand: `CzLaw/Core`, `CzLaw/Rules`, `results/rules/*.json`, `tools/`, `web/*.py`, `docs/` and `review/`.

To correct a wrong program finding, fix the rule in `tools/fault_scan.py`, `tools/find_faults.py` or `tools/wording.py`, so the same
mistake disappears everywhere. Use `tools/reviewed.json` only for a single case no rule can cover. For a wrong reading finding, add
a line to `review/recheck/`. Then run the pipeline below from `find_faults.py`.

## Setup

Python 3 and Lean (version in `lean-toolchain`). A fresh clone has no corpus: `data/raw` and `data/work` are not in git.
Most checks, and every pipeline step except the Lean build, need `data/work/corpus.sqlite`:

```sh
python3 tools/fetch.py                            # e-Sbírka dumps; about 60 GB of disk with the next step
python3 tools/ingest.py --snapshot 2027-01-01     # builds data/work/corpus.sqlite
```

The server always offers today's data, so a later download can differ slightly from the published results.

Look at the law: `python3 tools/show_act.py 262/2006 52` prints § 52 of Act No. 262/2006 Sb.
Look at the findings in one act: `python3 tools/find_faults.py --act 262/2006` (writes nothing).

## Pipeline

```sh
python3 tools/find_faults.py && python3 tools/gen_lean.py && python3 tools/build_lean.py
python3 tools/find_faults.py --apply-lean-map     # takes over theorem names, drops what Lean refuted
python3 tools/merge_rules.py && python3 tools/precision.py score && python3 tools/summarize.py
python3 tools/update_readme.py
python3 web/build.py --serve 8000
```

A full Lean build takes several minutes on a laptop and uses a lot of memory; limit it with `--jobs` and `--memory-gb`.

## Checks before a commit

```sh
python3 -m unittest discover -s tools/tests
python3 -m unittest discover -s web/tests
python3 tools/check_review.py && python3 tools/check_high.py && python3 tools/recheck.py check
python3 tools/check_rule_quotes.py && python3 tools/merge_rules.py --check && python3 tools/update_readme.py --check
```

They are independent, so run them in parallel. After a change in Lean or in the data, also run `tools/build_lean.py` (it includes the
axiom audit) and `tools/audit_data.py`. Run what your change touches, and say what you could not run.

## Publishing the website

The site at https://ondrejsevcik.github.io/lean-czech-law/ is the content of `web/build/site` on the branch `gh-pages`, never edited by hand.
Publish only when asked: build with `python3 web/build.py --base-url https://ondrejsevcik.github.io/lean-czech-law/`, add an empty
`.nojekyll`, and push the folder as a commit on `gh-pages`.

## New snapshot of the law

1. Copy `data/work/corpus.sqlite` and `results/` into a folder outside git, here `OLD_DIR`, for example under `data/work/`.
2. `tools/fetch.py --refresh`, then `tools/ingest.py --snapshot DATE`.
3. `tools/compare_corpora.py OLD_DIR/corpus.sqlite data/work/corpus.sqlite --out data/work/changes`.
4. `tools/recheck.py plan OLD_DIR data/work/changes`, then decide each listed finding in `review/recheck/`.
5. Read the new and changed statutes in new batches (reading protocol, "Batches of a new snapshot").
6. Check whether the codes in `CzLaw/Rules` changed.
7. Run the pipeline, draw and judge a fresh accuracy sample (`tools/precision.py draw`), then run
   `tools/data_stats.py` and `tools/changes_report.py OLD_DIR data/work/changes`.
8. Update the dates written in prose (`git grep` for the old date) and run all checks.

Acts listed under `undigitised` in `results/summary.json` have no text in e-Sbírka yet. Their changes are missing, so a finding
may already be repaired; say so where it matters.

## Language and commits

- Czech is the main language of public texts, English mirrors it. Change `README.md` with `README.en.md`, and
  `docs/methodology.cs.md` with `docs/methodology.en.md`. Write plainly, for readers who are not lawyers.
- Code, identifiers, agent documents and commit messages are in English.
- Conventional Commits, small, only your own paths (`git add <paths>`, never `git add -A`). Push only when asked.
