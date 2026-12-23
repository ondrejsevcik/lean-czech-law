# web

Static bilingual site: Czech at `/`, English at `/en/`. Python standard library to build, plain HTML, CSS and
JavaScript to serve. Works from any static host and any subpath; makes no external requests.
Opening the files directly (`file://`) does not work, because the lists fetch JSON.

    python3 web/build.py --serve 8000            real results  -> web/build/site
    python3 web/fixtures/generate.py             make sample data (50,000 faults) in web/fixtures/out
    python3 web/build.py --fixtures --serve 8000 sample data   -> web/build/sample, banner on every page
    python3 web/build.py --pages-only            only re-render pages, reuse the data
    python3 web/build.py --base-url https://…/   absolute canonical and hreflang addresses (set when publishing)
    python3 -m unittest discover web/tests

`tools/build_web_data.py` checks the inputs and writes sharded JSON; `web/build.py` runs it and renders the pages.
Labels are in `content.py`, longer texts in `build.py`, Czech typography in `typo.py`.

## Inputs

Required: `results/summary.json`, `results/faults.jsonl`, `data/work/corpus.sqlite` (tables `meta`, `act`, `prov`, `ref`).
Optional: `precision.json`, `build.json`, `rules.json`; without them the pages say the figures are not available yet.
`doubtful.jsonl` has the shape of `faults.jsonl`; it gets its own page and is never counted.
How much has been read is computed by `reading.py` from `review/`. The home page leads with the faults listed in
`content.LEAD`, filled up from `featured`. The same list feeds README (`tools/update_readme.py`).

The build stops when a record has an unknown family, basis, severity or context, when `id, family, kind, basis, act,
quote, severity, context, url` is empty, when an id repeats, when `basis` is `proved` and `lean` is empty, when
`summary.json` counts differ from `faults.jsonl`, and when anything is marked as sample data (`"sample": true`,
ids starting `SAMPLE-`, `meta.sample = 1`).

### faults.jsonl
As in `docs/DESIGN.md`. `act`, `target_act` and `broken_by` may be a citation (`262/2006 Sb.`) or an ELI.
Dates are ISO. Optional extra field `highlight`: the exact words inside `quote` that are wrong. Without it the build
looks for the target's label or citation, or a doubled word; if it finds nothing, nothing is marked and the page says so.

### summary.json
    { "snapshot_date": "2026-12-01",
      "acts": {"in_force": 0, "total": 0},
      "provisions": 0,
      "references": {"total": 0, "checked": 0,
                     "deliberate": {"transitional": 0, "amending": 0, "as_of": 0, "historical": 0}},
      "faults": {"total": 0, "by_family": {}, "by_basis": {}, "by_severity": {}, "by_context": {}, "by_kind": {}},
      "kinds": {"missing_target": {"cs": "Odkaz na neexistující ustanovení", "en": "Reference to a provision that does not exist"}},
      "featured": ["fault-id"],
      "gaps": [{"cs": "…", "en": "…"}] }
Zero counts may be left out. `kinds` names every value of `kind`. `featured` picks the faults on the home page, in order;
without it the build picks severe ones in frequently cited acts. `gaps` are added to the limits in the methodology.
Where `acts`, `provisions` or `references` are missing, they are counted from the corpus:
provisions are `par, cl, odst, pism, bod, pol`, acts exclude the role `other`. Counts per act always come from the corpus.

### precision.json
    { "seed": 1, "method_cs": "…", "method_en": "…",
      "strata": [{"family": "reference", "basis": "proved", "population": 0, "sampled": 200, "correct": 191, "unclear": 4}] }
The site computes precision as correct / sampled and a 95% Wilson interval. Unclear cases count as incorrect.
`method_*` must say who judged the sample (a person or an AI).

### build.json
    { "ok": true, "toolchain": "leanprover/lean4:v4.35.0", "theorems": 0, "sorry": 0, "custom_axioms": 0,
      "native_decide": 0, "built_at": "2026-12-01T10:00:00Z" }
Anything but `"ok": true` stops the build.

### rules.json
    { "modules": [{
        "id": "vypovedni-doba", "act": "262/2006 Sb.", "title_cs": "…", "title_en": "…",
        "summary_cs": "…", "summary_en": "…", "sections": ["§ 51"],
        "theorems": [{"name": "CzLaw.Rules.…", "statement_cs": "…", "statement_en": "…", "quote": "…", "path": "par_51/odst_1"}],
        "assumptions_cs": "…", "assumptions_en": "…",
        "findings": ["fault-id", {"text_cs": "…", "text_en": "…", "nature": "gap", "verdict_reason": "…"}],
        "doubtful": [], "rejected": [] }] }
`id` becomes the address and must be unique. `summary_*` is optional. A finding is a fault id or a note.
Notes are shown as observations with their `nature` (`content.NATURE`), are not counted as faults, and `rejected` ones are only counted.

## Output data
`faults.json` holds one code per fault for filtering, `q/` the search text (loaded on the first search), `r/<lang>/` rows
to display, `d/` full records by FNV-1a hash of the id, `acts.json` the act list, `a/<lang>/` one record per act.

Fonts: Literata and Libre Franklin, SIL Open Font License (`assets/fonts/OFL-*.txt`).
