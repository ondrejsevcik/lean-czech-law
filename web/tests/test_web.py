"""python3 -m unittest discover web/tests"""
import json, sqlite3, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "web"), str(ROOT / "tools")]
import build_web_data as B  # noqa: E402
import content as C  # noqa: E402
import reading  # noqa: E402
from typo import NB, date, num, path_label, plural, typo  # noqa: E402

FAULT = dict(id="r-1", family="reference", kind="x", basis="proved", act="1/2000 Sb.", quote="podle § 60 odst. 2 se", severity="low",
             context="operative", url="https://www.e-sbirka.cz/sb/2000/1", lean="A.b")


class Typography(unittest.TestCase):
    def test_nbsp(self):
        self.assertEqual(typo("podle § 5 odst. 2 písm. a) zákona č. 1/2000 Sb."),
                         f"podle §{NB}5 odst.{NB}2 písm.{NB}a) zákona č.{NB}1/2000{NB}Sb.")
        self.assertEqual(typo("a v zákoně"), f"a{NB}v{NB}zákoně")
        self.assertEqual(typo('text <a href="x">'), 'text <a href="x">')

    def test_plural(self):
        got = [plural(n, C.PLURALS["fault"][0]) for n in (0, 1, 2, 4, 5, 22, 101)]
        self.assertEqual(got, ["nálezů", "nález", "nálezy", "nálezy", "nálezů", "nálezů", "nálezů"])

    def test_number_date_path(self):
        self.assertEqual(num(1234567), f"1{NB}234{NB}567")
        self.assertEqual(date("2026-12-01"), f"1.{NB}prosince 2026")
        self.assertEqual(path_label("eli/x/cast_4/par_20/odst_1/pism_a"), f"§{NB}20 odst.{NB}1 písm.{NB}a)")


class Titles(unittest.TestCase):
    def test_codes_go_by_their_name(self):
        for raw, shown in (("Zákon zákoník práce", "Zákoník práce"), ("Zákon občanský soudní řád", "Občanský soudní řád"),
                           ("Zákon o trestním řízení soudním (trestní řád)", None), ("Zákon, kterým se mění zákon č. 1/2000 Sb.", None)):
            self.assertEqual(C.act_title(raw), shown or raw)


class Highlight(unittest.TestCase):
    def mark(self, **k):
        f = {**FAULT, **k}
        s = B.highlight(f)
        return s and f["quote"][s[0]:s[1]]

    def test_reference(self):
        self.assertEqual(self.mark(target_path="par_60/odst_2"), "§ 60 odst. 2")
        self.assertEqual(self.mark(target_path="par_60/odst_2/pism_a"), "§ 60 odst. 2")
        self.assertIsNone(self.mark(target_path="par_6"))
        self.assertIsNone(self.mark(quote="podle § 60a", target_path="par_60"))

    def test_other(self):
        self.assertEqual(self.mark(quote="zákon č. 11/1999 Sb. a", target_act="11/1999 Sb."), "č. 11/1999 Sb.")
        self.assertEqual(self.mark(family="wording", quote="aby se se stal"), "se se")
        self.assertEqual(self.mark(highlight="podle"), "podle")

    def test_window_keeps_the_words(self):
        f = {**FAULT, "quote": "slovo " * 200 + "§ 60 odst. 2" + " konec" * 200, "target_path": "par_60/odst_2"}
        f["_span"] = B.highlight(f)
        self.assertEqual("".join(B.split_quote(f)), f["quote"])
        short = B.split_quote(f, 260)
        self.assertEqual(short[1], "§ 60 odst. 2")
        self.assertLess(len("".join(short)), 270)


class Honesty(unittest.TestCase):
    def load(self, sample=False, **k):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "faults.jsonl"
            p.write_text(json.dumps({**FAULT, **k}))
            return B.load_faults(p, sample)

    def test_records(self):
        self.assertEqual(len(self.load()), 1)
        for bad in (dict(id="SAMPLE-1"), dict(sample=True), dict(lean=None), dict(basis="certain"), dict(url="http://x"), dict(quote="")):
            with self.assertRaises(SystemExit, msg=bad):
                self.load(**bad)

    def test_real_build_refuses_sample_files(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "summary.json").write_text('{"sample": true}')
            for results in (d, ROOT / "web/fixtures/out"):
                r = subprocess.run([sys.executable, ROOT / "tools/build_web_data.py", "--results", results, "--out", Path(d) / "o"],
                                   capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0)
                self.assertRegex(r.stderr, "sample data|fixtures")

    def test_counts_must_agree(self):
        with self.assertRaises(SystemExit):
            B.check_summary({"faults": {"total": 2}}, {}, 1)


class Reading(unittest.TestCase):
    """Coverage from a tiny review/ folder: one act read and judged, one read by the first reader only, one half read, one unread,
    one repealed since, one whose later changes are unread."""

    def test_coverage(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            db = sqlite3.connect(d / "c.sqlite")
            db.executescript("CREATE TABLE act(id, citation, status); CREATE TABLE prov(act_id, ord, kind, num, section, text);")
            for i, cit in enumerate(("1/2000 Sb.", "2/2000 Sb.", "3/2000 Sb.", "4/2000 Sb.", "5/2000 Sb.", "6/2000 Sb.", "7/2000 Sb.")):
                db.execute("INSERT INTO act VALUES (?,?,?)", (i, cit, "repealed" if cit == "6/2000 Sb." else "in_force"))
                db.executemany("INSERT INTO prov VALUES (?,?,?,?,?,?)", [
                    (i, 0, "frag", None, "prefix", "ab"), (i, 1, "par", "1", "norma", "<b>abc</b>"), (i, 2, "par", "2", "norma", "abcde")])
            db.commit()

            def write(name, rows):
                (d / name).parent.mkdir(exist_ok=True)
                (d / name).write_text("".join(json.dumps(x) + "\n" for x in rows))
            (d / "batches.json").write_text(json.dumps([
                dict(batch=1, acts=[dict(act="1/2000", range="all"), dict(act="2/2000", range="all"), dict(act="3/2000", range="§ 2 – end")]),
                dict(batch=2, acts=[dict(act="3/2000", range="§ 1 – § 1"), dict(act="4/2000", range="all"), dict(act="6/2000", range="all"), dict(act="7/2000", range="all")]),
                dict(batch=3, acts=[], changed=[dict(act="1/2000", chars=4), dict(act="7/2000", chars=3)])]))
            write("first/coverage.b2.jsonl", [dict(act="7/2000", read_fully=True)])
            write("first/coverage.b3.jsonl", [dict(act="1/2000", read_fully=True)])
            write("first/coverage.b1.jsonl", [dict(act=a, read_fully=True) for a in ("1/2000", "2/2000 Sb.", "3/2000")])
            write("first/coverage.jsonl", [dict(act="5/2000 Sb.", read_fully=True)])
            write("first/1-2000.jsonl", [dict(path="p", kind="gap")] * 2)
            write("second/1-2000.jsonl", [dict(path="p", kind="gap")] * 2)
            write("first/2-2000.b1.jsonl", [dict(path="p", kind="gap")])
            got = reading.coverage(d, d / "c.sqlite")
        self.assertEqual({k: (a["state"], a["judged"], a["read_chars"]) for k, a in got["acts"].items()}, {
            "1/2000": ("all", True, 10), "2/2000": ("all", False, 10), "3/2000": ("part", False, 5),
            "4/2000": ("none", False, 0), "5/2000": ("all", True, 10), "7/2000": ("part", False, 7)})
        self.assertEqual(got["total"], dict(acts=6, chars=60, read_chars=42, candidates=3, waiting=1, read=3, part=2, judged=2, judged_chars=20, images=0,
                                             unread=["3/2000", "4/2000", "7/2000"]))

    def test_language_of_the_note(self):
        self.assertEqual(B.reader_lang("Ověřeno, že odkaz míří jinam."), "cs")
        self.assertEqual(B.reader_lang("Checked: the reference to § 5 odst. 2 is wrong."), "en")


class Labels(unittest.TestCase):
    def test_enums_have_labels(self):
        for vals, lab in ((B.FAMILIES, C.FAMILY), (B.BASES, C.BASIS), (B.SEVERITIES, C.SEVERITY), (B.CONTEXTS, C.CONTEXT)):
            self.assertEqual(set(vals), set(lab))


if __name__ == "__main__":
    unittest.main()
