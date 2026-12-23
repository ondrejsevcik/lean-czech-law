import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import esb  # noqa: E402
import show_act  # noqa: E402


class Clean(unittest.TestCase):
    def check(self, source, expected, **options):
        self.assertEqual(esb.clean(source, **options), expected)

    def test_markup(self):
        self.check(None, "")
        self.check("<var>§ 52</var>", "§ 52")
        self.check('<var>a)</var> podle <a data-odkaz-id="1" href="#" class="int_odkaz">odstavce 1</a>,', "a) podle odstavce 1,")
        self.check("plocha v m<sup>2</sup> a CO<sub>2</sub>", "plocha v m^2 a CO_2")
        self.check("5 &lt; 6 &amp; a\u00a0b\u00ad", "5 < 6 & a b")

    def test_footnotes(self):
        marker = 'správce<a data-odkaz-id="1" href="#" class="int_odkaz"><sup>1a</sup>)</a>, nebo'
        self.check(marker, "správce [pozn. 1a], nebo")
        self.check(marker, "správce, nebo", footnotes=False)
        self.check("<var><sup>26</sup>)</var> Nařízení<br/> č. 1", "26) Nařízení\nč. 1")

    def test_table_and_image(self):
        self.check("<table><tbody><tr><td>a</td><td>b</td></tr><tr><td>c</td><td></td></tr></tbody></table>", "a | b\nc |")
        self.check('<img src="/x" alt="mapa.tif" width="1">', "[obrázek mapa.tif]")

    def test_less_than_sign_in_text_survives(self):
        self.check("pro 1 &lt; x a y &gt; 2 <i>platí</i>", "pro 1 < x a y > 2 platí")


class Query(unittest.TestCase):
    def test_anchor_from(self):
        for query, anchor in {"52": "par_52", "§ 52a písm. c)": "par_52a-pism_c", "čl. 9 odst. 2": "cl_9-odst_2",
                              "příloha č. 2": "pril_2", "par_1-odst_2": "par_1-odst_2",
                              "§ 5 odst. 1 písm. b) bod 3": "par_5-odst_1-pism_b-bod_3"}.items():
            self.assertEqual(show_act.anchor_from(query), anchor)


if __name__ == "__main__":
    unittest.main()
