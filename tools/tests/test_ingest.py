"""Ingest rules on a small synthetic dump with the irregularities seen in the real one."""
import argparse
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import esb  # noqa: E402
import ingest  # noqa: E402

SNAP = "2026-12-23"


def version(doc, date, start, end=None, never=False, meta=1):
    return {"doc": doc, "date": date, "start": start, "end": end, "never": never, "meta": meta,
            "eli": f"eli/cz/sb/2000/1/{date}"}


def metadata(start, end=None, repealed=None):
    return {"metadata-datum-účinnosti-od": start, "metadata-datum-účinnosti-do": end,
            "metadata-datum-zrušení": repealed}


def choose(versions, **metas):
    status, v, _, gap = ingest.choose_versions(versions, {int(k[1:]): m for k, m in metas.items()}, SNAP)
    return status, v and v["doc"], gap


class ChooseVersion(unittest.TestCase):
    def test_dated_version_wins_over_declared_and_future(self):
        vs = [version(1, "0000-00-00", "2000-01-01"), version(2, "2000-01-01", "2000-01-01", "2026-12-22"),
              version(3, "2026-12-23", "2026-12-23", "2026-12-31"), version(4, "2027-01-01", "2027-01-01")]
        self.assertEqual(choose(vs, m1=metadata("2000-01-01")), ("in_force", 3, None))

    def test_last_day_of_effect_is_still_in_force(self):
        vs = [version(2, "2000-01-01", "2000-01-01", SNAP)]
        self.assertEqual(choose(vs, m1=metadata("2000-01-01", SNAP, "2026-12-24"))[0], "in_force")

    def test_repeal_announced_for_the_future(self):         # 320/2001: ends 2026-12-31
        vs = [version(2, "2025-01-01", "2025-01-01", "2026-12-31")]
        self.assertEqual(choose(vs, m1=metadata("2002-01-01", "2026-12-31", "2027-01-01"))[:2], ("in_force", 2))

    def test_metadata_follow_the_version(self):             # 331/2004: only the later record knows the repeal
        vs = [version(1, "0000-00-00", "2004-05-31"), version(2, "2018-02-01", "2018-02-01", "2025-12-31", meta=2)]
        got = choose(vs, m1=metadata("2004-05-31"), m2=metadata("2004-05-31", "2025-12-31", "2026-01-01"))
        self.assertEqual(got, ("repealed", None, None))

    def test_never_effective(self):                          # 218/2002: repealed before its postponed start
        vs = [version(2, "2015-01-01", "2015-01-01", never=True)]
        self.assertEqual(choose(vs, m1=metadata("2015-01-01", "2014-11-06", "2014-11-06"))[0], "repealed")

    def test_promulgated_but_not_yet_effective(self):       # 231/2025
        vs = [version(1, "0000-00-00", "2025-07-10"), version(2, "2025-07-10", "2025-07-10", "2026-12-31")]
        self.assertEqual(choose(vs, m1=metadata("2027-01-01"))[:2], ("not_yet", None))

    def test_declared_text_only(self):
        vs = [version(1, "0000-00-00", "1988-09-09")]
        self.assertEqual(choose(vs, m1=metadata("1988-09-09")), ("in_force", 1, None))

    def test_only_a_future_text(self):                       # 63/2024
        status, doc, gap = choose([version(1, "2027-01-01", "2027-01-01")], m1=metadata("2024-04-01"))
        self.assertEqual((status, doc), ("in_force", None))
        self.assertTrue(gap)


class Paths(unittest.TestCase):
    def test_split_iri(self):
        self.assertEqual(ingest.split_iri("esel-esb:eli/cz/sb/2006/262/2026-01-01/dokument/norma/par_1"),
                         ("eli/cz/sb/2006/262", "2026-01-01", "norma/par_1"))
        self.assertEqual(ingest.split_iri("esel-esb:eli/eu/2009/50/0000-00-00/dokument"),
                         ("eli/eu/2009/50", "0000-00-00", ""))

    def test_anchor(self):
        for path, anchor in {
            "norma/cast_1/hlava_2/par_7/odst_5/pism_a": "par_7-odst_5-pism_a",
            "norma/cast_3/hlava_5": "cast_3-hlava_5",
            "norma/oddil_1/cast_1/par_5": "par_5",
            "novela/cast_1/cl_1/bod_2": "cl_1-bod_2",
            "prilohy/priloha_1": "pril_1",
            "prilohy/priloha_A/cast_1/bod_3:5": "pril_A-bod_3:5",
            "prilohy/hlava_5/cl_36": "prilohy-cl_36",
            "poznamkypodcarou/ppc_2e": "ppc_2e",
            "norma/par_1/frag_17": None,
            "norma": None,
        }.items():
            self.assertEqual(ingest.anchor_of(path), anchor, path)

    def test_kind_and_section(self):
        self.assertEqual(ingest.kind_of("par_52a:2"), "par")
        self.assertEqual(ingest.kind_of("prilohy:2"), "prilohy")
        self.assertEqual(ingest.kind_of("1a)"), "")
        self.assertEqual(ingest.section_of("prilohy:2/cl_1"), "prilohy")
        self.assertEqual(ingest.section_of("priloha_4/bod_1"), "prilohy")
        self.assertEqual(ingest.section_of("poznamkypodcarou/ppc_1"), "ppc")
        self.assertEqual(ingest.section_of("frag_5"), "other")


class Role(unittest.TestCase):
    def role(self, title, sections, units=2, amending=0, nature="NOPRAKT", cls="PRAVPRED"):
        return ingest.role_of({"class": cls, "title": title, "nature": nature}, sections, units, amending)

    def test_roles(self):
        self.assertEqual(self.role("Zákon občanský zákoník", {"norma"}), "normative")
        self.assertEqual(self.role("Nález Ústavního soudu", {"norma"}, cls="DALSIAKT"), "other")
        self.assertEqual(self.role("Zákon, kterým se mění zákon č. 1/2000 Sb.", {"novela"}, 2, 2, "CISTNOV"), "amending")
        # Amendment filed under "norma" (268/2011), and the Slovak wording of federal acts.
        self.assertEqual(self.role("Vyhláška, kterou se mění vyhláška č. 23/2008 Sb.", {"norma"}, 2, 1), "amending")
        self.assertEqual(self.role("Zákon, ktorým sa mení a dopĺňa zákon č. 1/1990 Zb.", {"norma"}, 2, 1), "amending")
        # Self-standing act filed as a pure amendment (565/2004).
        self.assertEqual(self.role("Nařízení vlády o zvýšení důchodů v roce 2005", {"novela"}, 5, 1, "CISTNOV"), "normative")
        # New act that also amends others; municipal border change is not an amendment of legislation (315/1924).
        self.assertEqual(self.role("Zákon o finanční kontrole a o změně některých zákonů", {"norma", "novela"}, 30, 5,
                                   "SMISNOV"), "normative")
        self.assertEqual(self.role("Vládní nařízení, kterým se mění hranice mezi obcemi", {"norma"}, 2, 1), "normative")


# ---------------------------------------------------------------- end to end

def iri(path):
    return {"iri": "esel-esb:" + path}


def item(code):
    return {"iri": f"esel-esb:x/položka/{code}"}


def dump_act(number, versions):
    return {"typ": "právní-akt", "akt-číslo-předpisu": str(number), "akt-rok-předpisu": 2000, "akt-sbírka-kód": "sb",
            "akt-citace": f"{number}/2000 Sb.", "akt-název-vyhlášený": "Zákon", "akt-iri": f"esel-esb:eli/cz/sb/2000/{number}",
            "právní-akt-znění": [{"iri": "x", "znění-dokument-id": d} for d in versions]}


def dump_version(number, doc, date, start, end, state="PUBLIKOV"):
    return {"typ": "právní-akt-znění", "znění-dokument-id": doc, "znění-datum-účinnosti-od": start,
            "znění-datum-účinnosti-do": end, "znění-eli": f"/eli/cz/sb/2000/{number}/{date}", "znění-je-zrušen": False,
            "znění-nikdy-nebyl-účinný": False, "právní-akt-metadata": {"iri": "x", "metadata-id": number},
            "cis-esb-stav-vyhlášení-aktu-položka": state,
            "cis-esb-druh-právního-aktu": {"iri": "esel-esb:cis-esb-druh-právního-aktu/položka/NOPRAKT"}}


def dump_metadata(number, title):
    return {"typ": "právní-akt-metadata", "metadata-id": number, "metadata-název": title, "metadata-název-citace": title,
            "metadata-název-zkrácený": None, "metadata-datum-účinnosti-od": "2000-01-01",
            "metadata-datum-účinnosti-do": None, "metadata-datum-zrušení": None,
            "cis-esb-územní-platnost-položka": "CR", "cis-esb-podtyp-právní-akt-položka": "ZAKON",
            "cis-esb-typ-právní-akt-položka": "PRAVPRED", "cis-esb-druh-aktu-položka": "ZAKON"}


HEX = {"/": "", "/1/": "58", "/1/1/": "5AC0", "/1/2/": "5B40", "/1/2/1/": "5B56"}


def dump_fragment(doc, base, path, tree, frag, label=None, no_eli=False, eff=None):
    eli = None if no_eli else f"/{base}/dokument" + (f"/{path}" if path else "")
    return {"typ": "právní-akt-znění-fragment", "znění-fragment-id": frag, "znění-fragment-citace": label,
            "znění-fragment-označení-uzlu": path.rpartition("_")[2] if label else None, "znění-fragment-eli": eli,
            "znění-fragment-hierarchie": tree, "znění-fragment-hierarchie-hex": HEX[tree],
            "znění-fragment-odlišná-účinnost": eff, "znění-dokument-id": doc,
            "právní-akt-fragment": {"iri": "x", "fragment-id": frag}, "právní-akt-odkaz": []}


def dump_ref(number, source_doc, source, targets, rtype="JINEUSTAN"):
    return {"typ": "právní-akt-odkaz", "odkaz-id": number, "odkaz-base-id": number, "odkaz-citace-cíl": "§ x",
            "odkaz-je-externí": False, "odkaz-je-statický": False, "odkaz-vyžaduje-revizi": False,
            "cis-esb-typ-vazba-odkazu-položka": rtype,
            # The real dump repeats the source document id inside the target.
            "znění-fragment-cíl": [{**iri(t), "znění-dokument-id": source_doc, "kotva": None} for t in targets],
            "znění-fragment-zdroj": {**iri(source), "znění-dokument-id": source_doc}, "odkaz-adresa-url": None}


A, B = "eli/cz/sb/2000/1", "eli/cz/sb/2000/2"
DUMPS = {
    "001": [dump_version(1, 10, "0000-00-00", "2000-01-01", None),
            dump_version(1, 11, "2000-01-01", "2000-01-01", "2009-12-31"),
            dump_version(1, 12, "2010-01-01", "2010-01-01", None),
            dump_version(1, 19, "2010-01-01", "2010-01-01", None, "DALSINOV"),   # superseded twin
            dump_version(2, 20, "0000-00-00", "2000-01-01", None)],
    "002": [dump_act(1, [10, 11, 12]), dump_act(2, [20])],
    "003": [
        dump_fragment(11, f"{A}/2000-01-01", "", "/", 1), dump_fragment(11, f"{A}/2000-01-01", "norma", "/1/", 2),
        dump_fragment(11, f"{A}/2000-01-01", "norma/par_1", "/1/1/", 3, "§ 1"),
        dump_fragment(11, f"{A}/2000-01-01", "norma/par_2", "/1/2/", 4, "§ 2"),
        # Current version, stored out of order; § 2 was renamed into a part, § 1 repealed.
        dump_fragment(12, f"{A}/2010-01-01", "norma/cast_1/par_2/odst_1", "/1/2/1/", 8, "§ 2 odst. 1"),
        dump_fragment(12, f"{A}/2010-01-01", "", "/", 5), dump_fragment(12, f"{A}/2010-01-01", "norma", "/1/", 6),
        dump_fragment(12, f"{A}/2010-01-01", "", "/1/1/", 9, no_eli=True),
        dump_fragment(12, f"{A}/2010-01-01", "norma/cast_1/par_2", "/1/2/", 7, "§ 2"),
        dump_fragment(19, f"{A}/2010-01-01", "norma/par_99", "/1/1/", 3, "§ 99"),
        dump_fragment(20, f"{B}/0000-00-00", "", "/", 1), dump_fragment(20, f"{B}/0000-00-00", "norma", "/1/", 2),
        dump_fragment(20, f"{B}/0000-00-00", "norma/par_1", "/1/1/", 3, "§ 1", eff="2028-01-01")],
    "004": [{"typ": "právní-akt-fragment", "fragment-id": n, "fragment-text": text,
             "cis-esb-typ-fragmentu-položka": "Paragraf"}
            for n, text in enumerate([None, None, "<var>§ 1</var>", "x", None, None, "<var>§ 2</var>",
                                      "<var>(1)</var> \"Uvozovky\" \\ a <a data-odkaz-id=\"1\">§ 1</a>", "Bez ELI"], 1)],
    "006": [dump_metadata(1, "o prvním"), dump_metadata(2, "o druhém")],
    "007": [{"vazba-konsolidační-id": 7, "vazba-konsolidační-účinnost-od": "2010-01-01",
             "cis-esb-typ-novelizační-instrukce-položka": "ZRUSCAST",
             "znění-fragment-novela": iri(f"{B}/0000-00-00/dokument/norma/par_1"),
             "znění-fragment-zdroj": iri(f"{A}/2000-01-01/dokument/norma/par_1"), "znění-fragment-cíl": None}],
    "008": [dump_ref(1, 20, f"{B}/0000-00-00/dokument/norma/par_1",
                     [f"{A}/2000-01-01/dokument/norma/par_1", f"{A}/2000-01-01/dokument/norma/par_2"]),
            dump_ref(2, 20, f"{B}/0000-00-00/dokument/norma/par_1",
                     [f"{A}/2010-01-01/dokument/norma/cast_1/par_2/odst_1/frag_77"]),
            dump_ref(3, 20, f"{B}/0000-00-00/dokument/norma/par_1", [f"{A}/2010-01-01/dokument"], "JINYPRED"),
            dump_ref(4, 20, f"{B}/0000-00-00/dokument/norma/par_1", ["eli/eu/2009/50/0000-00-00/dokument"], "PREDPEU"),
            dump_ref(5, 19, f"{A}/2010-01-01/dokument/norma/par_99", [f"{A}/2010-01-01/dokument"]),
            dump_ref(6, 20, f"{B}/0000-00-00/dokument/norma/par_1", [])],
}


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        raw, work = os.path.join(cls.tmp.name, "raw"), os.path.join(cls.tmp.name, "work")
        os.makedirs(raw)
        for number, rows in DUMPS.items():
            body = json.dumps({"položky": rows}, ensure_ascii=False, indent=2, separators=(",", " : "))
            # Same layout as the source: records at column 0.
            records = [json.dumps(r, ensure_ascii=False, indent=2, separators=(",", " : ")) for r in rows]
            self_check = '{\n\n"položky":[\n' + ",\n".join(records) + "\n]\n}"
            assert json.loads(body) == json.loads(self_check)
            with gzip.open(os.path.join(raw, number + "Test.json.gz"), "wt") as f:
                f.write(self_check)
        args = argparse.Namespace(snapshot=SNAP, workers=1, only=None, out=os.path.join(work, "c.sqlite"))
        with mock.patch.object(esb, "RAW", raw), mock.patch.object(esb, "WORK", work), \
                mock.patch.object(ingest.Builder, "log", lambda *a: None), \
                mock.patch.object(ingest, "scan", cls.scan_here):
            ingest.Builder(args).run()
        cls.db = sqlite3.connect(args.out)

    @staticmethod
    def scan_here(workers, function, number, context=None):
        """Same loop without processes, with ranges so small that every record is cut off separately."""
        ingest.CTX.clear()
        ingest.CTX.update(context or {})
        path = esb.unpacked(number)
        for lo, hi in esb.split_ranges(path, 50):
            yield function((path, lo, hi))

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def q(self, sql):
        return self.db.execute(sql).fetchall()

    def test_versions(self):
        self.assertEqual(self.q("SELECT number, status, doc_id FROM act ORDER BY id"),
                         [("1", "in_force", 12), ("2", "in_force", 20)])
        self.assertEqual(dict(self.q("SELECT doc_id, state FROM version")),
                         {10: "declared", 11: "old", 12: "current", 19: "withdrawn:DALSINOV", 20: "current"})

    def test_tree_order_and_missing_eli(self):
        rows = self.q("SELECT p.path, q.path, p.text FROM prov p LEFT JOIN prov q ON q.id=p.parent_id "
                      "WHERE p.act_id=1 ORDER BY p.ord")
        self.assertEqual([r[:2] for r in rows],
                         [("norma", None), ("norma/frag_9", "norma"), ("norma/cast_1/par_2", "norma"),
                          ("norma/cast_1/par_2/odst_1", "norma/cast_1/par_2")])
        self.assertEqual(rows[-1][2], '<var>(1)</var> "Uvozovky" \\ a <a data-odkaz-id="1">§ 1</a>')

    def test_later_effect_is_kept(self):
        self.assertEqual(self.q("SELECT eff_from FROM prov WHERE act_id=2 AND anchor='par_1'"), [("2028-01-01",)])

    def test_references(self):
        rows = self.q("SELECT r.odkaz_id, r.tgt_path, p.anchor, r.how, r.tgt_act, r.tgt_eli FROM ref r "
                      "LEFT JOIN prov p ON p.id=r.tgt_prov ORDER BY r.id")
        self.assertEqual(rows, [
            (1, "norma/par_1", None, None, 1, f"{A}/2000-01-01"),               # repealed since
            (1, "norma/par_2", "par_2", "anchor", 1, f"{A}/2000-01-01"),        # moved into a part
            (2, "norma/cast_1/par_2/odst_1/frag_77", "par_2-odst_1", "ancestor", 1, f"{A}/2010-01-01"),
            (3, "", None, None, 1, f"{A}/2010-01-01"),                          # whole act
            (4, "", None, None, None, "eli/eu/2009/50/0000-00-00"),
            (6, None, None, None, None, None)])                                 # link without a target

    def test_history(self):
        self.assertEqual(self.q("SELECT path, first_seen, last_seen FROM old_prov ORDER BY path"),
                         [("norma/par_1", "2000-01-01", "2009-12-31"), ("norma/par_2", "2000-01-01", "2009-12-31")])
        self.assertEqual(self.q("SELECT instr, novel_act, src_path, tgt_act, tgt_path FROM amend"),
                         [("ZRUSCAST", 2, "norma/par_1", 1, None)])


if __name__ == "__main__":
    unittest.main()
