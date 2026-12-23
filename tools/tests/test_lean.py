"""Lean checks: true claims compile, false claims are rejected by the kernel; generator end to end."""
import concurrent.futures
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TOOLS = os.path.join(ROOT, "tools")
sys.path.insert(0, TOOLS)
import gen_lean  # noqa: E402

with open(os.path.join(HERE, "lean", "Small.lean"), encoding="utf-8") as _f:
    SMALL = _f.read()
# Catalogue and the two acts with one valid reference list, without the theorems.
BASE = SMALL[:SMALL.index("theorem missingProvision")]

BAD_TREE = """
noncomputable def bad : Act := {{ a1991_582 with body := .box 0 2 {} .leaf }}
theorem claim : bad.WellFormed catalogue := (Act.check_iff catalogue_ordered).mp kernel_true
"""
SEC = "(Step.par \"{}\").code"


def node(left, sec, right, kind="node"):
    return f"(.node {left} {SEC.format(sec)} 2 .leaf {right})"


# name -> false claim; each must be refused by the kernel, not by the parser
FALSE = {
    "missing provision claimed present":
        'czech_refs a2006_262 2 r#"\n/\n> a1991_582 norma/cast_1/§ 5/(9)\n"#',
    "missing source provision claimed present":
        'czech_refs a2006_262 2 r#"\nnorma/cast_2/§ 99\n> a1991_582 § 5\n"#',
    "placeholder claimed valid":
        'czech_refs a2006_262 2 r#"\n/\n> a1991_582 § 6\n"#',
    "one false reference among true ones":
        'czech_refs a2006_262 2 r#"\n/\n> a1991_582 § 5\n> a1991_582 norma/§ 5\n> a1991_582 § 5\n"#',
    "present provision claimed missing":
        'theorem x : MissingProvision a2006_262 [] a1991_582 (path% "§ 5/(1)/a)") :=\n'
        "  missingProvision_of_check a1991_582.wellFormed kernel_true",
    "present provision claimed missing, second duplicate":
        'theorem x : MissingProvision a2006_262 [] a1991_582 (path% "norma/§ 5/(1)/o)") :=\n'
        "  missingProvision_of_check a1991_582.wellFormed kernel_true",
    "fault cited from a provision that does not exist":
        'theorem x : MissingProvision a2006_262 (path% "§ 52") a1991_582 (path% "§ 7") :=\n'
        "  missingProvision_of_check a1991_582.wellFormed kernel_true",
    "act in force claimed repealed":
        'theorem x : RepealedAct catalogue a2006_262 [] "sb/1991/582" 0 :=\n'
        "  repealedAct_of_check catalogue_ordered kernel_true",
    "wrong date of repeal":
        'theorem x : RepealedAct catalogue a2006_262 [] "sb/1965/65" 20070102 :=\n'
        "  repealedAct_of_check catalogue_ordered kernel_true",
    "listed act claimed missing":
        'theorem x : MissingAct catalogue a2006_262 [] "sb/1965/65" :=\n'
        "  missingAct_of_check catalogue_ordered kernel_true",
    "single provision claimed duplicate":
        'theorem x : DuplicateSiblings a1991_582 (path% "norma/cast_1/§ 5/(1)") (step% "a)") (step% "a:2)") :=\n'
        "  duplicateSiblings_of_check kernel_true",
    "live provision claimed repealed":
        'theorem x : RepealedProvision a2006_262 [] a1991_582 (path% "norma/cast_1/§ 5") :=\n'
        "  repealedProvision_of_check kernel_true",
    "gap that is not there":
        'theorem x : NumberingGap a1991_582 (path% "norma/cast_1/§ 5/(1)") (step% "a)") (step% "o)") (step% "q)") :=\n'
        "  numberingGap_of_check a1991_582.wellFormed kernel_true",
    "unsorted index": BAD_TREE.format(node(node(".leaf", "7", ".leaf"), "5", ".leaf")),
    "duplicate key in the index": BAD_TREE.format(node(node(".leaf", "5", ".leaf"), "5", ".leaf")),
    "layout provision hidden in the search tree":
        BAD_TREE.format("(.node .leaf (step% \"cast_1\").code 2 .leaf .leaf)"),
    "act with a status the catalogue does not confirm":
        "noncomputable def bad : Act := { a1991_582 with status := .repealed }\n"
        "theorem x : bad.WellFormed catalogue := (Act.check_iff catalogue_ordered).mp kernel_true",
    "reference to a repealed act":
        "noncomputable def bad : Act := { a1991_582 with status := .repealed }\n"
        "theorem x : AllValid [⟨a2006_262, [], bad, []⟩] := checkRefs_sound kernel_true",
    "unsorted catalogue":
        "theorem x : Catalogue.ordered (.node (.node .leaf 7 .inForce 0 .leaf) 5 .inForce 0 .leaf) 0 maxCode = true :=\n"
        "  kernel_true",
}
# The same machinery accepts the correct tree; otherwise the cases above would prove nothing.
TRUE_TREE = BAD_TREE.format(node(node(".leaf", "5", ".leaf"), "7", ".leaf"))


def lean(text, tmp, name):
    path = os.path.join(tmp, f"{name}.lean")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    r = subprocess.run(["lake", "env", "lean", path], cwd=ROOT, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


@unittest.skipUnless(shutil.which("lake"), "lake is not installed")
class Kernel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(["lake", "build", "CzLaw.Core"], cwd=ROOT, check=True, capture_output=True)
        cls.tmp = tempfile.TemporaryDirectory()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_true_claims(self):
        for i, text in enumerate((SMALL, BASE + TRUE_TREE + "end CzLaw\n")):
            code, out = lean(text, self.tmp.name, f"True{i}")
            self.assertEqual(code, 0, out)
            self.assertNotIn("sorry", out)

    def test_false_claims(self):
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            jobs = {name: pool.submit(lean, f"{BASE}{claim}\nend CzLaw\n", self.tmp.name, f"False{i}")
                    for i, (name, claim) in enumerate(FALSE.items())}
        for name, job in jobs.items():
            with self.subTest(name):
                code, out = job.result()
                self.assertNotEqual(code, 0, "a false claim was accepted")
                self.assertIn("(kernel)", out)
                self.assertEqual(out.count("error"), 1, out)

    def test_ambiguous_notation(self):
        code, out = lean(BASE + 'czech_refs a2006_262 2 r#"\n/\n> a1991_582 § 77\n"#\nend CzLaw\n',
                         self.tmp.name, "Notation")
        self.assertNotEqual(code, 0)
        self.assertIn("0 readings", out)


SCHEMA = """
create table meta(key text primary key, value text);
create table act(id integer primary key, eli text, citation text, year int, number text, title text, kind text,
  subtype text, territory text, valid_from text, valid_to text, status text, role text, version_eli text,
  doc_id int, title_cit text, repealed_on text);
create table prov(id integer primary key, act_id int, parent_id int, ord int, path text, anchor text, kind text,
  label text, text text, frag_id int, ftype text, section text);
create table ref(id integer primary key, src_prov int, src_act int, tgt_act int, tgt_path text, tgt_prov int,
  rtype text, citation text, is_external int, is_static int, origin text);
"""


def corpus(path):
    """Synthetic corpus: act 1 has two parts, a duplicate, a gap and a placeholder; act 2 refers to it."""
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    db.execute("insert into meta values ('snapshot_date', '2026-01-01')")
    for i, (num, year, status, end) in enumerate(
            [("10", 2001, "in_force", None), ("20", 2002, "in_force", None),
             ("30", 1990, "repealed", "2001-05-01"), ("40", 2025, "not_yet", None)], 1):
        eli = f"eli/cz/sb/{year}/{num}"
        db.execute("insert into act(id, eli, citation, title, kind, status, valid_from, version_eli, repealed_on)"
                   " values (?,?,?,?,?,?,?,?,?)", (i, eli, f"{num}/{year} Sb.", f'Zákon "{i}"', "ZAKON", status,
                                                 f"{year}-01-01", f"{eli}/{year}-01-01", end))
    paths = {1: ["norma", "norma/cast_1", "norma/cast_1/par_1", "norma/cast_1/par_1/frag_7",
                 "norma/cast_1/par_1/pism_a", "norma/cast_1/par_1/pism_b", "norma/cast_1/par_1/pism_b:2",
                 "norma/cast_1/par_1/pism_d", "norma/cast_2", "norma/cast_2/par_2", "norma/cast_2/par_2/frag_9",
                 "norma/cast_2/par_1", "norma/cast_2/bod_1.1", "norma/cast_2/cast_/x"],
             2: ["norma", "norma/par_1", "norma/par_1/frag_20", "norma/par_1/odst_1"]}
    ids, n = {}, 0
    for act, ps in paths.items():
        for p in ps:
            n += 1
            ids[act, p] = n
            kind = p.rpartition("/")[2].split("_")[0]
            text = "zrušen" if p.endswith("frag_9") else "text"
            db.execute("insert into prov(id, act_id, ord, path, kind, text, frag_id) values (?,?,?,?,?,?,?)",
                       (n, act, n, p, kind if kind != "x" else "other", text if kind == "frag" else "", 1000 + n))
    src = ids[2, "norma/par_1/odst_1"]
    for tgt, path in [(1, "norma/cast_1/par_1/pism_a"), (1, "norma/cast_1/par_1/frag_7"), (1, "norma/cast_2/bod_1.1"),
                      (1, "norma/cast_1/par_1/pism_b:2"), (1, "norma/cast_2/cast_/x"), (1, "norma/cast_2/par_2"),
                      (1, "norma/cast_9/par_9"), (1, ""), (3, ""), (2, "norma/par_1")]:
        db.execute("insert into ref(src_prov, src_act, tgt_act, tgt_path, tgt_prov) values (?,2,?,?,?)",
                   (src, tgt, path or None, ids.get((tgt, path))))
    db.commit()
    db.close()


def fault(i, kind, **extra):
    return {"id": f"F-{i}", "basis": "proved", "family": "reference", "kind": kind, "act": "20/2002 Sb.",
            "path": "norma/par_1/odst_1", "quote": 'text -/ "x"', "url": "https://e-sbirka.gov.cz/", **extra}


FAULTS = [
    fault(1, "missing_provision", target_act="10/2001 Sb.", target_path="norma/cast_9/par_9"),
    fault(2, "missing_provision", target_act="10/2001 Sb.", target_path="norma/cast_7/par_2"),   # exists elsewhere
    fault(3, "repealed_act", target_act="30/1990 Sb."),
    fault(4, "future_act", target_act="40/2025 Sb."),
    fault(5, "missing_act", target_act="50/2025 Sb."),
    fault(6, "repealed_provision", target_act="10/2001 Sb.", target_path="norma/cast_2/par_2"),
    fault(7, "duplicate", act="10/2001 Sb.", path="norma/cast_1/par_1/pism_b:2", family="numbering"),
    fault(8, "duplicate", act="10/2001 Sb.", path="norma/cast_2/par_1", family="numbering"),
    fault(9, "numbering_gap", act="10/2001 Sb.", path="norma/cast_1/par_1/pism_b:2", family="numbering",
          proof={"missing": "norma/cast_1/par_1/pism_c"}),
    fault(10, "repealed_act", target_act="10/2001 Sb."),                                          # not repealed
    {**fault(11, "missing_provision"), "basis": "reading"},
]


@unittest.skipUnless(shutil.which("lake"), "lake is not installed")
class Generator(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(os.path.join(ROOT, "CzLaw", "Core"), os.path.join(tmp, "CzLaw", "Core"))
            shutil.copy(os.path.join(ROOT, "CzLaw", "Core.lean"), os.path.join(tmp, "CzLaw"))
            for name in ("lakefile.toml", "lean-toolchain"):
                shutil.copy(os.path.join(ROOT, name), tmp)
            corpus(os.path.join(tmp, "corpus.sqlite"))
            os.makedirs(os.path.join(tmp, "results"))
            with open(os.path.join(tmp, "results", "faults.jsonl"), "w") as f:
                f.writelines(json.dumps(x) + "\n" for x in FAULTS)

            def tool(name, *args):
                return subprocess.run([sys.executable, os.path.join(TOOLS, name), *args], capture_output=True, text=True)

            def snapshot():
                return {p: p.read_text() for top in ("CzLaw", "results")
                        for p in pathlib.Path(tmp, top).rglob("*") if p.is_file()}
            gen = ["gen_lean.py", "--db", os.path.join(tmp, "corpus.sqlite"), "--out", tmp,
                   "--faults", os.path.join(tmp, "results", "faults.jsonl")]
            r = tool(*gen)
            self.assertEqual(r.returncode, 0, r.stderr)
            first = snapshot()
            tool(*gen)
            self.assertEqual(first, snapshot(), "output is not deterministic")
            with open(os.path.join(tmp, "results", "lean_map.json")) as f:
                mapping = json.load(f)
            self.assertEqual(sorted(mapping["theorems"]), sorted(f"F-{i}" for i in (1, 3, 4, 5, 6, 7, 8, 9)))
            self.assertEqual(sorted(mapping["not_proved"]), ["F-10", "F-2"])
            with open(os.path.join(tmp, "results", "lean_gen.json")) as f:
                self.assertEqual(json.load(f)["references_valid"], 7)
            with open(os.path.join(tmp, "CzLaw", "Data", "Sb2001_01.lean")) as f:
                self.assertIn('  § 1 1003\n   frag_7 1004\n   a) 1005\n   b) 1006\n   b:2) 1007\n   d) 1008\n', f.read())
            r = tool("build_lean.py", "--root", tmp)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(json.loads(r.stdout)["audit"]["theorems_Faults"], 8)
            audit = ["audit_data.py", "--root", tmp, "--db", os.path.join(tmp, "corpus.sqlite")]
            r = tool(*audit)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            db = sqlite3.connect(os.path.join(tmp, "corpus.sqlite"))
            db.execute("update prov set path = 'norma/cast_2/par_2a' where path = 'norma/cast_2/par_2'")
            db.commit()
            db.close()
            r = tool(*audit)
            self.assertNotEqual(r.returncode, 0, "changed data were not noticed")
            self.assertIn("eli/cz/sb/2001/10", r.stdout + r.stderr)
            for word, text in {
                "sorryAx": "theorem CzLaw.x : 1 = 2 := by\n  so" + "rry",
                "forbidden word 'axiom'": "axiom CzLaw.y : 1 = 2",
                "forbidden word 'native_decide'": "theorem CzLaw.z : 2 + 2 = 4 := by native_decide",
            }.items():
                with open(os.path.join(tmp, "CzLaw", "Faults.lean"), "w") as f:
                    f.write(text + "\n")
                r = tool("build_lean.py", "--root", tmp)
                self.assertNotEqual(r.returncode, 0, f"{word} was not noticed")
                self.assertIn(word, r.stdout + r.stderr)


class Notation(unittest.TestCase):
    def test_steps(self):
        for seg, text in {"par_52": "§ 52", "odst_1": "(1)", "pism_c": "c)", "bod_1.1": "1.1.", "pism_o:2": "o:2)",
                          "cast_2": "cast_2", "norma": "norma", "": "other_", "pism_(a": "pism_(a", "II": "II",
                          "par_527a)": "§ 527a)", "priloha_0:2": "priloha_0:2", "par_": "par_",
                          "1a)": "other_1a)", "pism_a:3:2": "a:3:2)", "4.": "other_4."}.items():
            self.assertEqual(gen_lean.short(seg), text)
            self.assertEqual(gen_lean.parse_step(text), gen_lean.esb_step(seg))

    def test_reads(self):
        p = [gen_lean.esb_step(s) for s in "norma/cast_1/par_5/odst_1".split("/")]
        self.assertTrue(gen_lean.reads(p, p[2:]))
        self.assertTrue(gen_lean.reads(p, p[1:]))
        self.assertFalse(gen_lean.reads(p, p[3:]))
        self.assertFalse(gen_lean.reads(p, p[:3]))


if __name__ == "__main__":
    unittest.main()
