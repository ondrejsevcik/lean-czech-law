"""Evidence check of high findings and the lawyer's sample."""
import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import check_high, find_faults, lawyer_sample  # noqa: E402

REC = dict(id="a", act="1/2000 Sb.", verdict="stands", grade="document", severity="medium", case_law="none_found", searched=["x"], against="proti", fix=None,
           explain_cs="c", explain_en="e", effect_cs="c", effect_en="e",
           evidence=[dict(type="amendment", act="2/2000 Sb.", path="p", quote="slovo", shows_cs="c", shows_en="e")])


class Evidence(unittest.TestCase):
    def test_checker(self):
        find = lambda act, path: "nějaké slovo zákona" if path == "p" else None  # noqa: E731
        self.assertEqual(check_high.problems(REC, find), [])
        for bad in (dict(verdict="maybe"), dict(evidence=[]), dict(searched=[]), dict(evidence=[dict(REC["evidence"][0], quote="jiné")]),
                    dict(evidence=[dict(REC["evidence"][0], path="q")]), dict(evidence=[dict(REC["evidence"][0], type="current_text")]),
                    dict(evidence=[dict(type="case_law", source="z paměti", quote="q", shows_cs="c", shows_en="e")])):
            self.assertTrue(check_high.problems({**REC, **bad}, find), bad)

    def test_apply(self):
        faults = [dict(id=i, basis="proved", severity="high", explain_cs="old") for i in "abcd"]
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "A.jsonl"), "w") as fh:
                for i, v in (("a", "stands"), ("b", "doubtful"), ("c", "withdrawn")):
                    fh.write(json.dumps({**REC, "id": i, "verdict": v}) + "\n")
            keep, doubt, stats = find_faults.apply_evidence(faults, [], d)
        self.assertEqual([(f["id"], f["severity"]) for f in keep], [("a", "medium"), ("d", "high")])
        self.assertEqual([(f["id"], f["basis"], f["second_reading"]) for f in doubt], [("b", "mechanical", "proti")])
        self.assertEqual(stats["withdrawn"], 1)

    def test_evidence_follows_a_citation_that_is_judged_differently(self):
        faults = [dict(id="new", other_ids=["new", "a"], basis="proved", severity="high", explain_cs="old"), dict(id="d", other_ids=["d", "x"], basis="proved", severity="low", explain_cs="old")]
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "A.jsonl"), "w") as fh:
                fh.write(json.dumps(REC) + "\n")
            keep, _, _ = find_faults.apply_evidence(faults, [], d)
        self.assertEqual([(f["id"], f["severity"], "other_ids" in f) for f in keep], [("a", "medium", False), ("d", "low", False)])

    def test_only_finished_blocks_count(self):
        key = dict(seed=1, population=9, items=[dict(n=n, block=(n + 1) // 2, group="finding" if n % 2 else "control", id=str(n)) for n in range(1, 7)])
        r = lawyer_sample.score(dict(seed=1, answers=[dict(n=n, verdict=v) for n, v in ((1, "correct"), (2, "wrong"), (3, "wrong"), (4, "correct"), (5, "correct"))]), key)
        self.assertEqual((r["blocks_done"], r["findings"]["judged"], r["findings"]["correct"], r["rejected_claims"]["correct"]), (2, 2, 1, 1))
        with self.assertRaises(SystemExit):
            lawyer_sample.score(dict(seed=2, answers=[]), key)


if __name__ == "__main__":
    unittest.main()
