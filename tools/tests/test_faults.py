"""Fault stage: citation parser, act resolution, renumbering, wording checks, sampling. No corpus needed."""
import collections
import os
import sqlite3
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cite  # noqa: E402
import explain  # noqa: E402
import fault_scan  # noqa: E402
import lawdb  # noqa: E402
import old_texts  # noqa: E402
import precision  # noqa: E402
import wording  # noqa: E402


def read(text):
    return [cite.label(cite.segs_key(c.segs)) for ch in cite.parse(text) for c in ch.cites]


class Parser(unittest.TestCase):
    CASES = {
        "podle § 52 odst. 1 písm. c) zákona": ["§ 52 odst. 1 písm. c)"],
        "§ 5 až 9 a § 12": ["§ 5", "§ 9", "§ 12"],
        "odst. 2 a 3": ["odst. 2", "odst. 3"],
        "§ 5 odst. 1 písm. a) až c) a e)": ["§ 5 odst. 1 písm. a)", "§ 5 odst. 1 písm. c)", "§ 5 odst. 1 písm. e)"],
        "písmene a) odstavce 1": ["odst. 1 písm. a)"],
        "§ 21 až 24 a odstavci 3": ["§ 21", "§ 24", "odst. 3"],
        "§ 19 písm. a) až d) odst. 3": ["§ 19 odst. 3 písm. a)", "§ 19 odst. 3 písm. d)"],
        "§ 28 odst. 6, 30e odst. 1": ["§ 28 odst. 6"],
        "čl. III odst. 2": ["čl. 3 odst. 2"],
        "ve lhůtě podle § 5 a 3 dny": ["§ 5"],
        "v bodě 16, 60 000 Kč": ["bod 16"],
        "§ 11 odst. 1, 4 a § 13 a 14": ["§ 11 odst. 1", "§ 11 odst. 4", "§ 13", "§ 14"],
        "přílohy č. 3 k této vyhlášce": ["příloha č. 3"],
        "podle § 23 odst. 1 s výjimkou písmen b) a c) zákona": ["§ 23 odst. 1", "§ 23 odst. 1 písm. b)", "§ 23 odst. 1 písm. c)"],
    }

    def test_item_continues_the_line_above(self):
        self.assertTrue(cite.opens_item("a) písm. c) lze uložit pokutu", 3))
        self.assertFalse(cite.opens_item("a) podle písm. c) lze", 9))
        self.assertTrue(cite.ends_with_unit("(2) Za přestupek podle odstavce 1"))
        self.assertTrue(cite.ends_with_unit("(3) Za přestupek podle § 12 odst. 2 lze uložit"))
        self.assertFalse(cite.ends_with_unit("(2) Za přestupek lze uložit pokutu do"))

    def test_units(self):
        for text, want in self.CASES.items():
            self.assertEqual(read(text), want, text)

    def test_which_act(self):
        abbr = {cite.stem("vodního zákona"): 7}

        def q(text):
            ch = cite.parse(text)[0]
            return cite.qualifier(text, ch.end, abbr)
        self.assertEqual(q("§ 5 zákona č. 262/2006 Sb., zákoník práce"), ("act", "262/2006 Sb."))
        self.assertEqual(q("§ 8 vodního zákona"), ("abbr", 7))
        self.assertEqual(q("§ 8 tohoto zákona")[0], "self")
        self.assertEqual(q("§ 8 téhož zákona")[0], "same")
        self.assertEqual(q("čl. 4 nařízení Rady (ES) č. 40/1994")[0], "other")
        self.assertEqual(q("§ 43a exekučního řádu")[0], "other")
        self.assertEqual(q("§ 8, pokud")[0], None)

    def test_links_keep_their_place(self):
        text, links = cite.render('<var>a)</var> podle <a data-odkaz-id="5" href="#">§ 2 odst. 1</a>, <a data-odkaz-id="6"><sup>1</sup>)</a> konec')
        self.assertEqual([(l.odkaz, text[l.start:l.end]) for l in links][0], (5, "§ 2 odst. 1"))


class Renumbering(unittest.TestCase):
    def history(self, moves, lost=()):
        h = lawdb.History.__new__(lawdb.History)
        h.moves, h.lost = collections.defaultdict(dict), collections.defaultdict(set)
        for date, a, b in moves:
            h.moves[date][a] = (b, 1)
        for date, a in lost:
            h.lost[date].add(a)
        h.dates = sorted(h.moves)
        return h

    def test_follow(self):
        h = self.history([("2010-01-01", ("par_5", "odst_2"), ("par_5", "odst_3")), ("2012-01-01", ("par_5",), ("par_6",))])
        self.assertEqual(h.follow(("par_5", "odst_2"), "2009")[-1][2], ("par_6", "odst_3"))
        self.assertEqual(h.follow(("par_5", "odst_2"), "2011")[-1][2], ("par_6", "odst_2"))
        self.assertEqual(h.follow(("par_9",), "2009"), [])

    def test_rewritten_unit_is_not_followed(self):
        h = self.history([("2012-01-01", ("par_5",), ("par_6",))], [("2011-01-01", ("par_5",))])
        self.assertIsNone(h.follow(("par_5",), "2009"))


class Snapshot2027(unittest.TestCase):
    """Mistakes found when the findings new on 1 January 2027 were judged."""

    def test_section_filed_under_another(self):
        self.assertEqual(lawdb.named(("par_2", "par_7", "odst_1")), [("par_2", "par_7", "odst_1"), ("par_7", "odst_1")])
        self.assertEqual(lawdb.named(("par_2", "odst_1")), [("par_2", "odst_1")])
        self.assertEqual(lawdb.named(()), [])
        self.assertEqual(lawdb.named(("pism_a", "par_4", "odst_1")), [("pism_a", "par_4", "odst_1"), ("par_4", "odst_1")])
        self.assertEqual(lawdb.named(("priloha_1", "bod_2", "par_4")), [("priloha_1", "bod_2", "par_4")])

    def test_section_written_anew_ends_the_trail(self):
        db = sqlite3.connect(":memory:")
        db.execute("create table old_prov(act_id, path, first_seen, last_seen)")
        db.execute("create table amend(effective_from, instr, novel_act, src_path, tgt_path, tgt_act)")
        db.execute("insert into old_prov values (1, 'norma/par_2/par_7', '1994-12-30', '2015-09-30')")
        db.executemany("insert into amend values (?, 'UPRAVUJE', ?, ?, ?, 1)", [
            ("2005-01-01", 7, "norma/par_20/odst_3", "norma/par_20/odst_5"), ("2018-01-01", 8, "norma/par_20", "norma/par_20"), ("2030-01-01", 9, "norma/par_21", "norma/par_21")])
        h = lawdb.History(db, 1, "2027-01-01")
        self.assertEqual(h.follow(("par_20", "odst_3"), "2003-01-01"), [("2005-01-01", 7, ("par_20", "odst_5"))])
        self.assertTrue(h.rewritten(("par_20", "odst_5"), "2005-01-01"))
        self.assertFalse(h.rewritten(("par_20", "odst_5"), "2018-01-01"))
        self.assertFalse(h.rewritten(("par_21", "odst_1"), "2018-01-01"))      # not yet
        self.assertIn(("par_7",), h.last)

    def test_common_words(self):
        said = "přírodní stanoviště v zájmu Evropských společenství stanovené podle § 3 odst. 1 písm. m)"
        self.assertEqual(fault_scan.longest_run(said, "<var>j)</var> přírodní stanoviště v zájmu Evropských společenství (dále jen"), 6)
        self.assertLess(fault_scan.longest_run(said, "m) Natura 2000 je celistvá evropská soustava území"), 4)

    def numbering(self, rows, units=()):
        out, count = [], collections.Counter()
        rows = [fault_scan.ROW(i, 0, i, path, None, path.rpartition("/")[2].partition("_")[0], label, text, None, "norma", eff, None) for i, (path, label, text, eff) in enumerate(rows, 1)]
        law = types.SimpleNamespace(snapshot="2027-01-01", units=lambda _: set(units), history=lambda _: types.SimpleNamespace(first={}, last={}, touched=set()),
                                    printed_inside=lambda *_: False, db=types.SimpleNamespace(execute=lambda *_: types.SimpleNamespace(fetchone=lambda: None)))
        fault_scan.numbering(law, types.SimpleNamespace(id=1, citation="1/2000 Sb."), rows, collections.defaultdict(lambda: "operative"), out, count)
        return [f["kind"] for f in out]

    def test_wording_of_a_later_date_is_no_duplicate(self):
        now, later = ("norma/par_50/odst_1", "odst. 1", "<var>(1)</var> Nelze-li ověřit", None), ("norma/par_50/odst_1:2", "odst. 1", "<var>(1)</var> Poskytovatel ověří")
        self.assertEqual(self.numbering([now, (*later, "2028-01-01")]), [])
        self.assertEqual(self.numbering([now, (*later, None)]), ["duplicate"])

    def test_gap_filled_elsewhere(self):
        rows = [("norma/par_127", "§ 127", "§ 127.", None), ("norma/par_136", "§ 136", "§ 136.", None)]
        self.assertEqual(self.numbering(rows), ["numbering_gap"])
        self.assertEqual(self.numbering(rows, {(f"par_{n}",) for n in range(128, 136)}), [])


class Successors(unittest.TestCase):
    """Where the text went that a citation meant when it was written (sample of 1 January 2027)."""
    BAN = "Pojišťovna nesmí zřizovat zdravotnické zařízení ani podnikat s prostředky plynoucími z pojištění."
    FINE = "Pokutu uloženou podle tohoto zákona je pojišťovna povinna hradit z prostředků provozního fondu."
    BOARD = "Složení, působnost a způsob volby orgánů stanoví statut, který schvaluje Poslanecká sněmovna."

    def past(self, *versions):
        """versions: (first day, {path: text})"""
        days = [v[0] for v in versions]
        rows = [(path, 1 << n, text) for n, (_, units) in enumerate(versions) for path, text in units.items()]
        return old_texts.Past(list(zip(days, days[1:] + ["9999-12-31"])), rows)

    def history(self, *rows):
        db = sqlite3.connect(":memory:")
        db.execute("create table old_prov(act_id, path, first_seen, last_seen)")
        db.execute("create table amend(effective_from, instr, novel_act, src_path, tgt_path, tgt_act)")
        db.executemany("insert into amend values (?,?,?,?,?,1)", rows)
        return lawdb.History(db, 1, "2027-01-01")

    def unit(self, n):
        return f"norma/par_7/odst_{n}"

    def test_renumbered_twice_by_one_act_is_not_removed(self):
        past = self.past(("2014-01-01", {self.unit(1): self.BOARD, self.unit(4): self.FINE, self.unit(6): self.BAN}), ("2026-01-01", {self.unit(1): self.BOARD, self.unit(3): self.BAN}))
        h = self.history(("2026-01-01", "UPRAVUJE", 9, self.unit(6), None), ("2026-01-01", "ZRUSCAST", 9, self.unit(4), None))
        self.assertEqual(past.track(("par_7", "odst_6"), 0, h), old_texts.Track("here", ("par_7", "odst_3"), [("2026-01-01", ("par_7", "odst_3"))], None, None))
        self.assertEqual(past.track(("par_7", "odst_4"), 0, h)[::3], ("gone", "2026-01-01"))

    def test_number_passed_on_to_another_rule(self):
        past = self.past(("2003-01-01", {self.unit(12): self.BAN}), ("2006-01-01", {self.unit(11): self.BAN, self.unit(12): self.FINE}), ("2025-01-01", {self.unit(9): self.BAN, self.unit(11): self.FINE}))
        h = self.history(*(("2006-01-01", "UPRAVUJE", 8, self.unit(12), self.unit(11)), ("2025-01-01", "UPRAVUJE", 9, self.unit(11), self.unit(9)), ("2025-01-01", "UPRAVUJE", 9, self.unit(12), self.unit(11))))
        self.assertEqual(past.track(("par_7", "odst_12"), 0, h).key, ("par_7", "odst_9"))       # written in 2003: the ban
        self.assertEqual(past.track(("par_7", "odst_12"), 1, h).key, ("par_7", "odst_11"))      # written in 2006: the fine

    def test_rule_replaced_after_the_renumbering(self):
        past = self.past(("2004-01-01", {self.unit(2): self.BAN}), ("2016-01-01", {self.unit(2): self.BOARD, self.unit(3): self.BAN}), ("2025-01-01", {self.unit(2): self.BOARD, self.unit(3): "Na poskytnutí prostředků není právní nárok."}))
        h = self.history(("2016-01-01", "UPRAVUJE", 8, self.unit(2), self.unit(3)), ("2025-01-01", "UPRAVUJE", 9, self.unit(3), self.unit(3)))
        self.assertEqual(past.track(("par_7", "odst_2"), 0, h).reworded, "2025-01-01")

    def test_rule_replaced_before_the_renumbering(self):
        past = self.past(("1999-01-01", {self.unit(3): self.BAN}), ("2001-01-01", {self.unit(3): self.FINE}), ("2003-01-01", {self.unit(2): self.FINE, self.unit(3): self.BOARD}))
        h = self.history(("2003-01-01", "UPRAVUJE", 8, self.unit(3), self.unit(2)))
        self.assertEqual(past.track(("par_7", "odst_3"), 0, h).replaced, "2001-01-01")         # the fine has moved, not the ban that was meant
        self.assertIsNone(past.track(("par_7", "odst_3"), 1, h).replaced)

    def test_definition_worded_anew_elsewhere_is_not_repealed(self):
        old, new = "portálem veřejné správy informační systém usnadňující veřejnosti dálkový přístup;", "Portálem veřejné správy je systém zajišťující komunikaci s orgány."
        past = self.past(("2007-01-01", {self.unit(1): self.BAN, self.unit(2): old}), ("2011-01-01", {self.unit(1): self.BAN, "norma/par_9/odst_1": new}))
        h = self.history(("2011-01-01", "ZRUSCAST", 8, self.unit(2), None))
        self.assertEqual(past.track(("par_7", "odst_2"), 0, h).state, "unknown")
        self.assertIsNone(old_texts.term(old_texts.words("Ministerstvo zdravotnictví stanoví vyhláškou podrobnosti.")))

    def test_neighbour_with_the_closing_words_of_the_list(self):
        end = " Příslušným úřadem je obecní úřad obce s rozšířenou působností podle místa podnikání na území České republiky."
        a, b = "splňuje podmínky uvedené v § 2e odst. 1,", "prokáže odbornou způsobilost vzděláním."
        past = self.past(("2005-01-01", {"norma/par_7/pism_a": a, "norma/par_7/pism_b": b + end}), ("2007-01-01", {"norma/par_7/pism_a": a + end}))
        self.assertIsNone(past.track(("par_7", "pism_b"), 0, self.history()).key)

    def test_citation_written_in_the_closest_provision(self):
        aid, teeth = "Hradí se zdravotnické prostředky v rozsahu a za podmínek uvedených v příloze č. 3 zákona.", "Hradí se stomatologické výrobky v rozsahu a za podmínek uvedených v příloze č. {} zákona."
        past = self.past(("2019-01-01", {self.unit(1): aid, self.unit(2): teeth.format(4)}), ("2026-01-01", {self.unit(2): teeth.format(3)}))
        self.assertEqual(past.written("uvedených v příloze č. 3", teeth.format(3)), 1)

    def test_target_as_amended_by_an_act_in_force_later(self):
        db = sqlite3.connect(":memory:")
        db.execute("create table amend(effective_from, novel_act, src_path, tgt_path, tgt_act)")
        db.executemany("insert into amend values (?,8,?,?,1)", [("2011-01-01", "norma/par_2", None), ("2011-05-01", None, "norma/par_59/odst_4")])
        s = types.SimpleNamespace(law=types.SimpleNamespace(db=db, by_citation={"427/2010 Sb.": 8}, snapshot="2027-01-01", history=lambda _: lawdb.History))
        t, c = types.SimpleNamespace(id=1, citation="325/1999 Sb."), types.SimpleNamespace(end=12)
        text = "§ 59 odst. 4 zákona č. 325/1999 Sb., ve znění pozdějších předpisů, (zákon o azylu), ve znění zákona č. 427/2010 Sb."
        self.assertEqual(fault_scan.Refs.as_amended(s, text, c, t, ("par_59", "odst_4")), "2011-05-01")
        self.assertEqual(fault_scan.Refs.as_amended(s, text[:36], c, t, ("par_59", "odst_4")), "")

    def test_last_paragraph_loses_its_number(self):
        past = self.past(("2004-01-01", {self.unit(1): self.BAN, self.unit(2): self.FINE}), ("2016-01-01", {"norma/par_7/frag_1": self.BAN}))
        self.assertEqual(past.track(("par_7", "odst_1"), 0, self.history()).key, ("par_7",))

    def test_when_the_citation_was_written(self):
        past = self.past(("2003-01-01", {self.unit(1): "Postupuje se podle § 9 odst. 1 zákona."}), ("2010-01-01", {self.unit(1): 'Postupuje se podle <a data-odkaz-id="1">§ 9 odst. 2</a> zákona.'}), ("2020-01-01", {self.unit(2): "Postupuje se podle § 9 odst. 2 zákona."}))
        self.assertEqual(past.written("podle § 9 odst. 2", "Postupuje se podle § 9 odst. 2 zákona."), 1)
        self.assertIsNone(past.written("podle § 8", "Postupuje se podle § 8 zákona."))
        self.assertEqual(past.start(("par_7", "odst_1"), "2021-01-01"), (1, False))

    def test_wording(self):
        act = lambda i, kind, cit: types.SimpleNamespace(id=i, kind=kind, citation=cit, title="", title_cit="")
        acts = {1: act(1, "ZAKON", "451/1991 Sb."), 2: act(2, "NALEZ", "n127/1992 Sb."), 3: act(3, "ZAKON", "289/2025 Sb.")}
        f = dict(family="reference", kind="repealed_target", act_id=1, target_act=1, keys=[("par_12",)], broken_by=2, broken_on="1992-12-15", removed=True, context="operative", proved=True)
        cs, en = explain.explain(f, acts)
        self.assertIn("odstranil ho nález Ústavního soudu č. n127/1992 Sb.", cs)
        self.assertIn("removed by Constitutional Court ruling No. n127/1992 Sb.", en)
        cs, en = explain.explain(dict(f, broken_by=3, removed=False), acts)
        self.assertNotIn("odstranil", cs)
        self.assertNotIn("removed", en)
        cs, _ = explain.explain(dict(f, kind="moved_target", news=[None], present=True, broken_by=None, gone_on="2016-01-01"), acts)
        self.assertIn("přečíslováno a dostalo podstatně jiné znění", cs)
        cs, en = explain.explain(dict(f, kind="moved_target", news=[("par_3",)], present=False, broken_by=None, gone_on="2016-01-01", late=True), acts)
        self.assertIn("The content that had this number before is now Section 3.", en)
        self.assertNotIn("přečíslováno", cs)


class QuotedList(unittest.TestCase):
    def test_list_inside_a_quotation(self):
        row = lambda n, text: types.SimpleNamespace(ord=n, text=text)
        rows = [row(1, "1. § 3;"), row(2, "písm. b) zní: „při jiných družstvech"), row(3, "1. ze založení 200 Kčs,"), row(4, "2. po založení 2 Kčs“"), row(5, "1. jiný seznam")]
        self.assertTrue(fault_scan.in_quotes(rows, rows[0], rows[2]))
        self.assertFalse(fault_scan.in_quotes(rows, rows[0], rows[4]))


class Context(unittest.TestCase):
    def test_deliberate_uses_of_old_law(self):
        f = fault_scan.local_context
        self.assertEqual(f("operative", "podle § 5 zákona č. 1/1990 Sb., ve znění účinném do 31. prosince 2005"), "as_of")
        self.assertEqual(f("operative", "řízení zahájená podle dosavadních předpisů"), "transitional")
        self.assertEqual(f("operative", "Zrušuje se vyhláška č. 5/1990 Sb."), "amending")
        self.assertEqual(f("operative", "Žadatel postupuje podle § 5."), "operative")

    def test_amendment_chain(self):
        self.assertTrue(fault_scan.in_chain("zákona č. 1/1990 Sb., ve znění zákona č. 2/1991 Sb. a "))
        self.assertFalse(fault_scan.in_chain("ve znění pozdějších předpisů, nebo podle "))


class Wording(unittest.TestCase):
    def twice(self, text):
        m = wording.TWICE.search(text)
        return bool(m) and (m[1].lower() in wording.FUNCTION or bool(wording.ADJECTIVE.match(m[1].lower())))

    def test_doubled_words(self):
        self.assertTrue(self.twice("postupuje podle podle § 5"))
        self.assertTrue(self.twice("vydaných standardním standardním fondem"))
        self.assertFalse(self.twice("ochranné zařízení zařízení bránící vzniku úrazů"))
        self.assertFalse(self.twice("nedohodnou-li se se zaměstnavatelem"))

    def test_judge_handed_over_to_a_court(self):
        self.assertTrue(wording.COURT.search("dává souhlas k odevzdání zadrženého soudce Ústavního soudu"))
        self.assertFalse(wording.COURT.search("rozhodnutí okresního soudu"))

    def test_months(self):
        self.assertEqual(wording.DAYS["června"], 30)


class Texts(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(explain.en(("par_5", "odst_1", "pism_f")), "Section 5(1)(f)")
        keys = [("par_2", "odst_2", "pism_c"), ("par_2", "odst_2", "pism_f"), ("par_2", "odst_2", "pism_g")]
        self.assertEqual(explain.short_list(keys, explain.acc, "a"), "§ 2 odst. 2 písm. c), f) a g)")
        self.assertEqual(explain.day("2026-01-01", "cs"), "1. ledna 2026")

    def test_every_kind_has_names(self):
        self.assertTrue(all(len(v) == 2 and all(v) for v in explain.KINDS.values()))


class Sampling(unittest.TestCase):
    def test_allocation(self):
        sizes = {("a", "b", "operative"): 1000, ("a", "b", "footnote"): 3, ("a", "c", "annex"): 50}
        n = precision.allocate(sizes, 60)
        self.assertEqual(sum(n.values()), 60)
        self.assertEqual(n["a", "b", "footnote"], 3)

    def test_wilson(self):
        lo, hi = precision.wilson(95, 100)
        self.assertTrue(0.88 < lo < 0.95 < hi < 0.99)


if __name__ == "__main__":
    unittest.main()
