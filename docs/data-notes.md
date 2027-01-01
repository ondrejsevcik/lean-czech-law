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

- Every Czech act in force has provisions, except those listed in the generated table below with a reason (`act.gap`).
- Acts promulgated shortly before the snapshot carry the notice "právě digitalizujeme" instead of a text. Many are amendments, so
  **the acts they amend do not show those changes yet**. `results/summary.json` lists them under `undigitised`.
- `tools/corrections.json` names acts that the metadata list as in force although a later act repealed them (130/2002, 86/1937).
- All fragments of the chosen versions were loaded and all have a text record; no path occurs twice; every reference
  found its source provision. There are no unexplained losses.
- External reference point: another project counted 20,014 acts of the Collection in force and 15,082 without pure
  amendments (4,932 removed). Ours on 23 December 2026: 20,039 and 15,038 (5,001 removed), a difference of 0.1 % and 0.3 %. Their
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
Snapshot 2027-01-01. Generated by `python3 tools/data_stats.py`; do not edit.

### Acts by collection, territory and status

| collection | territory | status | acts |
|---|---|---|---|
| sb | CR | in_force | 20,115 |
| sb | CR | not_yet | 9 |
| sb | CR | repealed | 9,543 |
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
| sb | amending | 5,034 |
| sb | normative | 3,385 |
| sb | other | 11,696 |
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
| PRAVPRED | CISTNOV | amending | 4,975 |
| PRAVPRED | NOPRAKT | normative | 2,602 |
| MEZINAKT | NOPRAKT | other | 2,331 |
| PRAVPRED | SMISNOV | normative | 759 |
| DALSIAKT | CISTNOV | other | 640 |
| MEZINAKT | CISTNOV | other | 44 |
| PRAVPRED | NOPRAKT | amending | 43 |
| PRAVPRED | CISTNOV | normative | 24 |
| PRAVPRED | SMISNOV | amending | 16 |
| DALSIAKT | SMISNOV | other | 14 |
| MEZINAKT | SMISNOV | other | 7 |

### Collection of Laws, normative acts in force by kind

| kind | acts |
|---|---|
| VYHLASKA | 1,719 |
| ZAKON | 825 |
| NARIZVLA | 738 |
| DEKRET | 50 |
| ZAKONUST | 34 |
| DEKRETUST | 6 |
| NARIZENI | 5 |
| OPATRZAK | 4 |
| OPATRENI | 3 |
| USNESENI | 1 |

### Acts in force without a usable text

| reason | acts | which |
|---|---|---|
| text not digitised yet, e-Sbirka shows a placeholder | 39 | 220/2026 Sb., 221/2026 Sb., 222/2026 Sb., 223/2026 Sb., 271/2026 Sb., 272/2026 Sb., 273/2026 Sb., 281/2026 Sb., 282/2026 Sb., 283/2026 Sb., 286/2026 Sb., 287/2026 Sb., 288/2026 Sb., 289/2026 Sb., 292/2026 Sb., 294/2026 Sb., 295/2026 Sb., 296/2026 Sb., 297/2026 Sb., 298/2026 Sb., 299/2026 Sb., 300/2026 Sb., 301/2026 Sb., 302/2026 Sb., 303/2026 Sb., 304/2026 Sb., 305/2026 Sb., 306/2026 Sb., 307/2026 Sb., 308/2026 Sb., 310/2026 Sb., 311/2026 Sb., 312/2026 Sb., 313/2026 Sb., 314/2026 Sb., 315/2026 Sb., 317/2026 Sb., 318/2026 Sb., 319/2026 Sb. |

### Czech acts in force by the parts their text has

| text | role | acts |
|---|---|---|
| has norma, novela or annexes | amending | 5,675 |
| has norma, novela or annexes | normative | 8,837 |
| has norma, novela or annexes | other | 8,882 |
| title, notice and signature only | amending | 25 |
| title, notice and signature only | normative | 17 |
| title, notice and signature only | other | 5,519 |

### Versions by state

| state | versions |
|---|---|
| old | 57,001 |
| declared | 31,588 |
| current | 29,825 |
| withdrawn:DEPUBLIK | 331 |
| withdrawn:DALSINOV | 240 |
| future | 192 |
| withdrawn:STORNO | 43 |

### Provisions by section

| section | rows |
|---|---|
| prilohy | 1,234,249 |
| norma | 1,068,160 |
| novela | 868,973 |
| prefix | 177,959 |
| postfix | 72,096 |
| ppc | 46,024 |
| zaver | 11,835 |
| other | 216 |

### Provisions by kind

| kind | rows |
|---|---|
| frag | 1,782,854 |
| bod | 588,525 |
| odst | 379,456 |
| pism | 341,690 |
| par | 121,336 |
| cl | 88,121 |
| ppc | 41,750 |
| prefix | 28,953 |
| cast | 24,760 |
| postfix | 20,507 |
| norma | 16,435 |
| priloha | 10,667 |
| novela | 7,833 |
| hlava | 6,851 |
| prilohy | 5,823 |
| oddil | 4,573 |
| poznamkypodcarou | 4,179 |
| dil | 3,006 |
| pol | 711 |
| other | 582 |
| pododdil | 482 |
| zaver | 418 |

### Official references: type and resolution

| type | result | references |
|---|---|---|
| INTUSTAN | path | 560,514 |
| JINYPRED | whole act | 499,229 |
| JINEUSTAN | path | 128,700 |
| POZNAMKA | path | 72,760 |
| JINEUSTAN | provision of an act not in force | 47,799 |
| PREDPEU | outside the catalogue (EU) | 24,994 |
| JINEUSTAN_EU | outside the catalogue (EU) | 22,121 |
| JINEUSTAN | NOT IN THE VERSION IN FORCE | 13,761 |
| JINEUSTAN | anchor | 7,031 |
| TEXT | path | 1,895 |
| PROVADECI | whole act | 1,331 |
| JINEUSTAN | ancestor | 1,044 |
| TEXT | whole act | 522 |
| JINEUSTAN | link has no target | 499 |
| INTUSTAN | NOT IN THE VERSION IN FORCE | 492 |
| NADRSBIR | path | 313 |
| JINEUSTAN | whole act | 308 |
| JINYPRED | link has no target | 295 |
| JINEUSTAN | target text not loaded | 282 |
| INTUSTAN | link has no target | 214 |
| LEGZKR | path | 101 |
| NADRSBIR | link has no target | 31 |
| NADRSBIR | whole act | 30 |
| POZNAMKA | link has no target | 29 |
| INTUSTAN | anchor | 16 |
| POZNAMKA | NOT IN THE VERSION IN FORCE | 16 |
| INTUSTAN | ancestor | 15 |
| NENPRED | path | 9 |
| PREDPEU | link has no target | 8 |
| INTUSTAN | provision of an act not in force | 6 |
| NADRSBIR | provision of an act not in force | 5 |
| INTUSTAN | whole act | 4 |
| NADRSBIR | anchor | 3 |
| NADRSBIR | NOT IN THE VERSION IN FORCE | 2 |
| JINYPRED | outside the catalogue (EU) | 1 |

### Consolidation links by instruction

| instruction | links | with old text | with new text |
|---|---|---|---|
| UPRAVUJE | 403,834 | 327,661 | 357,477 |
| ZRUSCAST | 137,460 | 137,397 | 274 |
| VKLADA | 101,245 | 483 | 101,186 |
| ZRUSPRED | 14,144 | 14,144 | 0 |
| ZAMENUJE | 1,969 | 1,317 | 1,324 |
| OPRAVRED | 1,798 | 15 | 1,798 |
| PRECISLUJE | 624 | 622 | 592 |

### Provision history

| what | count |
|---|---|
| old_prov rows | 1,929,230 |
| old_prov acts | 24,807 |
| future_prov rows | 98,475 |
| provisions in loaded texts with later effect | 94 |

### Cited units gone from the version in force: does dump 007 name the amendment that removed them?

| answer | units |
|---|---|
| yes, link names the unit | 3,424 |
| yes, link names an enclosing or inner unit | 1,734 |
| no | 409 |
| only the act was amended that day | 265 |

### Ingest counters

| counter | value |
|---|---|
| fragments_in_dump | 29,060,123 |
| fragments_without_eli | 111 |
| fragments_without_text_record | 0 |
| duplicate_paths | 0 |
| orphans | 0 |
| prov | 3,479,512 |
| refs | 1,381,963 |
| refs_without_source_provision | 0 |
| amend | 661,074 |

### Markup in texts: opening tags

| tag | count |
|---|---|
| td | 8,032,864 |
| var | 1,968,153 |
| tr | 1,507,071 |
| a | 1,347,219 |
| br | 638,338 |
| th | 424,334 |
| sup | 276,046 |
| b | 134,250 |
| tbody | 70,912 |
| table | 70,862 |
| i | 48,849 |
| sub | 37,615 |
| img | 27,099 |
| u | 4,711 |
| span | 1,632 |
| thead | 835 |
| p | 615 |
| strong | 307 |
| col | 244 |
| div | 197 |
| s | 172 |
| colgroup | 78 |
| q | 41 |
| tfoot | 4 |
| em | 2 |
| all MathML tags | 182,624 |

### Entities, special characters, footnotes

| what | count |
|---|---|
| footnote markers | 117,672 |
| &gt; | 5,776 |
| &amp; | 5,697 |
| &lt; | 5,172 |
| no-break space | 2,036 |
| &nbsp; | 1,107 |
| zero-width space | 529 |
| soft hyphen | 77 |
| &#13; | 1 |
| &#10; | 1 |
<!-- stats:end -->
