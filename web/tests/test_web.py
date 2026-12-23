"""python3 -m unittest discover web/tests"""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "web"), str(ROOT / "tools")]
import build_web_data as B  # noqa: E402
import content as C  # noqa: E402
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


class Labels(unittest.TestCase):
    def test_enums_have_labels(self):
        for vals, lab in ((B.FAMILIES, C.FAMILY), (B.BASES, C.BASIS), (B.SEVERITIES, C.SEVERITY), (B.CONTEXTS, C.CONTEXT)):
            self.assertEqual(set(vals), set(lab))


if __name__ == "__main__":
    unittest.main()
