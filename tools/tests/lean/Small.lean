import CzLaw.Core
/- Small hand-made corpus for tools/tests/test_lean.py. Wording of the acts is invented. -/
namespace CzLaw
czech_catalogue r#"
sb/2006/262 in_force
sb/1991/582 in_force
sb/1965/65 repealed 20070101
sb/2026/500 not_yet 20270101
"#
czech_act a1991_582 r#"
eli sb/1991/582
citation 582/1991 Sb.
title o organizaci
kind zakon
status in_force
from 1992-01-01
version 2026-01-01
body
norma 1
 cast_1 2
  § 5 3
   (1) 4
    a) 5
    o) 6
    o:2) 7
    q) 8
 cast_2 9
  § 6 10 x
  § 6a 11
"#
czech_act a2006_262 r#"
eli sb/2006/262
citation 262/2006 Sb.
title zákoník práce
kind zakon
status in_force
from 2007-01-01
version 2026-01-01
body
norma 21
 cast_2 21
  § 52 22
   c) 23
"#
czech_refs a2006_262 r#"
§ 52/c)
> a1991_582 § 5/(1)/a)
> a1991_582 norma/cast_1
> .
> a1991_582 § 6a
/
> . § 52
"#

theorem missingProvision : MissingProvision a2006_262 (path% "norma/cast_2/§ 52/c)") a1991_582 (path% "§ 5/(2)") :=
  missingProvision_of_check a1991_582.wellFormed kernel_true
theorem missingAct : MissingAct catalogue a2006_262 [] "sb/2006/263" :=
  missingAct_of_check catalogue_ordered kernel_true
theorem repealedAct : RepealedAct catalogue a2006_262 [] "sb/1965/65" 20070101 :=
  repealedAct_of_check catalogue_ordered kernel_true
theorem futureAct : FutureAct catalogue a2006_262 [] "sb/2026/500" 20270101 :=
  futureAct_of_check catalogue_ordered kernel_true
theorem duplicate : DuplicateSiblings a1991_582 (path% "norma/cast_1/§ 5/(1)") (step% "o)") (step% "o:2)") :=
  duplicateSiblings_of_check kernel_true
theorem repealedProvision : RepealedProvision a2006_262 [] a1991_582 (path% "norma/cast_2/§ 6") :=
  repealedProvision_of_check kernel_true
theorem gap : NumberingGap a1991_582 (path% "norma/cast_1/§ 5/(1)") (step% "o)") (step% "p)") (step% "q)") :=
  numberingGap_of_check a1991_582.wellFormed kernel_true
theorem ambiguous : AmbiguousCitation a1991_582 (path% "norma/cast_1/§ 5/(1)/o)")
    (path% "norma/cast_1/§ 5/(1)/o:2)") (path% "§ 5/(1)/o)") :=
  ambiguousCitation_of_check kernel_true

-- the elaborated notation is what it looks like
example : path% "norma/§ 5/(1)" = [⟨.norma, "", 0⟩, .par "5", .odst "1"] := rfl
example : step% "o:2)" = ⟨.pism, "o", 2⟩ := rfl
example : (step% "§ 52").code = (Step.par "52").code := rfl

czech_corpus
czech_references
theorem complete : ∀ e ∈ catalogue.entries, e.status = .inForce → ∃ a ∈ corpus.acts, a.key = e.key :=
  Catalogue.coveredBy_sound corpus_covers
end CzLaw
