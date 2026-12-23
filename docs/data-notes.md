# Data notes

Facts about the e-Sbírka open data measured while building `data/work/corpus.sqlite`. The tables at the end are
generated (`results/data-stats.json`); the prose explains them.

Rebuild: `python3 tools/fetch.py && python3 tools/ingest.py && python3 tools/data_stats.py`.
First run also unpacks 56 GB of JSON into `data/work/json`; delete that folder to get the space back.

## How the version in force is chosen

1. Dump 001 holds more documents than are valid: superseded twins (`DALSINOV`), withdrawn (`DEPUBLIK`) and cancelled
   (`STORNO`) ones, often with the **same ELI and dates** as the valid document. Dump 002 lists exactly the valid ones
   (all `PUBLIKOV`). Only those are used; always join by document id, never by ELI alone.
2. `0000-00-00` is the text as promulgated. An act that has dated versions is read from the dated version whose
   interval contains the snapshot day (never more than one after step 1). An act with no dated version at all
   (most notices, treaties and never-amended amendments) is read from the promulgated text.
3. Status comes from the metadata record of *that* version (dump 006). An act can have several metadata records; a
   repeal is written only into the newest. `znění-je-zrušen` marks the last version before a repeal, possibly a future
   one, so it does not mean "not in force".
4. `valid_to` is the last day of effect; `repealed_on` is the day after. Acts flagged as never effective count as
   `repealed` with `never_effective=1`. Dates in year 3000 are the source's way to say "date not known yet".

## What the statuses do and do not mean

- **Collections.** `coll='sb'` is the Collection of Laws; `sm` treaties; `ul0`/`ul1` the Official Gazette of 1945–1961,
  whose thousands of obsolete price and nationalisation notices are formally still in force. Restrict by `coll`.
- **Territory `SR`** (Slovak national acts of the federation) is catalogued but has no provisions.
- **`role='other'`** is every act whose class is not `PRAVPRED`: notices, communications, treaties, Constitutional Court
  rulings, corrections, full texts. Most notices consist of a title and one paragraph stored in the `prefix` section.
- **Pure amendments** follow the official nature `CISTNOV`, with two corrections by title and text: 38 acts filed as new
  or mixed whose title opens with an amendment of legislation (268/2011) are `amending`; 24 filed as pure amendments that
  stand alone (565/2004, 260/2016, 261/2007) are `normative`. For acts without loaded text only nature and title are used.

## Reconciliation

- Every Czech act in force has provisions, except 63/2024 Sb.: its only published text starts on 2027-01-01. It is
  in force by its metadata; `act.gap` says why it has no text.
- Four acts promulgated shortly before the snapshot carry the notice "právě digitalizujeme" instead of a text
  (`act.gap`). Two of them (223/2026, 298/2026) are amendments, so **the acts they amend may not show the changes yet**.
- All fragments of the chosen versions were loaded and all have a text record; no path occurs twice; every reference
  found its source provision. There are no unexplained losses.
- External reference point: another project counted 20,014 acts of the Collection in force and 15,082 without pure
  amendments (4,932 removed). Ours: 20,039 and 15,038 (5,001 removed), a difference of 0.1 % and 0.3 %. Their
  snapshot date and rules are not known to us, so the remainder was not broken down act by act.

## Structure of the texts

- `prov.path` is the ELI path after `dokument/`. The source link is
  `https://e-sbirka.gov.cz/` + version ELI without `eli/cz/` + `#` + `anchor`.
- `anchor` follows the e-Sbírka convention (`par_7-odst_5-pism_a`): groups (part, title, chapter, division) are dropped
  unless the unit is itself a group; annexes start with `pril_1` or `prilohy-`. It is **not unique** where numbering
  restarts, mostly in annexes and amending acts.
- `:2` in a path means the second unit of the same name; e-Sbírka numbers `:n` separately in paths and anchors.
- Text introducing a list is an unnumbered `frag`. Letters after it have the `frag` as `parent_id`, but their path omits
  it: `§ 52 písm. c)` is `par_52/pism_c`, child of `par_52/frag_…`. Use the path for legal nesting, `parent_id` for reading.
- `label` is null for unnumbered fragments. `num` is the bare number (`52a`, `c`).
- Roman and word numbering is normalised in paths (`hlava_2` for "HLAVA II"); the text keeps the original.
- 90 loaded fragments have no ELI (empty blocks inserted during later processing); they get `parent/frag_<id>`.
- A few paths are malformed at the source (`cast_/1`, `bod_32/3`, texts directly under the document root). They are kept;
  `kind='other'`, `section='other'`.
- `eff_from` later than the snapshot marks parts of a loaded text that do not apply yet.

## Markup

- `<var>` wraps the printed number ("`<var>(1)</var> Text`"); in annexes the number is often plain text.
- `<a data-odkaz-id="N" class="int_odkaz|ext_odkaz">` is a reference; N equals `ref.odkaz_id`.
- A footnote marker is `<sup>1</sup>)`, usually inside such a link (`rtype='POZNAMKA'`). Never read it as a number:
  "správce1)" means footnote 1. `esb.clean()` renders it as `[pozn. 1]` or drops it.
- Tables are HTML inside one fragment, formulas MathML, maps and forms `<img>` previews of attached files (content not in the
  data). Text uses the entities `&lt; &gt; &amp; &nbsp;`.

## References (008)

- The document id *inside* a target repeats the source document (a defect of the dump). The target version must be read
  from its IRI. Links mostly point to the target version valid when the link was made, not to the current one.
- `ref.tgt_prov` is looked up in the version in force. `how` tells the way: `path`; `anchor` (same citation, moved to
  another part or chapter); `ancestor` (target was an unnumbered fragment, resolved to the unit around it).
- `tgt_path=''` means a whole act and never has `tgt_prov`. EU acts have `tgt_act` null and `tgt_eli` set.
- One link can have several targets ("§ 17 až 21"); each is a row with the same `odkaz_id`.
- A resolved link does not prove that the cited provision still has the same content.
- Unresolved internal links in amending acts mostly point to amending points that take effect later: check `future_prov`
  before calling anything missing. In 94/2021 Sb. § 11 cites § 2, which is gone from the version in force.

## Amendment links (007)

- `src_path` is the fragment in the old version, `tgt_path` in the new one. A repeal has only `src_path`; `tgt_act` is then
  taken from it. `UPRAVUJE` with only one side also occurs (unit dropped or added while its surroundings were amended).
- To find who repealed a unit: `old_prov.last_seen` + 1 day = `amend.effective_from`, `src_path` = the unit, one of its ancestors
  or a fragment inside it. This works for most, not all, cited units (table "Cited units gone"); do not guess for the rest.
- Points of an amending act appear and disappear from version to version with their own effect. Their absence is no repeal.
- `amend` covers all versions, future ones included.

## History

- `old_prov` holds numbered units, groups and footnotes of all earlier versions. `last_seen` is the last day of the last
  version with the unit; null means the unit is in the latest version of an act whose text is not loaded. It covers acts
  in force and also acts they refer to (repealed, Slovak, pending).
- A unit seen only in the promulgated text has `first_seen = last_seen` = promulgation day.
- Rows exist for units that are still in force too; "repealed" means present here and absent from `prov` **by path and anchor**.

## Verification

- 23,747 fragments of ten acts (89/2012, 262/2006, 40/2009, 1/1993, 2/1993, 395/1992, 361/2007, 23/2008, 114/1992, 121/2000):
  text, label, number and parent equal to a separate JSON parse of the raw dumps; the 7,856 references of these acts all
  present. Thirteen provisions were also read one by one.
- 9,301 fragments of 12 acts on the public website: version and every text equal (`tools/spot_check.py`; the site adds
  glossary links, which are ignored).

## Measured tables

<!-- stats:begin -->
Snapshot 2026-12-23. Generated by `python3 tools/data_stats.py`; do not edit.

### Acts by collection, territory and status

| collection | territory | status | acts |
|---|---|---|---|
| sb | CR | in_force | 20,039 |
| sb | CR | not_yet | 79 |
| sb | CR | repealed | 9,495 |
| sb | SR | in_force | 848 |
| sb | SR | repealed | 863 |
| sm | CR | in_force | 2,171 |
| sm | CR | repealed | 93 |
| ul0 | CR | in_force | 583 |
| ul0 | CR | repealed | 2,109 |
| ul0 | SR | in_force | 10 |
| ul0 | SR | repealed | 21 |
| ul1 | CR | in_force | 6,086 |
| ul1 | CR | repealed | 3,797 |
| ul1 | SR | in_force | 12 |
| ul1 | SR | repealed | 3 |

### Czech acts in force by collection and role

| collection | role | acts |
|---|---|---|
| sb | amending | 5,001 |
| sb | normative | 3,350 |
| sb | other | 11,688 |
| sm | other | 2,171 |
| ul0 | amending | 48 |
| ul0 | normative | 380 |
| ul0 | other | 155 |
| ul1 | amending | 618 |
| ul1 | normative | 5,089 |
| ul1 | other | 379 |

### Collection of Laws, Czech acts in force: class, official nature, role

| class | nature | role | acts |
|---|---|---|---|
| DALSIAKT | NOPRAKT | other | 8,660 |
| PRAVPRED | CISTNOV | amending | 4,963 |
| PRAVPRED | NOPRAKT | normative | 2,566 |
| MEZINAKT | NOPRAKT | other | 2,323 |
| PRAVPRED | SMISNOV | normative | 760 |
| DALSIAKT | CISTNOV | other | 640 |
| MEZINAKT | CISTNOV | other | 44 |
| PRAVPRED | CISTNOV | normative | 24 |
| PRAVPRED | NOPRAKT | amending | 22 |
| PRAVPRED | SMISNOV | amending | 16 |
| DALSIAKT | SMISNOV | other | 14 |
| MEZINAKT | SMISNOV | other | 7 |

### Collection of Laws, normative acts in force by kind

| kind | acts |
|---|---|
| VYHLASKA | 1,714 |
| ZAKON | 812 |
| NARIZVLA | 723 |
| DEKRET | 50 |
| ZAKONUST | 33 |
| DEKRETUST | 6 |
| OPATRZAK | 4 |
| NARIZENI | 4 |
| OPATRENI | 3 |
| USNESENI | 1 |

### Acts in force without a usable text

| reason | acts | which |
|---|---|---|
| no version covers the snapshot date | 1 | 63/2024 Sb. |
| text not digitised yet, e-Sbirka shows a placeholder | 4 | 220/2026 Sb., 223/2026 Sb., 294/2026 Sb., 298/2026 Sb. |

### Czech acts in force by the parts their text has

| text | role | acts |
|---|---|---|
| has norma, novela or annexes | amending | 5,664 |
| has norma, novela or annexes | normative | 8,814 |
| has norma, novela or annexes | other | 8,873 |
| title, notice and signature only | amending | 3 |
| title, notice and signature only | normative | 4 |
| title, notice and signature only | other | 5,520 |

### Versions by state

| state | versions |
|---|---|
| old | 56,726 |
| declared | 31,580 |
| current | 29,748 |
| future | 461 |
| withdrawn:DEPUBLIK | 331 |
| withdrawn:DALSINOV | 238 |
| withdrawn:STORNO | 43 |

### Provisions by section

| section | rows |
|---|---|
| prilohy | 1,235,140 |
| norma | 1,067,718 |
| novela | 862,424 |
| prefix | 177,620 |
| postfix | 71,774 |
| ppc | 46,134 |
| zaver | 11,825 |
| other | 216 |

### Provisions by kind

| kind | rows |
|---|---|
| frag | 1,776,912 |
| bod | 587,701 |
| odst | 379,340 |
| pism | 342,662 |
| par | 121,256 |
| cl | 87,500 |
| ppc | 41,859 |
| prefix | 28,876 |
| cast | 24,734 |
| postfix | 20,464 |
| norma | 16,404 |
| priloha | 10,686 |
| novela | 7,822 |
| hlava | 6,861 |
| prilohy | 5,821 |
| oddil | 4,581 |
| poznamkypodcarou | 4,180 |
| dil | 3,000 |
| pol | 711 |
| other | 582 |
| pododdil | 482 |
| zaver | 417 |

### Official references: type and resolution

| type | result | references |
|---|---|---|
| INTUSTAN | path | 558,335 |
| JINYPRED | whole act | 497,788 |
| JINEUSTAN | path | 131,209 |
| POZNAMKA | path | 72,993 |
| JINEUSTAN | provision of an act not in force | 46,717 |
| PREDPEU | outside the catalogue (EU) | 25,767 |
| JINEUSTAN_EU | outside the catalogue (EU) | 22,116 |
| JINEUSTAN | NOT IN THE VERSION IN FORCE | 13,653 |
| JINEUSTAN | anchor | 8,068 |
| PROVADECI | whole act | 1,435 |
| JINEUSTAN | ancestor | 1,043 |
| JINEUSTAN | link has no target | 854 |
| INTUSTAN | NOT IN THE VERSION IN FORCE | 637 |
| JINEUSTAN | whole act | 310 |
| JINYPRED | link has no target | 295 |
| JINEUSTAN | target text not loaded | 283 |
| NADRSBIR | path | 269 |
| INTUSTAN | link has no target | 220 |
| LEGZKR | path | 100 |
| NADRSBIR | link has no target | 31 |
| POZNAMKA | link has no target | 29 |
| POZNAMKA | NOT IN THE VERSION IN FORCE | 19 |
| INTUSTAN | ancestor | 15 |
| NADRSBIR | whole act | 11 |
| NENPRED | path | 9 |
| INTUSTAN | anchor | 8 |
| PREDPEU | link has no target | 8 |
| INTUSTAN | provision of an act not in force | 6 |
| NADRSBIR | provision of an act not in force | 5 |
| INTUSTAN | whole act | 2 |
| NADRSBIR | anchor | 2 |
| NADRSBIR | NOT IN THE VERSION IN FORCE | 1 |

### Consolidation links by instruction

| instruction | links | with old text | with new text |
|---|---|---|---|
| UPRAVUJE | 403,828 | 327,661 | 357,471 |
| ZRUSCAST | 137,455 | 137,392 | 274 |
| VKLADA | 101,245 | 483 | 101,186 |
| ZRUSPRED | 14,142 | 14,142 | 0 |
| ZAMENUJE | 1,967 | 1,315 | 1,322 |
| OPRAVRED | 1,796 | 15 | 1,796 |
| PRECISLUJE | 623 | 621 | 591 |

### Provision history

| what | count |
|---|---|
| old_prov rows | 1,920,373 |
| old_prov acts | 24,744 |
| future_prov rows | 201,060 |
| provisions in loaded texts with later effect | 147 |

### Cited units gone from the version in force: does dump 007 name the amendment that removed them?

| answer | units |
|---|---|
| yes, link names the unit | 3,343 |
| yes, link names an enclosing or inner unit | 1,734 |
| no | 567 |
| only the act was amended that day | 274 |

### Ingest counters

| counter | value |
|---|---|
| fragments_in_dump | 29,050,265 |
| fragments_without_eli | 90 |
| fragments_without_text_record | 0 |
| duplicate_paths | 0 |
| orphans | 0 |
| prov | 3,472,851 |
| refs | 1,382,238 |
| refs_without_source_provision | 0 |
| amend | 661,056 |

### Markup in texts: opening tags

| tag | count |
|---|---|
| td | 8,000,379 |
| var | 1,966,481 |
| tr | 1,505,467 |
| a | 1,348,018 |
| br | 638,650 |
| th | 423,958 |
| sup | 276,969 |
| b | 135,171 |
| tbody | 70,754 |
| table | 70,704 |
| i | 48,289 |
| sub | 37,546 |
| img | 27,100 |
| u | 4,726 |
| span | 1,510 |
| thead | 686 |
| p | 615 |
| strong | 307 |
| col | 244 |
| div | 197 |
| s | 172 |
| colgroup | 78 |
| q | 41 |
| tfoot | 4 |
| em | 2 |
| all MathML tags | 162,351 |

### Entities, special characters, footnotes

| what | count |
|---|---|
| footnote markers | 117,890 |
| &gt; | 5,776 |
| &amp; | 5,697 |
| &lt; | 5,143 |
| no-break space | 2,036 |
| &nbsp; | 1,015 |
| zero-width space | 536 |
| soft hyphen | 77 |
| &#13; | 1 |
| &#10; | 1 |
<!-- stats:end -->
