"""Facts about the real corpus, checked by hand against the raw dump. Skipped when it is not built."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import esb  # noqa: E402

DB = os.path.join(esb.WORK, "corpus.sqlite")


def usable():
    if not os.path.exists(DB):
        return False
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    meta = dict(db.execute("SELECT key, value FROM meta"))
    return meta.get("snapshot_date") == "2027-01-01" and not meta.get("only")


@unittest.skipUnless(usable(), "data/work/corpus.sqlite for 2027-01-01 is not built")
class Corpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def one(self, sql, *args):
        return self.db.execute(sql, args).fetchone()

    def text(self, citation, anchor):
        act = self.one("SELECT id FROM act WHERE citation=?", citation)[0]
        rows = self.db.execute("SELECT id, text FROM prov WHERE act_id=? AND anchor=?", (act, anchor)).fetchall()
        self.assertEqual(len(rows), 1, (citation, anchor))
        return esb.clean(rows[0][1])

    def test_texts(self):
        for citation, anchor, text in [
            ("89/2012 Sb.", "par_629-odst_1", "(1) Promlčecí lhůta trvá tři roky."),
            ("262/2006 Sb.", "par_34-odst_2", "(2) Pracovní smlouva musí být uzavřena písemně."),
            ("40/2009 Sb.", "par_140-odst_4", "(4) Příprava je trestná."),
            ("1/1993 Sb.", "cl_15-odst_2",
             "(2) Parlament je tvořen dvěma komorami, a to Poslaneckou sněmovnou a Senátem."),
            ("23/2008 Sb.", "par_1-odst_1", "(1) Tato vyhláška stanoví technické podmínky požární ochrany pro "
                                            "navrhování, provádění a užívání stavby."),
            ("395/1992 Sb.", "pril_4", "Příloha č. IV vyhlášky ministerstva životního prostředí ČR č. 395/1992 Sb."),
        ]:
            self.assertEqual(self.text(citation, anchor), text)

    def test_versions_and_status(self):
        for citation, status, version in [
            ("262/2006 Sb.", "in_force", "eli/cz/sb/2006/262/2027-01-01"),
            ("416/2009 Sb.", "in_force", "eli/cz/sb/2009/416/2027-01-01"),
            ("231/2025 Sb.", "in_force", "eli/cz/sb/2025/231/2027-01-01"),
            ("499/2006 Sb.", "repealed", None), ("331/2004 Sb.", "repealed", None),
            ("218/2002 Sb.", "repealed", None), ("320/2001 Sb.", "repealed", None), ("300/2025 Sb.", "not_yet", None), ("63/2024 Sb.", "in_force", "eli/cz/sb/2024/63/2027-01-01"),
        ]:
            self.assertEqual(self.one("SELECT status, version_eli FROM act WHERE citation=?", citation),
                             (status, version), citation)

    def test_every_act_in_force_has_text_or_a_reason(self):
        self.assertEqual(self.db.execute(
            "SELECT citation FROM act a WHERE status='in_force' AND territory='CR' AND gap IS NULL "
            "AND NOT EXISTS (SELECT 1 FROM prov p WHERE p.act_id=a.id)").fetchall(), [])

    def test_integrity(self):
        self.assertIsNone(self.one("SELECT 1 FROM prov p JOIN prov q ON q.id=p.parent_id WHERE q.act_id<>p.act_id OR q.ord>=p.ord"))
        self.assertIsNone(self.one("SELECT 1 FROM ref WHERE src_prov IS NULL"))
        self.assertIsNone(self.one("SELECT 1 FROM ref r JOIN prov p ON p.id=r.tgt_prov WHERE p.act_id<>r.tgt_act"))
        self.assertIsNone(self.one("SELECT 1 FROM ref WHERE (how IS NULL) <> (tgt_prov IS NULL)"))


if __name__ == "__main__":
    unittest.main()
