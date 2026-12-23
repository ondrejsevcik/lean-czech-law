/-! # The Constitution (Ústava, 1/1993 Sb.) as executable rules

Votes and majorities, the legislative process and the forming of a government as transition systems,
deadlines of presidential elections, the standing-in for the president, and the thresholds of the election act.
`Zdroj:` gives the act and the provision, `Text:` its words verbatim (checked by `tools/check_rule_quotes.py`);
"Pomocná definice" marks a definition without legal content of its own. Assumptions and open questions are
listed in `results/rules/ustava.json`. -/

namespace CzLaw.Rules.Constitution

/-! ## Votes -/

/-- Members present and members voting for. Whoever is present and does not vote for counts against. Pomocná definice. -/
structure Vote where
  present : Nat
  yes : Nat
deriving DecidableEq, Repr

/-- Zdroj: 1/1993 čl. 16 odst. 1
Text: „Poslanecká sněmovna má 200 poslanců“ -/
def chamberSize : Nat := 200

/-- Zdroj: 1/1993 čl. 16 odst. 2
Text: „Senát má 81 senátorů“ -/
def senateSize : Nat := 81

/-- The four majorities.

Zdroj: 1/1993 čl. 39 odst. 2
Text: „K přijetí usnesení komory je třeba souhlasu nadpoloviční většiny přítomných poslanců nebo senátorů,
nestanoví-li Ústava jinak.“

Zdroj: 1/1993 čl. 39 odst. 3
Text: „je třeba souhlasu nadpoloviční většiny všech poslanců a nadpoloviční většiny všech senátorů“

Zdroj: 1/1993 čl. 39 odst. 4
Text: „K přijetí ústavního zákona a souhlasu k ratifikaci mezinárodní smlouvy uvedené v čl. 10a odst. 1 je třeba
souhlasu třípětinové většiny všech poslanců a třípětinové většiny přítomných senátorů.“ -/
inductive Majority | present | all | threeFifthsPresent | threeFifthsAll
deriving DecidableEq, Repr

/-- The part of a majority that concerns the votes. Pomocná definice. -/
def Majority.Met (m : Majority) (size : Nat) (v : Vote) : Prop :=
  match m with
  | .present => v.present < 2 * v.yes
  | .all => size < 2 * v.yes
  | .threeFifthsPresent => 3 * v.present ≤ 5 * v.yes
  | .threeFifthsAll => 3 * size ≤ 5 * v.yes

instance (m : Majority) (n : Nat) (v : Vote) : Decidable (m.Met n v) := by
  cases m <;> exact Nat.decLe _ _

/-- A chamber of `size` members adopts a resolution.

Zdroj: 1/1993 čl. 39 odst. 1
Text: „Komory jsou způsobilé se usnášet za přítomnosti alespoň jedné třetiny svých členů.“ -/
def Passes (m : Majority) (size : Nat) (v : Vote) : Prop :=
  v.yes ≤ v.present ∧ v.present ≤ size ∧ size ≤ 3 * v.present ∧ m.Met size v

instance (m : Majority) (n : Nat) (v : Vote) : Decidable (Passes m n v) :=
  inferInstanceAs (Decidable (_ ∧ _ ∧ _ ∧ _))

/-- With how many votes the Chamber of Deputies can adopt a resolution at all: 34 of 200 for an ordinary
law (67 present), 101 for an absolute majority, 120 for a constitutional law. -/
theorem chamber_minimum (y : Nat) :
    ((∃ p, Passes .present chamberSize ⟨p, y⟩) ↔ 34 ≤ y ∧ y ≤ 200) ∧
    ((∃ p, Passes .all chamberSize ⟨p, y⟩) ↔ 101 ≤ y ∧ y ≤ 200) ∧
    ((∃ p, Passes .threeFifthsAll chamberSize ⟨p, y⟩) ↔ 120 ≤ y ∧ y ≤ 200) := by
  simp only [Passes, Majority.Met, chamberSize]
  refine ⟨⟨?_, fun h => ⟨max 67 y, ?_⟩⟩, ⟨?_, fun h => ⟨y, ?_⟩⟩, ⟨?_, fun h => ⟨y, ?_⟩⟩⟩
  all_goals first | (rintro ⟨p, h⟩; omega) | omega

/-- The Senate: 14 of 81 for an ordinary resolution (27 present), 17 for a constitutional law, 41 for an
absolute majority. -/
theorem senate_minimum (y : Nat) :
    ((∃ p, Passes .present senateSize ⟨p, y⟩) ↔ 14 ≤ y ∧ y ≤ 81) ∧
    ((∃ p, Passes .threeFifthsPresent senateSize ⟨p, y⟩) ↔ 17 ≤ y ∧ y ≤ 81) ∧
    ((∃ p, Passes .all senateSize ⟨p, y⟩) ↔ 41 ≤ y ∧ y ≤ 81) := by
  simp only [Passes, Majority.Met, senateSize]
  refine ⟨⟨?_, fun h => ⟨max 27 y, ?_⟩⟩, ⟨?_, fun h => ⟨max 27 y, ?_⟩⟩, ⟨?_, fun h => ⟨y, ?_⟩⟩⟩
  all_goals first | (rintro ⟨p, h⟩; omega) | omega

/-- A constitutional law needs fewer senators (17) than a declaration of war (41). -/
example : Passes .threeFifthsPresent 81 ⟨27, 17⟩ ∧ ¬ Passes .all 81 ⟨81, 40⟩ := by decide

/-- One more vote for, with the same attendance, never hurts. -/
theorem passes_mono (m : Majority) (n p y y' : Nat) (h : y ≤ y') (hp : y' ≤ p)
    (hy : Passes m n ⟨p, y⟩) : Passes m n ⟨p, y'⟩ := by
  cases m <;> simp only [Passes, Majority.Met] at * <;> omega

/-- **Quorum paradox.** 34 for and 32 against adopt nothing, because 66 are too few. If one more opponent
comes, the law passes. The opponents do better to stay away. -/
theorem opponent_makes_quorum :
    ¬ Passes .present chamberSize ⟨66, 34⟩ ∧ Passes .present chamberSize ⟨67, 34⟩ := by decide

/-- Opponents can defeat an ordinary law by leaving exactly if it has at most 66 supporters. -/
theorem boycott_works_iff (y : Nat) (h : y ≤ 200) (h0 : 0 < y) :
    ¬ Passes .present chamberSize ⟨y, y⟩ ↔ y ≤ 66 := by
  simp only [Passes, Majority.Met, chamberSize]; omega

/-! ## The legislative process -/

/-- Kinds of bills that go different ways: ordinary; the budget; laws both chambers must approve; constitutional
laws; government bills in shortened proceedings under a state of threat to the state or of war.

Zdroj: 1/1993 čl. 42 odst. 2
Text: „Tyto návrhy projednává na veřejné schůzi a usnáší se o nich jen Poslanecká sněmovna.“

Zdroj: 1/1993 čl. 40
Text: „K přijetí volebního zákona a zákona o zásadách jednání a styku obou komor mezi sebou, jakož i navenek a
zákona o jednacím řádu Senátu je třeba, aby byl schválen Poslaneckou sněmovnou a Senátem.“

Zdroj: 110/1998 čl. 8 odst. 1
Text: „Po dobu stavu ohrožení státu nebo válečného stavu může vláda požadovat, aby Parlament projednal vládní
návrh zákona ve zkráceném jednání.“ -/
inductive Kind | ordinary | budget | bothChambers | constitutional | shortened
deriving DecidableEq, Repr

/-- The Senate's consent cannot be replaced. Pomocná definice. -/
def Kind.needsBoth : Kind → Bool
  | .bothChambers | .constitutional => true
  | _ => false

/-- The president may return the law.

Zdroj: 1/1993 čl. 50 odst. 1
Text: „Prezident republiky má právo vrátit přijatý zákon s výjimkou zákona ústavního, s odůvodněním do patnácti
dnů ode dne, kdy mu byl postoupen.“

Zdroj: 110/1998 čl. 8 odst. 3
Text: „Po dobu stavu ohrožení státu nebo válečného stavu prezident republiky nemá právo vracet zákon přijatý ve
zkráceném jednání.“ -/
def Kind.vetoable : Kind → Bool
  | .constitutional | .shortened => false
  | _ => true

/-- The majority for a first approval in the Chamber of Deputies.

Zdroj: 1/1993 čl. 39 odst. 4
Text: „K přijetí ústavního zákona a souhlasu k ratifikaci mezinárodní smlouvy uvedené v čl. 10a odst. 1 je třeba
souhlasu třípětinové většiny všech poslanců“ -/
def Kind.chamberMajority : Kind → Majority
  | .constitutional => .threeFifthsAll
  | _ => .present

/-- The majority for the Senate to approve a text, as it stands or with its own amendments.

Zdroj: 1/1993 čl. 39 odst. 4
Text: „a třípětinové většiny přítomných senátorů“ -/
def Kind.senateMajority : Kind → Majority
  | .constitutional => .threeFifthsPresent
  | _ => .present

/-- Where a bill stands. `returned`: the Senate sent it back with amendments; `ownVersion`: the Chamber refused
the Senate's version and votes on its own once more. Pomocná definice. -/
inductive Stage | chamber | senate | rejected | returned | ownVersion | president | vetoed | promulgated | failed
deriving DecidableEq, Repr

/-- Zdroj: 1/1993 čl. 46 odst. 2
Text: „Senát svým usnesením návrh zákona schválí nebo zamítne nebo vrátí Poslanecké sněmovně s pozměňovacími
návrhy anebo vyjádří vůli nezabývat se jím.“

Zdroj: 1/1993 čl. 46 odst. 3
Text: „Jestliže se Senát nevyjádří ve lhůtě podle odstavce 1, platí, že je návrh zákona přijat.“ -/
inductive Event
  | chamberVote (v : Vote)
  | senateApproves (v : Vote)
  | senateRejects (v : Vote)
  | senateReturns (v : Vote)
  | senateDeclines (v : Vote)
  | senateSilent
  | sign
  | veto
deriving DecidableEq, Repr

/-- One step; `none`: the event is not possible here (or the Senate's motion did not pass).

Zdroj: 1/1993 čl. 47 odst. 1
Text: „Jestliže Senát návrh zákona zamítne, hlasuje o něm Poslanecká sněmovna znovu. Návrh zákona je přijat,
jestliže je schválen nadpoloviční většinou všech poslanců.“

Zdroj: 1/1993 čl. 47 odst. 2
Text: „Jestliže Senát návrh zákona vrátí Poslanecké sněmovně s pozměňovacími návrhy, hlasuje o něm Poslanecká
sněmovna ve znění schváleném Senátem. Jejím usnesením je návrh zákona přijat.“

Zdroj: 1/1993 čl. 47 odst. 3
Text: „Jestliže Poslanecká sněmovna neschválí návrh zákona ve znění schváleném Senátem, hlasuje znovu o návrhu
zákona ve znění, ve kterém byl postoupen Senátu. Návrh zákona je přijat, jestliže je schválen nadpoloviční
většinou všech poslanců.“

Zdroj: 1/1993 čl. 48
Text: „Jestliže Senát vyjádří vůli nezabývat se návrhem zákona, je tímto usnesením návrh zákona přijat.“

Zdroj: 1/1993 čl. 50 odst. 2
Text: „Jestliže Poslanecká sněmovna setrvá na vráceném zákonu nadpoloviční většinou všech poslanců, zákon se
vyhlásí. Jinak platí, že zákon nebyl přijat.“

Zdroj: 90/1995 § 97 odst. 7
Text: „Neschválí-li Sněmovna návrh ústavního zákona nebo jiného zákona vyžadujícího souhlas obou komor ve znění
schváleném Senátem, hlasuje Sněmovna o pozměňovacích návrzích. Poté se Sněmovna usnese, zda s návrhem zákona
vyslovuje souhlas. Vysloví-li Sněmovna s návrhem zákona souhlas, zašle se návrh zákona Senátu“ -/
def step (k : Kind) : Stage → Event → Option Stage
  | .chamber, .chamberVote v =>
    if Passes k.chamberMajority chamberSize v then some (if k = .budget then .president else .senate)
    else some .failed
  | .senate, .senateApproves v => if Passes k.senateMajority senateSize v then some .president else none
  | .senate, .senateRejects v =>
    if Passes .present senateSize v then some (if k.needsBoth then .failed else .rejected) else none
  | .senate, .senateReturns v => if Passes k.senateMajority senateSize v then some .returned else none
  | .senate, .senateDeclines v =>
    if Passes .present senateSize v ∧ k.needsBoth = false then some .president else none
  | .senate, .senateSilent => if k.needsBoth then none else some .president
  | .rejected, .chamberVote v => if Passes .all chamberSize v then some .president else some .failed
  | .returned, .chamberVote v =>
    if Passes k.chamberMajority chamberSize v then some .president
    else some (if k.needsBoth then .chamber else .ownVersion)
  | .ownVersion, .chamberVote v => if Passes .all chamberSize v then some .president else some .failed
  | .president, .sign => some .promulgated
  | .president, .veto => if k.vetoable then some .vetoed else none
  | .vetoed, .chamberVote v => if Passes .all chamberSize v then some .promulgated else some .failed
  | _, _ => none

/-- A sequence of events. Pomocná definice. -/
def run (k : Kind) : Stage → List Event → Option Stage
  | s, [] => some s
  | s, e :: es => (step k s e).bind fun s' => run k s' es

/-- How many steps can still follow, for bills that do not need both chambers. Pomocná definice. -/
def Stage.rank : Stage → Nat
  | .chamber => 6 | .senate => 5 | .returned => 4 | .ownVersion => 3 | .rejected => 3
  | .president => 2 | .vetoed => 1 | .promulgated => 0 | .failed => 0

theorem step_rank {k : Kind} (hk : k.needsBoth = false) {s s' : Stage} {e : Event}
    (h : step k s e = some s') : s'.rank < s.rank := by
  cases s <;> cases e <;> simp only [step] at h <;>
    (try split at h) <;> (try split at h) <;> simp_all <;> subst h <;> simp [Stage.rank]

/-- An ordinary bill is decided after at most six steps, whatever anyone does. The same holds for the budget
and for shortened proceedings. -/
theorem ordinary_process_ends {k : Kind} (hk : k.needsBoth = false) (es : List Event) :
    ∀ {s s' : Stage}, run k s es = some s' → es.length + s'.rank ≤ s.rank := by
  induction es with
  | nil => intro s s' h; simp [run] at h; subst h; simp
  | cons e es ih =>
    intro s s' h
    simp only [run, Option.bind_eq_some_iff] at h
    obtain ⟨t, h1, h2⟩ := h
    have := step_rank hk h1
    have := ih h2
    simp only [List.length_cons]; omega

/-- The longest way takes exactly six: returned by the Senate, own version, veto, override. -/
example : run .ordinary .chamber
    [.chamberVote ⟨200, 101⟩, .senateReturns ⟨81, 41⟩, .chamberVote ⟨200, 100⟩, .chamberVote ⟨200, 101⟩, .veto,
      .chamberVote ⟨200, 101⟩] = some .promulgated := by decide

theorem run_append (k : Kind) (as bs : List Event) :
    ∀ s, run k s (as ++ bs) = (run k s as).bind fun s' => run k s' bs := by
  induction as with
  | nil => intro s; rfl
  | cons a as ih =>
    intro s
    simp only [List.cons_append, run]
    cases step k s a <;> simp [ih]

/-- One round between the chambers: the Chamber approves, the Senate returns with amendments, the Chamber
refuses them. Pomocná definice. -/
def round : List Event := [.chamberVote ⟨200, 120⟩, .senateReturns ⟨81, 49⟩, .chamberVote ⟨200, 0⟩]

/-- **No end.** A constitutional or electoral bill can go between the chambers any number of times. Neither the
Constitution nor § 97(7) of the Rules of Procedure limits the rounds; only the end of the term does. -/
theorem both_chambers_can_loop {k : Kind} (hk : k.needsBoth = true) (n : Nat) :
    run k .chamber (List.replicate n round).flatten = some .chamber := by
  induction n with
  | zero => rfl
  | succ n ih =>
    rw [List.replicate_succ, List.flatten_cons, run_append]
    have : run k .chamber round = some .chamber := by
      cases k <;> simp [Kind.needsBoth] at hk <;> decide
    rw [this]; exact ih

/-- Every undecided bill has a next step: no stage of the process is a dead end. -/
theorem process_no_deadlock (k : Kind) (s : Stage) (h1 : s ≠ .promulgated) (h2 : s ≠ .failed) :
    ∃ e s', step k s e = some s' := by
  cases s
  case promulgated => exact absurd rfl h1
  case failed => exact absurd rfl h2
  case senate =>
    exact ⟨.senateReturns ⟨81, 81⟩, .returned, by cases k <;> decide⟩
  case president => exact ⟨.sign, _, rfl⟩
  all_goals
    have h : ∀ m : Majority, ¬ Passes m chamberSize ⟨200, 0⟩ := by intro m; cases m <;> decide
    exact ⟨.chamberVote ⟨200, 0⟩, _, by simp only [step, h, ite_false]; rfl⟩

/-- To overcome the Senate's rejection, to insist on the Chamber's version, or to overcome a veto, 101 deputies are
needed and enough, for every kind of bill. -/
theorem override_needs_101 (k : Kind) (v : Vote) (hv : v.yes ≤ v.present) (hp : v.present ≤ 200) :
    (step k .rejected (.chamberVote v) = some .president ↔ 101 ≤ v.yes) ∧
    (step k .ownVersion (.chamberVote v) = some .president ↔ 101 ≤ v.yes) ∧
    (step k .vetoed (.chamberVote v) = some .promulgated ↔ 101 ≤ v.yes) := by
  have key : Passes .all chamberSize v ↔ 101 ≤ v.yes := by
    simp only [Passes, Majority.Met, chamberSize]; omega
  simp only [step, key]
  refine ⟨?_, ?_, ?_⟩ <;> split <;> simp_all

/-- **Asymmetry.** Once the Senate has returned a bill, 34 deputies can adopt the Senate's version, while the
Chamber's own version needs 101. -/
theorem senate_version_is_cheaper :
    step .ordinary .returned (.chamberVote ⟨67, 34⟩) = some .president ∧
    step .ordinary .ownVersion (.chamberVote ⟨200, 100⟩) = some .failed := by decide

/-- 120 deputies agreed. Pomocná definice. -/
def Deputies120 (es : List Event) : Prop := ∃ v, Event.chamberVote v ∈ es ∧ 120 ≤ v.yes

/-- 17 senators agreed to a text. Pomocná definice. -/
def Senators17 (es : List Event) : Prop :=
  ∃ v, (Event.senateApproves v ∈ es ∨ Event.senateReturns v ∈ es) ∧ 17 ≤ v.yes

theorem constitutional_run (es : List Event) : ∀ s, run .constitutional s es = some .promulgated →
    (s = .chamber → Deputies120 es ∧ Senators17 es) ∧ (s = .senate → Senators17 es) := by
  induction es with
  | nil => intro s h; simp [run] at h; subst h; simp
  | cons e es ih =>
    intro s h
    simp only [run, Option.bind_eq_some_iff] at h
    obtain ⟨t, h1, h2⟩ := h
    have ih' := ih t h2
    have mS : Senators17 es → Senators17 (e :: es) := by
      rintro ⟨v, hv, hy⟩
      exact ⟨v, hv.imp (List.mem_cons_of_mem _) (List.mem_cons_of_mem _), hy⟩
    refine ⟨fun hs => ?_, fun hs => ?_⟩ <;> subst hs <;> cases e <;>
      simp [step, Kind.needsBoth, Kind.chamberMajority, Kind.senateMajority] at h1
    case refine_1.chamberVote v =>
      by_cases hp : Passes .threeFifthsAll chamberSize v
      · simp [hp] at h1; subst h1
        refine ⟨⟨v, List.mem_cons_self, ?_⟩, mS (ih'.2 rfl)⟩
        simp only [Passes, Majority.Met, chamberSize] at hp; omega
      · simp [hp] at h1; subst h1
        cases es with
        | nil => simp [run] at h2
        | cons a as => simp [run, step] at h2
    case refine_2.senateApproves v =>
      refine ⟨v, .inl List.mem_cons_self, ?_⟩
      by_cases hp : Passes .threeFifthsPresent senateSize v
      · simp only [Passes, Majority.Met, senateSize] at hp; omega
      · simp [hp] at h1
    case refine_2.senateReturns v =>
      refine ⟨v, .inr List.mem_cons_self, ?_⟩
      by_cases hp : Passes .threeFifthsPresent senateSize v
      · simp only [Passes, Majority.Met, senateSize] at hp; omega
      · simp [hp] at h1
    case refine_2.senateRejects v =>
      obtain ⟨_, h1⟩ := h1; subst h1
      cases es with
      | nil => simp [run] at h2
      | cons a as => simp [run, step] at h2

/-- No constitutional law comes about without 120 deputies and 17 senators, by whatever way. -/
theorem constitutional_law_needs (es : List Event) (h : run .constitutional .chamber es = some .promulgated) :
    Deputies120 es ∧ Senators17 es := (constitutional_run es .chamber h).1 rfl

/-- And so many are enough. -/
example : run .constitutional .chamber [.chamberVote ⟨120, 120⟩, .senateApproves ⟨27, 17⟩, .sign] =
    some .promulgated := by decide

/-- A constitutional law can be neither vetoed nor adopted by silence of the Senate. -/
theorem constitutional_no_veto_no_silence :
    step .constitutional .president .veto = none ∧ step .constitutional .senate .senateSilent = none ∧
    step .ordinary .senate .senateSilent = some .president := by decide

/-! ## Forming a government -/

/-- `vacant n`: no government with confidence, `n` new governments have failed since the last election or since a
government last had confidence; `seeking n`: a newly appointed one stands before its vote.

Zdroj: 1/1993 čl. 68 odst. 3
Text: „Vláda předstoupí do třiceti dnů po svém jmenování před Poslaneckou sněmovnu a požádá ji o vyslovení důvěry.“ -/
inductive Phase
  | vacant (failed : Nat)
  | seeking (failed : Nat)
  | governing
  | dissolved
deriving DecidableEq, Repr

/-- What can happen to a government or the Chamber. Pomocná definice. -/
inductive Move
  | appoint
  | confidenceVote (v : Vote)
  | noConfidenceVote (v : Vote)
  | resign
  | presidentDissolves
  | chamberAsksDissolution (v : Vote)
  | election
deriving DecidableEq, Repr

/-- Who picks the prime minister after `n` failures.

Zdroj: 1/1993 čl. 68 odst. 4
Text: „Pokud nově jmenovaná vláda nezíská v Poslanecké sněmovně důvěru, postupuje se podle odstavců 2 a 3.
Jestliže ani takto jmenovaná vláda nezíská důvěru Poslanecké sněmovny, jmenuje prezident republiky předsedu
vlády na návrh předsedy Poslanecké sněmovny.“ -/
def speakerNominates (failed : Nat) : Bool := 2 ≤ failed

/-- One move. `ban`: the last three months of the Chamber's term.

Zdroj: 1/1993 čl. 35 odst. 1 písm. a)
Text: „Poslanecká sněmovna nevyslovila důvěru nově jmenované vládě, jejíž předseda byl prezidentem republiky
jmenován na návrh předsedy Poslanecké sněmovny“

Zdroj: 1/1993 čl. 35 odst. 2
Text: „Prezident republiky Poslaneckou sněmovnu rozpustí, navrhne-li mu to Poslanecká sněmovna usnesením, s nímž
vyslovila souhlas třípětinová většina všech poslanců.“

Zdroj: 1/1993 čl. 35 odst. 3
Text: „Poslaneckou sněmovnu nelze rozpustit tři měsíce před skončením jejího volebního období.“

Zdroj: 1/1993 čl. 72 odst. 2
Text: „K přijetí návrhu je třeba souhlasu nadpoloviční většiny všech poslanců.“

Zdroj: 1/1993 čl. 73 odst. 2
Text: „Vláda podá demisi, jestliže Poslanecká sněmovna zamítla její žádost o vyslovení důvěry nebo jestliže jí
vyslovila nedůvěru. Vláda podá demisi vždy po ustavující schůzi nově zvolené Poslanecké sněmovny.“ -/
def move (ban : Bool) : Phase → Move → Option Phase
  | .vacant n, .appoint => some (.seeking n)
  | .seeking n, .confidenceVote v =>
    if Passes .present chamberSize v then some .governing else some (.vacant (n + 1))
  | .vacant n, .presidentDissolves =>
    if 3 ≤ n ∧ ban = false then some .dissolved else none
  | .governing, .confidenceVote v =>
    if Passes .present chamberSize v then some .governing else some (.vacant 0)
  | .governing, .noConfidenceVote v =>
    if Passes .all chamberSize v then some (.vacant 0) else some .governing
  | .governing, .resign => some (.vacant 0)
  | .dissolved, .election => some (.vacant 0)
  | .dissolved, _ => none
  | _, .chamberAsksDissolution v =>
    if Passes .threeFifthsAll chamberSize v ∧ ban = false then some .dissolved else none
  | _, _ => none

/-- A sequence of moves. Pomocná definice. -/
def play (ban : Bool) : Phase → List Move → Option Phase
  | p, [] => some p
  | p, m :: ms => (move ban p m).bind fun p' => play ban p' ms

/-- **Loop.** Governments can be appointed and refused any number of times. The Constitution counts only to three;
after that it allows a dissolution but does not require it, and says nothing about a fourth attempt. -/
theorem formation_can_loop (ban : Bool) (k : Nat) : ∀ n,
    play ban (.vacant n) (List.replicate k [Move.appoint, .confidenceVote ⟨200, 100⟩]).flatten =
      some (.vacant (n + k)) := by
  induction k with
  | zero => intro n; rfl
  | succ k ih =>
    intro n
    have hp : ¬ Passes .present chamberSize ⟨200, 100⟩ := by decide
    simp only [List.replicate_succ, List.flatten_cons, List.cons_append, List.nil_append, play, move,
      Option.bind_some, hp, ite_false]
    rw [ih]; congr 2; omega

/-- **No deadlock.** In every phase something can happen, even in the last three months of the term. -/
theorem formation_no_deadlock (ban : Bool) (p : Phase) : ∃ m p', move ban p m = some p' := by
  cases p
  case vacant n => exact ⟨.appoint, _, rfl⟩
  case seeking n => exact ⟨.confidenceVote ⟨200, 0⟩, .vacant (n + 1), by simp [move, Passes, Majority.Met]⟩
  case governing => exact ⟨.resign, _, rfl⟩
  case dissolved => exact ⟨.election, _, rfl⟩

/-- What ends the loop: a vote of confidence, the president after three failures, or 120 deputies. Nothing else in
this model; the grounds of Art. 35(1)(b) to (d) are in `Facts.mayDissolve`. -/
theorem formation_exits {ban : Bool} {n : Nat} {m : Move} {p' : Phase} :
    (move ban (.vacant n) m = some p' → p' = .seeking n ∨
      (p' = .dissolved ∧ ban = false ∧
        ((m = .presidentDissolves ∧ 3 ≤ n) ∨ ∃ v, m = .chamberAsksDissolution v ∧ 120 ≤ v.yes))) ∧
    (move ban (.seeking n) m = some p' → p' = .vacant (n + 1) ∨
      (p' = .governing ∧ ∃ v, m = .confidenceVote v ∧ 34 ≤ v.yes) ∨
      (p' = .dissolved ∧ ban = false ∧ ∃ v, m = .chamberAsksDissolution v ∧ 120 ≤ v.yes)) := by
  constructor <;> intro h <;> cases m <;> simp only [move] at h
  all_goals try contradiction
  case left.appoint => simp at h; exact .inl h.symm
  case left.presidentDissolves =>
    split at h <;> simp at h
    rename_i hc; subst h; exact .inr ⟨rfl, hc.2, .inl ⟨rfl, hc.1⟩⟩
  case left.chamberAsksDissolution v =>
    split at h <;> simp at h
    rename_i hc; subst h
    refine .inr ⟨rfl, hc.2, .inr ⟨v, rfl, ?_⟩⟩
    have := hc.1; simp only [Passes, Majority.Met, chamberSize] at this; omega
  case right.confidenceVote v =>
    split at h <;> simp at h <;> subst h
    · rename_i hc; refine .inr (.inl ⟨rfl, v, rfl, ?_⟩)
      simp only [Passes, Majority.Met, chamberSize] at hc; omega
    · exact .inl rfl
  case right.chamberAsksDissolution v =>
    split at h <;> simp at h
    rename_i hc; subst h
    refine .inr (.inr ⟨rfl, hc.2, v, rfl, ?_⟩)
    have := hc.1; simp only [Passes, Majority.Met, chamberSize] at this; omega

/-- In the last three months without a government only an appointment is possible, and no sequence of moves leads to
a dissolution. The loop then ends with confidence or with the term. -/
theorem ban_no_dissolution (ms : List Move) : ∀ p, p ≠ .dissolved → play true p ms ≠ some .dissolved := by
  induction ms with
  | nil => intro p hp h; simp [play] at h; exact hp h
  | cons m ms ih =>
    intro p hp h
    simp only [play, Option.bind_eq_some_iff] at h
    obtain ⟨q, h1, h2⟩ := h
    refine ih q (fun hq => ?_) h2
    subst hq
    cases p <;> cases m <;> simp [move] at h1 hp <;> (try split at h1) <;> simp at h1

/-- Pomocná definice: a measure of progress towards a dissolution by the president. -/
def Phase.progress : Phase → Nat
  | .vacant n => 2 * n
  | .seeking n => 2 * n + 1
  | _ => 0

theorem move_progress {ban : Bool} {p p' : Phase} {m : Move} (h : move ban p m = some p') :
    p'.progress ≤ p.progress + 1 := by
  cases p <;> cases m <;> simp only [move] at h <;> (try split at h) <;> simp at h <;> subst h <;>
    simp only [Phase.progress] <;> omega

theorem play_progress {ban : Bool} (ms : List Move) : ∀ {p p' : Phase}, play ban p ms = some p' →
    p'.progress ≤ p.progress + ms.length := by
  induction ms with
  | nil => intro p p' h; simp [play] at h; subst h; simp
  | cons m ms ih =>
    intro p p' h
    simp only [play, Option.bind_eq_some_iff] at h
    obtain ⟨q, h1, h2⟩ := h
    have := move_progress h1
    have := ih h2
    simp only [List.length_cons]; omega

/-- After an election the president can dissolve the Chamber on this ground only after three appointments and three
failed votes, never sooner. -/
theorem president_waits_for_three (ban : Bool) (ms : List Move) (p : Phase)
    (h : play ban (.vacant 0) ms = some p) (h' : move ban p .presidentDissolves = some .dissolved) :
    6 ≤ ms.length := by
  have := play_progress ms h
  cases p <;> simp [move] at h'
  simp only [Phase.progress] at this; omega

example : play false (.vacant 0) [.appoint, .confidenceVote ⟨200, 100⟩, .appoint, .confidenceVote ⟨200, 100⟩, .appoint,
    .confidenceVote ⟨200, 100⟩, .presidentDissolves, .election] = some (.vacant 0) := by decide

/-- The day of the third refusal, if the president takes `w1`, `w2`, `w3` days to appoint and the votes come
`v1`, `v2`, `v3` days after.

Zdroj: 90/1995 § 82 odst. 1
Text: „žádost vlády o vyslovení důvěry tak, aby mohla být projednána nejpozději do 30 dnů od jmenování vlády“ -/
def thirdRefusal (w1 v1 w2 v2 w3 v3 : Nat) : Nat := w1 + v1 + w2 + v2 + w3 + v3

/-- The votes take ninety days at most; the waiting for an appointment has no limit, so neither has the whole. -/
theorem third_refusal_bounds :
    (∀ w1 v1 w2 v2 w3 v3, v1 ≤ 30 → v2 ≤ 30 → v3 ≤ 30 →
      thirdRefusal w1 v1 w2 v2 w3 v3 ≤ w1 + w2 + w3 + 90) ∧
    ∀ d, ∃ w, d ≤ thirdRefusal w 30 0 30 0 30 := by
  refine ⟨fun _ _ _ _ _ _ _ _ _ => ?_, fun d => ⟨d, ?_⟩⟩ <;> simp only [thirdRefusal] <;> omega

/-- 34 deputies can put a government in office (67 present), but once it is there 101 are needed to remove it. A
government that asks again can lose with 100 supporters if all 200 are present. -/
theorem confidence_asymmetry :
    move false (.seeking 0) (.confidenceVote ⟨67, 34⟩) = some .governing ∧
    move false .governing (.noConfidenceVote ⟨200, 100⟩) = some .governing ∧
    move false .governing (.confidenceVote ⟨200, 100⟩) = some (.vacant 0) := by decide

/-- With 101 to 119 votes the opposition can overthrow the government but cannot bring about an election. -/
theorem overthrow_without_election (y : Nat) (h : y ≤ 200) :
    (move false .governing (.noConfidenceVote ⟨200, y⟩) = some (.vacant 0) ∧
      move false .governing (.chamberAsksDissolution ⟨200, y⟩) = none) ↔ 101 ≤ y ∧ y ≤ 119 := by
  have h1 : Passes .all chamberSize ⟨200, y⟩ ↔ 101 ≤ y := by
    simp only [Passes, Majority.Met, chamberSize]; omega
  have h2 : Passes .threeFifthsAll chamberSize ⟨200, y⟩ ↔ 120 ≤ y := by
    simp only [Passes, Majority.Met, chamberSize]; omega
  simp only [move, h1, h2]
  by_cases a : 101 ≤ y <;> by_cases b : 120 ≤ y <;> simp [a, b] <;> omega

/-! ## Dissolution, Art. 35 -/

/-- The facts Art. 35 asks about.

Zdroj: 1/1993 čl. 34 odst. 2
Text: „Celková doba, po kterou může být zasedání přerušeno, nesmí překročit sto dvacet dnů v roce.“ -/
structure Facts where
  /-- a government whose head the Speaker proposed was refused -/
  speakersGovernmentRefused : Bool
  /-- three months passed without a decision on a bill tied to the question of confidence -/
  confidenceBillIgnored : Bool
  interruptedDays : Nat
  /-- unable to act for more than three months, although not interrupted and repeatedly convened -/
  paralysed : Bool
  /-- deputies voting for a proposal to dissolve -/
  votesToDissolve : Nat
  /-- within the last three months of the term -/
  lastThreeMonths : Bool

/-- The president may dissolve.

Zdroj: 1/1993 čl. 35 odst. 1 písm. b)
Text: „Poslanecká sněmovna se neusnese do tří měsíců o vládním návrhu zákona, s jehož projednáním spojila vláda
otázku důvěry“

Zdroj: 1/1993 čl. 35 odst. 1 písm. c)
Text: „zasedání Poslanecké sněmovny bylo přerušeno po dobu delší, než je přípustné“

Zdroj: 1/1993 čl. 35 odst. 1 písm. d)
Text: „Poslanecká sněmovna nebyla po dobu delší tří měsíců způsobilá se usnášet, ačkoliv nebylo její zasedání
přerušeno a ačkoliv byla v té době opakovaně svolána ke schůzi.“

Zdroj: 1/1993 čl. 35 odst. 3
Text: „Poslaneckou sněmovnu nelze rozpustit tři měsíce před skončením jejího volebního období.“ -/
def Facts.mayDissolve (f : Facts) : Bool :=
  !f.lastThreeMonths && (f.speakersGovernmentRefused || f.confidenceBillIgnored ||
    decide (120 < f.interruptedDays) || f.paralysed || decide (120 ≤ f.votesToDissolve))

/-- The president must dissolve.

Zdroj: 1/1993 čl. 35 odst. 2
Text: „Prezident republiky Poslaneckou sněmovnu rozpustí“ -/
def Facts.mustDissolve (f : Facts) : Bool := !f.lastThreeMonths && decide (120 ≤ f.votesToDissolve)

/-- In the last three months not even all 200 deputies can bring about a dissolution. Otherwise the only thing
that binds the president is a proposal of 120. -/
theorem dissolution_ban (f : Facts) :
    (f.lastThreeMonths = true → f.mayDissolve = false ∧ f.mustDissolve = false) ∧
    (f.mustDissolve = true ↔ f.lastThreeMonths = false ∧ 120 ≤ f.votesToDissolve) ∧
    (f.mustDissolve = true → f.mayDissolve = true) := by
  rcases f with ⟨a, b, i, c, v, l⟩
  cases l <;> simp [Facts.mayDissolve, Facts.mustDissolve]
  intro h; simp [h]

/-- Days without a sitting Chamber: the election on day `e` after the end of the old one, the first session on day `s`.

Zdroj: 1/1993 čl. 17 odst. 2
Text: „Byla-li Poslanecká sněmovna rozpuštěna, konají se volby do šedesáti dnů po jejím rozpuštění.“

Zdroj: 1/1993 čl. 34 odst. 1
Text: „Zasedání Poslanecké sněmovny svolává prezident republiky tak, aby bylo zahájeno nejpozději třicátý den po
dni voleb; neučiní-li tak, sejde se Poslanecká sněmovna třicátý den po dni voleb.“ -/
def AfterDissolution (e s : Nat) : Prop := e ≤ 60 ∧ e ≤ s ∧ s ≤ e + 30

/-- The same for an ordinary election, held on one of the last thirty days of the term; `before` counts the days from
the election to the end of the term, `s` the days from the election to the first session.

Zdroj: 1/1993 čl. 17 odst. 1
Text: „Volby do Poslanecké sněmovny se konají ve lhůtě počínající třicátým dnem před uplynutím volebního období
a končící dnem jeho uplynutí.“ -/
def AfterTerm (before s : Nat) : Prop := before ≤ 30 ∧ s ≤ 30

/-- After a dissolution the country is without a Chamber for at most 90 days, after an ordinary end of term for at
most 30. Both can happen. -/
theorem days_without_chamber :
    (∀ e s, AfterDissolution e s → s ≤ 90) ∧ AfterDissolution 60 90 ∧
    (∀ b s, AfterTerm b s → s - b ≤ 30) ∧ AfterTerm 0 30 := by
  simp only [AfterDissolution, AfterTerm]
  exact ⟨fun _ _ _ => by omega, by omega, fun _ _ _ => by omega, by omega⟩

/-- Is there a sitting Chamber, and if not, why? Pomocná definice. -/
inductive ChamberState | sitting | dissolved | termEnded
deriving DecidableEq, Repr

/-- Who may consent to a longer state of emergency and adopt urgent measures of statutory force.

Zdroj: 110/1998 čl. 6 odst. 2
Text: „Nouzový stav se může vyhlásit nejdéle na dobu 30 dnů. Uvedená doba se může prodloužit jen po předchozím
souhlasu Poslanecké sněmovny.“

Zdroj: 110/1998 čl. 11
Text: „V době, kdy je Poslanecká sněmovna rozpuštěna, přísluší Senátu“

Zdroj: 1/1993 čl. 33 odst. 1
Text: „Dojde-li k rozpuštění Poslanecké sněmovny, přísluší Senátu přijímat zákonná opatření ve věcech, které
nesnesou odkladu a vyžadovaly by jinak přijetí zákona.“ -/
def emergencyBody : ChamberState → Option String
  | .sitting => some "Poslanecká sněmovna"
  | .dissolved => some "Senát"
  | .termEnded => none

/-- **Gap.** The Senate stands in only for a dissolved Chamber. If the term simply ends before the new Chamber
meets (up to 30 days), the text names nobody. -/
theorem emergency_gap (c : ChamberState) : emergencyBody c = none ↔ c = .termEnded := by
  cases c <;> simp [emergencyBody]

/-! ## Presidential elections, Art. 56 -/

/-- The office falls vacant on day 0; the Speaker of the Senate calls the election on day `a`, it begins on day `e`.

Zdroj: 1/1993 čl. 56 odst. 7
Text: „Uvolní-li se úřad prezidenta republiky, koná se volba prezidenta republiky do devadesáti dnů.“

Zdroj: 1/1993 čl. 56 odst. 8
Text: „Uvolní-li se úřad prezidenta republiky, vyhlásí předseda Senátu volbu prezidenta republiky nejpozději do
deseti dnů poté a zároveň nejpozději osmdesát dnů před jejím konáním.“ -/
def VacancyPlan (a e : Nat) : Prop := a ≤ 10 ∧ a + 80 ≤ e ∧ e ≤ 90

/-- The three deadlines fit together with no day to spare: whoever uses all ten days has one possible day left. -/
theorem vacancy_window (a : Nat) :
    ((∃ e, VacancyPlan a e) ↔ a ≤ 10) ∧ ∀ e, VacancyPlan 10 e ↔ e = 90 := by
  simp only [VacancyPlan]
  refine ⟨⟨fun ⟨e, h⟩ => h.1, fun h => ⟨90, by omega⟩⟩, fun e => by omega⟩

/-- Elections begin on a Friday (weekday 4, Monday is 0); `w` is the weekday of day 0.

Zdroj: 88/2024 § 2 odst. 2
Text: „Na území České republiky se volby konají ve 2 dnech, kterými jsou pátek a sobota.“ -/
def Friday (w e : Nat) : Prop := (w + e) % 7 = 4

/-- **Hidden deadline.** Because elections begin on a Friday, the ten days are ten only if the office fell vacant on a
Saturday; for some weekdays only four days are left. Four days always suffice, five do not. -/
theorem vacancy_friday :
    (∀ w a, w < 7 → a ≤ 4 → ∃ e, VacancyPlan a e ∧ Friday w e) ∧
    (¬ ∀ w, w < 7 → ∃ e, VacancyPlan 5 e ∧ Friday w e) ∧
    ∀ w, w < 7 → ((∃ e, VacancyPlan 10 e ∧ Friday w e) ↔ w = 5) := by
  simp only [VacancyPlan, Friday]
  refine ⟨fun w a hw ha => ?_, fun h => ?_, fun w hw => ?_⟩
  · refine ⟨84 + (4 + 7 - w) % 7, ?_⟩
    have : w = 0 ∨ w = 1 ∨ w = 2 ∨ w = 3 ∨ w = 4 ∨ w = 5 ∨ w = 6 := by omega
    rcases this with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> omega
  · obtain ⟨e, h1, h2⟩ := h 4 (by omega); omega
  · constructor
    · rintro ⟨e, h1, h2⟩; omega
    · rintro rfl; exact ⟨90, by omega, by omega⟩

/-- An ordinary election: the first round begins `d` days before the president's term ends.

Zdroj: 1/1993 čl. 56 odst. 7
Text: „Volba prezidenta republiky se koná v posledních šedesáti dnech volebního období úřadujícího prezidenta
republiky, nejpozději však třicet dnů před uplynutím volebního období úřadujícího prezidenta republiky.“ -/
def OrdinaryRound (d : Nat) : Prop := 30 ≤ d ∧ d ≤ 60

/-- The act on presidential elections wants even the second round thirty days before the end.

Zdroj: 275/2012 § 3 odst. 1
Text: „aby se případné druhé kolo volby prezidenta konalo nejpozději 30 dnů před uplynutím volebního období
úřadujícího prezidenta republiky“

Zdroj: 1/1993 čl. 56 odst. 2
Text: „Není-li takový kandidát, koná se za čtrnáct dnů po začátku prvního kola volby druhé kolo volby“ -/
def StatutoryRound (d : Nat) : Prop := d ≤ 60 ∧ 30 ≤ d - 14

/-- The act narrows the 31 days of the Constitution to 17 (44 to 60 days before the end); there are always at least
two Fridays among them. By the Constitution alone the second round could be as late as 16 days before the end. -/
theorem ordinary_window (d : Nat) :
    (StatutoryRound d ↔ 44 ≤ d ∧ d ≤ 60) ∧ (StatutoryRound d → OrdinaryRound d) ∧
    (OrdinaryRound d → 16 ≤ d - 14) ∧
    ∀ w, w < 7 → ∃ d', StatutoryRound d' ∧ StatutoryRound (d' + 7) ∧ (w + d') % 7 = 0 := by
  simp only [StatutoryRound, OrdinaryRound]
  refine ⟨by omega, by omega, by omega, fun w hw => ?_⟩
  refine ⟨44 + (12 - w) % 7, ?_⟩
  have : w = 0 ∨ w = 1 ∨ w = 2 ∨ w = 3 ∨ w = 4 ∨ w = 5 ∨ w = 6 := by omega
  rcases this with rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> omega

/-- The largest number in a list of votes. Pomocná definice. -/
def top (l : List Nat) : Nat := l.foldr max 0

/-- Votes of the candidates who go to the second round, given the votes of all in the first.

Zdroj: 1/1993 čl. 56 odst. 2
Text: „Při rovnosti hlasů postupují do druhého kola volby všichni kandidáti, kteří v prvním kole volby získali
nejvyšší počet platných hlasů oprávněných voličů, a nejsou-li takoví kandidáti alespoň dva, postupují i
kandidáti, kteří obdrželi druhý nejvyšší počet platných hlasů oprávněných voličů.“ -/
def secondRound (l : List Nat) : List Nat :=
  let first := l.filter fun v => decide (v = top l)
  let rest := l.filter fun v => !decide (v = top l)
  if 2 ≤ first.length then first else first ++ rest.filter fun v => decide (v = top rest)

theorem top_mem : ∀ {l : List Nat}, l ≠ [] → top l ∈ l := by
  intro l
  induction l with
  | nil => simp
  | cons a l ih =>
    intro _
    by_cases h : l = []
    · subst h; simp [top]
    · have ih := ih h
      have e : top (a :: l) = max a (top l) := rfl
      rw [e]
      by_cases ha : top l ≤ a
      · rw [Nat.max_eq_left ha]; exact List.mem_cons_self
      · rw [Nat.max_eq_right (by omega)]; exact List.mem_cons_of_mem _ ih

theorem top_filter_length {l : List Nat} (h : l ≠ []) : 1 ≤ (l.filter fun v => decide (v = top l)).length := by
  apply List.length_pos_of_mem (a := top l)
  simp [top_mem h]

theorem length_split (p : Nat → Bool) (l : List Nat) :
    l.length = (l.filter p).length + (l.filter fun v => !p v).length := by
  induction l with
  | nil => rfl
  | cons a l ih => cases h : p a <;> simp [h, ih] <;> omega

/-- With at least two candidates at least two always go on, whatever the ties. -/
theorem secondRound_two (l : List Nat) (h : 2 ≤ l.length) : 2 ≤ (secondRound l).length := by
  simp only [secondRound]
  split
  · assumption
  · rename_i hn
    have hl : l ≠ [] := by intro e; subst e; simp at h
    have h1 := top_filter_length hl
    have h2 := length_split (fun v => decide (v = top l)) l
    have h3 : (l.filter fun v => !decide (v = top l)) ≠ [] := by
      intro e; rw [e] at h2; simp at h2; simp at hn; omega
    have h4 := top_filter_length h3
    simp only [List.length_append]; omega

/-- A tie for the second place sends three; a tie of three for the first place too. -/
example : secondRound [40, 30, 30] = [40, 30, 30] ∧ secondRound [35, 35, 30] = [35, 35] ∧
    secondRound [30, 30, 30, 10] = [30, 30, 30] ∧ secondRound [20, 45, 35] = [45, 35] := by decide

/-- The second round elects whoever has the most votes, if it is only one.

Zdroj: 1/1993 čl. 56 odst. 3
Text: „Je-li takových kandidátů více, prezident republiky není zvolen a do deseti dnů se vyhlásí nová volba
prezidenta republiky.“ -/
def Elected (l : List Nat) : Prop := (l.filter fun v => decide (v = top l)).length = 1

instance (l : List Nat) : Decidable (Elected l) := inferInstanceAs (Decidable (_ = _))

/-- Of two candidates one is elected exactly if they differ; the Constitution has no other tie-break than a new
election, which can end in a tie again. With three candidates less than half of the votes can be enough. -/
theorem second_round_two_candidates (a b : Nat) : Elected [a, b] ↔ a ≠ b := by
  have ht : top [a, b] = max a b := by simp [top]
  simp only [Elected, ht]
  by_cases h : a = b
  · subst h; simp
  · by_cases h' : a < b
    · have e : max a b = b := by omega
      simp [e, h]
    · have e : max a b = a := by omega
      have : b ≠ a := fun x => h x.symm
      simp [e, h, this]

example : Elected [40, 30, 30] ∧ ¬ Elected [50, 50] ∧ Elected [1] := by decide

/-! ## Who acts when there is no president, Art. 66 -/

/-- The powers of Art. 62 and 63 by letter; calling elections (Art. 63(1)(f)) is split as in Art. 66.

Zdroj: 1/1993 čl. 63 odst. 1 písm. f)
Text: „vyhlašuje volby do Poslanecké sněmovny a do Senátu“ -/
inductive Power
  | governmentAppointment | convenesChamber | dissolvesChamber | caretakerGovernment | constitutionalJudges
  | supremeCourtHeads | pardons | veto | signsLaws | auditOffice | bankBoard
  | representsState | treaties | supremeCommander | receivesEnvoys | sendsEnvoys
  | callsChamberElection | callsSenateElection | generals | decorations | judges | stopsProsecution | amnesty
  | statutoryPowers
deriving DecidableEq, Repr

/-- The groups of Art. 66: prime minister; Speaker of the Chamber (or of the Senate); Speaker of the Senate; nobody.

Zdroj: 1/1993 čl. 66
Text: „přísluší výkon funkcí podle čl. 63 odst. 1 písm. a) až e) a h) až k) a čl. 63 odst. 2 předsedovi vlády“

Zdroj: 1/1993 čl. 66
Text: „výkon funkcí prezidenta republiky podle čl. 62 písm. a) až e) a k) a dále čl. 63 odst. 1 písm. f), jde-li
o vyhlášení voleb do Senátu“ -/
inductive Group | primeMinister | speaker | senateSpeaker | nobody
deriving DecidableEq, Repr

/-- Zdroj: 1/1993 čl. 66
Text: „kterému též přísluší v době, kdy předseda vlády vykonává vymezené funkce prezidenta republiky, výkon
funkce prezidenta republiky podle čl. 63 odst. 1 písm. f), jde-li o vyhlášení voleb do Poslanecké sněmovny“ -/
def Power.group : Power → Group
  | .representsState | .treaties | .supremeCommander | .receivesEnvoys | .sendsEnvoys
  | .decorations | .judges | .stopsProsecution | .amnesty | .statutoryPowers => .primeMinister
  | .governmentAppointment | .convenesChamber | .dissolvesChamber | .caretakerGovernment
  | .constitutionalJudges | .bankBoard | .callsSenateElection => .speaker
  | .callsChamberElection => .senateSpeaker
  | .supremeCourtHeads | .pardons | .veto | .signsLaws | .auditOffice | .generals => .nobody

/-- Pomocná definice: who holds a power. -/
inductive Holder | primeMinister | chamberSpeaker | senateSpeaker
deriving DecidableEq, Repr

/-- Who exercises a power while the office is vacant. `dissolvedThen`: the Chamber was dissolved when the office fell
vacant; `gone`: the Chamber has been dissolved, or its term has ended, since then, so that its Speaker has lost his seat.

Zdroj: 1/1993 čl. 66
Text: „uvolní-li se úřad prezidenta republiky v době, kdy je Poslanecká sněmovna rozpuštěna, přísluší výkon
těchto funkcí předsedovi Senátu“

Zdroj: 1/1993 čl. 25 písm. e)
Text: „u poslanců rozpuštěním Poslanecké sněmovny“ -/
def holder (dissolvedThen gone : Bool) (p : Power) : Option Holder :=
  match p.group with
  | .primeMinister => some .primeMinister
  | .senateSpeaker => some .senateSpeaker
  | .nobody => none
  | .speaker => if dissolvedThen then some .senateSpeaker else if gone then none else some .chamberSpeaker

/-- Powers nobody has while there is no president: six are left out on purpose or by omission (among them
signing laws and the veto), and seven more disappear if the Chamber ends after the vacancy arose. -/
theorem holder_none_iff (d g : Bool) (p : Power) :
    holder d g p = none ↔ p.group = .nobody ∨ (d = false ∧ g = true ∧ p.group = .speaker) := by
  cases d <;> cases g <;> cases p <;> decide

/-- No law can be signed: Art. 51 asks for the president's signature, Art. 66 gives it to nobody.

Zdroj: 1/1993 čl. 51
Text: „Přijaté zákony podepisuje předseda Poslanecké sněmovny, prezident republiky a předseda vlády.“ -/
theorem nobody_signs_laws (d g : Bool) : holder d g .signsLaws = none ∧ holder d g .veto = none := by
  cases d <;> cases g <;> decide

/-- **Gap.** If the presidency falls vacant first and the Chamber is dissolved afterwards, nobody can appoint a
government, name its caretaker or convene the new Chamber; in the reverse order the Speaker of the Senate can. -/
theorem order_of_vacancy_and_dissolution_matters :
    holder false true .governmentAppointment = none ∧
    holder true true .governmentAppointment = some .senateSpeaker := by decide

/-- **Three roles in one hand.** While there is no president, the Speaker of the Chamber appoints the prime minister, at
the third attempt on his own proposal (Art. 68(4)), and may dissolve the Chamber if it refuses him; by that he
loses his own seat and the powers with it. -/
theorem speaker_proposes_and_appoints :
    speakerNominates 2 = true ∧ holder false false .governmentAppointment = some .chamberSpeaker ∧
    holder false false .dissolvesChamber = some .chamberSpeaker ∧ holder false true .dissolvesChamber = none := by
  decide

/-! ## Entering the Chamber, §§ 49 to 51 of the election act (247/1995 Sb.) -/

/-- A list of candidates: a party (`members = 1`) or a coalition, and its votes. Pomocná definice. -/
structure Contender where
  members : Nat
  votes : Nat
deriving DecidableEq, Repr

/-- The threshold in per cent after `k` reductions.

Zdroj: 247/1995 § 49 odst. 1 písm. a)
Text: „které politické strany nebo politická hnutí získaly méně než 5 procent z celkového počtu platných hlasů“

Zdroj: 247/1995 § 49 odst. 1 písm. b)
Text: „které koalice složené ze 2 politických stran, popřípadě politických hnutí získaly méně než 8 procent z
celkového počtu platných hlasů“

Zdroj: 247/1995 § 49 odst. 1 písm. c)
Text: „které koalice složené ze 3 a více politických stran, popřípadě politických hnutí získaly méně než 11
procent z celkového počtu platných hlasů“

Zdroj: 247/1995 § 49 odst. 5
Text: „Nebude-li ani postupem podle odstavce 4 dosaženo postupu do skrutinia v počtu podle odstavce 3, sníží
Český statistický úřad hranici o další procento.“ -/
def threshold (members k : Nat) : Nat := (if members ≤ 1 then 5 else if members = 2 then 8 else 11) - k

/-- Zdroj: 247/1995 § 49 odst. 2
Text: „Při dalším zjišťování volebních výsledků a přidělování mandátů se již k volebním stranám podle odstavce 1
a hlasům pro ně odevzdaným nepřihlíží.“ -/
def enters (k total : Nat) (c : Contender) : Bool := threshold c.members k * total ≤ 100 * c.votes

/-- A coalition can be shut out although each of its parties would enter alone. -/
theorem coalition_penalty :
    enters 0 1000 ⟨1, 52⟩ = true ∧ enters 0 1000 ⟨3, 108⟩ = false ∧ enters 0 1000 ⟨2, 79⟩ = false ∧
    enters 0 1000 ⟨2, 80⟩ = true ∧ enters 0 1000 ⟨3, 110⟩ = true := by decide

/-- Lowering the threshold never shuts anyone out, and after eleven reductions everyone is in. -/
theorem lowering (k total : Nat) (c : Contender) :
    (enters k total c = true → enters (k + 1) total c = true) ∧ enters 11 total c = true := by
  constructor
  · simp only [enters, decide_eq_true_eq]
    intro h
    refine Nat.le_trans (Nat.mul_le_mul_right total ?_) h
    unfold threshold; omega
  · have : threshold c.members 11 = 0 := by unfold threshold; repeat' split
                                            all_goals rfl
    simp [enters, this]

/-- **Two reductions may not be enough.** Read literally, § 49(4) and (5) lower the threshold twice, to 3 per cent. One
party with 92 per cent and four with 2 per cent each still leave a single party. Only if (5) is repeated does the
procedure end. -/
theorem two_reductions_may_fail :
    let cs : List Contender := [⟨1, 92⟩, ⟨1, 2⟩, ⟨1, 2⟩, ⟨1, 2⟩, ⟨1, 2⟩]
    (cs.filter (enters 2 100)).length = 1 ∧ (cs.filter (enters 3 100)).length = 5 := by decide

/-- Seats given out by whole quotas. Pomocná definice. -/
def seats (q : Nat) (votes : List Nat) : Nat := (votes.map (· / q)).sum

/-- The quota: votes divided by `d` and rounded to whole votes; `d` is the number of seats plus two in the first
scrutiny, plus one in the second.

Zdroj: 247/1995 § 50 odst. 2
Text: „se vydělí počtem mandátů, které byly tomuto volebnímu kraji přiděleny, zvětšeným o dvě; číslo takto
vypočtené a zaokrouhlené na jednotky je krajským volebním číslem“

Zdroj: 247/1995 § 51 odst. 2
Text: „Tento součet se vydělí počtem mandátů, které nebyly v prvním skrutiniu přikázány, zvětšeným o jednu.
Číslo takto vypočtené a zaokrouhlené na jednotky je republikovým volebním číslem.“ -/
def quota (total d : Nat) : Nat := (2 * total + d) / (2 * d)

theorem seats_le (q : Nat) (votes : List Nat) : seats q votes * q ≤ votes.sum := by
  induction votes with
  | nil => simp [seats]
  | cons v vs ih =>
    have := Nat.div_mul_le_self v q
    simp only [seats, List.map_cons, List.sum_cons, Nat.add_mul] at *; omega

/-- Whole quotas never give out more than `d` seats, i.e. two too many in the first scrutiny and one too many in the
second, as § 51(4) assumes ("o jeden mandát více"). The condition on the quota excludes only tiny numbers of votes. -/
theorem overflow_bounded (votes : List Nat) (d : Nat) (hd : 0 < d) (hq : d < 2 * quota votes.sum d) :
    seats (quota votes.sum d) votes ≤ d := by
  have h1 := seats_le (quota votes.sum d) votes
  have h2 : 2 * votes.sum + d < 2 * d * (quota votes.sum d + 1) := by
    have := Nat.lt_mul_div_succ (2 * votes.sum + d) (show 0 < 2 * d by omega)
    simpa [quota] using this
  generalize quota votes.sum d = q at *
  generalize seats q votes = s at *
  by_cases h : s ≤ d
  · exact h
  · exfalso
    have h3 : (d + 1) * q ≤ s * q := Nat.mul_le_mul_right q (by omega)
    have e1 : (d + 1) * q = d * q + q := by rw [Nat.add_mul]; omega
    have e2 : 2 * d * (q + 1) = 2 * (d * q) + 2 * d := by
      rw [Nat.mul_add, Nat.mul_assoc]; omega
    omega

/-- The surplus does occur: 500 votes, 3 seats, quota 100, votes 300 and 200 make five seats, two too many. -/
example : quota 500 5 = 100 ∧ seats 100 [300, 200] = 5 := by decide

end CzLaw.Rules.Constitution
